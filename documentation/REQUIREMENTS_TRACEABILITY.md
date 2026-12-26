# Requirements Traceability Matrix

| Req ID | Requirement | Component(s) | Status | Verification |
|---|---|---|---|---|
| R01 | Local web app (Windows/Linux/macOS), simple startup | `web/backend`, `web/frontend`, `start.bat`, `start.sh` | Planned | Build + live HTTP test |
| R02 | Native Android APK (Kotlin + Jetpack Compose + Material 3) | `android/` | Planned | Gradle `assembleDebug` & `assembleRelease` |
| R03 | 14-step end-to-end resume optimization workflow | API + Web UI + Android UI | Planned | Integration test + E2E smoke test |
| R04 | Strict zero-fabrication factual preservation | `validators/integrity.py`, `shared/prompts/` | Planned | Unit + adversarial fabrication tests |
| R05 | 13 ATS compatibility profiles (clearly labeled as profiles) | `ats_engine/profiles.py` | Planned | Unit + corpus test |
| R06 | Resume parsing & formatting compatibility checks (20+ rules) | `ats_engine/parsing_checker.py`, `formatting_checker.py` | Planned | Synthetic ATS corpus test |
| R07 | Input formats: DOCX, PDF, TXT, RTF, scanned PDF OCR, JPG, PNG | `parsers/` | Planned | Unit parser tests |
| R08 | Output formats: DOCX (primary), searchable PDF, TXT | `resume_builder/` | Planned | Re-parse & text-extraction tests |
| R09 | Transparent weighted scoring (7 dimensions, configurable) | `ats_engine/scorer.py` | Planned | Unit tests + UI explanation |
| R10 | JD intelligence engine & requirement coverage matrix | `ats_engine/jd_analyzer.py`, `keyword_engine.py` | Planned | Unit + sample use-case test |
| R11 | AI reconstruction (summary, STAR experience, categorized skills, achievements) | `ai_providers/orchestrator.py` | Planned | Unit + schema validation tests |
| R12 | Multiple tailored resume versions preserving immutable master | `db.py`, `api/resumes.py` | Planned | Integration test |
| R13 | Gemini-first (`google-genai`) + OpenAI/Claude/Groq/Ollama/compat | `ai_providers/` | Planned | Unit mock + registry tests |
| R14 | 8 separate staged AI tasks with JSON schema validation | `ai_providers/orchestrator.py`, `shared/schemas/` | Planned | Unit tests |
| R15 | Secure API key management, Android Keystore, log redaction | `security/`, Android `CredentialStore.kt` | Planned | Security pytest suite |
| R16 | Privacy controls, consent gate, retention, delete-all-data | `api/privacy.py`, Web/Android UI | Planned | Integration + security tests |
| R17 | 5 ATS-safe templates + chronological/functional/combination | `resume_builder/templates.py` | Planned | Template re-parse validation |
| R18 | Final re-parse validation, reading order, plain-text check | `validators/document_validator.py` | Planned | Automated validation suite |
| R19 | Resume parsing simulator, keyword density, before/after diff | `ats_engine/simulator.py`, UI | Planned | Unit + API test |
| R20 | Sample 9–10 yr Cloud/DevOps/K8s/FinTech demonstration scenario | `shared/test-data/`, `api/sample.py` | Planned | Integration test + ATS report |
| R21 | Comprehensive unit, integration, ATS corpus, security tests | `tests/` | Planned | `pytest` report |
| R22 | Android 17 screens, SAF upload, export, share, offline/backend sync | `android/app/src/main/` | Planned | Gradle build + unit tests |
