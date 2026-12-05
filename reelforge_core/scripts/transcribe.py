#!/usr/bin/env python3
"""Transcribe a video with word-level timestamps.

    python3 reelforge_core/scripts/transcribe.py VIDEO --out work/
    python3 reelforge_core/scripts/transcribe.py VIDEO --model small
    python3 reelforge_core/scripts/transcribe.py VIDEO --from captions.srt

Writes work/transcript.json (every word with start and end in seconds, plus sentences) and
work/transcript.txt (one timestamped line per sentence, compact enough for an agent to read
a whole hour).

Routes: an existing SRT/VTT transcript or local faster-whisper.
Needs ffmpeg on PATH. Standard library only otherwise.
"""
import argparse, json, os, re, shutil, subprocess, sys


def need_ffmpeg():
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        sys.exit("ffmpeg is not installed. Mac: brew install ffmpeg. Windows: winget install ffmpeg. "
                 "Linux: sudo apt install ffmpeg (or your distro's package).")


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                          "default=nw=1:nk=1", path], capture_output=True, text=True).stdout.strip()
    try:
        return float(out)
    except ValueError:
        sys.exit(f"Could not read {path}; is it a video or audio file?")


# ---------- routes ----------

def from_subtitles(path):
    """Parse SRT or VTT. Word times are spread evenly over each cue (no word timing in these files)."""
    text = open(path, encoding="utf-8-sig", errors="replace").read()
    stamp = r"(\d+:)?(\d{1,2}):(\d{2})[.,](\d{3})"
    cue = re.compile(stamp + r"\s*-->\s*" + stamp + r"[^\n]*\n(.*?)(?:\n\s*\n|\Z)", re.S)

    def secs(h, m, s, ms):
        return int((h or "0:")[:-1] or 0) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000

    words = []
    for m in cue.finditer(text):
        a, b = secs(*m.group(1, 2, 3, 4)), secs(*m.group(5, 6, 7, 8))
        body = re.sub(r"<[^>]+>", "", m.group(9)).replace("\n", " ").strip()
        toks = body.split()
        if not toks or b <= a:
            continue
        step = (b - a) / len(toks)
        for i, t in enumerate(toks):
            if words and words[-1]["w"] == t and abs(words[-1]["start"] - (a + i * step)) < 1.5:
                continue  # rolling captions repeat words; skip the duplicates
            words.append({"w": t, "start": round(a + i * step, 3), "end": round(a + (i + 1) * step, 3)})
    if not words:
        sys.exit(f"No captions found in {path}")
    return words, "subtitles (word times estimated)"


def pcm16k(path):
    """The audio as 16 kHz mono float samples, decoded by ffmpeg (what Whisper models take)."""
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                       capture_output=True)
    if r.returncode != 0 or not r.stdout:
        sys.exit(f"could not decode the audio of {path}")
    return np.frombuffer(r.stdout, dtype=np.float32).copy()


def via_local(src, model_size, language=None, device="auto"):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("Local transcription needs faster-whisper: pip install faster-whisper\n"
                 "Or pass an existing transcript with --from.")
    audio = pcm16k(src)  # decode source once; avoid MP3 delay and a lossy intermediate
    import ctranslate2
    use_cuda = device == "cuda" or (device == "auto" and ctranslate2.get_cuda_device_count() > 0)
    chosen = "cuda" if use_cuda else "mps" if device == "mps" else "cpu"
    print(f"  transcribing locally with faster-whisper '{model_size}' on "
          f"{chosen.upper()} (first run downloads the model)...", flush=True)

    def transcribe_on(device, compute_type):
        model = WhisperModel(model_size, device=device, compute_type=compute_type)
        segments, info = model.transcribe(audio, word_timestamps=True, vad_filter=True,
                                          language=None if language == "auto" else language)
        words, last = [], 0
        total = info.duration or 1
        for seg in segments:
            for w in seg.words or []:
                words.append({"w": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)})
            if seg.end - last > 120:
                print(f"  {seg.end/total:.0%}", flush=True)
                last = seg.end
        return words, info

    if chosen != "cpu":
        try:
            words, info = transcribe_on(chosen, "float16")
        except (OSError, RuntimeError, ValueError) as exc:
            print(f"  {chosen.upper()} transcription unavailable ({exc}); retrying on CPU", flush=True)
            words, info = transcribe_on("cpu", "int8")
    else:
        words, info = transcribe_on("cpu", "int8")
    return words, f"faster-whisper ({model_size}, {info.language})"


