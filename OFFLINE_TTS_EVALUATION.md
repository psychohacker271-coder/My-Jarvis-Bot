# NEXORA Offline TTS Evaluation

This document evaluates free, open-source, **offline-first** voice options for NEXORA compared against the optional online `edge-tts` fallback and built-in browser `speechSynthesis`.

> **Policy reminder:** Core NEXORA features (chat, memory, specialist routing, safe tools, local media helpers) **must not** require an external AI API key, paid subscription, or internet-based TTS service.

---

## Summary Comparison

| Option | Runs Offline? | API Key / Cost | Engine License | Weights / Service License | Typical Download / Disk | Runtime RAM (CPU) | Windows Laptop | Android Browser/PWA | Android Native APK (Phase 4) | Hindi / Indian-English |
|---|---|---|---|---|---|---|---|---|---|---|
| **Sherpa-ONNX + Piper VITS** *(Recommended for PC brain & future APK)* | **Yes (100%)** | None / Free | **Apache-2.0** | Per-voice (check each model card) | ~24–40 MB runtime + ~21–137 MB/voice (~63–67 MB typical medium) | ~300–550 MB (medium voice) | **Yes** (standalone `.exe` + DLLs or Python, no GPU needed) | Indirect via PC brain `/tts` (no direct WASM voice pack yet for all models) | **Yes** (arm64/armv7 native libs, proven in open-source Android apps) | Hindi voices available (`hi_IN-pratham-medium`, `hi_IN-priyamvada-medium`, `hi_IN-rohan-medium`); check EN-IN voice packs |
| **Sherpa-ONNX + Kokoro-82M** *(Optional high-quality tier)* | **Yes (100%)** | None / Free | **Apache-2.0** | **Apache-2.0** | ~24–40 MB runtime + ~126–132 MB (`int8`) or ~333–349 MB (`fp32`) | ~850 MB (`fp32`); best on 6 GB+ RAM phones | **Yes** (CPU viable on 8 GB laptop) | **Not ready** (WASM Kokoro init is incomplete upstream) | **Yes** on 6 GB+ RAM devices (speed check recommended) | Multi-lang v1.0 includes Hindi weights, **but** confirm frontend phonemizer support per `sherpa-onnx` release (some archives only enable EN/ZH text) |
| **Piper (`OHF-Voice/piper1-gpl`)** | **Yes (100%)** | None / Free | **GPL-3.0** *(note copyleft)* | Per-voice (verify each model card; do not assume all are MIT) | ~34 MB wheel (bundles `espeak-ng`) + ~21–137 MB/voice | Low–moderate CPU (~200–500 MB) | **Yes** (`pip install piper-tts`; legacy `rhasspy/piper` repo archived Oct 2025) | Indirect via PC brain `/tts` (no native browser WASM) | Harder than Sherpa-ONNX (GPL-3.0 obligations + native build) | `hi_IN` medium voices (`pratham`, `priyamvada`, `rohan`) in `rhasspy/piper-voices` |
| **Browser `speechSynthesis`** *(Zero-download fallback)* | **Depends on device voice packs** | None / Free | Browser / OS built-in | OS vendor terms | **0 MB** (uses installed OS/Google voices) | Negligible extra app RAM | **Yes** (Edge/Chrome use Windows/SAPI voices) | **Yes** (built into Android Chrome) | Yes (Android `TextToSpeech` API) | Varies by device; may share 1–2 voices distinguished via pitch/rate |
| **`edge-tts`** *(Optional online only, in `requirements-tts-optional.txt`)* | **No (online)** | No key / Free *(unofficial)* | LGPL-3.0 *(repo also ships GPL text — verify)* | **Microsoft Edge Read Aloud service** (no official API, SLA, or commercial guarantee) | < 5 MB Python pkg | Minimal | Yes (requires internet) | Indirect via PC brain `/tts` (requires internet) | Not recommended as default | 6 distinct `en-IN` neural voices + 2 `hi-IN` voices (`Swara`, `Madhur`) |

---

## Detailed Findings

### 1. Sherpa-ONNX (`k2-fsa/sherpa-onnx`) — Recommended Runtime
- **Repository:** https://github.com/k2-fsa/sherpa-onnx
- **License:** **Apache-2.0** (permissive; avoids GPL copyleft issues when packaging Windows installers or Android APKs later).
- **Why it wins for NEXORA:** One runtime supports **both** compact Piper VITS voices **and** higher-quality models (like Kokoro-82M) on Windows, Linux, macOS, and Android.
  - On **Windows**, prebuilt MT-linked archives (`win-x64-shared-MT-Release`) run without installing Python, CUDA, or separate Visual C++ runtimes (~24.5 MB compressed).
  - On **Android**, native arm64/armv7 builds are actively maintained and already used in offline open-source Android TTS apps (such as VoxSherpa TTS and HayaiTTS).
- **Model downloads & storage (user-selected, never bundled in base APK):**
  - Base runtime: ~25–40 MB compressed (varies by OS/ABI).
  - Piper VITS voice packs (`.tar.bz2` / `.onnx` + config): ~21–137 MB each (~63–67 MB typical for medium quality).
  - Kokoro-82M multi-language pack: ~126–132 MB (`int8`) or ~333–349 MB (`fp32`).
  - Plan **~100–250 MB** free disk for a single-voice offline setup, or **~400–600 MB** if keeping multiple distinct character voices or Kokoro.
