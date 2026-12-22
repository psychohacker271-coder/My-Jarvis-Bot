# NEXORA Local Multi-Agent Runtime

NEXORA uses a small local Python agent runtime rather than a hosted orchestration subscription. It is designed for the user's computer and Ollama installation.

## Corrected character roles

- **NEXORA** — central AI controller. Understands requests, routes work to specialists, coordinates results and checks whether actions really succeeded.
- **KAI** — male best friend, gaming/Free Fire and everyday companion.
- **RYAN** — male technology and coding expert for programming, debugging, architecture and troubleshooting.
- **MAYA** — female best friend and automation assistant for permitted phone/laptop workflows, browser/file automation, video editing workflows and YouTube creator operations.
- **ANGEL** — playful female companion for friendly conversation, hobbies and creative brainstorming.
- **RIYA** — study partner and patient learning mentor for Hinglish explanations, step-by-step teaching, revision, quizzes and exam preparation.

Each agent gets a detailed role-specific system prompt and can discuss topics beyond its specialty rather than refusing unrelated conversation. They share the same locally installed Ollama model; they are separate role-configured agents, not six separately trained models. Their style, examples and explanations should adapt to the user's language, depth requests, corrections and preferences over time, using saved memory and supplied conversation history.

## Visual identity boundary

JARVIS, ULTRON and VENOM are visual references only, never NEXORA agents or characters. The six original profiles above retain their own identity and role. The desktop UI should give NEXORA a premium blue/cyan circular HUD inspired by the reference's JARVIS-style command interface, while KAI, RYAN, MAYA, ANGEL and RIYA each receive a distinct original interface, signature entry/exit animation, visual motifs and voice profile. The reference guides cinematic quality and motion language; it is not a request to import or recreate those characters.

## Current local tools

- MAYA-only local media tools: discover video/audio files by name in bounded user folders, inspect source video metadata, create a basic vertical MP4, or render a cinematic vertical copy with restrained colour/sharpness grading and optional user-supplied music/voiceover mixing. The original is preserved, existing output files are not overwritten, and the rendered file is checked with ffprobe.

- Safe arithmetic calculator (AST allowlist; no eval or shell execution).
- Local computer date/time.
- Agent roster.
- Local Ollama model status for NEXORA and RYAN.
- Specialist consultation from NEXORA to KAI, RYAN, MAYA, ANGEL or RIYA.

NEXORA can consult specialists when a task benefits from it. Specialist tool loops remain bounded to prevent runaway execution; this is an execution-safety guard, not a daily or per-chat conversation quota. Tool execution stays on the computer.

## Automation and permission boundaries

MAYA's role prompt describes automation responsibilities; it does **not** mean browser, OS, editing or YouTube actions are already implemented. Only tools explicitly registered in the runtime can execute. Before publishing, deleting, purchasing, changing account settings or performing another consequential action, the system must request user approval. Report success only after checking the actual result.

## Conversation continuity and no artificial chat quota

- No fixed daily message allowance, per-character conversation quota, or intentional short-answer cap is part of the local runtime.
- The bridge forwards every history item and memory note supplied by the client; it no longer silently truncates history to the latest ten messages or caps each history message at a fixed character count.
- Ollama's context window is a real model/device limit, not a chat quota. Configure it with `NEXORA_NUM_CTX` (default 8192 tokens); it is forwarded to the tool loop, specialist consultations, final synthesis pass, and streaming fallback. Larger windows require a compatible model and more RAM/VRAM. If a conversation grows beyond the active context, the product should preserve older turns in durable memory and compact summaries rather than silently forgetting them.
- Agents should answer at the depth requested, cover unfamiliar topics honestly, ask a clarification only when needed, and say when they are uncertain instead of inventing facts. Use tools/research when available and appropriate.
- Learning user preferences must be transparent and user-controllable; do not claim that every conversation is permanently remembered unless persistence is actually enabled.

## Non-blocking execution and authentication

- MAYA's filesystem scans, `ffprobe` inspections, and FFmpeg renders run via `asyncio.to_thread(...)` so the FastAPI event loop stays responsive to `/health`, `/tts`, and concurrent requests.
- `X-Nexora-Token` is the primary authentication header. Legacy `X-Annu-Token` remains accepted for backward compatibility with the Hatchable v81 frontend. If `X-Nexora-Token` is sent, it is validated exclusively.
- The local access token persists privately in `~/.nexora/brain_token` (or `NEXORA_TOKEN_FILE` / `NEXORA_ACCESS_TOKEN`) and is never printed to logs or returned in responses.

## Free-use design

- No paid model API, hosted agent subscription, or per-message provider billing is used by this runtime.
- Ollama runs the selected model locally, so ordinary local inference has no provider message quota.
- Practical limits remain: computer uptime, RAM/CPU/GPU, model size, disk space, electricity, and network access for optional online services.
- Hatchable's free hosting has its own daily bandwidth quota. Local inference avoids routing each prompt through a paid hosted model, but the PWA still needs its hosting/CDN for page and model downloads.
- For phone use through a laptop-hosted brain, the laptop must remain on and a trusted HTTPS tunnel must be configured. Never expose the local brain port directly to the public internet.

## Model compatibility

Ollama supports tool calling and agent loops for compatible models. NEXORA sends tool schemas to Ollama. If the selected model rejects tool schemas, the bridge falls back to ordinary chat so existing models remain usable; specialist delegation and tool execution then will not be available until a compatible model is selected.

Official references:
- https://github.com/ollama/ollama/blob/main/docs/capabilities/tool-calling.mdx
- https://github.com/langchain-ai/langgraph
- https://github.com/crewAIInc/crewAI

LangGraph and CrewAI were reviewed as open-source orchestration options. The current runtime intentionally uses a smaller custom loop to avoid adding large dependencies to an 8 GB laptop.

## Tests

Run:
```powershell
py -m unittest discover -s tests -v
py -m compileall -q nexora_local_brain.py nexora_agents.py maya_media.py
```
On Linux/Termux, use `python3` instead of `py`.
GitHub Actions runs the same checks for commits to `nexora-project-docs`. API tests in `tests/test_local_brain_api.py` run automatically whenever `fastapi` and `httpx` are installed.
