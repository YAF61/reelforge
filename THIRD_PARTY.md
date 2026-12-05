# Third-party components

ReelForge adapts transcription and rendering code from [video-to-shorts-skill](https://github.com/social-media-skills/video-to-shorts-skill) under the original MIT [LICENSE](LICENSE), including Frank Heijdenrijk's copyright notice. Bundled Poppins fonts retain their [SIL Open Font License](reelforge_core/fonts/OFL-Poppins.txt).

Dependencies are installed by users and are not committed or redistributed here. Their upstream licenses were checked on 2026-12-05:

| Component | License | Source |
| --- | --- | --- |
| faster-whisper | MIT | https://github.com/SYSTRAN/faster-whisper/blob/master/LICENSE |
| CTranslate2 | MIT | https://github.com/OpenNMT/CTranslate2/blob/master/LICENSE |
| Whisper base model (downloaded on first use) | MIT | https://huggingface.co/Systran/faster-whisper-base |
| Pillow | MIT-CMU | https://github.com/python-pillow/Pillow/blob/main/LICENSE |
| OpenCV | Apache-2.0 | https://github.com/opencv/opencv/blob/4.x/LICENSE |
| Resemblyzer, including its bundled voice encoder | Apache-2.0 | https://github.com/resemble-ai/Resemblyzer/blob/master/LICENSE |
| scikit-learn | BSD-3-Clause | https://github.com/scikit-learn/scikit-learn/blob/main/COPYING |
| PyTorch | BSD-style core; installed wheel declares additional third-party licenses | https://github.com/pytorch/pytorch/blob/main/LICENSE |
| NumPy | BSD-3-Clause core; installed wheel declares additional third-party licenses | https://github.com/numpy/numpy/blob/main/LICENSE.txt |
| SciPy | BSD-3-Clause core with bundled third-party notices | https://github.com/scipy/scipy/blob/main/LICENSE.txt |
| webrtcvad | MIT | https://github.com/wiseman/py-webrtcvad/blob/master/LICENSE |
| librosa | ISC | https://github.com/librosa/librosa/blob/main/LICENSE.md |
| PyAV | BSD-3-Clause | https://github.com/PyAV-Org/PyAV/blob/main/LICENSE.txt |

The installed Python package metadata was checked on 2026-12-05. FFmpeg is a system dependency, not shipped with this repository. Builds and codec configurations have their own license terms. Model weights, user footage and generated media are excluded from Git. Before redistributing binary environments, review the exact wheels' bundled notices and FFmpeg build license.
