# ATSResume — Local-First AI Resume Analyzer & Universal ATS Resume Builder

A production-quality, privacy-focused platform that takes an existing resume and transforms it into a **factually accurate, ATS-friendly resume tailored to a target job description** — powered by **Google Gemini (`google-genai` SDK)** with full offline local analysis and multi-provider extensibility.

---

## Two Interoperable Deliverables

1. **Deliverable A — Local Web Application (`web/`)**
   - **Backend**: Python 3.11+ FastAPI, `python-docx`, PyMuPDF (`pymupdf`), `pdfplumber`, ReportLab, Tesseract OCR, SQLite local store, Pydantic schemas.
   - **Frontend**: React 18 + TypeScript + Vite + Tailwind CSS.
   - Runs locally on **Windows, Linux, and macOS** with zero mandatory cloud hosting.
   - One-click startup via `start.bat` (Windows) or `./start.sh` (Linux/macOS).

2. **Deliverable B — Native Android Application (`android/`)**
   - **100% Native**: Kotlin + Jetpack Compose + Material 3 + MVVM + Retrofit + Room + Android Keystore (`EncryptedSharedPreferences`).
   - All **17 screens** including Splash, Home, Upload (SAF), Paste JD, AI Provider Config, Analysis, 13 ATS Profiles, Missing Keywords, Formatting Issues, Experience Optimization, Reconstruction, Preview, Before/After Diff, Export/Share (DOCX/PDF/TXT), Version History, Settings, and Privacy.

---

## Key Capabilities

- **13 ATS Compatibility Profiles**: Workday, Greenhouse, Lever, iCIMS, SmartRecruiters, Oracle Recruiting Cloud, SAP SuccessFactors, Taleo, Ashby, Jobvite, BambooHR, UKG, and ADP Recruiting *(conservative compatibility profiles — NOT proprietary integrations or guarantees)*.
- **20+ Formatting & Parsing Checks**: Multi-column layouts, tables, text boxes, headers/footers, floating elements, embedded images/icons, skill-rating bars, unusual fonts/bullets, inconsistent dates, encoding issues, password-protected PDFs, image-only PDFs with automatic Tesseract OCR fallback.
- **Transparent Weighted Scoring**: Configurable weights across 7 dimensions — Parsing (25%), Formatting (15%), Keywords (20%), Skills (15%), Experience (10%), Achievements (10%), Readability (5%).
- **Zero-Fabrication Factual Integrity Engine**: Flags altered employers, titles, employment dates, education, invented certifications, unsupported technologies, and unverified metrics. Master resumes are never overwritten automatically.
- **Gemini-First Multi-Provider AI**: Official `google-genai` SDK with structured JSON output (default `gemini-3.8-flash`, plus `gemini-helium`, `gemini-4-neon`, `gemini-4-carbon`, `gemini-3.6-flash`, `gemini-3.5-flash-lite`, and dynamic model listing). Also supports OpenAI, Anthropic Claude, Groq, Ollama (local offline LLM), and any OpenAI-compatible API.
- **8-Stage AI Pipeline + Safe Offline Fallback**: Never relies on one monolithic prompt. Works fully offline without an API key.
- **ATS-Safe Document Generation & Re-Parse Validation**: Exports single-column **DOCX** (primary), **searchable text-based PDF** (never image-only), and **plain TXT** across 5 templates (`Minimal ATS`, `Professional Corporate`, `Senior Technical`, `Engineering Leadership`, `Executive`) and 3 styles (`chronological`, `combination`, `functional`). Re-parses every generated document before marking it validated.
- **Privacy-by-Default**: Explicit external AI consent gate (`HTTP 403` without consent), secret log redaction, runtime-only API key storage, UUID temp upload cleanup, upload magic-byte & zip-bomb validation, and one-click Delete All Data.

---

## Quick Start (Local Web Application)

### Windows
```bat
start.bat
```

### Linux / macOS
```bash
chmod +x start.sh
./start.sh
```

Or manually:
```bash
# Backend
cd web/backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# Frontend (in another terminal)
cd web/frontend
npm install
npm run dev
```

Open **http://127.0.0.1:5173** and click **"Load 9.5-yr Cloud/DevOps Sample Demo"** to test the full workflow immediately (offline, no API key required!).

API Docs: **http://127.0.0.1:8000/docs**

---

## Optional AI Configuration (Gemini-First)

1. Copy `.env.example` to `.env` and optionally set:
   ```env
   GEMINI_API_KEY=your-google-ai-studio-key
   GEMINI_DEFAULT_MODEL=gemini-3.8-flash
   ```
   *(Or enter your key securely in the **AI Config** UI — held in backend process memory only and never returned to frontend JS.)*
2. Go to **Privacy** and explicitly grant consent before running external AI tasks.
3. For 100% offline LLM inference, install [Ollama](https://ollama.com/) and select **Ollama (Local Offline LLM)** in AI Config.

---

## Running Automated Tests

```bash
web/backend/.venv/bin/pytest -c web/backend/pyproject.toml tests/ -v
```

Suites included:
- `tests/unit/` — Parsers, section extractor, JD analyzer, configurable weights, skill categorization, factual integrity, DOCX/PDF roundtrips.
- `tests/ats/` — 11-scenario synthetic ATS corpus (tables, multi-column DOCX/PDF, headers/footers, unusual bullets, inconsistent dates, scanned PDF OCR, all 5 templates).
- `tests/integration/` — Full 14-step end-to-end API workflow.
- `tests/security/` — Secret redaction, malicious upload blocking, path traversal, consent gate `403`, security headers.

---

## Native Android Build

See [documentation/ANDROID_BUILD.md](documentation/ANDROID_BUILD.md) for prerequisites, emulator/LAN backend connection (`10.0.2.2:8000`), permissions, and APK build commands.

```bash
cd android
./gradlew testDebugUnitTest assembleDebug assembleRelease
```

---

## Documentation Index

- [Architecture & System Design](documentation/ARCHITECTURE.md)
- [Requirements Traceability Matrix](documentation/REQUIREMENTS_TRACEABILITY.md)
- [API Reference Guide](documentation/API_GUIDE.md)
- [Android Build & Permissions Guide](documentation/ANDROID_BUILD.md)
- [Privacy Policy & Data Protection](documentation/PRIVACY_POLICY.md)
- [ATS Validation Report (Sample Scenario)](documentation/ATS_VALIDATION_REPORT.md)
- [Test Report](documentation/TEST_REPORT.md)

## Disclaimer

ATS scores and ecosystem compatibility profiles are transparent heuristic evaluations based on common document-parsing practices. They do **not** represent proprietary ranking algorithms of Workday, Greenhouse, Lever, or any vendor and do **not** guarantee passing any employer's screening system.

## License

MIT License — see [LICENSE](LICENSE).
