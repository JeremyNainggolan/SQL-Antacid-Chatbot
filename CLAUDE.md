# CLAUDE.md

Guidance for Claude Code when working in this repo. `README.md` explains the project to humans; this file tells you how to work on it. Do not duplicate the README here, read it for the pipeline overview.

## Project in one paragraph

SQL Antacid generates SQL from natural language and repairs the first draft. Pipeline: RAG → LLM draft → BAM (SQL→SR, mask) → SAM (fill schema) → LOM (fix SR logic) → LLM final SQL. BAM, SAM and LOM are our own fine-tuned SLMs; the main LLM is swappable.

## Source of truth for the legacy prototype

The research prototype lives at `D:\College\TASI-2526-113\after-semhas\src\chatbot\` (read-only reference; never edit it). Key files: `src/infer/run.py` (pipeline), `src/infer/share_models.py` (BAM/SAM/LOM), `src/infer/rag_models.py`, `src/prompt/for_infer.py` (prompts), `src/call_models/qwen.py` (LLM).

This repo is a clean rewrite, not a copy. Port behavior, not bugs.

## Domain vocabulary

- **SR**: pandas-like intermediate representation (`df.where(...)`, `.select(...)`). Ignores joins. Always wrapped in a ```` ```SR ```` fence.
- **Mask**: replacing table/column names in an SR with `[MASK]`, leaving only the logic template.
- **Evidence**: extra hint text mapping question phrases to schema/values.
- **BAM** = Base Action Model (SQL→SR, and masking). **SAM** = Schema Augmented Model (fills `[MASK]` slots). **LOM** = Logic Optimization Model (corrects SR logic). Use these exact expansions.
- **Schema** = the user's pasted `CREATE TABLE` DDL. It is input only. The product never returns DDL, only a SQL query. Note the prototype's SLM prompts describe schema as a list of `` `table`.`column` `` strings, so the DDL must be parsed/converted for BAM/SAM/LOM (needs a DDL parser; check the SLMs' training format before deciding).

## Target layout (proposed, adjust as it grows)

```
src/sql_antacid/
  config.py        # settings from env vars; no hard-coded paths or devices
  pipeline.py      # orchestration only; no model loading, no prompt text
  api/             # FastAPI app, request/response schemas
  llm/             # LLMClient interface + gemini.py (only provider for now)
  schema/          # DDL parsing: CREATE TABLE -> table/column list for the SLM prompts
  slm/             # base loader + bam.py, sam.py, lom.py
  rag/             # embedder, ChromaDB retriever, KB build script
  prompts/         # prompt templates (one module per stage)
tests/
```

## Conventions

- Python 3.11+, type hints everywhere, `ruff` for lint/format, `pytest` for tests (add to `pyproject.toml` when created; keep this section updated with real commands).
- Config comes from environment variables / a settings class. Never hard-code device IDs, model paths, or API keys. Never commit secrets or model weights.
- The LLM is Google Gemini, behind an interface (`generate(prompt) -> str`, plus optional streaming). Pipeline code must not import a specific provider. Use the official `google-genai` SDK; the model name and `GEMINI_API_KEY` come from config/env, never hard-coded (model names change often, so check current docs before choosing a default).
- Gemini has no `<think>` tags in its output like Qwen3; drop the prototype's `_extract_reasoning_and_content` logic and just extract the ```` ```sqlite ```` fence.
- Prototype prompts say "SQLite expert". Decide the target dialect explicitly (still open) and keep it in config.
- SLM wrappers share one base class for loading, chat templating, generation and `` ```SR `` fence extraction. Each subclass only builds its prompt.
- Prompts are plain templates in `prompts/`, tested for placeholders. Keep English prompt text; code comments and logs in English.
- Use `logging`, not `print`. No emoji in logs.
- Pipeline functions return structured results (dataclass/pydantic) including intermediate SQL/SR, so stages are testable and debuggable.
- Stage failures raise typed exceptions; do not wrap everything in a bare `except Exception` and re-raise a string.

## Known defects in the prototype (do NOT carry over)

1. `run.py` imports `src.prompts...` but the folder is `src/prompt`; imports are inconsistent across files.
2. `RAGRetriever.retrieve(question)` takes one arg and returns a tuple, but `run.py` calls it with `(question, evidence)` and iterates the result as a list of dicts.
3. `engine.py` unpacks `initialize_system()` into two values and calls `process_prompt` without `schema`; `process_prompt_stream` calls `api_infer_stream`, which does not exist.
4. `qwen.py` ignores its `device` argument and hard-codes `cuda:1`; `run.py` puts LLM and SLMs on the same GPU.
5. `col_desc` is computed from RAG but never used, while the LOM prompt promises column descriptions. `fk_dic` is always `"{}"`. `highlighted_schema` is just the full schema (no schema linking).
6. `utils.py` is mostly BIRD/Spider benchmark tooling (`generate_pk_fk`, `check_schema`, ...) and unrelated to serving; keep it out of the runtime package (put in a `scripts/` or `eval/` dir if still needed).
7. `knowledge/` and `scripts/` are empty in the prototype; the code expects a Chroma DB at `knowledge_base/tasi113_knowledge_base` (collection `text2sql_knowledge_base`) with metadata fields `question`, `sql`, `source_id`. Document or rebuild this in the new repo.
8. `CORS allow_origins=["*"]` with credentials, and `@app.on_event` (deprecated; use lifespan). Fix when building the API.

## Behavior worth preserving

- SLM decoding is greedy (`do_sample=False`), fp16, `max_new_tokens=800`, stop on `<|end|>` / `<|endoftext|>` / EOS; output is trimmed to the first ```` ```SR ```` block.
- Tokenizer loading has a fallback for the "TokenizersBackend" error; keep it.
- Initial draft prompt: use only schema tables/columns, backtick odd identifiers, adapt (not copy) RAG examples, output SQL only in one code block.
- Final SQL is extracted from a fence before returning it (`text.extract_sql` accepts `sql`, `sqlite` or untagged).
- Embeddings are L2-normalized; retrieval top-k was 1 and de-duplicates on `source_id`.

## Working rules

- Don't run or download the SLMs / LLM unless asked; they are large. Prefer unit tests with fake model objects.
- Ask before adding heavy dependencies or changing the model/provider choice.
- Decision log: rewrite in this repo (not in-place refactor); Gemini is the LLM; users supply DDL and receive SQL only.
- Keep README (user-facing) and CLAUDE.md (assistant-facing) in sync: when a command or layout changes, update the commands/layout here and the setup/usage in README.

## Commands

Windows, from the repo root, using the venv at `.venv`:

```
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"          # light deps, enough for tests
.venv\Scripts\python -m pip install -e ".[slm,rag]"       # heavy: torch, transformers, chromadb (GPU)
.venv\Scripts\python -m pytest                            # tests use fakes, no models/network
.venv\Scripts\python -m ruff check . ; .venv\Scripts\python -m ruff format .
.venv\Scripts\python -m uvicorn sql_antacid.api.app:create_app --factory   # needs .env, loads models
```

Copy `.env.example` to `.env` first. `GEMINI_API_KEY` and `GEMINI_MODEL` are required to start the real app.

## Current state

Implemented and unit-tested with fakes: DDL parser, prompts, text extraction, BAM/SAM/LOM wrappers, pipeline, API. **Not yet exercised against real models:** `GeminiClient`, `HFRunner`, `ChromaRetriever`. Still missing: streaming, knowledge-base build script, evaluation script, dialect decision beyond the `SQL_DIALECT` setting, and verification that `Schema.to_slm_text()` matches the SLM training format (the Hugging Face model cards are empty; they are 4B `phi3`-tagged models with custom code).

Intentional deviations from the prototype: SLM wrappers return SR with the fence already stripped; LLM prompts use a ```` ```sql ```` fence and the LLM gets the user's raw DDL (SLMs get the column list); the final prompt no longer mentions column descriptions; the DDL's foreign keys are now passed to the final prompt.
