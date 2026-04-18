import json
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scripts.video_generator import VideoGenerator

# Your custom scenes
MY_SCRIPT = {
    "scenes": [
        {
            "type": "cinematic",
            "text": "1 naked girl, blonde long hair, bed, bedroom, lingerie, high detail, soft light",
            "duration": 5
        }
    ]
}

def main():
    # Load config
    with open("config/config.json", "r") as f:
        config = json.load(f)
    
    # Initialize and generate
    generator = VideoGenerator(config)
    video_files = generator.generate(MY_SCRIPT)
    
    # Report results
    for path in video_files:
        if path and os.path.exists(path):
            print(f"[OK] Video saved: {path}")

if __name__ == "__main__":
    main()
