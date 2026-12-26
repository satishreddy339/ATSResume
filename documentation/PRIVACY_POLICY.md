# Privacy Policy & Data Protection Disclosures

**Effective Date:** December 2026  
**Architecture:** Local-First, Privacy-by-Default

## 1. Local Processing Default
All core features—resume upload, parsing, OCR, formatting checks, ATS compatibility scoring, job description analysis, keyword matching, document generation, and factual integrity validation—run **100% locally** on your machine. No resume content leaves your device unless you explicitly opt into an external AI provider.

## 2. External AI Processing & Explicit Consent
When you configure an external AI provider (Google Gemini, OpenAI, Anthropic Claude, Groq, or a custom OpenAI-compatible API) and trigger an AI-assisted task:
- Only the relevant resume sections and job description text required for that stage are transmitted over HTTPS to your chosen provider.
- The application requires **explicit user consent** before sending any content externally. Consent can be revoked at any time from Privacy Settings.
- Local Ollama inference keeps all AI processing on your own machine or LAN.
- Each external provider's own privacy policy and data retention terms apply to data submitted under your API key.

## 3. Storage & Retention
- Optional metadata, master resumes, tailored versions, and analysis snapshots are stored locally in SQLite (`./data/atsresume.db`).
- Temporary uploaded and generated files are assigned random UUID filenames and automatically purged after the configurable TTL (`TEMP_FILE_TTL_MINUTES`, default 60 minutes).
- No third-party analytics, telemetry, tracking pixels, or resume-containing logs are collected.

## 4. Credential Security
- API keys are never hardcoded in source code, embedded in APKs, or returned to frontend JavaScript.
- Local backend keys are read from environment variables or stored in-memory / protected local configuration and redacted from all logs.
- On Android, connecting to your local/private backend proxy is recommended; optional personal direct-to-Gemini mode stores keys using Android Keystore-backed encrypted storage with an explicit risk notice.

## 5. User Controls & Deletion
You may at any time:
- Export or inspect all stored data.
- Clear temporary files immediately.
- Revoke external AI consent.
- Remove stored API keys.
- Execute **Delete All Data**, permanently wiping the local SQLite database, uploads, and generated files.

## 6. Disclaimers
- ATS compatibility scores and ecosystem profiles (Workday, Greenhouse, Lever, etc.) are transparent heuristic evaluations based on common parsing practices. They are **not** official integrations, endorsements, or guarantees of passing any employer's screening system.
- Users remain responsible for reviewing and approving every line of their final resume before submitting it to an employer.
