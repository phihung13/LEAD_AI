import json
from pathlib import Path
from app.db.db import update_lead, get_lead
from app.services.llm import call_llm as call


def safe_json_loads(raw: str, fallback: dict) -> dict:
    try:
        raw = raw.strip()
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


def tool_update_lead_info(lead_id: int, payload: dict):
    allowed = {k: v for k, v in (payload or {}).items() if k in ['name', 'email', 'company', 'need'] and v}
    return update_lead(lead_id, allowed) or {}


def load_rooms():
    room_file = Path(__file__).parent.parent.parent / 'data' / 'room.json'
    try:
        data = json.loads(room_file.read_text(encoding='utf-8'))
        return data if isinstance(data, list) else []
    except Exception:
        return []


# ── Memory / tracking helpers ──────────────────────────────────────

def _room_fingerprint(room: dict) -> str:
    """Unique key để nhận diện phòng đã show."""
    parts = [
        str(room.get('title', '')).strip(),
        str(room.get('address', room.get('location', ''))).strip(),
        str(room.get('price_million', room.get('price', ''))).strip(),
    ]
    return '|'.join(parts).lower()


def _load_memory(lead_id: int) -> dict:
    lead = get_lead(lead_id)
    raw = (lead or {}).get('memory_state', '') or ''
    intro_only = lead.get('need_intro_only', False)
    try:
        state = json.loads(raw)
        if not isinstance(state, dict):
            return {}
        # FORCE RESET shown nếu intro mode hoặc memory rỗng
        if intro_only or not state.get('shown_fingerprints'):
            state['shown_fingerprints'] = []
        return state
    except Exception:
        return {'shown_fingerprints': []}



def _save_memory(lead_id: int, state: dict):
    update_lead(lead_id, {'memory_state': json.dumps(state, ensure_ascii=False)})


# ── Pre-filter bằng code (nhanh & chính xác hơn LLM) ──────────────

def _pre_filter(rooms: list, constraints: dict) -> tuple[list, list[str], dict]:
    """
    Lọc cứng trước khi đưa LLM.
    Trả về (filtered_rooms, skipped_reasons, filter_stats).
    """
    filtered = rooms[:]
    skipped: list[str] = []
    total_before = len(rooms)

    # --- Location ---
    loc = (constraints.get('location') or '').strip()
    if loc:
        loc_l = loc.lower()
        # Tìm theo district hoặc address hoặc location
        before = len(filtered)
        filtered = [
            r for r in filtered
            if loc_l in str(r.get('district', '')).lower()
            or loc_l in str(r.get('address', '')).lower()
            or loc_l in str(r.get('location', '')).lower()
        ]
        if len(filtered) < before:
            skipped.append(f'location={loc}')

    # --- Budget min (trên X triệu) ---
    bmin = constraints.get('budget_min')
    if bmin is not None:
        try:
            budget_min = float(bmin)
            before = len(filtered)
            filtered = [r for r in filtered if float(r.get('price_million', 0)) >= budget_min]
            if len(filtered) < before:
                skipped.append(f'budget_min={budget_min}M')
        except (ValueError, TypeError):
            pass

    # --- Budget max (dưới X triệu) ---
    bmax = constraints.get('budget_max')
    if bmax is not None:
        try:
            budget_max = float(bmax)
            before = len(filtered)
            filtered = [r for r in filtered if float(r.get('price_million', 999)) <= budget_max]
            if len(filtered) < before:
                skipped.append(f'budget_max={budget_max}M')
        except (ValueError, TypeError):
            pass

    # --- Area ---
    amin = constraints.get('area_min_m2')
    if amin is not None:
        try:
            a = float(amin)
            filtered = [r for r in filtered if float(r.get('area_m2', 0)) >= a]
        except (ValueError, TypeError):
            pass

    amax = constraints.get('area_max_m2')
    if amax is not None:
        try:
            a = float(amax)
            filtered = [r for r in filtered if float(r.get('area_m2', 9999)) <= a]
        except (ValueError, TypeError):
            pass

    # --- Must-have features ---
    must_have = constraints.get('must_have') or []
    if isinstance(must_have, list):
        for feat in must_have:
            fl = str(feat).lower().strip()
            if not fl:
                continue
            before = len(filtered)
            filtered = [
                r for r in filtered
                if fl in json.dumps(r, ensure_ascii=False).lower()
            ]
            if len(filtered) < before:
                skipped.append(f'must_have={feat}')

    filter_stats = {
        'total_rooms': total_before,
        'after_hard_filter': len(filtered),
        'constraints_applied': len(skipped),
    }

    return filtered, skipped, filter_stats


# ── Fallback search (khi LLM thất bại) ────────────────────────────

