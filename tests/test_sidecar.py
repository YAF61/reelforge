import tempfile
from pathlib import Path
import unittest

from sidecar import export, output_time


class SidecarTests(unittest.TestCase):
    def test_cut_time_mapping(self):
        self.assertAlmostEqual(output_time(12, [(10, 11), (12, 14)]), 1)
        self.assertAlmostEqual(output_time(13, [(10, 11), (12, 14)]), 2)

    def test_turkish_srt_and_ass(self):
        words = [{"start": 1, "end": 1.4, "w": "Öğrenciler"},
                 {"start": 1.5, "end": 2, "w": "çalışıyor."}]
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "clip-01.mp4"
            export(words, [(0.5, 2.2)], target, size=48)
            srt = target.with_suffix(".srt").read_text(encoding="utf-8")
            ass = target.with_suffix(".ass").read_text(encoding="utf-8")
            self.assertIn("Öğrenciler çalışıyor.", srt)
            self.assertIn("Poppins,48", ass)
            self.assertIn(r"\k40", ass)

    def test_custom_plain_style(self):
        words = [{"start": 0, "end": 0.4, "w": "Merhaba"}]
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "clip-01.mp4"
            export(words, [(0, 1)], target, size=48, font_name="Menlo",
                   outline=3, animation="none")
            ass = target.with_suffix(".ass").read_text(encoding="utf-8")
            self.assertIn("Style: ReelForge,Menlo,48,&H00FFFFFF,&H00FFFFFF", ass)
            self.assertIn(",0,0,1,3,1,2,", ass)


if __name__ == "__main__":
    unittest.main()