# ---------- output ----------

def merge_fragments(words):
    """Whisper sometimes splits "pre-launch" into "pre" + "-launch" or "we" + "'ve"; join them."""
    out = []
    for w in words:
        if out and w["w"][:1] in ("-", "'", "’") and len(w["w"]) > 1:
            out[-1] = {"w": out[-1]["w"] + w["w"], "start": out[-1]["start"], "end": w["end"]}
        else:
            out.append(w)
    return out


def restore_turkish_questions(words):
    """Repair clear interrogative clauses when Whisper writes a comma at the end."""
    interrogatives = {"neden", "niçin", "nasıl", "kim", "nerede", "ne", "hangi", "kaç"}
    clause_start = 0
    for i, word in enumerate(words):
        token = re.sub(r"[^\w]", "", word["w"].lower())
        if word["w"].endswith(","):
            clause = [re.sub(r"[^\w]", "", item["w"].lower()) for item in words[clause_start:i + 1]]
            if (any(part in interrogatives for part in clause[:4]) and
                    token.endswith(("nız", "niz", "nuz", "nüz", "sınız", "siniz", "sunuz", "sünüz"))):
                word["w"] = word["w"][:-1] + "?"
        if word["w"][-1:] in ".?!" or (word["w"].endswith(",") and i + 1 < len(words) and
                                         words[i + 1]["start"] - word["end"] > 0.18):
            clause_start = i + 1
    return words


def sentences(words, max_gap=0.8, max_len=45):
    """One line per sentence (or a pause over 0.8 s), so every line starts where a clip can."""
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        end_punct = w["w"][-1:] in ".?!" or (w["w"].endswith(",") and nxt is not None and
                                                   nxt["start"] - w["end"] > 0.18)
        pause = nxt is not None and nxt["start"] - w["end"] > max_gap
        if nxt is None or end_punct or pause or len(cur) >= max_len:
            out.append({"start": cur[0]["start"], "end": cur[-1]["end"],
                        "text": " ".join(x["w"] for x in cur)})
            cur = []
    return out


def stamp(t):
    m, s = divmod(t, 60)
    h, m = divmod(int(m), 60)
    return f"{h}:{m:02d}:{s:04.1f}" if h else f"{m:02d}:{s:04.1f}"


def main():
    ap = argparse.ArgumentParser(description="Transcribe a video with word timestamps.")
    ap.add_argument("video")
    ap.add_argument("--out", default="work")
    ap.add_argument("--engine", choices=["auto", "local"], default="auto")
    ap.add_argument("--model", default="small", help="faster-whisper model: tiny, base, small, medium, large-v3")
    ap.add_argument("--language", default="auto", help="ISO language code, or auto")
    ap.add_argument("--device", choices=["auto", "cpu", "cuda", "mps"], default="auto",
                    help="Local model device; auto uses CUDA if available, otherwise CPU")
    ap.add_argument("--from", dest="subs", help="use an existing .srt or .vtt transcript instead")
    a = ap.parse_args()
    need_ffmpeg()
    os.makedirs(a.out, exist_ok=True)
    if a.subs:
        words, source = from_subtitles(a.subs)
    else:
        words, source = via_local(a.video, a.model, a.language, a.device)
    words = merge_fragments(words)
    if not a.subs and a.language == "tr":
        words = restore_turkish_questions(words)
    sents = sentences(words)
    data = {"source": source, "video": os.path.abspath(a.video), "duration": duration(a.video),
            "words": words, "sentences": sents}
    with open(os.path.join(a.out, "transcript.json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False)
    with open(os.path.join(a.out, "transcript.txt"), "w", encoding="utf-8") as fh:
        for s in sents:
            fh.write(f"[{stamp(s['start'])}-{stamp(s['end'])}] {s['text']}\n")
    print(f"{len(words)} words, {len(sents)} lines via {source} -> {a.out}/transcript.json, transcript.txt")


if __name__ == "__main__":
    main()
