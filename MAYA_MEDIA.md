# MAYA local video engine

## Scope

The first version provides a safe local FFmpeg foundation for a later editor pipeline. It can inspect a video and make a vertical 1080x1920, 30fps MP4 copy. It is not yet a cinematic editor: captions, transitions, effects, music mixing, voiceover generation, scene selection and YouTube upload are not implemented here.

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

MAYA receives two local tools:

- `inspect_video(input_path)`: read duration, file size, streams, codecs and dimensions.
- `render_vertical_short(input_path, output_path)`: create a new H.264/AAC MP4 with 1080x1920 dimensions and 30fps.

Safety behavior:

- Source video is never modified.
- Output path must be different from the source.
- Existing output files are never overwritten.
- FFmpeg is launched without a shell.
- The output is checked with ffprobe after rendering.
- A failed render is not reported as successful.

## Phone/laptop boundary

When the brain runs on a laptop, paths refer to the laptop's filesystem. An Android path such as `/storage/emulated/0/Movies/clip.mp4` is not automatically visible to the laptop. A future authenticated upload/transfer layer is needed before MAYA can edit phone recordings through a laptop-hosted brain. Do not expose the brain port directly to the public internet.

## Test

```powershell
py -m unittest discover -s tests -v
```
