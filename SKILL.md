---
name: reelforge
description: Analyze a local interview MP4/MOV, propose Turkish Q&A clips, and render only user-selected vertical captioned shorts after explicit approval.
---

# ReelForge

Use this repository's `reelforge.py` and local environment. Locate the source, inspect FFprobe metadata, and run `analyze VIDEO --work WORKDIR` (optionally `--subtitles FILE`). Read `transcript.txt`, `analysis.json`, `diarization.json` when present, and candidate boundaries. Show numbered candidates with question, start/end, duration, heuristic score, and assessment. Explain that voice clustering, face association, and Q&A boundaries are estimates requiring review.

Wait for the user's chosen numbers and explicit approval before rendering a real interview. Synthetic development tests may use test approval. After selection, run `render VIDEO --work WORKDIR --select NUMBERS --plan-only` to prepare `clips.json` without rendering. Inspect and, if needed, edit the `frame_plan` crop rows. Once the user has approved final rendering, run `render VIDEO --work WORKDIR --select NUMBERS --approve --frame-plan WORKDIR/clips.json --out OUTDIR`. Inspect manifest, FFprobe JSON, contact sheet, and sample frames. Report file paths and limitations. Preserve source footage. Do not use paid transcription routes or posting services. For the user's restrained style, keep captions at 60 px or lower unless they request otherwise.
