# NEXORA Video Studio — integration baseline

This folder records the reviewed upstream components and the free-first integration decisions for the NEXORA Video Studio project.

## Goal
Create one local-first workflow for DR.PSYCHO.1M Shorts/Reels:
- topic or supplied script -> scene plan
- Hindi/Hinglish narration
- relevant visuals (free stock/CC media first)
- captions synchronized to narration
- music/SFX and FFmpeg rendering
- 9:16 MP4, title, description, hashtags, thumbnail
- local preview and explicit approval before any publishing

No paid API, subscription, credits, or social publishing is enabled by default.

## Reviewed upstream repositories

| Repository | License / dependency reality | Integration decision |
|---|---|---|
| https://github.com/itsPremkumar/Automated-Video-Generator | MIT. Local-first pipeline; README documents bundled Voicebox/Kokoro and Edge-TTS fallback, free media sources, FFmpeg/Remotion, web portal and Windows desktop launcher. Node.js 18+. | **Primary engine candidate.** Use as the base workflow after local install and security/dependency audit. Prefer Edge-TTS CPU fallback on 8 GB RAM; do not enable GPU-heavy local image/video models by default. |
| https://github.com/AbdullahNaveed/ai-shorts-generator | MIT. Python pipeline; requires OPENAI_API_KEY for its normal script/TTS path. fal.ai image/motion generation is paid; Pexels/Pixabay stock path is available. No auto-posting. | Borrow scene planning, word-level caption, music ducking, clip-library and metadata ideas. Do not make OpenAI/fal mandatory. |
| https://github.com/deepankar524/short-video-maker | MIT. Kokoro + Whisper + Remotion; Pexels key required; README says English-only voiceover and Windows is unsupported. | Optional rendering/REST/MCP reference only. Not the main engine for Hindi/Hinglish or Windows. |
| https://github.com/EduCreative/AI-YouTube-Animation-Generator | README requires Gemini and Pixabay API keys; browser MediaRecorder export; no LICENSE file found at repository root during review. | Reference only. Do not copy or redistribute its source until license is clarified. Avoid making Gemini key mandatory. |

## Architecture decision

Do not merge all four repositories wholesale. They are separate applications with conflicting runtimes, dependencies, voice support, and licensing conditions. Blindly combining them would create a fragile build and may import paid APIs or incompatible code.

Use the MIT-licensed Automated Video Generator as the primary engine candidate, and implement a NEXORA adapter layer around it. Other repositories are reference implementations for optional features, not runtime dependencies.

## Free-first policy

1. Default to free stock / openly licensed media sources; preserve attribution and source metadata.
2. Default narration to Edge-TTS or another locally available free TTS backend; if a backend needs internet, disclose that.
3. Use FFmpeg/Remotion for assembly, captions, audio ducking and vertical export.
4. AI-generated moving scenes are optional. No claim of unlimited local text-to-video on an 8 GB laptop.
5. Disable paid API providers (OpenAI, fal.ai, Gemini paid services) unless the owner explicitly opts in.
6. Do not auto-publish. Export and preview first; ask the owner before any public upload.

## Hardware target

Primary target: Windows laptop with 8 GB RAM. Keep concurrency at 1, use CPU-friendly defaults, and avoid downloading large local video models automatically. Android/Termux is a companion/control target, not the primary renderer.

## Next implementation gates

- [ ] Clone/pin the primary upstream engine and audit its scripts, dependencies, licenses, and install hooks.
- [ ] Verify its Windows CPU-only setup on the actual laptop.
- [ ] Add NEXORA preset: Hindi/Hinglish horror narration, 9:16, 30–60 seconds, captions, Psycho branding.
- [ ] Add local job queue and output verification (file exists, duration, resolution, audio stream).
- [ ] Test one short end-to-end before batch mode.
- [ ] Add daily batch generation only after stability is verified.

This integration baseline is documentation, not a claim that the video engine has already been installed or that a rendered video has been produced.
