# NEXORA AI

A voice-first personal AI companion project. Development is phone-first (Android browser/PWA primary) with laptop support, managed through GitHub source history, review and CI. This branch contains the local brain, agent runtime, media foundation and architecture specifications.

## Live app
https://nexora-ai-nv88.hatchable.site

- Current live Hatchable version: **v81** (companion profile sync added after v77 cel-shaded material pass and v68 GLB validation)
- Hatchable project: `proj_LfgsvYRQRBpg`
- The Hatchable v81 URL is an earlier hosted PWA reference, not the required development workflow. Phase 2 plans a fresh, lightweight, phone-first responsive UI directly inside this repository rather than depending on Hatchable.

## Companion characters

- **NEXORA** — central controller that understands commands, routes work to the correct specialist and coordinates results.
- **KAI** — male best friend focused on gaming, Free Fire and everyday conversation.
- **RYAN** — male technology/coding expert for programming, debugging and troubleshooting.
- **MAYA** — female best friend and automation assistant for permitted phone/laptop, browser, file, video-editing and YouTube workflows.
- **ANGEL** — playful female companion for friendly conversation and creative brainstorming.
- **RIYA** — study partner and patient mentor for Hinglish teaching, revision, quizzes and exam preparation.

All characters are AI companions, not real people. Character conversations should remain age-appropriate, respectful and non-possessive.

## Full-body model assets
The Hatchable project contains five local GLB 2.0 files under `public/models/`: `kai-human.glb`, `ryan-human.glb`, `maya-human.glb`, `angel-human.glb` and `riya-human.glb`. All five returned HTTP 200 after the v68 deployment and passed GLB 2.0 header/length checks. Each has a skinned mesh, 34 facial morph targets and an `Idle` animation. The renderer now points to these same-origin local assets instead of remote GitHub raw URLs. Version 77 adds a cel-shaded `MeshToonMaterial` visual pass and per-character hair/clothing colour palettes; it does not create newly sculpted anime bodies. Visual appearance/framing still needs user review on Android. Original asset provenance/license must be confirmed before redistribution.

## Voice profiles
NEXORA and each companion have separate pitch/rate profiles. The browser selects from voices installed on the device and uses gender-aware voice selection where possible. Actual voice names and quality depend on Android/Windows speech engines; if a device exposes only one suitable voice, pitch/rate can differ but the underlying voice may remain the same. Guaranteed unique neural voices require a bundled local TTS runtime and individually licensed voice models.

## Free local AI brain
This branch includes `nexora_local_brain.py`, `nexora_agents.py`, `maya_media.py`, `requirements-local-brain.txt`, `requirements-tts-optional.txt`, `START_NEXORA_BRAIN.bat`, `AGENT_RUNTIME.md`, `LOCAL_BRAIN_SETUP.md` and `OFFLINE_TTS_EVALUATION.md`. The FastAPI bridge streams replies from a local Ollama model in the NDJSON format expected by the NEXORA frontend. Core installation (`requirements-local-brain.txt`) has **zero** mandatory online-service or paid API dependencies. It uses **`X-Nexora-Token`** as the primary auth header (while keeping legacy **`X-Annu-Token`** accepted for Hatchable v81 compatibility), persists the local token privately in `~/.nexora/brain_token` without printing it to logs or responses, and runs blocking media tools in a worker thread (`asyncio.to_thread`) so the API stays responsive. A lightweight local multi-agent runtime gives all six profiles corrected role-specific instructions and tool permissions. NEXORA can consult KAI, RYAN, MAYA, ANGEL or RIYA, and agents can use safe local calculator/time/agent-list tools. No separate paid agent service or per-message API is involved. Optional per-character Microsoft Edge neural TTS voices live separately in `requirements-tts-optional.txt` (`edge-tts` is NOT installed by default because spoken reply text is sent to an online unofficial service; if omitted, `/tts` returns HTTP 503 while chat, memory, and tools keep working offline). Browser `speechSynthesis` remains the zero-download fallback; see [OFFLINE_TTS_EVALUATION.md](OFFLINE_TTS_EVALUATION.md) for the Sherpa-ONNX / Piper TTS evaluation, storage requirements, licensing, and Android/Windows compatibility. No paid AI API key is required. The laptop must run Ollama and the bridge; Android access additionally needs a trusted HTTPS tunnel (e.g., Tailscale Serve). The Windows launcher verifies all required files, checks/starts Ollama, installs core offline dependencies and starts the local server. The brain is not connected until the user starts it and NEXORA's connection test succeeds.

## Portable multi-device architecture

See [NEXORA_PORTABLE_ARCHITECTURE.md](NEXORA_PORTABLE_ARCHITECTURE.md) for the target shared-core design: larger PC-hosted local brain with thin Android/desktop clients, optional small on-device phone model, portable user data, modular platform adapters, and signed automatic updates with verification and rollback. This is an architecture specification; Windows installers, Android APKs and the updater are not yet shipped.

## Desktop automation target
See [NEXORA_DESKTOP_AUTOMATION_SPEC.md](NEXORA_DESKTOP_AUTOMATION_SPEC.md) for the original NEXORA character identities with JARVIS-inspired central HUD styling and separate cinematic interfaces/entry animations for each specialist, voice-first commands, WhatsApp-to-Shorts workflow, HD render requirements, approval gates and self-building tools/apps/websites architecture. These are target requirements, not claims of completed functionality.

## Current foundations
- MAYA has bounded local media discovery in common user folders and a local FFmpeg video foundation: inspect source metadata, render vertical 1080x1920 30fps MP4s, apply a restrained cinematic colour/sharpness pass, and optionally mix user-supplied music and voiceover. The original is preserved and output is verified. Captions, multi-clip transitions, animated overlays, voice generation and YouTube publishing are not yet implemented.
- Five selectable companion profiles and local full-body GLB models.
- Three.js renderer with GLTF/VRM loader support, skeletons, idle animation and speech facial morphs.
- Browser speech recognition, wake phrase handling and device-dependent speech synthesis.
- Local-first chat and memory storage, JSON backup/restore.
- Optional laptop-hosted Ollama brain bridge with local specialist-agent delegation and safe tool calling.
- Signed-in account sync endpoint for chats and memories.
- Installable PWA shell.
- Safe Automation Command Center currently records and classifies tasks; it does not yet execute OS or third-party account actions.

## Important limitations
- This repository branch is not a compiled Android APK or Windows installer.
- Browser voice recognition may need internet and the app open; background wake is not guaranteed.
- Device TTS voice availability varies. Current profiles are distinct settings, not five bundled neural voices.
- Full-body GLB assets are structurally verified and served successfully, but each character still needs visual approval on Android.
- Local AI requires Ollama and the separate bridge to be running. The app reports a disconnected brain rather than presenting a scripted fallback as an AI answer.
- All six agents share the selected local model; they are distinct role-configured agents, not six independently trained models. Tool use and specialist delegation require an Ollama model that supports tool calling; otherwise the bridge falls back to normal chat.
- The free hosting account has a daily bandwidth cap; after it is reached, public asset/API requests pause until the quota resets.
- YouTube and other app shortcuts open official sites; they do not yet automate uploads or control signed-in accounts.
- Local GLB asset provenance/license must be confirmed before redistribution.

## Development
The requested development workflow is VS Code + terminal, with this GitHub branch used for source history, review and CI. Do not require the user to operate the Hatchable UI for new NEXORA development. The earlier hosted PWA may remain available as a reference, but the unified desktop application must be built and tested from the codebase.
