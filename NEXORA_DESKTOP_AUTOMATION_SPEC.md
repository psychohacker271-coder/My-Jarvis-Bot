# NEXORA desktop automation vision

This document records the target behavior for the Windows/laptop NEXORA application. It is a product and architecture specification, not a claim that every capability is already implemented.

## 1. Visual identity: preserve the supplied reference

The desktop experience must retain the user's 2:50 reference video's futuristic character-specific presentation rather than replacing it with a generic chatbot dashboard:

- **JARVIS**: golden circular reactor / HUD language.
- **ULTRON**: red futuristic interface and mechanical intelligence aesthetic.
- **VENOM**: purple glowing interface with expressive animated eyes.
- **MAYA**: pink heart, particles and warm companion theme.
- **NEXORA**: central blue/cyan command core coordinating the system.

Use a consistent high-quality 3D stage with full-body character presentation. Each character needs a distinct silhouette, materials, lighting, facial expression set, voice profile and themed background/HUD. Do not flatten all characters into identical avatars or merely recolour a static portrait.

### Character entry and switching

- On a character call, the currently active character performs an exit animation; the requested character enters with their own themed particles, light trails, reactor/HUD transition and sound cue.
- JARVIS uses a golden reactor-style arrival; ULTRON uses a red mechanical/scanline-style reveal; VENOM uses a purple shadow/eye reveal; MAYA uses a pink heart/particle reveal; NEXORA uses a blue/cyan core activation.
- Support idle motion, blinking, facial expressions, speech-synchronised lip movement and natural transitions. Keep animation responsive on an 8 GB laptop; provide quality settings rather than requiring maximum graphics at all times.
- A spoken name activates that character and routes the task to that character's permitted skills. NEXORA remains the coordinator and can return to the foreground when needed.

## 2. Voice-first command routing

Examples of intended commands:

- "MAYA, WhatsApp par jo video aayi hai, usse edit karke Shorts banao aur pehle mujhe dikhao."
- "MAYA, is preview ko approve karke YouTube par publish karo."
- "RYAN, is tool ko build karo."
- "NEXORA, ek nayi website/app ka plan banao aur mere command par develop karo."

The router must identify the named character, intent, files, target application and required permissions. It should ask a short clarification only when an essential detail is missing. It must show task progress and report only verified outcomes.

## 3. User-directed source discovery and media-to-Shorts workflow

WhatsApp is only one possible source. MAYA must work from any source the user explicitly names or selects, such as Downloads, Desktop, a chosen folder, an attached file, a connected phone, WhatsApp Desktop/Web, or another supported app.

Example commands:
- "MAYA, Downloads folder mein latest gameplay video dhoondo aur Shorts banao."
- "MAYA, Desktop ke Project folder mein jo recording hai usse edit karke preview dikhao."
- "MAYA, WhatsApp Desktop mein jo video maine batayi hai use import karo."
- "MAYA, connected phone ke selected video ko laptop par transfer karke edit karo."

Target workflow:

1. MAYA interprets the named source and opens/navigates only that user-directed location or app using a supported, permissioned adapter. If the source is ambiguous, ask which file/folder; do not silently scan the entire device, all chats or unrelated folders.
2. MAYA shows candidate filenames, paths, thumbnails and metadata, then confirms the selected source when more than one plausible match exists. It inspects duration, resolution, frame rate, orientation, audio and available storage.
3. MAYA prepares an editable timeline: selects useful moments, trims dead time, reframes gameplay/action for 9:16, adds readable captions, transitions, overlays, effects, optional voiceover and licensed/user-provided music/SFX.
4. Render a high-quality preview and final export with sensible presets (for example 1080x1920, 30/60fps matched to source, H.264/H.265 where supported, quality-first bitrate/CRF). Preserve the original. Do not upscale low-resolution footage and claim it is true HD; clearly show source and export properties.
5. Show the preview, title, description, thumbnail and destination. User approval is required before upload/publish or scheduling.
6. After approval, publish through a supported official YouTube authorization/API route, then verify the returned video ID/status and report the result.

If a named app does not expose a supported integration, MAYA should guide or automate a user-approved export/download/import route where possible. For phone-originated media, use an authenticated transfer path; never pretend the laptop can access private phone storage or app data without a real connection and permission.

