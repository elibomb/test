"""
Voiceover Generator Module
==========================
Generates voiceover audio from script text.
Uses Edge TTS (free, unlimited, high quality).
Generates both a combined audio file and per-scene clips for precise sync.
"""

import os
import sys
import asyncio
import logging

logger = logging.getLogger(__name__)


class VoiceoverGenerator:
    """Generates voiceover audio using Edge TTS."""

    def __init__(self, config):
        self.config = config
        self.voice_config = config.get("voice", {})
        self.output_dir = config.get("output", {}).get("voiceover_dir", "voiceover")
        os.makedirs(self.output_dir, exist_ok=True)

    def generate(self, script):
        """Generate voiceover for all scenes. Returns (combined_file, per_scene_files)."""
        scenes = script.get("scenes", [])
        voice = self.voice_config.get("voice", "en-US-GuyNeural")
        rate = self.voice_config.get("rate", "+10%")
        volume = self.voice_config.get("volume", "+0%")

        topic_safe = script.get("topic", "video").replace(" ", "_")[:50]
        combined_file = os.path.join(self.output_dir, f"voiceover_{topic_safe}.mp3")

        # Generate per-scene audio files
        scene_files = []
        for i, scene in enumerate(scenes):
            text = scene.get("text", "")
            if not text.strip():
                scene_files.append(None)
                continue

            scene_file = os.path.join(self.output_dir, f"voiceover_scene_{i:03d}.mp3")
            try:
                asyncio.run(self._generate_audio(text, scene_file, voice, rate, volume))
                file_size = os.path.getsize(scene_file)
                if file_size < 1000:
                    logger.warning(f"Scene {i+1} audio too small ({file_size} bytes)")
                    scene_files.append(None)
                else:
                    scene_files.append(scene_file)
                    logger.info(f"  Scene {i+1} voiceover: {file_size / 1024:.1f} KB")
            except Exception as e:
                logger.warning(f"Scene {i+1} voiceover failed: {e}")
                scene_files.append(None)

        # Also generate combined file for fallback
        full_text = " ".join(scene["text"] for scene in scenes if scene.get("text"))
        try:
            asyncio.run(self._generate_audio(full_text, combined_file, voice, rate, volume))
            logger.info(f"Combined voiceover saved: {combined_file}")
        except Exception as e:
            logger.error(f"Combined voiceover failed: {e}")

        return combined_file, scene_files

    def generate_combined(self, script):
        """Legacy: generate only combined voiceover (for backward compat)."""
        scenes = script.get("scenes", [])
        voice = self.voice_config.get("voice", "en-US-GuyNeural")
        rate = self.voice_config.get("rate", "+10%")
        volume = self.voice_config.get("volume", "+0%")

        full_text = " ".join(scene["text"] for scene in scenes)
        logger.info(f"Generating voiceover: {len(full_text)} characters")

        topic_safe = script.get("topic", "video").replace(" ", "_")[:50]
        output_file = os.path.join(self.output_dir, f"voiceover_{topic_safe}.mp3")

        try:
            asyncio.run(self._generate_audio(full_text, output_file, voice, rate, volume))
            logger.info(f"Voiceover saved: {output_file}")

            file_size = os.path.getsize(output_file)
            logger.info(f"Audio file size: {file_size / 1024:.1f} KB")

            if file_size < 1000:
                raise Exception(f"Audio file too small ({file_size} bytes), generation may have failed")

            return output_file

        except Exception as e:
            logger.error(f"Voiceover generation failed: {e}")
            raise

    async def _generate_audio(self, text, output_file, voice, rate, volume):
        """Generate audio using edge-tts."""
        try:
            import edge_tts
        except ImportError:
            logger.info("Installing edge-tts...")
            import subprocess
            subprocess.check_call([sys.executable, "-m", "pip", "install", "edge-tts"])
            import edge_tts

        communicate = edge_tts.Communicate(text, voice, rate=rate, volume=volume)
        await communicate.save(output_file)
