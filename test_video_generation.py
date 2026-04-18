#!/usr/bin/env python3
"""
Test script for video generation.
Generates a sample AI video from a test prompt.
"""

import json
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scripts.video_generator import VideoGenerator

# Sample script for testing
TEST_SCRIPT = {
    "scenes": [
        {
            "type": "hook",
            "text": "A serene mountain landscape at sunset with clouds moving slowly across the sky",
            "duration": 3
        }
    ]
}

def main():
    print("=" * 60)
    print("AI Video Generator Test")
    print("=" * 60)
    
    # Load config
    with open("config/config.json", "r") as f:
        config = json.load(f)
    
    # Ensure output directory exists
    os.makedirs("videos", exist_ok=True)
    
    # Initialize generator
    print("\n[1/3] Initializing VideoGenerator...")
    generator = VideoGenerator(config)
    
    # Generate video
    print("\n[2/3] Generating AI video...")
    print("    Prompt: 'A serene mountain landscape at sunset'")
    print("    Model: ModelScope Text-to-Video (damo-vilab/text-to-video-ms-1.7b)")
    print("    This will download ~10GB of model weights on first run...")
    print("-" * 60)
    
    video_files = generator.generate(TEST_SCRIPT)
    
    # Report results
    print("\n" + "=" * 60)
    print("[3/3] Results:")
    print("=" * 60)
    
    if video_files:
        for i, video_path in enumerate(video_files):
            if video_path and os.path.exists(video_path):
                size_mb = os.path.getsize(video_path) / (1024 * 1024)
                print(f"  [OK] Video {i+1}: {video_path}")
                print(f"    Size: {size_mb:.2f} MB")
                print(f"    Duration: ~2 seconds (16 frames @ 8fps)")
            else:
                print(f"  [FAIL] Video {i+1}: Failed or file not found")
        print("\n[SUCCESS] Video generation complete!")
        print(f"   Check the output in: {os.path.abspath('videos/')}")
    else:
        print("  [FAIL] No videos generated")
        print("\n  Possible issues:")
        print("  - Dependencies not installed (run: pip install -r requirements-video.txt)")
        print("  - Not enough disk space (~10GB needed for model)")
        print("  - Model download interrupted")
    
    print("=" * 60)

if __name__ == "__main__":
    main()
