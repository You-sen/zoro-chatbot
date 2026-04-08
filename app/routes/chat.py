from fastapi import APIRouter, HTTPException
from app.models.schemas import ChatRequest, ChatResponse
from app.services.ai import Chat
from app.services.memory import memory_service

router = APIRouter(tags=["Chatbot-Without-Login"])


@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    try:
        chat = Chat()
        return await chat.get_response(request)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history/{session_id}")
def get_history(session_id: str):
    history = memory_service.get_history(session_id)

    if not history:
        raise HTTPException(status_code=404, detail="Session not found")

    return {
        "session_id": session_id,
        "history": history
    }


@router.delete("/history/{session_id}")
def delete_history(session_id: str):
    memory_service.clear_session(session_id)
    return {"message": "Session cleared"}