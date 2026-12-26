# Android Application Build, Permissions & Configuration Guide

## Overview
Native Kotlin + Jetpack Compose + Material 3 application (`com.atsresume.app`) following MVVM + Repository architecture, Retrofit networking, Room local metadata cache, and Android Keystore-backed encrypted credentials (`EncryptedSharedPreferences`). No WebView wrapper is used.

## Supported Android Versions
- **`minSdk = 26`** (Android 8.0 Oreo+) — ensures native hardware-backed Keystore AES-256-GCM compatibility and broad device reach.
- **`compileSdk = 35` / `targetSdk = 35`** (Android 15).
- **Java Toolchain**: JDK 17+ bytecode target (built cleanly with OpenJDK 21).

## Permissions Used (Minimal Principle)
- `android.permission.INTERNET` — Communicate with the local/private ATSResume backend proxy.
- `android.permission.ACCESS_NETWORK_STATE` — Detect network availability.
- **No broad storage permissions required**: Resume selection uses the Android **Storage Access Framework (`ActivityResultContracts.OpenDocument`)**; exports share safely via **`FileProvider`** (`cache/exports/`).
- `android:allowBackup="false"` prevents resume metadata from syncing unencrypted to cloud backups.

## Network Security & Connecting to the Backend
`res/xml/network_security_config.xml` enforces **HTTPS globally** while permitting local HTTP cleartext **only** for loopback/emulator testing (`10.0.2.2`, `127.0.0.1`, `localhost`):

- **Android Emulator → Local PC Backend**: Default URL is `http://10.0.2.2:8000`.
- **Physical Phone on Trusted Wi-Fi LAN**: Run backend with `--host 0.0.0.0 --port 8000`, set a strong `LOCAL_AUTH_TOKEN` in `.env`, and configure your PC's HTTPS reverse proxy URL + Bearer token in **Settings**.
- **Production Deployment**: Always host the proxy behind TLS/HTTPS and rotate `LOCAL_AUTH_TOKEN`.

## API Key Protection
- Zero API keys are hardcoded in source code or embedded inside the APK.
- Recommended architecture: Configure `GEMINI_API_KEY` on your backend proxy (via `.env` or session UI).
- Optional personal-use direct Gemini key field in Settings stores the key using **Android Keystore AES-256-GCM** with an explicit warning not to share APKs configured for direct access.

## Building Debug & Release APKs

```bash
cd android
# Ensure local.properties contains sdk.dir=/path/to/android-sdk
./gradlew testDebugUnitTest assembleDebug assembleRelease
```

Output locations:
- Debug APK: `android/app/build/outputs/apk/debug/app-debug.apk`
- Release APK: `android/app/build/outputs/apk/release/app-release.apk`

> **Production Signing Note**: For Play Store or public distribution, replace the local debug `signingConfig` on the `release` build type in `android/app/build.gradle.kts` with your private release keystore loaded from environment variables (never committed to git).

## All 17 Native Screens
1. Splash Screen
2. Home Dashboard
3. Upload Resume (SAF Picker + Paste)
4. Paste Job Description
5. AI Provider Configuration
6. Resume Analysis
7. ATS Compatibility Dashboard (13 Profiles)
8. Missing Keywords
9. Formatting Issues
10. Experience Optimization
11. Resume Reconstruction
12. Resume Preview
13. Before vs After Comparison
14. Export Resume (DOCX / Searchable PDF / TXT + Share)
15. Resume Version History (Room Cache)
16. Settings (Android Keystore)
17. Privacy and Data Management

## Testing Note
On headless Linux build servers without KVM/emulator images, verify APKs via Gradle compilation, unit tests (`testDebugUnitTest`), ProGuard/R8 shrinking (`assembleRelease`), and then install/smoke-test on a physical device or Android Studio Emulator before publishing to end users.
