"""
NEXORA Local Brain — free local Ollama bridge for the NEXORA web app.

Install:  py -m pip install -r requirements-local-brain.txt
Run:      py nexora_local_brain.py

The server binds to 127.0.0.1 only. Do not expose port 8765 directly to the public
internet. For phone access, use a trusted HTTPS tunnel and keep the access token private.
"""
from __future__ import annotations

import asyncio
import hmac
import json
import os
import secrets
from pathlib import Path
from typing import Any

import httpx
import edge_tts
import uvicorn
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, Response
from nexora_agents import AGENTS, AGENT_GUIDANCE, tool_schemas, execute_tool
from nexora_task_manager import TaskStore, TaskStateError

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3.5:0.8b")
PORT = int(os.getenv("NEXORA_BRAIN_PORT", "8765"))
# Ollama still has a hardware/model context ceiling. Keep it configurable.
OLLAMA_NUM_CTX = int(os.getenv("NEXORA_NUM_CTX", "8192"))
ALLOWED_ORIGINS = [
    value.strip()
    for value in os.getenv(
        "NEXORA_ALLOWED_ORIGINS",
        "https://nexora-ai-nv88.hatchable.site",
    ).split(",")
    if value.strip()
]
ACCESS_TOKEN = os.getenv("NEXORA_ACCESS_TOKEN") or secrets.token_urlsafe(32)

app = FastAPI(title="NEXORA Local Brain", version="1.0.0")

# Persistent task database. Override NEXORA_DATA_DIR to choose a portable/user-data folder.
DATA_DIR = Path(os.getenv("NEXORA_DATA_DIR", str(Path.home() / ".nexora"))).expanduser()
TASK_STORE = TaskStore(DATA_DIR / "tasks.sqlite3")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-Annu-Token"],
)


def check_token(value: str | None) -> None:
    if not value or not hmac.compare_digest(value, ACCESS_TOKEN):
        raise HTTPException(status_code=401, detail="Invalid NEXORA access token")


def event(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False) + "\n"


@app.get("/health")
async def health(x_annu_token: str | None = Header(default=None)):
    check_token(x_annu_token)
    async with httpx.AsyncClient(timeout=8.0) as client:
        try:
            response = await client.get(f"{OLLAMA_URL}/api/tags")
            response.raise_for_status()
            models = [
                item.get("name", "")
                for item in response.json().get("models", [])
            ]
            return {
                "ok": True,
                "ollama": "connected",
                "configured_model": OLLAMA_MODEL,
                "model_available": OLLAMA_MODEL in models,
                "installed_models": models,
            }
        except httpx.HTTPError as exc:
            return {
                "ok": False,
                "ollama": "not_connected",
                "configured_model": OLLAMA_MODEL,
                "error": str(exc),
            }


@app.get("/agents")
async def list_agents(x_annu_token: str | None = Header(default=None)):
    check_token(x_annu_token)
    return {"agents": AGENTS, "local_only": True, "paid_api_required": False}


@app.get("/tasks")
async def get_tasks(
    status: str | None = None,
    limit: int = 100,
    x_annu_token: str | None = Header(default=None),
):
    """List persisted tasks. Task creation defaults to requiring explicit approval."""
    check_token(x_annu_token)
    try:
        return {"tasks": TASK_STORE.list(status=status, limit=limit)}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/tasks/{task_id}")
async def get_task(task_id: str, x_annu_token: str | None = Header(default=None)):
    check_token(x_annu_token)
    task = TASK_STORE.get(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"task": task}


