"""FastAPI server for Multi-Social Video Studio."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
import shutil
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .config import PLATFORM_SPECS, REPO_ROOT, settings
from .database import add_publish_log, create_job, get_job, init_db, list_jobs, list_publish_logs, update_job
from .services.caption_engine import generate_captions
from .services.connectors import dispatch_single_platform, normalize_utc_schedule
from .services.packager import build_shareable_zip
from .services.video_processor import batch_export_all, check_ffmpeg_health, generate_demo_video, probe_video


@asynccontextmanager
async def lifespan(_app: FastAPI):
    for d in (settings.data_dir, settings.uploads_dir, settings.exports_dir, settings.dist_dir):
        d.mkdir(parents=True, exist_ok=True)
    init_db()
    yield


app = FastAPI(title="Multi-Social Video Studio", version="1.0.0", lifespan=lifespan)


if settings.exports_dir.exists():
    app.mount("/exports", StaticFiles(directory=str(settings.exports_dir)), name="exports")
if settings.uploads_dir.exists():
    app.mount("/uploads", StaticFiles(directory=str(settings.uploads_dir)), name="uploads")


class DemoRequest(BaseModel):
    title: str = "5 AI Productivity Tips for Creators"
    topic: str = "How to repurpose one video cleanly across YouTube, Reels, Shorts, TikTok, LinkedIn, and X"
    duration_sec: int = 4


class ExportRequest(BaseModel):
    ratios: list[str] = ["16:9", "9:16", "1:1"]


class CaptionRequest(BaseModel):
    title: str
    topic: str
    cta: str = ""
    platforms: list[str] = list(PLATFORM_SPECS.keys())
    use_ollama: bool = True


class PublishRequest(BaseModel):
    platforms: list[str]
    scheduled_at: str = ""
    approved: bool = False
    connector_mode: str = ""


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    html_file = settings.static_dir / "index.html"
    return HTMLResponse(html_file.read_text(encoding="utf-8"))


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "connector_mode": settings.connector_mode,
        "ffmpeg": check_ffmpeg_health(),
        "platforms": PLATFORM_SPECS,
        "repo_root": str(REPO_ROOT),
    }


@app.get("/api/skills")
def list_skills() -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    if not settings.skills_dir.exists():
        return items
    for sk in sorted(settings.skills_dir.iterdir()):
        md = sk / "SKILL.md"
        if sk.is_dir() and md.is_file():
            items.append({"name": sk.name, "path": str(md), "content": md.read_text(encoding="utf-8")})
    return items


@app.get("/api/jobs")
def api_list_jobs() -> list[dict[str, Any]]:
    return list_jobs()


@app.get("/api/logs")
def api_logs(job_id: str | None = None) -> list[dict[str, Any]]:
    return list_publish_logs(job_id=job_id)


@app.post("/api/jobs/demo")
def api_create_demo(req: DemoRequest) -> dict[str, Any]:
    settings.uploads_dir.mkdir(parents=True, exist_ok=True)
    demo_name = f"demo_{uuid.uuid4().hex[:8]}.mp4"
    dst = settings.uploads_dir / demo_name
    try:
        meta = generate_demo_video(dst, duration_sec=max(2, min(15, req.duration_sec)))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return create_job(req.title, req.topic, str(dst), meta)


@app.post("/api/jobs/upload")
async def api_upload_video(
    file: UploadFile = File(...),
    title: str = Form("Untitled Creator Video"),
    topic: str = Form("Short educational breakdown"),
) -> dict[str, Any]:
    settings.uploads_dir.mkdir(parents=True, exist_ok=True)
    ext = Path(file.filename or "video.mp4").suffix.lower() or ".mp4"
    safe_name = f"upload_{uuid.uuid4().hex[:8]}{ext}"
    dst = settings.uploads_dir / safe_name
    with dst.open("wb") as out:
        shutil.copyfileobj(file.file, out)
    try:
        meta = probe_video(dst)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid media or missing ffprobe: {exc}") from exc
    return create_job(title, topic, str(dst), meta)


@app.post("/api/jobs/{job_id}/export")
def api_export_ratios(job_id: str, req: ExportRequest) -> dict[str, Any]:
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    src = Path(job["source_path"])
    if not src.is_file():
        raise HTTPException(status_code=404, detail="Source video missing on disk")
    out_dir = settings.exports_dir / job_id
    try:
        exports = batch_export_all(src, out_dir, req.ratios)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return update_job(job_id, exports=exports, status="exported")  # type: ignore[return-value]


@app.post("/api/jobs/{job_id}/captions")
async def api_generate_captions(job_id: str, req: CaptionRequest) -> dict[str, Any]:
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    captions, engine = await generate_captions(req.title, req.topic, req.platforms, req.cta, req.use_ollama)
    updated = update_job(job_id, title=req.title, topic=req.topic, captions=captions)
    return {"job": updated, "engine": engine}


@app.post("/api/jobs/{job_id}/publish")
async def api_publish_one_shot(job_id: str, req: PublishRequest) -> dict[str, Any]:
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if not req.approved:
        raise HTTPException(status_code=400, detail="Manual approval is required before publishing.")
    valid_platforms = [p for p in req.platforms if p in PLATFORM_SPECS]
    if not valid_platforms:
        raise HTTPException(status_code=400, detail="Select at least one valid social platform.")

    mode = (req.connector_mode or settings.connector_mode).strip().lower()
    schedule_utc = normalize_utc_schedule(req.scheduled_at)

    job = update_job(
        job_id,
        platforms=valid_platforms,
        scheduled_at=schedule_utc,
        approved=True,
    ) or job

    async def _run_one(plat: str) -> dict[str, Any]:
        try:
            st, receipt = await dispatch_single_platform(job, plat, mode, schedule_utc)
            return add_publish_log(job_id, plat, mode, st, receipt)
        except Exception as exc:
            return add_publish_log(job_id, plat, mode, "failed", {"error": str(exc)})

    results = await asyncio.gather(*(_run_one(p) for p in valid_platforms))
    all_ok = all(r["status"] != "failed" for r in results)
    final_status = "published_sandbox" if (mode == "sandbox" and all_ok) else ("scheduled" if all_ok else "partial_failure")
    updated = update_job(job_id, status=final_status)
    return {"job": updated, "results": results}


@app.get("/api/package/zip")
def api_download_zip() -> FileResponse:
    zip_path = settings.dist_dir / "multi-social-video-studio.zip"
    build_shareable_zip(zip_path)
    return FileResponse(path=str(zip_path), filename="multi-social-video-studio.zip", media_type="application/zip")
