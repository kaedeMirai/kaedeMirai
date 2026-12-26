import unittest
import numpy as np
from deep_field import Journey, smoothstep


class JourneyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.journey = Journey(size=(320, 120))

    def test_exact_period(self):
        self.assertTrue(np.array_equal(self.journey.frame(0), self.journey.frame(24)))

    def test_motion_and_size(self):
        a = self.journey.frame(1)
        b = self.journey.frame(2)
        self.assertEqual(a.size, (320, 120))
        self.assertFalse(np.array_equal(a, b))

    def test_crossfade_boundary(self):
        for t in (0, 6, 12, 18, 24):
            before = np.asarray(self.journey.frame(t - .0001), dtype=np.int16)
            after = np.asarray(self.journey.frame(t + .0001), dtype=np.int16)
            self.assertLess(np.abs(before - after).mean(), 1)

    def test_easing(self):
        self.assertEqual(smoothstep(0), 0)
        self.assertEqual(smoothstep(1), 1)


if __name__ == "__main__":
    unittest.main()
