# Changelog

## Unreleased

- Released ReelForge with local Q&A proposals, cache, approval gate, and FFprobe verification.
- Added offline voice clustering, conservative dynamic face framing, optional SRT/ASS and logo, configurable compact captions, and 30/60 FPS Rec.709 validation.
- Added custom local caption fonts, optional plain captions, configurable outline, and matching ASS style; cache reanalysis when transcript or speaker data is missing.
- Added a render-free, editable frame plan with source and clip-boundary validation before final export.
- Added CUDA detection with CPU fallback for offline transcription and voice embeddings; kept CPU on Apple Silicon after a local MPS benchmark.
- Decode source audio directly for local transcription to avoid a lossy MP3 intermediate and its timing offset.
- Show an answer excerpt and explain heuristic clip scores with duration, detail, concrete numbers, and truncation cues.
- Add subtle crop variation at sentence boundaries after a long unchanged shot.
- Respect MOV display-matrix rotation when choosing portrait framing; verified a rotated synthetic MOV export.
- Tune voice confidence on a public NASA two-person interview while retaining conservative overlap handling; penalize clips with too little answer material.
- Convert tagged BT.601 SDR to Rec.709 instead of relabeling it, and stop on unsupported tagged SDR profiles.
- Extend the three-platform CI workflow to exercise ReelForge's unit suite, approval gate, editable plan, and verified MP4 export.
- Install the personal Skill in the current `~/.agents/skills` location and add desktop display metadata.
