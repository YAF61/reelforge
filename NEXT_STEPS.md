# Next steps

1. With approved interview footage, review the numbered proposals, then inspect `--plan-only` previews and correct any face association before final rendering.
2. Expand native Windows testing beyond the synthetic GitHub Actions workflow.
3. Benchmark hour-long interviews and representative 4K/60 FPS files. Short synthetic 4K/60 FPS output and a six-minute public interview analysis passed, but hour-long resource use is unknown.
4. Improve semantic Q&A ranking and overlap-aware active-speaker detection if real footage exposes mistakes. Current scores and speaker IDs are conservative estimates.
5. Test HDR tone mapping on an FFmpeg build with `zscale`; the current build rejects HDR rather than exporting a falsely tagged SDR file.
