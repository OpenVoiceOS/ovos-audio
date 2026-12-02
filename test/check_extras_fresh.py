"""Fail when an installed ovos-* package is older than its newest PyPI release.

Run it in an environment that holds ovos-audio[extras]. Prereleases count.
A release is yanked when all its files are yanked. A package that ovos-audio
caps in its own pyproject is compared with the newest release inside the cap.
"""
import json
import sys
import tomllib
import urllib.request
from importlib.metadata import distributions
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import Version

PYPROJECT = Path(__file__).resolve().parent.parent / "pyproject.toml"


def own_specifiers(pyproject):
    """Map each package name to the specifiers ovos-audio puts on it."""
    project = tomllib.loads(pyproject.read_text())["project"]
    lines = project["dependencies"]
    for extra in project["optional-dependencies"].values():
        lines = lines + extra
    caps = {}
    for line in lines:
        req = Requirement(line)
        caps.setdefault(canonicalize_name(req.name), []).append(req.specifier)
    return caps


def newest(releases, specifiers=()):
    """Newest non-yanked version in `releases`, a PyPI JSON "releases" map."""
    found = []
    for name, files in releases.items():
        if not files or all(f.get("yanked") for f in files):
            continue
        version = Version(name)
        if all(s.contains(version, prereleases=True) for s in specifiers):
            found.append(version)
    return max(found)


def is_stale(installed, releases, specifiers=()):
    return Version(installed) < newest(releases, specifiers)


def pypi_releases(name):
    with urllib.request.urlopen(f"https://pypi.org/pypi/{name}/json", timeout=30) as r:
        return json.load(r)["releases"]


def main():
    caps = own_specifiers(PYPROJECT)
    installed = {canonicalize_name(d.metadata["Name"]): d.version for d in distributions()}
    names = sorted(n for n in installed if n.startswith("ovos-") and n != "ovos-audio")
    stale = []
    for name in names:
        want = newest(pypi_releases(name), caps.get(name, ()))
        old = Version(installed[name]) < want
        print(f"{'STALE' if old else 'ok   '} {name} installed {installed[name]} newest {want}")
        if old:
            stale.append(name)
    print(f"checked {len(names)} packages, {len(stale)} stale: {', '.join(stale) or 'none'}")
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
