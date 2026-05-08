import json
from app.services.llm import call_llm

def clean_json_text(text: str) -> str:
    text = text.strip()

    if text.startswith("```json"):
        text = text[len("```json"):].strip()
    elif text.startswith("```"):
        text = text[len("```"):].strip()

    if text.endswith("```"):
        text = text[:-3].strip()

    return text

def classify_lead(name: str, email: str, company: str, need: str) -> dict:
    prompt = f"""
You are an AI assistant for a real estate sales team.

Your job is to classify a lead for real estate sales into exactly one of:
- hot
- warm
- cold

Be highly sensitive to ANY real-estate-related buying, selling, renting, leasing, investing, or property inquiry signals.

Treat the following as real-estate signals:
- house, home, apartment, condo, villa, townhouse
- land, plot, lot, real estate, property
- building, office, shophouse, warehouse, factory
- rent, lease, buy, sell, invest, broker, agent
- residential, commercial, industrial property
- moving, relocation, accommodation, premises, space

Classification rules:
- hot: strong and immediate real estate intent, clear action-oriented need, specific property type, budget, location, urgency, or buying/renting/selling intent
- warm: real estate-related interest is present, but details or urgency are still unclear
- cold: not related to real estate, too vague, casual, irrelevant, or no meaningful buying/selling/renting intent

Important:
- If the lead mentions any meaningful real-estate need, do NOT classify as cold too quickly.
- Be tolerant of imperfect English, short phrases, or casual wording.
- If the person says they want to buy a house, building, land, office, apartment, or rent a place, that is real-estate intent.
- "buy a building", "need office", "looking for apartment", "need warehouse", "rent a house", "buy land" are all real-estate signals.
- Only classify as cold when the message is clearly unrelated to real estate or too weak to infer actual property intent.

Return valid JSON only:
{{
  "label": "hot|warm|cold",
  "reason": "short reason"
}}


Lead data:
- name: {name}
- email: {email}
- company: {company}
- need: {need}
"""
    raw = call_llm(prompt)
    print("RAW:", repr(raw))

    cleaned = clean_json_text(raw)
    print("CLEANED:", repr(cleaned))

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return {
            "label": "error",
            "reason": "Model output is not valid JSON",
            "raw_output": raw
        }