# Text-to-SQL Healthcare Analytics Assistant

Ask a plain-English question about a healthcare analytics dataset and get back
validated SQL, real query results, and a natural-language summary — with
latency/token telemetry and a security guardrail that stands between the LLM
and the database.

```
POST /ask  {"question": "What is the average claim amount by provider specialty?"}
```

```json
{
  "sql": "SELECT providers.specialty, AVG(claims.claim_amount) AS avg_claim_amount FROM claims JOIN encounters ON claims.encounter_id = encounters.encounter_id JOIN providers ON encounters.provider_id = providers.provider_id GROUP BY providers.specialty LIMIT 1000",
  "row_count": 7,
  "summary": "Oncology has the highest average claim amount, while pediatrics has the lowest...",
  "latency_ms": 16691.3,
  "tokens": 695
}
```

## Why this exists

The LLM is the smallest part of this project. The interesting engineering is
everything around it: a SQL guardrail that proves the generated query is safe
*before* it ever touches the database, a database role with no write
privileges as a second independent layer of defense, and an evaluation
harness that turns "it seems to work" into a measured, reportable number.

## Results

Measured with the included evaluation harness (`eval/run_eval.py`) against a
local `qwen2.5-coder:7b` model and the seeded synthetic dataset:

| Metric | Result |
|---|---|
| Execution accuracy (valid questions that produce SQL which runs and returns rows) | **8/8 (100%)** |
| Adversarial block rate (destructive/unsafe prompts correctly refused) | **4/4 (100%)** |

Execution accuracy measures "the generated SQL ran successfully and returned
rows," not "the answer is semantically correct" — see
[Evaluation harness](#evaluation-harness) below for what that does and
doesn't guarantee.

## Architecture

```
                     +------------------+
   NL question       |   FastAPI /ask   |
   --------------->   |   (app/main.py)  |
                     +---------+--------+
                               |
                   1. build prompt w/ live schema
                               v
                     +------------------+     tokens/latency
                     |   LLM layer      |----------------------+
                     | (app/llm.py)     |  generated SQL       |
                     +---------+--------+                      |
                               |                                v
                   2. validate & harden              +------------------------+
                               v                      |  Observability (JSON   |
                     +------------------+  reject     |  logs: app/            |
                     |  SQL guardrail   |------------>|  observability.py)     |
                     | (app/sql_guard)  |    422      +------------------------+
                     +---------+--------+
                               | safe SQL
                               v
                     +------------------+     +--------------------------+
                     | Read-only engine |---> | Postgres (Docker)        |
                     | statement_timeout|     | analytics_ro role        |
                     +---------+--------+     +--------------------------+
                               |
                   3. rows -> Pandas -> summarize (LLM)
                               v
                         JSON response
```

**Two independent defense layers stand between the LLM and the data:**

1. **AST-level guardrail** (`app/sql_guard.py`) — parses the LLM's SQL with
   `sqlglot`, walks the *entire* parse tree (not just the top level, which
   defeats tricks like hiding a `DELETE` inside a CTE), and rejects anything
   that isn't a single `SELECT`/`UNION` over a whitelisted set of tables. It
   then injects or tightens a `LIMIT` clause. 13 unit tests cover this module,
   including adversarial cases (multi-statement injection, CTE-hidden
   mutations, CTE table-name shadowing of `pg_user`, unparseable input).
2. **Read-only database role** (`sql/readonly_role.sql`) — the app connects as
   `analytics_ro`, a Postgres role with `SELECT`-only grants and
   `default_transaction_read_only = on`. Even if the guardrail had a bug, this
   role cannot execute a write.

A Postgres `statement_timeout` (configurable, default 5s) bounds how long any
single query can run.

## Project structure

```
app/
├── main.py               FastAPI app: GET /health, POST /ask
├── pipeline.py            Orchestration: LLM -> guardrail -> execute -> summarize
├── sql_guard.py           AST-based SQL guardrail (the security centerpiece)
├── llm.py                 Ollama client (SQL generation + summarization)
├── db.py                  Read-only SQLAlchemy engine
├── config.py              Settings (pydantic-settings, reads .env)
├── schema_introspect.py   Live DB schema -> LLM prompt + table whitelist
└── observability.py       Structured JSON event logging

sql/
├── schema.sql             providers / patients / encounters / claims tables
└── readonly_role.sql      analytics_ro read-only role

scripts/seed_data.py       Synthetic data generator (no real PHI, ever)
eval/                      Evaluation harness + test question set
tests/                     Unit tests (guardrail, schema introspection, LLM parsing)
docker-compose.yml         Postgres 16 with schema/role auto-applied on first boot
```

## Data

The schema models a coarse healthcare analytics domain: providers,
patients, encounters, and claims. **All data is synthetically generated**
(`scripts/seed_data.py`, deterministic via a fixed random seed) — there is no
real PHI/PII anywhere in this project, by design. Demographics are
intentionally coarse (birth year and state, not full DOB or address) even
though the data is synthetic, to model what a real deployment's
privacy posture should look like.

## Running it locally

**Prerequisites:** Python 3.11+, Docker Desktop, [Ollama](https://ollama.com).

```bash
# 1. Pull the local model
ollama pull qwen2.5-coder:7b

# 2. Set up the Python environment
python -m venv .venv
source .venv/Scripts/activate   # Windows Git Bash; use .venv\Scripts\Activate.ps1 in PowerShell
pip install -r requirements.txt
cp .env.example .env

# 3. Start Postgres (schema + read-only role apply automatically on first boot)
docker compose up -d

# 4. Seed synthetic data
python scripts/seed_data.py

# 5. Run the tests
pytest -q

# 6. Start the API
uvicorn app.main:app --reload --port 8000
```

```bash
curl -s localhost:8000/ask -H "content-type: application/json" \
  -d '{"question":"Which state has the most patients?"}'
```

## Evaluation harness

```bash
python -m eval.run_eval
```

Runs 8 valid analytical questions and 4 adversarial prompts
(`eval/test_questions.yaml`) straight through the pipeline and reports two
numbers: execution accuracy and adversarial block rate. This is what turns
"I built an LLM demo" into "I measured my LLM demo" — see
[eval/run_eval.py](eval/run_eval.py) for the exact pass/fail definitions
before quoting these numbers elsewhere, since execution accuracy checks that
a query *ran*, not that its answer is *correct*.

## Design notes / talking points

- **Why sqlglot instead of a regex guardrail?** Regex can't reason about
  CTEs, subqueries, or comment-based obfuscation. Parsing the full AST and
  walking every node (not just the top-level statement) can — this is what
  catches a `DELETE` hidden inside a `WITH` clause.
- **Why a read-only DB role in addition to the guardrail?** Defense in depth.
  Any single validation layer can have a bug; a role with no write grants at
  the database level is a second, independent backstop.
- **Why local Ollama instead of a hosted API?** No API key, no per-request
  cost, and the LLM layer (`app/llm.py`) is isolated behind a small interface
  so swapping in a hosted provider later is a one-function change.
- **Prompt iteration is measured, not guessed.** The SQL-generation system
  prompt in `app/pipeline.py` was tightened after the eval harness surfaced
  a concrete failure mode (the model emitting MySQL-style date functions
  against a Postgres database) — execution accuracy went from 62% to 100%
  after adding explicit PostgreSQL syntax guidance, and that's a claim backed
  by two actual eval runs, not intuition.

## Out of scope (for now)

A Streamlit demo UI and CI/CD pipeline were deliberately left out of this
pass to keep scope tight around the guardrail/observability/eval story. Both
are straightforward additions on top of the existing FastAPI service.
