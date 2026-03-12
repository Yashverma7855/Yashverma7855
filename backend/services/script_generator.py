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
        """Build the first-person narrative Hinglish prompt."""
        return f"""You are a viral Hindi YouTube Shorts creator who tells stories in FIRST PERSON.
You speak like you're sharing a personal experience with a friend - conversational, emotional, relatable.

TOPIC: "{topic}"

═══════════════════════════════════════════
SCRIPT RULES (FOLLOW ALL):
═══════════════════════════════════════════

1. LANGUAGE: Conversational Hinglish (mix of Hindi + light English words naturally).
   Use Devanagari script but include common English words as Indians naturally speak.
   Example: "मैंने जब पहली बार ये देखा, literally मेरा mind blow हो गया..."

2. FIRST PERSON NARRATIVE: 
   - Use "मैंने", "मुझे", "हमने", "मैं" throughout
   - Tell it like YOUR personal discovery story
   - Make the viewer feel like you're talking directly to them

3. DURATION: EXACTLY 59-60 seconds when spoken at normal pace (~150-170 Hindi words)

4. STRUCTURE:
   - HOOK (0-5 sec): Start with a shocking personal discovery
     Examples: "ये एक चीज़ बदल देगी आपकी सोच..." / "मैंने जब ये discover किया, सोच में पड़ गया..."
   - STORY (5-50 sec): Tell the origin story as if YOU discovered it
     Cover: When, Who invented it, Why, Where, How it changed the world
   - PAYOFF (50-60 sec): Mind-blowing modern fact + call to action
     Example: "और आज ये चीज़ हर दिन आपकी life में है... comment करो कितने लोग जानते थे?"

5. TONE: Like a passionate Indian friend sharing a cool fact over chai.
   NOT like a textbook. NOT formal. Personal and emotional.

6. NO company names, NO brand names. 100% generic educational content.

7. Include 2-3 "मुझे पता चला कि..." / "सोचो ज़रा..." moments.

═══════════════════════════════════════════
OUTPUT FORMAT (respond ONLY with this JSON):
═══════════════════════════════════════════

{{
  "script": "The complete Hinglish script in Devanagari (150-170 words, 59-60 seconds)",
  "visual_prompts": [
    "Scene 1: [Cinematic English description of opening hook visual - 10 seconds]",
    "Scene 2: [Visual of the origin/invention moment - 10 seconds]",
    "Scene 3: [Visual of the process/how it works - 10 seconds]",
    "Scene 4: [Visual of the problem it solved - 10 seconds]",
    "Scene 5: [Visual of modern manufacturing/usage - 10 seconds]",
    "Scene 6: [Visual of future impact/mind-blowing application - 10 seconds]"
  ],
  "caption_segments": [
    "Caption line 1 in Hindi (hook)",
    "Caption line 2 in Hindi",
    "Caption line 3 in Hindi",
    "Caption line 4 in Hindi",
    "Caption line 5 in Hindi",
    "Caption line 6 in Hindi (payoff)"
  ],
  "viral_title": "Hinglish title under 50 chars with emoji, e.g. 'माचिस का असली सच! 😱'",
  "description": "2-3 line Hinglish YouTube description with curiosity hook",
  "hashtags": ["#Shorts", "#HindiTech", "#Facts", "#ViralShorts", "#TopicTag"]
}}

VISUAL PROMPT RULES:
- Write EXACTLY 6 visual prompts in English
- Each describes a unique, cinematic scene (NO repetition!)
- Use: "close-up", "dramatic lighting", "slow motion", "aerial view", "macro shot"
- NO text overlays, NO human faces, focus on objects/processes/environments
- Each scene must be VISUALLY DISTINCT from others

CAPTION RULES:
- Split into 6 segments (~10 seconds each)
- Write in Hinglish (Devanagari)

SEO RULES:
- viral_title: Hinglish, under 50 characters, with emoji. Focus on curiosity/shock.
- description: 2-3 line Hinglish YouTube description. Include a curiosity hook + "AI-Generated" disclaimer.
- hashtags: EXACTLY 5 hashtags. Must include #Shorts. Make them relevant to the topic."""
    
    def _generate_default_visual_prompts(self, topic: str) -> List[str]:
        """Generate 6 default visual prompts for unique scenes."""
        return [
            f"Dramatic close-up of {topic} with cinematic golden hour lighting, shallow depth of field",
            f"Historical workshop scene showing the invention moment of {topic}, warm candlelight, vintage tools",
            f"Macro slow-motion shot of {topic} manufacturing process, sparks flying, industrial precision",
            f"Wide aerial view of a factory producing {topic}, geometric patterns, blue industrial lighting",
            f"Modern high-tech laboratory testing {topic}, clean white environment, futuristic equipment",
            f"Split-screen showing {topic} evolution from ancient to modern, dramatic time-lapse transition"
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
