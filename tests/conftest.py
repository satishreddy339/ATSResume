"""Shared pytest fixtures for ATSResume backend tests."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "web" / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


@pytest.fixture()
def temp_env(tmp_path, monkeypatch):
    """Isolate SQLite DB, uploads, and exports per test."""
    data_dir = tmp_path / "data"
    db_path = data_dir / "test.db"
    monkeypatch.setenv("DATA_DIR", str(data_dir))
    monkeypatch.setenv("SQLITE_DB_PATH", str(db_path))

    from app import config, db
    config.get_settings.cache_clear()
    db._db_instance = None
    settings = config.get_settings()
    settings.ensure_dirs()
    yield settings
    config.get_settings.cache_clear()
    db._db_instance = None


@pytest.fixture()
def client(temp_env):
    from app.main import create_app
    app = create_app()
    with TestClient(app) as tc:
        yield tc


@pytest.fixture()
def sample_resume_text() -> str:
    return (REPO_ROOT / "shared" / "test-data" / "sample_cloud_devops_resume.txt").read_text(encoding="utf-8")


@pytest.fixture()
def sample_jd_text() -> str:
    return (REPO_ROOT / "shared" / "test-data" / "sample_senior_cloud_devops_jd.txt").read_text(encoding="utf-8")
