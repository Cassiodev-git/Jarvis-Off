from collections import deque
from typing import Any

from modules.memory.repository import MemoryRepository


class MemoryService:
    def __init__(self, repository: MemoryRepository, max_short_term: int = 6) -> None:
        self.repository = repository
        self._profile_cache: dict[str, str] = {
            key.strip().lower(): value
            for key, value in self.repository.fetch_profile().items()
        }
        self.short_term: deque[dict[str, str]] = deque(maxlen=max_short_term)

    def register_user_message(self, text: str) -> dict[str, str]:
        self.record_message("user", text)
        return dict(self._profile_cache)

    def record_message(self, role: str, content: str) -> None:
        message = {"role": role, "content": content}
        self.short_term.append(message)
        self.repository.add_chat_message(role, content)

    def save_memory(self, text: str) -> None:
        self.repository.add_memory(text)

    def update_profile(self, key: str, value: str) -> None:
        normalized_key = key.strip().lower()
        normalized_value = value.strip()
        self.repository.upsert_profile(normalized_key, normalized_value)
        self._profile_cache[normalized_key] = normalized_value

    def build_context(self, prompt: str) -> dict[str, Any]:
        return {
            "prompt": prompt,
            "profile": dict(self._profile_cache),
            "relevant_memories": self.repository.search_memories(prompt),
            "history": list(self.short_term)[:-1],
        }
