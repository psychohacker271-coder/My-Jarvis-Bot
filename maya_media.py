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


def render_cinematic_short(
    input_path: str,
    output_path: str,
    *,
    music_path: str | None = None,
    voiceover_path: str | None = None,
    music_volume: float = 0.18,
    voiceover_volume: float = 1.0,
) -> dict[str, Any]:
    """Render a vertical cinematic copy with optional background music/voiceover.

    Audio files are supplied explicitly by the caller. The source is preserved, output
    is never overwritten, and the result is verified with ffprobe.
    """
    import math

    for label, volume in (("music_volume", music_volume), ("voiceover_volume", voiceover_volume)):
        if (
            isinstance(volume, bool)
            or not isinstance(volume, (int, float))
            or not math.isfinite(volume)
            or not 0 <= volume <= 2
        ):
            raise ValueError(f"{label} must be between 0 and 2.")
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

    source_info = inspect_video(str(source))
    duration = source_info["duration_seconds"]
    if duration <= 0:
        raise ValueError("Input video has no valid duration.")
    streams = source_info.get("streams", [])
    if not any(s.get("codec_type") == "video" for s in streams):
        raise ValueError("Input file has no video stream.")
    source_has_audio = any(s.get("codec_type") == "audio" for s in streams)

    optional_audio: list[tuple[str, Path, float]] = []
    if music_path:
        music = Path(music_path).expanduser().resolve()
        if not music.is_file():
            raise FileNotFoundError(f"Music file does not exist: {music}")
        optional_audio.append(("music", music, float(music_volume)))
    if voiceover_path:
        voice = Path(voiceover_path).expanduser().resolve()
        if not voice.is_file():
            raise FileNotFoundError(f"Voiceover file does not exist: {voice}")
        optional_audio.append(("voiceover", voice, float(voiceover_volume)))

    ffmpeg = _binary("ffmpeg")
    command = [ffmpeg, "-hide_banner", "-nostdin", "-n", "-i", str(source)]
    input_indices: list[tuple[str, int, float]] = []
    for label, audio_path, volume in optional_audio:
        if label == "music":
            command.extend(["-stream_loop", "-1"])
        command.extend(["-i", str(audio_path)])
        input_indices.append((label, len(input_indices) + 1, volume))

    video_filter = (
        "scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,setsar=1,fps=30,"
        "eq=contrast=1.06:saturation=1.12:brightness=0.01,"
        "unsharp=5:5:0.45:3:3:0.0"
    )
    command.extend(["-map", "0:v:0", "-vf", video_filter])
    audio_labels: list[str] = []
    filter_parts: list[str] = []
    if source_has_audio:
        filter_parts.append("[0:a:0]volume=1.0[src]")
        audio_labels.append("[src]")
    for label, index, volume in input_indices:
        tag = "music" if label == "music" else "voice"
        filter_parts.append(f"[{index}:a:0]volume={volume:.3f}[{tag}]")
        audio_labels.append(f"[{tag}]")

    if audio_labels:
        if len(audio_labels) == 1:
            filter_parts.append(f"{audio_labels[0]}anull[aout]")
        else:
            joined = "".join(audio_labels)
            filter_parts.append(
                f"{joined}amix=inputs={len(audio_labels)}:duration=longest:"
                "dropout_transition=2:normalize=0[aout]"
            )
        command.extend(["-filter_complex", ";".join(filter_parts), "-map", "[aout]", "-c:a", "aac", "-b:a", "192k"])
    else:
        command.append("-an")

    command.extend([
        "-t", f"{duration:.3f}", "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(target),
    ])
    completed = subprocess.run(command, capture_output=True, text=True, timeout=2400)
    if completed.returncode != 0:
        target.unlink(missing_ok=True)
        raise RuntimeError("Cinematic render failed: " + (completed.stderr or "unknown error")[-1500:])
    if not target.is_file() or target.stat().st_size <= 0:
        target.unlink(missing_ok=True)
        raise RuntimeError("FFmpeg finished without creating a valid output file.")

    verified = inspect_video(str(target))
    video_streams = [s for s in verified["streams"] if s.get("codec_type") == "video"]
    if not video_streams or video_streams[0].get("width") != 1080 or video_streams[0].get("height") != 1920:
        target.unlink(missing_ok=True)
        raise RuntimeError("Cinematic output failed the 1080x1920 verification check.")
    return {
        "success": True,
        "output": str(target),
        "duration_seconds": verified["duration_seconds"],
        "size_bytes": verified["size_bytes"],
        "resolution": "1080x1920",
        "fps": 30,
        "video_codec": video_streams[0].get("codec_name"),
        "music_added": bool(music_path),
        "voiceover_added": bool(voiceover_path),
    }


