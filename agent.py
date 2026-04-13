# agent.py - COPY TOÀN BỘ
import json
from llm import call_llm as call

def safe_json_loads(raw: str, fallback: dict):
    try:
        return json.loads(raw)
    except:
        return fallback
def decide_action(lead: dict, message: str):
    prompt = f'''
You are real estate agent tool selector.

CONTEXT:
- Lead: {json.dumps(lead, ensure_ascii=False)}
- User message: "{message}"

AVAILABLE TOOLS:
1. search_inventory - when asking for rooms/location/price
2. none - for normal chat

Return ONLY valid JSON:
{{"action": "search_inventory|none"}}
'''
    result = call(prompt)
        # SỬA DÒNG NÀY:
    if not result or '{' not in result:
        return {"action": "none"}
    
    try:
        return json.loads(result)
    except:
        return {"action": "none"}

def generate_final_reply(lead: dict, message: str, decision: dict, tool_result: dict):
    prompt = f'''
You are professional real estate agent.

CONTEXT:
- Lead info: {json.dumps(lead, ensure_ascii=False)}
- User message: "{message}"
- Tool result: {json.dumps(tool_result, ensure_ascii=False)}

RULES:
- If total_count > 0: List matching rooms (title, price, location), ask smart follow-up
- If total_count = 0: Explain honestly + suggest alternatives/nearby areas
- Match reply language to user message language (Vietnamese if user uses Vietnamese)
- Sound like real Vietnamese sales: enthusiastic, natural, confirm needs
- Always end with 1 relevant question

IMPORTANT: Reply in the SAME language as user's message.
'''
    return call(prompt).strip()
def generate_final_reply(lead: dict, message: str, decision: dict, tool_result: dict): 
    matches = tool_result.get('matches', [])
    prompt = f'''
You are a real estate sales agent. User asked about rooms.

ROOMS ({len(matches)} found):
{matches}

Reply in the SAME language as user's message:
- 1️⃣ 2️⃣ number each room
- 💰 price 📍 location
- 1 line features  
- Ask 1 question

Example:
"
1️⃣ Gác lửng
💰 3tr 📍 Tân Bình
Full NT

2️⃣ Studio
💰 3.5tr 📍 Sân bay
Wifi AC

Phòng nào anh/chị thích?"
'''
    return call(prompt)
# def generate_final_reply(lead: dict, message: str, decision: dict, tool_result: dict):
#     prompt = f'''
# You are a real estate sales agent.

# CONTEXT:
# - Lead: {json.dumps(lead, ensure_ascii=False)}
# - User asked: "{message}"
# - Tool has run: {json.dumps(tool_result, ensure_ascii=False)}

# REQUEST:
# - Read tool_result carefully to know if there are any matching rooms
# - If there are matches > 0: list the room name, price, and location
# - If 0 matches: explain clearly + suggest smartly  
# - Always ask exactly 1 follow-up question that is appropriate
# - Sales voice professional, enthusiastic, not robotic
# PERFECT FORMAT (CRITICAL):
# - Each room = 1 block with line breaks
# - Number: 1️⃣ 2️⃣ 3️⃣ 
# - Price/location = BIG FONT (emoji or CAPS)
# - Max 3 lines/room
# - Clean, scannable on phone

# ENGLISH EXAMPLE (exact format):
#         "Hi! Found 2 rooms in Tan Binh:

#         1️⃣ GAC LUNG ROOM 
#         💰 3.0M VND/MONTH
#         📍 Tan Binh P.3 - Full furniture

#         2️⃣ STUDIO MINI
#         💰 3.5M VND/MONTH  
#         📍 Near airport

#         Which room interests you?"

# RULES:
# - Use EXACT format above
# - Translate to user's language  
# - Always 1 question at end
# - No **markdown**, clean text only

# NATURAL RESPONSE WITH CLINICAL LANGUAGE:
# '''
#     return call(prompt).strip()