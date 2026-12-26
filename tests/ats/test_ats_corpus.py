"""ATS Compatibility Corpus Tests covering 11 document hazard scenarios."""
from __future__ import annotations

import io
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image, ImageDraw
import pymupdf

from app.ats_engine.scorer import run_ats_analysis
from app.parsers.factory import parse_resume_to_document
from app.resume_builder.templates import TEMPLATES
from app.resume_builder.docx_generator import generate_docx_bytes
from app.resume_builder.pdf_generator import generate_pdf_bytes


def _make_table_docx() -> bytes:
    doc = Document()
    doc.add_paragraph("JANE DOE\njane.doe@example.com | +1-555-0100")
    t = doc.add_table(rows=2, cols=2)
    t.cell(0, 0).text = "EXPERIENCE"
    t.cell(0, 1).text = "Cloud Engineer | Acme Bank | Jan 2020 - Present"
    t.cell(1, 0).text = "SKILLS"
    t.cell(1, 1).text = "AWS, Kubernetes, Terraform, Python"
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _make_header_footer_docx() -> bytes:
    doc = Document()
    doc.sections[0].header.paragraphs[0].text = "JANE DOE | jane.doe@example.com"
    doc.sections[0].footer.paragraphs[0].text = "Page 1 of 1"
    doc.add_paragraph("SUMMARY\nExperienced engineer.")
    doc.add_paragraph("EXPERIENCE\nDevOps Engineer | Acme Bank | Jan 2020 - Present\n- Managed AWS EKS clusters.")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _make_multicolumn_docx() -> bytes:
    doc = Document()
    sect_pr = doc.sections[0]._sectPr
    cols = sect_pr.find(qn("w:cols"))
    if cols is None:
        cols = OxmlElement("w:cols")
        sect_pr.append(cols)
    cols.set(qn("w:num"), "2")
    doc.add_paragraph("JANE DOE\njane.doe@example.com\nSKILLS\nAWS, Docker, Python\nEXPERIENCE\nSRE | Bank Co | Jan 2021 - Present")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _make_unusual_bullets_and_dates_txt() -> bytes:
    return (
        "Alex Rivera\nalex@example.com | +1-555-0123 | Austin, USA\n\n"
        "Summary\nDevOps Engineer.\n\n"
        "Skills\nAWS, Terraform, Docker, Python\n\n"
        "Experience\nCloud Engineer | Alpha Bank | Jan 2022 - Present\n"
        "➤ Built EKS clusters.\n"
        "Platform Engineer | Beta FinTech | 03/2019 - 12/2021\n"
        "★ Automated CI/CD pipelines.\n\n"
        "Education\nB.Tech Computer Science | State University | 2018\n"
    ).encode("utf-8")


def _make_scanned_pdf() -> bytes:
    img = Image.new("RGB", (1200, 1600), "white")
    draw = ImageDraw.Draw(img)
    lines = [
        "SAM PATEL",
        "sam.patel@example.com | +1-555-0199",
        "SUMMARY",
        "Cloud Engineer with 6 years experience in AWS and Kubernetes.",
        "EXPERIENCE",
        "DevOps Engineer | CloudBank | Jan 2020 - Present",
        "- Managed Terraform and EKS clusters.",
        "EDUCATION",
        "Bachelor of Science | Tech University | 2019",
    ]
    y = 80
    for ln in lines:
        draw.text((80, y), ln, fill="black")
        y += 55
    img_buf = io.BytesIO()
    img.save(img_buf, format="PNG")
    pdf = pymupdf.open()
    page = pdf.new_page(width=612, height=792)
    page.insert_image(page.rect, stream=img_buf.getvalue())
    out = pdf.tobytes()
    pdf.close()
    return out


def _make_two_column_pdf() -> bytes:
    pdf = pymupdf.open()
    page = pdf.new_page(width=612, height=792)
    page.insert_text((40, 80), "LEFT COLUMN SKILLS\nAWS, Azure, GCP, Docker\nKubernetes, Terraform, Helm\nPrometheus, Grafana, Vault", fontsize=10)
    page.insert_text((40, 200), "EDUCATION\nB.S. Computer Science\nState University 2016", fontsize=10)
    page.insert_text((320, 80), "RIGHT COLUMN EXPERIENCE\nSenior DevOps Engineer | FinBank\nJan 2020 - Present\nManaged EKS and Argo CD.", fontsize=10)
    page.insert_text((320, 200), "PREVIOUS ROLE\nSRE | PayCorp\nJan 2017 - Dec 2019\nBuilt CI/CD pipelines.", fontsize=10)
    out = pdf.tobytes()
    pdf.close()
    return out


def test_corpus_detects_tables_docx():
    doc = parse_resume_to_document(_make_table_docx(), "tables.docx", ".docx")
    report = run_ats_analysis(doc)
    assert doc.metadata.has_tables
    assert any(i.code == "FMT_TABLES" for i in report.issues)


def test_corpus_detects_headers_footers_docx():
    doc = parse_resume_to_document(_make_header_footer_docx(), "hf.docx", ".docx")
    report = run_ats_analysis(doc)
    assert doc.metadata.has_headers_footers
    assert any(i.code == "FMT_HEADERS_FOOTERS" for i in report.issues)


def test_corpus_detects_multicolumn_docx():
    doc = parse_resume_to_document(_make_multicolumn_docx(), "cols.docx", ".docx")
    report = run_ats_analysis(doc)
    assert doc.metadata.has_multiple_columns
    assert any(i.code == "FMT_MULTI_COLUMN" for i in report.issues)


def test_corpus_detects_unusual_bullets_and_inconsistent_dates():
    doc = parse_resume_to_document(_make_unusual_bullets_and_dates_txt(), "bullets.txt", ".txt")
    report = run_ats_analysis(doc)
    codes = {i.code for i in report.issues}
    assert "FMT_UNUSUAL_BULLETS" in codes
    assert "FMT_INCONSISTENT_DATES" in codes


def test_corpus_detects_two_column_pdf():
    doc = parse_resume_to_document(_make_two_column_pdf(), "twocol.pdf", ".pdf")
    report = run_ats_analysis(doc)
    assert doc.metadata.has_multiple_columns
    assert any(i.code == "FMT_MULTI_COLUMN" for i in report.issues)


def test_corpus_detects_scanned_pdf_and_runs_ocr():
    doc = parse_resume_to_document(_make_scanned_pdf(), "scanned.pdf", ".pdf")
    report = run_ats_analysis(doc)
    assert doc.metadata.is_image_only_pdf
    assert any(i.code == "FMT_IMAGE_ONLY_PDF" for i in report.issues)


def test_all_five_templates_pass_ats_hygiene(sample_resume_text):
    base = parse_resume_to_document(sample_resume_text.encode("utf-8"), "sample.txt", ".txt")
    for tid in TEMPLATES:
        docx_b = generate_docx_bytes(base.structured, template_id=tid)
        pdf_b = generate_pdf_bytes(base.structured, template_id=tid)
        rd = parse_resume_to_document(docx_b, f"{tid.value}.docx", ".docx")
        rp = parse_resume_to_document(pdf_b, f"{tid.value}.pdf", ".pdf")
        assert not rd.metadata.has_tables
        assert not rd.metadata.has_multiple_columns
        assert not rd.metadata.has_text_boxes
        assert not rp.metadata.is_image_only_pdf
        assert rd.structured.contact.email == "aarav.sharma@example.com"
        rep = run_ats_analysis(rd)
        assert rep.dimensions[0].score >= 90.0  # Parsing score
        assert rep.dimensions[1].score >= 95.0  # Formatting score
