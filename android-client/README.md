# NEXORA Android client
Native Android prototype, API 24+. Build using Gradle 8.9 and Android SDK 35:
`gradle -p android-client assembleDebug`
APK: `app/build/outputs/apk/debug/app-debug.apk`.

## Connect
1. Start the NEXORA cloud API on a trusted HTTPS host.
2. Enter its HTTPS base URL and the owner's access token.
3. Select an assistant and send a message.
No token is persisted by this prototype; re-entry is required after app restart.
Do not enter secrets on an untrusted device.

## Limitations
Debug APK only; no release signing, offline inference, voice, avatars, notifications, or background service.
Cloud hosting and provider credentials are separate from this client. A phone-only smoke test requires a deployed server and real Android device.
