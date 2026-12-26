# Requirements Traceability Matrix

| Req ID | Requirement | Component(s) | Status | Verification |
|---|---|---|---|---|
| R01 | Local web app (Windows/Linux/macOS), simple startup | `web/backend`, `web/frontend`, `start.bat`, `start.sh` | Complete | Live HTTP 200 smoke test + Vite build |
| R02 | Native Android APK (Kotlin + Jetpack Compose + Material 3) | `android/` | Built (untested on emulator) | `assembleDebug` (18 MB) & `assembleRelease` (1.5 MB) + JUnit PASS |
| R03 | 14-step end-to-end resume optimization workflow | API + Web UI + Android UI | Complete | `test_full_end_to_end_workflow` PASS |
| R04 | Strict zero-fabrication factual preservation | `validators/integrity.py`, `shared/prompts/` | Complete | Unit + adversarial fabrication tests PASS |
| R05 | 13 ATS compatibility profiles (clearly labeled as profiles) | `ats_engine/profiles.py` | Complete | Unit + API count (13) PASS |
| R06 | Resume parsing & formatting compatibility checks (20+ rules) | `ats_engine/parsing_checker.py`, `formatting_checker.py` | Complete | 7/7 ATS corpus tests PASS |
| R07 | Input formats: DOCX, PDF, TXT, RTF, scanned PDF OCR, JPG, PNG | `parsers/` | Complete | Unit + Tesseract OCR corpus test PASS |
| R08 | Output formats: DOCX (primary), searchable PDF, TXT | `resume_builder/` | Complete | Re-parse & text-extraction tests PASS |
| R09 | Transparent weighted scoring (7 dimensions, configurable) | `ats_engine/scorer.py` | Complete | Unit tests + UI weight editor |
| R10 | JD intelligence engine & requirement coverage matrix | `ats_engine/jd_analyzer.py`, `keyword_engine.py` | Complete | Unit + sample use-case test PASS |
| R11 | AI reconstruction (summary, STAR experience, categorized skills, achievements) | `ai_providers/orchestrator.py` | Complete | Offline fallback verified; live key optional |
| R12 | Multiple tailored resume versions preserving immutable master | `db.py`, `api/resumes.py` | Complete | Integration test PASS |
| R13 | Gemini-first (`google-genai`) + OpenAI/Claude/Groq/Ollama/compat | `ai_providers/` | Complete | Registry + SDK import verified |
| R14 | 8 separate staged AI tasks with JSON schema validation | `ai_providers/orchestrator.py`, `shared/schemas/` | Complete | Schema-validated pipeline implemented |
| R15 | Secure API key management, Android Keystore, log redaction | `security/`, Android `CredentialStore.kt` | Complete | Security pytest suite (5/5) PASS |
| R16 | Privacy controls, consent gate, retention, delete-all-data | `api/privacy.py`, Web/Android UI | Complete | `403` consent gate + wipe test PASS |
| R17 | 5 ATS-safe templates + chronological/functional/combination | `resume_builder/templates.py` | Complete | All 5 templates passed ATS hygiene |
| R18 | Final re-parse validation, reading order, plain-text check | `validators/document_validator.py` | Complete | Sample + integration tests PASS |
| R19 | Resume parsing simulator, keyword density, before/after diff | `ats_engine/simulator.py`, UI | Complete | Verified in backend & UI |
| R20 | Sample 9–10 yr Cloud/DevOps/K8s/FinTech demonstration scenario | `shared/test-data/`, `api/sample.py` | Complete | Before 89.5 → After 90.8, 100% integrity |
| R21 | Comprehensive unit, integration, ATS corpus, security tests | `tests/` | Complete | 19/19 `pytest` PASS |
| R22 | Android 17 screens, SAF upload, export, share, offline/backend sync | `android/app/src/main/` | Built (untested on emulator) | Compiled cleanly + `lintVitalRelease` PASS |
