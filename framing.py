"""Conservative multi-face crop planning from voice turns and mouth motion."""
from collections import defaultdict
from statistics import median


def _observations(video, start, end):
    try:
        import cv2
        import numpy as np
    except ImportError:
        return [], None, [], 0
    cap = cv2.VideoCapture(str(video))
    cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    samples = []
    for t in [start + (end - start) * f for f in (0.30, 0.38, 0.46, 0.54, 0.62, 0.70)]:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, frame = cap.read()
        if not ok:
            continue
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        scale = min(1, 960 / w)
        small = cv2.resize(gray, None, fx=scale, fy=scale) if scale < 1 else gray
        faces = cascade.detectMultiScale(small, 1.1, 5, minSize=(max(28, small.shape[1] // 20),) * 2)
        row = []
        for x, y, fw, fh in faces:
            x, y, fw, fh = [int(v / scale) for v in (x, y, fw, fh)]
            mouth = gray[y + int(fh * 0.57):min(h, y + int(fh * 0.90)),
                         x + int(fw * 0.20):min(w, x + int(fw * 0.80))]
            if mouth.size:
                row.append(((x + fw / 2) / w, cv2.resize(mouth, (40, 20)), fw / w))
        samples.append(row)
    cap.release()
    if not samples:
        return [], None, [], 0
    positions = sorted((x, width) for row in samples for x, _, width in row)
    if not positions:
        return [], None, [], 0
    tracks = []
    for x, width in positions:
        if not tracks or x - tracks[-1][-1][0] > 0.13:
            tracks.append([(x, width)])
        else:
            tracks[-1].append((x, width))
    centers = [float(np.median([x for x, _ in track])) for track in tracks]
    widths = [float(np.median([width for _, width in track])) for track in tracks]
    motion = defaultdict(list)
    for previous, current in zip(samples, samples[1:]):
        for x, crop, _ in current:
            if not previous:
                continue
            px, prior, _ = min(previous, key=lambda item: abs(item[0] - x))
            if abs(px - x) < 0.08:
                slot = min(range(len(centers)), key=lambda i: abs(centers[i] - x))
                motion[slot].append(float(np.mean(cv2.absdiff(crop, prior))))
    activity = [(i, float(np.mean(values))) for i, values in motion.items() if values]
    activity.sort(key=lambda item: item[1], reverse=True)
    chosen = None
    if len(centers) == 1:
        chosen = 0
    elif activity and activity[0][1] > 4 and (len(activity) == 1 or activity[0][1] > activity[1][1] * 1.4):
        chosen = activity[0][0]
    crop_fraction = min(1, (h * 9 / 16) / w)
    return centers, chosen, widths, crop_fraction


def plan(video, sentences, diarization, start, end):
    from speaker import speaker_at
    rows = []
    voice_votes = defaultdict(lambda: defaultdict(int))
    for sentence in sentences:
        a, b = max(start, sentence["start"]), min(end, sentence["end"])
        if b - a < 0.4:
            continue
        speaker = speaker_at(diarization, a, b)
        centers, moving, widths, crop_fraction = _observations(video, a, b)
        if speaker is not None and moving is not None and len(centers) > 1:
            voice_votes[speaker][moving] += 1
        rows.append({"start": a, "end": b, "speaker": speaker, "faces": centers,
                     "face_widths": widths, "crop_fraction": crop_fraction, "mouth_slot": moving})
    mappings = {}
    for voice, votes in voice_votes.items():
        slot = max(votes, key=votes.get)
        if votes[slot] >= 2 and votes[slot] >= sum(votes.values()) * 0.7:
            mappings[voice] = slot
    segments = []
    for row in rows:
        centers = row["faces"]
        widths, crop_fraction = row["face_widths"], row["crop_fraction"]
        slot = mappings.get(row["speaker"])
        if slot is None and (row["speaker"] is not None or len(centers) == 1):
            slot = row["mouth_slot"]
        if slot is None or slot >= len(centers):
            kind, x = "fit", 0.5
        elif widths[slot] > crop_fraction * 0.6:
            kind, x = "fit", 0.5
        else:
            kind, x = "crop", centers[slot]
        segments.append({"start": round(row["start"], 3), "end": round(row["end"], 3),
                         "speaker": row["speaker"], "kind": kind, "focus_x": round(x, 3),
                         "basis": "face_too_close" if slot is not None and slot < len(centers) and
                                  widths[slot] > crop_fraction * 0.6 else
                                  "voice+mouth" if row["speaker"] in mappings else
                                  "visible_face" if len(centers) == 1 else
                                  "mouth_motion" if kind == "crop" else "uncertain"})
    for speaker in {segment["speaker"] for segment in segments if segment["speaker"] is not None}:
        positions = [segment["focus_x"] for segment in segments if segment["speaker"] == speaker and
                     segment["kind"] == "crop"]
        if len(positions) >= 2 and max(positions) - min(positions) < 0.12:
            stable = round(median(positions), 3)
            for segment in segments:
                if segment["speaker"] == speaker and segment["kind"] == "crop":
                    segment["focus_x"] = stable
    return segments
