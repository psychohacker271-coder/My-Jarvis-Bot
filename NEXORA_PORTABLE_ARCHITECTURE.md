# NEXORA portable architecture and update system

## Product goal

NEXORA is one product with portable clients, not a separate manually configured project for every device. A user can install or run it on Windows laptops/desktops and supported Android phones, with a lightweight client and optional shared high-performance brain.

## 1. Three-part architecture

### A. NEXORA Core (device-independent)
- Character definitions, command routing, conversation policy, tool contracts, memory schema, permissions, update compatibility and plugin interfaces.
- Keep core business logic independent from Windows, Android, Linux or a particular UI framework.
- Version every public API, tool schema, memory schema and plugin contract.
- New features are modules with declared minimum core version and capability requirements.

### B. Brain Runtime (heavy or lightweight)
- **Primary brain:** a larger local open-weight model hosted on a laptop/PC through Ollama or a compatible local inference adapter. The computer does the expensive inference; the phone sends authenticated requests and receives streamed replies.
- **Phone fallback:** optional small quantized model on Android when the PC is offline, using a supported mobile inference backend. It must be opt-in and downloaded separately, because even a small model can take substantial storage/RAM.
- **No forced cloud dependency:** core chat and supported features remain local-first. Remote access to a home PC requires a user-configured secure authenticated connection; never expose Ollama or the brain port directly to the public internet.
- The model is replaceable. Do not hard-code character identity or memory into model weights; keep them in versioned prompts, data and tools so changing models does not erase the user's setup.

### C. Lightweight Clients
- **Windows desktop:** packaged installer and portable ZIP build, with a local service/brain launcher and optional desktop automation adapters.
- **Other desktop OS:** keep the core portable and add signed packages for macOS/Linux when their platform adapters and CI tests are ready.
- **Android:** compact APK/client with the same UI/API contracts. It connects to the PC brain over a trusted encrypted link or uses the optional small on-device model. Large model files are never bundled in the base APK.
- **Browser/PWA:** retain as a lightweight installable client where supported; it is not the only delivery method.

## 2. Device-aware operation

At startup, the client reports only non-sensitive capability facts: OS, app/core version, available memory/storage ranges, CPU/GPU capability where safely detectable, and supported adapters. The runtime chooses a suitable profile:
- PC high-capability profile: configured larger model and full desktop feature modules.
- Phone connected profile: thin client, remote PC inference, local UI/media preview and permitted phone adapters.
- Phone standalone profile: small model only if installed and supported; otherwise show clearly which features need the PC brain.
- Low-resource profile: disable expensive 3D effects or background work, reduce concurrency and use lightweight UI assets.

Never silently download a multi-gigabyte model or consume mobile data. Show size, destination and storage needs; ask before a large model download or major update.


## 2A. Same experience, automatic task placement

The user-facing NEXORA experience must remain consistent across phone, laptop and desktop. Device choice must not change character identity, conversation style, available shared memory, command names or the normal way the user asks for help.

- Keep one conversation and character model across clients. A user can start a conversation on Android and continue it on the PC, subject to the user's chosen sync mode and a secure connection.
- Route each task by capability, not by which device the user happens to be holding:
  - **Phone-first tasks:** normal conversation, questions, study, lightweight planning, reminders, simple file operations on explicitly selected phone files, and lightweight previews.
  - **PC tasks:** large-model inference, coding/builds, long-running research or processing, video editing/rendering, 3D workloads and desktop/browser automation.
  - **Shared tasks:** NEXORA can coordinate a phone UI with the PC brain, or hand a task to a PC worker while showing progress and results on the phone.
- The task router checks task requirements against currently connected devices, available resources, installed capabilities and user permissions. It selects the smallest capable device to avoid unnecessary battery, data and compute use.
- If the PC is connected, normal chat can use the PC-hosted primary brain while the phone remains a lightweight client. If the PC is unavailable, the phone continues supported tasks using its local lightweight runtime or clearly explains which task must wait for the PC.
- When a heavy task is handed to the PC, show its status on the phone and return the output to the same conversation. Do not silently transfer private files: request access to the specific file/folder and transfer only what the task needs over the authenticated encrypted connection.
- The user can override automatic placement (phone only, PC only, or automatic) for a task. NEXORA must explain a device limitation rather than pretend a task ran locally.
- Do not require the user to manually reopen a different app or repeat setup for every task. Pairing, permissions and device trust should be a one-time guided setup, revocable by the user.

