import asyncio
from typing import Any

from ollama import AsyncClient

from core.interfaces import BaseBrainProvider


class OllamaProvider(BaseBrainProvider):
    def __init__(
        self,
        model: str,
        keep_alive: str,
        host: str | None = None,
        timeout: float = 60.0,
    ) -> None:
        self.model = model
        self.keep_alive = keep_alive
        self.timeout = timeout
        self._model_validated = False
        self.client = AsyncClient(host=host) if host else AsyncClient()

    @property
    def name(self) -> str:
        return "ollama"

    async def generate(self, messages: list[dict[str, str]]) -> str:
        await self._ensure_model()
        try:
            response: Any = await asyncio.wait_for(
                self.client.chat(
                    model=self.model,
                    messages=messages,
                    keep_alive=self.keep_alive,
                ),
                timeout=self.timeout,
            )
        except TimeoutError as error:
            raise RuntimeError(
                f"Tempo limite excedido ao consultar o Ollama ({self.timeout:.1f}s)."
            ) from error
        except Exception as error:
            raise RuntimeError(
                f"Não foi possível consultar o Ollama para o modelo '{self.model}': {error}"
            ) from error
        if isinstance(response, dict):
            content = response.get("message", {}).get("content", "")
        else:
            message = getattr(response, "message", None)
            content = getattr(message, "content", "")
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("O Ollama retornou uma resposta vazia.")
        return content.strip()

    async def _ensure_model(self) -> None:
        if self._model_validated:
            return
        try:
            response: Any = await asyncio.wait_for(
                self.client.list(), timeout=self.timeout
            )
        except TimeoutError as error:
            raise RuntimeError(
                f"Tempo limite excedido ao verificar o Ollama ({self.timeout:.1f}s)."
            ) from error
        except Exception as error:
            raise RuntimeError(
                f"O Ollama está inacessível ou não está em execução: {error}"
            ) from error

        models = response.get("models", []) if isinstance(response, dict) else getattr(response, "models", [])
        names = {
            name
            for model in models
            if (name := self._model_name(model)) is not None
        }
        if self.model not in names:
            raise RuntimeError(
                f"O modelo Ollama '{self.model}' não está instalado. Modelos disponíveis: "
                f"{', '.join(sorted(names)) or 'nenhum'}."
            )
        self._model_validated = True

    @staticmethod
    def _model_name(model: Any) -> str | None:
        if isinstance(model, dict):
            name = model.get("name") or model.get("model")
        else:
            name = getattr(model, "name", None) or getattr(model, "model", None)
        return str(name) if name else None
