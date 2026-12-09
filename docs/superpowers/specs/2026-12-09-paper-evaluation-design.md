# Paper evaluation (`eval/`) design

Date: 2026-12-09. Status: draft for approval. Updated after the user's answers: the paper is the source of truth; latency comes from the full-dataset runs; column descriptions come from the SHARE authors.

## Intent

Rerun the experiments of the published paper ("Performance Analysis of a Hybrid Text-to-SQL Architecture that Integrates RAG, ICRL, and SHARE", IEEE Xplore 11798909) from this repo, so readers and examiners can reproduce its tables. The chatbot keeps using Gemini; evaluation uses Qwen3-32B, as the paper did.

Success: running the four scenarios on BIRD dev produces Table III/V/VI-style numbers close to the paper's (exact match is impossible because Qwen is sampled), plus the Table IV McNemar tests and the latency figures.

## Goals

- Scenarios from the paper (A1/B1 are numbers quoted from prior work, not rerun):
  - **Baseline**: Qwen3-32B alone, no retrieval, no correction.
  - **A2**: RAG (+ ICRL-built knowledge base) draft only.
  - **B2**: SHARE (BAM -> SAM -> LOM) and the final LLM step applied to the **Baseline run's predictions** as drafts. The prototype's B2 script does not generate drafts itself: it requires `--input_sql_path` pointing at the Baseline output (`run_inference_b2.sh`). So B2 takes a finished Baseline run directory as input, and its latency adds the Baseline's recorded draft time per item.
  - **C**: hybrid, RAG draft then SHARE then final step.
- Datasets: BIRD dev (1,534 questions) and Indonesia2SQL.
- Metrics per run: execution accuracy (EX) total and per difficulty (Easy/Medium/Hard/Extra); error type per query (correct / logic error / syntax error / timeout); latency per query and per stage, averaged per difficulty; LLM token usage.
- McNemar test between any two runs (paper: A2 vs C, B2 vs C).
- Knowledge-base build script (Chroma), since none was ever saved and A2/C need it.

## Non-goals

- Not part of the chatbot. Nothing in `src/sql_antacid` changes behavior; the chatbot stays Gemini-only.
- No offline synthetic-data generation (the ICRL loop that produced the pairs). We index the already-validated pairs.
- No SLM fine-tuning or SLM-level evaluation (BAM/SAM/LOM training metrics).
- No closed-source scenarios (A1, B1).
- No re-hosting of datasets in the repo.

## Anti-goals

- Committing datasets, databases, the Chroma DB, model weights or run outputs.
- Committing `mahasiswa.sqlite`: it is the Indonesia2SQL authors' database, which their Hugging Face repo does not ship and which has no stated license, so it is not ours to redistribute.
- Quietly changing what the paper measured (prompts, decoding, latency path) so the numbers stop being comparable.

## Constraints

- Hardware: Qwen3-32B in bf16 needs about 65 GB on one GPU; BAM/SAM/LOM go on a separate device. Devices come from config/env, never hard-coded.
- Runs are long (C at ~80 s/query is about 34 hours for BIRD dev), so every run must resume after a crash without redoing finished queries.
- CLAUDE.md: benchmark tooling stays out of the runtime package; config from env; `logging`, typed exceptions, structured results; tests use fakes, no model downloads.
- Dataset licenses: BIRD is CC BY-SA 4.0. The Indonesia2SQL Hugging Face card states no license.

## Approaches considered (how Qwen3-32B is called)

1. **In-process transformers (chosen).** Same library, bf16 precision and sampling settings as the paper, so accuracy and latency are comparable. No new dependencies (torch/transformers already in `[slm]`). Slow; needs one large GPU.
2. **Model server (vLLM/Ollama, OpenAI-compatible HTTP).** Faster reruns, tiny client, but latency is no longer comparable to the paper and the decoding implementation differs.

The user picked 1. A server client can be added later behind the same interface.

Second decision, prompts: the user chose the **paper's prompts** (ported from the prototype into `eval/`, frozen) over this repo's rewritten chatbot prompts, so results track the paper rather than the rewrite.

## Decided design

### Layout

