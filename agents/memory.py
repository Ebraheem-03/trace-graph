"""Two-tier memory: short-term conversation + long-term Case File summaries."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

from shared.schemas import Message


@dataclass
class ConversationMemory:
    """Short-term: last N turns kept verbatim, older turns summarised."""
    max_turns: int = 12
    _buffer: deque[Message] = field(default_factory=deque)
    summary: str = ""

    def append(self, message: Message) -> None:
        self._buffer.append(message)
        if len(self._buffer) > self.max_turns:
            self._compact()

    def _compact(self) -> None:
        # Drop oldest pair, append a placeholder note. (Real impl: summarise via LLM.)
        while len(self._buffer) > self.max_turns:
            self._buffer.popleft()

    def messages(self) -> list[Message]:
        return list(self._buffer)


@dataclass
class CaseFile:
    """Long-term: durable summary of a saved investigation."""
    case_id: str
    title: str
    summary: str
    citations: list[str]
