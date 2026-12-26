"""Per-category social caption and SEO generator with optional local Ollama support."""

from __future__ import annotations

import json
import re
from typing import Any

import httpx

from ..config import PLATFORM_SPECS, settings


def _clean_tags(topic: str, extra: list[str]) -> list[str]:
    words = [re.sub(r"[^A-Za-z0-9]", "", w) for w in topic.split()]
    tags = [f"#{w.lower()}" for w in words if len(w) >= 3][:4]
    for item in extra:
        if item not in tags:
            tags.append(item)
    return tags


def template_captions(title: str, topic: str, platforms: list[str], cta: str = "") -> dict[str, dict[str, Any]]:
    """Deterministic zero-dependency SEO caption generator tuned per platform category."""
    call_to_action = cta.strip() or "Save this post and follow for more updates."
    out: dict[str, dict[str, Any]] = {}

    for plat in platforms:
        spec = PLATFORM_SPECS.get(plat)
        if not spec:
            continue
        if plat == "youtube":
            tags = _clean_tags(topic, ["#tutorial", "#aivideo", "#creator"])
            caption = (
                f"{title}\n\n"
                f"In this video: {topic}\n\n"
                f"{call_to_action}\n\n"
                + " ".join(tags)
            )
            p_title = title[:100]
        elif plat == "youtube_shorts":
            tags = _clean_tags(topic, ["#Shorts", "#shortvideo"])
            caption = f"{title}\n\n{topic}\n{call_to_action}\n\n" + " ".join(tags[:5])
            p_title = f"{title[:88]} #Shorts"
        elif plat in ("instagram_reels", "tiktok"):
            tags = _clean_tags(topic, ["#reels", "#viral", "#learntoday"])
            caption = f"{title}\n\n{topic}\n\n{call_to_action}\n.\n" + " ".join(tags[:5])
            p_title = ""
        elif plat == "linkedin":
            tags = _clean_tags(topic, ["#productivity", "#automation", "#learning"])
            caption = (
                f"{title}\n\n"
                f"Key takeaway: {topic}\n\n"
                f"{call_to_action}\n\n"
                + " ".join(tags[:4])
            )
            p_title = ""
        elif plat == "facebook":
            tags = _clean_tags(topic, ["#video", "#community"])
            caption = f"{title}\n\n{topic}\n\n{call_to_action}\n\n" + " ".join(tags[:4])
            p_title = title[:80]
        else:  # X / Twitter 280 char limit
            tags = _clean_tags(topic, ["#video"])
            raw = f"{title} — {topic} {' '.join(tags[:2])}"
            caption = raw[:277] + "..." if len(raw) > 280 else raw
            p_title = ""

        limit = spec["max_chars"]
        if len(caption) > limit:
            caption = caption[: limit - 3] + "..."

        out[plat] = {
            "platform": plat,
            "label": spec["label"],
            "recommended_ratio": spec["default_ratio"],
            "title": p_title,
            "caption": caption,
            "char_count": len(caption),
            "char_limit": limit,
        }
    return out


async def generate_captions(
    title: str,
    topic: str,
    platforms: list[str],
    cta: str = "",
    use_ollama: bool = True,
) -> tuple[dict[str, dict[str, Any]], str]:
    """Generate tailored copy using local Ollama when available, with clean template fallback."""
    base = template_captions(title, topic, platforms, cta)
    if not use_ollama:
        return base, "template"

    prompt = (
        "Generate concise platform-specific social video captions as JSON.\n"
        f"Title: {title}\nTopic: {topic}\nCTA: {cta}\nPlatforms: {platforms}\n"
        "Return ONLY JSON mapping each platform key to {\"title\": string, \"caption\": string}. "
        "Keep x <= 260 chars, youtube_shorts includes #Shorts, linkedin professional."
    )
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                f"{settings.ollama_url.rstrip('/')}/api/generate",
                json={
                    "model": settings.ollama_model,
                    "prompt": prompt,
                    "stream": False,
                    "think": False,
                    "format": "json",
                    "options": {"temperature": 0.4, "num_predict": 700},
                },
            )
            resp.raise_for_status()
            body = resp.json()
            parsed = json.loads((body.get("response") or "{}").strip())
            if isinstance(parsed, dict) and parsed:
                for plat, entry in base.items():
                    ai_item = parsed.get(plat)
                    if isinstance(ai_item, dict) and ai_item.get("caption"):
                        cap = str(ai_item["caption"]).strip()
                        lim = entry["char_limit"]
                        entry["caption"] = cap[: lim - 3] + "..." if len(cap) > lim else cap
                        entry["char_count"] = len(entry["caption"])
                        if ai_item.get("title") and PLATFORM_SPECS[plat]["title_limit"] > 0:
                            entry["title"] = str(ai_item["title"])[: PLATFORM_SPECS[plat]["title_limit"]]
                return base, f"ollama:{settings.ollama_model}"
    except Exception:
        pass
    return base, "template"
