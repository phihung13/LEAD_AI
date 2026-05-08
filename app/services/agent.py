import json
from app.db.db import update_lead, update_lead_analysis
from app.services.llm import call_llm as call


def safe_json_loads(raw: str, fallback: dict) -> dict:
    try:
        raw = (raw or '').strip()
        if raw.startswith('```'):
            lines = raw.splitlines()
            if lines and lines[0].startswith('```'):
                lines = lines[1:]
            if lines and lines[-1].strip().startswith('```'):
                lines = lines[:-1]
            raw = '\n'.join(lines).strip()
        return json.loads(raw)
    except Exception:
        return fallback


def _fallback_decision(message: str) -> dict:
    q = (message or '').strip()
    return {
        'language': 'vi',
        'intent': 'search',
        'action': 'search_inventory' if q else 'none',
        'tool': 'search_inventory' if q else 'none',
        'tool_input': {'query': q, 'constraints': {}},
        'state': {},
        'response_strategy': {
            'mode': 'answer' if q else 'clarify',
            'objective': 'Tiếp tục hội thoại.',
            'questions': [],
            'tone': 'consultative',
        },
    }


# ── Language helpers ───────────────────────────────────────────────

def detect_language_hint(text: str, lead: dict | None = None) -> str:
    t = (text or '').lower()
    en_markers = ['hi', 'hello', 'please', 'thanks', 'thank you', 'rent', 'room',
                  'apartment', 'budget', 'area', 'viewing', 'looking for', 'how much']
    vi_markers = ['xin chào', 'chào', 'thuê', 'phòng', 'ngân sách', 'diện tích',
                  'xem phòng', 'giữ chỗ', 'đặt lịch', 'muốn', 'tìm', 'căn', 'nhà',
                  'quận', 'triệu', 'cỡ', 'gần']
    en_score = sum(1 for m in en_markers if m in t)
    vi_score = sum(1 for m in vi_markers if m in t)
    if lead:
        need = str(lead.get('need', '')).lower()
        en_score += sum(1 for m in en_markers if m in need)
        vi_score += sum(1 for m in vi_markers if m in need)
    if en_score > vi_score:
        return 'en'
    return 'vi'


def _lang_rules(lang: str) -> str:
    if lang == 'en':
        return (
            'Use ONLY English. Never mix Vietnamese into the reply. '
            'Keep the tone natural, concise, and sales-friendly. '
            'If the user writes English, every sentence must be English.'
        )
    return (
        'Chỉ dùng tiếng Việt tự nhiên. Không trộn tiếng Anh vào câu trả lời, '
        'trừ tên riêng hoặc thuật ngữ bắt buộc (như district, district number). '
        'Giữ giọng tư vấn sales rõ ràng, ngắn gọn, thân thiện. '
        'Nếu khách dùng tiếng Việt, trả lời hoàn toàn bằng tiếng Việt.'
    )


# ── decide_action ──────────────────────────────────────────────────

