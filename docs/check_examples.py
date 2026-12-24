#!/usr/bin/env python3
"""Compare the tables and examples of the README and docs/ with the source.

Standard library only. The script reads the source files as an AST or as text,
and never imports the package. Exits 1 on a difference.
"""
import ast
import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "ovos_audio"
PAGES = [ROOT / "README.md"] + sorted((ROOT / "docs").glob("*.md"))

# SpecMessage member -> (topic, legacy name), from ovos_spec_tools/messages.py
SPEC = {
    "SPEAK": ("ovos.utterance.speak", "speak"),
    "SPEAK_B64": ("ovos.utterance.speak.b64", "speak:b64_audio"),
    "AUDIO_QUEUE": ("ovos.audio.queue", "mycroft.audio.queue"),
    "AUDIO_PLAY_SOUND": ("ovos.audio.play_sound", "mycroft.audio.play_sound"),
    "AUDIO_STOP": ("ovos.audio.stop", "mycroft.audio.speech.stop"),
    "AUDIO_IS_SPEAKING": ("ovos.audio.is_speaking", "mycroft.audio.speak.status"),
    "AUDIO_OUTPUT_STARTED": ("ovos.audio.output.started", None),
    "AUDIO_OUTPUT_ENDED": ("ovos.audio.output.ended", None),
}
LEGACY_LITERALS = {"ovos.stop": "mycroft.stop"}

errors = []


def check(label, documented, source):
    print(f"{label}: {len(documented)} documented, {len(source)} in source")
    for item in sorted(map(str, set(documented) - set(source))):
        errors.append(f"{label}: documented, not in source: {item}")
    for item in sorted(map(str, set(source) - set(documented))):
        errors.append(f"{label}: in source, not documented: {item}")


def table(page, heading):
    """Rows of the first table under `heading`, as lists of cells without backticks."""
    text = (ROOT / page).read_text()
    section = re.split(rf"^#+ {re.escape(heading)}$", text, flags=re.M)[1]
    rows, started = [], False
    for line in section.splitlines():
        if line.startswith("|"):
            started = True
            rows.append([c.strip().strip("`") for c in line.strip("|").split("|")])
        elif started:
            break
    return rows[2:]


def function(module, cls, name):
    tree = ast.parse((SRC / module).read_text())
    klass = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == cls)
    return next(n for n in klass.body if isinstance(n, ast.FunctionDef) and n.name == name)


def subscriptions(module, cls, name):
    """(topic, legacy name, handler) of each self.bus.on() call."""
    out = []
    for node in ast.walk(function(module, cls, name)):
        if isinstance(node, ast.Call) and ast.unparse(node.func) == "self.bus.on":
            topic, handler = node.args
            if isinstance(topic, ast.Constant):
                out.append((topic.value, LEGACY_LITERALS.get(topic.value, "none"), handler.attr))
            else:
                topic_name, legacy = SPEC.get(topic.attr, (topic.attr, None))
                out.append((topic_name, legacy or "none", handler.attr))
    return out


def config_keys():
    """{key: default} of every .get() on a configuration object."""
    keys = {}
    for module in ("service.py", "playback.py", "audio.py"):
        for node in ast.walk(ast.parse((SRC / module).read_text())):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "get" and node.args
                    and isinstance(node.args[0], ast.Constant)):
                continue
            receiver = ast.unparse(node.func.value)
            if not (receiver in ("config", "cfg", "self.config")
                    or receiver.startswith(("config.get(", "Configuration()"))):
                continue
            default = node.args[1].value if len(node.args) > 1 and isinstance(node.args[1], ast.Constant) else None
            key = node.args[0].value
            if keys.get(key) is None:
                keys[key] = default
    return keys


# bus topics
handled = subscriptions("service.py", "PlaybackService", "init_messagebus")
check("handled topics",
      [tuple(r[:3]) for r in table("docs/bus-api.md", "Messages that the service handles")],
      handled)
check("legacy audio topics",
      [(r[0], r[1]) for r in table("docs/audio-service.md", "Messages that it handles")],
      [(t, h) for t, _, h in subscriptions("audio.py", "AudioService", "load_services")])

# configuration keys and defaults
rows = table("docs/configuration.md", "Keys")
code = config_keys()
check("configuration keys", {part for r in rows for part in r[0].split(".")}, code)
# `lang` takes its default from an `or` expression; empty strings and dicts are no default
expected = {k: str(v).lower() if isinstance(v, bool) else "none" for k, v in code.items()}
expected["lang"] = "en-us"
check("configuration defaults",
      [(r[0], r[1]) for r in rows],
      [(r[0], expected.get(r[0].split(".")[-1], "?")) for r in rows])

# constructor parameters
for page, heading, module, cls in (
        ("docs/playback-service.md", "Use from Python", "service.py", "PlaybackService"),
        ("docs/audio-service.md", "Use from Python", "audio.py", "AudioService")):
    args = [a.arg for a in function(module, cls, "__init__").args.args[1:]]
    check(f"{cls} parameters", [r[0] for r in table(page, heading)], args)

# the queue entry and the ducking messages
unpack = next(n.targets[0] for n in ast.walk(function("playback.py", "PlaybackThread", "_play"))
              if isinstance(n, ast.Assign) and ast.unparse(n.value) == "self._now_playing")
check("queue entry", [r[0] for r in table("docs/tts.md", "The playback queue")],
      [{"data": "audio_path"}.get(e.id, e.id) for e in unpack.elts])
sent = {}
for method in ("begin_audio", "end_audio"):
    for node in ast.walk(function("playback.py", "PlaybackThread", method)):
        if isinstance(node, ast.If) and isinstance(node.test, ast.Call) and node.test.args[0].value.startswith("ocp_"):
            topic = node.body[0].value.args[0].args[0].value
            sent.setdefault(node.test.args[0].value, []).append(topic)
check("ducking", [tuple(r) for r in table("docs/tts.md", "Ducking")],
      [(key, *topics) for key, topics in sent.items()])

# the extras group and the packaged sounds
project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
extras = [re.match(r"[A-Za-z0-9_.-]+", line).group(0)
          for line in project["optional-dependencies"]["extras"]]
check("extras", [r[0] for r in table("docs/configuration.md", "What the extras group installs")], extras)
check("packaged sounds", [r[0] for r in table("docs/configuration.md", "Sound files")],
      [p.name for p in (SRC / "res" / "snd").iterdir()])

# code blocks
topics = {t for t, _, _ in handled}
blocks = {"json": 0, "python": 0}
for page in PAGES:
    for lang, body in re.findall(r"^```(json|python)\n(.*?)^```", page.read_text(), re.S | re.M):
        blocks[lang] += 1
        try:
            if lang == "json":
                json.loads(body)
            else:
                compile(body, str(page), "exec")
        except (ValueError, SyntaxError) as e:
            errors.append(f"{page.name}: bad {lang} block: {e}")
        for topic in re.findall(r'Message\("([^"]+)"', body):
            if topic not in topics:
                errors.append(f"{page.name}: example sends a topic with no handler: {topic}")
print(f"code blocks: {blocks['json']} json, {blocks['python']} python")

for error in errors:
    print(error)
print(f"differences: {len(errors)}")
sys.exit(1 if errors else 0)
