"""Safe local FFmpeg helpers for MAYA's first video-editing workflow.

Only explicitly supplied local files are touched. Commands use argument arrays (never a shell),
outputs are never overwritten, and a render is reported successful only after ffprobe verifies it.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any


def _binary(name: str) -> str:
    found = shutil.which(name)
    if not found:
        raise RuntimeError(f"{name} was not found on PATH. Install FFmpeg and reopen the terminal.")
    return found


def inspect_video(input_path: str) -> dict[str, Any]:
    source = Path(input_path).expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(f"Video file does not exist: {source}")
    ffprobe = _binary("ffprobe")
    result = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries",
         "format=duration,size:stream=codec_type,codec_name,width,height",
         "-of", "json", str(source)],
        capture_output=True, text=True, timeout=30, check=True,
    )
    data = json.loads(result.stdout or "{}")
    fmt = data.get("format", {})
    return {
        "input": str(source),
        "duration_seconds": float(fmt.get("duration", 0)),
        "size_bytes": int(fmt.get("size", 0)),
        "streams": data.get("streams", []),
    }


def render_vertical_short(input_path: str, output_path: str) -> dict[str, Any]:
    """Create a 1080x1920 H.264/AAC vertical copy; preserve the source file."""
    source = Path(input_path).expanduser().resolve()
    target = Path(output_path).expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(f"Input video does not exist: {source}")
    if source == target:
        raise ValueError("Output path must be different from the input path.")
    if target.suffix.lower() != ".mp4":
        raise ValueError("Output filename must end in .mp4.")
    if not target.parent.is_dir():
        raise FileNotFoundError(f"Output folder does not exist: {target.parent}")
    if target.exists():
        raise FileExistsError(f"Output already exists; choose a new filename: {target}")

    ffmpeg = _binary("ffmpeg")
    command = [
        ffmpeg, "-hide_banner", "-nostdin", "-n", "-i", str(source),
        "-map", "0:v:0", "-map", "0:a?",
        "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=30",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", str(target),
    ]
    completed = subprocess.run(command, capture_output=True, text=True, timeout=1800)
    if completed.returncode != 0:
        target.unlink(missing_ok=True)
        raise RuntimeError("FFmpeg render failed: " + (completed.stderr or "unknown error")[-1200:])
    if not target.is_file() or target.stat().st_size <= 0:
        target.unlink(missing_ok=True)
        raise RuntimeError("FFmpeg finished without creating a valid output file.")

    verified = inspect_video(str(target))
    video_streams = [s for s in verified["streams"] if s.get("codec_type") == "video"]
    if not video_streams or video_streams[0].get("width") != 1080 or video_streams[0].get("height") != 1920:
        target.unlink(missing_ok=True)
        raise RuntimeError("Rendered file failed the 1080x1920 verification check.")
    return {
        "success": True,
        "output": str(target),
        "duration_seconds": verified["duration_seconds"],
        "size_bytes": verified["size_bytes"],
        "resolution": "1080x1920",
        "fps": 30,
        "video_codec": video_streams[0].get("codec_name"),
    }
