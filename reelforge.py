#!/usr/bin/env python3
"""Local ReelForge analysis and approval-gated rendering."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
BASE = ROOT / "reelforge_core/scripts"


def run(args, timeout=7200):
    try:
        subprocess.run(args, check=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"Timed out after {timeout}s: {args[1]}") from exc


def fingerprint(video, subtitles):
    parts = []
    for path in (video, subtitles):
        if path:
            stat = path.stat()
            parts.append(f"{path.resolve()}:{stat.st_size}:{stat.st_mtime_ns}")
    return hashlib.sha256(("analysis-v12|" + "|".join(parts)).encode()).hexdigest()[:16]


def proposal_score(question, answer, duration, partial=False):
    """Explainable clip potential heuristic; no claim of semantic understanding."""
    answer_words = sum(len(sentence["text"].split()) for sentence in answer)
    duration_points = max(0, 30 - abs(duration - 40) * 0.65)
    score = 20 + (20 if "?" in question else 8) + duration_points
    score += min(20, answer_words / 3)
    notes = []
    if duration < 12:
        score -= 15
        notes.append("short answer")
    elif duration > 75:
        notes.append("long clip")
    else:
        notes.append("usable duration")
    if answer_words < 12:
        score -= 8
        notes.append("limited answer detail")
    elif answer_words >= 40:
        notes.append("substantial answer")
    if any(char.isdigit() for sentence in answer for char in sentence["text"]):
        score += 10
        notes.append("concrete number")
    if partial:
        score -= 20
        notes.append("answer is cut short")
    notes.append("check context and speaker")
    return round(max(0, min(100, score))), "; ".join(notes)


def candidates(sentences):
    """Conservative punctuation-based Q&A proposals; speakers remain unknown."""
    found = []
    marks = [i for i, s in enumerate(sentences) if "?" in s["text"]]
    if not marks:
        interrogative = {"neden", "niçin", "nasıl", "kim", "nerede", "ne", "hangi", "kaç"}
        marks = []
        for i, sentence in enumerate(sentences):
            tokens = [re.sub(r"\W+", "", token.lower()) for token in sentence["text"].split()]
            if len(tokens) > 18 or not any(token in interrogative for token in tokens[:4]):
                continue
            last = tokens[-1] if tokens else ""
            if (tokens and tokens[0] in interrogative) or last.endswith(("nız", "niz", "nuz", "nüz",
                     "sınız", "siniz", "sunuz", "sünüz")):
                marks.append(i)
    for n, i in enumerate(marks):
        stop = marks[n + 1] if n + 1 < len(marks) else len(sentences)
        if stop <= i + 1:
            continue
        q = sentences[i]
        full_end = sentences[stop - 1]["end"]
        limit = q["start"] + 90
        eligible = [s["end"] for s in sentences[i + 1:stop] if s["end"] <= limit]
        end = max(eligible) if eligible else min(full_end, limit)
        if end - q["start"] < 5:
            continue
        partial = full_end > end + 0.5
        duration = end - q["start"]
        answer = [s for s in sentences[i + 1:stop] if s["start"] < end]
        score, assessment = proposal_score(q["text"], answer, duration, partial)
        found.append({"id": len(found) + 1, "kind": "qa", "question": q["text"],
                      "question_start": q["start"], "question_end": q["end"],
                      "answer_start": sentences[i + 1]["start"], "start": q["start"],
                      "end": end,
                      "answer_excerpt": " ".join(s["text"] for s in answer)[:180],
                      "partial_answer": partial,
                      "heuristic_score": score,
                      "assessment": assessment})
    if found:
        return found
    for i in range(0, len(sentences), 4):
        group = sentences[i:i + 4]
        if group and group[-1]["end"] - group[0]["start"] >= 5:
            duration = group[-1]["end"] - group[0]["start"]
            score, assessment = proposal_score("", group, duration)
            found.append({"id": len(found) + 1, "kind": "topic", "question": group[0]["text"],
                          "start": group[0]["start"], "end": group[-1]["end"],
                          "heuristic_score": score, "assessment": "topic passage; " + assessment})
    return found


def probe(path):
    data = subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                                    "-of", "json", str(path)], text=True, timeout=30)
    return json.loads(data)


def checked_frame_plan(saved, video, choices):
    """Accept only crop edits for the selected source intervals."""
    if saved.get("video") != str(video):
        raise ValueError("frame plan belongs to another video")
    clips = saved.get("clips", [])
    if len(clips) != len(choices) or {str(c.get("id")) for c in clips} != {
            str(c["id"]).zfill(2) for c in choices}:
        raise ValueError("frame plan selection differs from --select")
    result = {}
    for clip in clips:
        choice = next(c for c in choices if str(c["id"]).zfill(2) == str(clip["id"]))
        if abs(float(clip["start"]) - choice["start"]) > 0.001 or abs(
                float(clip["end"]) - choice["end"]) > 0.001:
            raise ValueError(f"frame plan source boundaries differ for clip {clip['id']}")
        rows = clip.get("frame_plan", [])
        previous = choice["start"]
        for row in rows:
            a, b = float(row["start"]), float(row["end"])
            focus = float(row.get("focus_x", -1))
            if (row.get("kind") not in {"fit", "crop"} or
                    not all(math.isfinite(v) for v in (a, b, focus)) or
                    not 0 <= focus <= 1 or
                    a < choice["start"] - 0.001 or b > choice["end"] + 0.001 or
                    b <= a or a < previous - 0.001):
                raise ValueError(f"invalid frame interval or crop in clip {clip['id']}")
            previous = b
        result[str(clip["id"])] = rows
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="command", required=True)
    analyze = sub.add_parser("analyze")
    analyze.add_argument("video", type=Path)
    analyze.add_argument("--subtitles", type=Path)
    analyze.add_argument("--model")
    analyze.add_argument("--language", help="Language code; defaults to tr, use auto for detection")
    analyze.add_argument("--device", choices=["auto", "cpu", "cuda", "mps"],
                         help="Local ASR device; auto uses CUDA if available, otherwise CPU")
    analyze.add_argument("--config", type=Path)
    analyze.add_argument("--work", type=Path, default=Path("work"))
    analyze.add_argument("--no-diarization", action="store_true", help="Skip voice clustering")
    render = sub.add_parser("render")
    render.add_argument("video", type=Path)
    render.add_argument("--select", required=True, help="Comma-separated proposal numbers")
    render.add_argument("--approve", action="store_true", help="Explicit user approval for final rendering")
    render.add_argument("--work", type=Path, default=Path("work"))
    render.add_argument("--out", type=Path, default=Path("shorts"))
    render.add_argument("--caption-size", type=int, help="Caption size in pixels (36–84)")
    render.add_argument("--config", type=Path)
    render.add_argument("--sidecars", action="store_true", help="Write SRT and ASS beside each MP4")
    render.add_argument("--logo", type=Path, help="Optional user-supplied PNG logo")
    render.add_argument("--pause-threshold", type=float, help="Remove pauses longer than this (default 1.2s)")
    render.add_argument("--font", type=Path, help="Optional TTF/OTF caption font")
    render.add_argument("--plan-only", action="store_true", help="Write editable clips.json without rendering")
    render.add_argument("--frame-plan", type=Path, help="Use edited frame_plan rows from a clips.json file")
    args = ap.parse_args()
    config = json.loads(args.config.read_text()) if args.config else {}
    if args.command == "analyze":
        args.model = args.model or config.get("transcription_model", "small")
        args.language = args.language or config.get("language", "tr")
        args.device = args.device or config.get("transcription_device", "auto")
        if args.device not in {"auto", "cpu", "cuda", "mps"}:
            ap.error("transcription_device must be auto, cpu, cuda, or mps")
    else:
        args.caption_size = args.caption_size or int(config.get("caption_size", 60))
        args.pause_threshold = args.pause_threshold or float(config.get("pause_threshold", 1.2))
    video = args.video.resolve()
    if not video.is_file() or video.suffix.lower() not in (".mp4", ".mov"):
        ap.error("Provide an existing MP4 or MOV file")
    source_stat = video.stat()
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    if args.command == "analyze":
        subtitle = args.subtitles.resolve() if args.subtitles else None
        key = fingerprint(video, subtitle) + f"-{args.model}-{args.language}-{args.device}" + ("-no-speakers" if args.no_diarization else "")
        cache = work / "analysis.json"
        if (cache.exists() and (work / "transcript.json").exists() and
                (args.no_diarization or (work / "diarization.json").exists()) and
                json.loads(cache.read_text()).get("fingerprint") == key):
            result = json.loads(cache.read_text())
        else:
            command = [sys.executable, str(BASE / "transcribe.py"), str(video), "--out", str(work),
                       "--engine", "local", "--model", args.model, "--language", args.language,
                       "--device", args.device]
            if subtitle:
                command += ["--from", str(subtitle)]
            media = probe(video)
            if not any(s.get("codec_type") == "audio" for s in media["streams"]):
                ap.error("Source video has no audio stream")
            duration = float(media["format"]["duration"])
            run(command, timeout=max(1800, duration * 5))
            transcript = json.loads((work / "transcript.json").read_text())
            diarization = {"status": "disabled", "speaker_count": 0, "windows": []}
            if not args.no_diarization:
                try:
                    from speaker import diarize
                    diarization = diarize(video, transcript, work / "diarization.json")
                except ImportError as exc:
                    ap.error(f"Speaker analysis needs optional dependencies: {exc}; install requirements-speaker.txt")
            proposals = candidates(transcript["sentences"])
            from speaker import speaker_at
            for candidate in proposals:
                if candidate["kind"] == "qa":
                    candidate["question_speaker"] = speaker_at(
                        diarization, candidate["question_start"], candidate["question_end"])
                    candidate["answer_speaker"] = speaker_at(
                        diarization, candidate["answer_start"], candidate["end"])
            result = {"fingerprint": key, "video_fingerprint": fingerprint(video, None),
                      "video": str(video), "media": media,
                      "transcript_source": transcript["source"],
                      "speaker_status": diarization["status"], "speaker_count": diarization["speaker_count"],
                      "candidates": proposals}
            cache.write_text(json.dumps(result, ensure_ascii=False, indent=2))
        for c in result["candidates"]:
            score = f' score {c["heuristic_score"]}/100' if "heuristic_score" in c else ""
            voices = (f' voices {c.get("question_speaker")}→{c.get("answer_speaker")}'
                      if c["kind"] == "qa" else "")
            print(f'{c["id"]}. {c["start"]:.1f}–{c["end"]:.1f}s ({c["end"]-c["start"]:.1f}s){score}{voices} {c["question"]} — {c["assessment"]}')
            if c.get("answer_excerpt"):
                print(f'   answer: {c["answer_excerpt"]}')
        print(f'Analysis: {cache}; speaker status: {result["speaker_status"]}')
        return
    if not args.approve and not args.plan_only:
        ap.error("Final rendering requires --approve after the user selects clip numbers")
    if not 36 <= args.caption_size <= 84:
        ap.error("--caption-size must be between 36 and 84")
    if not 0.6 <= args.pause_threshold <= 5:
        ap.error("--pause-threshold must be between 0.6 and 5 seconds")
    if args.logo and (not args.logo.is_file() or args.logo.suffix.lower() != ".png"):
        ap.error("--logo must be an existing PNG file")
    font = args.font or (Path(config["caption_font"]) if config.get("caption_font") else None)
    if font and (not font.is_file() or font.suffix.lower() not in {".ttf", ".otf", ".ttc"}):
        ap.error("caption font must be an existing TTF, OTF, or TTC file")
    animation = config.get("caption_animation", "highlight")
    if animation not in {"highlight", "none"}:
        ap.error("caption_animation must be highlight or none")
    outline = int(config.get("caption_outline", 5))
    if not 0 <= outline <= 12:
        ap.error("caption_outline must be between 0 and 12")
    cache = work / "analysis.json"
    if not cache.exists():
        ap.error("Run analyze first")
    analysis = json.loads(cache.read_text())
    if analysis["video"] != str(video) or analysis["video_fingerprint"] != fingerprint(video, None):
        ap.error("Analysis does not match this video")
    try:
        selected = {int(x.strip()) for x in args.select.split(",")}
    except ValueError:
        ap.error("--select must contain comma-separated proposal numbers")
    if not selected:
        ap.error("Select at least one proposal")
    choices = [c for c in analysis["candidates"] if c["id"] in selected]
    if len(choices) != len(selected):
        ap.error("Selection contains an unknown proposal number")
    if not args.plan_only:
        existing = {int(p.stem.split("-")[1]) for p in args.out.resolve().glob("clip-*.mp4")}
        if existing - selected:
            ap.error("Output directory contains other clip numbers; choose a fresh --out directory")
    accent = config.get("caption_accent", "#FFD43B")
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", accent):
        ap.error("caption_accent must be a six-digit hex color")
    caption_y = int(config.get("caption_y", 1230))
    if not 800 <= caption_y <= 1250:
        ap.error("caption_y must be inside the supported social safe area (800–1250)")
    video_source = next(s for s in analysis["media"]["streams"] if s["codec_type"] == "video")
    hdr = video_source.get("color_transfer") in {"smpte2084", "arib-std-b67"}
    if hdr and "zscale" not in subprocess.check_output(["ffmpeg", "-hide_banner", "-filters"],
                                                         text=True, timeout=15):
        ap.error("HDR input requires FFmpeg with zscale/tonemap (for example ffmpeg-full)")
    color_space = video_source.get("color_space")
    sdr_input = {"smpte170m": "smpte170m", "bt470bg": "bt470bg"}.get(color_space)
    if not hdr and color_space not in {None, "unknown", "bt709", "smpte170m", "bt470bg"}:
        ap.error(f"Unsupported SDR source color space: {color_space}; convert to Rec.709 first")
    if not hdr:
        expected = {None, "unknown", sdr_input or "bt709"}
        for field in ("color_transfer", "color_primaries"):
            if video_source.get(field) not in expected:
                ap.error(f"Unsupported SDR {field}: {video_source[field]}; convert to Rec.709 first")
    if sdr_input and "colorspace" not in subprocess.check_output(
            ["ffmpeg", "-hide_banner", "-filters"], text=True, timeout=15):
        ap.error("BT.601 input requires FFmpeg with the colorspace filter")
    spec = {"video": str(video), "style": {"accent": accent,
                                           "uppercase": bool(config.get("caption_uppercase", False)),
                                           "hook": False, "caption_size": args.caption_size,
                                           "caption_y": caption_y, "hdr": hdr, "sdr_input": sdr_input,
                                           "font": str(font.resolve()) if font else None,
                                           "animation": animation, "outline": outline},
            "clips": [{"id": str(c["id"]).zfill(2), "start": c["start"], "end": c["end"],
                       "hook": "", "title": c["question"][:70], "caption": c["question"],
                       "reframe": "fit", "tighten": True, "pause_threshold": args.pause_threshold,
                       "fillers": False, "snap": False} for c in choices]}
    transcript = json.loads((work / "transcript.json").read_text())
    diarization_path = work / "diarization.json"
    diarization = (json.loads(diarization_path.read_text()) if
                   analysis.get("speaker_status") != "disabled" and diarization_path.exists() else {"windows": []})
    from framing import plan
    for clip, candidate in zip(spec["clips"], choices):
        clip["frame_plan"] = plan(video, transcript["sentences"], diarization,
                                  candidate["start"], candidate["end"])
        if args.logo:
            clip["logo"] = str(args.logo.resolve())
    if args.frame_plan:
        try:
            saved = json.loads(args.frame_plan.read_text())
            edits = checked_frame_plan(saved, video, choices)
        except (OSError, KeyError, TypeError, ValueError) as exc:
            ap.error(f"Invalid --frame-plan: {exc}")
        for clip in spec["clips"]:
            clip["frame_plan"] = edits[clip["id"]]
    plan = work / "clips.json"
    plan.write_text(json.dumps(spec, ensure_ascii=False, indent=2))
    if args.plan_only:
        previews = work / "previews"
        run([sys.executable, str(BASE / "make_shorts.py"), str(plan), "--transcript",
             str(work / "transcript.json"), "--out", str(previews), "--preview"],
            timeout=max(1800, len(choices) * 30))
        print(f"Editable frame plan: {plan}; preview frames: {previews}")
        return
    run([sys.executable, str(BASE / "make_shorts.py"), str(plan), "--transcript",
         str(work / "transcript.json"), "--out", str(args.out.resolve())],
        timeout=max(1800, sum(c["end"] - c["start"] for c in choices) * 15))
    manifest = json.loads((args.out.resolve() / "manifest.json").read_text())
    for clip_result in manifest["clips"]:
        output = Path(clip_result["path"])
        media = probe(output)
        streams = media["streams"]
        video_stream = next((s for s in streams if s.get("codec_type") == "video"), {})
        audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), {})
        if (video_stream.get("codec_name"), video_stream.get("width"), video_stream.get("height"),
                audio_stream.get("codec_name")) != ("h264", 1080, 1920, "aac"):
            raise RuntimeError(f"Output validation failed: {output}")
        source_rate = next(s for s in analysis["media"]["streams"] if s["codec_type"] == "video")["r_frame_rate"]
        numerator, denominator = (source_rate.split("/") + ["1"])[:2]
        expected_fps = "60/1" if float(numerator) / float(denominator) > 45 else "30/1"
        if video_stream.get("r_frame_rate") != expected_fps or any(
                video_stream.get(field) != "bt709" for field in
                ("color_space", "color_transfer", "color_primaries")):
            raise RuntimeError(f"FPS or SDR Rec.709 validation failed: {output}")
        if abs(float(video_stream.get("duration", 0)) - float(audio_stream.get("duration", 0))) > 0.25:
            raise RuntimeError(f"Audio/video duration mismatch: {output}")
        (output.with_suffix(".probe.json")).write_text(json.dumps(media, indent=2))
        if args.sidecars:
            from sidecar import export
            from PIL import ImageFont
            font_name = ImageFont.truetype(str(font), args.caption_size).getname()[0] if font else "Poppins"
            export(transcript["words"], clip_result["spans"], output,
                   size=args.caption_size, accent=accent, font_name=font_name,
                   outline=outline, animation=animation)
        print(f"Verified {output}: " + ", ".join(s["codec_name"] for s in media["streams"]))
    after_stat = video.stat()
    if (source_stat.st_size, source_stat.st_mtime_ns) != (after_stat.st_size, after_stat.st_mtime_ns):
        raise RuntimeError("Source video changed during processing")


if __name__ == "__main__":
    main()
