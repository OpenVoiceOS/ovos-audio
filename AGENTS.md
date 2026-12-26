# AGENTS.md

`ovos-audio` is the audio output service of OpenVoiceOS: TTS, the playback queue and the legacy media audio service. The default branch for pull requests is `dev`.

## Map

| Path | Content |
| :--- | :--- |
| `ovos_audio/__main__.py` | The `ovos-audio` command |
| `ovos_audio/service.py` | `PlaybackService`: bus handlers, TTS loading, fallback, stop |
| `ovos_audio/playback.py` | `PlaybackThread`: the playback queue, signals, ducking |
| `ovos_audio/transformers.py` | Dialog and TTS transformer services |
| `ovos_audio/audio.py` | `AudioService`: legacy media backends |
| `ovos_audio/tts.py` | `TTSFactory` |
| `ovos_audio/utils.py` | The `require_default_session` decorator |
| `ovos_audio/res/snd/` | Packaged sounds |
| `ovos_audio/version.py` | Version. The release workflow writes it, so do not edit it |
| `test/unittests/` | Unit tests |
| `test/end2end/` | End-to-end tests on a fake bus, with `ovoscope` |
| `test/ci_checks/`, `test/check_*.py` | Checks of the installed `extras` |
| `docs/` | User and developer pages, and `check_examples.py` |

## Setup

```bash
uv venv
uv pip install --python .venv/bin/python --prerelease=allow -e ".[test]"
```

## Tests and lint

| Command | Workflow |
| :--- | :--- |
| `pytest test/unittests` | `build_tests.yml`, `coverage.yml` |
| `pytest test/end2end/` | `ovoscope.yml` |
| `pytest test/ci_checks -q` | `build_tests.yml`, job `extras_opm3` |
| `python test/check_audio_entry_points.py` | `build_tests.yml`, job `extras_opm3` |
| `python test/check_extras_fresh.py` | `build_tests.yml`, job `extras_opm3` |
| `ruff check . --exclude _gh_automations` | `lint.yml` (the shared workflow does not fail on findings) |
| `python3 docs/check_examples.py` | none. Run it after a change to a topic, key, parameter or extra |

CI installs `swig`, `sox` and `mpg123` as system packages. The `extras_opm3` checks need an environment with `ovos-audio[extras]`.

## Rules that the tests and workflows enforce

- Subscribe to the `ovos.*` topic only, not also to its legacy name. The bus client translates it (`test/end2end/test_legacy_dual_subscription_dropped_e2e.py`).
- The wheel must hold the default sounds (`test/unittests/test_packaged_sounds.py`, `pyproject.toml` package data).
- Each audio plugin entry point of `extras` must import (`test/check_audio_entry_points.py`).
- `extras` must resolve to the newest `ovos-*` releases inside the caps (`test/check_extras_fresh.py`).
- The default media plugins must load on `ovos-plugin-manager` 3, and `ovos-audio-plugin-simple` on 2 (`build_tests.yml`).
