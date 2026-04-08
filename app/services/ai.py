import os
from typing import List, AsyncGenerator, Optional

from dotenv import load_dotenv
from groq import Groq

from app.models.schemas import ChatRequest, ChatResponse, HistoryItem
from app.services.memory import memory_service

load_dotenv()

MODEL = os.getenv("MODEL", "llama-3.1-8b-instant")


class Chat:
    def __init__(self):
        self.client = Groq(api_key=os.getenv("GROQ_API_KEY"))

    async def dummy_summary(self, messages, existing_summary):
        return existing_summary or ""

    async def get_response(self, request: ChatRequest) -> ChatResponse:
        try:
            session_id = request.session_id

            # Get full history from Redis
            history_items = memory_service.get_history(session_id) or []

            # Build Groq/OpenAI format messages
            messages = [
                {
                    "role": "system",
                    "content": "You are ZORO, a helpful AI assistant."
                }
            ]

            for item in history_items:
                messages.append({"role": "user", "content": item.message})
                messages.append({"role": "assistant", "content": item.response})

            messages.append({"role": "user", "content": request.message})

            completion = self.client.chat.completions.create(
                model=MODEL,
                messages=messages,
                temperature=0.3,
                max_tokens=1024,
            )

            response_text = completion.choices[0].message.content.strip()

            # Save to Redis
            await memory_service.update_history_and_summary(
                chat_id=session_id,
                new_message=request.message,
                new_response=response_text,
                summarize_fn=self.dummy_summary
            )

            return ChatResponse(response=response_text)

        except Exception as e:
            raise Exception(f"Chat error: {str(e)}")