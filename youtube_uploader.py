"""
YouTube Uploader Module
=======================
Uploads videos to YouTube as private with auto-generated metadata.
Uses YouTube Data API v3 with OAuth2.

Setup (one-time):
1. Go to https://console.cloud.google.com
2. Create a project or select existing
3. Enable "YouTube Data API v3"
4. Go to APIs & Services > Credentials
5. Create OAuth 2.0 Client ID (Desktop app)
6. Download the JSON as client_secret.json
7. Run: python youtube_uploader.py --auth
   This opens a browser for you to grant permission
8. The token is saved as youtube_token.json (keep it secret)

Usage:
    python youtube_uploader.py --video output.mp4 --topic "My Topic"
    python youtube_uploader.py --video output.mp4 --auto  # auto-generate metadata
    python youtube_uploader.py --auth  # re-authenticate
"""

import os
import sys
import json
import logging
import pickle
from datetime import datetime

logger = logging.getLogger(__name__)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CREDENTIALS_FILE = os.path.join(BASE_DIR, "config", "client_secret.json")
TOKEN_FILE = os.path.join(BASE_DIR, "config", "youtube_token.json")


class YouTubeUploader:
    """Uploads videos to YouTube with metadata."""

    SCOPES = [
        "https://www.googleapis.com/auth/youtube.upload",
        "https://www.googleapis.com/auth/youtube",
    ]

    def __init__(self, config=None):
        self.config = config or {}
        self.youtube = None

    def authenticate(self):
        """Run OAuth2 flow to get credentials."""
        from google_auth_oauthlib.flow import InstalledAppFlow

        if not os.path.exists(CREDENTIALS_FILE):
            print(f"\nERROR: OAuth credentials not found at:\n  {CREDENTIALS_FILE}")
            print("\nDownload from: https://console.cloud.google.com/apis/credentials")
            print("Create OAuth 2.0 Client ID > Desktop app > Download JSON")
            print(f"Save as: {CREDENTIALS_FILE}\n")
            return False

        flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, self.SCOPES)
        credentials = flow.run_local_server(port=0)

        # Save token
        with open(TOKEN_FILE, "wb") as f:
            pickle.dump(credentials, f)

        print(f"\nAuthentication successful! Token saved to:\n  {TOKEN_FILE}\n")
        self._build_service(credentials)
        return True

    def _get_credentials(self):
        """Load or refresh OAuth credentials."""
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow

        if os.path.exists(TOKEN_FILE):
            with open(TOKEN_FILE, "rb") as f:
                credentials = pickle.load(f)

            # Refresh if expired
            if credentials.expired and credentials.refresh_token:
                credentials.refresh(self._get_request())
                with open(TOKEN_FILE, "wb") as f:
                    pickle.dump(credentials, f)

            return credentials

        return None

    def _get_request(self):
        """Get a request object for token refresh."""
        from google.auth.transport.requests import Request
        return Request()

    def _build_service(self, credentials):
        """Build YouTube API service."""
        from googleapiclient.discovery import build
        self.youtube = build("youtube", "v3", credentials=credentials)

    def _ensure_authenticated(self):
        """Make sure we have valid credentials."""
        if self.youtube:
            return True

        credentials = self._get_credentials()
        if not credentials:
            print("\nNot authenticated. Run: python youtube_uploader.py --auth\n")
            return False

        self._build_service(credentials)
        return True

    def generate_metadata(self, topic, script=None):
        """Generate YouTube metadata from topic and optional script."""
        # Clean topic for title
        title = topic

        # Generate description
        description_lines = [
            f"{topic}",
            "",
            "🌿 Welcome to Minty Agent — AI-generated facts that actually make you smarter.",
            "",
        ]

        if script and script.get("scenes"):
            # Add key points from script
            facts = [s for s in script["scenes"] if s.get("type") == "fact"]
            if facts:
                description_lines.append("📌 In this video:")
                for i, fact in enumerate(facts[:5], 1):
                    text = fact.get("text", "")
                    # Clean up transition phrases
                    for prefix in ["But here's where it gets crazy.", "And it doesn't stop there.",
                                   "But wait, it gets even wilder.", "Here's the part that'll shock you.",
                                   "And this is my favorite one.", "But the last one is the craziest."]:
                        text = text.replace(prefix, "").strip()
                    if text:
                        description_lines.append(f"  {i}. {text}")
                description_lines.append("")

        description_lines.extend([
            "🔔 Subscribe for daily mind-blowing facts!",
            "",
            "#MintyAgent #Facts #DidYouKnow #AI",
        ])

        description = "\n".join(description_lines)

        # Generate tags
        tags = self._generate_tags(topic)

        return {
            "title": title,
            "description": description,
            "tags": tags,
            "category_id": "27",  # Education
            "privacy_status": "private",
        }

    def _generate_tags(self, topic):
        """Generate relevant tags from topic."""
        topic_lower = topic.lower()
        base_tags = [
            "minty agent",
            "facts",
            "did you know",
            "interesting facts",
            "mind blowing facts",
            "daily facts",
            "ai generated",
            "shorts",
            "youtube shorts",
            "learn something new",
        ]

        # Topic-specific tags
        if any(w in topic_lower for w in ["space", "planet", "moon", "star", "galaxy"]):
            base_tags.extend(["space facts", "astronomy", "universe", "nasa", "science"])
        elif any(w in topic_lower for w in ["ai", "technology", "tech", "robot"]):
            base_tags.extend(["ai facts", "technology", "artificial intelligence", "tech news"])
        elif any(w in topic_lower for w in ["money", "business", "rich", "hustle"]):
            base_tags.extend(["money facts", "business", "side hustle", "finance tips"])
        elif any(w in topic_lower for w in ["health", "body", "food", "sleep"]):
            base_tags.extend(["health facts", "wellness", "nutrition", "body facts"])
        elif any(w in topic_lower for w in ["history", "historical", "ancient"]):
            base_tags.extend(["history facts", "ancient history", "historical events"])
        elif any(w in topic_lower for w in ["ocean", "sea", "water", "mystery"]):
            base_tags.extend(["ocean facts", "sea mysteries", "ocean mysteries", "science"])
        elif any(w in topic_lower for w in ["animal", "animals", "wildlife"]):
            base_tags.extend(["animal facts", "wildlife", "nature", "weird animals"])
        elif any(w in topic_lower for w in ["psychology", "brain", "mind", "trick"]):
            base_tags.extend(["psychology facts", "brain tricks", "mind games", "psychology"])

        return base_tags[:30]  # YouTube max 500 chars for tags

    def upload(self, video_file, metadata):
        """Upload video to YouTube."""
        if not self._ensure_authenticated():
            return None

        from googleapiclient.http import MediaFileUpload

        body = {
            "snippet": {
                "title": metadata["title"],
                "description": metadata["description"],
                "tags": metadata["tags"],
                "categoryId": metadata["category_id"],
            },
            "status": {
                "privacyStatus": metadata["privacy_status"],
            },
        }

        media = MediaFileUpload(
            video_file,
            mimetype="video/mp4",
            resumable=True,
            chunksize=1024 * 1024  # 1MB chunks
        )

        logger.info(f"Uploading: {metadata['title']}")
        logger.info(f"Privacy: {metadata['privacy_status']}")

        request = self.youtube.videos().insert(
            part="snippet,status",
            body=body,
            media_body=media,
        )

        response = None
        while response is None:
            status, response = request.next_chunk()
            if status:
                logger.info(f"  Upload progress: {int(status.progress() * 100)}%")

        video_id = response["id"]
        video_url = f"https://www.youtube.com/watch?v={video_id}"
        logger.info(f"Uploaded successfully! ID: {video_id}")
        logger.info(f"Studio URL: https://studio.youtube.com/video/{video_id}")

        return {
            "video_id": video_id,
            "url": video_url,
            "studio_url": f"https://studio.youtube.com/video/{video_id}",
            "title": metadata["title"],
            "privacy": metadata["privacy_status"],
        }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="YouTube Uploader for Minty Agent")
    parser.add_argument("--auth", action="store_true", help="Run OAuth authentication")
    parser.add_argument("--video", type=str, help="Path to video file")
    parser.add_argument("--topic", type=str, help="Video topic (auto-generates metadata)")
    parser.add_argument("--auto", action="store_true", help="Auto-detect latest video in output/")
    parser.add_argument("--title", type=str, help="Custom title")
    parser.add_argument("--public", action="store_true", help="Upload as public instead of private")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    uploader = YouTubeUploader()

    if args.auth:
        uploader.authenticate()
        sys.exit(0)

    if not args.video and not args.auto:
        print("Usage: python youtube_uploader.py --video file.mp4 --topic 'My Topic'")
        print("       python youtube_uploader.py --auth")
        sys.exit(1)

    # Find video file
    video_file = args.video
    if args.auto and not video_file:
        output_dir = os.path.join(BASE_DIR, "output")
        files = sorted(
            [f for f in os.listdir(output_dir) if f.endswith(".mp4")],
            key=lambda f: os.path.getmtime(os.path.join(output_dir, f)),
            reverse=True
        )
        if files:
            video_file = os.path.join(output_dir, files[0])
            print(f"Latest video: {video_file}")
        else:
            print("No videos found in output/")
            sys.exit(1)

    if not os.path.exists(video_file):
        print(f"Video not found: {video_file}")
        sys.exit(1)

    # Generate or use custom metadata
    topic = args.topic or os.path.basename(video_file).replace("_", " ").replace(".mp4", "")
    metadata = uploader.generate_metadata(topic)

    if args.title:
        metadata["title"] = args.title
    if args.public:
        metadata["privacy_status"] = "public"

    print(f"\nTitle: {metadata['title']}")
    print(f"Privacy: {metadata['privacy_status']}")
    print(f"Tags: {', '.join(metadata['tags'][:10])}...")
    print()

    result = uploader.upload(video_file, metadata)
    if result:
        print(f"\n[OK] Uploaded!")
        print(f"   Video ID: {result['video_id']}")
        print(f"   Studio: {result['studio_url']}")
    else:
        print("\n[FAIL] Upload failed")
        sys.exit(1)
