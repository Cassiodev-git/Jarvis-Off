from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class UserPromptEvent:
    prompt: str


@dataclass(slots=True, frozen=True)
class AssistantReplyEvent:
    reply: str


@dataclass(slots=True, frozen=True)
class SaveMemoryEvent:
    text: str


@dataclass(slots=True, frozen=True)
class SetProfileEvent:
    key: str
    value: str


@dataclass(slots=True, frozen=True)
class MemoryContextReadyEvent:
    prompt: str
    profile: dict[str, str]
    relevant_memories: list[str]
    history: list[dict[str, str]]


@dataclass(slots=True, frozen=True)
class SystemErrorEvent:
    event_name: str
    error: str
