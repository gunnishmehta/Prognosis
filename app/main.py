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
        code = 422 if e.stage == "guardrail" else 500
        raise HTTPException(status_code=code, detail={"stage": e.stage, "message": e.message})