def _simple_keyword_search(rooms: list, query: str, shown_fps: list[str]) -> list[dict]:
    """
    Tìm kiếm đơn giản bằng keyword matching khi LLM không khả dụng.
    Ưu tiên phòng chưa show.
    """
    q_lower = query.lower()
    keywords = [w.strip() for w in q_lower.split() if len(w.strip()) > 1]

    scored = []
    for r in rooms:
        room_text = json.dumps(r, ensure_ascii=False).lower()
        score = sum(1 for kw in keywords if kw in room_text)
        if score > 0:
            fp = _room_fingerprint(r)
            if fp in shown_fps:
                score -= 0.5  # hạ điểm phòng đã show
            scored.append((score, r))

    scored.sort(key=lambda x: -x[0])
    results = []
    for score, r in scored[:3]:
        results.append({
            'title': r.get('title', ''),
            'location': r.get('district', r.get('location', '')),
            'price': r.get('price', ''),
            'features': r.get('features', ''),
            'reason': f'Khớp từ khóa ({score:.0f} điểm)',
        })
    return results


# ── Main search ────────────────────────────────────────────────────

def tool_search_inventory(lead_id: int, payload: dict):
    rooms = load_rooms()
    if not rooms:
        return {
            'type': 'search_inventory',
            'matches': [],
            'total_count': 0,
            'exact_match': False,
            'message': 'Chưa có dữ liệu phòng.',
        }

    query = str((payload or {}).get('query', '') or '')
    constraints = (payload or {}).get('constraints', {}) or {}
    reset_context = constraints.get('reset_context', False)
    
    # PARSE BUDGET từ query "trên/dưới/từ >5tr"
    import re
    q_lower = query.lower()
    budget_match = re.search(r'(trên|dưới|từ|>|<)(\s+)?(\d+(?:\.\d+)?)(tr|triệu)', q_lower)
    if budget_match:
        _, _, num_str, unit = budget_match.groups()
        budget_num = float(num_str.replace(',', '.'))
        op = budget_match.group(1)
        if op in ['trên', '>']:
            constraints['budget_min'] = budget_num
        elif op in ['dưới', '<']:
            constraints['budget_max'] = budget_num
        print(f"Parsed budget: {op} {budget_num}tr → constraints updated")


    # ── Memory: phòng đã show ──
    memory = _load_memory(lead_id)
    shown_fps: list[str] = memory.get('shown_fingerprints', [])
    if reset_context:
        shown_fps = []

    # ── Pre-filter cứng ──
    hard_filtered, skipped, filter_stats = _pre_filter(rooms, constraints)

    # Nếu lọc cứng ra 0 nhưng có constraint, nới lỏng để tìm gần nhất
    if hard_filtered:
        candidate_pool = hard_filtered
        exact_pool = True
    else:
        # Thử nới lỏng: bỏ từng constraint một
        relaxed_pool = rooms

        # Nếu có location nhưng không có phòng, thử chỉ filter location
        loc = (constraints.get('location') or '').strip()
        if loc and skipped:
            loc_l = loc.lower()
            location_only = [
                r for r in rooms
                if loc_l in str(r.get('district', '')).lower()
                or loc_l in str(r.get('address', '')).lower()
                or loc_l in str(r.get('location', '')).lower()
            ]
            if location_only:
                relaxed_pool = location_only

        candidate_pool = relaxed_pool
        exact_pool = False

