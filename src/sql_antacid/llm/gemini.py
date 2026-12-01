from google import genai
from google.genai import types

from sql_antacid.exceptions import GenerationError


class GeminiClient:
    def __init__(
        self, *, api_key: str, model: str, system_prompt: str, temperature: float = 0.0
    ) -> None:
        if not api_key:
            raise ValueError("GEMINI_API_KEY is not set.")
        if not model:
            raise ValueError("GEMINI_MODEL is not set.")
        self._client = genai.Client(api_key=api_key)
        self._model = model
        self._config = types.GenerateContentConfig(
            system_instruction=system_prompt, temperature=temperature
        )

    def generate(self, prompt: str) -> str:
        try:
            response = self._client.models.generate_content(
                model=self._model, contents=prompt, config=self._config
            )
        except Exception as e:
            raise GenerationError(f"Gemini request failed: {e}") from e
        if not response.text:
            raise GenerationError("Gemini returned an empty response.")
        return response.text
