---
name: subtitles-branding
description: >-
  Burn complex-shaped SRT/ASS subtitles (supporting English, Tamil, and bilingual Unicode) and overlay transparent channel logo watermarks inside platform-safe margins.
---

# Subtitles & Channel Branding

Ensures captions and brand watermarks stay crisp and never collide with TikTok, Reels, or Shorts player UI buttons.

## Safe-Margin Guidelines
- **`9:16` Vertical (`1080x1920`)**: Keep subtitles above `y=76%` (`MarginV >= 320px`) to stay clear of bottom captions/buttons, and keep channel logo inside `x=54..850, y=90..220`.
- **`16:9` Landscape (`1920x1080`)**: Bottom `MarginV=52px` with soft lower shadow scrim; logo top-left (`x=40:y=32`) or top-right.

## FFmpeg Pattern (Complex Scripts Included)
Always pass `:shaping=complex` and explicit `fontsdir` when rendering Indic/Tamil/Arabic `.ass` scripts:
```powershell
ffmpeg -y -i input.mp4 -vf "ass='subtitles.ass':fontsdir='fonts':shaping=complex" -c:v libx264 -pix_fmt yuv420p -c:a copy output_subbed.mp4
```