## 3. Portable configuration and user data

- Store settings, character preferences, chat history, memory, plugin state and user-created projects in a documented versioned data directory, separate from the app installation directory.
- Support explicit export/import backup in an open format (JSON plus media/project files as appropriate).
- Provide migration functions between schema versions. Back up before migration and preserve the prior copy until the new version is verified.
- Keep secrets in OS secure storage where available; do not put tokens, passwords or API keys in the repository, portable config files or logs.
- Users can choose local-only mode. Sync is optional and must not be required to move between their own devices.

## 4. Modular extensions and future technology

- Define stable interfaces for model providers, speech-to-text, text-to-speech, media processing, desktop automation, mobile automation, storage, sync and UI.
- Each module declares: identifier, version, compatible core range, platforms, dependencies, permissions, storage estimate, source/license and health check.
- Prefer open standards and local/open-source implementations. Optional adapters can be added or replaced without changing character profiles or the whole application.
- Unknown or incompatible modules are disabled safely; they must not run arbitrary install scripts with elevated privileges.
- Maintain compatibility tests and a migration guide whenever an interface changes.

## 5. Safe automatic updates

### Release channels
- Stable is the default. Optional beta/dev channels are user-selected.
- Check for updates on launch and periodically while the app is running, with a manual "Check now" action.
- The updater checks a signed release manifest containing app/core version, channel, platform, architecture, package URL, SHA-256, package size, minimum compatible version, release notes and migration requirements.
- Download only the matching platform package. Verify the manifest signature and package hash before installation.
- Prefer delta updates when safe; fall back to a full package. The base phone app must not pull desktop model weights.
- Stage the update, back up user data, apply migrations, launch a health check, then mark the update successful.
- If verification, migration or startup health checks fail, roll back to the previous app version and restore the safe backup.
- Never update while a user-approved destructive task is running. Show update status and allow postponing a non-critical update.
- Major permission changes, new account connections, new background access, large downloads, or changes that publish/deploy or spend money require explicit user approval. No update may silently widen tool permissions.
- Keep an update history and clear failure reason. Do not report "updated" until the new version starts and passes health checks.

### Trust and security
- Sign release manifests with a project-controlled signing key kept outside the repository and CI logs. Verify signatures with a pinned public key in the updater.
- Use HTTPS, SHA-256 verification, least-privilege installation and platform-native code signing where available.
- Do not execute an unverified update or an arbitrary script from a release URL.
- Publish release notes, source tag, checksums and rollback instructions.

## 6. Build and delivery targets

One tagged source release should produce separate artifacts:
- Windows x64 installer (and portable ZIP).
- Android APK (arm64 first, with other ABIs only after testing).
- Linux/macOS packages only after platform-specific adapters and CI coverage exist.
- Source archive and reproducible build instructions.

The standard release pipeline should run unit tests, static checks, dependency/license checks, platform build jobs, package smoke tests, upgrade/migration tests and checksum/signature generation. Artifacts are not considered supported until they are built and tested on the target OS/device.

## 7. Honest capability boundaries

- A phone cannot run a desktop-size model merely because the client is small. In connected mode the laptop/PC performs inference; standalone mode needs a genuinely small compatible model and enough RAM/storage.
- A lightweight APK does not contain the desktop model, FFmpeg toolchain, 3D assets or all optional modules. These are installed/downloaded only when needed and approved.
- Cross-device continuity requires an authenticated network connection or explicit export/import. It cannot access another device's private files automatically.
- "No artificial message quota" is a product rule, not infinite context. Model context, memory, storage, hardware, network and provider limits still apply. Durable memory and summaries preserve continuity beyond a single model context window.

## 8. Delivery sequence

1. Stabilize versioned Core API, memory schema and capability handshake.
2. Implement shared PC brain service and thin Android/desktop client connection.
3. Add portable data directory, backup/export/import and schema migrations.
4. Add Windows installer/portable package and Android APK build pipeline.
5. Add signed manifest, secure staged updater, health check and rollback.
6. Add optional on-device Android inference and resource-aware profile selection.
7. Add macOS/Linux packages after platform adapter testing.

This is the target architecture. A package, auto-updater or platform support must not be described as shipped until its artifact is built, installed and tested on that platform.
