"""Serve the chat page and connect browser requests to the agent."""

import argparse
import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

from agent.memory import open_conversation
from agent.controller import configured
from agent.workflow import TurnDiagnostics, reply

app = FastAPI(title="Timpla CDO")
app.mount("/web", StaticFiles(directory=ROOT / "web"), name="web")
COOKIE = "ds314_session"
logger = logging.getLogger("uvicorn.error")


@app.middleware("http")
async def revalidate_frontend(request: Request, call_next):
    response = await call_next(request)
    if request.url.path in {"/", "/web/index.html", "/web/chat.js", "/web/style.css"}:
        response.headers["Cache-Control"] = "no-cache"
    return response


class ChatInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    message: str = Field(min_length=1, max_length=1500)


def browser_chat(request, response, *, reset=False):
    current = request.cookies.get(COOKIE)
    token, conversation = open_conversation(current, reset=reset)
    if token != current:
        response.set_cookie(
            COOKIE, token, httponly=True, samesite="strict",
            secure=request.url.scheme == "https" or os.getenv("RENDER") == "true",
        )
    response.headers["Cache-Control"] = "no-store"
    return conversation


@app.get("/")
def home():
    return FileResponse(ROOT / "web" / "index.html", headers={
        "Content-Security-Policy": "default-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "strict-origin-when-cross-origin",
    })


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/session")
def session(request: Request, response: Response):
    conversation = browser_chat(request, response)
    with conversation.lock:
        return {"configured": configured(), "messages": list(conversation.messages),
                "context": public_context(conversation.context)}


def public_context(context):
    return {key: context[key] for key in ("idea", "location", "budget") if key in context}


@app.post("/api/reset")
def reset(request: Request, response: Response):
    browser_chat(request, response, reset=True)
    return {"messages": [], "context": {}, "configured": configured()}


@app.post("/api/chat")
def chat(body: ChatInput, request: Request, response: Response):
    conversation = browser_chat(request, response)
    if not conversation.lock.acquire(blocking=False):
        raise HTTPException(409, "Please wait for your previous message to finish.")
    try:
        diagnostics = TurnDiagnostics()
        result = reply(body.message, list(conversation.messages), conversation.context,
                       diagnostics=diagnostics)
        gemini, ollama = diagnostics.gemini, diagnostics.ollama
        logger.info(
            "Chat turn mode=%s fallback=%s tools=%s "
            "gemini_input_tokens=%d gemini_output_tokens=%d gemini_calls_with_counts=%d/%d "
            "ollama_input_tokens=%d ollama_output_tokens=%d ollama_calls_with_counts=%d/%d",
            result["mode"], result["fallback"], ", ".join(diagnostics.tools) or "none",
            gemini.input_tokens, gemini.output_tokens, gemini.counted_calls, gemini.calls,
            ollama.input_tokens, ollama.output_tokens, ollama.counted_calls, ollama.calls,
        )
        if not result.pop("blocked", False):
            conversation.remember(body.message, result)
        result["context"] = public_context(result["context"])
        return result
    finally:
        conversation.lock.release()


if __name__ == "__main__":
    import uvicorn

    parser = argparse.ArgumentParser(description="Run the local Timpla CDO chatbot.")
    parser.add_argument("--model", choices=("auto", "ollama"), help="Skip the startup model prompt.")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    selection = args.model
    if selection is None and sys.stdin.isatty():
        print("1. Automatic (Gemini, then Ollama) [default]")
        print("2. Ollama only")
        while selection is None:
            choice = input("Choose 1 or 2, or press Enter for automatic: ").strip()
            selection = {"": "auto", "1": "auto", "2": "ollama"}.get(choice)
    if selection == "ollama":
        os.environ["GEMINI_API_KEY"] = ""
    os.environ.setdefault("OLLAMA_MODEL", "qwen2.5-coder:7b")
    uvicorn.run(app, host="127.0.0.1", port=args.port)
