"""FFmpeg/NVENC video inspection, demo sample synthesis, and 16:9 / 9:16 / 1:1 batch exporter."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

RATIO_DIMS: dict[str, tuple[int, int]] = {
    "16:9": (1920, 1080),
    "9:16": (1080, 1920),
    "1:1": (1080, 1080),
}


def check_ffmpeg_health() -> dict[str, Any]:
    ffmpeg_path = shutil.which("ffmpeg")
    ffprobe_path = shutil.which("ffprobe")
    nvenc = False
    if ffmpeg_path:
        try:
            enc = subprocess.check_output(
                [ffmpeg_path, "-hide_banner", "-encoders"],
                text=True,
                stderr=subprocess.DEVNULL,
            )
            nvenc = "h264_nvenc" in enc
        except Exception:
            nvenc = False
    return {
        "ffmpeg_installed": bool(ffmpeg_path),
        "ffprobe_installed": bool(ffprobe_path),
        "nvenc_available": nvenc,
        "encoder": "h264_nvenc" if nvenc else "libx264",
    }


def _vcodec_args(use_nvenc: bool) -> list[str]:
    if use_nvenc:
        return ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "21", "-pix_fmt", "yuv420p", "-r", "30"]
    return ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30"]


def probe_video(path: Path) -> dict[str, Any]:
    ffprobe_bin = shutil.which("ffprobe")
    if not ffprobe_bin:
        raise RuntimeError("ffprobe is not installed or not on PATH.")
    raw = subprocess.check_output(
        [
            ffprobe_bin,
            "-v",
            "quiet",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(path),
        ],
        text=True,
    )
    info = json.loads(raw)
    v_stream = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), {})
    a_stream = next((s for s in info.get("streams", []) if s.get("codec_type") == "audio"), None)
    return {
        "width": int(v_stream.get("width") or 0),
        "height": int(v_stream.get("height") or 0),
        "fps": v_stream.get("r_frame_rate", "0/1"),
        "video_codec": v_stream.get("codec_name", ""),
        "audio_codec": a_stream.get("codec_name", "") if a_stream else "none",
        "duration_sec": round(float(info.get("format", {}).get("duration") or 0.0), 2),
        "size_bytes": path.stat().st_size,
    }


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate_demo_video(out_path: Path, duration_sec: int = 4) -> dict[str, Any]:
    """Synthesize a clean 1280x720 30fps MP4 with stereo tone so friends can test without uploading."""
    health = check_ffmpeg_health()
    if not health["ffmpeg_installed"]:
        raise RuntimeError("FFmpeg is required to generate a demo video. Install FFmpeg and restart.")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-f",
        "lavfi",
        "-i",
        f"testsrc2=size=1280x720:rate=30:duration={duration_sec}",
        "-f",
        "lavfi",
        "-i",
        f"sine=frequency=440:sample_rate=44100:duration={duration_sec}",
        "-vf",
        "format=yuv420p",
        *_vcodec_args(health["nvenc_available"]),
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-movflags",
        "+faststart",
        str(out_path),
    ]
    subprocess.run(cmd, check=True)
    return probe_video(out_path)


def export_ratio_variant(
    src_path: Path,
    out_path: Path,
    ratio: str,
    fit: str = "auto",
) -> dict[str, Any]:
    """Convert source video to target social ratio (16:9, 9:16, 1:1) and verify with ffprobe."""
    if ratio not in RATIO_DIMS:
        raise ValueError(f"Unsupported ratio '{ratio}'. Choose from {list(RATIO_DIMS)}.")
    health = check_ffmpeg_health()
    if not health["ffmpeg_installed"]:
        raise RuntimeError("FFmpeg not found on PATH.")

    meta = probe_video(src_path)
    has_audio = meta["audio_codec"] != "none"
    w, h = RATIO_DIMS[ratio]
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Smart auto mode uses blur_bg when placing landscape into 9:16/1:1 so faces/content stay intact
    src_landscape = meta["width"] >= meta["height"]
    mode = fit
    if fit == "auto":
        mode = "blur_bg" if (ratio in ("9:16", "1:1") and src_landscape) else "crop"

    audio_map = ["-map", "0:a", "-c:a", "aac", "-b:a", "192k"] if has_audio else ["-an"]

    if mode == "crop":
        vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps=30,setsar=1,format=yuv420p"
        cmd = [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(src_path),
            "-vf",
            vf,
            "-map",
            "0:v",
            *audio_map,
            *_vcodec_args(health["nvenc_available"]),
            "-movflags",
            "+faststart",
            str(out_path),
        ]
    else:
        fc = (
            f"[0:v]split=2[bg][fg];"
            f"[bg]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},boxblur=22:6,eq=brightness=-0.14[bgb];"
            f"[fg]scale={w}:{h}:force_original_aspect_ratio=decrease[fgs];"
            f"[bgb][fgs]overlay=(W-w)/2:(H-h)/2,fps=30,setsar=1,format=yuv420p[vout]"
        )
        cmd = [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(src_path),
            "-filter_complex",
            fc,
            "-map",
            "[vout]",
            *audio_map,
            *_vcodec_args(health["nvenc_available"]),
            "-movflags",
            "+faststart",
            str(out_path),
        ]

    subprocess.run(cmd, check=True)
    exported_meta = probe_video(out_path)
    exported_meta["ratio"] = ratio
    exported_meta["path"] = str(out_path)
    exported_meta["sha256"] = file_sha256(out_path)
    exported_meta["encoder"] = health["encoder"]
    return exported_meta


def batch_export_all(src_path: Path, export_dir: Path, ratios: list[str] | None = None) -> dict[str, dict[str, Any]]:
    targets = ratios or ["16:9", "9:16", "1:1"]
    results: dict[str, dict[str, Any]] = {}
    for ratio in targets:
        slug = ratio.replace(":", "x")
        out_mp4 = export_dir / f"video_{slug}.mp4"
        results[ratio] = export_ratio_variant(src_path, out_mp4, ratio)
    return results
