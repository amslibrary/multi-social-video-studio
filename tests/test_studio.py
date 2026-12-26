"""End-to-end verification tests for Multi-Social Video Studio."""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_and_skills_endpoint() -> None:
    r = client.get("/api/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert "youtube" in data["platforms"]
    assert "instagram_reels" in data["platforms"]
    assert "tiktok" in data["platforms"]
    assert "linkedin" in data["platforms"]
    assert "facebook" in data["platforms"]
    assert "x" in data["platforms"]

    rs = client.get("/api/skills")
    assert rs.status_code == 200
    names = {item["name"] for item in rs.json()}
    assert {"social-publisher", "multi-ratio-export", "seo-caption-writer", "subtitles-branding", "batch-scheduler"} <= names


def test_full_demo_export_captions_and_oneshot_publish() -> None:
    if not shutil.which("ffmpeg"):
        return

    # 1. Create synthesized test video
    demo = client.post(
        "/api/jobs/demo",
        json={"title": "Automation Launch", "topic": "One shot multi social publishing", "duration_sec": 2},
    )
    assert demo.status_code == 200
    job = demo.json()
    job_id = job["id"]

    # 2. Export all 3 aspect ratios cleanly
    exp = client.post(f"/api/jobs/{job_id}/export", json={"ratios": ["16:9", "9:16", "1:1"]})
    assert exp.status_code == 200
    exports = exp.json()["exports"]
    assert exports["16:9"]["width"] == 1920 and exports["16:9"]["height"] == 1080
    assert exports["9:16"]["width"] == 1080 and exports["9:16"]["height"] == 1920
    assert exports["1:1"]["width"] == 1080 and exports["1:1"]["height"] == 1080

    # 3. Generate captions across all 7 categories (offline template fast path)
    caps = client.post(
        f"/api/jobs/{job_id}/captions",
        json={
            "title": "Automation Launch",
            "topic": "One shot multi social publishing",
            "platforms": ["youtube", "youtube_shorts", "instagram_reels", "tiktok", "facebook", "linkedin", "x"],
            "use_ollama": False,
        },
    )
    assert caps.status_code == 200
    cap_map = caps.json()["job"]["captions"]
    assert cap_map["x"]["char_count"] <= 280
    assert "#Shorts" in cap_map["youtube_shorts"]["title"]

    # 4. Verify unapproved publish is blocked
    blocked = client.post(
        f"/api/jobs/{job_id}/publish",
        json={"platforms": ["youtube", "instagram_reels"], "approved": False, "connector_mode": "sandbox"},
    )
    assert blocked.status_code == 400

    # 5. Approved one-shot publish across all 7 categories
    pub = client.post(
        f"/api/jobs/{job_id}/publish",
        json={
            "platforms": ["youtube", "youtube_shorts", "instagram_reels", "tiktok", "facebook", "linkedin", "x"],
            "scheduled_at": "2026-12-30T10:00",
            "approved": True,
            "connector_mode": "sandbox",
        },
    )
    assert pub.status_code == 200
    results = pub.json()["results"]
    assert len(results) == 7
    assert all(r["status"] == "simulated_scheduled" for r in results)


def test_shareable_zip_endpoint() -> None:
    zr = client.get("/api/package/zip")
    assert zr.status_code == 200
    zip_file = Path("dist/multi-social-video-studio.zip")
    assert zip_file.is_file()
    with zipfile.ZipFile(zip_file, "r") as zf:
        names = set(zf.namelist())
        assert any(n.endswith("skills/social-publisher/SKILL.md") for n in names)
        assert any(n.endswith("Start_Studio.bat") for n in names)
        assert any(n.endswith("app/main.py") for n in names)
        assert not any("/.venv/" in n or "/data/" in n for n in names)
