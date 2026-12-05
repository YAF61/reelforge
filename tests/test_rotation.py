import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reelforge_core/scripts"))
from make_shorts import probe


class RotationTests(unittest.TestCase):
    def test_mov_display_matrix_changes_effective_dimensions(self):
        metadata = {"streams": [{"width": 1280, "height": 720, "r_frame_rate": "30/1",
                                 "side_data_list": [{"side_data_type": "Display Matrix", "rotation": 90}]}],
                    "format": {"duration": "14.1"}}
        with patch("make_shorts.run", return_value=json.dumps(metadata)):
            self.assertEqual(probe("portrait.mov")[:2], (720, 1280))


if __name__ == "__main__":
    unittest.main()
