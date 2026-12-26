"""Integration tests covering the full 14-step API workflow end-to-end."""
from __future__ import annotations


def test_full_end_to_end_workflow(client):
    # 1. Health check
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"

    # 2. Load sample Cloud/DevOps/FinTech scenario
    s = client.post("/api/sample/load")
    assert s.status_code == 200
    data = s.json()
    resume_id = data["resume"]["id"]
    job_id = data["job"]["id"]
    assert data["analysis"]["overall_score"] > 0
    assert len(data["analysis"]["ats_profiles"]) == 13

    # 3. Reconstruct in offline mode (never overwrites master)
    rec = client.post("/api/ai/reconstruct", json={"resume_id": resume_id, "job_id": job_id, "use_ai": False})
    assert rec.status_code == 200
    rec_data = rec.json()
    version_id = rec_data["new_version_id"]
    assert version_id != resume_id
    assert len(rec_data["proposals"]) >= 1
    assert rec_data["before_score"] is not None
    assert rec_data["after_score"] is not None
    assert rec_data["after_score"] >= rec_data["before_score"]
    assert len(rec_data["actions_summary"]) >= 1
    assert isinstance(rec_data["missing_keywords"], list)

    # Confirm reconstructed version gets 100% parsing & formatting scores when re-opened
    re_rep = client.post("/api/analysis/run", json={"resume_id": version_id, "job_id": job_id}).json()
    dim_map = {d["key"]: d["score"] for d in re_rep["dimensions"]}
    assert dim_map["parsing"] == 100.0
    assert dim_map["formatting"] == 100.0

    # 4. Approve a proposal
    first_prop = rec_data["proposals"][0]
    patch = client.patch(f"/api/ai/proposals/{first_prop['id']}", json={"status": "approved"})
    assert patch.status_code == 200
    assert patch.json()["approval_status"] == "approved"

    # 5. Generate & validate DOCX, searchable PDF, TXT
    gen = client.post("/api/builder/generate", json={
        "resume_id": version_id,
        "master_resume_id": resume_id,
        "job_id": job_id,
        "template_id": "minimal_ats",
        "format_style": "chronological",
    })
    assert gen.status_code == 200
    val = gen.json()
    assert val["overall_validated"] is True
    assert val["pdf_text_extractable"] is True
    assert val["parsing_status"] == "passed"
    assert val["formatting_status"] == "passed"
    assert val["content_preservation_status"] == "passed"

    # 6. Download all 3 formats
    for fmt in ("docx", "pdf", "txt"):
        dl = client.get(val["files"][fmt])
        assert dl.status_code == 200
        assert len(dl.content) > 200

    # 7. Confirm master resume still intact and delete-all works
    resumes = client.get("/api/resumes").json()
    assert len(resumes) == 2
    assert any(r["is_master"] for r in resumes)
    assert any(not r["is_master"] for r in resumes)

    wipe = client.delete("/api/privacy/all")
    assert wipe.status_code == 200
    assert client.get("/api/resumes").json() == []
