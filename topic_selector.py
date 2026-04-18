"""
Topic Selector Module
=====================
Selects trending topics for video generation.
"""

import random
import logging

logger = logging.getLogger(__name__)


class TopicSelector:
    """Selects topics for video generation."""

    def __init__(self, config):
        self.config = config
        self.topics = self._load_topics()

    def _load_topics(self):
        """Load topic database."""
        return [
            # Facts & Trivia (evergreen, high engagement)
            "10 Mind-Blowing Space Facts You Didn't Know",
            "5 Ocean Mysteries Science Still Can't Explain",
            "The Weirdest Animals That Actually Exist",
            "7 Historical Events That Sound Fake But Are Real",
            "10 Psychological Tricks Your Brain Plays On You",
            "The Strangest Natural Phenomena on Earth",
            "8 Inventions That Changed the World Accidentally",
            "5 Places on Earth That Look Like Another Planet",
            "10 Facts About the Human Body That Will Shock You",
            "The Most Dangerous Roads in the World",
            "7 Ancient Technologies We Still Can't Replicate",
            "10 Coincidences That Are Hard to Believe",
            "The Deepest Places on Earth Nobody Has Explored",
            "8 Foods That Are Nothing Like You Think",
            "5 Scientific Discoveries That Shouldn't Be Possible",

            # Money & Business (high affiliate potential)
            "How I Made $1000 With AI in 30 Days",
            "7 Side Hustles You Can Start With Zero Money",
            "The Smartest Money Moves People in Their 20s Make",
            "5 Apps That Pay You Just For Using Them",
            "How Ordinary People Are Getting Rich With AI",

            # Tech & AI (trending, high CPM)
            "10 AI Tools That Feel Like Cheating",
            "5 Websites That Are Secretly Powered by AI",
            "The Dark Side of AI Nobody Talks About",
            "7 AI Tools That Will Replace Your Job",
            "What AI Will Look Like in 2030",

            # Health & Wellness (evergreen)
            "10 Health Myths You Still Believe",
            "5 Foods Doctors Say You Should Never Eat",
            "The Sleep Hack That Changed My Life",
            "8 Signs Your Body Is Trying to Tell You Something",
            "What Happens to Your Body When You Quit Sugar",
        ]

    def get_available_topics(self):
        """Return all available topics."""
        return self.topics

    def get_default_topic(self):
        """Return a random topic from the database."""
        topic = random.choice(self.topics)
        logger.info(f"Selected topic: {topic}")
        return topic

    def auto_select(self):
        """Auto-select a topic (future: integrate with trending APIs)."""
        # For now, same as random. Later: Google Trends, Reddit hot, etc.
        return self.get_default_topic()
