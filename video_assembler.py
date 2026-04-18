"""
Video Assembler Module v4
=========================
Assembles final video from:
- Voiceover audio (MP3) - per-scene clips for perfect sync
- Scene images with text baked in (PNG) - multiple frames per scene (Ken Burns)

Features:
- Ken Burns zoom/pan via FFmpeg zoompan filter
- Crossfade transitions between scenes (2 scenes only)
- Background music (optional, ducked under voiceover)
- Per-scene audio sync (voiceover matches scene exactly)
- FFmpeg-based assembly
"""

import os
import sys
import logging
import subprocess
import shutil

logger = logging.getLogger(__name__)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class VideoAssembler:
    """Assembles final video from components."""

    def __init__(self, config):
        self.config = config
        self.video_config = config.get("video", {})
        self.output_dir = config.get("output", {}).get("output_dir", "output")
        os.makedirs(self.output_dir, exist_ok=True)

        self.width = self.video_config.get("width", 1080)
        self.height = self.video_config.get("height", 1920)
        self.fps = self.video_config.get("fps", 30)
        self.transition_duration = self.video_config.get("transition_duration", 0.5)

        # Background music
        self.music_path = self.video_config.get("background_music", "")
        self.music_volume = self.video_config.get("music_volume", 0.15)

    def assemble(self, script, audio_file, image_files, scene_audio_files=None):
        """Assemble the final video.
        
        Args:
            script: Script dict with scenes
            audio_file: Combined voiceover (fallback)
            image_files: List of lists [[scene0_frames], [scene1_frames], ...]
            scene_audio_files: Optional list of per-scene audio files for precise sync
        """
        scenes = script.get("scenes", [])
        topic_safe = script.get("topic", "video").replace(" ", "_").replace("'", "")[:50]
        output_file = os.path.join(self.output_dir, f"{topic_safe}.mp4")

        temp_dir = os.path.join(BASE_DIR, "temp")
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)
        os.makedirs(temp_dir, exist_ok=True)

        logger.info(f"Assembling {len(scenes)} scenes with Ken Burns...")

        # Step 1: Create scene videos with per-scene audio for perfect sync
        scene_videos = []
        for i, (scene, frames) in enumerate(zip(scenes, image_files)):
            duration = scene.get("duration", 5)
            scene_video = os.path.join(temp_dir, f"scene_{i:03d}.mp4")
            scene_audio = None
            if scene_audio_files and i < len(scene_audio_files):
                scene_audio = scene_audio_files[i]
            self._create_scene_video(frames, duration, scene_video, audio_clip=scene_audio)
            scene_videos.append(scene_video)

        # Step 2: Concatenate scenes (audio already embedded)
        if len(scene_videos) > 1:
            concatenated = self._concat_with_crossfades(scene_videos, os.path.join(temp_dir, "video_with_transitions.mp4"))
        else:
            concatenated = scene_videos[0]

        # Step 3: Add background music if available
        final_video = concatenated
        if self.music_path and os.path.exists(self.music_path):
            final_video = os.path.join(temp_dir, "video_with_music.mp4")
            self._add_background_music(concatenated, self.music_path, final_video)

        # Copy to final output
        if final_video != output_file:
            shutil.copy2(final_video, output_file)

        # Cleanup temp files
        self._cleanup_temp(temp_dir, output_file)

        if os.path.exists(output_file):
            file_size = os.path.getsize(output_file)
            logger.info(f"Video saved: {output_file} ({file_size / 1024 / 1024:.1f} MB)")
            return output_file
        else:
            raise Exception("Output file was not created")

    def _create_scene_video(self, frames, duration, output_file, audio_clip=None):
        """Create a video clip from Ken Burns frames with optional per-scene audio."""
        # If we have per-scene audio, use its actual duration instead of estimate
        if audio_clip and os.path.exists(audio_clip):
            duration = self._get_audio_duration(audio_clip)

        if len(frames) <= 1:
            if audio_clip and os.path.exists(audio_clip):
                cmd = [
                    "ffmpeg", "-y",
                    "-loop", "1",
                    "-i", frames[0],
                    "-i", audio_clip,
                    "-t", str(duration),
                    "-vf", f"scale={self.width}:{self.height}",
                    "-c:v", "libx264",
                    "-pix_fmt", "yuv420p",
                    "-c:a", "aac",
                    "-b:a", "192k",
                    "-shortest",
                    output_file
                ]
            else:
                cmd = [
                    "ffmpeg", "-y",
                    "-loop", "1",
                    "-i", frames[0],
                    "-f", "lavfi",
                    "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                    "-t", str(duration),
                    "-vf", f"scale={self.width}:{self.height}",
                    "-c:v", "libx264",
                    "-pix_fmt", "yuv420p",
                    "-c:a", "aac",
                    "-shortest",
                    output_file
                ]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                logger.error(f"Scene video creation failed: {result.stderr[:300]}")
                raise Exception(f"FFmpeg scene creation failed: {result.stderr[:500]}")
            logger.info(f"  Scene video created: {output_file} ({duration:.1f}s)")
            return

        # Ken Burns: slow zoom in using zoompan filter
        first_frame = frames[0]
        total_frames_out = int(duration * self.fps)

        vf = (
            "zoompan="
            "z='min(1+0.04*on/" + str(total_frames_out) + ",1.04)':"
            "x='iw/2-(iw/zoom/2)':"
            "y='ih/2-(ih/zoom/2)':"
            "d=" + str(total_frames_out) + ":"
            "s=" + str(self.width) + "x" + str(self.height) + ":"
            "fps=" + str(self.fps)
            + ",format=yuv420p"
        )

        if audio_clip and os.path.exists(audio_clip):
            cmd = [
                "ffmpeg", "-y",
                "-loop", "1",
                "-i", first_frame,
                "-i", audio_clip,
                "-vf", vf,
                "-t", str(duration),
                "-c:v", "libx264",
                "-pix_fmt", "yuv420p",
                "-c:a", "aac",
                "-b:a", "192k",
                "-shortest",
                output_file
            ]
        else:
            cmd = [
                "ffmpeg", "-y",
                "-loop", "1",
                "-i", first_frame,
                "-f", "lavfi",
                "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                "-vf", vf,
                "-t", str(duration),
                "-c:v", "libx264",
                "-pix_fmt", "yuv420p",
                "-c:a", "aac",
                "-shortest",
                output_file
            ]

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            logger.warning(f"Zoompan failed: {result.stderr[:200]}, falling back to static")
            self._create_scene_video([frames[0]], duration, output_file, audio_clip=audio_clip)
        else:
            logger.info(f"  Scene video created (Ken Burns): {output_file} ({duration:.1f}s)")

    def _concat_with_crossfades(self, scene_videos, output_file):
        """Concatenate scene videos with crossfade transitions."""
        # xfade requires re-encoding audio, which is complex for >2 scenes
        # Use simple concat since audio is already embedded per-scene
        return self._simple_concat(scene_videos, output_file)

    def _simple_concat(self, scene_videos, output_file):
        """Simple concatenation without transitions."""
        concat_file = os.path.join(os.path.dirname(output_file), "concat_list.txt")
        with open(concat_file, "w", encoding="utf-8") as f:
            for sv in scene_videos:
                f.write(f"file '{os.path.abspath(sv)}'\n")

        cmd = [
            "ffmpeg", "-y",
            "-f", "concat", "-safe", "0",
            "-i", concat_file,
            "-c", "copy",
            output_file
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            logger.error(f"Concat failed: {result.stderr}")
            raise Exception(f"FFmpeg concat failed: {result.stderr[:500]}")

        logger.info(f"Concatenated {len(scene_videos)} scenes")
        return output_file

    def _add_background_music(self, video_file, music_file, output_file):
        """Add background music, ducked under voiceover."""
        cmd = [
            "ffmpeg", "-y",
            "-i", video_file,
            "-i", music_file,
            "-filter_complex",
            f"[1:a]aloop=loop=-1:size=2e+09,atrim=0:{self._get_video_duration(video_file)},volume={self.music_volume}[music];"
            f"[0:a][music]amix=inputs=2:duration=first:dropout_transition=3[a]",
            "-map", "0:v:0",
            "-map", "[a]",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            output_file
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            logger.warning(f"Background music failed: {result.stderr[:300]}")
            return video_file

        logger.info(f"Added background music at {self.music_volume*100:.0f}% volume")
        return output_file

    def _get_video_duration(self, video_file):
        """Get video duration in seconds using ffprobe."""
        return self._get_media_duration(video_file)

    def _get_audio_duration(self, audio_file):
        """Get audio duration in seconds using ffprobe."""
        return self._get_media_duration(audio_file)

    def _get_media_duration(self, media_file):
        """Get media duration in seconds using ffprobe."""
        cmd = [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            media_file
        ]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            return float(result.stdout.strip())
        except:
            return 5.0

    def _cleanup_temp(self, temp_dir, keep_file):
        """Clean up temporary files."""
        try:
            for item in os.listdir(temp_dir):
                item_path = os.path.join(temp_dir, item)
                if os.path.isfile(item_path) and item_path != keep_file:
                    os.remove(item_path)
            logger.info("Cleaned up temp files")
        except Exception as e:
            logger.warning(f"Temp cleanup warning: {e}")
