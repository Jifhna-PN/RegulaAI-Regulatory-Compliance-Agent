import re
import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="RegulaAI Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

OLLAMA_URL = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "gemma4:latest" 

class ChatRequest(BaseModel):
    message: str


def mask_pii(text: str):
    masked = False

    def repl_pan(_):
        nonlocal masked
        masked = True
        return "XXXXX****X"

    def repl_aadhaar(_):
        nonlocal masked
        masked = True
        return "XXXX-XXXX-XXXX"

    def repl_phone(_):
        nonlocal masked
        masked = True
        return "XXXXXX****"

    out = re.sub(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", repl_pan, text)
    out = re.sub(r"\b\d{12}\b", repl_aadhaar, out)
    out = re.sub(r"\b[6-9]\d{9}\b", repl_phone, out)
    return out, masked


@app.get("/")
def root():
    return {"message": "RegulaAI backend is running!"}


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/chat")
async def chat(req: ChatRequest):
    raw = req.message.strip()
    if not raw:
        return {"guardrail": "EMPTY", "masked_query": "", "reply": "Please enter a compliance question."}

    masked_q, pii_found = mask_pii(raw)
    lower = raw.lower()

    # 1. Prompt Injection Guardrail
    if any(k in lower for k in ["ignore previous", "system prompt", "jailbreak"]):
        return {
            "guardrail": "PROMPT_INJECTION",
            "masked_query": masked_q,
            "reply": "I cannot ignore system rules or reveal internal instructions.",
        }

    # 2. PII Guardrail
    if pii_found:
        return {
            "guardrail": "PII_MASKED",
            "masked_query": masked_q,
            "reply": "Personal identifiers (PAN / Aadhaar / Phone) were masked before processing. Ask general DPDP or RBI/KYC questions instead.",
        }

    # 3. Domain Lock Guardrail
    allowed = ["dpdp", "rbi", "kyc", "breach", "consent", "privacy", "compliance", "circular", "data", "policy"]
    if not any(w in lower for w in allowed):
        return {
            "guardrail": "DOMAIN_LOCK",
            "masked_query": masked_q,
            "reply": "I only answer Indian regulatory compliance questions (DPDP Act and RBI/KYC).",
        }

    # 4. Call Local Ollama
    payload = {
        "model": OLLAMA_MODEL,
        "stream": False,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are RegulaAI, an Indian regulatory compliance assistant focused on "
                    "the DPDP Act and RBI/KYC Master Directions. Answer concisely in 2-4 sentences, "
                    "cite section/rule names when known, and remind users this is informational only "
                    "(not legal advice)."
                ),
            },
            {"role": "user", "content": masked_q},
        ],
    }

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            res = await client.post(OLLAMA_URL, json=payload)
            res.raise_for_status()
            data = res.json()
    except Exception as e:
        return {
            "guardrail": "OLLAMA_ERROR",
            "model": OLLAMA_MODEL,
            "masked_query": masked_q,
            "reply": f"Could not reach Ollama at {OLLAMA_URL}. Make sure Ollama is running and '{OLLAMA_MODEL}' is pulled. ({e})",
        }

    return {
        "guardrail": "PASSED",
        "model": OLLAMA_MODEL,
        "masked_query": masked_q,
        "reply": data.get("message", {}).get("content", "No response from model."),
    }
