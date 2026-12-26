---
name: seo-caption-writer
description: >-
  Generate platform-tailored titles, hooks, descriptions, hashtags, and length-checked copy across YouTube, Shorts, Instagram Reels, TikTok, Facebook, LinkedIn, and X using local Ollama or deterministic templates.
---

# SEO Caption Writer (Multi-Category Copy & Hashtags)

Prevents copy-pasting identical text across platforms that punish long URLs or mismatched hashtag styles.

## Per-Category Rules
- **YouTube (`youtube`)**: Keyword-rich title (<= 70 chars), structured description with timestamps/CTA, up to 15 searchable tags.
- **YouTube Shorts / Instagram Reels / TikTok (`youtube_shorts`, `instagram_reels`, `tiktok`)**: Hook in first 80 characters, clean mobile line breaks, 3–5 targeted niche hashtags (`#Shorts` on Shorts).
- **LinkedIn (`linkedin`)**: Insight-first storytelling opening, crisp bullet takeaways, 3–5 professional tags, no spammy hashtags.
- **Facebook (`facebook`)**: Conversational engagement question + shareable link allowed.
- **X (`x`)**: Strict <= 280 character limit including hashtags.

## Local AI & Zero-Setup Fallback
- Calls local Ollama (`OLLAMA_URL`, default `http://127.0.0.1:11434`, model `qwen3:4b`) when running.
- Automatically uses structured rule-based multi-platform templates when Ollama is unavailable so friends can test without extra installs.
