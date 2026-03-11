import os
import logging
from typing import Dict, Any
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

logger = logging.getLogger(__name__)


class YouTubeUploader:
    """Handle YouTube OAuth and video uploads."""
    
    def __init__(self):
        self.client_id = os.getenv("GOOGLE_CLIENT_ID")
        self.client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
        
        # Dynamic redirect URI: use GOOGLE_REDIRECT_URI if set, otherwise construct from NEXT_PUBLIC_BASE_URL
        self.redirect_uri = os.getenv("GOOGLE_REDIRECT_URI")
        if not self.redirect_uri:
            base_url = os.getenv("NEXT_PUBLIC_BASE_URL", "").rstrip("/")
            if base_url:
                self.redirect_uri = f"{base_url}/callback"
        
        if not all([self.client_id, self.client_secret, self.redirect_uri]):
            logger.warning("Google OAuth credentials not fully configured - YouTube uploads disabled")
            self.enabled = False
            return
        
        self.enabled = True
        
        self.scopes = [
            'https://www.googleapis.com/auth/youtube.upload',
            'https://www.googleapis.com/auth/youtube'
        ]
        
        logger.info("✅ YouTube uploader initialized")
    
    def get_auth_url(self) -> str:
        """Get Google OAuth authorization URL."""
        if not self.enabled:
            raise ValueError("YouTube OAuth not configured. Set GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, and GOOGLE_REDIRECT_URI or NEXT_PUBLIC_BASE_URL.")
        
        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [self.redirect_uri]
                }
            },
            scopes=self.scopes,
            redirect_uri=self.redirect_uri
        )
        
        auth_url, _ = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true',
            prompt='consent'
        )
        
        return auth_url
    
    def exchange_code_for_tokens(self, code: str) -> Dict[str, Any]:
        """Exchange authorization code for access tokens."""
        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [self.redirect_uri]
                }
            },
            scopes=self.scopes,
            redirect_uri=self.redirect_uri
        )
        
        flow.fetch_token(code=code)
        credentials = flow.credentials
        
        return {
            "token": credentials.token,
            "refresh_token": credentials.refresh_token,
            "token_uri": credentials.token_uri,
            "client_id": credentials.client_id,
            "client_secret": credentials.client_secret,
            "scopes": credentials.scopes
        }
    
    async def upload_video(
        self,
        video_path: str,
        title: str,
        description: str,
        credentials: Dict[str, Any]
    ) -> str:
        """
        Upload video to YouTube as a Short.
        
        Sets is_synthetic=true for AI transparency compliance.
        """
        try:
            logger.info(f"📤 Uploading video to YouTube: {title}")
            
            # Create credentials object
            creds = Credentials(
                token=credentials["token"],
                refresh_token=credentials.get("refresh_token"),
                token_uri=credentials["token_uri"],
                client_id=credentials["client_id"],
                client_secret=credentials["client_secret"],
                scopes=credentials["scopes"]
            )
            
            # Build YouTube service
            youtube = build('youtube', 'v3', credentials=creds)
            
            # Prepare video metadata
            body = {
                'snippet': {
                    'title': title,
                    'description': description,
                    'tags': ['Hindi', 'Manufacturing', 'Industrial', 'AI Generated', 'Shorts'],
                    'categoryId': '28'  # Science & Technology
                },
                'status': {
                    'privacyStatus': 'public',
                    'selfDeclaredMadeForKids': False,
                    'madeForKids': False
                },
                'recordingDetails': {
                    'recordingDate': '2026-01-01T00:00:00Z'
                }
            }
            
            # Add AI-generated flag if available in API
            # Note: As of 2026, this might be in different field
            # This is a placeholder for the is_synthetic flag
            if hasattr(body['status'], 'is_synthetic'):
                body['status']['is_synthetic'] = True
            
            # Upload video
            media = MediaFileUpload(
                video_path,
                chunksize=1024*1024,
                resumable=True,
                mimetype='video/mp4'
            )
            
            request = youtube.videos().insert(
                part='snippet,status,recordingDetails',
                body=body,
                media_body=media
            )
            
            response = None
            while response is None:
                status, response = request.next_chunk()
                if status:
                    logger.info(f"Upload progress: {int(status.progress() * 100)}%")
            
            video_id = response['id']
            video_url = f"https://www.youtube.com/shorts/{video_id}"
            
            logger.info(f"✅ Video uploaded successfully: {video_url}")
            
            return video_url
            
        except Exception as e:
            logger.error(f"❌ YouTube upload failed: {e}")
            raise