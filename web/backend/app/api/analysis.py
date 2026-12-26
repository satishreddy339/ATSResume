"""ATS compatibility analysis & transparent scoring endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.deps import verify_access
from app.ats_engine.profiles import ATS_PROFILES
from app.ats_engine.scorer import run_ats_analysis
from app.db import get_db
from app.models.schemas import (
    ATSAnalysisReport,
    JobDescriptionAnalysis,
    ParsedResumeDocument,
    ScoringWeights,
)

router = APIRouter(prefix="/api/analysis", tags=["ATS Analysis"], dependencies=[Depends(verify_access)])


class AnalyzeRequest(BaseModel):
    resume_id: str
    job_id: str | None = None
    weights: ScoringWeights | None = None


@router.post("/run", response_model=ATSAnalysisReport)
async def run_analysis(req: AnalyzeRequest):
    db = get_db()
    r_row = db.get_resume(req.resume_id)
    if not r_row:
        raise HTTPException(status_code=404, detail="Resume not found.")
    doc = ParsedResumeDocument.model_validate(r_row)

    jd = None
    if req.job_id:
        j_row = db.get_job(req.job_id)
        if not j_row:
            raise HTTPException(status_code=404, detail="Job description not found.")
        jd = JobDescriptionAnalysis.model_validate(j_row)

    report = run_ats_analysis(doc, jd=jd, weights=req.weights)
    db.save_analysis(report.model_dump())
    return report


@router.get("/profiles")
async def list_ats_profiles():
    return [
        {
            "id": p.id,
            "name": p.name,
            "prefers_docx": p.prefers_docx,
            "notes": p.notes,
            "disclaimer": "Compatibility profile based on observed parsing practices; not an official vendor integration.",
        }
        for p in ATS_PROFILES
    ]


@router.get("", response_model=list[ATSAnalysisReport])
async def list_analyses(resume_id: str | None = None):
    return [ATSAnalysisReport.model_validate(a) for a in get_db().list_analyses(resume_id)]


@router.get("/{analysis_id}", response_model=ATSAnalysisReport)
async def get_analysis(analysis_id: str):
    row = get_db().get_analysis(analysis_id)
    if not row:
        raise HTTPException(status_code=404, detail="Analysis report not found.")
    return ATSAnalysisReport.model_validate(row)
