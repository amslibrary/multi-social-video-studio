# Multi-Social Video Studio (`amslibrary`)

**One-shot multi-platform video formatting, AI caption/SEO adaptation, approval-gated scheduling, and portable Antigravity skills—ready to download, zip, share with friends, or self-host for free.**

---

## Best Platform Choice (Why This Architecture Wins)

After comparing **Zapier**, **Mixpost**, **Social-Auto-Upload (cookie scraping)**, **Direct Official APIs**, and **Postiz**, the best open-source foundation for **high-volume social video creators** with zero ongoing subscription fees is **Self-Hosted Postiz + Local FFmpeg Multi-Ratio Factory**:

| Requirement | Why **Multi-Social Video Studio + Postiz** Wins |
|---|---|
| **Zero subscription cost** | Open-source (`MIT` app + optional `AGPLv3` self-hosted Postiz Docker stack) — no per-channel SaaS fees |
| **All major video categories** | Covers **YouTube (`16:9` + `9:16` Shorts)**, **Instagram (`9:16` Reels + `1:1` Feed)**, **TikTok (`9:16`)**, **Facebook Pages**, **LinkedIn**, and **X** |
| **Reliable official APIs** | Uses official API integrations via Postiz or webhook/direct REST—no fragile browser-cookie bots that break on CAPTCHAs or UI updates |
| **Instant friend testing** | Ships with **Sandbox Mode** (`CONNECTOR_MODE=sandbox`) + a 1-click **Generate Test Video** button so friends can download, unzip, run `Start_Studio.bat`, and test the entire workflow in 30 seconds without needing Docker or developer API keys |

---

## Quick Start (Download / Unzip & Test with Friends)

### Prerequisites
- **Python 3.10+** (or `uv`)
- **FFmpeg** on PATH (Windows: `winget install Gyan.FFmpeg` | macOS: `brew install ffmpeg` | Linux: `sudo apt install ffmpeg`)

### Run on Windows (1-Click)
1. Download ZIP or `git clone https://github.com/amslibrary/multi-social-video-studio.git`
2. Double-click **`Start_Studio.bat`**
3. Your browser opens **`http://127.0.0.1:8765`** automatically.

### Run on macOS / Linux
```bash
chmod +x start_studio.sh
./start_studio.sh
```

### 60-Second End-to-End Friend Test
1. Click **Generate Demo Test Video** (or upload any `.mp4`).
2. Click **Auto-Export All Ratios** (`16:9` YouTube, `9:16` Reels/Shorts/TikTok, `1:1` LinkedIn/Feed).
3. Enter a topic & click **Generate Platform Captions** (uses local Ollama if installed, or smart built-in templates).
4. Select platforms (`YouTube`, `YouTube Shorts`, `Instagram Reels`, `TikTok`, `Facebook`, `LinkedIn`, `X`), pick a schedule time (or **Post Immediately**), toggle **Approve**, and click **One-Shot Publish / Schedule**.
5. View per-platform receipts in **Publish Logs** (safe **Sandbox Mode** by default—zero accidental public uploads!).

---

## Included Antigravity Skills (`./skills/`)

All reusable agent skills live cleanly inside your **`skills/`** folder and are packaged as a portable Antigravity plugin (`.gemini-plugin/plugin.json`):

| Skill Folder | Purpose |
|---|---|
| `skills/social-publisher` | Master orchestrator: takes 1 video + brief, selects format variants, creates platform captions, enforces approval gate, and calls Postiz/Webhook/Sandbox in one shot |
| `skills/multi-ratio-export` | Converts master MP4 into `16:9` (`1920x1080`), `9:16` (`1080x1920`), and `1:1` (`1080x1080`) using FFmpeg / NVIDIA NVENC (`h264_nvenc` fallback `libx264`) |
| `skills/seo-caption-writer` | Generates platform-specific titles, hooks, hashtags, character-limit checks, and disclosures |
| `skills/subtitles-branding` | Burns complex-shaped SRT/ASS subtitles and overlays transparent channel watermarks cleanly inside safe zones |
| `skills/batch-scheduler` | Manages SQLite queue timing, timezone conversion to UTC, and cron/interval scheduling |

Install all skills into Antigravity on Windows:
```powershell
.\install_skills.ps1
```
Or macOS/Linux:
```bash
./install_skills.sh
```

---

## Upgrading from Sandbox Testing to Live Auto-Posting (Self-Hosted Postiz)

1. Install Docker Desktop.
2. Copy `.env.example` to `.env`, set `CONNECTOR_MODE=postiz`, set `POSTIZ_URL=http://127.0.0.1:4007`, and set `POSTIZ_API_KEY=<your-postiz-api-key>`.
3. Launch Postiz:
   ```bash
   docker compose -f docker/docker-compose.postiz.yml up -d
   ```
4. Connect your YouTube, Instagram, TikTok, Facebook, LinkedIn, and X accounts inside Postiz once—then every one-shot schedule from this studio publishes live across all selected platforms.

---

## Project Structure

```text
multi-social-video-studio/
├── app/                     # FastAPI backend + SQLite queue + FFmpeg & connector engines
├── static/                  # Zero-build dark dashboard UI (served on localhost:8765)
├── skills/                  # Standalone portable Antigravity skills folder
├── .gemini-plugin/          # Antigravity plugin metadata
├── docker/                  # Optional free self-hosted Postiz Docker Compose stack
├── tests/                   # Automated pytest verification suite
├── Start_Studio.bat         # Windows 1-click launcher
├── start_studio.sh          # Linux/macOS 1-click launcher
└── .env.example             # Safe configuration template (defaults to Sandbox mode)
```