```
eval/
  README.md            # how to download data, build the KB, run, compare
  config.py            # EvalSettings (env vars, prefix EVAL_), devices, paths
  datasets/
    bird.py            # download dev.zip, load dev.json + dev_databases
    indonesia2sql.py   # load the local cleaned set + local mahasiswa.sqlite
    share_meta.py      # SHARE column_meaning.json + dev_tables.json (schema, FKs, descriptions)
    difficulty.py      # port of the prototype's Spider-style relabel.py (4 tiers)
  qwen.py              # QwenLocalClient: transformers, thinking mode, strips <think>
  prompts.py           # paper prompts, ported verbatim from the prototype
  schema_text.py       # schema strings built from the SQLite file (with sample rows, SLM column list, FKs)
  scenarios.py         # baseline, a2, b2, c: compose Qwen client, retriever, BAM/SAM/LOM
  runner.py            # loop over items, timing per stage, checkpoint/resume, write results
  scoring.py           # EX by executing pred vs gold on SQLite, error typing, timeout
  report.py            # tables by difficulty, latency, tokens
  mcnemar.py           # paired test between two result files
  build_kb.py          # embed validated pairs into Chroma
  cli.py               # python -m eval <download|build-kb|run|score|report|compare>
tests/eval/            # unit tests with fakes and a tiny SQLite fixture
```

`eval/` imports `sql_antacid` (BAM/SAM/LOM wrappers, `HFRunner`, `ChromaRetriever`, text extraction) and is not installed as part of the package.

### Datasets

- **BIRD:** `download` fetches the official `https://bird-bench.oss-cn-beijing.aliyuncs.com/dev.zip` (the set the paper used) into a data dir from config (default `data/`, git-ignored). The dataset path is configurable, so the cleaned `birdsql/bird_sql_dev_20251106` can be pointed at later. Difficulty labels come from `difficulty.py` (port of the prototype's `datasets/bird/relabel.py`); output must reproduce the prototype's `dev_relabeled.json` counts (Easy 112 / Medium 786 / Hard 287 / Extra 349).
- **Indonesia2SQL:** the public Hugging Face CSV (`candraadiputra/DatasetIndonesia2SQL`, 499 rows) has no database and broken SQL rows, so EX cannot be computed from it. `eval/` reads the prototype's cleaned set (`indonesian2sql_labelled.json`, 457 items with evidence and difficulty, BIRD-shaped) and `mahasiswa.sqlite` (the Indonesia2SQL authors' database, obtained separately from the Hugging Face CSV) from local paths set in config. The README links the Hugging Face source and explains the cleaning gap (paper says 499; the cleaned set used has 457).

### Knowledge base

