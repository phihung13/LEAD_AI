# db.py
leads = []
next_id = 1

def create_lead(data: dict):
    global next_id
    item = {"id": next_id, **data, "label": None, "reason": None}
    leads.append(item)
    next_id += 1
    return item

def list_leads():
    return leads

def get_lead(lead_id: int):
    for lead in leads:
        if lead["id"] == lead_id:
            return lead
    return None