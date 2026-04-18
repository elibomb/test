"""
Gemini Browser Script Generator v2
===================================
Uses Playwright to automate Gemini web interface directly.
Bypasses API quota issues by using the free web chat.
"""

import os
import re
import json
import time
import logging
from playwright.sync_api import sync_playwright

logger = logging.getLogger(__name__)


class GeminiBrowserGenerator:
    """Generates scripts using Gemini via browser automation."""

    def __init__(self, config):
        self.config = config
        self.video_config = config.get("video", {})
        self.channel_config = config.get("channel", {})
        self.duration = self.video_config.get("duration_seconds", 60)

    def generate(self, topic):
        """Generate a script by automating Gemini in the browser."""
        channel_name = self.channel_config.get("name", "AI Facts Daily")
        channel_niche = self.channel_config.get("niche", "interesting facts")

        prompt = (
            f"Write a script for a {self.duration}-second YouTube Short video about: {topic}\n\n"
            f"Requirements:\n"
            f"- Start with a HOOK that grabs attention in 3 seconds\n"
            f"- Include 5-8 specific, interesting facts or points\n"
            f"- Between facts, use COMPLETELY UNIQUE and natural transitions. DO NOT repeat cliches like 'here's where it gets crazy' or 'it doesn't stop there'\n"
            f"- Each fact should be 1-2 sentences, conversational\n"
            f"- End with a call to action (follow/subscribe)\n"
            f"- Total 120-150 words for natural voiceover\n"
            f"- Use simple language, no jargon\n"
            f"- Make it sound like a real person talking\n\n"
            f"Format as JSON:\n"
            '{"topic": "' + topic + '", "scenes": ['
            '{"type": "hook", "text": "...", "duration": 4}, '
            '{"type": "fact", "text": "...", "duration": 6, "fact_number": 1}, '
            '..., '
            '{"type": "cta", "text": "...", "duration": 3}'
            ']}'
            "\n\nReturn ONLY the JSON, nothing else."
        )

        logger.info("Launching browser to automate Gemini...")

        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=False,
                args=["--window-size=1280,900"]
            )
            context = browser.new_context(
                viewport={"width": 1280, "height": 900},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            page = context.new_page()

            try:
                # Navigate to Gemini app
                logger.info("Opening Gemini...")
                page.goto("https://gemini.google.com/app", wait_until="domcontentloaded", timeout=60000)
                time.sleep(5)

                # Handle cookie consent / "Accept all" button
                logger.info("Checking for cookie consent dialog...")
                accept_selectors = [
                    "button:has-text('Accept all')",
                    "button:has-text('Accept')",
                    "button:has-text('I agree')",
                    "[role='button']:has-text('Accept all')",
                    "div[role='button']:has-text('Accept all')",
                ]

                for selector in accept_selectors:
                    try:
                        btn = page.query_selector(selector)
                        if btn and btn.is_visible():
                            logger.info(f"Found accept button: {selector}")
                            btn.click()
                            time.sleep(3)
                            break
                    except:
                        continue

                # Wait for page to fully load
                time.sleep(5)

                # Take screenshot for debugging
                screenshot_path = os.path.join(
                    os.path.dirname(os.path.dirname(__file__)),
                    "logs", "gemini_loaded.png"
                )
                os.makedirs(os.path.dirname(screenshot_path), exist_ok=True)
                page.screenshot(path=screenshot_path)
                logger.info(f"Screenshot saved: {screenshot_path}")

                # Find the input field - Gemini uses a textarea
                input_el = None
                selectors = [
                    "textarea[placeholder]",
                    "textarea",
                    "[role='textbox']",
                    "[contenteditable='true']",
                    "div[contenteditable]",
                ]

                for selector in selectors:
                    try:
                        els = page.query_selector_all(selector)
                        for el in els:
                            if el.is_visible():
                                input_el = el
                                logger.info(f"Found input: {selector}")
                                break
                        if input_el:
                            break
                    except:
                        continue

                if not input_el:
                    # Try clicking in the center of the page
                    logger.info("Clicking center of page to reveal input...")
                    page.click("body", position={"x": 640, "y": 500})
                    time.sleep(3)
                    for selector in selectors:
                        try:
                            els = page.query_selector_all(selector)
                            for el in els:
                                if el.is_visible():
                                    input_el = el
                                    break
                            if input_el:
                                break
                        except:
                            continue

                if input_el:
                    logger.info("Typing prompt...")
                    input_el.click()
                    time.sleep(1)
                    input_el.fill(prompt)
                    time.sleep(2)

                    # Press Enter
                    page.keyboard.press("Enter")
                    logger.info("Sent prompt, waiting for response (up to 60s)...")

                    # Wait for response
                    time.sleep(20)

                    # Get response text
                    response_text = page.inner_text("body")
                    logger.info(f"Got response ({len(response_text)} chars)")

                    # Extract JSON
                    script = self._extract_json(response_text)
                    if script:
                        logger.info("Successfully extracted script!")
                        return script
                    else:
                        logger.warning("Could not extract JSON, saving raw response")
                        raw_file = os.path.join(
                            os.path.dirname(os.path.dirname(__file__)),
                            "logs", "gemini_raw_response.txt"
                        )
                        os.makedirs(os.path.dirname(raw_file), exist_ok=True)
                        with open(raw_file, "w", encoding="utf-8") as f:
                            f.write(response_text)
                        return None
                else:
                    logger.error("Could not find Gemini input field")
                    return None

            except Exception as e:
                logger.error(f"Browser automation failed: {e}")
                return None
            finally:
                browser.close()

    def _extract_json(self, text):
        """Extract JSON from response text using robust brace matching."""
        # Find "Gemini said" marker and extract everything after it
        if "Gemini said" in text:
            text = text.split("Gemini said", 1)[1]

        # Find all top-level JSON objects using brace depth matching
        depth = 0
        start = -1
        candidates = []

        for i, char in enumerate(text):
            if char == '{':
                if depth == 0:
                    start = i
                depth += 1
            elif char == '}':
                depth -= 1
                if depth == 0 and start != -1:
                    candidate = text[start:i+1]
                    candidates.append(candidate)
                    start = -1

        # Try each candidate, preferring ones with "scenes"
        for candidate in candidates:
            if '"scenes"' in candidate or '"topic"' in candidate:
                try:
                    parsed = json.loads(candidate)
                    if "scenes" in parsed:
                        return parsed
                except:
                    pass

        # If no candidate with "scenes" worked, try all candidates
        for candidate in candidates:
            try:
                parsed = json.loads(candidate)
                if isinstance(parsed, dict):
                    return parsed
            except:
                pass

        # Last resort: try to fix common JSON issues
        for candidate in candidates:
            try:
                # Remove any non-JSON trailing text
                cleaned = candidate.strip()
                parsed = json.loads(cleaned)
                return parsed
            except:
                # Try fixing common issues: trailing commas, unescaped quotes
                try:
                    # Remove trailing commas before } or ]
                    cleaned = re.sub(r',\s*([}\]])', r'\1', candidate)
                    parsed = json.loads(cleaned)
                    return parsed
                except:
                    pass

        return None


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    config_path = os.path.join(os.path.dirname(__file__), "..", "config", "config.json")
    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    generator = GeminiBrowserGenerator(config)
    script = generator.generate("10 Mind-Blowing Space Facts You Didn't Know")

    if script:
        print("\n=== GENERATED SCRIPT ===")
        print(json.dumps(script, indent=2))
    else:
        print("\nFailed to generate script via Gemini browser")
