# SQL Antacid

An AI chatbot that generates SQL queries from natural language, then **repairs** its own first draft.

A single LLM pass often produces SQL that is almost right: a wrong column, a missing filter, an extra `SELECT`. SQL Antacid takes that first draft and runs it through three small language models (SLMs), each with one job, before the LLM writes the final query.

> **Status:** early development. This repository is a clean rewrite of the research prototype (TASI-113). The design below is what we are building toward.

## Paper

This project is based on the following published paper:

> Susi Eva Maria Purba, Jeremy Mart Valentino Nainggolan, Yohana Natalia Siahaan, and Liony Tamara Lewinsky. **"Performance Analysis of a Hybrid Text-to-SQL Architecture that Integrates RAG, ICRL, and SHARE."** IEEE. [IEEE Xplore](https://ieeexplore.ieee.org/document/11798909)

The paper evaluates a hybrid Text-to-SQL architecture: retrieval-augmented generation (RAG) over question-SQL pairs, in-context reinforcement learning (ICRL) with validated synthetic training data, and the SHARE hierarchical self-correction framework (the BAM, SAM and LOM models used here). On queries of varying complexity, the hybrid had the highest overall execution accuracy, with a statistically significant gain over the retrieval-only baseline. Its edge over SHARE alone was not statistically significant. It was also tested on questions in Indonesian. If you use this work, please cite the paper.

## How it works

```
 question + evidence + schema (DDL)
              │
              ▼
   ┌─────────────────────┐
   │ 1. RAG retrieval    │  Qwen3-Embedding-0.6B + ChromaDB → similar (question, SQL) examples
   └──────────┬──────────┘
              ▼
   ┌─────────────────────┐
   │ 2. LLM draft        │  schema + examples + question → initial SQL
   └──────────┬──────────┘
              ▼
   ┌─────────────────────┐
   │ 3. BAM              │  SQL → SR (pandas-like intermediate representation), then mask
   │                     │  table/column names so only the logic template remains
   └──────────┬──────────┘
              ▼
   ┌─────────────────────┐
   │ 4. SAM              │  fill the [MASK] slots with the correct schema elements
   └──────────┬──────────┘
              ▼
   ┌─────────────────────┐
   │ 5. LOM              │  review the SR against question/evidence and fix logic errors
   └──────────┬──────────┘
              ▼
   ┌─────────────────────┐
   │ 6. LLM final        │  repaired SR + schema → final SQL
   └──────────┬──────────┘
              ▼
          final SQL
```

**SR** (schema reasoning) is a pandas-style pseudo-code that sits between natural language and SQL, for example:

```
df1 = df.where(element = Business_Hours.business_id, filter = 12)
res = df1.select(Business_Hours.opening_time)
```

Repairing the SR is easier and more reliable than repairing SQL text directly, because joins are implicit and the logic is explicit step by step.

## Models

| Role | Model | Notes |
|------|-------|-------|
| Main LLM | Google Gemini (via API; model name is configurable) | Writes the draft and the final SQL. The prototype used Qwen3-32B locally |
| Embeddings | [Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) | RAG retrieval |
| BAM (Base Action Model) | [martvalentino/tasi113-bam](https://huggingface.co/martvalentino/tasi113-bam) | SQL → SR, and SR masking |
| SAM (Schema Augmented Model) | [martvalentino/tasi113-sam](https://huggingface.co/martvalentino/tasi113-sam) | Fills masked schema slots |
| LOM (Logic Optimization Model) | [martvalentino/tasi113-lom](https://huggingface.co/martvalentino/tasi113-lom) | Corrects SR logic |

## Scope

- The user pastes their `CREATE TABLE` statements (DDL) as the schema, then asks a question.
- The chatbot outputs a SQL query only. It never outputs DDL statements, and it does not execute queries.
- Target dialect: SQLite in the prototype.

## API (planned)

`POST /generate-sql`

```json
{
  "question": "How many stores opened in 2023?",
  "evidence": "opened in 2023 means open_year = 2023",
  "schema": "CREATE TABLE stores (...);"
}
```

Response:

```json
{ "final_sql": "SELECT COUNT(*) FROM stores WHERE open_year = 2023;" }
```

Also planned: `GET /health`.

## Web app

`web/sqlantacid` is the chatbot front end: Laravel 13 + Inertia + React (TypeScript, Tailwind, shadcn/ui).

```
Browser ──► Laravel (web/sqlantacid) ──► Python API (FastAPI, port 8001) ──► Gemini + BAM/SAM/LOM
```

- The user pastes `CREATE TABLE` statements, optionally adds evidence, asks a question, and gets SQL back.
- Guests can chat; signed-in users (register/login) also get their chats saved and listed under **Recents** in the sidebar.
- Laravel calls the Python service server-side, so the service URL is never exposed to the browser. Configure it with `SQL_ANTACID_API_URL`.
- Responses are not streamed yet.

```bash
cd web/sqlantacid
composer install && npm install
cp .env.example .env && php artisan key:generate    # set DB_* and SQL_ANTACID_API_URL
php artisan migrate
composer dev                                         # Laravel + queue + Vite
```

Run the Python API on port 8001 (`uvicorn sql_antacid.api.app:create_app --factory --port 8001`) so it does not clash with `php artisan serve` on 8000. Tests: `composer test` (needs PHP's `pdo_sqlite`) and `npm run types:check`.

## Getting started

Requirements: Python 3.11+, a CUDA GPU for the three SLMs, and a Google Gemini API key.

```bash
python -m venv .venv
.venv\Scripts\activate                      # Linux/macOS: source .venv/bin/activate
pip install -e ".[slm,rag]"                 # add ,dev for tests and linting
copy .env.example .env                      # then set GEMINI_API_KEY and GEMINI_MODEL
uvicorn sql_antacid.api.app:create_app --factory
```

Models load at startup and can take a while. The first run downloads the SLMs from Hugging Face. The service is untested against the real models so far; the unit tests (`pytest`) use fakes.

Add `?debug=true` to `/generate-sql` to also get the intermediate SQL and SR from each stage.

## Contributing

Developer and AI-assistant conventions live in [CLAUDE.md](CLAUDE.md).

## License

The code is released under the [MIT License](LICENSE).

The fine-tuned models are not covered by the MIT License. Each carries the license of its training data:

| Model | License |
|-------|---------|
| [tasi113-bam](https://huggingface.co/martvalentino/tasi113-bam) | CC BY-SA 4.0 |
| [tasi113-sam](https://huggingface.co/martvalentino/tasi113-sam) | CC BY-SA 4.0 |
| [tasi113-lom](https://huggingface.co/martvalentino/tasi113-lom) | CC BY-NC 4.0 (non-commercial) |

Because LOM is non-commercial, running the full pipeline with these models is limited to non-commercial use. The BIRD dataset used for evaluation is CC BY-SA 4.0.
