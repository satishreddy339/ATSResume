"""Unit tests for parsers, section extraction, JD analyzer, scoring, and factual integrity."""
from __future__ import annotations

from app.ai_providers.orchestrator import categorize_skills_deterministic
from app.ats_engine.jd_analyzer import analyze_job_description
from app.ats_engine.scorer import run_ats_analysis
from app.models.schemas import ScoringWeights
from app.parsers.factory import parse_resume_to_document
from app.resume_builder.docx_generator import generate_docx_bytes
from app.resume_builder.pdf_generator import generate_pdf_bytes
from app.validators.integrity import check_factual_integrity


def test_section_extractor_sample_resume(sample_resume_text):
    doc = parse_resume_to_document(sample_resume_text.encode("utf-8"), "sample.txt", ".txt")
    st = doc.structured
    assert "Aarav Sharma" in st.contact.full_name
    assert st.contact.email == "aarav.sharma@example.com"
    assert "+91-98765-43210" in st.contact.phone
    assert len(st.experience) == 3
    assert st.experience[0].company == "FinEdge Global Banking Services"
    assert len(st.education) >= 1
    assert len(st.certifications) == 3
    assert st.estimated_years_experience is not None and st.estimated_years_experience >= 9.0
    assert any(s.lower() == "terraform" for s in st.skills)


def test_jd_analyzer_and_honest_gap_detection(sample_resume_text, sample_jd_text):
    doc = parse_resume_to_document(sample_resume_text.encode("utf-8"), "sample.txt", ".txt")
    jd = analyze_job_description(sample_jd_text)
    assert jd.min_years_experience == 8
    assert "Cloud Platforms" in jd.technical_keywords
    assert "AWS" in jd.technical_keywords["Cloud Platforms"]

    report = run_ats_analysis(doc, jd)
    assert 0 <= report.overall_score <= 100
    assert len(report.ats_profiles) == 13
    assert report.keyword_density is not None
    # Genuine gaps NOT in sample resume must be identified as missing/related, never matched as exact
    missing_low = {k.lower() for k in report.keyword_density.missing_keywords}
    assert any(gap in missing_low for gap in {"falco", "vllm", "kafka", "confluent platform"})


def test_configurable_scoring_weights(sample_resume_text, sample_jd_text):
    doc = parse_resume_to_document(sample_resume_text.encode("utf-8"), "sample.txt", ".txt")
    jd = analyze_job_description(sample_jd_text)
    w = ScoringWeights(parsing=0.5, formatting=0.2, keywords=0.1, skills=0.1, experience=0.05, achievements=0.03, readability=0.02)
    report = run_ats_analysis(doc, jd, weights=w)
    assert sum(d.weight for d in report.dimensions) == pytest.approx(1.0, abs=0.01)


def test_categorize_skills_preserves_only_verified():
    raw = ["AWS", "Kubernetes", "Terraform", "Kong API Gateway", "Prometheus", "HashiCorp Vault", "MLflow", "LiteLLM"]
    cats = categorize_skills_deterministic(raw)
    flattened = [s for c in cats for s in c.skills]
    assert set(flattened) == set(raw)
    assert "Kafka" not in flattened


def test_factual_integrity_catches_fabrications(sample_resume_text):
    orig = parse_resume_to_document(sample_resume_text.encode("utf-8"), "sample.txt", ".txt").structured
    tampered = orig.model_copy(deep=True)
    tampered.experience[0].company = "Invented Corp LLC"
    tampered.experience[0].dates_raw = "Jan 2018 - Present"
    tampered.certifications.append("AWS Certified Security - Specialty")
    tampered.experience[0].bullets.append("Reduced latency by 73% saving $2.4M using Kafka and Falco.")

    report = check_factual_integrity(orig, tampered, sample_resume_text)
    assert not report.passed
    categories = {f.category for f in report.flags}
    assert "changed_company" in categories
    assert "changed_dates" in categories
    assert "invented_certification" in categories
    assert "unsupported_metric" in categories
    assert "unsupported_skill" in categories


def test_docx_and_searchable_pdf_roundtrip(sample_resume_text):
    doc = parse_resume_to_document(sample_resume_text.encode("utf-8"), "sample.txt", ".txt")
    docx_bytes = generate_docx_bytes(doc.structured)
    pdf_bytes = generate_pdf_bytes(doc.structured)

    reparsed_docx = parse_resume_to_document(docx_bytes, "out.docx", ".docx")
    assert not reparsed_docx.metadata.has_tables
    assert not reparsed_docx.metadata.has_multiple_columns
    assert not reparsed_docx.metadata.has_text_boxes
    assert not reparsed_docx.metadata.has_headers_footers
    assert reparsed_docx.structured.contact.email == "aarav.sharma@example.com"

    reparsed_pdf = parse_resume_to_document(pdf_bytes, "out.pdf", ".pdf")
    assert not reparsed_pdf.metadata.is_image_only_pdf
    assert "aarav.sharma@example.com" in reparsed_pdf.source_text.lower()
    assert "FinEdge Global Banking Services" in reparsed_pdf.source_text


import pytest  # noqa: E402
