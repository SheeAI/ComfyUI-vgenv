import unittest
from unittest.mock import Mock, patch

import nodes
import numpy as np


class Tests(unittest.TestCase):
    def test_modes(self):
        frame = Mock()
        frame.detach().cpu().numpy.return_value = np.zeros((8, 8, 3))
        for mode, field in [
            ("image", "frame_images"),
            ("reference", "reference_images"),
        ]:
            self.assertTrue(
                nodes.payload("fog", "swift", 5, mode, [frame])[field][0]["image_url"][
                    "url"
                ].startswith("data:image/png")
            )
        with self.assertRaises(ValueError):
            nodes.payload("a", "swift", 5, "reference", [frame] * 10)

    @patch("nodes.call")
    def test_paid_off(self, call):
        with self.assertRaises(ValueError):
            nodes.Generate().execute("a", "swift", 5, "a-long-key", False)
        call.assert_not_called()
        call.return_value = {"price": {"currency": "USD", "amount_micros": 9750}}
        self.assertEqual(
            nodes.Quote().execute("a", "swift", 5)["result"], ("USD 0.009750",)
        )

    def test_terminal(self):
        with self.assertRaises(RuntimeError):
            nodes.poll({"id": "vid", "status": "cancelled"}, lambda: None)
