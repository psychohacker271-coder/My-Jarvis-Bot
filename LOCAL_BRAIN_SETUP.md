# NEXORA Local Brain setup (Windows)

This helper connects NEXORA to a local Ollama model without a paid AI API key and can optionally provide online neural voices per character.

## 1. Requirements
- Windows laptop with Ollama installed and running.
- Python 3.10 or newer.
- FFmpeg and ffprobe installed and available on PATH (required for MAYA video tools; install separately from Python packages).
- A local Ollama model installed. The default is `qwen3.5:0.8b`; if yours has a different name, set `OLLAMA_MODEL` before starting.

## 2. Download the files
Download these four files from this GitHub repository into the same folder: `nexora_local_brain.py`, `nexora_agents.py`, `requirements-local-brain.txt` and `START_NEXORA_BRAIN.bat`. The `nexora_agents.py` module is required by the brain server.

## 3. Install and start
For one-click startup on Windows, double-click `START_NEXORA_BRAIN.bat`. It checks Ollama, starts its local service if needed, installs the Python dependencies, and launches the brain server. Keep the terminal window open.

Or open PowerShell in that folder and run:

```powershell
py -m pip install -r requirements-local-brain.txt
py nexora_local_brain.py
```

The terminal prints a one-time access token. Keep it private. The requirements file installs the free Edge TTS fallback.

## 4. Connect NEXORA
In NEXORA → Settings:
- Local AI endpoint: `http://127.0.0.1:8765`
- Required laptop access token: paste the token printed in PowerShell.
- Tap **Test connection**.

Keep both Ollama and the Local Brain terminal running while chatting. Edge TTS requires an internet connection and is an optional online third-party service; it is not fully offline.

## 5. Corrected agent responsibilities
- **NEXORA:** central controller, intent routing, specialist coordination and action verification.
- **KAI:** male best friend for gaming, Free Fire and everyday conversation.
- **RYAN:** male coding and technical expert.
- **MAYA:** female best friend and automation assistant for permitted device/browser/file tasks, video-editing workflows and YouTube operations.
- **ANGEL:** playful female companion and creative brainstorming friend.
- **RIYA:** study partner and patient Hinglish learning mentor for lessons, revision, quizzes and exam preparation.

The role prompts describe intended responsibilities. They do not grant device access by themselves. The current runtime's safe local tools are arithmetic, local date/time, agent roster and installed Ollama model status. NEXORA can consult up to two specialists in one turn. Tool use depends on the selected Ollama model supporting tool calling; if it does not, normal local chat still works.

## MAYA local video tools
The local runtime includes `maya_media.py`, which requires FFmpeg and ffprobe on the computer running the brain. Check availability with `ffmpeg -version` and `ffprobe -version`. MAYA can search common user media folders by filename (Downloads, Desktop, Videos, Documents and OneDrive), inspect a local video, render a vertical 1080x1920 30fps MP4, or create a cinematic copy with optional local music and voiceover mixing. It never overwrites the source or an existing output. Captions, transitions, animated overlays and voice generation are still not implemented. Search is bounded to the Windows user profile and does not read private chats or scan all drives. Explicitly named folders outside the user profile are allowed, but whole drive/filesystem roots are rejected and scans are bounded. The paths must exist on the computer hosting the brain; a phone cannot pass its local Android file path to a laptop-hosted brain without a file-transfer/upload layer.

## 6. Android phone
The phone cannot use the laptop's `127.0.0.1` address. For phone access, configure a trusted HTTPS tunnel to the laptop's local port 8765, then paste that HTTPS address and the same token into NEXORA Settings. Do not expose port 8765 directly to the public internet.

## Troubleshooting
- If Ollama is not running, open Ollama first.
- If the model is missing, run `ollama list` and set `OLLAMA_MODEL` to an installed model name.
- If Windows Firewall asks, allow access only on private networks.
- If the connection test fails, check the endpoint, token, and that the terminal is still open.

Voice profile design:
- NEXORA: Neerja (English/Hinglish), Swara (Hindi), balanced delivery.
- KAI: Prabhat (English/Hinglish), Madhur (Hindi), brighter/faster delivery.
- RYAN: Kunal (English/Hinglish), Madhur (Hindi), lower/slower delivery.
- MAYA: Ananya (English/Hinglish), Swara (Hindi), gentle/slower delivery.
- ANGEL: Kavya (English/Hinglish), Swara (Hindi), brighter/faster delivery.
- RIYA: Aashi (English/Hinglish), Swara (Hindi), calm/slower delivery.

The available Hindi voice pool here has two Hindi neural identities (Swara and Madhur), so Hindi profiles share those voices with different rate/pitch settings; they are not six separately cloned Hindi voices. Roman-script Hinglish is routed to the distinct Indian-English profiles.

The server binds to localhost only, checks the access token, allows the NEXORA app origin, and streams replies in the format expected by the NEXORA frontend.
