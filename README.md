# ReelForge

[![Tests on Linux, macOS and Windows](https://github.com/YAF61/reelforge/actions/workflows/test.yml/badge.svg)](https://github.com/YAF61/reelforge/actions/workflows/test.yml)

**Turn conversations into captivating short-form videos.**

ReelForge is a local, open-source Agent Skill and AI-assisted video editing tool for Codex, Claude Code and Google Antigravity. It turns interview and podcast footage into vertical shorts: transcribes speech, proposes question-and-answer clips, prepares a conservative speaker-aware crop, and renders only the clips you select and approve. Turkish interviews are the default; other languages can be selected.

[Türkçe README](README.tr.md) · [Agent Skill](SKILL.md) · [Changelog](CHANGELOG.md)

## Try it with an existing transcript

If you already have an MP4/MOV and matching SRT/VTT subtitles, you can try the core workflow without downloading a speech model. Install FFmpeg and Python 3.11, then run from this repository:

```sh
python -m pip install "pillow>=10,<14"
python reelforge.py analyze interview.mp4 --subtitles interview.srt --no-diarization --work work/interview
python reelforge.py render interview.mp4 --work work/interview --select 1 --plan-only
```

Read `work/interview/analysis.json` and inspect the preview in `work/interview/previews/`. Replace `1` with a proposed clip number. If the transcript or crop needs correction, make it before the final render. After explicitly approving the selected clip, run:

```sh
python reelforge.py render interview.mp4 --work work/interview --select 1 --approve --frame-plan work/interview/clips.json --out shorts/interview
```

This route skips transcription and voice clustering. Face framing is optional; install `opencv-python-headless` to enable it. For video without subtitles, use the full installation below.

## Features

- MP4 and MOV input, including rotated portrait MOV and 4K/60 FPS sources.
- Offline word timestamps with faster-whisper, or import an existing SRT/VTT.
- Numbered Q&A or standalone passage suggestions with answer excerpts and explainable heuristic scores.
- Offline voice clustering, face and mouth-motion framing, and a safe full-frame fallback when association is uncertain.
- Editable crop plan and preview frames before final rendering.
- Compact word-highlight captions (60 px default, adjustable 36–84 px), custom font, accent, outline, position and optional SRT/ASS sidecars.
- Silence trimming, audio normalization, optional user-supplied logo, and separate verified H.264/AAC MP4s at 1080×1920, 30 or 60 FPS, SDR Rec.709.

No paid API, subscription, account or posting service is needed. ReelForge never adds music, stock footage, artificial speech or a watermark by default.

## Install

Install Python 3.11 and FFmpeg (`brew install ffmpeg` on macOS, `winget install ffmpeg` on Windows), then from this repository:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-speaker.txt
.venv/bin/python scripts/install_skill.py
```

On Windows, use `py -3.11 -m venv .venv` and `.venv\Scripts\python` in the next two commands. The installer adds the same `SKILL.md` bundle to the personal skill directories for Codex (`~/.agents/skills/reelforge`), Claude Code (`~/.claude/skills/reelforge`) and Antigravity (`~/.gemini/config/skills/reelforge`). Use `--agent codex`, `--agent claude` or `--agent antigravity` to install for just one. Restart an existing agent session if it has not refreshed. The scripts also run directly from the checkout without an agent.

You can paste this into any agent with terminal access after sharing the repository URL:

> Install `https://github.com/YAF61/reelforge` as a local Agent Skill for your environment. Set up Python 3.11, FFmpeg and `requirements-speaker.txt`; run `scripts/install_skill.py --agent` with your agent name (`codex`, `claude` or `antigravity`). Read `SKILL.md`, run `reelforge_core/scripts/check_setup.py`, and show me the installed path. If your agent does not discover Agent Skills, read `SKILL.md` from the checkout and run `reelforge.py` directly. Do not render my footage until I select clips and explicitly approve.

## Use

```sh
.venv/bin/python reelforge.py analyze interview.mp4 --work work/interview
.venv/bin/python reelforge.py render interview.mp4 --work work/interview --select 1,2 --plan-only
.venv/bin/python reelforge.py render interview.mp4 --work work/interview --select 1,2 --approve --frame-plan work/interview/clips.json --out shorts/interview --sidecars
```

In your agent, ask: **“Use ReelForge to analyze this interview and show numbered clip suggestions. Wait for my selection and approval before rendering.”** Review the transcript, time boundaries and preview frames. `--plan-only` creates `work/interview/clips.json` and `work/interview/previews/` without rendering. Edit its `frame_plan` crop positions (`focus_x` from 0 to 1; `kind` is `crop` or `fit`) if needed. Final rendering requires your explicit selection and `--approve`.

Use `--caption-size 48` for smaller text, `--font path/to/font.ttf` for a local font, `--logo path/to/logo.png` for your own mark, or `--config config.example.json` for style settings. `--language auto` enables language detection. `--device mps` is available for experimental Apple Metal transcription; automatic selection uses CUDA when available and otherwise CPU.

Outputs include one `clip-NN.mp4` per choice, cover images, a contact sheet, `manifest.json`, and per-clip FFprobe metadata. Optional `--sidecars` adds SRT and ASS files. Source footage is not modified.

## Limits and verification

Q&A boundaries, scores, speaker IDs and face association are estimates. Check them before publishing a short. SRT-imported word times are evenly estimated; local ASR provides word timestamps. HDR sources need FFmpeg with `zscale`; otherwise ReelForge stops safely. Tagged BT.601 SDR is converted to Rec.709, while sources without color metadata are assumed to be Rec.709. Professional crop quality on arbitrary footage and hour-long performance remain to be validated.

Run `.venv/bin/python -m unittest discover -s tests -q` for the local suite. The GitHub Actions workflow covers macOS, Windows and Linux with synthetic media; platform results are reported by the workflow after publication.

## License and credits

ReelForge is MIT licensed. Its transcription and rendering engine adapts code from the MIT-licensed [video-to-shorts-skill](https://github.com/social-media-skills/video-to-shorts-skill) by Frank Heijdenrijk; the copyright notice remains in [LICENSE](LICENSE). Bundled Poppins fonts retain the SIL Open Font License. See [THIRD_PARTY.md](THIRD_PARTY.md) for provenance and dependency licenses. User videos, model weights, secrets and generated outputs are excluded from Git.
