"""Loads a Hugging Face causal LM and runs greedy chat generation (needs the `slm` extra)."""

import logging
from typing import Protocol

from sql_antacid.exceptions import GenerationError, ModelLoadError
from sql_antacid.prompts.slm import SYSTEM_PROMPT

logger = logging.getLogger(__name__)

_STOP_STRINGS = (
    "<|tool_call|>",
    "```<|tool_call|>",
    "<|end|>",
    "<|user|>",
    "<|system|>",
    "<|endoftext|>",
)


class TextRunner(Protocol):
    """Anything that turns a user prompt into model text. Lets tests use a fake."""

    def generate(self, prompt: str) -> str: ...


class HFRunner:
    def __init__(self, model_path: str, device: str = "cuda:0", max_new_tokens: int = 800) -> None:
        try:
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer

            self._torch = torch
            self._device = torch.device(device)
            self._max_new_tokens = max_new_tokens

            try:
                self._tokenizer = AutoTokenizer.from_pretrained(model_path, trust_remote_code=True)
            except ValueError as e:
                # Some tokenizer configs name a class this transformers version does not know.
                if "TokenizersBackend" not in str(e):
                    raise
                logger.warning("Unknown tokenizer class; retrying with use_fast=True")
                self._tokenizer = AutoTokenizer.from_pretrained(
                    model_path, trust_remote_code=True, tokenizer_class=None, use_fast=True
                )

            # trust_remote_code: the SLM repos are tagged custom_code.
            self._model = AutoModelForCausalLM.from_pretrained(
                model_path, torch_dtype=torch.float16, trust_remote_code=True
            ).to(self._device)
            self._model.eval()
            self._stop_ids = self._build_stop_ids()
        except Exception as e:
            raise ModelLoadError(f"Failed to load SLM '{model_path}': {e}") from e
        logger.info("Loaded SLM %s on %s", model_path, device)

    def _build_stop_ids(self) -> list[int]:
        ids: set[int] = set()
        for token in ("<|end|>", "<|endoftext|>"):
            ids.update(self._tokenizer.encode(token, add_special_tokens=False))
        if self._tokenizer.eos_token_id is not None:
            ids.add(self._tokenizer.eos_token_id)
        return sorted(ids)

    def generate(self, prompt: str) -> str:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ]
        text = self._tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        encoded = self._tokenizer(text, return_tensors="pt")
        keep = ("input_ids", "attention_mask")
        inputs = {k: v.to(self._device) for k, v in encoded.items() if k in keep}
        try:
            with self._torch.inference_mode():
                output = self._model.generate(
                    **inputs,
                    max_new_tokens=self._max_new_tokens,
                    do_sample=False,
                    repetition_penalty=1.05,
                    eos_token_id=self._stop_ids,
                    pad_token_id=self._tokenizer.eos_token_id,
                    use_cache=True,
                )
        except Exception as e:
            raise GenerationError(f"SLM generation failed: {e}") from e

        new_tokens = output[0][inputs["input_ids"].shape[1] :]
        raw = self._tokenizer.decode(new_tokens, skip_special_tokens=True)
        for stop in _STOP_STRINGS:
            raw = raw.split(stop)[0]
        return raw.strip()