def decide_action(lead: dict, message: str) -> dict:
    lead_id = lead.get('id')
    lang = detect_language_hint(message, lead)
    
    # FUNNEL STAGE
    sales_stage = lead.get('sales_stage', 0)  # 0=Greet → 4=Close
    
    from app.services.sales_funnel import STAGES, get_stage_prompt
    stage_data = STAGES.get(sales_stage, STAGES[0])
    
    # Auto advance stage based message
    history = json.loads(lead.get('chat_history', '[]'))
    if sales_stage == 0 and len(history) >= 2:  # Greet → Discovery
        sales_stage = 1
    elif sales_stage == 1 and 'căn' in message.lower():  # Discovery → Recommend
        sales_stage = 2
    elif sales_stage == 2 and any(word in message.lower() for word in ['xem', 'like', 'ok', 'gọi']):  # Recommend → Close
        sales_stage = 3
    
    if lead_id:
        from app.db.db import update_lead
        update_lead(lead_id, {'sales_stage': sales_stage})

    # RESET INTRO MODE: Ignore need cũ, force intro sales
    intro_mode = lead.get('need_intro_only', False)
    if intro_mode:
        sales_stage = 0  # Force stage 0
        if lead_id:
            from app.db.db import update_lead
            update_lead(lead_id, {'need_intro_only': False})

    stage_prompt = get_stage_prompt(sales_stage, lead, message)
    
    # Tools chỉ cho stage 1-2
    allowed_tools = stage_data['tools_allowed']
    
    # Đọc state cũ từ memory_state nếu có
    old_state = {}
    try:
        raw = (lead.get('memory_state') or '')
        old_state = json.loads(raw) if raw else {}
    except Exception:
        pass
    old_search = old_state.get('last_search', {})

    sales_system_prompt = f"""
Bạn là sales BĐS Việt Nam theo FUNNEL STAGE {sales_stage}: {stage_data['name']}.

{stage_prompt}

Giọng sales: ngắn gọn, nhiệt tình, CTA mạnh "Gọi em/Zalo nhé! 📞"
NO phone number cụ thể.
"""


    clean_lead = lead.copy()
    if intro_mode:
        clean_lead['need'] = ''  # Ignore need cũ
        intro_flag = "INTRO MODE: Conversation mới, hỏi nhu cầu từ đầu!"
    else:
        intro_flag = ""

    prompt = f"""
{sales_system_prompt}
{intro_flag}

Tool: {json.dumps(locals().get('tool_result', {}), ensure_ascii=False)}

Intents: intro_question|search|clarify_budget|suggest_alt

JSON: language="vi", intent="intro_question", tool="none"

Lead: {json.dumps(clean_lead, ensure_ascii=False)}
Msg: {message}
"""

    try:
        data = safe_json_loads(call(prompt).strip(), {}) or {}
        if not data:
            return _fallback_decision(message)

        la = data.get('lead_analysis', {})
        if lead_id and isinstance(la, dict) and la:
            update_lead_analysis(lead_id, **{k: la.get(k, '') for k in ['label', 'reason', 'route', 'status']})

        updated_lead = data.get('updated_lead', {})
        if lead_id and isinstance(updated_lead, dict) and updated_lead:
            update_lead(lead_id, updated_lead)

        tool_input = data.get('tool_input', {'query': message, 'constraints': {}})
        tool_input['constraints'].setdefault('reset_context', False)

        return {
            'language': data.get('language', lang),
            'intent': data.get('intent', 'search'),
            'tool': data.get('tool', 'search_inventory'),
            'tool_input': tool_input,
            'state': data.get('state', {}),
            'response_strategy': data.get('response_strategy', {}),
        }
    except Exception:
        return _fallback_decision(message)


# ── generate_final_reply ──────────────────────────────────────────

def generate_final_reply(lead: dict, message: str, decision: dict, tool_result: dict) -> str:
    lang = decision.get('language', 'vi') or detect_language_hint(message, lead)

    system_prompt = """
Sales BĐS chuyên nghiệp: 1-2 câu NGẮN GỌN + CTA mạnh (GỌI/GẶP/XEM NGAY).
Dẫn dắt: Hỏi ngân sách/quận/size ngay.
Không lan man. Dùng "ạ/em/chị/anh". Urgency: "slot cuối/slots hết".

Template:
"Chào chị! Căn QGV 3.5tr 2pn full nội thất ạ. Budget chị bao nhiêu? Em giữ slot nhé?"
No match: "QGV chưa có, thử Q7 4tr view sông? Chị gọi em confirm nhé 091xxxx"
"""

    has_match = bool(tool_result.get('matches'))
    fallback = tool_result.get('message', '')
    
    if not has_match and 'Chưa có' in fallback:
        return 'Chưa khớp QGV chị ơi. Thử Q7/Q3 budget 3-5tr? Chị gọi em đặt lịch ngay nhé! 📞'

    prompt = f"""
Lead need: {lead.get('need', '')}
Msg: {message}
Tool: {json.dumps(tool_result, ensure_ascii=False, default=str)[:1000]}

Reply 1-2 câu sales THỰC TẾ + HỎI LEAD + CTA GỌI/XEM. MAX 150 ký tự!
Dẫn dắt conversation mới.
"""

    try:
        reply = call(prompt, system_prompt).strip()
        return (reply or 'Chào chị! Chị cần căn nào QGV? Budget/số pn em gợi ý ngay ạ! 📞')[:200]
    except:
        return 'Chào! Cần thuê QGV mấy pn budget bao nhiêu ạ? Em sắp xếp xem ngay!'

