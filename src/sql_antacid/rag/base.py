from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Example:
    """A similar question/SQL pair retrieved from the knowledge base."""

    question: str
    sql: str


class Retriever(Protocol):
    def retrieve(self, question: str) -> list[Example]: ...
