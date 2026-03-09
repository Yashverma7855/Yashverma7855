import os
import logging
import google.generativeai as genai
from typing import Dict, List, Any
import json
import re

logger = logging.getLogger(__name__)


class ScriptGenerator:
    """Generate Hindi scripts using Google Gemini 2.0 Flash."""
    
    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in environment")
        
        genai.configure(api_key=api_key)
        # Try available models in order of preference
        try:
            self.model = genai.GenerativeModel('gemini-3.1-flash-lite-preview')
            logger.info("✅ Gemini 3.1 Flash Lite initialized")
        except:
            try:
                self.model = genai.GenerativeModel('gemini-2.5-flash')
                logger.info("✅ Gemini 2.5 Flash initialized (fallback)")
            except:
                try:
                    self.model = genai.GenerativeModel('gemini-flash-latest')
                    logger.info("✅ Gemini Flash Latest initialized (fallback)")
                except:
                    self.model = genai.GenerativeModel('gemini-pro-latest')
                    logger.info("✅ Gemini Pro Latest initialized (fallback)")
    
    async def generate_script(self, topic: str) -> Dict[str, Any]:
        """
        Generate a 55-second viral Hindi script with Hook-Body-Payoff structure.
        Also extracts 6 visual prompts for video generation.
        """
        try:
            prompt = f"""You are an expert Hindi content creator for YouTube Shorts.

Create a 55-second viral script in Hindi (Devanagari script) about: "{topic}"

REQUIREMENTS:
1. Use Hook-Body-Payoff structure
2. Write in conversational Hindi (Devanagari)
3. Make it engaging and viral-worthy
4. Total duration: exactly 55 seconds when spoken
5. Include facts, insights, or interesting information
6. Make it suitable for manufacturing/industrial content

FORMAT YOUR RESPONSE AS JSON:
{{
  "script": "The complete Hindi script in Devanagari",
  "visual_prompts": [
    "Visual prompt 1 for cinematic manufacturing scene",
    "Visual prompt 2 for industrial process",
    "Visual prompt 3 for machinery close-up",
    "Visual prompt 4 for manufacturing detail",
    "Visual prompt 5 for industrial environment",
    "Visual prompt 6 for finished product/process"
  ],
  "caption_segments": [
    "First caption line",
    "Second caption line",
    "Third caption line"
  ]
}}

Make the visual prompts cinematic and suitable for Luma Dream Machine generation.
Each visual should be a distinct 5-second scene related to the script.
"""
            
            logger.info(f"🧠 Generating script for topic: {topic}")
            response = self.model.generate_content(prompt)
            
            # Extract JSON from response
            text = response.text.strip()
            
            # Try to find JSON in response
            json_match = re.search(r'\{[\s\S]*\}', text)
            if json_match:
                result = json.loads(json_match.group())
            else:
                # Fallback if no JSON found
                result = {
                    "script": text,
                    "visual_prompts": self._generate_default_visual_prompts(topic),
                    "caption_segments": self._split_into_captions(text)
                }
            
            # Validate
            if len(result["visual_prompts"]) < 6:
                result["visual_prompts"].extend(
                    self._generate_default_visual_prompts(topic)[len(result["visual_prompts"]):]
                )
            
            logger.info(f"✅ Script generated: {len(result['script'])} characters")
            
            return {
                "success": True,
                "script": result["script"],
                "visual_prompts": result["visual_prompts"][:6],
                "caption_segments": result.get("caption_segments", [])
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
            f"Cinematic view of modern {topic} manufacturing facility",
            f"Close-up of precision machinery working on {topic}",
            f"Industrial workers operating {topic} equipment",
            f"Detailed view of {topic} production process",
            f"Quality testing of {topic} products",
            f"Finished {topic} products on conveyor belt"
        ]
    
    def _split_into_captions(self, text: str, max_segments: int = 10) -> List[str]:
        """Split text into caption segments."""
        # Split by sentences or punctuation
        sentences = re.split(r'[।।\.\?!]', text)
        # Filter empty and limit
        captions = [s.strip() for s in sentences if s.strip()][:max_segments]
        return captions