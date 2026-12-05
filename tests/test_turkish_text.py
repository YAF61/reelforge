import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reelforge_core/scripts"))
from transcribe import restore_turkish_questions


class TurkishTextTests(unittest.TestCase):
    def test_clear_question_comma_becomes_question_mark(self):
        words = [{"w": w, "start": i, "end": i + 0.5}
                 for i, w in enumerate(["Bugün", "neden", "başlattınız,", "Çünkü", "istedik."])]
        self.assertEqual(restore_turkish_questions(words)[2]["w"], "başlattınız?")

    def test_answer_with_question_word_is_unchanged(self):
        words = [{"w": w, "start": i, "end": i + 0.5}
                 for i, w in enumerate(["Hangi", "konularda", "zorlandığını", "gördük,"])]
        self.assertEqual(restore_turkish_questions(words)[-1]["w"], "gördük,")


if __name__ == "__main__":
    unittest.main()