MEDIA_EXTENSIONS = {
    ".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v", ".3gp",
    ".mp3", ".m4a", ".aac", ".wav", ".flac", ".ogg",
}


def discover_media_files(
    query: str = "",
    roots: list[str] | None = None,
    max_results: int = 30,
    max_scan: int = 5000,
) -> dict[str, Any]:
    """Find media files in selected user folders without scanning the whole computer.

    By default, searches common folders inside the current user's home directory.
    Explicitly named roots may be elsewhere (for example, a user-selected data drive),
    but a drive/filesystem root itself is never accepted. Hidden/system folders and
    symlinked directories are skipped. This is discovery only; it opens no file contents.
    """
    import os
    import time

    home = Path.home().resolve()
    default_names = ("Downloads", "Desktop", "Videos", "Documents", "OneDrive")
    requested_roots = roots if roots else [str(home / name) for name in default_names]
    if not isinstance(requested_roots, list) or len(requested_roots) > 12:
        raise ValueError("Provide at most 12 search folders.")
    safe_roots: list[Path] = []
    for raw in requested_roots:
        if not isinstance(raw, str) or not raw.strip():
            continue
        candidate = Path(raw).expanduser().resolve()
        if candidate == Path(candidate.anchor):
            raise PermissionError("A whole drive or filesystem root cannot be scanned. Name a specific folder.")
        if not candidate.is_dir():
            continue
        if candidate not in safe_roots:
            safe_roots.append(candidate)

    if not isinstance(query, str) or len(query) > 160:
        raise ValueError("Search text must be 160 characters or fewer.")
    if isinstance(max_results, bool) or not isinstance(max_results, int) or not 1 <= max_results <= 100:
        raise ValueError("max_results must be between 1 and 100.")
    if isinstance(max_scan, bool) or not isinstance(max_scan, int) or not 1 <= max_scan <= 20000:
        raise ValueError("max_scan must be between 1 and 20000.")

    terms = [part.casefold() for part in query.split() if part.strip()]
    matches: list[dict[str, Any]] = []
    scanned = 0
    skipped_errors = 0
    for root in safe_roots:
        for current, dirs, files in os.walk(root, followlinks=False):
            dirs[:] = [name for name in dirs if not name.startswith(".") and name.casefold() not in {
                "$recycle.bin", "system volume information", "windows", "program files",
                "appdata", "node_modules", ".git", "__pycache__",
            }]
            for filename in files:
                scanned += 1
                if scanned > max_scan:
                    break
                path = Path(current) / filename
                if path.suffix.casefold() not in MEDIA_EXTENSIONS or filename.startswith("."):
                    continue
                stem = path.stem.casefold()
                if terms and not all(term in stem for term in terms):
                    continue
                try:
                    stat = path.stat()
                    if not path.is_file():
                        continue
                    matches.append({
                        "path": str(path.resolve()),
                        "name": filename,
                        "extension": path.suffix.lower(),
                        "size_bytes": stat.st_size,
                        "modified_time": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(stat.st_mtime)),
                        "modified_timestamp": stat.st_mtime,
                    })
                except OSError:
                    skipped_errors += 1
            if scanned > max_scan:
                break
        if scanned > max_scan:
            break

    matches.sort(key=lambda item: item["modified_timestamp"], reverse=True)
    for item in matches:
        item.pop("modified_timestamp", None)
    return {
        "files": matches[:max_results],
        "count": min(len(matches), max_results),
        "scanned_files": min(scanned, max_scan),
        "scan_limit_reached": scanned > max_scan,
        "skipped_errors": skipped_errors,
        "searched_roots": [str(root) for root in safe_roots],
        "note": "Only media filenames and metadata were inspected; file contents and private chats were not opened.",
    }
