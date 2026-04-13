from pydantic import BaseModel

class LeadCreate(BaseModel):
    name: str
    email: str
    company: str
    need: str
    
class LeadAnalysis(BaseModel):
    label: str
    reason: str
 
class LeadResponse(BaseModel):
    id: int
    name: str
    email: str
    company: str
    need: str
    analysis: LeadAnalysis