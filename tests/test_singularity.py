import os
import unittest
from unittest.mock import patch, MagicMock

import numpy as np

from singularity import Singularity, activity, github_commits


class SingularityTests(unittest.TestCase):
    def test_activity(self):
        self.assertEqual(activity(0), 0)
        self.assertEqual(activity(180), 1)
        self.assertEqual(activity(10000), 1)
        self.assertLess(activity(10), activity(60))

    def test_loop_and_activity(self):
        quiet = Singularity(320, 140, 0)
        active = Singularity(320, 140, 180)
        self.assertGreater(len(active.p_radius), len(quiet.p_radius))
        self.assertGreater(np.asarray(active.frame(0)).mean(), np.asarray(quiet.frame(0)).mean())
        a = np.asarray(active.frame(0), dtype=np.int16)
        b = np.asarray(active.frame(2 * np.pi), dtype=np.int16)
        self.assertLess(np.abs(a - b).mean(), 0.1)
        self.assertFalse(np.array_equal(a, np.asarray(active.frame(0.7))))

    @patch.dict(os.environ, {"SINGULARITY_TOKEN": "test-token"})
    @patch("singularity.urllib.request.urlopen")
    def test_api(self, mock_open):
        response = MagicMock()
        response.read.return_value = b'{"data":{"user":{"contributionsCollection":{"totalCommitContributions":42}}}}'
        mock_open.return_value.__enter__.return_value = response
        self.assertEqual(github_commits("test-login"), 42)
        request = mock_open.call_args.args[0]
        self.assertIn(b"test-login", request.data)


if __name__ == "__main__":
    unittest.main()