- **Caveats:**
  - Model weights carry **their own licenses** separate from Sherpa-ONNX's Apache-2.0 code license. Verify each voice's license card before bundling or redistributing.
  - **Browser/PWA gap:** `sherpa-onnx` prebuilt WASM packages do **not** currently support Kokoro cleanly. In the Phase 2 browser/PWA, offline neural speech should come from the laptop brain's `/tts` endpoint (over LAN/Tailscale), with `speechSynthesis` as the instant on-device fallback.
  - **Hindi / Hinglish:** Test pronunciation of Roman-script Hinglish carefully; Piper VITS `hi_IN` voices expect Devanagari script for Hindi, whereas Roman Hinglish often sounds better routed to an English voice (or transliterated locally later).

### 2. Piper TTS (`OHF-Voice/piper1-gpl`)
- **Status update:** The original `rhasspy/piper` repository was **archived on Oct 6, 2025** (read-only). Active development moved to the Open Home Foundation repository: https://github.com/OHF-Voice/piper1-gpl (`pip install piper-tts`).
- **Voice catalog:** https://huggingface.co/rhasspy/piper-voices remains actively maintained and hosts Hindi (`hi_IN`) medium voices including `pratham`, `priyamvada`, and `rohan`.
- **Licensing caution:**
  - The maintained `piper1-gpl` engine is **GPL-3.0**. If NEXORA distributes binaries linked directly against it, GPL-3.0 copyleft obligations apply.
  - Individual voice checkpoints have their **own dataset licenses** (some are permissive, while others are restricted/all-rights-reserved). Always check the voice's `MODEL_CARD` before redistribution.
- **Storage & performance:**
  - Python wheel (with bundled `espeak-ng`): ~34 MB.
  - Individual `.onnx` + `.onnx.json` voice: ~21–137 MB (medium ~60–67 MB).
  - Fast CPU synthesis on an 8 GB laptop with no GPU required.
- **Recommendation:** Prefer running Piper voice `.onnx` models through **Sherpa-ONNX** (Apache-2.0) rather than coupling directly to GPL-3.0 `piper1-gpl`, unless running `piper-tts` as an optional external CLI subprocess installed by the user.

### 3. Browser `window.speechSynthesis` (Optional Zero-Download Fallback)
- **Pros:** Built into Android Chrome and desktop browsers, requires **0 MB** download, no backend connection, no API key, and works with per-character `rate` and `pitch` tuning.
- **Cons:** Voice quality, count, and true offline availability depend entirely on which OS/Google Speech voice packs the user has installed locally. On many Android phones, only 1–2 Indian-English/Hindi voices are available, so characters may share the same underlying voice with different pitch/rate.
- **Role in NEXORA:** Default zero-setup fallback in the Phase 2 browser/PWA when no local neural TTS engine is installed/reachable, and when the user chooses offline-only mode.

### 4. `edge-tts` (Optional Online Integration Only)
- **Moved to:** [`requirements-tts-optional.txt`](requirements-tts-optional.txt) (no longer installed with core `requirements-local-brain.txt`).
- **Important disclosures:**
  - Free and requires no API key, **but it is NOT offline**: spoken reply text is transmitted over the internet to Microsoft Edge's online Read Aloud service.
  - It is an **unofficial reverse-engineered client**, not a documented Microsoft API. It has no SLA, may rate-limit or break when Microsoft updates the endpoint, and Microsoft has **not** confirmed commercial/monetized redistribution rights for audio generated this way.
  - The Python package is published under LGPL-3.0 (and the repo ships a GPL text file); verify terms separately from Microsoft's service terms.
  - When `edge-tts` is not installed, `nexora_local_brain.py` continues serving `/health`, `/agents`, and `/chat` normally and returns HTTP `503` on `/tts`.

---

## Recommended Rollout Plan (Post-Phase 1)

1. **Core default (now in Phase 1):** Zero mandatory online TTS packages; `requirements-local-brain.txt` installs only `fastapi`, `uvicorn[standard]`, and `httpx`.
2. **Phase 2 (Browser/PWA UI):** Default to browser `speechSynthesis` (offline-capable, 0 MB download) with an optional toggle for local-brain `/tts` (clearly labeled online if backed by `edge-tts`, offline if backed by Sherpa-ONNX/Piper).
3. **Phase 3 (Offline neural TTS adapter):** Add a pluggable local `sherpa-onnx` adapter to `nexora_local_brain.py` (user downloads only the voice models they approve, with size and license shown first — never bundled or silently downloaded on mobile data).
4. **Phase 4 (Android APK):** Optionally expose native `sherpa-onnx` TTS (Piper VITS first for RAM safety) with automatic fallback to Android's built-in offline `TextToSpeech`.
5. **Licensing checklist before bundling any voice:** Verify each voice's dataset `MODEL_CARD` license, include required attributions, and keep large model downloads strictly opt-in.

---

## Privacy & Bandwidth Rules for Future Model Downloads
- Never auto-download multi-hundred-megabyte voice models at startup or on mobile data.
- Always show exact download size, destination folder, SHA-256 checksum (when available), and license before asking the user to approve a download.
- Keep `edge-tts` off by default and strictly opt-in.
