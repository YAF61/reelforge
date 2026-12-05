import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reelforge_core/scripts"))
from make_shorts import keep_spans


class PauseTests(unittest.TestCase):
    def test_long_silence_removed_without_words(self):
        marked = [({"start": 0, "end": 1, "w": "Merhaba"}, False),
                  ({"start": 6, "end": 7, "w": "devam"}, False)]
        spans = keep_spans(marked, 0, 7, True, 1.2)
        self.assertEqual(len(spans), 2)
        self.assertLess(sum(end - start for start, end in spans), 3)

    def test_short_natural_pause_preserved(self):
        marked = [({"start": 0, "end": 1, "w": "Merhaba"}, False),
                  ({"start": 1.8, "end": 2.5, "w": "devam"}, False)]
        self.assertEqual(len(keep_spans(marked, 0, 2.5, True, 1.2)), 1)


if __name__ == "__main__":
    unittest.main()
