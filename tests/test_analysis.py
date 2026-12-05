import unittest

from reelforge import candidates


class AnalysisTests(unittest.TestCase):
    def test_question_inside_answer_is_not_new_question(self):
        lines = [
            {"start": 0, "end": 3, "text": "Neden başladınız?"},
            {"start": 3, "end": 9, "text": "Hangi konularda sorun olduğunu anladık."},
            {"start": 9, "end": 12, "text": "Peki ne değişti?"},
            {"start": 12, "end": 20, "text": "Daha iyi oldu."},
        ]
        result = candidates(lines)
        self.assertEqual(len(result), 2)
        self.assertEqual((result[0]["start"], result[0]["end"]), (0, 9))
        self.assertEqual((result[1]["start"], result[1]["end"]), (9, 20))

    def test_topic_fallback(self):
        lines = [{"start": 0, "end": 6, "text": "Bugün yeni bir konu."}]
        self.assertEqual(candidates(lines)[0]["kind"], "topic")

    def test_question_without_punctuation(self):
        lines = [{"start": 0, "end": 3, "text": "Neden başladınız"},
                 {"start": 3, "end": 12, "text": "Öğrencilerin çalışmasını kolaylaştırmak için başladık."}]
        self.assertEqual(candidates(lines)[0]["kind"], "qa")

    def test_long_answer_marks_partial(self):
        lines = [{"start": 0, "end": 3, "text": "Ne oldu?"}]
        lines += [{"start": i, "end": i + 10, "text": "Bir bölüm tamamlandı."}
                  for i in range(3, 123, 10)]
        result = candidates(lines)[0]
        self.assertTrue(result["partial_answer"])
        self.assertLessEqual(result["end"], 90)

    def test_proposals_include_answer_preview_and_specific_assessment(self):
        lines = [{"start": 0, "end": 2, "text": "Neden başladınız?"},
                 {"start": 2, "end": 15, "text": "Öğrenciler için 3 yeni yöntem geliştirdik."}]
        result = candidates(lines)[0]
        self.assertIn("3 yeni yöntem", result["answer_excerpt"])
        self.assertIn("concrete number", result["assessment"])
        self.assertGreater(result["heuristic_score"], 0)


if __name__ == "__main__":
    unittest.main()
