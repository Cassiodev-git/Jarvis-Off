from core.event_bus import EventBus
from core.events import (
    AssistantReplyEvent,
    MemoryContextReadyEvent,
    SaveMemoryEvent,
    SetProfileEvent,
    UserPromptEvent,
)
from core.interfaces import BaseModule
from modules.memory.memory_service import MemoryService


class MemoryModule(BaseModule):
    def __init__(self, event_bus: EventBus, service: MemoryService) -> None:
        self.event_bus = event_bus
        self.service = service

    async def start(self) -> None:
        self.event_bus.subscribe("user_prompt", self._on_user_prompt)
        self.event_bus.subscribe("assistant_reply", self._on_assistant_reply)
        self.event_bus.subscribe("save_memory", self._on_save_memory)
        self.event_bus.subscribe("set_profile", self._on_set_profile)

    async def stop(self) -> None:
        self.service.repository.close()

    async def _on_user_prompt(self, data: UserPromptEvent) -> None:
        prompt = data.prompt
        profile = self.service.register_user_message(prompt)
        context = self.service.build_context(prompt)
        context["profile"] = profile
        await self.event_bus.publish(
            "memory_context_ready", MemoryContextReadyEvent(**context)
        )

    async def _on_assistant_reply(self, data: AssistantReplyEvent) -> None:
        self.service.record_message("assistant", data.reply)

    async def _on_save_memory(self, data: SaveMemoryEvent) -> None:
        if data.text.strip():
            self.service.save_memory(data.text)

    async def _on_set_profile(self, data: SetProfileEvent) -> None:
        if data.key.strip():
            self.service.update_profile(data.key, data.value)
