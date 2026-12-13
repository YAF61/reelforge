import unittest
from unittest.mock import patch

from framing import _observations, plan
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reelforge_core/scripts"))
from make_shorts import frame_change_points


class FramingTests(unittest.TestCase):
    def test_missing_opencv_uses_safe_fit(self):
        with patch.dict(sys.modules, {"cv2": None, "numpy": None}):
            self.assertEqual(_observations("unused.mp4", 0, 4), ([], None, [], 0))
            result = plan("unused.mp4", [{"start": 0, "end": 4}],
                          {"windows": []}, 0, 4)
        self.assertEqual(result[0]["kind"], "fit")

    def test_long_steady_crop_changes_at_sentence_boundary(self):
        rows = [{"start": t, "end": t + 5, "kind": "crop", "focus_x": .3,
                 "speaker": 0} for t in (0, 5, 10, 15, 20, 25)]
        self.assertEqual(frame_change_points(rows), [15])

    def test_moving_face_is_cropped_when_size_is_safe(self):
        with patch("framing._observations", return_value=([0.3, 0.7], 1, [0.1, 0.1], 0.32)):
            result = plan("unused.mp4", [{"start": 0, "end": 4}],
                          {"windows": [{"start": 0, "end": 4, "speaker": 1}]}, 0, 4)
        self.assertEqual((result[0]["kind"], result[0]["focus_x"]), ("crop", 0.7))

    def test_large_face_uses_safe_fit(self):
        with patch("framing._observations", return_value=([0.3, 0.7], 1, [0.1, 0.25], 0.32)):
            result = plan("unused.mp4", [{"start": 0, "end": 4}],
                          {"windows": [{"start": 0, "end": 4, "speaker": 1}]}, 0, 4)
        self.assertEqual(result[0]["kind"], "fit")
        self.assertEqual(result[0]["basis"], "face_too_close")


if __name__ == "__main__":
    unittest.main()
