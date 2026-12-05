"""Fail when an audio plugin entry point does not import."""
import sys
from importlib.metadata import entry_points

GROUPS = ("mycroft.plugin.audioservice", "opm.media.audio")


def main():
    failed = 0
    total = 0
    for group in GROUPS:
        for ep in entry_points(group=group):
            total += 1
            try:
                ep.load()
                print(f"ok   {group} {ep.name} -> {ep.value}")
            except Exception as e:
                failed += 1
                print(f"FAIL {group} {ep.name} -> {ep.value}: {type(e).__name__}: {e}")
    print(f"loaded {total - failed} of {total} entry points")
    return 1 if failed or not total else 0


if __name__ == "__main__":
    sys.exit(main())
