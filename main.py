from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from typing import List, Optional
from dotenv import load_dotenv
import os
import json
import logging

load_dotenv()

app = FastAPI(title="AI Interview Screener")

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "GROQ").upper()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

try:
    from groq import Groq
    GROQ_AVAILABLE = True
except Exception:
    GROQ_AVAILABLE = False

if LLM_PROVIDER == "GROQ" and GROQ_AVAILABLE and GROQ_API_KEY:
    groq_client = Groq(api_key=GROQ_API_KEY)
else:
    groq_client = None

logger = logging.getLogger("uvicorn.error")


class AnswerRequest(BaseModel):
    answer: Optional[str] = None


class Candidate(BaseModel):
    name: str
    answer: str


class RankRequest(BaseModel):
    candidates: List[Candidate]


def _normalize_response(resp: dict):
    score = int(resp.get("score", 0))
    if score < 1:
        score = 1
    if score > 5:
        score = 5

    summary = str(resp.get("summary", ""))[:400]
    improvement = str(resp.get("improvement", ""))[:400]

    return {"score": score, "summary": summary, "improvement": improvement}


def _mock_evaluator(answer_text: str):
    text = (answer_text or "").lower()
    score = 1
    if len(text.split()) > 80:
        score = 5
    elif len(text.split()) > 40:
        score = 4
    elif "i don't know" in text or "not sure" in text:
        score = 2
    elif len(text.split()) > 10:
        score = 3

    summary = (text[:120] + "...") if len(text) > 120 else text
    improvement = "Be more concise and add concrete examples." if score < 4 else "Add more implementation details and edge-cases."
    return _normalize_response({"score": score, "summary": summary, "improvement": improvement})


def get_ai_evaluation(answer_text: str):
    """Try the configured LLM provider, otherwise fall back to mock."""
    prompt_system = (
        "You are an expert technical interviewer. Evaluate the candidate's answer. "
        "Return valid JSON with EXACT keys: score (integer 1-5), summary (one-line), improvement (one suggestion). "
        "ONLY return the JSON object and nothing else."
    )

    user_message = f"Candidate says: {answer_text}"

    if LLM_PROVIDER == "GROQ" and groq_client is not None:
        try:
            chat_completion = groq_client.chat.completions.create(
                messages=[{"role": "system", "content": prompt_system}, {"role": "user", "content": user_message}],
                model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
            )
            content = chat_completion.choices[0].message.content
            parsed = json.loads(content)
            return _normalize_response(parsed)
        except Exception as e:
            logger.error("Groq evaluation failed: %s", e)

    return _mock_evaluator(answer_text)


@app.post("/evaluate-answer")
async def evaluate_answer(request: Request, body_data: Optional[AnswerRequest] = None):
    """Accepts JSON `{ "answer": "..." }` (Pydantic model) or plain text body starting with 'Candidate says:'.
    The endpoint prefers the Pydantic `AnswerRequest` (for Swagger/OpenAPI UI) and falls back to raw body parsing.
    """
    answer = None

    if body_data and body_data.answer:
        answer = body_data.answer

    if not answer:
        try:
            raw_body = await request.body()
            decoded = raw_body.decode("utf-8")
            try:
                json_body = json.loads(decoded)
                if isinstance(json_body, dict):
                    answer = json_body.get("answer")
            except Exception:
                if decoded:
                    answer = decoded
        except Exception:
            pass

    if not answer:
        raise HTTPException(status_code=400, detail="Missing 'answer' in request")

    if not answer.lower().strip().startswith("candidate says:"):
        answer_text = f"Candidate says: {answer}"
    else:
        answer_text = answer

    result = get_ai_evaluation(answer_text)
    return result


@app.post("/rank-candidates")
async def rank_candidates(request: RankRequest):
    scored_candidates = []

    for candidate in request.candidates:
        evaluation = get_ai_evaluation(candidate.answer)
        profile = {
            "name": candidate.name,
            "score": evaluation["score"],
            "summary": evaluation["summary"],
            "improvement": evaluation["improvement"],
        }
        scored_candidates.append(profile)

    sorted_candidates = sorted(scored_candidates, key=lambda x: x["score"], reverse=True)
    return sorted_candidates


@app.get("/")
def home():
    return {"message": "AI Interview Screener is Running!", "llm_provider": LLM_PROVIDER}