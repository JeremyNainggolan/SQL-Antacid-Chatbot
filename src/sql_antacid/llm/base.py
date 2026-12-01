from typing import Protocol


class LLMClient(Protocol):
    """The main LLM. The pipeline depends only on this interface."""

    def generate(self, prompt: str) -> str: ...
