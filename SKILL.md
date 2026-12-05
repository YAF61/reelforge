---
name: reelforge
description: Use ReelForge to turn a local interview or podcast MP4/MOV into Turkish Q&A short-video suggestions, preview vertical framing, and render selected captioned shorts only after explicit approval. Works with Codex, Claude Code and Antigravity.
---

# ReelForge

Locate the directory containing this `SKILL.md` and use its `reelforge.py` with a Python environment that has `requirements-speaker.txt` installed. Ensure FFmpeg is available, inspect FFprobe metadata, and run `analyze VIDEO --work WORKDIR` (optionally `--subtitles FILE`). Read `transcript.txt`, `analysis.json`, `diarization.json` when present, and candidate boundaries. Show numbered candidates with question, start/end, duration, heuristic score, and assessment. Explain that voice clustering, face association, and Q&A boundaries are estimates requiring review.

Wait for the user's chosen numbers and explicit approval before rendering a real interview. Synthetic development tests may use test approval. After selection, run `render VIDEO --work WORKDIR --select NUMBERS --plan-only` to prepare `clips.json` without rendering. Inspect and, if needed, edit the `frame_plan` crop rows. Once the user has approved final rendering, run `render VIDEO --work WORKDIR --select NUMBERS --approve --frame-plan WORKDIR/clips.json --out OUTDIR`. Inspect manifest, FFprobe JSON, contact sheet, and sample frames. Report file paths and limitations. Preserve source footage. Do not use paid transcription routes or posting services. For the user's restrained style, keep captions at 60 px or lower unless they request otherwise.
