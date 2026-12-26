"""Security tests: secret redaction, upload validation, path traversal, consent gate, auth token."""
from __future__ import annotations

import io
import zipfile

from app.security.redaction import mask_secret, redact_text


def test_secret_redaction_and_masking():
    fake_gem = "AIza" + "A" * 35
    fake_oai = "sk-" + "b" * 32
    assert "AIza" not in redact_text(f"error using key={fake_gem}")
    assert "sk-" not in redact_text(f"Authorization: Bearer {fake_oai}")
    assert fake_gem not in mask_secret(fake_gem)
    assert mask_secret(fake_gem).endswith("AAAA")


def test_rejects_malicious_and_disguised_uploads(client):
    # Executable disguised as .pdf
    r = client.post("/api/resumes/upload", files={"file": ("evil.pdf", b"MZ\x90\x00fake-exe", "application/pdf")})
    assert r.status_code == 400

    # Invalid extension
    r2 = client.post("/api/resumes/upload", files={"file": ("script.sh", b"#!/bin/bash\necho hi", "text/plain")})
    assert r2.status_code == 400

    # Path traversal filename with fake docx
    r3 = client.post("/api/resumes/upload", files={"file": ("../../etc/passwd.txt", b"normal resume text here enough chars", "text/plain")})
    assert r3.status_code == 200
    assert ".." not in r3.json()["metadata"]["filename"]
    assert "/" not in r3.json()["metadata"]["filename"]

    # Zip archive missing word/document.xml
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("evil.txt", "not a docx")
    r4 = client.post("/api/resumes/upload", files={"file": ("fake.docx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")})
    assert r4.status_code == 400


def test_path_traversal_download_blocked(client):
    r = client.get("/api/builder/exports/../../etc/passwd/download/txt")
    assert r.status_code in {400, 404}


def test_consent_gate_blocks_external_ai_without_consent(client):
    # Load sample
    s = client.post("/api/sample/load").json()
    resume_id = s["resume"]["id"]

    # Configure fake key without granting consent
    cfg = client.post("/api/ai/config", json={
        "provider": "gemini",
        "model": "gemini-3.8-flash",
        "api_key": "AIza" + "Z" * 35,
    })
    assert cfg.status_code == 200
    # Key must NEVER be returned in plaintext
    assert "ZZZZZZZZ" not in cfg.text
    assert cfg.json()["has_api_key"] is True

    # External AI reconstruction MUST return 403 until consent is explicitly granted
    blocked = client.post("/api/ai/reconstruct", json={"resume_id": resume_id, "use_ai": True})
    assert blocked.status_code == 403

    # Clear key cleanly
    clr = client.post("/api/ai/config", json={"provider": "gemini", "model": "gemini-3.8-flash", "clear_api_key": True})
    assert clr.json()["has_api_key"] is False


def test_security_headers_present(client):
    r = client.get("/api/health")
    assert r.headers.get("x-content-type-options") == "nosniff"
    assert r.headers.get("x-frame-options") == "DENY"
    assert r.headers.get("referrer-policy") == "no-referrer"
