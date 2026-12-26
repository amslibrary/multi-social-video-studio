---
name: social-publisher
description: >-
  Publish and schedule one video across multiple social platforms (YouTube, YouTube Shorts, Instagram Reels, TikTok, Facebook Pages, LinkedIn, and X) in one shot through self-hosted Postiz, webhook aggregators, or Sandbox test mode.
---

# Social Publisher (One-Shot Multi-Platform Video Distribution)

Takes a single finished video plus topic metadata, automatically pairs each channel with its matching exported aspect ratio (`16:9`, `9:16`, `1:1`), validates platform copy limits, enforces manual approval, and publishes or schedules across all selected channels in one call.

## Supported Categories & Recommended Aspects
| Category | Platform Key | Export Aspect | Max Safe Duration / Notes |
| :--- | :--- | :--- | :--- |
| **YouTube Long** | `youtube` | `16:9` (`1920x1080`) | Full SEO title, description, tags, affiliate disclosure |
| **YouTube Shorts** | `youtube_shorts` | `9:16` (`1080x1920`) | Up to 60s–180s vertical clip; `#Shorts` tag |
| **Instagram Reels** | `instagram_reels` | `9:16` (`1080x1920`) | Up to 90s for best reach; clean lower third safe margin |
| **Instagram / LinkedIn Square** | `linkedin` | `1:1` or `16:9` | Professional value hook + 3–5 focused hashtags |
| **TikTok** | `tiktok` | `9:16` (`1080x1920`) | Punchy first-line hook + concise tags |
| **Facebook Pages / Reels** | `facebook` | `9:16` or `16:9` | Community caption + clickable link allowed |
| **X (Twitter)** | `x` | `16:9` or `1:1` | Strict 280-character post limit |

## Workflow
1. **Export variants first** using `multi-ratio-export` so every selected channel receives its native ratio.
2. **Generate platform copy** using `seo-caption-writer`.
3. **Require approval (`approved=true`)**: never live-publish unapproved jobs.
4. **Execute one-shot dispatch** via the Multi-Social Video Studio API (`POST http://127.0.0.1:8765/api/jobs/{job_id}/publish`) or CLI:
   - `CONNECTOR_MODE=sandbox`: generates verified JSON payloads + SHA-256 receipts with zero external posts (safe for friend testing).
   - `CONNECTOR_MODE=postiz`: dispatches to your self-hosted Postiz API (`POST /api/public/v1/posts`) for free multi-platform scheduling.
   - `CONNECTOR_MODE=webhook`: posts the approved bundle to your custom aggregator or automation webhook.
