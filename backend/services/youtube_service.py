"""YouTube Upload Service — OAuth 2.0 + Video Upload for Logic Lab.
Uses Google OAuth 2.0 for authorization and YouTube Data API v3 for uploads.
"""
import os
import json
import logging
from typing import Optional, Dict
from datetime import datetime

logger = logging.getLogger(__name__)

TOKEN_FILE = "/app/backend/data/youtube_token.json"
CLIENT_SECRETS_FILE = "/app/backend/client_secrets.json"

# YouTube upload scopes
SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube"]


class YouTubeService:
    """Manages YouTube OAuth and video uploads."""

    def __init__(self):
        self._credentials = None
        self._load_token()
        logger.info(f"✅ YouTubeService initialized (authenticated: {self.is_authenticated})")

    @property
    def is_authenticated(self) -> bool:
        """Check if we have valid credentials."""
        return self._credentials is not None and self._credentials.valid

    def _load_token(self):
        """Load saved OAuth token from disk."""
        try:
            if os.path.exists(TOKEN_FILE):
                from google.oauth2.credentials import Credentials
                self._credentials = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
                if self._credentials and self._credentials.expired and self._credentials.refresh_token:
                    from google.auth.transport.requests import Request
                    self._credentials.refresh(Request())
                    self._save_token()
                    logger.info("🔄 YouTube token refreshed")
        except Exception as e:
            logger.warning(f"⚠️ Could not load YouTube token: {e}")
            self._credentials = None

    def _save_token(self):
        """Save OAuth token to disk."""
        try:
            os.makedirs(os.path.dirname(TOKEN_FILE), exist_ok=True)
            with open(TOKEN_FILE, 'w') as f:
                f.write(self._credentials.to_json())
            logger.info("💾 YouTube token saved")
        except Exception as e:
            logger.error(f"❌ Could not save token: {e}")

    def get_auth_url(self) -> str:
        """Generate OAuth authorization URL for user consent."""
        from google_auth_oauthlib.flow import Flow

        # Use the .env credentials for web-compatible redirect
        client_id = os.getenv("GOOGLE_CLIENT_ID", "")
        client_secret = os.getenv("GOOGLE_CLIENT_SECRET", "")
        redirect_uri = os.getenv("GOOGLE_REDIRECT_URI", "")

        if client_id and client_secret and redirect_uri:
            # Web OAuth flow
            client_config = {
                "web": {
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [redirect_uri],
                }
            }
            flow = Flow.from_client_config(client_config, SCOPES, redirect_uri=redirect_uri)
        elif os.path.exists(CLIENT_SECRETS_FILE):
            # Installed app flow (fallback)
            flow = Flow.from_client_secrets_file(
                CLIENT_SECRETS_FILE, SCOPES,
                redirect_uri="urn:ietf:wg:oauth:2.0:oob"
            )
        else:
            return ""

        auth_url, _ = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true',
            prompt='consent'
        )
        return auth_url

    async def handle_callback(self, code: str) -> bool:
        """Exchange authorization code for tokens."""
        try:
            from google_auth_oauthlib.flow import Flow

            client_id = os.getenv("GOOGLE_CLIENT_ID", "")
            client_secret = os.getenv("GOOGLE_CLIENT_SECRET", "")
            redirect_uri = os.getenv("GOOGLE_REDIRECT_URI", "")

            if client_id and client_secret and redirect_uri:
                client_config = {
                    "web": {
                        "client_id": client_id,
                        "client_secret": client_secret,
                        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                        "token_uri": "https://oauth2.googleapis.com/token",
                        "redirect_uris": [redirect_uri],
                    }
                }
                flow = Flow.from_client_config(client_config, SCOPES, redirect_uri=redirect_uri)
            elif os.path.exists(CLIENT_SECRETS_FILE):
                flow = Flow.from_client_secrets_file(
                    CLIENT_SECRETS_FILE, SCOPES,
                    redirect_uri="urn:ietf:wg:oauth:2.0:oob"
                )
            else:
                return False

            flow.fetch_token(code=code)
            self._credentials = flow.credentials
            self._save_token()
            logger.info("✅ YouTube OAuth complete — tokens saved")
            return True
        except Exception as e:
            logger.error(f"❌ OAuth callback failed: {e}")
            return False

    async def upload_video(self, file_path: str, title: str, description: str,
                           tags: list = None, privacy: str = "unlisted") -> Optional[Dict]:
        """Upload a video to YouTube."""
        if not self.is_authenticated:
            logger.error("❌ Not authenticated with YouTube")
            return None

        if not os.path.exists(file_path):
            logger.error(f"❌ Video file not found: {file_path}")
            return None

        try:
            from googleapiclient.discovery import build
            from googleapiclient.http import MediaFileUpload

            youtube = build("youtube", "v3", credentials=self._credentials)

            body = {
                "snippet": {
                    "title": title[:100],
                    "description": description[:5000],
                    "tags": tags or [],
                    "categoryId": "22",  # People & Blogs
                    "defaultLanguage": "hi",
                    "defaultAudioLanguage": "hi",
                },
                "status": {
                    "privacyStatus": privacy,
                    "selfDeclaredMadeForKids": False,
                    "madeForKids": False,
                }
            }

            media = MediaFileUpload(
                file_path, chunksize=1024 * 1024 * 8,  # 8MB chunks
                resumable=True, mimetype="video/mp4"
            )

            request = youtube.videos().insert(
                part="snippet,status",
                body=body,
                media_body=media
            )

            # Execute upload with resumable handling
            response = None
            while response is None:
                status, response = request.next_chunk()
                if status:
                    progress = int(status.progress() * 100)
                    logger.info(f"  📤 Upload progress: {progress}%")

            video_id = response.get("id", "")
            video_url = f"https://youtu.be/{video_id}"
            logger.info(f"✅ Uploaded to YouTube: {video_url}")

            return {
                "youtube_id": video_id,
                "youtube_url": video_url,
                "title": title,
                "privacy": privacy,
            }

        except Exception as e:
            logger.error(f"❌ YouTube upload failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None

    def get_status(self) -> Dict:
        """Get YouTube connection status."""
        return {
            "authenticated": self.is_authenticated,
            "token_exists": os.path.exists(TOKEN_FILE),
            "client_secrets_exists": os.path.exists(CLIENT_SECRETS_FILE),
        }


# Singleton
youtube_service = YouTubeService()
