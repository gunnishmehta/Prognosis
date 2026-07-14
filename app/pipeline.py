import time

import pandas as pd
from sqlalchemy import text

from app.config import settings
from app.db import engine
from app.llm import call_llm, extract_sql
from app.observability import log_event
from app.schema_introspect import get_schema_prompt
from app.sql_guard import UnsafeQueryError, validate_and_harden

SQL_SYSTEM = """You are a careful analytics engineer. Convert the user's \
question into ONE PostgreSQL SELECT query.
Rules:
- Output ONLY the SQL. No explanation, no markdown.
- Use ONLY these tables and columns (do not invent any):
{schema}
- SELECT statements only. Never write INSERT/UPDATE/DELETE/DDL.
- Prefer explicit JOINs. Alias aggregates clearly.
- Use PostgreSQL syntax only, never MySQL syntax. In particular:
  - To pull a date part, use EXTRACT(YEAR FROM some_date), never YEAR(some_date).
  - There is no AGE(date, integer) function. birth_year is a plain integer \
column (not a date), so compute age as \
(EXTRACT(YEAR FROM CURRENT_DATE) - birth_year), not AGE(...).
- Text comparisons (e.g. status, encounter_type) must match the exact \
lowercase values used in the schema/data (e.g. 'paid', 'denied', 'pending'), \
never capitalized variants.
- If the question cannot be answered, return: SELECT 'unanswerable' AS note;"""

SUMMARY_SYSTEM = (
    "Summarize the query result for a non-technical user in 2 sentences. "
    "Do not invent numbers not present in the data."
)


class PipelineError(Exception):
    def __init__(self, stage: str, message: str) -> None:
        self.stage, self.message = stage, message
        super().__init__(f"[{stage}] {message}")


def answer(question: str) -> dict:
    t0 = time.perf_counter()
    schema = get_schema_prompt()

    try:
        gen = call_llm(SQL_SYSTEM.format(schema=schema), question)
    except Exception as e:
        log_event("llm_error", question=question, stage="sql_generation", reason=str(e))
        raise PipelineError("llm", str(e))

    raw_sql = extract_sql(gen.text)

    try:
        safe_sql = validate_and_harden(raw_sql, settings.max_row_limit)
    except UnsafeQueryError as e:
        log_event("guard_reject", question=question, raw_sql=raw_sql, reason=str(e))
        raise PipelineError("guardrail", str(e))

    try:
        with engine.connect() as c:
            df = pd.read_sql(text(safe_sql), c)
    except Exception as e:
        log_event("exec_error", question=question, sql=safe_sql, reason=str(e))
        raise PipelineError("execution", str(e))

    preview = df.head(20).to_dict(orient="records")
    summ = call_llm(SUMMARY_SYSTEM, f"Question: {question}\nData: {preview}")

    latency_ms = round((time.perf_counter() - t0) * 1000, 1)
    total_tokens = (
        gen.prompt_tokens + gen.completion_tokens
        + summ.prompt_tokens + summ.completion_tokens
    )

    log_event(
        "answer_ok", question=question, sql=safe_sql,
        rows=len(df), latency_ms=latency_ms, tokens=total_tokens,
    )

    return {
        "question": question,
        "sql": safe_sql,
        "row_count": len(df),
        "rows": preview,
        "summary": summ.text.strip(),
        "latency_ms": latency_ms,
        "tokens": total_tokens,
    }
