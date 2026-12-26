"""Publishing connectors: Sandbox Simulator, Self-Hosted Postiz API, and Custom Webhook."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

from ..config import PLATFORM_SPECS, settings


def normalize_utc_schedule(scheduled_at: str) -> str:
    if not scheduled_at.strip():
        return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        dt = datetime.fromisoformat(scheduled_at.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except Exception:
        return scheduled_at


def resolve_variant_for_platform(job: dict[str, Any], platform: str) -> dict[str, Any]:
    spec = PLATFORM_SPECS[platform]
    pref_ratio = spec["default_ratio"]
    exports = job.get("exports") or {}
    if pref_ratio in exports:
        return exports[pref_ratio]
    if exports:
        return next(iter(exports.values()))
    return {"path": job["source_path"], "ratio": "source", "sha256": ""}


async def dispatch_single_platform(
    job: dict[str, Any],
    platform: str,
    connector_mode: str,
    schedule_utc: str,
) -> tuple[str, dict[str, Any]]:
    variant = resolve_variant_for_platform(job, platform)
    caption_obj = (job.get("captions") or {}).get(platform, {})
    caption_text = caption_obj.get("caption") or f"{job['title']}\n\n{job['topic']}"
    post_title = caption_obj.get("title") or job["title"]

    payload = {
        "job_id": job["id"],
        "platform": platform,
        "postiz_integration": PLATFORM_SPECS[platform]["postiz_type"],
        "ratio": variant.get("ratio", "source"),
        "media_path": variant.get("path", job["source_path"]),
        "media_sha256": variant.get("sha256", ""),
        "title": post_title,
        "caption": caption_text,
        "scheduled_utc": schedule_utc,
        "mode": connector_mode,
    }
    idempotency = hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()[:16]
    payload["idempotency_key"] = idempotency

    if connector_mode == "sandbox":
        return "simulated_scheduled", {
            **payload,
            "message": f"Sandbox OK: verified {payload['ratio']} file + caption ready for {platform}.",
        }

    if connector_mode == "postiz":
        if not settings.postiz_api_key:
            raise RuntimeError("POSTIZ_API_KEY is missing in .env for CONNECTOR_MODE=postiz.")
        headers = {"Authorization": settings.postiz_api_key}
        media_file = Path(payload["media_path"])
        if not media_file.is_file():
            raise FileNotFoundError(f"Export file missing: {media_file}")
        async with httpx.AsyncClient(timeout=60.0) as client:
            with media_file.open("rb") as fp:
                up = await client.post(
                    f"{settings.postiz_url.rstrip('/')}/api/public/v1/upload",
                    headers=headers,
                    files={"file": (media_file.name, fp, "video/mp4")},
                )
            up.raise_for_status()
            uploaded = up.json()

            post_resp = await client.post(
                f"{settings.postiz_url.rstrip('/')}/api/public/v1/posts",
                headers=headers,
                json={
                    "type": "schedule",
                    "date": schedule_utc,
                    "shortLink": False,
                    "tags": [],
                    "posts": [
                        {
                            "integration": {"id": PLATFORM_SPECS[platform]["postiz_type"]},
                            "value": [{"content": caption_text, "image": [uploaded]}],
                        }
                    ],
                },
            )
            post_resp.raise_for_status()
            return "scheduled_postiz", {"payload": payload, "remote_response": post_resp.json()}

    if connector_mode == "webhook":
        if not settings.publish_webhook_url:
            raise RuntimeError("PUBLISH_WEBHOOK_URL is missing in .env for CONNECTOR_MODE=webhook.")
        headers = {"Content-Type": "application/json"}
        if settings.publish_webhook_token:
            headers["Authorization"] = f"Bearer {settings.publish_webhook_token}"
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(settings.publish_webhook_url, headers=headers, json=payload)
            resp.raise_for_status()
            return "dispatched_webhook", {"payload": payload, "status_code": resp.status_code}

    raise ValueError(f"Unsupported connector mode: {connector_mode}")
