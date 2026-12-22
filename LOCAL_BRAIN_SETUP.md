# NEXORA Local Brain setup (Windows)

This helper connects NEXORA to a local Ollama model without a paid AI API key and can optionally provide online neural voices per character.

## 1. Requirements
- Windows laptop with Ollama installed and running.
- Python 3.10 or newer.
- FFmpeg and ffprobe installed and available on PATH (required for MAYA video tools; install separately from Python packages).
- A local Ollama model installed. The default is `qwen3.5:0.8b`; if yours has a different name, set `OLLAMA_MODEL` before starting.

## 2. Download the files
Download these five files from this GitHub repository into the same folder: `nexora_local_brain.py`, `nexora_agents.py`, `maya_media.py`, `requirements-local-brain.txt` and `START_NEXORA_BRAIN.bat`. Both `nexora_agents.py` and `maya_media.py` are required by the brain server.

## 3. Install and start
For one-click startup on Windows, double-click `START_NEXORA_BRAIN.bat`. It verifies the required files, checks Ollama, starts its local service if needed, installs the Python dependencies, and launches the brain server. Keep the terminal window open.

Or open PowerShell in that folder and run:

```powershell
py -m pip install -r requirements-local-brain.txt
py nexora_local_brain.py
```

The server loads or creates a persistent local access token stored privately in `~/.nexora/brain_token` (override the location with `NEXORA_TOKEN_FILE`, or supply `NEXORA_ACCESS_TOKEN` in your environment). For security, the server does **not** print the token value in terminal output or logs. Read it locally only when entering it into NEXORA Settings:

```powershell
Get-Content "$HOME\.nexora\brain_token"
```

On Linux/Termux:
```bash
cat ~/.nexora/brain_token
```

Keep the token file private and never commit it or paste it into public chats/issues.

The core `requirements-local-brain.txt` installs **only** local-first server dependencies (`fastapi`, `uvicorn[standard]`, `httpx`) — zero paid APIs and zero online-service packages. Browser `window.speechSynthesis` remains the zero-download fallback on Android/desktop.

For optional neural voices:
- **Offline (recommended roadmap):** See [OFFLINE_TTS_EVALUATION.md](OFFLINE_TTS_EVALUATION.md) for Sherpa-ONNX / Piper TTS setup notes, storage sizes, licensing, and Android/Windows compatibility.
- **Optional online `edge-tts`:** Explicitly opt in with:
  ```powershell
  py -m pip install -r requirements-tts-optional.txt
  ```
  If omitted, chat, memory, tools, and local automation keep working offline and `/tts` returns HTTP `503`.

## 4. Connect NEXORA
In NEXORA → Settings:
- Local AI endpoint: `http://127.0.0.1:8765`
- Required access token: paste the token read from `~/.nexora/brain_token` (or your `NEXORA_ACCESS_TOKEN`).
- Header contract: **`X-Nexora-Token`** is the primary header for all new clients and integrations. Legacy **`X-Annu-Token`** remains accepted only for backward compatibility with the existing Hatchable v81 frontend. If `X-Nexora-Token` is sent, it is validated exclusively.
- Tap **Test connection**.

Useful optional environment variables:
- `OLLAMA_URL` (default `http://127.0.0.1:11434`)
- `OLLAMA_MODEL` (default `qwen3.5:0.8b`)
- `NEXORA_BRAIN_PORT` (default `8765`)
- `NEXORA_NUM_CTX` (default `8192`)
- `NEXORA_ALLOWED_ORIGINS` (comma-separated allowlist; defaults include the Hatchable reference origin plus localhost dev ports `8765`, `5173` and `4173`)
- `NEXORA_TOKEN_FILE` (default `~/.nexora/brain_token`)
- `NEXORA_ACCESS_TOKEN` (optional env override; takes precedence over the token file)

Keep both Ollama and the Local Brain terminal running while chatting. `edge-tts` (if manually installed from `requirements-tts-optional.txt`) requires an internet connection and is an optional unofficial online third-party service; it is not offline.

## 5. Corrected agent responsibilities
- **NEXORA:** central controller, intent routing, specialist coordination and action verification.
- **KAI:** male best friend for gaming, Free Fire and everyday conversation.
- **RYAN:** male coding and technical expert.
- **MAYA:** female best friend and automation assistant for permitted device/browser/file tasks, video-editing workflows and YouTube operations.
- **ANGEL:** playful female companion and creative brainstorming friend.
- **RIYA:** study partner and patient Hinglish learning mentor for lessons, revision, quizzes and exam preparation.

The role prompts describe intended responsibilities. They do not grant device access by themselves. The current runtime's safe local tools are arithmetic, local date/time, agent roster, installed Ollama model status, and MAYA's local media tools. NEXORA can consult up to two specialists in one turn. Tool use depends on the selected Ollama model supporting tool calling; if it does not, normal local chat still works.

## MAYA local video tools
The local runtime includes `maya_media.py`, which requires FFmpeg and ffprobe on the computer running the brain. Check availability with `ffmpeg -version` and `ffprobe -version`. MAYA can search common user media folders by filename (Downloads, Desktop, Videos, Documents and OneDrive), inspect a local video, render a vertical 1080x1920 30fps MP4, or create a cinematic copy with optional local music and voiceover mixing. Filesystem scans and FFmpeg renders run in a worker thread (`asyncio.to_thread`) so `/health`, `/tts`, and other requests stay responsive. It never overwrites the source or an existing output. Captions, transitions, animated overlays and voice generation are still not implemented. Search is bounded to common user profile folders by default and does not read private chats or scan all drives. Explicitly named folders outside the user profile are allowed, but whole drive/filesystem roots are rejected and scans are bounded. The paths must exist on the computer hosting the brain; a phone cannot pass its local Android file path to a laptop-hosted brain without a file-transfer/upload layer.

## 6. Android phone (browser/PWA primary)
The phone cannot use the laptop's `127.0.0.1` address. For free, private phone-to-laptop access, configure a trusted HTTPS tunnel (for example Tailscale Serve on a private mesh, or Cloudflare Tunnel) to the laptop's local port `8765`, then paste that HTTPS address and the persistent token into NEXORA Settings. Do not expose port `8765` directly to the public internet. Termux is optional if you also want to inspect code or run the Python tests directly on Android.

## Troubleshooting
- If Ollama is not running, open Ollama first.
- If the model is missing, run `ollama list` and set `OLLAMA_MODEL` to an installed model name.
- If Windows Firewall asks, allow access only on private networks.
- If the connection test fails, check the endpoint, token (`X-Nexora-Token` or legacy `X-Annu-Token`), allowed CORS origins, and that the terminal is still open.

Voice profile design:
- NEXORA: Neerja (English/Hinglish), Swara (Hindi), balanced delivery.
- KAI: Prabhat (English/Hinglish), Madhur (Hindi), brighter/faster delivery.
- RYAN: Kunal (English/Hinglish), Madhur (Hindi), lower/slower delivery.
- MAYA: Ananya (English/Hinglish), Swara (Hindi), gentle/slower delivery.
- ANGEL: Kavya (English/Hinglish), Swara (Hindi), brighter/faster delivery.
- RIYA: Aashi (English/Hinglish), Swara (Hindi), calm/slower delivery.

The available Hindi voice pool here has two Hindi neural identities (Swara and Madhur), so Hindi profiles share those voices with different rate/pitch settings; they are not six separately cloned Hindi voices. Roman-script Hinglish is routed to the distinct Indian-English profiles.

The server binds to localhost only, checks the access token without logging it, allows configured NEXORA origins, and streams replies in the format expected by the NEXORA frontend.
