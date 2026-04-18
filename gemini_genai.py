"""
Gemini Script Generator using google-genai SDK
================================================
Uses the new Google GenAI SDK which may work even when the old SDK has quota issues.
"""

import os
import re
import json
import logging

logger = logging.getLogger(__name__)


def generate_script_with_gemini(topic, api_key, config):
    """Generate a script using the new google-genai SDK."""
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)

        video_config = config.get("video", {})
        channel_config = config.get("channel", {})
        duration = video_config.get("duration_seconds", 60)
        channel_name = channel_config.get("name", "AI Facts Daily")
        channel_niche = channel_config.get("niche", "interesting facts")

        prompt = f"""You are an expert viral short-form video scriptwriter. Write a script for a {duration}-second YouTube Short / TikTok video.

TOPIC: "{topic}"
CHANNEL: {channel_name} ({channel_niche})

CRITICAL REQUIREMENTS:
1. HOOK (first 3-4 seconds): Must be attention-grabbing, use curiosity gaps, bold claims, or surprising statements.
2. FACTS/POINTS: Include 5-8 specific, accurate, interesting facts. Each must be 1-2 sentences max. Use REAL information with specific details.
3. TRANSITIONS: Between facts, use completely unique, natural, and highly varied transitional hooks. DO NOT repeat the same phrases. Avoid cliches like "here's where it gets crazy" or "it doesn't stop there". Use story-driven segues.
4. CTA: End with a natural call-to-action
5. TONE: Conversational, energetic, like a real person talking to a friend
6. LANGUAGE: Simple words, short sentences. 12-year-old reading level.
7. TOTAL WORDS: 120-150 words total (for natural ~{duration} second voiceover)

Return ONLY valid JSON with this exact structure:
{{
  "topic": "{topic}",
  "scenes": [
    {{"type": "hook", "text": "attention-grabbing opening", "duration": 4}},
    {{"type": "fact", "text": "specific interesting fact", "duration": 6, "fact_number": 1}},
    {{"type": "fact", "text": "transition + fact", "duration": 6, "fact_number": 2}},
    {{"type": "cta", "text": "call to action", "duration": 3}}
  ]
}}

Make every fact SPECIFIC and SURPRISING. Give actual facts with real details, not vague statements."""

        logger.info("Generating script with Gemini (google-genai SDK)...")

        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.8,
                top_p=0.95,
            )
        )

        raw_text = response.text.strip()
        logger.info(f"Raw response ({len(raw_text)} chars): {raw_text[:200]}...")

        # Extract JSON
        script = _extract_json(raw_text)
        if script and "scenes" in script:
            script["estimated_duration"] = sum(s.get("duration", 5) for s in script["scenes"])
            script["word_count"] = sum(len(s.get("text", "").split()) for s in script["scenes"])
            script["style"] = "gemini_genai_sdk"

            # Ensure fact_number is set
            fact_count = 0
            for scene in script["scenes"]:
                if scene.get("type") == "fact":
                    fact_count += 1
                    scene["fact_number"] = fact_count

            logger.info(f"Gemini script: {len(script['scenes'])} scenes, "
                       f"{script['word_count']} words, ~{script['estimated_duration']}s")
            return script
        else:
            logger.warning(f"Could not extract valid JSON from response")
            logger.info(f"Response: {raw_text[:500]}")
            return None

    except Exception as e:
        logger.error(f"Gemini generation failed: {e}")
        return None


def _extract_json(text):
    """Extract JSON from response text."""
    # Try markdown code blocks
    import re
    json_match = re.search(r'```(?:json)?\s*({.*?})\s*```', text, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group(1))
        except:
            pass

    # Try direct JSON
    json_match = re.search(r'(\{.*"scenes".*\})', text, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group(1))
        except:
            pass

    # Try any JSON object
    brace_start = text.find('{')
    brace_end = text.rfind('}')
    if brace_start != -1 and brace_end != -1 and brace_end > brace_start:
        try:
            return json.loads(text[brace_start:brace_end+1])
        except:
            pass

    return None


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    config_path = os.path.join(os.path.dirname(__file__), "..", "config", "config.json")
    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    api_key = config.get("llm", {}).get("api_key", "")
    if not api_key:
        print("ERROR: No API key in config.json")
        exit(1)

    script = generate_script_with_gemini(
        "10 Mind-Blowing Space Facts You Didn't Know",
        api_key,
        config
    )

    if script:
        print("\n=== GENERATED SCRIPT ===")
        print(json.dumps(script, indent=2))
    else:
        print("\nFailed to generate script")
