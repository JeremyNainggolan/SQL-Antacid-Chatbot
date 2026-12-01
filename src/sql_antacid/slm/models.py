"""BAM, SAM and LOM: three SLMs that share a runner and differ only in their prompt.

Each method returns SR content with the ```SR fence already stripped.
"""

from sql_antacid.prompts import slm as prompts
from sql_antacid.slm.runner import TextRunner
from sql_antacid.text import extract_fenced


class _SLM:
    def __init__(self, runner: TextRunner) -> None:
        self._runner = runner

    def _sr(self, prompt: str) -> str:
        return extract_fenced(self._runner.generate(prompt), "SR")


class BAM(_SLM):
    """Base Action Model: SQL to SR, and masking of schema names in an SR."""

    def sql_to_sr(self, sql: str, schema: str) -> str:
        return self._sr(prompts.SQL_TO_SR.format(schema=schema, sql=sql))

    def mask_sr(self, sr: str) -> str:
        return self._sr(prompts.MASK_SCHEMA.format(sr=sr))


class SAM(_SLM):
    """Schema Augmented Model: fills the [MASK] slots of a masked SR."""

    def fill_schema(
        self,
        *,
        schema: str,
        highlighted_schema: str,
        question: str,
        evidence: str,
        masked_sr: str,
    ) -> str:
        return self._sr(
            prompts.FILL_IN_SCHEMA.format(
                schema=schema,
                highlighted_schema=highlighted_schema,
                question=question,
                evidence=evidence,
                masked_sr=masked_sr,
            )
        )


class LOM(_SLM):
    """Logic Optimization Model: corrects the logic of an SR."""

    def optimize(self, *, schema: str, question: str, evidence: str, sr: str) -> str:
        return self._sr(
            prompts.SR_TO_SR.format(schema=schema, question=question, evidence=evidence, sr=sr)
        )
