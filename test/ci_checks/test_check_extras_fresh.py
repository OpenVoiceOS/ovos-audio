import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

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

    def test_caps_from_pyproject_and_constraints(self):
        with tempfile.TemporaryDirectory() as d:
            pyproject = Path(d, "pyproject.toml")
            pyproject.write_text('[project]\ndependencies = ["ovos-a>=0.1.0, <1.0.0"]\n'
                                 '[project.optional-dependencies]\nextras = ["ovos_b<2.0.0"]\n')
            constraints = Path(d, "c.txt")
            constraints.write_text("# accepted hold-back\novos-a>=0.5.0\novos-c<4.0.0  # reason\n\n")
            caps = c.own_specifiers(pyproject, constraints)
        self.assertEqual([str(s) for s in caps["ovos-a"]], ["<1.0.0,>=0.1.0", ">=0.5.0"])
        self.assertEqual([str(s) for s in caps["ovos-b"]], ["<2.0.0"])
        self.assertEqual([str(s) for s in caps["ovos-c"]], ["<4.0.0"])

    def test_repo_files_parse(self):
        self.assertIn("ovos-plugin-manager", c.own_specifiers(c.PYPROJECT, c.CONSTRAINTS))

    def _main(self, installed):
        dists = [SimpleNamespace(metadata={"Name": n}, version=v) for n, v in installed.items()]
        with patch.object(c, "distributions", return_value=dists), \
                patch.object(c, "pypi_releases", return_value=RELEASES), \
                patch.object(c, "own_specifiers", return_value={"ovos-capped": [SpecifierSet("<1.0.0")]}):
            return c.main()

    def test_main_fails_on_a_stale_package(self):
        self.assertEqual(self._main({"ovos-x": "0.9.0", "ovos-audio": "0.1.0", "other": "0.1.0"}), 1)

    def test_main_passes_when_current_or_inside_a_cap(self):
        self.assertEqual(self._main({"ovos-x": "1.0.0", "ovos-capped": "0.9.0"}), 0)


if __name__ == "__main__":
    unittest.main()
