import os
import logging
from typing import Dict, List, Optional, Any
from supabase import create_client, Client
from datetime import datetime
import json

logger = logging.getLogger(__name__)


class SupabaseClient:
    """Client for interacting with Supabase database."""
    
    def __init__(self):
        url = os.getenv("NEXT_PUBLIC_SUPABASE_URL")
        key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
        
        if not url or not key:
            raise ValueError("Supabase credentials not found in environment variables")
        
        self.client: Client = create_client(url, key)
        logger.info(f"✅ Supabase client initialized: {url}")
    
    async def create_video(self, video_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new video record."""
        try:
            result = self.client.table("videos").insert(video_data).execute()
            logger.info(f"Created video record: {result.data[0]['id']}")
            return result.data[0]
        except Exception as e:
            logger.error(f"Error creating video: {e}")
            raise
    
    async def update_video(self, video_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Update a video record."""
        try:
            result = self.client.table("videos").update(updates).eq("id", video_id).execute()
            logger.info(f"Updated video {video_id}")
            return result.data[0] if result.data else {}
        except Exception as e:
            logger.error(f"Error updating video: {e}")
            raise
    
    async def get_video(self, video_id: str) -> Optional[Dict[str, Any]]:
        """Get a video record by ID."""
        try:
            result = self.client.table("videos").select("*").eq("id", video_id).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error getting video: {e}")
            return None
    
    async def check_duplicate_topic(self, topic: str) -> List[Dict[str, Any]]:
        """Check if a video with similar topic already exists."""
        try:
            # Use prefix search instead of leading wildcard for better performance
            # This allows index usage on the topic column
            result = self.client.table("videos").select("id,topic,created_at,status").ilike("topic", f"{topic}%").limit(5).execute()
            return result.data
        except Exception as e:
            logger.error(f"Error checking duplicate: {e}")
            return []
    
    async def list_videos(self, limit: int = 100) -> List[Dict[str, Any]]:
        """List all videos with error details and step tracking."""
        try:
            result = self.client.table("videos").select("id,topic,status,script_hindi,video_url,youtube_url,error,created_at,updated_at").order("created_at", desc=True).limit(limit).execute()
            return result.data
        except Exception as e:
            logger.error(f"Error listing videos: {e}")
            raise
    
    async def delete_video(self, video_id: str) -> None:
        """Delete a video record."""
        try:
            self.client.table("videos").delete().eq("id", video_id).execute()
            logger.info(f"Deleted video record: {video_id}")
        except Exception as e:
            logger.error(f"Error deleting video: {e}")
            pass
    
    async def store_youtube_credentials(self, credentials: Dict[str, Any]) -> None:
        """Store YouTube OAuth credentials."""
        try:
            # Check if credentials exist
            result = self.client.table("youtube_credentials").select("*").limit(1).execute()
            
            cred_data = {
                "credentials": json.dumps(credentials),
                "updated_at": datetime.utcnow().isoformat()
            }
            
            if result.data:
                # Update existing
                self.client.table("youtube_credentials").update(cred_data).eq("id", result.data[0]["id"]).execute()
            else:
                # Insert new
                cred_data["created_at"] = datetime.utcnow().isoformat()
                self.client.table("youtube_credentials").insert(cred_data).execute()
            
            logger.info("Stored YouTube credentials")
        except Exception as e:
            logger.error(f"Error storing credentials: {e}")
            raise
    
    async def get_youtube_credentials(self) -> Optional[Dict[str, Any]]:
        """Get stored YouTube OAuth credentials."""
        try:
            result = self.client.table("youtube_credentials").select("id,credentials").limit(1).execute()
            if result.data:
                return json.loads(result.data[0]["credentials"])
            return None
        except Exception as e:
            logger.error(f"Error getting credentials: {e}")
            raise


# Singleton instance
supabase_client = SupabaseClient()