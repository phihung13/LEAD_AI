from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.db.db import create_lead, list_leads, get_lead, get_lead_by_external_identity, update_lead, delete_lead, update_lead_analysis
from app.db.schemas import LeadCreate
from app.services.analyzer import classify_lead
from datetime import datetime
from fastapi.middleware.cors import CORSMiddleware
from app.services.agent import decide_action, generate_final_reply
from app.services.tools import run_tool
import json

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


def build_quick_chat_summary(history: list[dict]) -> str:
    user_msgs = [str((m or {}).get("user", "")).strip() for m in (history or [])]
    user_msgs = [m for m in user_msgs if m]
    if not user_msgs:
        return ""
    merged = " | ".join(user_msgs[-3:])
    if len(merged) > 220:
        merged = merged[:217] + "..."
    return f"Khách đang trao đổi: {merged}"


@app.get("/")
def root():
    return {"message": "API OK"}


@app.post("/leads")
def create_lead_api(lead: LeadCreate):
    return create_lead(lead.model_dump())


@app.get("/leads")
def list_leads_api():
    return list_leads()


@app.post("/leads/{lead_id}/analyze")
def analyze_lead_api(lead_id: int):
    lead = get_lead(lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    result = classify_lead(lead["name"], lead["email"], lead["company"], lead["need"])
    label = result.get("label")
    reason = result.get("reason")
    route = "sales" if label == "hot" else "follow-up" if label == "warm" else "nurture" if label == "cold" else "unknown"
    status = "send_to_sales" if route == "sales" else "awaiting_human_follow_up" if route == "follow-up" else "queued_for_nurture" if route == "nurture" else "unknown"
    return update_lead_analysis(lead_id, label, reason, route, status)


@app.post("/leads/{lead_id}/process")
def process_lead_api(lead_id: int):
    lead = get_lead(lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    if not lead.get("route"):
        raise HTTPException(status_code=400, detail="Lead not analyzed yet")
    route = lead["route"]
    now = datetime.now().isoformat(timespec='seconds')
    if route == "sales":
        updated = update_lead(lead_id, {"status": "sales_notified", "next_action": "Call customer to confirm budget, area, and viewing schedule", "followup_note": f"Priority lead. Need: {lead.get('need', '')}", "assigned_to": "sales_team", "last_contact_at": now})
    elif route == "follow-up":
        updated = update_lead(lead_id, {"status": "followup_queued", "next_action": "Send follow-up message and clarify missing requirements", "followup_note": f"Need more details. Current need: {lead.get('need', '')}", "assigned_to": "inside_sales", "last_contact_at": now})
    elif route == "nurture":
        updated = update_lead(lead_id, {"status": "nurture_started", "next_action": "Add to nurture list and send soft-touch content later", "followup_note": f"Low intent lead. Current need: {lead.get('need', '')}", "assigned_to": "crm_automation", "last_contact_at": now})
    else:
        updated = update_lead(lead_id, {"status": "unknown", "next_action": "Manual review required", "followup_note": "Route could not be determined clearly", "assigned_to": "manual_review", "last_contact_at": now})
    return updated


@app.get("/leads/{lead_id}")
def get_lead_api(lead_id: int):
    lead = get_lead(lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return lead


@app.put("/leads/{lead_id}")
def update_lead_api(lead_id: int, lead: LeadCreate):
    old_lead = get_lead(lead_id)
    if not old_lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return update_lead(lead_id, lead.model_dump())


@app.delete("/leads/{lead_id}")
def delete_lead_api(lead_id: int):
    deleted = delete_lead(lead_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Lead not found")
    return {"message": "Lead deleted successfully"}


class ChatRequest(BaseModel):
    lead_id: Optional[int] = None
    message: str
    channel: Optional[str] = "web"
    external_user_id: Optional[str] = None
    external_thread_id: Optional[str] = None


class SalesMsgRequest(BaseModel):
    message: str


class ToggleAIRequest(BaseModel):
    ai_paused: Optional[bool] = None


@app.post("/leads/{lead_id}/toggle-ai")
def toggle_ai_api(lead_id: int, req: Optional[ToggleAIRequest] = None):
    lead = get_lead(lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    new_state = 1 if req and req.ai_paused else 0 if req and req.ai_paused is not None else 1 if not lead.get("ai_paused") else 0
    update_lead(lead_id, {"ai_paused": new_state})
    return {"ai_paused": bool(new_state)}


@app.post("/leads/{lead_id}/sales-msg")
def sales_msg_api(lead_id: int, req: SalesMsgRequest):
    lead = get_lead(lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    history = json.loads(lead.get('chat_history', '[]'))
    history.append({'user': '', 'ai': req.message})
    if len(history) > 20:
        history = history[-20:]
    summary = build_quick_chat_summary(history)
    update_payload = {'chat_history': json.dumps(history, ensure_ascii=False)}
    if summary:
        update_payload['chat_summary'] = summary
    update_lead(lead_id, update_payload)
    return {"status": "ok", "message": req.message}


@app.post("/chat")
def chat_api(chat: ChatRequest):
    if chat.lead_id:
        lead = get_lead(chat.lead_id) or create_lead({'name': 'Recovered', 'email': 'unknown', 'company': 'unknown', 'need': chat.message[:100]})
    elif chat.external_user_id:
        channel = (chat.channel or 'web').strip().lower()
        lead = get_lead_by_external_identity(channel, chat.external_user_id, chat.external_thread_id)
        if not lead:
            lead = create_lead({'name': f'User {channel}', 'email': f'{chat.external_user_id}@{channel}.local', 'company': channel, 'need': chat.message[:100], 'channel': channel, 'external_user_id': chat.external_user_id, 'external_thread_id': chat.external_thread_id})
    else:
        lead = create_lead({'name': 'New User', 'email': 'new@chat.com', 'company': 'unknown', 'need': chat.message[:100]})

    lead_id = lead['id']

    if chat.external_user_id:
        update_lead(lead_id, {'channel': (chat.channel or 'web').strip().lower(), 'external_user_id': chat.external_user_id, 'external_thread_id': chat.external_thread_id})

    ai_paused = lead.get('ai_paused', 0) == 1
    history = json.loads(lead.get('chat_history', '[]'))
    history.append({'user': chat.message, 'ai': ''})
    if len(history) > 20:
        history = history[-20:]

    sales_stage = lead.get('sales_stage', 0)
    
    if ai_paused or sales_stage == 0:  # Stage 0 NO TOOL
        summary = build_quick_chat_summary(history)
        update_lead(lead_id, {'chat_history': json.dumps(history, ensure_ascii=False), 'chat_summary': summary})
        reply = "Chào anh/chị! Em tư vấn thuê nhà BĐS uy tín ạ. Anh/chị cần quận nào? Budget bao nhiêu? Mấy phòng ngủ ạ? Em gợi ý ngay! 📞"
        return {'lead_id': lead_id, 'reply': reply, 'tool_used': 'none', 'ai_paused': False}


    update_lead(lead_id, {'chat_history': json.dumps(history, ensure_ascii=False)})
    decision = decide_action(lead, chat.message)
    tool_result = run_tool(decision.get('tool', 'none'), lead_id, decision.get('tool_input', {}))
    reply = generate_final_reply(lead, chat.message, decision, tool_result)

    history[-1]['ai'] = reply
    if len(history) > 20:
        history = history[-20:]
    update_lead(lead_id, {'chat_history': json.dumps(history, ensure_ascii=False), 'chat_summary': build_quick_chat_summary(history)})
    return {'lead_id': lead_id, 'reply': reply, 'tool_used': decision.get('tool', 'none')}



@app.post("/leads/{lead_id}/clear-history")
def clear_history_api(lead_id: int):
    lead = get_lead(lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    updated = update_lead(lead_id, {
        'chat_history': '[]',
        'memory_state': '{}',
        'chat_summary': '',
        'need': '',  # Clear need cũ → LLM quên hoàn toàn
        'need_intro_only': True
    })
    return {"success": True, "message": "Reset FULL! AI intro sales mới (need cleared). Test 'chào'!"}