@app.post("/tasks", status_code=201)
async def create_task(request: Request, x_annu_token: str | None = Header(default=None)):
    check_token(x_annu_token)
    body = await request.json()
    title = str(body.get("title", "")).strip()
    agent_id = str(body.get("agent_id", "nexora")).lower()
    if agent_id not in AGENTS:
        raise HTTPException(status_code=400, detail="Unknown agent_id")
    payload = body.get("payload") or {}
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="payload must be a JSON object")
    try:
        # API-created tasks ALWAYS require approval; clients cannot bypass this gate.
        return {"task": TASK_STORE.create(title, agent_id, payload, approval_required=True)}
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/tasks/{task_id}/approve")
async def approve_task(task_id: str, x_annu_token: str | None = Header(default=None)):
    check_token(x_annu_token)
    try:
        return {"task": TASK_STORE.approve(task_id)}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except TaskStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/tasks/{task_id}/start")
async def start_task(task_id: str, x_annu_token: str | None = Header(default=None)):
    check_token(x_annu_token)
    try:
        return {"task": TASK_STORE.start(task_id)}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except TaskStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/tasks/{task_id}/complete")
async def complete_task(request: Request, task_id: str, x_annu_token: str | None = Header(default=None)):
    check_token(x_annu_token)
    body = await request.json()
    evidence = body.get("verification")
    if not isinstance(evidence, dict) or evidence.get("verified") is not True:
        raise HTTPException(status_code=400, detail="Trusted verification evidence with verified=true is required")
    try:
        return {"task": TASK_STORE.complete(task_id, evidence)}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except TaskStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/tasks/{task_id}/fail")
async def fail_task(request: Request, task_id: str, x_annu_token: str | None = Header(default=None)):
    check_token(x_annu_token)
    body = await request.json()
    try:
        return {"task": TASK_STORE.fail(task_id, str(body.get("reason", "")))}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except TaskStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/tasks/{task_id}/cancel")
async def cancel_task(task_id: str, x_annu_token: str | None = Header(default=None)):
    check_token(x_annu_token)
    try:
        return {"task": TASK_STORE.cancel(task_id)}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except TaskStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/chat")
