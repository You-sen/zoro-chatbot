import os
import redis
import json
from typing import List, Optional, Dict, Any, Callable, Awaitable
from datetime import datetime
from dotenv import load_dotenv
from app.models.schemas import HistoryItem

load_dotenv()

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
REDIS_DB = int(os.getenv("REDIS_DB", 0))

CACHE_TTL_HOURS = int(os.getenv("CACHE_TTL_HOURS", 24))

CHAT_CONTEXT_WINDOW = 15
MAX_REDIS_HISTORY = 30

TEMP_ANON_TTL_SECONDS = 24 * 3600
TEMP_ANON_MAX_MESSAGES = 5
TEMP_ANON_HISTORY_KEEP = 4


class SessionCacheManager:
    def __init__(self):
        try:
            self.redis_client = redis.from_url(REDIS_URL, db=REDIS_DB)
            self.redis_client.ping()
        except Exception as e:
            print(f"[Redis] Connection failed: {e}. Cache disabled.")
            self.redis_client = None

    # ---------------- Keys ----------------
    def _key_history(self, chat_id: str) -> str:
        return f"chat:{chat_id}:history"

    def _key_archive(self, chat_id: str) -> str:
        return f"chat:{chat_id}:archive_summary"

    def _key_context(self, chat_id: str) -> str:
        return f"chat:{chat_id}:context_summary"

    def _key_temp_history(self, user_id: str) -> str:
        return f"temp:{user_id}:history"

    def _key_temp_count(self, user_id: str) -> str:
        return f"temp:{user_id}:count"

    # ---------------- Helpers ----------------
    def _set_ttl(self, key: str, value: str):
        if not self.redis_client:
            return
        ttl = CACHE_TTL_HOURS * 3600
        self.redis_client.setex(key, ttl, value)

    def _safe_json_load(self, data: Any):
        if not data:
            return []
        if isinstance(data, bytes):
            data = data.decode("utf-8")
        try:
            return json.loads(data)
        except:
            return []

    # ---------------- Main History ----------------
    def get_history(self, chat_id: str) -> List[HistoryItem]:
        if not self.redis_client or not chat_id:
            return []

        try:
            raw = self.redis_client.get(self._key_history(chat_id))
            items = self._safe_json_load(raw)
            return [HistoryItem(**i) for i in items]
        except Exception as e:
            print(f"[Redis] get_history error: {e}")
            return []

    def get_recent_history(self, chat_id: str) -> List[HistoryItem]:
        history = self.get_history(chat_id)
        return history[-CHAT_CONTEXT_WINDOW:]

    def get_history_page(self, chat_id: str, page: int = 1, page_size: int = 20):
        history = self.get_history(chat_id)

        page = max(page, 1)
        page_size = max(page_size, 1)

        start = (page - 1) * page_size
        end = start + page_size

        return history[start:end]

    # ---------------- Summaries ----------------
    def get_archive_summary(self, chat_id: str) -> str:
        return self._get_string(self._key_archive(chat_id))

    def get_context_summary(self, chat_id: str) -> str:
        return self._get_string(self._key_context(chat_id))

    def _get_string(self, key: str) -> str:
        if not self.redis_client:
            return ""
        try:
            val = self.redis_client.get(key)
            if isinstance(val, bytes):
                return val.decode("utf-8")
            return val or ""
        except:
            return ""

    def get_context_for_ai(self, chat_id: str):
        return {
            "history": self.get_recent_history(chat_id),
            "summary": self.get_context_summary(chat_id),
        }

    # ---------------- Update History ----------------
    async def update_history_and_summary(
        self,
        chat_id: str,
        new_message: str,
        new_response: str,
        summarize_fn: Callable[[List[HistoryItem], str], Awaitable[str]],
    ):
        if not self.redis_client or not chat_id:
            return

        try:
            history = self.get_history(chat_id)

            history.append(
                HistoryItem(
                    message=new_message,
                    response=new_response,
                    timestamp=datetime.utcnow().isoformat(),
                )
            )

            archive_summary = self.get_archive_summary(chat_id)

            # Trim old messages
            if len(history) > MAX_REDIS_HISTORY:
                dropped = history[:-MAX_REDIS_HISTORY]
                history = history[-MAX_REDIS_HISTORY:]

                if dropped:
                    archive_summary = await summarize_fn(dropped, archive_summary)

            # Context summary
            older = history[:-CHAT_CONTEXT_WINDOW]
            context_summary = archive_summary

            if older:
                context_summary = await summarize_fn(older, archive_summary)

            # Save
            self._set_ttl(
                self._key_history(chat_id),
                json.dumps([i.model_dump() for i in history]),
            )

            self._set_ttl(self._key_archive(chat_id), archive_summary or "")
            self._set_ttl(self._key_context(chat_id), context_summary or "")

        except Exception as e:
            print(f"[Redis] update_history error: {e}")

    # ---------------- Clear ----------------
    def clear_session(self, chat_id: str):
        if not self.redis_client or not chat_id:
            return

        try:
            self.redis_client.delete(
                self._key_history(chat_id),
                self._key_archive(chat_id),
                self._key_context(chat_id),
            )
        except Exception as e:
            print(f"[Redis] clear_session error: {e}")

    # ---------------- TEMP CHAT ----------------
    def get_temp_history(self, user_id: str) -> List[HistoryItem]:
        if not self.redis_client or not user_id:
            return []

        try:
            raw = self.redis_client.get(self._key_temp_history(user_id))
            items = self._safe_json_load(raw)
            return [HistoryItem(**i) for i in items]
        except:
            return []

    def get_temp_message_count(self, user_id: str) -> int:
        if not self.redis_client or not user_id:
            return 0

        try:
            val = self.redis_client.get(self._key_temp_count(user_id))
            if isinstance(val, bytes):
                val = val.decode("utf-8")
            return int(val or 0)
        except:
            return 0

    def can_send_temp_message(self, user_id: str) -> bool:
        return self.get_temp_message_count(user_id) < TEMP_ANON_MAX_MESSAGES

    def update_temp_history(self, user_id: str, message: str, response: str):
        if not self.redis_client or not user_id:
            return

        try:
            history = self.get_temp_history(user_id)

            history.append(
                HistoryItem(
                    message=message,
                    response=response,
                    timestamp=datetime.utcnow().isoformat(),
                )
            )

            history = history[-TEMP_ANON_HISTORY_KEEP:]

            count = self.get_temp_message_count(user_id) + 1

            self.redis_client.setex(
                self._key_temp_history(user_id),
                TEMP_ANON_TTL_SECONDS,
                json.dumps([i.model_dump() for i in history]),
            )

            self.redis_client.setex(
                self._key_temp_count(user_id),
                TEMP_ANON_TTL_SECONDS,
                str(count),
            )

        except Exception as e:
            print(f"[Redis] update_temp_history error: {e}")


# Global instance
memory_service = SessionCacheManager()