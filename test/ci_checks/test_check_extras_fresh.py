import sys
import unittest
from pathlib import Path

from packaging.specifiers import SpecifierSet

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_extras_fresh as c  # noqa: E402

FILE = [{"yanked": False}]
YANKED = [{"yanked": True}]
RELEASES = {"0.1.0": FILE, "0.2.0a1": FILE, "0.9.0": FILE, "1.0.0": FILE, "1.1.0": YANKED}


class TestFresh(unittest.TestCase):
    def test_stale(self):
        self.assertTrue(c.is_stale("0.9.0", RELEASES))

    def test_newest_counts_prerelease(self):
        self.assertEqual(str(c.newest({"1.0.0": FILE, "1.1.0a1": FILE})), "1.1.0a1")
        self.assertFalse(c.is_stale("1.1.0a1", {"1.0.0": FILE, "1.1.0a1": FILE}))

    def test_current(self):
        self.assertFalse(c.is_stale("1.0.0", RELEASES))

    def test_yanked_newest_is_skipped(self):
        self.assertEqual(str(c.newest(RELEASES)), "1.0.0")

    def test_cap(self):
        cap = [SpecifierSet(">=0.1.0, <1.0.0")]
        self.assertEqual(str(c.newest(RELEASES, cap)), "0.9.0")
        self.assertFalse(c.is_stale("0.9.0", RELEASES, cap))
        self.assertTrue(c.is_stale("0.2.0a1", RELEASES, cap))

    def test_own_caps_read_from_pyproject(self):
        caps = c.own_specifiers(c.PYPROJECT)
        self.assertEqual(str(caps["ovos-tts-plugin-server"][0]), "<1.0.0,>=0.0.6a1")


if __name__ == "__main__":
    unittest.main()
