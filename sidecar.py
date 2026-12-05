"""Export optional SRT and ASS subtitle files aligned to rendered source spans."""
from pathlib import Path


def output_time(t, spans):
    elapsed = 0.0
    for start, end in spans:
        if start <= t <= end:
            return elapsed + t - start
        if t < start:
            return elapsed
        elapsed += end - start
    return elapsed


def _srt_time(seconds):
    ms = round(seconds * 1000)
    hours, ms = divmod(ms, 3600000)
    minutes, ms = divmod(ms, 60000)
    secs, ms = divmod(ms, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{ms:03}"


def _ass_time(seconds):
    cs = round(seconds * 100)
    hours, cs = divmod(cs, 360000)
    minutes, cs = divmod(cs, 6000)
    secs, cs = divmod(cs, 100)
    return f"{hours}:{minutes:02}:{secs:02}.{cs:02}"


def export(words, spans, destination, size=60, accent="#FFD43B", font_name="Poppins",
           outline=5, animation="highlight"):
    timed = []
    for word in words:
        if any(start <= word["start"] and word["end"] <= end + 0.15 for start, end in spans):
            timed.append((output_time(word["start"], spans), output_time(word["end"], spans), word["w"]))
    groups = [timed[i:i + 3] for i in range(0, len(timed), 3)]
    base = Path(destination)
    srt = []
    ass = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "",
           "[V4+ Styles]", "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding"]
    r, g, b = (int(accent[i:i + 2], 16) for i in (1, 3, 5))
    secondary = f"&H00{b:02X}{g:02X}{r:02X}" if animation == "highlight" else "&H00FFFFFF"
    ass.append(f"Style: ReelForge,{font_name},{size},&H00FFFFFF,{secondary},&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{outline},1,2,180,180,690,1")
    ass += ["", "[Events]", "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text"]
    for index, group in enumerate(groups, 1):
        start, end = group[0][0], max(group[-1][1], group[0][0] + 0.1)
        if end <= start:
            continue
        plain = " ".join(word for _, _, word in group)
        srt.append(f"{index}\n{_srt_time(start)} --> {_srt_time(end)}\n{plain}\n")
        karaoke = "".join(f"{{\\k{max(1, round((e-s)*100))}}}{word} " for s, e, word in group)
        ass.append(f"Dialogue: 0,{_ass_time(start)},{_ass_time(end)},ReelForge,,0,0,0,,{karaoke.strip()}")
    base.with_suffix(".srt").write_text("\n".join(srt), encoding="utf-8")
    base.with_suffix(".ass").write_text("\n".join(ass) + "\n", encoding="utf-8")
