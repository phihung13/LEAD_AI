from fastapi import FastAPI, HTTPException
from analyzer import classify_lead
from pydantic import BaseModel
from typing import Optional
from db import create_lead, list_leads, get_lead, update_lead, delete_lead, update_lead_analysis
from schemas import LeadCreate, LeadResponse, LeadAnalysis
from llm import call_llm as call
import json
from datetime import datetime
from fastapi.middleware.cors import CORSMiddleware

from agent import decide_action, generate_final_reply  
from tools import run_tool
# Global batch state
from collections import defaultdict
lead_counters = defaultdict(lambda: {'msg_count': 0, 'pending_msgs': []})
BATCH_SIZE = 10

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
def route_lead(label):
    if label == "hot":
        return "sales"
    elif label == "warm":
        return "follow-up"
    elif label == "cold":
        return "nurture"
    else:
        return "unknown"
def next_status(route):
    if route == "sales":
        return "send_to_saless"
    elif route == "follow-up":
        return "awaiting_human_follow_up"
    elif route == "nurture":
        return "queued_for_nurture"
    else:
        return "unknown"
@app.get("/")
def root():
    return {"message": "API OK"}

@app.post("/leads") # Nhập lead mới vào hệ thốngthống
def create_lead_api(lead: LeadCreate):
    item = create_lead(lead.model_dump())
    return item
@app.get("/leads") # Lấy danh sách tất cả leads
def list_leads_api():
    return list_leads()

@app.post("/leads/{lead_id}/analyze") # Phân tích lead theo id
def analyze_lead_api(lead_id: int):
    lead = get_lead(lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    result = classify_lead(
        lead["name"],
        lead["email"],
        lead["company"],
        lead["need"]
    )

    label = result.get("label")
    reason = result.get("reason")
    route = route_lead(label)
    status = next_status(route)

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
        updated = update_lead(lead_id, {
            "status": "sales_notified",
            "next_action": "Call customer to confirm budget, area, and viewing schedule",
            "followup_note": f"Priority lead. Need: {lead.get('need', '')}",
            "assigned_to": "sales_team",
            "last_contact_at": now
        })
    elif route == "follow-up":
        updated = update_lead(lead_id, {
            "status": "followup_queued",
            "next_action": "Send follow-up message and clarify missing requirements",
            "followup_note": f"Need more details. Current need: {lead.get('need', '')}",
            "assigned_to": "inside_sales",
            "last_contact_at": now
        })
    elif route == "nurture":
        updated = update_lead(lead_id, {
            "status": "nurture_started",
            "next_action": "Add to nurture list and send soft-touch content later",
            "followup_note": f"Low intent lead. Current need: {lead.get('need', '')}",
            "assigned_to": "crm_automation",
            "last_contact_at": now
        })
    else:
        updated = update_lead(lead_id, {
            "status": "unknown",
            "next_action": "Manual review required",
            "followup_note": "Route could not be determined clearly",
            "assigned_to": "manual_review",
            "last_contact_at": now
        })
    
    return updated

@app.get("/leads/{lead_id}") # Đường dẫn lead theo id
def get_lead_api(lead_id: int):
    lead = get_lead(lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return lead
@app.put("/leads/{lead_id}") # Cập nhật lead theo id
def update_lead_api(lead_id: int, lead: LeadCreate):
    old_lead = get_lead(lead_id)
    if not old_lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    updated = update_lead(lead_id, lead.model_dump())
    return updated
@app.delete("/leads/{lead_id}") # Xóa lead theo id
def delete_lead_api(lead_id: int):
    deleted = delete_lead(lead_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Lead not found")
    return {"message": "Lead deleted successfully"}

class ChatRequest(BaseModel):
    lead_id: Optional[int] = None
    message: str
# CHAT_API OPTIMIZED
@app.post("/chat")
def chat_api(chat: ChatRequest):
    # 1. Get/Create lead (giữ nguyên)
    if chat.leadid:
        lead = get_lead(chat.leadid) or create_lead({'name': 'Recovered', 'email': 'unknown', 'company': 'unknown', 'need': chat.message[:100]})
    else:
        lead = create_lead({'name': 'New User', 'email': 'new@chat.com', 'company': 'unknown', 'need': chat.message[:100]})
    
    lead_id = lead['id']
    
    # 2. CORE REPLY (1 LLM/chat - realtime)
    decision = decide_action(lead, chat.message)
    tool_result = run_tool(decision.get('tool', 'none'), lead_id, decision.get('tool_input', {}))
    reply = generate_final_reply(lead, chat.message, decision, tool_result)
    
    # 3. ACCUMULATE cho batch
    counter = lead_counters[lead_id]
    counter['msg_count'] += 1
    counter['pending_msgs'].append({'timestamp': datetime.now().isoformat(), 'user': chat.message, 'ai': reply})
    
    # 4. BATCH PROCESS (1 LLM/10 chat - background)
    if counter['msg_count'] % BATCH_SIZE == 0:
        batch_process_lead(lead_id)
    
    # 5. Save realtime (history ngắn)
    history = json.loads(lead.get('chathistory', '[]'))
    history.append({'user': chat.message, 'ai': reply})
    if len(history) > 20:  # Giữ 20 tin
        history = history[-20:]
    
    update_lead(lead_id, {
        'chathistory': json.dumps(history, ensure_ascii=False)
    })
    
    return {'lead_id': lead_id, 'reply': reply, 'tool_used': decision.get('tool')}

# BATCH PROCESSOR - LLM FULL INTELLIGENCE
def batch_process_lead(lead_id: int):
    """1 LLM call xử lý extract + summary + classify cho 10 tin"""
    lead = get_lead(lead_id)
    counter = lead_counters[lead_id]
    batch_msgs = counter['pending_msgs'][-BATCH_SIZE:]
    
    batch_text = "\n".join([
        f"[{m['timestamp']}] U: {m['user'][:80]} | A: {m['ai'][:80]}" 
        for m in batch_msgs
    ])
    
    # SUPER BATCH PROMPT - 1 LLM làm tất cả
    batch_prompt = f"""
You are a real estate sales agent.

CURRENT LEAD: {json.dumps(lead, ensure_ascii=False)}

RECENT {BATCH_SIZE} MESSAGES:
{batch_text}

TASKS (JSON response):
1. EXTRACT: name, email, phone, company, need from conversation
2. SUMMARY: 1-sentence customer need summary  
3. CLASSIFY: hot/warm/cold + reason
4. ROUTE: sales/follow-up/nurture

Return ONLY valid JSON:
{{
  "extract": {{"name": "...", "email": "...", "need": "..."}},
  "summary": "1 sentence summary",
  "classification": {{"label": "hot|warm|cold", "reason": "why"}},
  "route": "sales|follow-up|nurture"
}}
"""
    
    try:
        batch_result = json.loads(call(batch_prompt))
        
        # Update lead từ batch
        update_lead(lead_id, batch_result['extract'])
        update_lead(lead_id, {'chatsummary': batch_result['summary']})
        update_lead_analysis(lead_id, 
            label=batch_result['classification']['label'],
            reason=batch_result['classification']['reason'],
            route=batch_result['route']
        )
        
        print(f"✅ BATCH {lead_id}: Processed {BATCH_SIZE} messages")
        
    except Exception as e:
        print(f"Batch error {lead_id}: {e}")
    
    # Cleanup - giữ 5 tin gần nhất
    counter['pending_msgs'] = counter['pending_msgs'][-5:]