from typing import Any

from core.interfaces import BaseBrainProvider


class BrainService:
    def __init__(self, provider: BaseBrainProvider, system_prompt: str) -> None:
        self.provider = provider
        self.system_prompt = system_prompt

    def _system_message(self, context: dict[str, Any]) -> str:
        profile = context.get("profile", {})
        memories = context.get("relevant_memories", [])
        profile_text = "\n".join(f"- {key}: {value}" for key, value in profile.items())
        memory_text = "\n".join(f"- {memory}" for memory in memories)
        additions = [self.system_prompt]
        if profile_text:
            additions.append(f"\nPerfil do usuário:\n{profile_text}")
        if memory_text:
            additions.append(f"\nLembranças relevantes:\n{memory_text}")
        return "".join(additions)

    async def answer(self, context: dict[str, Any]) -> str:
        messages = [{"role": "system", "content": self._system_message(context)}]
        messages.extend(context.get("history", []))
        messages.append({"role": "user", "content": str(context.get("prompt", ""))})
        return await self.provider.generate(messages)
