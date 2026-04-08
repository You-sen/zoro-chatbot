from pydantic import BaseModel
from typing import List, Optional


class HistoryItem(BaseModel):
    message: str
    response: str
    timestamp: Optional[str] = None
    
class ChatRequest(BaseModel):
    session_id: str
    message: str

class ChatResponse(BaseModel):
    response: str
