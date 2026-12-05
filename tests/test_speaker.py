import unittest

from speaker import _cluster, speaker_at


class SpeakerTests(unittest.TestCase):
    def test_two_separated_voice_groups(self):
        vectors = [[1.0, 0.0], [0.99, 0.01], [0.98, 0.02],
                   [0.0, 1.0], [0.01, 0.99], [0.02, 0.98]]
        labels, score = _cluster(vectors)
        self.assertGreater(score, 0.18)
        self.assertEqual(labels[0], labels[1])
        self.assertNotEqual(labels[0], labels[-1])

    def test_ambiguous_overlap_is_unknown(self):
        data = {"windows": [{"start": 0, "end": 3, "speaker": 0},
                            {"start": 3, "end": 6, "speaker": 1}]}
        self.assertIsNone(speaker_at(data, 2, 4))

    def test_unknown_window_has_no_vote(self):
        data = {"windows": [{"start": 0, "end": 3, "speaker": None}]}
        self.assertIsNone(speaker_at(data, 0, 3))


if __name__ == "__main__":
    unittest.main()
