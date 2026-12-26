"""AI provider configuration, connection tests, staged reconstruction, and change approvals."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.ai_providers.orchestrator import run_reconstruction
from app.ai_providers.registry import build_provider, get_ai_status, save_ai_config
from app.api.deps import verify_access
from app.db import get_db
from app.models.schemas import (
    AIProviderConfigRequest,
    AIProviderStatus,
    ApprovalStatus,
    ChangeProposal,
    JobDescriptionAnalysis,
    ParsedResumeDocument,
    ReconstructionResult,
    utc_now_iso,
)
from app.resume_builder.txt_generator import generate_txt

router = APIRouter(prefix="/api/ai", tags=["AI & Reconstruction"], dependencies=[Depends(verify_access)])


class ReconstructRequest(BaseModel):
    resume_id: str
    job_id: str | None = None
    target_role: str = ""
    use_ai: bool = True
    version_label: str = ""


class ProposalActionRequest(BaseModel):
    status: ApprovalStatus


@router.get("/status", response_model=AIProviderStatus)
async def ai_status():
    return get_ai_status()


@router.post("/config", response_model=AIProviderStatus)
async def update_ai_config(req: AIProviderConfigRequest):
    return save_ai_config(req)


@router.post("/test")
async def test_ai_connection():
    provider = build_provider()
    ok, message = await provider.test_connection()
    return {"connected": ok, "provider": provider.provider_name, "model": provider.model, "message": message}


@router.get("/models")
async def list_provider_models():
    provider = build_provider()
    models = await provider.list_models()
    return {"provider": provider.provider_name, "models": models}


@router.post("/reconstruct", response_model=ReconstructionResult)
async def reconstruct_resume(req: ReconstructRequest):
    db = get_db()
    r_row = db.get_resume(req.resume_id)
    if not r_row:
        raise HTTPException(status_code=404, detail="Resume not found.")
    master_doc = ParsedResumeDocument.model_validate(r_row)

    jd = None
    if req.job_id:
        j_row = db.get_job(req.job_id)
        if not j_row:
            raise HTTPException(status_code=404, detail="Job description not found.")
        jd = JobDescriptionAnalysis.model_validate(j_row)

    # Check consent gate if external AI requested
    st = get_ai_status()
    if req.use_ai and st.has_api_key and not st.is_local_provider and not st.consent_granted:
        raise HTTPException(
            status_code=403,
            detail="Explicit user consent is required before sending resume content to an external AI provider. Enable consent in Privacy Settings or set use_ai=false for offline mode.",
        )

    result = await run_reconstruction(
        master_doc=master_doc,
        jd=jd,
        use_ai=req.use_ai,
        target_role=req.target_role,
    )

    from app.ats_engine.scorer import run_ats_analysis

    before_analysis = run_ats_analysis(master_doc, jd=jd)

    # Persist as a new tailored version; NEVER overwrite master resume
    now = utc_now_iso()
    plain = generate_txt(result.reconstructed_resume)
    label = req.version_label.strip() or (
        f"Optimized — {jd.title[:45]}" if jd else f"{master_doc.label} (Optimized)"
    )
    new_doc = ParsedResumeDocument(
        id=result.new_version_id,
        label=label,
        is_master=False,
        parent_resume_id=master_doc.parent_resume_id or master_doc.id,
        target_role=req.target_role or (jd.title if jd else master_doc.target_role),
        source_text=plain,
        plain_text_preview=plain,
        structured=result.reconstructed_resume,
        metadata=master_doc.metadata.model_copy(
            update={
                "has_tables": False,
                "has_multiple_columns": False,
                "has_text_boxes": False,
                "has_headers_footers": False,
                "has_floating_elements": False,
                "has_images": False,
                "has_skill_bars_hint": False,
                "is_image_only_pdf": False,
                "is_encrypted": False,
                "ocr_used": False,
                "fonts_used": ["Calibri"],
                "unusual_bullets": [],
                "encoding": "utf-8",
                "warnings": [],
            }
        ),
        created_at=now,
        updated_at=now,
    )
    db.save_resume(new_doc.model_dump())
    db.save_proposals(master_doc.id, new_doc.id, [p.model_dump() for p in result.proposals])

    # Run & persist fresh ATS analysis on the reconstructed version immediately
    after_analysis = run_ats_analysis(new_doc, jd=jd)
    db.save_analysis(after_analysis.model_dump())

    before_codes = {i.code: i.title for i in before_analysis.issues}
    after_codes = {i.code: i.title for i in after_analysis.issues}
    result.before_score = before_analysis.overall_score
    result.after_score = after_analysis.overall_score
    result.issues_fixed = [t for c, t in before_codes.items() if c not in after_codes]
    return result


@router.get("/proposals/{version_id}", response_model=list[ChangeProposal])
async def get_proposals(version_id: str):
    return [ChangeProposal.model_validate(p) for p in get_db().list_proposals(version_id)]


@router.patch("/proposals/{proposal_id}", response_model=ChangeProposal)
async def update_proposal(proposal_id: str, req: ProposalActionRequest):
    updated = get_db().update_proposal_status(proposal_id, req.status.value)
    if not updated:
        raise HTTPException(status_code=404, detail="Proposal not found.")
    return ChangeProposal.model_validate(updated)
