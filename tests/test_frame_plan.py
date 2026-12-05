import unittest

from reelforge import checked_frame_plan


class FramePlanTests(unittest.TestCase):
    def setUp(self):
        self.choices = [{"id": 1, "start": 10.0, "end": 20.0}]
        self.saved = {"video": "/tmp/interview.mp4", "clips": [{"id": "01", "start": 10.0,
                       "end": 20.0, "frame_plan": [{"start": 10.0, "end": 20.0,
                       "kind": "crop", "focus_x": 0.25}]}]}

    def test_valid_manual_focus(self):
        rows = checked_frame_plan(self.saved, "/tmp/interview.mp4", self.choices)
        self.assertEqual(rows["01"][0]["focus_x"], 0.25)

    def test_cannot_change_source_bounds(self):
        self.saved["clips"][0]["end"] = 25.0
        with self.assertRaisesRegex(ValueError, "boundaries"):
            checked_frame_plan(self.saved, "/tmp/interview.mp4", self.choices)

    def test_invalid_crop_rejected(self):
        self.saved["clips"][0]["frame_plan"][0]["focus_x"] = 1.5
        with self.assertRaisesRegex(ValueError, "invalid frame"):
            checked_frame_plan(self.saved, "/tmp/interview.mp4", self.choices)


if __name__ == "__main__":
    unittest.main()
