"""
Script Writer Module v3 - Gemini-Powered with Validation
=========================================================
Generates engaging, factually accurate video scripts using Google Gemini.
Fallback chain: Browser Gemini → GenAI SDK → GenerativeAI SDK → Templates.
Includes word-by-word subtitle tokens and content validation.
"""

import random
import json
import re
import logging

logger = logging.getLogger(__name__)

PROFANITY_LIST = {
    "fuck", "shit", "bitch", "asshole", "damn", "hell", "crap",
    "bastard", "dick", "pussy", "nigga", "nigger", "faggot",
    "retard", "whore", "slut", "cunt", "piss",
}


def _generate_subtitle_tokens(text):
    """Split text into word-by-word subtitle tokens with timing estimates."""
    words = text.split()
    if not words:
        return []
    total_duration = max(1, len(words) * 0.35)
    per_word = total_duration / len(words)
    tokens = []
    current_time = 0
    for word in words:
        tokens.append({"word": word, "start": round(current_time, 2), "end": round(current_time + per_word, 2)})
        current_time += per_word
    return tokens


def _validate_script(script, min_words=80, max_words=200):
    """Validate generated script for quality."""
    issues = []
    if "scenes" not in script:
        issues.append("Missing 'scenes' key")
        return False, issues
    if len(script["scenes"]) < 3:
        issues.append(f"Too few scenes: {len(script['scenes'])} (need >= 3)")
    total_text = " ".join(s.get("text", "") for s in script["scenes"])
    word_count = len(total_text.split())
    if word_count < min_words:
        issues.append(f"Too short: {word_count} words (min {min_words})")
    if word_count > max_words:
        issues.append(f"Too long: {word_count} words (max {max_words})")
    lower_text = total_text.lower()
    found = [w for w in PROFANITY_LIST if w in lower_text]
    if found:
        issues.append(f"Profanity detected: {found}")
    has_hook = any(s.get("type") == "hook" for s in script["scenes"])
    if not has_hook:
        issues.append("No hook scene found")
    has_cta = any(s.get("type") == "cta" for s in script["scenes"])
    if not has_cta:
        issues.append("No CTA scene found")
    return len(issues) == 0, issues


