"""Orchestration of the repair pipeline. No model loading and no prompt text lives here."""

from dataclasses import dataclass, field

from sql_antacid.llm.base import LLMClient
from sql_antacid.prompts import llm as llm_prompts
from sql_antacid.rag.base import Example, Retriever
from sql_antacid.schema import parse_ddl
from sql_antacid.slm.models import BAM, LOM, SAM
from sql_antacid.text import extract_sql


@dataclass(frozen=True)
class PipelineResult:
    final_sql: str
    initial_sql: str
    sr_initial: str
    sr_masked: str
    sr_augmented: str
    sr_final: str
    examples: list[Example] = field(default_factory=list)


class SqlAntacidPipeline:
    def __init__(
        self,
        *,
        llm: LLMClient,
        bam: BAM,
        sam: SAM,
        lom: LOM,
        retriever: Retriever | None = None,
        dialect: str = "sqlite",
    ) -> None:
        self._llm = llm
        self._bam = bam
        self._sam = sam
        self._lom = lom
        self._retriever = retriever
        self._dialect = dialect

    def run(self, *, question: str, evidence: str, ddl: str) -> PipelineResult:
        schema = parse_ddl(ddl, self._dialect)
        slm_schema = schema.to_slm_text()

        examples = self._retriever.retrieve(question) if self._retriever else []

        initial_sql = extract_sql(
            self._llm.generate(
                llm_prompts.draft_prompt(
                    ddl=ddl, examples=examples, question=question, evidence=evidence
                )
            )
        )

        sr_initial = self._bam.sql_to_sr(initial_sql, slm_schema)
        sr_masked = self._bam.mask_sr(sr_initial)
        # No schema linking yet, so the highlighted schema is the full schema (as in the prototype).
        sr_augmented = self._sam.fill_schema(
            schema=slm_schema,
            highlighted_schema=slm_schema,
            question=question,
            evidence=evidence,
            masked_sr=sr_masked,
        )
        sr_final = self._lom.optimize(
            schema=slm_schema, question=question, evidence=evidence, sr=sr_augmented
        )

        final_sql = extract_sql(
            self._llm.generate(
                llm_prompts.final_prompt(
                    ddl=ddl,
                    foreign_keys=schema.foreign_keys_text(),
                    question=question,
                    evidence=evidence,
                    sr=sr_final,
                    dialect=self._dialect,
                )
            )
        )

        return PipelineResult(
            final_sql=final_sql,
            initial_sql=initial_sql,
            sr_initial=sr_initial,
            sr_masked=sr_masked,
            sr_augmented=sr_augmented,
            sr_final=sr_final,
            examples=examples,
        )
