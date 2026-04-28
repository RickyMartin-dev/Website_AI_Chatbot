import threading
from typing import List, Dict
from langchain_core.messages import BaseMessage
from src.logger import get_logger

logger = get_logger(__name__)


class MemoryStore:
    def __init__(self):
        self._store: Dict[str, List[BaseMessage]] = {}
        self._lock = threading.Lock()

    def get_history(self, session_id: str) -> List[BaseMessage]:
        with self._lock:
            history = list(self._store.get(session_id, []))
            if history:
                logger.info("Session HIT session_id=%s history_length=%d", session_id, len(history))
            else:
                logger.info("Session MISS session_id=%s (new session)", session_id)
            return history

    def set_history(self, session_id: str, messages: List[BaseMessage]):
        with self._lock:
            self._store[session_id] = messages
            logger.info("Session updated session_id=%s message_count=%d", session_id, len(messages))
