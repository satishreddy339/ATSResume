"""Privacy, consent, retention, temp cleanup, and delete-all-data endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.ai_providers.registry import clear_all_runtime_keys
from app.api.deps import verify_access
from app.config import get_settings
from app.db import get_db
from app.models.schemas import ConsentRequest, PrivacyStatus, utc_now_iso
from app.security.cleanup import cleanup_expired_files, wipe_directory_files

router = APIRouter(prefix="/api/privacy", tags=["Privacy & Data"], dependencies=[Depends(verify_access)])


@router.get("/status", response_model=PrivacyStatus)
async def privacy_status():
    s = get_settings()
    db = get_db()
    consent = db.get_setting("privacy_consent", {}) or {}
    counts = db.counts()
    temp_count = sum(
        1 for d in (s.uploads_dir, s.exports_dir) if d.exists() for f in d.iterdir() if f.is_file()
    )
    return PrivacyStatus(
        external_ai_consent=bool(consent.get("consent_granted", False)),
        consent_provider=consent.get("provider", ""),
        consent_timestamp=consent.get("timestamp", ""),
        temp_file_ttl_minutes=s.temp_file_ttl_minutes,
        stored_resumes_count=counts["resumes"],
        stored_jobs_count=counts["jobs"],
        stored_analyses_count=counts["analyses"],
        stored_exports_count=counts["exports"],
        temp_files_count=temp_count,
        local_only_mode=not bool(consent.get("consent_granted", False)),
    )


@router.post("/consent", response_model=PrivacyStatus)
async def update_consent(req: ConsentRequest):
    get_db().set_setting(
        "privacy_consent",
        {
            "consent_granted": req.consent_granted and req.acknowledged_data_transfer,
            "provider": req.provider,
            "timestamp": utc_now_iso(),
        },
    )
    return await privacy_status()


@router.post("/cleanup")
async def run_cleanup():
    s = get_settings()
    deleted = cleanup_expired_files([s.uploads_dir, s.exports_dir], s.temp_file_ttl_minutes)
    return {"deleted_expired_files": deleted}


@router.delete("/all")
async def delete_all_data():
    s = get_settings()
    files_deleted = wipe_directory_files([s.uploads_dir, s.exports_dir])
    get_db().wipe_all_data()
    clear_all_runtime_keys()
    return {"wiped": True, "files_deleted": files_deleted}


@router.get("/policy")
async def get_privacy_policy():
    policy_path = get_settings().shared_dir.parent / "documentation" / "PRIVACY_POLICY.md"
    if policy_path.exists():
        return {"markdown": policy_path.read_text(encoding="utf-8")}
    return {"markdown": "Local-first processing. No resume data leaves your device without explicit consent."}
