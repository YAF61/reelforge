"""Offline voice clustering with the Apache-2.0 Resemblyzer voice encoder.

This is diarization, not identity recognition. Low-confidence segments remain unknown.
"""
import json
import subprocess
from pathlib import Path


def _audio(video):
    import numpy as np
    proc = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vn", "-ac", "1",
                           "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True)
    return np.frombuffer(proc.stdout, dtype=np.float32).copy()


def _windows(words, duration, width=2.8, stride=2.0):
    out = []
    t = 0.0
    while t + 1.0 < duration:
        end = min(duration, t + width)
        covered = sum(max(0, min(end, w["end"]) - max(t, w["start"])) for w in words)
        if covered >= 0.75:
            out.append((t, end))
        t += stride
    return out


def _cluster(vectors):
    import numpy as np
    from sklearn.cluster import AgglomerativeClustering
    from sklearn.metrics import silhouette_score
    count = len(vectors)
    if count < 4:
        return [0] * count, 0.0
    best = ([0] * count, 0.0)
    for k in range(2, min(4, count - 1) + 1):
        labels = AgglomerativeClustering(n_clusters=k, metric="cosine", linkage="average").fit_predict(vectors)
        if min(np.bincount(labels)) < 2:
            continue
        score = silhouette_score(vectors, labels, metric="cosine") - 0.025 * (k - 2)
        if score > best[1]:
            best = (labels.tolist(), float(score))
    if best[1] < 0.40:
        return [0] * count, float(best[1])
    return best


def diarize(video, transcript, output):
    from resemblyzer import VoiceEncoder
    import numpy as np
    import torch
    words = transcript["words"]
    windows = _windows(words, transcript["duration"])
    if not windows:
        result = {"status": "insufficient_speech", "speaker_count": 0, "windows": []}
    else:
        audio = _audio(video)
        def embeddings(device):
            encoder = VoiceEncoder(device=device)
            valid, vectors = [], []
            for start, end in windows:
                clip = audio[int(start * 16000):int(end * 16000)]
                if len(clip) < 16000:
                    continue
                valid.append((start, end))
                vectors.append(encoder.embed_utterance(clip))
            return valid, vectors

        device = "cuda" if torch.cuda.is_available() else "cpu"
        try:
            valid, vectors = embeddings(device)
        except (OSError, RuntimeError):
            if device == "cpu":
                raise
            valid, vectors = embeddings("cpu")
        labels, score = _cluster(np.asarray(vectors)) if vectors else ([], 0.0)
        similarities = [1.0] * len(labels)
        if len(set(labels)) > 1:
            centroids = np.asarray([np.mean([vector for vector, label in zip(vectors, labels)
                                             if label == speaker], axis=0)
                                    for speaker in sorted(set(labels))])
            centroids /= np.linalg.norm(centroids, axis=1, keepdims=True)
            # Noisy archival speech scores lower across all voices; isolated clean
            # clusters still need a strict threshold to avoid assigning overlap.
            threshold = 0.82 if score < 0.50 else 0.94
            for i, vector in enumerate(vectors):
                matches = np.sort(centroids @ vector)
                similarities[i] = float(matches[-1])
                if similarities[i] < threshold or matches[-1] - matches[-2] < 0.10:
                    labels[i] = None
        count = len(set(labels) - {None})
        result = {"status": "estimated" if count > 1 else "single_or_uncertain",
                  "speaker_count": count, "cluster_score": round(score, 3),
                  "similarity_threshold": threshold if len(set(labels) - {None}) > 1 else None,
                  "windows": [{"start": round(a, 2), "end": round(b, 2),
                               "speaker": int(label) if label is not None else None,
                               "similarity": round(similarity, 3)}
                              for (a, b), label, similarity in zip(valid, labels, similarities)]}
    Path(output).write_text(json.dumps(result, ensure_ascii=False, indent=2))
    return result


def speaker_at(result, start, end):
    votes = {}
    for window in result.get("windows", []):
        if window["speaker"] is None:
            continue
        overlap = max(0, min(end, window["end"]) - max(start, window["start"]))
        if overlap:
            votes[window["speaker"]] = votes.get(window["speaker"], 0) + overlap
    if not votes:
        return None
    winner = max(votes, key=votes.get)
    return winner if votes[winner] >= 0.6 * sum(votes.values()) else None
