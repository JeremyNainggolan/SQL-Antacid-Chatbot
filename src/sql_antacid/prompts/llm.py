"""Prompts for the main LLM (Gemini): the first draft and the final SQL from a repaired SR."""

from collections.abc import Sequence

from sql_antacid.rag.base import Example


def system_prompt(dialect: str) -> str:
    return f"You are a world-class {dialect} expert."


_DRAFT = """\
Your task is to generate a correct and executable SQL query.

Follow these strict rules:
1. Only use tables and columns from the provided schema.
2. Use backticks (`) for column names with spaces or special characters.
3. Use evidence mappings when provided.
4. Learn from the reference examples but adapt to the current question.
5. Do not hallucinate tables or columns.
6. Output ONLY the final SQL query inside a single ```sql code block.
7. Do NOT include explanations, comments, or reasoning in the output.

### DATABASE SCHEMA
{schema}

{examples}

### QUESTION
{question}

### EVIDENCE
{evidence}
"""

_FINAL = """\
You are an expert {dialect} SQL generator. Given a refined Schema Reasoning (SR), \
the database schema, foreign key relationships and a question, \
generate the final correct {dialect} SQL query.

### Schema:
{schema}

### Foreign Keys:
{foreign_keys}

### Question:
{question}

### Evidence:
{evidence}

### Schema Reasoning:
{sr}

Generate the final SQL query. Wrap it inside ```sql ... ```.
"""


def _format_examples(examples: Sequence[Example]) -> str:
    return "\n\n".join(f"-- Question: {e.question}\n-- SQL: {e.sql}" for e in examples)


def draft_prompt(*, ddl: str, examples: Sequence[Example], question: str, evidence: str) -> str:
    return _DRAFT.format(
        schema=ddl, examples=_format_examples(examples), question=question, evidence=evidence
    )


def final_prompt(
    *, ddl: str, foreign_keys: str, question: str, evidence: str, sr: str, dialect: str
) -> str:
    return _FINAL.format(
        dialect=dialect,
        schema=ddl,
        foreign_keys=foreign_keys,
        question=question,
        evidence=evidence,
        sr=sr,
    )
