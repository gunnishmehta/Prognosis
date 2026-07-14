from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.pipeline import PipelineError, answer

app = FastAPI(title="Text-to-SQL Healthcare Analytics")


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=500)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ask")
def ask(req: AskRequest) -> dict:
    try:
        return answer(req.question)
    except PipelineError as e:
        if e.stage == "guardrail":
            # Guardrail rejection reasons are safe and useful to surface directly.
            raise HTTPException(status_code=422, detail={"stage": e.stage, "message": e.message})
        # Execution/LLM failures may embed raw DB errors or generated SQL;
        # the full detail is already captured server-side via log_event.
        raise HTTPException(
            status_code=500,
            detail={"stage": e.stage, "message": "Request failed. See server logs for details."},
        )
