# ATS Validation Report — Sample Scenario & Hazard Corpus

> **Disclaimer**: Results reflect transparent, local heuristic compatibility checks based on common ATS parsing practices. They are **not** official vendor integrations or pass/fail guarantees for Workday, Greenhouse, Lever, or any employer's screening system.

## 1. Real-World Sample Scenario (Section 13)
- **Candidate**: Synthetic 9.5-year Cloud & DevOps Engineer (AWS, Azure, GCP, Kubernetes, Terraform, Kong API Gateway, Jenkins, Argo CD, Observability, FinTech/Banking, Security, MLOps/LLMOps sandbox).
- **Target Role**: Senior Cloud DevOps Engineer — Banking and Financial Services.
- **Mode**: Local deterministic offline reconstruction (`use_ai=false`) — zero external data transfer.

### Before vs After Dimension Scores
| Dimension | Weight | Before | After | Notes |
|---|---|---|---|---|
| ATS Parsing Compatibility | 25% | 100.0 | 100.0 | Name, email, phone, location, 3 roles, education, 3 certs extracted |
| Formatting Compatibility | 15% | 100.0 | 100.0 | Single-column, zero tables/textboxes/images/header-footer contact info |
| Keyword Alignment | 20% | 77.1 | 77.1 | 52/70 JD keywords matched; gaps NOT fabricated |
| Skills Alignment | 15% | 83.0 | 83.0 | Verified skills categorized without inserting unseen tech |
| Experience Relevance | 10% | 100.0 | 100.0 | ~9.5 yrs meets 8+ yr target with strong domain overlap |
| Achievement Quality | 10% | 67.1 | **80.0** | Passive phrasing replaced with direct action verbs (0 invented metrics) |
| Recruiter Readability | 5% | 98.0 | 98.0 | Crisp bullet lengths, clear hierarchy |
| **Overall Resume Quality** | **100%** | **89.5** | **90.8** | **+1.3 improvement with 100% factual integrity** |

### Genuine Gaps Flagged (Not Fabricated)
`Policy as Code`, `Remote State`, `Reusable Modules`, `Falco`, `Kafka`, `Confluent Platform`, `leadership`, `problem-solving`, `project management`, `incident management`, `runbook`, `cross-functional`, `documentation`.

*(User is prompted with clarification questions instead of auto-inserting unverified terms.)*

### Exported Artifact Validation (`minimal_ats`, `chronological`)
- **Overall Validated**: `PASS`
- **DOCX Re-parse Status**: `passed` (zero tables, zero columns, zero text boxes, contact info preserved)
- **PDF Searchable Text Layer**: `True` (text-based ReportLab PDF, zero image rasterization)
- **Plain-Text Consistency**: `passed`
- **Factual Integrity Score**: `100.0 / 100` (zero changed dates/companies/titles, zero invented certs/metrics/skills)

## 2. All 5 Templates ATS Hygiene Check
Every generated template (`minimal_ats`, `professional_corporate`, `senior_technical`, `engineering_leadership`, `executive`) was automatically re-parsed across both DOCX and PDF outputs in `tests/ats/test_ats_corpus.py`:
- Parsing score ≥ 90/100 on all 5 templates
- Formatting score ≥ 95/100 on all 5 templates
- Zero tables, zero multi-column layouts, zero text boxes, zero image-only PDFs

## 3. Hazard Detection Corpus Results
| Synthetic Hazard Fixture | Expected Detection | Result |
|---|---|---|
| DOCX with layout tables | `FMT_TABLES` | PASS |
| DOCX with contact info in header/footer | `FMT_HEADERS_FOOTERS` | PASS |
| Multi-column DOCX (`w:cols num="2"`) | `FMT_MULTI_COLUMN` | PASS |
| Unusual bullets (`➤`, `★`) + mixed dates (`Jan 2022`, `03/2019`) | `FMT_UNUSUAL_BULLETS`, `FMT_INCONSISTENT_DATES` | PASS |
| Two-column PDF | `FMT_MULTI_COLUMN` | PASS |
| Scanned image-only PDF | `FMT_IMAGE_ONLY_PDF` + Tesseract OCR fallback | PASS |