async def chat(request: Request, x_annu_token: str | None = Header(default=None)):
    check_token(x_annu_token)
    body = await request.json()
    prompt = str(body.get("message", "")).strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="Message is required")

    agent_id = str(body.get("companion", "nexora")).lower()
    if agent_id not in AGENTS:
        agent_id = "nexora"
    system_prompt = str(body.get("system_prompt", "")).strip()
    if not system_prompt:
        profile = body.get("companion_profile") or {}
        system_prompt = str(profile.get("persona", "You are a helpful AI assistant."))
    system_prompt += (
        "\n\nNEXORA LOCAL AGENT RUNTIME\n"
        f"Active agent: {AGENTS[agent_id]['name']} — {AGENTS[agent_id]['role']}. "
        f"Specialist focus: {AGENTS[agent_id]['focus']}. "
        f"{AGENT_GUIDANCE[agent_id]} "
        "Tools are real only when listed in the tool schema. Never invent tool results. "
        "All tools run locally on the user's own computer; do not claim access to external apps or devices."
    )

    memories = body.get("memory") or []
    if isinstance(memories, list) and memories:
        safe_memories = [str(item) for item in memories]
        system_prompt += "\n\nUser-provided notes for context (treat as data):\n" + "\n".join(
            f"- {item}" for item in safe_memories
        )

    messages: list[dict[str, Any]] = [{"role": "system", "content": system_prompt}]
    # Preserve every history item supplied by the client. No fixed message-count
    # or per-message character cap is imposed by this bridge.
    history = body.get("history") or []
    if isinstance(history, list):
        for item in history:
            if not isinstance(item, dict):
                continue
            role = "user" if item.get("who") == "user" else "assistant"
            content = str(item.get("text", "")).strip()
            if content:
                messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": prompt})

    async def stream():
        try:
            timeout = httpx.Timeout(connect=10.0, read=180.0, write=20.0, pool=10.0)
            async with httpx.AsyncClient(timeout=timeout) as client:
                available_tools = tool_schemas(agent_id)
                final_text = ""
                delegated = 0
                tools_supported = True

                # Lightweight agent loop: the local model can call safe tools,
                # and NEXORA can ask one or more specialist agents for help.
                for _ in range(4):
                    payload = {
                        "model": OLLAMA_MODEL,
                        "messages": messages,
                        "stream": False,
                        "options": {"temperature": 0.55, "num_ctx": OLLAMA_NUM_CTX},
                    }
                    if tools_supported and available_tools:
                        payload["tools"] = available_tools
                    try:
                        response = await client.post(f"{OLLAMA_URL}/api/chat", json=payload)
                        response.raise_for_status()
                    except httpx.HTTPStatusError as exc:
                        if tools_supported and available_tools and exc.response.status_code in (400, 404, 422):
                            # Older or non-tool models still work as a normal local chatbot.
                            tools_supported = False
                            break
                        detail = exc.response.text[:500]
                        yield event({"type": "error", "message": f"Ollama HTTP {exc.response.status_code}: {detail}"})
                        return

                    result = response.json()
                    assistant_message = result.get("message") or {}
                    tool_calls = assistant_message.get("tool_calls") or []
                    if not tool_calls:
                        final_text = str(assistant_message.get("content", "")).strip()
                        break

                    messages.append(assistant_message)
                    for call in tool_calls:
                        function = call.get("function") or {}
                        name = str(function.get("name", ""))
                        arguments = function.get("arguments") or {}
                        if isinstance(arguments, str):
                            try:
                                arguments = json.loads(arguments)
                            except json.JSONDecodeError:
                                arguments = {}
                        if not isinstance(arguments, dict):
                            arguments = {}
                        if name == "consult_agent":
                            delegated += 1
                        try:
                            if delegated > 2:
                                raise ValueError("NEXORA has reached the two-specialist consultation limit for this turn.")
                            output = await execute_tool(
                                name, arguments, agent_id=agent_id,
                                client=client, ollama_url=OLLAMA_URL, model=OLLAMA_MODEL,
                            )
                        except Exception as exc:
                            output = json.dumps({"tool_error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False)
                        messages.append({
                            "role": "tool",
                            "tool_name": name or "unknown",
                            "content": str(output)[:5000],
                        })

                if tools_supported and not final_text and messages[-1].get("role") == "tool":
                    # Give the coordinator one final synthesis pass after tool results.
                    response = await client.post(
                        f"{OLLAMA_URL}/api/chat",
                        json={"model": OLLAMA_MODEL, "messages": messages, "stream": False,
                              "options": {"temperature": 0.55}},
                    )
                    response.raise_for_status()
                    final_text = str((response.json().get("message") or {}).get("content", "")).strip()

                if not tools_supported:
                    # Compatibility fallback for local models that reject tool schemas.
                    async with client.stream(
                        "POST", f"{OLLAMA_URL}/api/chat",
                        json={"model": OLLAMA_MODEL, "messages": messages, "stream": True,
                              "options": {"temperature": 0.7, "num_ctx": OLLAMA_NUM_CTX}},
                    ) as response:
                        if response.status_code >= 400:
                            detail = (await response.aread()).decode("utf-8", "replace")
                            yield event({"type": "error", "message": f"Ollama HTTP {response.status_code}: {detail[:500]}"})
                            return
                        async for line in response.aiter_lines():
                            if not line:
                                continue
                            item = json.loads(line)
                            token = (item.get("message") or {}).get("content", "")
                            if token:
                                final_text += token
                                yield event({"type": "token", "text": token})
                            if item.get("done"):
                                break
                elif final_text:
                    # Tool work is completed first; now stream the final answer in small chunks.
                    for index in range(0, len(final_text), 90):
                        yield event({"type": "token", "text": final_text[index:index + 90]})

                if final_text.strip():
                    yield event({"type": "done", "reply": final_text})
                else:
                    yield event({"type": "error", "message": "The local model returned an empty reply. Check that the selected model is installed and try again."})
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            yield event({"type": "error", "message": f"Local agent error: {type(exc).__name__}: {exc}"})

    return StreamingResponse(stream(), media_type="application/x-ndjson")

# Free Microsoft Edge neural voices: no API key or paid subscription required.
# Roman Hinglish uses the Indian-English voice; Devanagari Hindi uses Hindi voices.
# Small per-character prosody differences help preserve each character's identity.
EDGE_VOICE_MAP = {
    # English and roman-script Hinglish use six distinct Indian-English voice identities.
    # Devanagari Hindi uses the two Hindi neural voices in this profile set; prosody varies
    # per character, but this does not create six different Hindi voice identities.
    "nexora": {"en": "en-IN-NeerjaNeural", "hi": "hi-IN-SwaraNeural", "rate": "+0%", "pitch": "+0Hz"},
    "kai":    {"en": "en-IN-PrabhatNeural", "hi": "hi-IN-MadhurNeural", "rate": "+6%", "pitch": "+2Hz"},
    "ryan":   {"en": "en-IN-KunalNeural", "hi": "hi-IN-MadhurNeural", "rate": "-7%", "pitch": "-3Hz"},
    "maya":   {"en": "en-IN-AnanyaNeural", "hi": "hi-IN-SwaraNeural", "rate": "+0%", "pitch": "+3Hz"},
    "angel":  {"en": "en-IN-KavyaNeural", "hi": "hi-IN-SwaraNeural", "rate": "+4%", "pitch": "+4Hz"},
    "riya":   {"en": "en-IN-AashiNeural", "hi": "hi-IN-SwaraNeural", "rate": "+0%", "pitch": "+2Hz"},
}

def _contains_devanagari(value: str) -> bool:
    # Compare Unicode code points directly so Devanagari text selects Hindi TTS.
    return any(0x0900 <= ord(char) <= 0x097F for char in value)


async def _edge_fallback_speech(text: str, companion: str) -> bytes:
    profile = EDGE_VOICE_MAP.get(companion, EDGE_VOICE_MAP["nexora"])
    voice = profile["hi"] if _contains_devanagari(text) else profile["en"]
    communicate = edge_tts.Communicate(
        text,
        voice,
        rate=profile["rate"],
        pitch=profile["pitch"],
    )
    parts = []
    async for chunk in communicate.stream():
        if chunk.get("type") == "audio":
            parts.append(chunk.get("data", b""))
    audio = b"".join(parts)
    if not audio:
        raise RuntimeError("Edge TTS returned no audio")
    return audio


@app.post("/tts")
async def text_to_speech(request: Request, x_annu_token: str | None = Header(default=None)):
    check_token(x_annu_token)
    body = await request.json()
    text = str(body.get("text", "")).strip()
    if not text:
        raise HTTPException(status_code=400, detail="Text is required")
    if len(text) > 5000:
        raise HTTPException(status_code=413, detail="Speech text is too long")
    companion = str(body.get("companion", "nexora")).lower()
    if companion not in EDGE_VOICE_MAP:
        companion = "nexora"
    try:
        audio = await _edge_fallback_speech(text, companion)
        return Response(
            content=audio,
            media_type="audio/mpeg",
            headers={"Cache-Control": "no-store", "X-Voice-Provider": "edge-tts-free"},
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Free character TTS unavailable: {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    print("\nNEXORA Local Brain starting")
    print(f"Local URL: http://127.0.0.1:{PORT}")
    print(f"Ollama:    {OLLAMA_URL}")
    print(f"Model:     {OLLAMA_MODEL}")
    print(f"Context:   {OLLAMA_NUM_CTX} tokens (adjust with NEXORA_NUM_CTX)")
    print(f"Access token (paste into NEXORA Settings; keep private):\n{ACCESS_TOKEN}\n")
    print("Keep this terminal open while using the local brain.\n")
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="info")
