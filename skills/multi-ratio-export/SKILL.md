---
name: multi-ratio-export
description: >-
  Batch-convert a single master MP4 video into 16:9 YouTube (1920x1080), 9:16 Vertical Reels/Shorts/TikTok (1080x1920), and 1:1 Square Feed (1080x1080) MP4 H.264 files using FFmpeg and NVIDIA NVENC when available.
---

# Multi-Ratio Export (One Master -> 3 Platform Formats)

Generates clean, web-optimized (`+faststart`, `yuv420p`, `30 FPS`, `AAC Stereo`) variants for all social categories from one source video.

## Conversion Rules
- **`16:9` (`1920x1080`)**: Full-bleed scale+crop for YouTube, Facebook Landscape, LinkedIn, and X.
- **`9:16` (`1080x1920`)**: If source is already vertical, scale cleanly; if horizontal, compose over a subtle blurred & darkened background (`blur_bg`) so no subject faces are cropped off—ideal for YouTube Shorts, Instagram Reels, and TikTok.
- **`1:1` (`1080x1080`)**: Smart center-crop or blur pad for Instagram/LinkedIn square feed posts.

## Encoder Priority
1. Auto-detect `h264_nvenc` (`-preset p4 -cq 20`) for fast RTX GPU encoding.
2. Fall back automatically to `libx264` (`-preset medium -crf 20`) on machines without NVIDIA GPUs (so friends on any laptop can run it).

## Verify Exports
Inspect dimensions, codec, FPS, and duration with `ffprobe`:
```powershell
ffprobe -v error -show_entries stream=codec_name,codec_type,width,height,r_frame_rate -show_entries format=duration -of default=noprint_wrappers=1 export.mp4
```
