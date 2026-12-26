# API Reference Guide

Base URL (local): `http://127.0.0.1:8000`  
Interactive OpenAPI Docs: `http://127.0.0.1:8000/docs`

If `LOCAL_AUTH_TOKEN` is configured in `.env`, include header:
```http
Authorization: Bearer <LOCAL_AUTH_TOKEN>
```

## Endpoints (32 total)

| Group | Method & Path | Description |
|---|---|---|
| Health | `GET /api/health` | Status, version, Tesseract OCR availability, auth flag |
| Sample | `POST /api/sample/load` | Load 9.5-yr Cloud/DevOps/FinTech resume + target JD + ATS report |
| Resumes | `POST /api/resumes/upload` | Multipart upload (`pdf`, `docx`, `txt`, `rtf`, `png`, `jpg`) with security checks |
| Resumes | `POST /api/resumes/paste` | Parse pasted plain-text resume |
| Resumes | `GET /api/resumes` | List master & tailored resume versions |
| Resumes | `GET /api/resumes/{id}` | Retrieve structured resume document |
| Resumes | `PUT /api/resumes/{id}` | Update structured content & re-generate plain text |
| Resumes | `POST /api/resumes/{id}/versions` | Clone tailored version without overwriting master |
| Resumes | `DELETE /api/resumes/{id}` | Delete resume version |
| Jobs | `POST /api/jobs/paste` | Analyze pasted job description |
| Jobs | `POST /api/jobs/upload` | Upload & analyze JD file (`pdf`, `docx`, `txt`, `rtf`) |
| Jobs | `GET /api/jobs` / `GET /api/jobs/{id}` / `DELETE /api/jobs/{id}` | Manage analyzed JDs |
| Analysis | `POST /api/analysis/run` | Run ATS analysis with optional custom `weights` |
| Analysis | `GET /api/analysis/profiles` | List 13 ATS compatibility profiles & notes |
| Analysis | `GET /api/analysis` / `GET /api/analysis/{id}` | Retrieve analysis history |
| AI | `GET /api/ai/status` | Active provider, model, masked key, consent status |
| AI | `POST /api/ai/config` | Configure Gemini/OpenAI/Anthropic/Groq/Ollama/compatible (key kept in memory only) |
| AI | `POST /api/ai/test` | Verify provider connectivity without sending resume data |
| AI | `GET /api/ai/models` | Query available models |
| AI | `POST /api/ai/reconstruct` | Execute staged reconstruction (`use_ai=true` requires consent + key, else `403`) |
| AI | `GET /api/ai/proposals/{version_id}` | List before/after change proposals |
| AI | `PATCH /api/ai/proposals/{proposal_id}` | Approve/reject individual change |
| Builder | `GET /api/builder/templates` | List 5 ATS-safe single-column templates |
| Builder | `POST /api/builder/generate` | Generate DOCX, searchable PDF & TXT and run full re-parse validation |
| Builder | `GET /api/builder/exports` / `GET /api/builder/exports/{id}` | List/view export validation reports |
| Builder | `GET /api/builder/exports/{id}/download/{fmt}` | Safe download (`docx`, `pdf`, `txt`) |
| Privacy | `GET /api/privacy/status` | Consent state, storage counts, TTL |
| Privacy | `POST /api/privacy/consent` | Grant or revoke external AI transfer consent |
| Privacy | `POST /api/privacy/cleanup` | Purge expired temporary files |
| Privacy | `DELETE /api/privacy/all` | Wipe SQLite DB, temp files, exports, and runtime keys |
| Privacy | `GET /api/privacy/policy` | Return `PRIVACY_POLICY.md` |
