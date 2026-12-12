from core.event_bus import EventBus
from core.events import AssistantReplyEvent, MemoryContextReadyEvent
from core.interfaces import BaseModule
from modules.brain.brain_service import BrainService


class BrainModule(BaseModule):
    def __init__(self, event_bus: EventBus, service: BrainService) -> None:
        self.event_bus = event_bus
        self.service = service

    async def start(self) -> None:
        self.event_bus.subscribe("memory_context_ready", self._on_context_ready)

    async def stop(self) -> None:
        return None

    async def _on_context_ready(self, data: MemoryContextReadyEvent) -> None:
        context = {
            "prompt": data.prompt,
            "profile": data.profile,
            "relevant_memories": data.relevant_memories,
            "history": data.history,
        }
        reply = await self.service.answer(context)
        await self.event_bus.publish("assistant_reply", AssistantReplyEvent(reply))
