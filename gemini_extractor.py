import os
import json
import asyncio
import google.generativeai as genai
from dotenv import load_dotenv
from models import ExtractedSymptoms

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
genai.configure(api_key=GEMINI_API_KEY)

EXTRACTION_PROMPT = """You are a veterinary symptom extraction engine. Extract structured information from the livestock symptom description below.

Return ONLY a valid JSON object with NO markdown, NO explanation, NO preamble. The JSON must match this exact schema:
{
  "animal_type": "<animal type in lowercase, one of: cow, goat, sheep, poultry, pig>",
  "symptoms": ["<symptom1>", "<symptom2>"],
  "duration_days": <integer or null>,
  "severity_hint": "<mild|moderate|severe or null>"
}

animal_type must be: ANIMAL_TYPE_PLACEHOLDER
Extract all symptoms as simple lowercase phrases.
duration_days: integer if mentioned, else null.
severity_hint: mild, moderate, or severe if inferable, else null.

Description: DESCRIPTION_PLACEHOLDER"""


def _extract_json(raw: str) -> dict:
    """Extract JSON from Gemini response, handling thinking tokens and markdown."""
    # Log full raw for debugging
    print(f"[Gemini raw len={len(raw)}]: {repr(raw[:500])}")

    # Try parsing the whole thing first
    try:
        return json.loads(raw.strip())
    except Exception:
        pass

    # Find the first { and last } — works for thinking-token responses
    start = raw.find("{")
    end = raw.rfind("}") + 1
    if start != -1 and end > start:
        candidate = raw[start:end]
        print(f"[Extracted block]: {repr(candidate[:300])}")
        return json.loads(candidate)

    raise ValueError(f"No JSON object found in Gemini response: {repr(raw[:300])}")


async def extract_symptoms(description: str, animal_type: str) -> ExtractedSymptoms:
    """Use Gemini to extract structured symptom data from free text."""
    prompt = EXTRACTION_PROMPT \
        .replace("ANIMAL_TYPE_PLACEHOLDER", animal_type.lower()) \
        .replace("DESCRIPTION_PLACEHOLDER", description)

    loop = asyncio.get_event_loop()

    def _call_gemini():
        model = genai.GenerativeModel("gemini-2.5-flash")
        response = model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.0,
                max_output_tokens=1024,
            )
        )
        # gemini-2.5-flash may expose thinking in parts — grab only text parts
        full_text = ""
        for part in response.candidates[0].content.parts:
            if hasattr(part, "text") and part.text:
                full_text += part.text
        return full_text.strip()

    raw_text = await loop.run_in_executor(None, _call_gemini)

    data = _extract_json(raw_text)

    # Always override animal_type with what the user selected
    data["animal_type"] = animal_type.lower()

    # Safety: ensure symptoms is a non-empty list of strings
    symptoms = data.get("symptoms", [])
    if not isinstance(symptoms, list) or not symptoms:
        data["symptoms"] = ["unspecified symptoms"]

    return ExtractedSymptoms(**data)