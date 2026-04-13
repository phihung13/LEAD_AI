# tools.py - COPY TOÀN BỘ
import re
import json
from db import update_lead, get_lead, get_conn

def extract_budget_million(text: str):
    if not text:
        return None
    text = text.lower()
    patterns = [
        r'(\d+(?:[\.,]\d+)?)\s*triệu',
        r'(\d+(?:[\.,]\d+)?)\s*tr\b',
    ]
    for p in patterns:
        m = re.search(p, text)
        if m:
            try:
                return float(m.group(1).replace(',', '.'))
            except:
                return None
    return None

def tool_update_lead_info(lead_id: int, payload: dict):
    allowed = {k: v for k, v in payload.items() if k in ['name', 'email', 'company', 'need'] and v}
    return update_lead(lead_id, allowed) or {}
def tool_search_inventory(payload: dict):
    rooms = [
        {'id': 1, 'title': 'Phòng trọ gác lửng full nội thất', 'location': 'Gò Vấp', 'price_million': 2.8},
        {'id': 2, 'title': 'Studio mini hiện đại', 'location': 'Tân Bình', 'price_million': 3.0},
        {'id': 3, 'title': 'Phòng 2 người máy lạnh', 'location': 'Phú Nhuận', 'price_million': 3.3},
        {'id': 4, 'title': 'Phòng gia đình 3N', 'location': 'Gò Vấp', 'price_million': 3.5}
    ]
    
    query = payload.get('query', '').lower()
    matches = [r for r in rooms if any(kw in query for kw in [r['location'].lower(), 'phòng', 'trọ'])]
    
    return {
        'type': 'search_inventory',
        'matches': matches[:3],
        'total_count': len(matches),
        'message': f"Found {len(matches)} matching rooms"
    }

def tool_handoff_sales(lead_id: int, payload: dict | None = None):
    lead = get_lead(lead_id)
    if not lead:
        return {'ok': False, 'reason': 'lead_not_found'}
    
    updated = update_lead(lead_id, {
        'route': 'sales',
        'status': 'sales_handoff_requested'
    })
    return {'ok': True, 'lead': updated}

def run_tool(tool_name: str, lead_id: int, tool_input: dict):
    """DISPATCHER - GỌI HÀM NÀY TỪ main.py"""
    if tool_name == 'update_lead_info':
        return tool_update_lead_info(lead_id, tool_input)
    elif tool_name == 'search_inventory':
        return tool_search_inventory(tool_input)
    elif tool_name == 'handoff_sales':
        return tool_handoff_sales(lead_id, tool_input)
    elif tool_name == 'none':
        return {'ok': True, 'tool': 'none'}
    else:
        return {'ok': False, 'reason': f'unknown_tool: {tool_name}'}