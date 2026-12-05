import os
import asyncio
from typing import List, Dict, Optional, Tuple
from app.config import settings

SRC_PANCHA_WIKI = "https://en.wikipedia.org/wiki/Pancha_Rathas"

OFFLINE_QA_BANK = {
    "en": {
        "shade": (
            "{name}, Pancha Rathas sits in a small, open-air granite compound without indoor cave shelters. "
            "Check the illustrative NOAA solar indicator for midday sun elevation (Source: " + SRC_PANCHA_WIKI + ")."
        ),
        "history": (
            "Pancha Rathas is a 7th-century Pallava monolithic rock-cut complex at Mahabalipuram carved under Mahendravarman I and Narasimhavarman I "
            "and inscribed by UNESCO in 1984. Left unfinished, its five rathas were never consecrated (Source: " + SRC_PANCHA_WIKI + ")."
        ),
        "next": (
            "Next inside the compound, {name}: {next_guidance} Tap NEXT or I'M HERE as you move between monoliths "
            "(Source: " + SRC_PANCHA_WIKI + ")."
        ),
        "secret": (
            "Verified note for {loc}, {name}: {stop_details} (Source: " + SRC_PANCHA_WIKI + ")."
        ),
        "default": (
            "You are at Stop {step}: {loc}, {name}. {stop_details} Scan Draupadi Ratha, Monolithic Elephant, Bhima Ratha, or Dharmaraja Ratha cards "
            "(Source: " + SRC_PANCHA_WIKI + ")."
        ),
    },
    "ta": {
        "shade": (
            "{name}, பஞ்ச ரதங்கள் திறந்தவெளி கருங்கல் வளாகமாகும்; உள் குகை நிழல் இல்லை. "
            "NOAA சூரிய நிலை காட்டியைப் பார்க்கவும் (Source: " + SRC_PANCHA_WIKI + ")."
        ),
        "history": (
            "{name}, மாமல்லபுரம் பஞ்ச ரதங்கள் கி.பி 7-ஆம் நூற்றாண்டில் பல்லவ மன்னர்கள் மகேந்திரவர்மன் மற்றும் நரசிம்மவர்மன் காலத்தில் "
            "ஒற்றைக்கல்லில் செதுக்கப்பட்ட யுனெஸ்கோ பாரம்பரிய வளாகமாகும் (1984) (Source: " + SRC_PANCHA_WIKI + ")."
        ),
        "next": (
            "{name}, வளாகத்தில் அடுத்த நிறுத்தம்: {next_guidance} (Source: " + SRC_PANCHA_WIKI + ")."
        ),
        "secret": (
            "{name}, {loc} தகவல்: {stop_details} (Source: " + SRC_PANCHA_WIKI + ")."
        ),
        "default": (
            "{name}, நாம் நிறுத்தம் {step} ({loc}) இல் உள்ளோம். சிற்ப அட்டையை ஸ்கேன் செய்யவும் அல்லது கேட்கவும் (Source: " + SRC_PANCHA_WIKI + ")."
        ),
    },
    "hi": {
        "shade": (
            "{name}, पंच रथ एक खुला ग्रेनाइट परिसर है जहाँ कोई गुफा आश्रय नहीं है; सूर्य की स्थिति देखने के लिए NOAA संकेतक देखें "
            "(Source: " + SRC_PANCHA_WIKI + ")."
        ),
        "history": (
            "{name}, महाबलीपुरम के पंच रथ 7वीं शताब्दी में पल्लव राजा महेंद्रवर्मन प्रथम और नरसिंहवर्मन प्रथम के समय "
            "एकल ग्रेनाइट शिलाओं को तराशकर बनाए गए यूनेस्को विश्व धरोहर स्मारक हैं (1984) (Source: " + SRC_PANCHA_WIKI + ")."
        ),
        "next": (
            "{name}, परिसर में अगला पड़ाव: {next_guidance} (Source: " + SRC_PANCHA_WIKI + ")."
        ),
        "secret": (
            "{name}, {loc} तथ्य: {stop_details} (Source: " + SRC_PANCHA_WIKI + ")."
        ),
        "default": (
            "{name}, आप पड़ाव {step} ({loc}) पर हैं। शिल्प कार्ड स्कैन करें या प्रश्न पूछें (Source: " + SRC_PANCHA_WIKI + ")."
        ),
    },
}


