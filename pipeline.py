"""
AI Video Factory - Main Pipeline
================================
Generates complete short-form videos (YouTube Shorts / TikTok) from a topic.

Pipeline:
  1. Topic Selection → Pick or research a topic
  2. Script Generation → Write engaging script with validation
  3. Voiceover → Text-to-speech with Edge TTS (free)
  4. Visuals → Generate images with Ken Burns frames + karaoke subtitles
  5. Assembly → Combine audio + visuals + subtitles + crossfades + music
  6. Output → Save final video ready for upload

Usage:
  python pipeline.py
  python pipeline.py --topic "10 Mind-Blowing Space Facts"
  python pipeline.py --auto  # Auto-pick topic
  python pipeline.py --list-topics
"""

import os
import sys
import json
import argparse
import logging
from datetime import datetime

# Setup paths - use relative to this file
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from scripts.topic_selector import TopicSelector
from scripts.script_writer import ScriptWriter
from scripts.voiceover import VoiceoverGenerator
from scripts.visual_generator import VisualGenerator
from scripts.video_assembler import VideoAssembler
from scripts.analytics import AnalyticsTracker
from scripts.stock_images import StockImageFetcher

# Setup logging
LOG_DIR = os.path.join(BASE_DIR, "logs")
os.makedirs(LOG_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(os.path.join(LOG_DIR, "pipeline.log")),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


def load_config():
    """Load configuration."""
    config_path = os.path.join(BASE_DIR, "config", "config.json")
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def resolve_paths(config):
    """Resolve all output paths relative to BASE_DIR if they aren't absolute."""
    output = config.get("output", {})
    for key in ["base_dir", "output_dir", "voiceover_dir", "images_dir"]:
        path = output.get(key, "")
        if path and not os.path.isabs(path):
            output[key] = os.path.join(BASE_DIR, path)
    config["output"] = output
    return config


def run_pipeline(topic=None, auto=False, script_json=None):
    """Run the full video generation pipeline."""
    config = load_config()
    config = resolve_paths(config)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_id = f"video_{timestamp}"

    logger.info("=" * 60)
    logger.info(f"  AI VIDEO FACTORY - Run: {run_id}")
    logger.info("=" * 60)

    results = {
        "run_id": run_id,
        "timestamp": timestamp,
        "steps": {},
        "success": False,
        "output_file": None
    }

    try:
        # Step 1: Topic Selection
        logger.info("\n[1/5] Selecting topic...")
        selector = TopicSelector(config)
        if topic:
            selected_topic = topic
        elif auto:
            selected_topic = selector.auto_select()
        else:
            selected_topic = selector.get_default_topic()

        logger.info(f"  Topic: {selected_topic}")
        results["steps"]["topic"] = selected_topic

        # Step 2: Script Generation or use provided script
        logger.info("\n[2/5] Getting script...")
        if script_json:
            script = script_json
            if "estimated_duration" not in script:
                script["estimated_duration"] = sum(s.get("duration", 5) for s in script["scenes"])
            if "word_count" not in script:
                script["word_count"] = sum(len(s.get("text", "").split()) for s in script["scenes"])
            if "style" not in script:
                script["style"] = "custom"
            logger.info(f"  Using custom script: {len(script['scenes'])} scenes")
        else:
            writer = ScriptWriter(config)
            script = writer.generate(selected_topic)
        logger.info(f"  Script length: {len(script['scenes'])} scenes")
        logger.info(f"  Estimated duration: {script['estimated_duration']}s")
        logger.info(f"  Word count: {script['word_count']}")
        logger.info(f"  Generation style: {script.get('style', 'unknown')}")
        results["steps"]["script"] = script

        # Step 3: Voiceover
        logger.info("\n[3/5] Generating voiceover...")
        voice_gen = VoiceoverGenerator(config)
        audio_file, scene_audio_files = voice_gen.generate(script)
        logger.info(f"  Audio saved: {audio_file}")
        logger.info(f"  Per-scene clips: {sum(1 for f in scene_audio_files if f)}/{len(scene_audio_files)}")
        results["steps"]["audio_file"] = audio_file
        results["steps"]["scene_audio"] = scene_audio_files

        # Step 4: Visuals
        logger.info("\n[4/5] Generating visuals...")
        visual_gen = VisualGenerator(config)

        stock_fetcher = StockImageFetcher(config)
        stock_images = []
        
        logger.info("  Fetching scene-specific stock images...")
        for i, scene in enumerate(script["scenes"]):
            scene_text = scene.get("text", "")
            # Put scene_text first so stock_images.py extracts keywords from the scene primarily
            search_query = f"{scene_text} {selected_topic}"
            prefix = f"scene_{i:03d}"
            
            scene_imgs = stock_fetcher.fetch_for_topic(search_query, count=1, prefix=prefix)
            if scene_imgs:
                stock_images.append(scene_imgs[0])
                logger.info(f"    Scene {i+1}: Found image using specific scene text")
            else:
                # Fallback to the main topic
                fallback = stock_fetcher.fetch_for_topic(selected_topic, count=1, prefix=prefix)
                if fallback:
                    stock_images.append(fallback[0])
                    logger.info(f"    Scene {i+1}: Used topic fallback")
                else:
                    stock_images.append(None)
                    logger.info(f"    Scene {i+1}: No image found, will use gradient")

        if any(stock_images):
            logger.info(f"  Setting {len(stock_images)} stock images for scenes")
            visual_gen.set_stock_images(stock_images)
        else:
            logger.info("  No stock images available, using generated backgrounds")

        image_files = visual_gen.generate(script)
        total_frames = sum(len(frames) for frames in image_files)
        logger.info(f"  Generated {len(image_files)} scenes, {total_frames} frames total")
        results["steps"]["images"] = image_files

        # Step 5: Video Assembly
        logger.info("\n[5/5] Assembling video...")
        assembler = VideoAssembler(config)
        output_file = assembler.assemble(script, audio_file, image_files, scene_audio_files=scene_audio_files)
        logger.info(f"  Video saved: {output_file}")
        results["steps"]["output_file"] = output_file
        results["output_file"] = output_file
        results["success"] = True

        # Log success
        logger.info("\n" + "=" * 60)
        logger.info(f"  VIDEO COMPLETE: {output_file}")
        logger.info("=" * 60)

    except Exception as e:
        logger.error(f"\nPipeline failed: {e}", exc_info=True)
        results["error"] = str(e)

    # Save run results
    results_file = os.path.join(LOG_DIR, f"{run_id}_results.json")
    with open(results_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, default=str)

    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AI Video Factory Pipeline")
    parser.add_argument("--topic", type=str, help="Specific topic for the video")
    parser.add_argument("--auto", action="store_true", help="Auto-select topic")
    parser.add_argument("--list-topics", action="store_true", help="List available topics")
    parser.add_argument("--script", type=str, help="Path to JSON script file or inline JSON string")
    args = parser.parse_args()

    script_json = None
    if args.script:
        if os.path.exists(args.script):
            with open(args.script, "r", encoding="utf-8") as f:
                script_json = json.load(f)
        else:
            script_json = json.loads(args.script)

    if args.list_topics:
        config = load_config()
        selector = TopicSelector(config)
        topics = selector.get_available_topics()
        print("\nAvailable topics:")
        for i, t in enumerate(topics, 1):
            print(f"  {i}. {t}")
        print()
    else:
        results = run_pipeline(topic=args.topic, auto=args.auto, script_json=script_json)
        if results["success"]:
            print(f"\nDone! Video saved to: {results['output_file']}")
        else:
            print(f"\nFailed: {results.get('error', 'Unknown error')}")
            sys.exit(1)
