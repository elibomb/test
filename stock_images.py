"""
Stock Image Fetcher Module
===========================
Fetches relevant stock images from free sources for video backgrounds.
Supports Pexels (free API) and Unsplash (free API).
"""

import os
import random
import logging
import requests

logger = logging.getLogger(__name__)


class StockImageFetcher:
    """Fetches stock images for video backgrounds."""

    def __init__(self, config):
        self.config = config
        self.visual_config = config.get("visuals", {})
        base_dir = config.get("output", {}).get("images_dir", "images")
        self.images_dir = base_dir if os.path.isabs(base_dir) else os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), base_dir
        )
        os.makedirs(self.images_dir, exist_ok=True)

        self.pexels_key = self.visual_config.get("pexels_api_key", "")
        self.unsplash_key = self.visual_config.get("unsplash_access_key", "")

    def fetch_for_topic(self, topic, count=10, prefix="stock"):
        """Fetch relevant images for a topic."""
        # Extract keywords from topic
        keywords = self._extract_keywords(topic)

        # Try Pexels first
        if self.pexels_key:
            images = self._fetch_pexels(keywords, count)
            if images:
                return self._download_images(images, prefix)

        # Try Unsplash
        if self.unsplash_key:
            images = self._fetch_unsplash(keywords, count)
            if images:
                return self._download_images(images, prefix)

        # Fallback: return None (use gradient backgrounds)
        logger.warning("No stock image API keys configured. Using gradient backgrounds.")
        return None

    def _extract_keywords(self, topic):
        """Extract search keywords from topic."""
        # Remove common filler words
        stop_words = {
            "the", "a", "an", "and", "or", "but", "in", "on", "at", "to",
            "for", "of", "with", "by", "from", "is", "are", "was", "were",
            "you", "don't", "didn't", "that", "this", "these", "those",
            "what", "who", "how", "why", "when", "where", "which",
            "10", "7", "5", "8", "6", "9", "mind-blowing", "blowing",
            "facts", "you", "didn't", "know", "that", "sound", "fake",
            "but", "are", "real", "things", "never", "told", "about",
            "will", "change", "your", "perspective", "forever"
        }

        words = topic.lower().replace("-", " ").split()
        keywords = [w for w in words if w not in stop_words and len(w) > 2]

        # Add related terms based on topic category
        topic_lower = topic.lower()
        if any(w in topic_lower for w in ["space", "planet", "moon", "star", "sun", "galaxy"]):
            keywords.extend(["space", "galaxy", "nebula", "stars", "cosmos"])
        elif any(w in topic_lower for w in ["history", "historical", "ancient"]):
            keywords.extend(["ancient", "history", "historical", "old"])
        elif any(w in topic_lower for w in ["animal", "animals", "wildlife"]):
            keywords.extend(["wildlife", "animals", "nature"])
        elif any(w in topic_lower for w in ["tech", "technology", "ai", "computer"]):
            keywords.extend(["technology", "computer", "digital", "cyber"])
        elif any(w in topic_lower for w in ["money", "finance", "rich", "business"]):
            keywords.extend(["money", "business", "finance", "wealth"])

        # Remove duplicates while preserving order
        seen = set()
        unique_keywords = []
        for k in keywords:
            # strip punctuation from start/end
            clean_k = "".join(c for c in k if c.isalnum())
            if clean_k and clean_k not in seen and clean_k not in stop_words and len(clean_k) > 3:
                seen.add(clean_k)
                unique_keywords.append(clean_k)
        
        # Sort by length to get more specific/rare words rather than generic ones, but keep first 1-2 words if they are subject
        # Actually, let's just sort all unique keywords by length descending
        sorted_keywords = sorted(unique_keywords, key=len, reverse=True)

        return sorted_keywords[:4]  # Limit to 4 specific keywords

    def _fetch_pexels(self, keywords, count):
        """Fetch images from Pexels API."""
        images = []
        query = " ".join(keywords) if keywords else "interesting"

        url = "https://api.pexels.com/v1/search"
        headers = {"Authorization": self.pexels_key}
        params = {
            "query": query,
            "per_page": count,
            "orientation": "portrait",  # 9:16 for Shorts/TikTok
            "size": "large"
        }

        try:
            response = requests.get(url, headers=headers, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                for photo in data.get("photos", []):
                    # Get the large portrait version
                    img_url = photo.get("src", {}).get("large") or photo.get("src", {}).get("original")
                    if img_url:
                        images.append(img_url)

            if images:
                logger.info(f"Pexels: Found {len(images)} images for '{query}'")
                return images
        except Exception as e:
            logger.warning(f"Pexels fetch failed: {e}")

        return []

    def _fetch_unsplash(self, keywords, count):
        """Fetch images from Unsplash API."""
        images = []
        query = " ".join(keywords) if keywords else "interesting"

        url = "https://api.unsplash.com/search/photos"
        params = {
            "query": query,
            "per_page": count,
            "orientation": "portrait",
            "client_id": self.unsplash_key
        }

        try:
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                for result in data.get("results", []):
                    img_url = result.get("urls", {}).get("regular")
                    if img_url:
                        images.append(img_url)

            if images:
                logger.info(f"Unsplash: Found {len(images)} images for '{query}'")
                return images
        except Exception as e:
            logger.warning(f"Unsplash fetch failed: {e}")

        return []

    def _download_images(self, urls, prefix="stock"):
        """Download images to local directory."""
        downloaded = []
        for i, url in enumerate(urls):
            try:
                response = requests.get(url, timeout=10)
                if response.status_code == 200:
                    filename = f"{prefix}_{i:03d}.jpg"
                    filepath = os.path.join(self.images_dir, filename)
                    with open(filepath, "wb") as f:
                        f.write(response.content)
                    downloaded.append(filepath)
                    logger.info(f"  Downloaded: {filepath}")
            except Exception as e:
                logger.warning(f"  Failed to download {url}: {e}")

        return downloaded
