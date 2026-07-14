import re
from dataclasses import dataclass

import httpx

from app.config import settings


@dataclass
class LLMResult:
    text: str
    prompt_tokens: int = 0
    completion_tokens: int = 0


def _call_ollama(system: str, prompt: str) -> LLMResult:
    r = httpx.post(
        f"{settings.ollama_host}/api/chat",
        json={
            "model": settings.llm_model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "stream": False,
            "options": {"temperature": 0},
        },
        timeout=120,
    )
    r.raise_for_status()
    d = r.json()
    return LLMResult(
        text=d["message"]["content"],
        prompt_tokens=d.get("prompt_eval_count", 0),
        completion_tokens=d.get("eval_count", 0),
    )


def call_llm(system: str, prompt: str) -> LLMResult:
    # To use a hosted provider, implement _call_http and branch on settings.
    return _call_ollama(system, prompt)


def extract_sql(raw: str) -> str:
    """Strip code fences / prose the model may add."""
    m = re.search(r"```(?:sql)?\s*(.*?)```", raw, re.DOTALL | re.IGNORECASE)
    sql = m.group(1) if m else raw
    return sql.strip().rstrip(";").strip()
