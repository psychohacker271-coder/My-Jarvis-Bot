# MAYA local video engine

## Scope

The first version provides a safe local FFmpeg foundation for a later editor pipeline. It can inspect a video, make a vertical 1080x1920 30fps MP4 copy, and create a cinematic copy with optional user-supplied music and voiceover mixing (`render_cinematic_short`). It is not yet a full timeline editor: captions, multi-clip transitions, animated overlays, voiceover generation, scene selection and YouTube upload are not implemented here.

## Requirements

- Python dependencies from `requirements-local-brain.txt`.
- FFmpeg and ffprobe installed separately and available on PATH.
- The input and output paths must be accessible to the computer running `nexora_local_brain.py`.

Check the binaries:

```powershell
ffmpeg -version
ffprobe -version
```

## Current tools

MAYA receives the following local tools:

- `discover_media_files(query, roots, max_results)`: find media by filename in common user folders (Downloads, Desktop, Videos, Documents and OneDrive), or explicitly named folders elsewhere, including a user-selected data drive. It skips hidden/system folders, limits the scan and reads filenames/metadata only; it does not open chats or media contents.
- `inspect_video(input_path)`: read duration, file size, streams, codecs and dimensions.
- `render_vertical_short(input_path, output_path)`: create a new H.264/AAC MP4 with 1080x1920 dimensions and 30fps.
- `render_cinematic_short(input_path, output_path, ...)`: create a cinematic vertical MP4 with optional user-supplied music and voiceover mixing.

Safety behavior:

- Source video is never modified.
- Output path must be different from the source.
- Existing output files are never overwritten.
- FFmpeg is launched without a shell.
- Boolean values are rejected for numeric bounds (`max_results`, `max_scan`, `music_volume`, `voiceover_volume`).
- In `nexora_local_brain.py`, media scans and renders run via `asyncio.to_thread(...)` so the API stays responsive during long jobs.
- The output is checked with ffprobe after rendering.
- A failed render is not reported as successful.

## Phone/laptop boundary

When the brain runs on a laptop, paths refer to the laptop's filesystem. An Android path such as `/storage/emulated/0/Movies/clip.mp4` is not automatically visible to the laptop. A future authenticated upload/transfer layer is needed before MAYA can edit phone recordings through a laptop-hosted brain. Do not expose the brain port directly to the public internet.

## Test

```powershell
py -m unittest discover -s tests -v
```


## Cinematic render with supplied audio

MAYA also has `render_cinematic_short`. It applies a restrained contrast/saturation/sharpening pass, converts to vertical 1080x1920 at 30fps, and can mix optional user-supplied music and voiceover files.

Example Python call:

```python
from maya_media import render_cinematic_short

result = render_cinematic_short(
    "gameplay.mp4",
    "gameplay_cinematic.mp4",
    music_path="music.mp3",          # optional
    voiceover_path="voiceover.mp3",  # optional
    music_volume=0.18,
    voiceover_volume=1.0,
)
print(result)
```

The music and voiceover are not generated or downloaded by this function; they must already exist as local files. Music loops to cover the source duration, and the final render is capped to the source video's duration. This function does not add captions, transitions between multiple clips, animated overlays or YouTube publishing. Use only audio the user owns or is licensed to use.


## File discovery boundaries

MAYA's first file-discovery adapter searches common folders under the Windows user profile. It can also search a specific folder explicitly named by the user, including a folder on another data drive; it will not scan an entire drive or filesystem root. It does not scan every drive, hidden folders, system directories, browser profiles or private chats. External drives and app-specific private storage need a separate adapter and explicit user selection/authorization. A WhatsApp video can be imported once it is saved to an accessible folder or transferred through an approved connector.
