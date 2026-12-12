import asyncio

from core.config_loader import ConfigLoader
from core.event_bus import EventBus
from modules.brain.brain_module import BrainModule
from modules.brain.brain_service import BrainService
from modules.brain.ollama_provider import OllamaProvider
from modules.cli.terminal_module import TerminalModule
from modules.memory.memory_module import MemoryModule
from modules.memory.memory_service import MemoryService
from modules.memory.repository import MemoryRepository


async def run() -> None:
    config = ConfigLoader()
    event_bus = EventBus()
    repository = MemoryRepository(config.get("memory", "db_path", "data/eve_memory.db"))
    memory = MemoryModule(
        event_bus,
        MemoryService(repository, config.get("memory", "max_short_term", 6)),
    )
    brain = BrainModule(
        event_bus,
        BrainService(
            OllamaProvider(
                config.get("providers", "ollama_model", "qwen2.5:3b"),
                config.get("providers", "ollama_keep_alive", "30s"),
                timeout=float(config.get("providers", "ollama_timeout", 60)),
            ),
            config.get("assistant", "system_prompt", ""),
        ),
    )
    terminal = TerminalModule(event_bus)
    shutdown = asyncio.Event()

    async def on_shutdown(_: object) -> None:
        shutdown.set()

    event_bus.subscribe("shutdown", on_shutdown)
    modules = [memory, brain, terminal]
    try:
        for module in modules:
            await module.start()
        await shutdown.wait()
    finally:
        for module in reversed(modules):
            await module.stop()


if __name__ == "__main__":
    asyncio.run(run())
