from abc import ABC, abstractmethod


class BaseModule(ABC):
    @abstractmethod
    async def start(self) -> None:
        ...

    @abstractmethod
    async def stop(self) -> None:
        ...


class BaseBrainProvider(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @abstractmethod
    async def generate(self, messages: list[dict[str, str]]) -> str:
        ...
