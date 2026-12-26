# System Architecture — Local-First AI Resume Analyzer & Universal ATS Resume Builder

## 1. Architectural Principles

1. **Local-First & Privacy-by-Default**: Parsing, formatting audits, keyword matching, JD extraction, scoring, document generation, and validation execute 100% locally with zero mandatory cloud dependency.
2. **Zero-Fabrication Factual Integrity**: AI outputs are constrained by strict JSON schemas and validated deterministically against the immutable master resume before display or export. Employers, titles, dates, degrees, certifications, metrics, and unseen technologies are never invented.
3. **Gemini-First, Provider-Independent AI**: Google Gemini (`google-genai` SDK) is the default provider. An abstract provider interface supports OpenAI, Anthropic Claude, Groq, Ollama, and any OpenAI-compatible endpoint.
4. **Two Interoperable Deliverables**:
   - **Deliverable A**: Local Web Application (Python FastAPI backend + React/TypeScript/Tailwind frontend + SQLite).
   - **Deliverable B**: Native Android Application (Kotlin + Jetpack Compose + Material 3 + MVVM + Retrofit + Room + Android Keystore).

## 2. High-Level Component Diagram

```mermaid
flowchart LR
    subgraph Clients
        Web["React + TypeScript Web UI<br/>(localhost:5173 / served by :8000)"]
        And["Native Android App<br/>(Kotlin + Jetpack Compose + Material 3)"]
    end

    subgraph Backend["Local Python FastAPI Backend (:8000)"]
        Sec["Security Middleware<br/>(Auth, Rate Limit, Redaction, File Validation)"]
        API["REST API Routers<br/>(/resumes, /jobs, /analysis, /ai, /builder, /privacy)"]
        Parse["Multi-Format Parser + OCR<br/>(DOCX, PyMuPDF, pdfplumber, TXT, RTF, Tesseract)"]
        ATS["ATS Engine<br/>(13 Profiles, Formatting, Parsing, JD Matrix, Scorer)"]
        AIO["Staged AI Orchestrator<br/>(8 Focused Tasks, Schema Validated)"]
        Gen["Document Generator<br/>(5 ATS Templates: DOCX, Searchable PDF, TXT)"]
        Val["Validation & Integrity Engine<br/>(Re-parse, Reading Order, Diff, Fact Check)"]
        DB[("SQLite Local Store<br/>+ Ephemeral Temp Files")]
    end

    subgraph Providers["Optional External / Local AI Providers"]
        Gem["Google Gemini API<br/>(google-genai SDK, Default)"]
        OAI["OpenAI / Groq / Compatible"]
        Ant["Anthropic Claude"]
        Oll["Ollama (Local LLM)"]
    end

    Web --> Sec
    And -->|"LAN / HTTPS + Bearer Token"| Sec
    Sec --> API
    API --> Parse
    API --> ATS
    API --> AIO
    API --> Gen
    API --> Val
    API --> DB
    AIO --> Gem
    AIO --> OAI
    AIO --> Ant
    AIO --> Oll
```

## 3. Data Separation Model

We strictly separate four distinct data layers in SQLite and API payloads:

1. **Master Resume (`master_resume`)**: Immutable parsed snapshot of what the user actually uploaded. Never overwritten automatically.
2. **Tailored Versions (`resume_versions`)**: Role-specific derivatives (e.g., Cloud Architect, Senior DevOps, Platform Engineer, Kubernetes Engineer, DevSecOps, MLOps, LLMOps, AI Infrastructure).
3. **Deterministic Analysis (`analyses`)**: Application-calculated ATS scores, formatting findings, parsing simulation, plain-text extraction, keyword density, and JD matrix.
4. **AI Proposals & User Approvals (`change_proposals`)**: Field-level before/after recommendations showing reason, meaning-change flag, factual-integrity status, and explicit user approval state (`pending`, `approved`, `rejected`).

## 4. Staged AI Pipeline (8 Independent Tasks)

Instead of one monolithic prompt, the orchestrator executes focused, schema-validated stages:

1. `resume_parsing_assistance` — resolves ambiguous lines/headers without altering facts.
2. `jd_analysis` — extracts mandatory/preferred requirements, technical & non-technical keywords.
3. `keyword_comparison` — classifies exact, semantic, related, missing, and unsupported skills.
4. `summary_generation` — drafts concise summary grounded strictly in verified history.
5. `experience_rewriting` — transforms bullets to STAR / action-impact-result form without inventing metrics.
6. `resume_reconstruction` — assembles structured, categorized skills and tailored draft.
7. `ats_issue_explanation` — generates actionable plain-language remediation guidance.
8. `final_content_validation` — audits draft against master resume for subtle drift or unsupported claims.

When no AI provider key is configured or consent is not granted, deterministic local heuristics handle parsing, JD analysis, keyword matching, formatting checks, scoring, template formatting, and integrity verification offline.

## 5. Security & Secret Management

- **No hardcoded keys** in backend, frontend, or Android source.
- **Backend proxy pattern**: Frontend never holds or transmits AI provider keys directly to third parties.
- **Environment variables & redacted logging**: Keys loaded from `.env` or session runtime config; custom `logging.Filter` scrubs API keys, Bearer tokens, and authorization headers from all logs.
- **Android Keystore**: Protected local storage (`EncryptedSharedPreferences` / AES-256-GCM backed by Android Keystore) for backend bearer token and optional personal-mode direct Gemini key (with explicit warning).
- **Upload Hardening**: Extension allowlist, magic-byte inspection, max size enforcement, zip-bomb compression ratio check on DOCX, path-traversal prevention via UUID storage filenames, and scheduled TTL cleanup.
- **Consent Gate**: External AI calls return HTTP `403` unless explicit per-session/persisted user consent is recorded.

## 6. ATS Compatibility Profiles

Compatibility profiles model known parsing and layout sensitivities across 13 major ecosystems:
Workday, Greenhouse, Lever, iCIMS, SmartRecruiters, Oracle Recruiting Cloud, SAP SuccessFactors, Taleo, Ashby, Jobvite, BambooHR, UKG, and ADP Recruiting.

> **Disclaimer**: Profiles represent conservative, industry-observed parsing compatibility guidelines — **not** proprietary integrations, endorsements, or pass/fail guarantees.
