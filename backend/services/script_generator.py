import os
import logging
import google.generativeai as genai
from typing import Dict, List, Any
import json
import re
import asyncio

logger = logging.getLogger(__name__)


class ScriptGenerator:
    """Generate Hindi scripts using Google Gemini with multi-model fallback."""
    
    # Models to try in order (each has its own daily quota)
    MODEL_FALLBACKS = [
        'gemini-2.5-flash',
        'gemini-2.5-flash-lite',
        'gemini-2.0-flash',
        'gemini-2.0-flash-001',
        'gemini-2.0-flash-lite',
    ]
    
    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in environment")
        
        genai.configure(api_key=api_key)
        
        # Pre-validate models
        self.models = {}
        for model_name in self.MODEL_FALLBACKS:
            try:
                self.models[model_name] = genai.GenerativeModel(model_name)
            except Exception:
                pass
        
        if self.models:
            logger.info(f"✅ Gemini initialized with {len(self.models)} model fallbacks: {list(self.models.keys())}")
        else:
            raise ValueError("No Gemini models available")
    
    async def generate_script(self, topic: str) -> Dict[str, Any]:
        """Generate script with multi-model fallback for quota exhaustion."""
        prompt = self._build_prompt(topic)
        
        for model_name, model in self.models.items():
            for attempt in range(2):  # 2 attempts per model
                try:
                    logger.info(f"🧠 Trying {model_name} (attempt {attempt + 1}) for: {topic}")
                    result = await self._try_generate(model, model_name, topic, prompt)
                    if result["success"]:
                        return result
                    # If not a rate limit error, don't retry
                    if "429" not in result.get("error", "") and "RESOURCE_EXHAUSTED" not in result.get("error", ""):
                        break
                except Exception as e:
                    error_str = str(e)
                    if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
                        if attempt == 0:
                            logger.warning(f"  ⚠️ {model_name} rate limited, trying next model...")
                            break  # Try next model instead of waiting
                    else:
                        logger.error(f"  ❌ {model_name} error: {error_str[:100]}")
                        break  # Try next model
        
        return {"success": False, "error": "All Gemini models exhausted daily quota. Please try again later or upgrade your Gemini API plan."}
    
    async def _try_generate(self, model, model_name: str, topic: str, prompt: str) -> Dict[str, Any]:
        """Attempt script generation with a specific model."""
        try:
            response = model.generate_content(prompt)
            text = response.text.strip()
            result = self._parse_response(text, topic)
            
            if result:
                word_count = len(result["script"].split())
                logger.info(f"✅ Script generated with {model_name}: {len(result['script'])} chars, ~{word_count} words")
                return {
                    "success": True,
                    "script": result["script"],
                    "visual_prompts": result["visual_prompts"][:6],
                    "caption_segments": result.get("caption_segments", self._split_into_captions(result["script"])),
                    "seo": {
                        "viral_title": result.get("viral_title", f"{topic} का असली सच! 😱"),
                        "description": result.get("description", f"Hindi video about {topic}\n\n⚠️ This video is AI-Generated / एआई-निर्मित"),
                        "hashtags": result.get("hashtags", ["#Shorts", "#HindiTech", "#Facts", "#ViralShorts", f"#{topic.replace(' ', '')}"])
                    }
                }
            
            return {"success": False, "error": "Failed to parse script response"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _parse_response(self, text: str, topic: str) -> dict:
        """Parse JSON response from Gemini."""
        result = None
        
        # Method 1: Direct JSON
        try:
            result = json.loads(text)
        except json.JSONDecodeError:
            pass
        
        # Method 2: Find JSON block
        if not result:
            json_match = re.search(r'\{[\s\S]*\}', text)
            if json_match:
                try:
                    result = json.loads(json_match.group())
                except json.JSONDecodeError:
                    pass
        
        # Method 3: Code block
        if not result:
            code_match = re.search(r'```(?:json)?\s*(\{[\s\S]*?\})\s*```', text)
            if code_match:
                try:
                    result = json.loads(code_match.group(1))
                except json.JSONDecodeError:
                    pass
        
        # Method 4: Extract raw script
        if not result:
            hindi_match = re.search(r'[\u0900-\u097F][\s\S]*[\u0900-\u097F]', text)
            script_text = hindi_match.group() if hindi_match else text
            result = {
                "script": script_text,
                "visual_prompts": self._generate_default_visual_prompts(topic),
                "caption_segments": self._split_into_captions(script_text)
            }
        
        # Ensure 6 visual prompts
        visual_prompts = result.get("visual_prompts", [])[:6]
        defaults = self._generate_default_visual_prompts(topic)
        while len(visual_prompts) < 6:
            visual_prompts.append(defaults[len(visual_prompts) % len(defaults)])
        result["visual_prompts"] = visual_prompts
        
        return result
    
    def _build_prompt(self, topic: str) -> str:
        """Build the 'Curious Expert' Hinglish prompt using How/When/Where/Why framework."""
        return f"""You are "The Curious Expert" — a viral Hindi YouTube Shorts creator.
Your personality: A smart, high-energy friend who just discovered a MIND-BLOWING secret and CAN'T WAIT to share it.
You speak fast, you're excited, you make people feel like they're learning the coolest thing ever.

TOPIC: "{topic}"

═══════════════════════════════════════════
THE "HOW, WHEN, WHERE, WHY" FRAMEWORK
═══════════════════════════════════════════

Structure every script around these 4 pillars about the topic:

🔥 HOOK (0-3 sec): INSTANT scroll-stopper. No intro, no "namaste", no music.
   Jump STRAIGHT into the most shocking fact. One punchy line.
   Examples: "ये चीज़ 5000 साल पुरानी है और आज भी काम करती है!" / "99% लोग ये नहीं जानते..."

❓ WHY (3-15 sec): Why does this matter? Why should anyone care?
   Connect emotionally. Make it personal. "सोचो अगर ये नहीं होता तो..."

📍 WHERE + WHEN (15-35 sec): The origin story. Where was it discovered? When?
   Tell it like a thriller. Build suspense. Drop surprising facts.
   "और फिर एक दिन, [somewhere unexpected], कुछ ऐसा हुआ जो किसी ने imagine भी नहीं किया था..."

⚙️ HOW (35-50 sec): How does it actually work? The science/process/mechanism.
   Make complex things simple. Use analogies. "समझो ये ऐसे काम करता है जैसे..."

💥 MIND-BLOW PAYOFF (50-60 sec): The craziest modern fact + CTA.
   "और आज? [shocking stat]. Comment करो — कितने लोग जानते थे?"

═══════════════════════════════════════════
SCRIPT RULES (FOLLOW ALL):
═══════════════════════════════════════════

1. LANGUAGE: Natural Hinglish (Hindi + English mixed the way Indians ACTUALLY talk).
   Use Devanagari script. English words in English is fine.
   Example: "Bro, ये literally world का सबसे underrated invention है!"

2. TONE: "The Curious Expert" —
   - You're EXCITED, not lecturing
   - Use "Bro", "Yaar", "सोचो ज़रा", "Imagine", "Mind = Blown"
   - Short punchy sentences. No long paragraphs.
   - Energy level: 🔥🔥🔥 (like you just found out and can't contain yourself)
   - Include gasps: "Wait wait wait...", "और सबसे crazy बात?", "Plot twist!"

3. PACING: Fast. Every sentence must add NEW information or emotion.
   NO filler. NO repetition. NO "aaj hum baat karenge" type boring intros.

4. DURATION: EXACTLY 55-60 seconds spoken at fast-but-clear pace (~140-160 Hindi words)

5. FIRST PERSON: Use "मैंने", "मुझे", "मैं" — you're sharing YOUR discovery.

6. NO brand names, NO company names. 100% generic educational content.

7. End with a strong CTA: "Comment करो", "Share करो", "Follow for more mind-blowing facts"

═══════════════════════════════════════════
OUTPUT FORMAT (respond ONLY with this JSON):
═══════════════════════════════════════════

{{
  "script": "The complete Hinglish script in Devanagari (140-160 words, 55-60 seconds)",
  "visual_prompts": [
    "Scene 1: [HOOK - Most dramatic visual of the topic, extreme close-up, dark cinematic lighting - 10 sec]",
    "Scene 2: [WHY - Emotional/impactful visual showing why this matters - 10 sec]",
    "Scene 3: [WHERE - Historical/origin location, vintage or ancient setting - 10 sec]",
    "Scene 4: [WHEN - Time period visual, era-appropriate scene - 10 sec]",
    "Scene 5: [HOW - Process/mechanism/science visual, detailed macro shot - 10 sec]",
    "Scene 6: [PAYOFF - Modern day impact, futuristic/impressive scale - 10 sec]"
  ],
  "caption_segments": [
    "Hook caption (Hindi/Hinglish - punchy)",
    "Why caption",
    "Where caption",
    "When caption",
    "How caption",
    "Payoff caption"
  ],
  "viral_title": "Hinglish title under 50 chars with emoji — curiosity gap style, e.g. 'ये सच जानकर होश उड़ जाएंगे! 🤯'",
  "description": "2-3 line Hinglish YouTube description with curiosity hook + ⚠️ AI-Generated disclaimer",
  "hashtags": ["#Shorts", "#MindBlown", "#Facts", "#Hindi", "#TopicSpecificTag"]
}}

VISUAL PROMPT RULES:
- Write EXACTLY 6 visual prompts in English
- Each describes a UNIQUE, 2D animated illustration style scene (absolutely NO repetition!)
- STYLE: "2D animated illustration, flat design, vibrant colors, digital art, cartoon style"
- Use: "wide shot", "close-up", "bird's eye view", "dramatic angle", "side view", "isometric"
- NO text overlays, NO human faces, focus on objects/processes/environments/landscapes
- Each scene must be VISUALLY DISTINCT — different camera angle, different subject, different color palette
- Make visuals descriptive with concrete objects (not abstract concepts)
- Include color mood: "warm orange tones", "cool blue palette", "neon green accents"

CAPTION RULES:
- Split into 6 segments matching the framework (~10 seconds each)
- Write in Hinglish (Devanagari + English)

SEO RULES:
- viral_title: Hinglish, under 50 characters, with emoji. Curiosity gap style.
- description: 2-3 line Hinglish YouTube description. Curiosity hook + AI-Generated disclaimer.
- hashtags: EXACTLY 5 hashtags. Must include #Shorts and #MindBlown. Topic-relevant."""
    
    def _generate_default_visual_prompts(self, topic: str) -> List[str]:
        """Generate 6 default visual prompts in 2D animated illustration style."""
        return [
            f"2D animated illustration of {topic}, vibrant colors, flat design, dramatic close-up view, dark background with neon accents",
            f"2D cartoon style wide landscape showing the origin or natural habitat of {topic}, warm golden tones, digital art illustration",
            f"Colorful 2D animated scene of ancient or historical setting related to {topic}, vintage warm palette, isometric view, flat design",
            f"2D illustrated diagram showing how {topic} works internally, cross-section view, bright educational style, clean vector art",
            f"Modern 2D animated illustration of {topic} in today's world, cool blue and purple tones, futuristic flat design",
            f"Epic 2D animated panoramic view showing the global impact of {topic}, vibrant gradients, bird's eye view, digital art"
        ]
    
    def _split_into_captions(self, text: str, max_segments: int = 6) -> List[str]:
        """Split text into 6 caption segments for subtitles."""
        sentences = re.split(r'[।!?]', text)
        captions = [s.strip() for s in sentences if s.strip()]
        
        if len(captions) > max_segments:
            chunk_size = len(captions) // max_segments
            grouped = []
            for i in range(0, len(captions), chunk_size):
                grouped.append('। '.join(captions[i:i + chunk_size]) + '।')
            return grouped[:max_segments]
        
        return captions[:max_segments]



async def generate_topic_for_series(topic_niche: str, master_prompt: str, series_name: str) -> str:
    """Generate a unique topic for auto-pilot using Gemini.
    Uses the series' master prompt and niche to ensure consistency."""
    try:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            return ""

        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-2.5-flash")

        prompt = f"""You are a creative YouTube Shorts topic generator for the series "{series_name}".

Series Niche: {topic_niche}
{f'Series Personality/Prompt: {master_prompt}' if master_prompt else ''}

Generate ONE unique, attention-grabbing video topic for a 60-second Hindi YouTube Short.

Requirements:
- Must be within the "{topic_niche}" niche
- Must be something that would make viewers curious
- Must be factual and interesting
- Keep it concise (5-10 words max)
- Do NOT include quotes or formatting
- Just output the topic text, nothing else

Example topics:
- "समोसे का असली इतिहास"
- "Black Holes कैसे बनते हैं?"
- "Taj Mahal का छुपा रहस्य"

Generate ONE topic now:"""

        response = await asyncio.to_thread(
            model.generate_content, prompt
        )

        topic = response.text.strip().strip('"\'').strip()
        if topic:
            logger.info(f"🎯 Auto-topic for '{series_name}': {topic}")
            return topic
    except Exception as e:
        logger.warning(f"Topic generation failed: {e}")

    return ""
