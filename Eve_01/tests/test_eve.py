import asyncio
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from core.event_bus import EventBus
from core.events import SystemErrorEvent
from modules.brain.ollama_provider import OllamaProvider
from modules.memory.memory_service import MemoryService
from modules.memory.repository import MemoryRepository


class FakeOllamaClient:
    def __init__(self, response: dict | None = None, delay: float = 0) -> None:
        self.response = response or {
            "message": {"content": "resposta de teste"}
        }
        self.delay = delay
        self.list_calls = 0
        self.chat_calls = 0

    async def list(self) -> dict:
        self.list_calls += 1
        return {"models": [{"name": "test-model"}]}

    async def chat(self, **_: object) -> dict:
        self.chat_calls += 1
        if self.delay:
            await asyncio.sleep(self.delay)
        return self.response


class EventBusTests(unittest.IsolatedAsyncioTestCase):
    async def test_callback_error_is_logged_and_published(self) -> None:
        bus = EventBus()
        errors: list[SystemErrorEvent] = []

        async def broken(_: object) -> None:
            raise RuntimeError("falha controlada")

        async def receive_error(data: SystemErrorEvent) -> None:
            errors.append(data)

        bus.subscribe("input", broken)
        bus.subscribe("system_error", receive_error)
        await bus.publish("input")

        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0].event_name, "input")
        self.assertIn("falha controlada", errors[0].error)


class MemoryServiceTests(unittest.TestCase):
    def test_profile_cache_is_loaded_once_and_updated_in_ram(self) -> None:
        with TemporaryDirectory() as directory:
            repository = MemoryRepository(Path(directory) / "eve.db")
            repository.upsert_profile("nome", "Cássio")
            service = MemoryService(repository, max_short_term=2)

            self.assertEqual(service.register_user_message("Olá"), {"nome": "Cássio"})
            service.update_profile(" Preferência ", " respostas diretas ")
            self.assertEqual(
                service.build_context("teste")["profile"],
                {"nome": "Cássio", "preferência": "respostas diretas"},
            )
            service.record_message("assistant", "Tudo certo")
            service.record_message("user", "Outra mensagem")
            self.assertEqual(len(service.short_term), 2)
            repository.close()


class OllamaProviderTests(unittest.IsolatedAsyncioTestCase):
    async def test_validates_model_and_returns_content(self) -> None:
        client = FakeOllamaClient()
        provider = OllamaProvider("test-model", "5m", timeout=1)
        provider.client = client

        result = await provider.generate([{"role": "user", "content": "oi"}])

        self.assertEqual(result, "resposta de teste")
        self.assertEqual(client.list_calls, 1)
        self.assertEqual(client.chat_calls, 1)

    async def test_rejects_missing_model(self) -> None:
        provider = OllamaProvider("missing-model", "5m", timeout=1)
        provider.client = FakeOllamaClient()

        with self.assertRaisesRegex(RuntimeError, "não está instalado"):
            await provider.generate([])

    async def test_times_out_chat(self) -> None:
        provider = OllamaProvider("test-model", "5m", timeout=0.01)
        provider.client = FakeOllamaClient(delay=0.1)

        with self.assertRaisesRegex(RuntimeError, "Tempo limite excedido"):
            await provider.generate([])


if __name__ == "__main__":
    unittest.main()
