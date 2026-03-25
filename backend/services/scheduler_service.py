"""Auto-Pilot Scheduler — APScheduler-based background video generation.
Runs periodic jobs for each active series on their configured schedule.
Generated videos land in 'Review Queue' with status='completed' (needs approval).
"""
import os
import json
import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger

logger = logging.getLogger(__name__)

DATA_DIR = "/app/backend/data"
SCHEDULE_LOG_FILE = os.path.join(DATA_DIR, "scheduler_log.json")

# Schedule config: maps schedule name -> APScheduler trigger
SCHEDULE_TRIGGERS = {
    "daily":       IntervalTrigger(hours=24),
    "2_per_day":   IntervalTrigger(hours=12),
    "3_per_week":  CronTrigger(day_of_week="mon,wed,fri", hour=10),
    "weekly":      IntervalTrigger(weeks=1),
}

# For display: human-readable next-run estimates
SCHEDULE_INTERVALS = {
    "daily":       timedelta(hours=24),
    "2_per_day":   timedelta(hours=12),
    "3_per_week":  timedelta(hours=56),  # ~2.3 days average
    "weekly":      timedelta(weeks=1),
}


class SchedulerService:
    """Manages the auto-pilot video generation scheduler."""

    def __init__(self):
        self._scheduler: Optional[AsyncIOScheduler] = None
        self._active_jobs: Dict[str, dict] = {}  # series_id -> job info
        self._log: List[dict] = []
        self._running = False
        self._current_generation: Optional[dict] = None
        os.makedirs(DATA_DIR, exist_ok=True)
        self._load_log()
        logger.info("✅ SchedulerService initialized")

    def _load_log(self):
        """Load scheduler log from disk."""
        try:
            if os.path.exists(SCHEDULE_LOG_FILE):
                with open(SCHEDULE_LOG_FILE, 'r') as f:
                    self._log = json.load(f)
        except Exception:
            self._log = []

    def _save_log(self):
        """Save scheduler log to disk."""
        try:
            # Keep only last 100 entries
            self._log = self._log[-100:]
            with open(SCHEDULE_LOG_FILE, 'w') as f:
                json.dump(self._log, f, indent=2, default=str)
        except Exception as e:
            logger.warning(f"Could not save scheduler log: {e}")

    def _add_log_entry(self, series_id: str, series_name: str, action: str,
                        status: str = "ok", details: str = ""):
        """Add an entry to the scheduler log."""
        entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "series_id": series_id,
            "series_name": series_name,
            "action": action,
            "status": status,
            "details": details,
        }
        self._log.append(entry)
        self._save_log()

    async def start(self):
        """Start the scheduler and register jobs for all active series."""
        if self._running:
            logger.info("Scheduler already running")
            return

        self._scheduler = AsyncIOScheduler()
        self._scheduler.start()
        self._running = True

        # Load all active series and schedule them
        await self._sync_jobs()

        # Also run a sync job every 5 minutes to pick up new series
        self._scheduler.add_job(
            self._sync_jobs, IntervalTrigger(minutes=5),
            id="__sync_jobs__", replace_existing=True
        )

        logger.info("🚀 Scheduler started")

    async def stop(self):
        """Stop the scheduler."""
        if self._scheduler and self._running:
            self._scheduler.shutdown(wait=False)
            self._running = False
            self._active_jobs.clear()
            logger.info("🛑 Scheduler stopped")

    async def _sync_jobs(self):
        """Synchronize scheduler jobs with active series from database."""
        try:
            from services.series_manager import series_manager

            all_series = series_manager.list_series()
            active_ids = set()

            for s in all_series:
                if s.get("status") == "active":
                    active_ids.add(s["id"])
                    if s["id"] not in self._active_jobs:
                        await self._add_series_job(s)

            # Remove jobs for deleted or paused series
            removed = []
            for sid in list(self._active_jobs.keys()):
                if sid not in active_ids:
                    self._remove_series_job(sid)
                    removed.append(sid)

            if removed:
                logger.info(f"Removed {len(removed)} inactive series from scheduler")

        except Exception as e:
            logger.error(f"Sync jobs error: {e}")

    async def _add_series_job(self, series_data: dict):
        """Add a scheduled job for a series."""
        sid = series_data["id"]
        schedule = series_data.get("schedule", "daily")
        trigger = SCHEDULE_TRIGGERS.get(schedule, SCHEDULE_TRIGGERS["daily"])

        try:
            self._scheduler.add_job(
                self._generate_for_series,
                trigger=trigger,
                id=f"series_{sid}",
                args=[sid],
                replace_existing=True,
                max_instances=1,
            )

            interval = SCHEDULE_INTERVALS.get(schedule, timedelta(hours=24))
            next_run = datetime.utcnow() + interval

            self._active_jobs[sid] = {
                "series_id": sid,
                "series_name": series_data.get("name", "Unknown"),
                "schedule": schedule,
                "voice": series_data.get("voice", "shubh"),
                "next_run": next_run.isoformat(),
                "last_run": None,
                "status": "scheduled",
            }

            logger.info(f"📅 Scheduled series '{series_data.get('name')}' ({schedule})")
            self._add_log_entry(sid, series_data.get("name", ""), "scheduled",
                                details=f"Schedule: {schedule}")
        except Exception as e:
            logger.error(f"Failed to schedule series {sid}: {e}")

    def _remove_series_job(self, series_id: str):
        """Remove a scheduled job."""
        try:
            self._scheduler.remove_job(f"series_{series_id}")
        except Exception:
            pass
        self._active_jobs.pop(series_id, None)

    async def _generate_for_series(self, series_id: str):
        """Triggered by scheduler — generates a video for the series."""
        from services.series_manager import series_manager
        from services.video_orchestrator import video_orchestrator
        from services.supabase_client import supabase_client

        series = series_manager.get_series(series_id)
        if not series or series.get("status") != "active":
            logger.info(f"Skipping generation for inactive series {series_id}")
            return

        series_name = series.get("name", "Unknown")
        logger.info(f"🤖 Auto-Pilot: Generating video for series '{series_name}'")

        self._current_generation = {
            "series_id": series_id,
            "series_name": series_name,
            "started_at": datetime.utcnow().isoformat(),
            "status": "generating",
        }

        try:
            # Generate a unique topic using Gemini
            from services.script_generator import generate_topic_for_series
            topic = await generate_topic_for_series(
                series.get("topic_niche", ""),
                series.get("master_prompt", ""),
                series_name
            )

            if not topic:
                topic = f"{series.get('topic_niche', 'Interesting Facts')} - Episode {datetime.utcnow().strftime('%d%b')}"

            logger.info(f"  📝 Generated topic: {topic}")

            # Create video record
            import uuid
            video_id = str(uuid.uuid4())
            voice = series.get("voice", "shubh")

            await supabase_client.create_video({
                "id": video_id,
                "series_id": series_id,
                "topic": topic,
                "status": "processing",
                "error": "step:auto-pilot-init",
            })

            # Run the full pipeline
            result = await video_orchestrator.generate(
                topic=topic, voice=voice, video_id=video_id
            )

            # Update job info
            now = datetime.utcnow()
            if series_id in self._active_jobs:
                self._active_jobs[series_id]["last_run"] = now.isoformat()
                self._active_jobs[series_id]["status"] = "completed" if result else "failed"
                interval = SCHEDULE_INTERVALS.get(series.get("schedule", "daily"), timedelta(hours=24))
                self._active_jobs[series_id]["next_run"] = (now + interval).isoformat()

            self._add_log_entry(series_id, series_name, "generated",
                                status="ok" if result else "failed",
                                details=f"Topic: {topic}")

            self._current_generation = None
            logger.info(f"  ✅ Auto-Pilot complete for '{series_name}': {topic}")

        except Exception as e:
            logger.error(f"❌ Auto-Pilot error for series {series_id}: {e}")
            self._add_log_entry(series_id, series_name, "error",
                                status="failed", details=str(e))
            self._current_generation = None

            if series_id in self._active_jobs:
                self._active_jobs[series_id]["status"] = "error"

    async def trigger_now(self, series_id: str) -> bool:
        """Manually trigger generation for a series right now."""
        from services.series_manager import series_manager
        series = series_manager.get_series(series_id)
        if not series:
            return False

        # Run in background
        asyncio.create_task(self._generate_for_series(series_id))
        return True

    def get_status(self) -> dict:
        """Get scheduler status overview."""
        return {
            "running": self._running,
            "active_jobs": len(self._active_jobs),
            "jobs": list(self._active_jobs.values()),
            "current_generation": self._current_generation,
        }

    def get_schedule(self) -> List[dict]:
        """Get all scheduled jobs with next run times."""
        jobs = []
        for sid, info in self._active_jobs.items():
            jobs.append({
                **info,
                "time_until_next": self._time_until(info.get("next_run")),
            })
        return sorted(jobs, key=lambda x: x.get("next_run", ""))

    def get_log(self, limit: int = 20) -> List[dict]:
        """Get recent scheduler activity log."""
        return list(reversed(self._log[-limit:]))

    @staticmethod
    def _time_until(iso_time: Optional[str]) -> str:
        """Human-readable time until next run."""
        if not iso_time:
            return "—"
        try:
            target = datetime.fromisoformat(iso_time)
            delta = target - datetime.utcnow()
            if delta.total_seconds() < 0:
                return "overdue"
            hours = int(delta.total_seconds() // 3600)
            mins = int((delta.total_seconds() % 3600) // 60)
            if hours > 0:
                return f"{hours}h {mins}m"
            return f"{mins}m"
        except Exception:
            return "—"


# Singleton
scheduler_service = SchedulerService()