`build_kb.py` reads the synthetic pairs file (prototype `outputs/offline-phase/data-synthetic/quality-iter-1/quality-iter-01.json`), keeps `status == "valid_quality"` (7,383 pairs, the paper's count), embeds `question` with `Qwen/Qwen3-Embedding-0.6B` (L2-normalized), and writes a Chroma collection with metadata `question`, `sql`, `source_id`, matching what `ChromaRetriever` reads. Path and collection name from config. This also fills the chatbot's missing "knowledge-base build script"; it lives in `eval/` for now (see open items).

### Scenarios and prompts

**Source of truth: the paper.** The user's local prototype scripts (`scripts/online-phase/`, also copied to the git-ignored `temp_sources/`) are an older version than the code that produced the paper; the final code was lost. So the paper's description wins wherever it says something, and the scripts only fill in what the paper leaves out (prompt wording, schema formatting, decoding settings). Every such value is a per-scenario config field.

What the paper fixes, and how each scenario follows it:
- Retrieval: Qwen3-Embedding-0.6B, **TOP_K = 1**, no similarity cutoff (the A2 script's top-5 and 0.7 cutoff are outdated; the saved A2 `retrieval.txt` also shows exactly one example per question).
- Generator: Qwen3-32B. Correction: BAM/SAM/LOM (Phi-4-Mini-Instruct based).
- **Baseline**: draft with no examples. Prompt from `baseline/model_baseline.py`.
- **A2**: RAG draft (1 example). Prompt from `a2/tasi113_a2.py`.
- **B2**: SHARE + final step on the Baseline run's drafts (see Goals). SHARE/final prompts from `b2/src/prompts/for_infer.py`.
- **C**: full pipeline on its own: RAG draft (1 example), then SHARE, then final step, **on both datasets**. Code reference `c/src/`. The older Indonesian script that applied SHARE to A2's output is not followed.
- Decoding fill-ins from the scripts: temperature 0.6 for every scenario (the Baseline script's 0.8 is treated as outdated; my call, configurable), top_p 0.95, top_k 20, min_p 0, repetition_penalty 1.05, thinking on.

**Column descriptions (SHARE).** B2 and C pass column descriptions to LOM and to the final step, as SHARE does. They come from SHARE's `column_meaning.json` (keys `db_id|table|column`), published by the SHARE authors under `data/` in https://github.com/quge2023/SHARE; `download` fetches it (or reads a local path from config). Schema and foreign keys for the SLM prompts are built from BIRD's `dev_tables.json`, as the B2 code does. For Indonesia2SQL the prototype's own `column_meaning.json` and `dev_tables.json` are read from local paths. The repo's `SR_TO_SR` (LOM) prompt has no column-description slot, so `eval/` ports its own SLM prompts for LOM (and checks BAM/SAM against the B2 prompts) instead of reusing `sql_antacid.prompts.slm`; it still reuses `HFRunner` and the fence extraction.

**Latency.** Measured on the full-dataset runs, as in the paper (reference: Baseline/A2 41.16 s, B2 83.91 s, C 80.20 s per query). B2's per-item latency = the Baseline item's recorded draft time + its own SHARE and final-step time (my call; this is what makes B2 slower than C in the paper). The 100-question timing files in the prototype are not the paper's figures and are not reproduced.

`QwenLocalClient` takes chat messages (system + user), applies the chat template with `enable_thinking=True`, samples with the scenario's settings (default temperature 0.6, top_p 0.95, top_k 20, min_p 0, repetition_penalty 1.05, max_new_tokens 8192), drops the `<think>` block, and reports prompt/completion token counts. It satisfies `LLMClient.generate` for single-prompt use but scenarios call its message-level method.

BAM/SAM/LOM run through the repo's `HFRunner` (same greedy fp16 decoding as the prototype), with schema text built in the prototype's format (`schema_text.py`), not from DDL parsing. The repo wrappers return SR without the fence; the paper prompts that embed an SR re-wrap it in a ```` ```SR ```` fence to match what the prototype sent.

### Scoring

For each item: execute gold and predicted SQL on the item's SQLite DB (read-only connection), with a per-query timeout (default 30 s, configurable). EX = 1 when the result row sets are equal as sets (BIRD's rule). Error type (my call; the prototype's scorer source is lost, so Table V counts may differ slightly): `correct`; `syntax_error` when the prediction raises a SQLite error; `timeout` when it exceeds the limit; `logic_error` otherwise. Empty/missing prediction counts as `syntax_error`.

### Run output and resume

Each run writes one directory: `config.json` (scenario, dataset, model ids, decoding settings, git commit), `results.jsonl` (one line per item: id, db_id, difficulty, gold, prediction, intermediate SQL/SR, per-stage seconds, tokens, EX, error type), and `summary.json`. Resume = skip ids already in `results.jsonl`; each line is flushed on write. Scoring can also be rerun on an existing `results.jsonl`.

### Reports and McNemar

`report` prints EX by difficulty (Table III shape), error-type counts (Table V), logic errors by difficulty (Table VI), mean latency total/per stage/per difficulty, and token usage. `compare A B` pairs items by id and reports n10, n01, chi-square **without** continuity correction and its p-value (1 df). This reproduces Table IV exactly: A2 vs C 75/223 gives 73.50; B2 vs C 78/90 gives 0.86, p = 0.3545. The p-value comes from `math.erfc(sqrt(chi2/2))`, so no `statsmodels`/`scipy` dependency.

### Dependencies

An `[eval]` extra in `pyproject.toml` only if something beyond `[slm,rag]` is needed; currently nothing is (sqlglot for difficulty is already a core dependency). Downloads use the standard library.

## Left to the builder

- Exact module split inside `eval/` and CLI flag names.
- Checkpoint format details beyond "append-only JSONL, resume by id".
- Whether `difficulty.py` labels on the fly or writes a labeled copy.
- Prompt wording the paper does not give: port it from the matching prototype script listed above.

## Open items for the user

- Whether the cleaned 457-item Indonesian set can ever be published (depends on the Indonesia2SQL authors' terms).
- Whether the KB build script should later move into the chatbot package (the chatbot also needs a KB when `RAG_ENABLED=true`).
