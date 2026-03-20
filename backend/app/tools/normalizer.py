from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Citation:
    url: str
    title: str
    snippet: str


@dataclass
class ContextPayload:
    intent: str
    content: str           # formatted context string to inject into LLM prompt
    citations: list[Citation] = field(default_factory=list)

    def is_empty(self) -> bool:
        return not self.content.strip()