## 4. Quality and media pipeline

- Use local FFmpeg-based processing and local/open models wherever practical; no paid API or subscription is a required dependency.
- Keep source media unchanged and create separate project, preview and export files.
- Inspect source media before selecting render settings. Match frame rate when appropriate, preserve audio sync, avoid unnecessary recompression and use hardware encoding only when available and tested.
- Include timeline operations for multi-clip trim/merge, transitions, subtitles/captions, motion graphics, overlays, colour correction, audio ducking/mixing and voiceover.
- Make quality, render time, file size and device capability visible. Do not promise that a low-quality source can be converted into genuine high-detail footage.

## 5. Self-extending tools, apps and websites

When the user asks for a capability NEXORA does not yet have, the system should:

1. Translate the command into a clear feature brief and acceptance tests.
2. Inspect existing local tools and reusable open-source components before creating duplicates.
3. Design and build the missing tool, plugin/adapter, app or website in a project workspace using local/open-source dependencies where feasible.
4. Run static checks and automated tests; launch a local preview for user review.
5. Request approval before installing software, granting permissions, connecting accounts, exposing a service, spending money, publishing/deploying publicly, deleting data or changing system settings.
6. Keep version history, a rollback path and an audit log. Report what was built and which tests actually passed.

NEXORA may propose and generate code autonomously after the user's command, but generated code must not silently grant itself new privileges or execute unrestricted shell commands. Tool capabilities must be registered with narrow schemas and explicit permission boundaries. New tools should run in a restricted workspace first.

## 6. Permission and privacy rules

- User-directed locations and selected files only. A command to inspect a named folder permits navigation/search within that scope, not broad silent scanning of unrelated folders, private chats or the whole device.
- Ask before account login/authorization, installing software, changing settings, deleting or overwriting data, purchases, public deployment, or publishing.
- Preview before publishing. Approval for editing is not approval for upload.
- Never expose local control servers directly to the public internet. Use authenticated, encrypted connections for device transfer and remote control.
- Store credentials in the operating system's secure credential store where possible; never print tokens in logs or chat.
- Verify every external action and distinguish "prepared", "awaiting approval", "submitted" and "confirmed".

## 7. Architecture direction

- **Desktop shell**: Windows app with one command centre, a 3D character stage, task/activity panel, media timeline and preview/export area.
- **Coordinator**: NEXORA routes commands and delegates to role-limited specialists.
- **Character layer**: separate 3D assets, animation state machines, voice profiles and themed UI transitions.
- **Automation adapters**: isolated connectors for local files, WhatsApp import, browser, editing/rendering and YouTube authorization.
- **Local AI**: Ollama/open models and local services by default; optional online services must be clearly labelled and never silently required.
- **Builder**: a restricted project generator for tools/apps/websites, with tests, preview, versioning and explicit approval gates.
- **Phone companion**: authenticated transfer/control path so a laptop can process a phone-originated recording without assuming the laptop can directly read Android storage.

## 8. Delivery order

1. Desktop foundation, character stage and reference-matched entry/exit animations.
2. Reliable voice command router and role-based character activation.
3. Local file import and robust HD video inspection/render pipeline.
4. Timeline: captions, transitions, overlays, audio and preview.
5. Authenticated WhatsApp media import/transfer.
6. YouTube account authorization, upload/scheduling and post-action verification.
7. Restricted self-building tool/app/website workflow with tests and rollback.

## Uploaded visual reference observations

The user supplied a 170-second, 360x640, 25fps phone recording of a laptop display. Visible reference moments include a blue/golden JARVIS-style control screen, a red ULTRON core reveal, a purple VENOM glowing-eyes reveal, and a MAYA download/end screen. Use these as visual direction for the desktop character stage and entry transitions: retain the distinct themed identity, dramatic reveal, animated core/eyes, glow and HUD treatment. The recording is a low-resolution reference capture, not source assets or proof that its depicted app features are implemented. Do not copy the download URL as a required dependency.

## Current implementation boundary

The repository currently contains a local Python agent runtime and a basic FFmpeg vertical/cinematic renderer. It does not yet implement the complete desktop UI, reference-matched animated character stage, voice-controlled OS automation, WhatsApp integration, full editing timeline, or YouTube publishing. This specification is the target; each feature must be implemented and tested before being described as available.