# Đảm bảo search_pool luôn được định nghĩa cho cả 2 nhánh và giảm context
    search_pool = candidate_pool[:25]  # Luôn giới hạn <=25, an toàn cho cả nhánh if/else

    # ── Ưu tiên phòng chưa show, nhưng nếu refuse nhiều → reset partial ── (chỉ cho nhánh else)
    if not exact_pool:  # Chỉ apply logic ưu tiên new_rooms khi nới lỏng (nhánh else)
        new_rooms = [r for r in search_pool if _room_fingerprint(r) not in shown_fps]
        all_previously_shown = (len(new_rooms) == 0 and len(shown_fps) > 0)

        if all_previously_shown and len(shown_fps) > 5:  # Refuse nhiều → nới
            shown_fps = shown_fps[-3:]  # Giữ 3 cũ, forget rest
            new_rooms = [r for r in search_pool if _room_fingerprint(r) not in shown_fps]

        if new_rooms:
            search_pool = new_rooms
        elif candidate_pool:
            search_pool = candidate_pool[:25]
        else:
            search_pool = rooms[:25]

    # ── Gọi LLM để chọn & xếp hạng ──
    prompt = f"""
You are a real-estate inventory search engine.
Select the best matching rooms from the dataset based on the user's query and constraints.

CRITICAL RULES:
1. ONLY return rooms that exist in the dataset below. Do NOT invent rooms.
2. DIVERSITY: when the user asks for a list, or mentions a location without narrow filters, return exactly 3 DIFFERENT rooms if available.
3. FILTERING:
   - location: only rooms in that district/area.
   - budget_min: only rooms with price_million >= budget_min (user said "trên/từ/hơn" a price).
   - budget_max: only rooms with price_million <= budget_max (user said "dưới/tối đa" a price).
   - features: only rooms that have the requested features.
4. If no room matches ALL constraints exactly, pick the 1-2 CLOSEST rooms and set exact_match=false.
5. Do NOT repeat rooms whose fingerprint appears in "already_shown" below.
6. Each match MUST have a concise "reason" explaining why it fits.
7. SORT by relevance: best match first.
8. Return ONLY valid JSON — no markdown, no explanation.

User request: "{query}"
Constraints: {json.dumps(constraints, ensure_ascii=False)}
Already shown fingerprints (DO NOT repeat these rooms): {json.dumps(shown_fps[-20:], ensure_ascii=False)}

Rooms dataset:
{json.dumps(search_pool, ensure_ascii=False)}

Return JSON:
{{
  "matches": [
    {{
      "title": "...",
      "location": "...",
      "price": "...",
      "features": "...",
      "reason": "Why it matches or is closest"
    }}
  ],
  "total_count": 0,
  "exact_match": true,
  "message": "Found X rooms matching" or "No exact match, showing closest alternatives"
}}
"""
    try:
        raw = call(prompt).strip()
        data = safe_json_loads(raw, {
            'matches': [], 'total_count': 0,
            'exact_match': False,
            'message': 'Không tìm thấy phòng phù hợp.',
        })

        matches = data.get('matches', [])
        if not isinstance(matches, list):
            matches = []

        # Fallback: nếu LLM không trả match nhưng có phòng trong pool
        if not matches and search_pool:
            matches = _simple_keyword_search(search_pool, query, shown_fps)
            exact_pool = False

        matches = matches[:3]  # tối đa 3 lựa chọn

        # ── Cập nhật memory: đánh dấu đã show ──
        for m in matches:
            m_title = str(m.get('title', '')).lower().strip()
            for r in search_pool:
                if str(r.get('title', '')).lower().strip() == m_title:
                    fp = _room_fingerprint(r)
                    if fp not in shown_fps:
                        shown_fps.append(fp)
                    break

        # Giữ tối đa 30 fingerprint
        shown_fps = shown_fps[-30:]

        memory['shown_fingerprints'] = shown_fps
        memory['last_search'] = {
            'query': query[:200],
            'location': constraints.get('location'),
            'budget_min': constraints.get('budget_min'),
            'budget_max': constraints.get('budget_max'),
            'area_min': constraints.get('area_min_m2'),
            'area_max': constraints.get('area_max_m2'),
            'must_have': constraints.get('must_have'),
        }
        _save_memory(lead_id, memory)

        exact_match = data.get('exact_match', exact_pool)

        # Top recommendation (luôn có 1 đề xuất hàng đầu)
        top_recommendation = None
        if matches:
            top_recommendation = matches[0]
            top_recommendation['sales_reason'] = f"Căn tốt nhất khớp nhu cầu: {top_recommendation.get('reason', '')}. Gợi ý xem ngay!"

        # Tạo message mô tả
        if matches:
            if exact_match:
                msg = f'Tìm thấy {len(matches)} căn phù hợp.'
            else:
                msg = f'Không có căn khớp hoàn toàn, gợi ý {len(matches)} căn gần nhất.'
        else:
            msg = 'Không tìm thấy phòng phù hợp với yêu cầu.'

        return {
            'type': 'search_inventory',
            'matches': matches,
            'total_count': int(data.get('total_count', len(matches)) or len(matches)),
            'exact_match': exact_match,
            'message': msg,
            'all_previously_shown': all_previously_shown,
            'skipped_constraints': skipped,
            'top_recommendation': top_recommendation,
        }
    except Exception:
        # Fallback: keyword search nếu LLM lỗi
        fallback_matches = _simple_keyword_search(search_pool if 'search_pool' in dir() else rooms, query, shown_fps)
        return {
            'type': 'search_inventory',
            'matches': fallback_matches,
            'total_count': len(fallback_matches),
            'exact_match': False,
            'message': f'Tìm thấy {len(fallback_matches)} căn (tìm kiếm cơ bản).',
            'all_previously_shown': False,
            'skipped_constraints': [],
        }


def tool_handoff_sales(lead_id: int, payload: dict | None = None):
    lead = get_lead(lead_id)
    if not lead:
        return {'ok': False, 'reason': 'lead_not_found'}
    updated = update_lead(lead_id, {'route': 'sales', 'status': 'sales_handoff_requested'})
    return {'ok': True, 'lead': updated}


def run_tool(tool_name: str, lead_id: int, tool_input: dict):
    if tool_name == 'update_lead_info':
        return tool_update_lead_info(lead_id, tool_input)
    if tool_name == 'search_inventory':
        return tool_search_inventory(lead_id, tool_input)
    if tool_name == 'handoff_sales':
        return tool_handoff_sales(lead_id, tool_input)
    if tool_name == 'none':
        return {'ok': True, 'tool': 'none'}
    return {'ok': False, 'reason': f'unknown_tool: {tool_name}'}
