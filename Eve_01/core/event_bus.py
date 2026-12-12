import asyncio
import inspect
import logging
from collections import defaultdict
from collections.abc import Awaitable, Callable
from typing import Any

from core.events import SystemErrorEvent


Callback = Callable[[Any], Awaitable[None] | None]
logger = logging.getLogger(__name__)


class EventBus:
    def __init__(self) -> None:
        self._subscribers: dict[str, list[Callback]] = defaultdict(list)

    def subscribe(self, event_name: str, callback: Callback) -> None:
        if callback not in self._subscribers[event_name]:
            self._subscribers[event_name].append(callback)

    async def publish(self, event_name: str, data: Any = None) -> None:
        tasks = [asyncio.create_task(self._invoke(callback, data))
                 for callback in self._subscribers.get(event_name, [])]
        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            errors = [result for result in results if isinstance(result, Exception)]
            for error in errors:
                logger.error(
                    "Erro processando evento '%s': %s",
                    event_name,
                    error,
                    exc_info=(type(error), error, error.__traceback__),
                )
            if errors and event_name != "system_error":
                await self.publish(
                    "system_error",
                    SystemErrorEvent(event_name=event_name, error=str(errors[0])),
                )

    async def _invoke(self, callback: Callback, data: Any) -> None:
        result = callback(data)
        if inspect.isawaitable(result):
            await result