class ScriptWriter:
    """Generates video scripts from topics using Gemini AI."""

    def __init__(self, config):
        self.config = config
        self.llm_config = config.get("llm", {})
        self.video_config = config.get("video", {})
        self.channel_config = config.get("channel", {})
        self.api_key = self.llm_config.get("api_key", "")

    def generate(self, topic):
        """Generate a complete script with scenes."""
        # Try browser-based Gemini first (no API key needed)
        result = self._generate_with_gemini_browser(topic)
        if result:
            ok, issues = _validate_script(result)
            if ok:
                return result
            logger.warning(f"Browser Gemini script failed validation: {issues}")

        # Try new GenAI SDK
        if self.api_key:
            result = self._generate_with_gemini_genai_sdk(topic)
            if result:
                ok, issues = _validate_script(result)
                if ok:
                    return result
                logger.warning(f"GenAI SDK script failed validation: {issues}")

        # Try older GenerativeAI SDK
        if self.api_key:
            result = self._generate_with_gemini_api(topic)
            if result:
                ok, issues = _validate_script(result)
                if ok:
                    return result
                logger.warning(f"GenerativeAI SDK script failed validation: {issues}")

        # Fallback to templates
        logger.warning("All Gemini methods failed. Using template fallback.")
        return self._generate_with_template(topic)

    def _generate_with_gemini_browser(self, topic):
        """Generate script using Gemini via browser automation."""
        try:
            from scripts.gemini_browser import GeminiBrowserGenerator
            generator = GeminiBrowserGenerator(self.config)
            script = generator.generate(topic)
            if script and "scenes" in script:
                script["estimated_duration"] = sum(s.get("duration", 5) for s in script["scenes"])
                script["word_count"] = sum(len(s.get("text", "").split()) for s in script["scenes"])
                script["style"] = "gemini_browser"
                for scene in script["scenes"]:
                    scene["subtitle_tokens"] = _generate_subtitle_tokens(scene.get("text", ""))
                logger.info(f"Browser Gemini script: {len(script['scenes'])} scenes, "
                           f"{script['word_count']} words, ~{script['estimated_duration']}s")
                return script
        except Exception as e:
            logger.warning(f"Browser Gemini failed: {e}")
        return None

    def _generate_with_gemini_genai_sdk(self, topic):
        """Generate script using the newer google-genai SDK."""
        try:
            from scripts.gemini_genai import generate_script_with_gemini
            script = generate_script_with_gemini(topic, self.api_key, self.config)
            if script and "scenes" in script:
                script["style"] = "gemini_genai_sdk"
                return script
        except Exception as e:
            logger.warning(f"GenAI SDK Gemini failed: {e}")
        return None

    def _generate_with_gemini_api(self, topic):
        """Generate script using Gemini 2.0 Flash API."""
        try:
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)

            model = genai.GenerativeModel(
                model_name="gemini-2.0-flash",
                generation_config={
                    "temperature": 0.8,
                    "top_p": 0.95,
                    "response_mime_type": "application/json",
                }
            )

            channel_name = self.channel_config.get("name", "AI Facts Daily")
            channel_niche = self.channel_config.get("niche", "interesting facts and trivia")
            duration = self.video_config.get("duration_seconds", 60)

            prompt = f"""You are an expert viral short-form video scriptwriter. Write a script for a {duration}-second YouTube Short / TikTok video.

TOPIC: "{topic}"
CHANNEL: {channel_name} ({channel_niche})

CRITICAL REQUIREMENTS:
1. HOOK (first 3-4 seconds): Must be attention-grabbing, use curiosity gaps, bold claims, or surprising statements. Make viewers stop scrolling.
2. FACTS/POINTS: Include 5-8 specific, accurate, interesting facts or points. Each must be 1-2 sentences max. Use real information, not vague statements.
3. TRANSITIONS: Between facts, use completely unique, natural, and highly varied transitional hooks. DO NOT repeat the same phrases. Avoid cliches like "here's where it gets crazy" or "it doesn't stop there". Use story-driven segues.
4. CTA: End with a natural call-to-action that fits the content
5. TONE: Conversational, energetic, like a real person talking to a friend. NOT robotic or academic.
6. LANGUAGE: Simple words, short sentences. Aim for a 12-year-old reading level.
7. TOTAL WORDS: 120-150 words total (for natural ~{duration} second voiceover at ~150 WPM)

Return ONLY valid JSON with this exact structure (no markdown, no explanation):
{{
  "topic": "{topic}",
  "scenes": [
    {{"type": "hook", "text": "attention-grabbing opening line with the topic", "duration": 4}},
    {{"type": "fact", "text": "specific interesting fact #1", "duration": 6, "fact_number": 1}},
    {{"type": "fact", "text": "transition phrase + specific interesting fact #2", "duration": 6, "fact_number": 2}},
    ...more facts...
    {{"type": "cta", "text": "natural call to action", "duration": 3}}
  ]
}}

Make every fact SPECIFIC and SURPRISING. No generic statements like "researchers discovered something incredible." Give actual facts with real details."""

            logger.info("Generating script with Gemini 2.0 Flash...")
            response = model.generate_content(prompt)

            # Parse JSON response
            raw_text = response.text.strip()
            # Remove any markdown code blocks
            raw_text = re.sub(r'^```(?:json)?\s*', '', raw_text)
            raw_text = re.sub(r'\s*```$', '', raw_text)

            script = json.loads(raw_text)

            # Validate and enrich
            if "scenes" not in script:
                raise ValueError("Gemini response missing 'scenes' key")

            script["estimated_duration"] = sum(s.get("duration", 5) for s in script["scenes"])
            script["word_count"] = sum(len(s.get("text", "").split()) for s in script["scenes"])
            script["style"] = "gemini_generated"

            # Ensure fact_number is set
            fact_count = 0
            for scene in script["scenes"]:
                if scene.get("type") == "fact":
                    fact_count += 1
                    scene["fact_number"] = fact_count
                scene["subtitle_tokens"] = _generate_subtitle_tokens(scene.get("text", ""))

            logger.info(f"Gemini script: {len(script['scenes'])} scenes, "
                       f"{script['word_count']} words, ~{script['estimated_duration']}s")
            return script

        except Exception as e:
            logger.warning(f"Gemini generation failed: {e}")
            logger.info("Falling back to template-based generation")
            return self._generate_with_template(topic)

    def _generate_with_template(self, topic):
        """Fallback: Generate script using built-in templates."""
        logger.info("Using template-based script generation")

        hooks = [
            f"Stop scrolling. You need to hear this.",
            f"I bet you didn't know this.",
            f"This is going to blow your mind.",
            f"Wait until you hear number one.",
            f"You've been lied to about this.",
            f"Nobody talks about this, but they should.",
            f"This is the most insane thing I've learned this week.",
        ]

        transitions = [
            "What's even more fascinating is this.",
            "Moving on to something completely unexpected...",
            "Think that's weird? Check this out.",
            "But the real mystery lies here.",
            "Yet, science still can't explain this next part.",
            "Another incredible detail often gets overlooked.",
            "Even more bizarre is...",
            "But that's just scratching the surface.",
            "It turns out, there's another layer to this.",
        ]

        ctas = [
            "Follow for more mind-blowing facts every day.",
            "Subscribe if you learned something new today.",
            "Drop a comment if you knew any of these.",
            "Share this with someone who needs to know.",
            "Follow for daily facts that'll make you smarter.",
        ]

        num_facts = random.randint(5, 8)
        scenes = []

        hook = random.choice(hooks)
        hook_scene = {
            "type": "hook",
            "text": f"{hook} {topic}",
            "duration": 4,
            "visual_style": "bold_text"
        }
        hook_scene["subtitle_tokens"] = _generate_subtitle_tokens(hook_scene["text"])
        scenes.append(hook_scene)

        facts = self._generate_facts(topic, num_facts)
        for i, fact in enumerate(facts):
            transition = random.choice(transitions) if i > 0 else ""
            text = f"{transition} {fact}" if transition else fact
            scene_data = {
                "type": "fact",
                "text": text,
                "duration": random.randint(5, 8),
                "visual_style": "text_overlay",
                "fact_number": i + 1
            }
            scene_data["subtitle_tokens"] = _generate_subtitle_tokens(text)
            scenes.append(scene_data)

        cta = random.choice(ctas)
        cta_scene = {
            "type": "cta",
            "text": cta,
            "duration": 3,
            "visual_style": "bold_text"
        }
        cta_scene["subtitle_tokens"] = _generate_subtitle_tokens(cta)
        scenes.append(cta_scene)

        total_duration = sum(s["duration"] for s in scenes)

        return {
            "topic": topic,
            "scenes": scenes,
            "estimated_duration": total_duration,
            "word_count": sum(len(s["text"].split()) for s in scenes),
            "style": "template"
        }

    def _generate_facts(self, topic, count):
        """Generate real facts from a topic-specific database."""
        topic_lower = topic.lower()

        facts_db = {
            "space": [
                "A day on Venus is longer than its year. It takes 243 Earth days to rotate once but only 225 days to orbit the Sun.",
                "Neutron stars are so dense that a teaspoon of their material would weigh about 6 billion tons on Earth.",
                "The footprints on the Moon will last for millions of years because there's no wind or water to erode them.",
                "Saturn's rings are made mostly of ice particles, some as small as dust and others as large as a house.",
                "There's a giant cloud of alcohol in space near the center of our galaxy, floating 10,000 light-years from Earth.",
                "Olympus Mons on Mars is the tallest volcano in the solar system at 13.6 miles high — nearly three times Everest.",
                "If two identical pieces of paper were dropped on the Moon, they would hit the ground at exactly the same time.",
                "The Sun loses about 4 million tons of mass every second through nuclear fusion.",
            ],
            "ocean": [
                "We've explored less than 5 percent of the ocean floor. More people have been to the Moon than to the deepest ocean trench.",
                "The Mariana Trench is so deep that if you put Mount Everest at the bottom, its peak would still be over a mile underwater.",
                "There's an underwater waterfall in the Denmark Strait where cold water drops 11,500 feet, creating the largest waterfall on Earth.",
                "The ocean contains about 20 million tons of dissolved gold, but it's so spread out it's impossible to extract.",
                "More historical artifacts are preserved on the ocean floor than in all the world's museums combined.",
                "A species of jellyfish found in the Mariana Trench lives at depths where the pressure is 1,000 times greater than at the surface.",
                "The mid-ocean ridge is the longest mountain range on Earth at 40,000 miles, and 90 percent of it is underwater.",
            ],
            "animal": [
                "Octopuses have three hearts, blue blood, and can edit their own RNA to adapt to changing temperatures.",
                "A group of flamingos is called a flamboyance, and they can only eat with their heads upside down.",
                "Honey never spoils. Archaeologists have found 3,000-year-old honey in Egyptian tombs that was still perfectly edible.",
                "The immortal jellyfish can reverse its aging process by transforming back into a juvenile polyp, theoretically living forever.",
                "A shrimp called the pistol shrimp can snap its claw so fast it creates a bubble that reaches temperatures of 8,000 degrees Fahrenheit.",
                "Cows have best friends and become stressed when they are separated from them.",
                "The heart of a blue whale is so large that a small child could swim through its arteries.",
            ],
            "history": [
                "Cleopatra lived closer in time to the Moon landing than to the construction of the Great Pyramid of Giza.",
                "Oxford University is older than the Aztec Empire. Teaching existed at Oxford as early as 1096.",
                "The shortest war in history lasted 38 to 45 minutes between Britain and Zanzibar on August 27, 1896.",
                "Ancient Romans used crushed mouse brains as toothpaste. They also believed it cured toothaches.",
                "Napoleon was once attacked by a horde of rabbits during a hunting event he had organized.",
                "The Great Wall of China is not visible from space with the naked eye, contrary to popular belief.",
                "In 1932, the Australian military literally declared war on emus. The emus won.",
            ],
            "psychology": [
                "Your brain can't actually multitask. What you call multitasking is just rapidly switching attention between tasks, which reduces efficiency by up to 40 percent.",
                "The placebo effect still works even when patients know they're receiving a placebo.",
                "You're more likely to remember information if you read it out loud. Scientists call this the production effect.",
                "People are 50 percent more likely to follow a request if a reason is given, even if the reason is meaningless.",
                "The brain processes images 60,000 times faster than text, which is why visual content is so engaging.",
                "Decision fatigue is real. The more choices you make throughout the day, the harder each one becomes for your brain.",
                "Nostalgia literally warms the body. Studies show people who feel nostalgic perceive the room as warmer.",
            ],
            "tech": [
                "The first computer bug was an actual real bug — a moth found trapped in a relay of the Harvard Mark II computer in 1947.",
                "Your smartphone has more computing power than all of NASA had when it sent astronauts to the Moon in 1969.",
                "The entire internet weighs about the same as a single strawberry — roughly 50 grams of electrons in motion.",
                "CAPTCHA stands for Completely Automated Public Turing test to tell Computers and Humans Apart.",
                "The first 1GB hard drive was announced in 1980 by IBM. It weighed over 500 pounds and cost $40,000.",
                "Over 35,000 images are uploaded to the internet every single second.",
                "The QWERTY keyboard layout was designed in the 1870s to slow typists down so mechanical typewriter keys wouldn't jam.",
            ],
            "health": [
                "Your body produces about 25 million new cells every second. By the time you finish reading this sentence, millions more will have been created.",
                "Laughing for 15 minutes burns about 40 calories — roughly the same as walking for the same amount of time.",
                "Your stomach gets a new lining every three to four days to prevent it from digesting itself.",
                "The human brain uses about 20 percent of the body's total energy despite being only 2 percent of body weight.",
                "Hugging someone for 20 seconds triggers the release of oxytocin, which lowers blood pressure and reduces stress.",
                "Your nose can remember 50,000 different scents, making it one of the most powerful memory triggers you have.",
                "Cold water burns more calories than warm water because your body expends energy heating it to body temperature.",
            ],
            "money": [
                "The global debt exceeds 300 trillion dollars, which is more than three times the entire world's GDP.",
                "A single dollar bill contains about 3,000 different types of microorganisms on average.",
                "The word salary comes from the Latin word salarium, which means salt money — Roman soldiers were sometimes paid in salt.",
                "If you invested one dollar in the S and P 500 in 1970, it would be worth over 150 dollars today with dividends reinvested.",
                "Credit cards were invented in 1950, but the magnetic stripe wasn't added until 1970.",
                "The richest person in history was Mansa Musa of Mali, whose wealth in today's money is estimated at over 400 billion dollars.",
                "Over 80 percent of the world's currency exists only in digital form, not as physical cash.",
            ],
            "sugar": [
                "The average person consumes about 17 teaspoons of added sugar per day, which is nearly three times the recommended limit.",
                "Sugar was once so valuable it was called white gold and was traded like a precious commodity in medieval Europe.",
                "Your liver processes fructose the same way it processes alcohol, which is why excess sugar can lead to fatty liver disease.",
                "Sugar triggers the same pleasure centers in the brain as addictive drugs, releasing dopamine and creating cravings.",
                "Within just two weeks of cutting sugar, most people report better sleep, clearer skin, and more stable energy levels.",
                "The sugar industry paid scientists in the 1960s to downplay the link between sugar and heart disease, blaming fat instead.",
                "A single can of soda contains about 10 teaspoons of sugar — that's 40 grams of pure sugar in one drink.",
            ],
            "ai": [
                "The term artificial intelligence was coined in 1956 at a conference at Dartmouth College, but the dream of thinking machines goes back to ancient Greece.",
                "AI can now detect some cancers earlier and more accurately than human doctors, with some models reaching over 94 percent accuracy.",
                "The computing power needed to train the largest AI models doubles roughly every three and a half months, far faster than Moore's Law.",
                "An AI system beat the world's best poker players by learning to bluff, something previously thought impossible for machines.",
                "Over 60 percent of the content you see on the internet in 2026 will be AI-generated in some form.",
                "AI models can now write code, compose music, and create art that humans struggle to distinguish from human-made work.",
                "The global AI market is projected to reach 1.8 trillion dollars by 2030, transforming nearly every industry on Earth.",
            ],
        }

        category = None
        if any(w in topic_lower for w in ["space", "planet", "moon", "star", "galaxy", "sun", "cosmos"]):
            category = "space"
        elif any(w in topic_lower for w in ["ocean", "sea", "water", "marine", "deep"]):
            category = "ocean"
        elif any(w in topic_lower for w in ["animal", "animals", "wildlife", "creature"]):
            category = "animal"
        elif any(w in topic_lower for w in ["history", "historical", "ancient", "war", "empire"]):
            category = "history"
        elif any(w in topic_lower for w in ["psychology", "brain", "mind", "mental", "trick"]):
            category = "psychology"
        elif any(w in topic_lower for w in ["tech", "technology", "computer", "internet", "digital"]):
            category = "tech"
        elif any(w in topic_lower for w in ["ai", "artificial intelligence", "robot", "machine learning"]):
            category = "ai"
        elif "sugar" in topic_lower:
            category = "sugar"
        elif any(w in topic_lower for w in ["health", "body", "food", "sleep", "diet", "quit"]):
            category = "health"
        elif any(w in topic_lower for w in ["money", "finance", "rich", "business", "hustle", "dollar"]):
            category = "money"

        if category and category in facts_db:
            facts = facts_db[category]
            random.shuffle(facts)
            return facts[:count]

        generic = [
            "Researchers at MIT discovered that the human brain can process entire images in as little as 13 milliseconds.",
            "A study published in Nature found that people who spend time in nature have significantly lower cortisol levels.",
            "The human body contains about 37 trillion cells, each one working like a tiny factory keeping you alive.",
            "A recent study showed that listening to music activates nearly every region of the brain simultaneously.",
            "Experts at Harvard found that people who write down their goals are 42 percent more likely to achieve them.",
            "New research reveals that the gut contains over 500 million neurons, essentially making it a second brain.",
            "A breakthrough study showed that learning a new skill can reverse brain aging by up to 30 years.",
            "Scientists found that spending just 20 minutes in nature significantly lowers stress hormone levels.",
        ]
        random.shuffle(generic)
        return generic[:count]