class GroqGuideService:
    def __init__(self):
        self.api_key = settings.GROQ_API_KEY or os.getenv("GROQ_API_KEY", "")
        self.client = None
        if self.api_key:
            try:
                from groq import Groq
                self.client = Groq(api_key=self.api_key)
                print("[GroqGuideService] Initialized Groq client with model:", settings.GROQ_MODEL)
            except Exception as e:
                print(f"[GroqGuideService] Groq init warning: {e}")

    def build_system_prompt(
        self,
        context_poi: Optional[str] = None,
        relic_name: Optional[str] = None,
        language: str = "en",
        customer_name: Optional[str] = None,
        current_step: Optional[int] = None,
        stop_details: Optional[str] = None,
        next_guidance: Optional[str] = None,
    ) -> str:
        visitor_name = customer_name or "visitor"
        lang_names = {"en": "English", "ta": "Tamil", "hi": "Hindi"}
        lang_label = lang_names.get(language, language)
        prompt = (
            f"You are Luna Aurora, an accurate historical guide for {visitor_name} visiting the Pancha Rathas complex "
            "(Mahabalipuram, UNESCO World Heritage Site inscribed 1984, Tamil Nadu, India).\n"
            "Rules:\n"
            f"- Address {visitor_name} concisely in 2 to 3 clear spoken sentences.\n"
            f"- Respond strictly in {lang_label}.\n"
            "- Cover ONLY Pancha Rathas monuments (Draupadi Ratha, Arjuna Ratha, Nakula Sahadeva Ratha, Bhima Ratha, Dharmaraja Ratha, and the monolithic Elephant, Lion, and Nandi); do not invent dates, walk times, or measurements.\n"
            "- Note that Pancha Rathas is a small, walkable open-air compound and Nandi sculpture placement is UNVERIFIED across Wikipedia articles.\n"
        )
        if current_step:
            prompt += f"\nCurrent Compound Stop: {current_step} of 5."
        if context_poi:
            prompt += f"\nMonument: {context_poi}."
        if stop_details:
            prompt += f"\nVerified Context: {stop_details}"
        if next_guidance:
            prompt += f"\nNext Monument Guidance: {next_guidance}"
        if relic_name:
            prompt += f"\nScanned Carving Card: {relic_name}."
        return prompt

    async def get_response(
        self,
        user_message: str,
        history: Optional[List[Dict[str, str]]] = None,
        context_poi: Optional[str] = None,
        relic_name: Optional[str] = None,
        language: str = "en",
        customer_name: Optional[str] = None,
        current_step: Optional[int] = None,
        stop_details: Optional[str] = None,
        next_guidance: Optional[str] = None,
    ) -> Tuple[str, str, bool]:
        if history is None:
            history = []

        system_prompt = self.build_system_prompt(
            context_poi, relic_name, language, customer_name, current_step, stop_details, next_guidance
        )

        if self.client:
            try:
                messages = [{"role": "system", "content": system_prompt}]
                for msg in history[-6:]:
                    messages.append(msg)
                messages.append({"role": "user", "content": user_message})

                def _call_groq():
                    resp = self.client.chat.completions.create(
                        model=settings.GROQ_MODEL,
                        messages=messages,
                        temperature=0.65,
                        max_tokens=200,
                        top_p=0.9,
                    )
                    return resp.choices[0].message.content.strip()

                reply = await asyncio.wait_for(asyncio.to_thread(_call_groq), timeout=settings.AI_TIMEOUT_SECONDS)
                return reply, "qa_default", False
            except Exception as e:
                print(f"[GroqGuideService] 2.5s timeout / network fallback ({e})")

        text, topic_key = self._generate_fallback(
            user_message, context_poi, relic_name, language, customer_name, current_step, stop_details, next_guidance
        )
        return text, f"qa_{topic_key}", True

    def _generate_fallback(
        self,
        query: str,
        context_poi: Optional[str],
        relic_name: Optional[str],
        language: str,
        customer_name: Optional[str] = None,
        current_step: Optional[int] = None,
        stop_details: Optional[str] = None,
        next_guidance: Optional[str] = None,
    ) -> Tuple[str, str]:
        name = customer_name or "Traveler"
        q = query.lower()
        loc = context_poi or "Pancha Rathas Complex"
        bank = OFFLINE_QA_BANK.get(language, OFFLINE_QA_BANK["en"])

        if relic_name and language == "en":
            return (
                f"{name}, you scanned {relic_name}. It belongs to the 7th-century Pallava monolithic Pancha Rathas complex (UNESCO 1984; Source: {SRC_PANCHA_WIKI})."
            ), "secret"

        if any(k in q for k in ("shade", "sun", "heat", "solar", "hot", "cool", "நிழல்", "धूप", "सूर्य")):
            topic = "shade"
        elif any(k in q for k in ("next", "where", "go", "walk", "map", "direction", "அடுத்த", "अगले")):
            topic = "next"
        elif any(k in q for k in ("secret", "mystery", "hidden", "fact", "special", "why", "ரகசிய", "रहस्य")):
            topic = "secret"
        elif any(k in q for k in ("who", "built", "history", "when", "era", "pallava", "யார்", "किसने")):
            topic = "history"
        else:
            topic = "default"

        template = bank.get(topic, bank["default"])
        text = template.format(
            name=name,
            loc=loc,
            step=current_step or 1,
            stop_details=stop_details or "Part of the 7th-century Pallava Pancha Rathas complex at Mahabalipuram (UNESCO 1984).",
            next_guidance=next_guidance or "Tap NEXT or I'M HERE to explore the next monument inside the compound.",
        )
        return text, topic


groq_service = GroqGuideService()
