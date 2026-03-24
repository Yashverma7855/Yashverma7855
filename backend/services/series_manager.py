"""
Series Manager — Manages video series with auto-scheduling.
Stores series configuration in a local JSON file for persistence.
"""
import os
import json
import uuid
import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)

SERIES_FILE = "/app/backend/data/series.json"


class SeriesManager:
    """Manage video series with scheduling and auto-generation."""

    def __init__(self):
        self.series: Dict[str, Dict] = {}
        self._load()
        logger.info(f"✅ SeriesManager initialized with {len(self.series)} series")

    def _load(self):
        """Load series data from disk."""
        try:
            if os.path.exists(SERIES_FILE):
                with open(SERIES_FILE, 'r') as f:
                    self.series = json.load(f)
        except Exception as e:
            logger.warning(f"⚠️ Could not load series: {e}")
            self.series = {}

    def _save(self):
        """Persist series data to disk."""
        try:
            os.makedirs(os.path.dirname(SERIES_FILE), exist_ok=True)
            with open(SERIES_FILE, 'w') as f:
                json.dump(self.series, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"❌ Could not save series: {e}")

    def create_series(self, name: str, topic_niche: str, schedule: str = "3_per_week",
                      voice: str = "aditya", custom_prompt: str = "",
                      video_style: str = "faceless") -> Dict:
        """Create a new video series."""
        series_id = str(uuid.uuid4())
        series = {
            "id": series_id,
            "name": name,
            "topic_niche": topic_niche,
            "schedule": schedule,
            "voice": voice,
            "custom_prompt": custom_prompt,
            "video_style": video_style,
            "status": "active",
            "total_videos": 0,
            "videos_generated": [],
            "next_generation_at": datetime.utcnow().isoformat(),
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
        }
        self.series[series_id] = series
        self._save()
        logger.info(f"✅ Created series '{name}' ({series_id})")
        return series

    def get_series(self, series_id: str) -> Optional[Dict]:
        """Get a single series by ID."""
        return self.series.get(series_id)

    def list_series(self) -> List[Dict]:
        """List all series, newest first."""
        items = list(self.series.values())
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return items

    def update_series(self, series_id: str, updates: Dict) -> Optional[Dict]:
        """Update a series."""
        if series_id not in self.series:
            return None
        # Only allow updating specific fields
        allowed = {"name", "topic_niche", "schedule", "voice", "custom_prompt",
                    "video_style", "status"}
        for k, v in updates.items():
            if k in allowed:
                self.series[series_id][k] = v
        self.series[series_id]["updated_at"] = datetime.utcnow().isoformat()
        self._save()
        return self.series[series_id]

    def delete_series(self, series_id: str) -> bool:
        """Delete a series."""
        if series_id in self.series:
            del self.series[series_id]
            self._save()
            logger.info(f"🗑️ Deleted series {series_id}")
            return True
        return False

    def record_video_generated(self, series_id: str, video_id: str, topic: str):
        """Record that a video was generated for this series."""
        if series_id in self.series:
            s = self.series[series_id]
            s["total_videos"] = s.get("total_videos", 0) + 1
            s["videos_generated"].append({
                "video_id": video_id,
                "topic": topic,
                "generated_at": datetime.utcnow().isoformat(),
            })
            # Calculate next generation time
            s["next_generation_at"] = self._next_gen_time(s["schedule"]).isoformat()
            s["updated_at"] = datetime.utcnow().isoformat()
            self._save()

    def get_due_series(self) -> List[Dict]:
        """Get series that are due for a new video generation."""
        now = datetime.utcnow()
        due = []
        for s in self.series.values():
            if s.get("status") != "active":
                continue
            next_gen = s.get("next_generation_at", "")
            if next_gen:
                try:
                    next_dt = datetime.fromisoformat(next_gen.replace("Z", "+00:00").replace("+00:00", ""))
                    if now >= next_dt:
                        due.append(s)
                except Exception:
                    due.append(s)
            else:
                due.append(s)
        return due

    def _next_gen_time(self, schedule: str) -> datetime:
        """Calculate next generation time based on schedule."""
        now = datetime.utcnow()
        if schedule == "daily":
            return now + timedelta(hours=24)
        elif schedule == "2_per_day":
            return now + timedelta(hours=12)
        elif schedule == "3_per_week":
            return now + timedelta(hours=56)  # ~2.3 days
        elif schedule == "weekly":
            return now + timedelta(days=7)
        else:
            return now + timedelta(hours=56)

    def get_stats(self) -> Dict:
        """Get overall statistics."""
        total_series = len(self.series)
        active_series = sum(1 for s in self.series.values() if s.get("status") == "active")
        total_videos = sum(s.get("total_videos", 0) for s in self.series.values())
        return {
            "total_series": total_series,
            "active_series": active_series,
            "total_videos": total_videos,
            "paused_series": total_series - active_series,
        }


# Singleton
series_manager = SeriesManager()
