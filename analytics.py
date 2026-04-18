"""
Analytics Tracker Module
========================
Tracks video performance metrics.
"""

import os
import json
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class AnalyticsTracker:
    """Tracks and logs video performance."""

    def __init__(self, config):
        self.config = config
        self.log_dir = os.path.join(config.get("output", {}).get("base_dir", "."), "logs")
        os.makedirs(self.log_dir, exist_ok=True)

    def log_video(self, video_info):
        """Log a generated video."""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "topic": video_info.get("topic", ""),
            "output_file": video_info.get("output_file", ""),
            "duration": video_info.get("duration", 0),
            "status": video_info.get("status", "generated"),
            "views": 0,
            "likes": 0,
            "comments": 0,
            "youtube_url": "",
            "tiktok_url": ""
        }

        # Append to tracking file
        tracking_file = os.path.join(self.log_dir, "video_tracker.json")
        if os.path.exists(tracking_file):
            with open(tracking_file, "r", encoding="utf-8") as f:
                try:
                    data = json.load(f)
                except:
                    data = []
        else:
            data = []

        data.append(entry)

        with open(tracking_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

        logger.info(f"Logged video: {entry['topic']}")
        return entry

    def update_metrics(self, video_file, views, likes, comments):
        """Update metrics for a video."""
        tracking_file = os.path.join(self.log_dir, "video_tracker.json")
        if not os.path.exists(tracking_file):
            return

        with open(tracking_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        for entry in data:
            if entry.get("output_file") == video_file:
                entry["views"] = views
                entry["likes"] = likes
                entry["comments"] = comments
                break

        with open(tracking_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
