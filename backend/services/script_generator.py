import os
import logging
import google.generativeai as genai
from typing import Dict, List, Any
import json
import re

logger = logging.getLogger(__name__)


class ScriptGenerator:
    """Generate Hindi scripts using Google Gemini with 5W storytelling format."""
    
    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in environment")
        
        genai.configure(api_key=api_key)
        # Try available models in order of preference
        try:
            self.model = genai.GenerativeModel('gemini-2.5-flash')
            logger.info("✅ Gemini 2.5 Flash initialized")
        except Exception:
            try:
                self.model = genai.GenerativeModel('gemini-2.0-flash')
                logger.info("✅ Gemini 2.0 Flash initialized (fallback)")
            except Exception:
                self.model = genai.GenerativeModel('gemini-pro-latest')
                logger.info("✅ Gemini Pro Latest initialized (fallback)")
    
    async def generate_script(self, topic: str) -> Dict[str, Any]:
        """
        Generate a 59-60 second viral Hindi script using the 5W storytelling format.
        Works for ANY topic - inventions, manufacturing, materials, jewelry, tools, etc.
        NEVER mentions any specific company or brand name.
        """
        try:
            prompt = f"""You are an expert Hindi content creator for viral YouTube Shorts.
Your job is to create fascinating educational scripts about ANY topic the user gives you.

TOPIC: "{topic}"

═══════════════════════════════════════════
SCRIPT RULES (MUST FOLLOW ALL):
═══════════════════════════════════════════

1. LANGUAGE: Write entirely in Hindi (Devanagari script). Use conversational, engaging Hindi.

2. DURATION: The script MUST be exactly 59-60 seconds when spoken at normal Hindi speaking pace.
   - This means approximately 150-170 Hindi words
   - NOT shorter, NOT longer. Exactly 59-60 seconds.

3. STORYTELLING FORMAT (5W Structure - cover ALL five):
   - WHEN was it invented/discovered? (exact year or era)
   - WHO invented/discovered it? (person's name and background)
   - WHY was it invented? (the problem it solved)
   - WHERE was it invented? (country, city, lab)
   - HOW did the world react? (impact, revolution it caused)

4. STRUCTURE:
   - HOOK (first 5 seconds): Start with a mind-blowing fact or question that grabs attention
   - BODY (next 45 seconds): Cover the 5W story in a dramatic, engaging way
   - PAYOFF (last 10 seconds): End with a surprising fact about its modern impact

5. STRICTLY NO company names, NO brand names, NO business names.
   Keep it 100% generic and educational. This is for GENERAL KNOWLEDGE, not promotion.

6. Include at least 2 fascinating facts that most people don't know.

7. The tone should be like a passionate teacher telling an amazing story to students.

═══════════════════════════════════════════
OUTPUT FORMAT (respond ONLY with this JSON):
═══════════════════════════════════════════

{{
  "script": "The complete Hindi script in Devanagari (150-170 words, exactly 59-60 seconds)",
  "visual_prompts": [
    "Cinematic visual prompt 1: Show the origin/invention moment (5 seconds)",
    "Cinematic visual prompt 2: Show the manufacturing process or how it works (5 seconds)",
    "Cinematic visual prompt 3: Show the modern impact or future application (5 seconds)"
  ],
  "caption_segments": [
    "Caption line 1 in Hindi",
    "Caption line 2 in Hindi",
    "Caption line 3 in Hindi",
    "Caption line 4 in Hindi",
    "Caption line 5 in Hindi"
  ]
}}

VISUAL PROMPT RULES:
- Write EXACTLY 3 visual prompts in English (for AI video generation)
- Each prompt should describe a cinematic 5-second scene
- Use descriptive words: "close-up", "dramatic lighting", "slow motion", "aerial view"
- NO text overlays, NO people's faces, focus on objects and processes
- Make them visually stunning and suitable for Luma Dream Machine AI

CAPTION RULES:
- Split the script into 5 caption segments (each ~12 seconds of speech)
- Write captions in Hindi (Devanagari)

Remember: Script must be EXACTLY 59-60 seconds. Count the words carefully."""

            logger.info(f"🧠 Generating 5W script for topic: {topic}")
            response = self.model.generate_content(prompt)
            
            # Extract JSON from response - try multiple methods
            text = response.text.strip()
            result = None
            
            # Method 1: Direct JSON parse
            try:
                result = json.loads(text)
            except json.JSONDecodeError:
                pass
            
            # Method 2: Find JSON block in text
            if not result:
                json_match = re.search(r'\{[\s\S]*\}', text)
                if json_match:
                    try:
                        result = json.loads(json_match.group())
                    except json.JSONDecodeError:
                        pass
            
            # Method 3: Find JSON in code blocks
            if not result:
                code_match = re.search(r'```(?:json)?\s*(\{[\s\S]*?\})\s*```', text)
                if code_match:
                    try:
                        result = json.loads(code_match.group(1))
                    except json.JSONDecodeError:
                        pass
            
            # Method 4: Extract script text directly if JSON parsing failed
            if not result:
                logger.warning("JSON parsing failed, extracting script text directly")
                # Look for Hindi text (Devanagari characters)
                hindi_match = re.search(r'[\u0900-\u097F][\s\S]*[\u0900-\u097F]', text)
                script_text = hindi_match.group() if hindi_match else text
                result = {
                    "script": script_text,
                    "visual_prompts": self._generate_default_visual_prompts(topic),
                    "caption_segments": self._split_into_captions(script_text)
                }
            
            # Validate visual prompts - need at least 2, max 3
            if len(result.get("visual_prompts", [])) < 2:
                result["visual_prompts"] = self._generate_default_visual_prompts(topic)
            
            # Ensure we have exactly 3 visual prompts
            visual_prompts = result["visual_prompts"][:3]
            if len(visual_prompts) < 3:
                visual_prompts.extend(
                    self._generate_default_visual_prompts(topic)[len(visual_prompts):]
                )
            
            script = result.get("script", "")
            word_count = len(script.split())
            logger.info(f"✅ Script generated: {len(script)} chars, ~{word_count} words (target: 150-170)")
            
            return {
                "success": True,
                "script": script,
                "visual_prompts": visual_prompts[:3],
                "caption_segments": result.get("caption_segments", self._split_into_captions(script))
            }
            
        except Exception as e:
            logger.error(f"❌ Script generation failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _generate_default_visual_prompts(self, topic: str) -> List[str]:
        """Generate default visual prompts if AI doesn't provide them."""
        return [
            f"Dramatic close-up of the invention moment of {topic}, cinematic lighting, historical setting",
            f"Slow motion view of {topic} manufacturing process, industrial machinery, sparks and metal",
            f"Modern application of {topic} in today's world, futuristic setting, clean technology"
        ]
    
    def _split_into_captions(self, text: str, max_segments: int = 5) -> List[str]:
        """Split text into caption segments for subtitles."""
        sentences = re.split(r'[।!?]', text)
        captions = [s.strip() for s in sentences if s.strip()]
        
        # Group into ~5 segments
        if len(captions) > max_segments:
            chunk_size = len(captions) // max_segments
            grouped = []
            for i in range(0, len(captions), chunk_size):
                grouped.append('। '.join(captions[i:i+chunk_size]) + '।')
            return grouped[:max_segments]
        
        return captions[:max_segments]
