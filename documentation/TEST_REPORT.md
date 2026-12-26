# Test Report — ATSResume Platform

## Backend & ATS Test Suite (`pytest`)
Command:
```bash
web/backend/.venv/bin/pytest -c web/backend/pyproject.toml tests/ -v
```
Result: **19 passed, 0 failed** (3.62s)

- **Unit Tests (`tests/unit/test_core_engines.py`)**: 6/6 passed
  - `test_section_extractor_sample_resume`
  - `test_jd_analyzer_and_honest_gap_detection`
  - `test_configurable_scoring_weights`
  - `test_categorize_skills_preserves_only_verified`
  - `test_factual_integrity_catches_fabrications`
  - `test_docx_and_searchable_pdf_roundtrip`
- **ATS Corpus Tests (`tests/ats/test_ats_corpus.py`)**: 7/7 passed
  - `test_corpus_detects_tables_docx`
  - `test_corpus_detects_headers_footers_docx`
  - `test_corpus_detects_multicolumn_docx`
  - `test_corpus_detects_unusual_bullets_and_inconsistent_dates`
  - `test_corpus_detects_two_column_pdf`
  - `test_corpus_detects_scanned_pdf_and_runs_ocr`
  - `test_all_five_templates_pass_ats_hygiene`
- **Integration Tests (`tests/integration/test_api_workflow.py`)**: 1/1 passed
  - `test_full_end_to_end_workflow` (Health → Sample → Offline Reconstruction → Approval → Generate & Validate DOCX/PDF/TXT → Downloads → Master Preservation → Delete All)
- **Security Tests (`tests/security/test_security.py`)**: 5/5 passed
  - `test_secret_redaction_and_masking`
  - `test_rejects_malicious_and_disguised_uploads`
  - `test_path_traversal_download_blocked`
  - `test_consent_gate_blocks_external_ai_without_consent`
  - `test_security_headers_present`

## Frontend Build (`web/frontend`)
Command:
```bash
cd web/frontend && npm run build
```
Result: **PASS** (`tsc -b && vite build` — 0 TypeScript errors, built in 2.10s, gzipped bundle `62.71 kB`).

## Live Bugs Caught & Fixed During Testing
1. **Multi-column DOCX detection**: `python-docx` includes a default `<w:cols w:space="720"/>` tag before custom `<w:cols w:num="2"/>` tags; updated `docx_parser.py` to inspect `findall(w:cols)`.
2. **Star bullet swallowing experience header**: `★` and `☆` were missing from `BULLET_PREFIX_RE` in `section_extractor.py`, causing an unrecognized bullet right after a role header with 0 prior bullets to overwrite the role entry. Fixed and verified via corpus test.

## Android Build & Unit Tests (`android/`)
Command:
```bash
cd android && ./gradlew --no-daemon testDebugUnitTest assembleDebug assembleRelease
```
*(In rate-limited CI/sandbox environments, pass `--init-script` pointing to Google's Maven Central mirror.)*

Result: **BUILD SUCCESSFUL** (1m 49s, 100 actionable tasks)
- **Debug APK**: `android/app/build/outputs/apk/debug/app-debug.apk` (**18 MB**)
- **Release APK (R8 minified & resource shrunk)**: `android/app/build/outputs/apk/release/app-release.apk` (**1.5 MB**)
- **Unit Tests (`:app:testDebugUnitTest`)**: **PASS** (`ModelSerializationTest`)
- **Lint (`:app:lintVitalRelease`)**: **PASS**
- **Kotlin warnings/errors**: **0** (replaced deprecated `ArrowBack` with `AutoMirrored.Filled.ArrowBack`; added `-dontwarn` rules for Tink compile-only `errorprone` annotations in `proguard-rules.pro`).

> **Note (Section 9.4 transparency)**: This headless Linux VM has no preinstalled Android emulator system images, so runtime installation / interactive UI testing on an Android emulator or physical device has **not** yet been performed and should be run locally via Android Studio before publishing to end users.
