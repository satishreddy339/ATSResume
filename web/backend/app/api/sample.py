"""Loads the real-world 9.5-year Cloud/DevOps/K8s/FinTech demonstration scenario."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import verify_access
from app.ats_engine.jd_analyzer import analyze_job_description
from app.ats_engine.scorer import run_ats_analysis
from app.config import get_settings
from app.db import get_db
from app.parsers.factory import parse_resume_to_document

router = APIRouter(prefix="/api/sample", tags=["Sample Demo"], dependencies=[Depends(verify_access)])


@router.post("/load")
async def load_sample_scenario():
    test_data = get_settings().shared_dir / "test-data"
    resume_path = test_data / "sample_cloud_devops_resume.txt"
    jd_path = test_data / "sample_senior_cloud_devops_jd.txt"
    if not resume_path.exists() or not jd_path.exists():
        raise HTTPException(status_code=404, detail="Sample demonstration files not found.")

    resume_bytes = resume_path.read_bytes()
    jd_text = jd_path.read_text(encoding="utf-8")

    resume_doc = parse_resume_to_document(
        content=resume_bytes,
        filename="sample_cloud_devops_resume.txt",
        ext=".txt",
        label="Sample Master — Cloud & DevOps Engineer (9.5 yrs)",
        is_master=True,
        target_role="Senior Cloud DevOps Engineer — Banking & Financial Services",
    )
    jd = analyze_job_description(
        raw_text=jd_text,
        title="Senior Cloud DevOps Engineer — Banking and Financial Services",
        company="Sample Financial Services Corp",
    )
    analysis = run_ats_analysis(resume_doc, jd)

    db = get_db()
    db.save_resume(resume_doc.model_dump())
    db.save_job(jd.model_dump())
    db.save_analysis(analysis.model_dump())

    return {
        "resume": resume_doc,
        "job": jd,
        "analysis": analysis,
    }
