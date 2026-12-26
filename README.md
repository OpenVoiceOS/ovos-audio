# ovos-audio

<!-- agent-hint
covers: what ovos-audio does, how to install it, how to start it, and where the pages are
source: pyproject.toml, ovos_audio/__main__.py, ovos_audio/service.py
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

`ovos-audio` is the audio output service of [OpenVoiceOS](https://github.com/OpenVoiceOS). It connects to the OVOS messagebus. It turns text into speech with a text-to-speech (TTS) plugin, and it plays speech and sounds in order. It also has a legacy media audio service that plays music and streams through backend plugins.

## Install

```bash
uv pip install --prerelease=allow "ovos-audio[extras]"
```

`--prerelease=allow` is necessary: the stable release on PyPI does not subscribe to `ovos.utterance.speak`, `ovos.audio.queue` and `ovos.audio.play_sound`, which these pages use.

The `extras` group adds TTS plugins, a dialog normalizer and media backends. [Configuration](docs/configuration.md#what-the-extras-group-installs) lists them. Without the group, install a TTS plugin yourself.

Playback needs an audio player program on the system, for example SoX (`play`), `pw-play`, `paplay`, `aplay` or `mpg123`.

## Start

Start an OVOS messagebus first. Then start the service:

```bash
ovos-audio
```

The command takes no options. To test speech, send one sentence from Python:

```python
from ovos_bus_client import Message, MessageBusClient

bus = MessageBusClient()
bus.run_in_thread()
bus.connected_event.wait()
bus.emit(Message("ovos.utterance.speak", {"utterance": "Hello from OpenVoiceOS."}))
bus.close()
```

## Configuration

The service reads `mycroft.conf`. This example selects a TTS plugin and a second plugin that speaks when the first one fails:

```json
{
  "tts": {
    "module": "ovos-tts-plugin-server",
    "fallback_module": "ovos-tts-plugin-phoonnx"
  }
}
```

The default configuration of `ovos-config` selects `ovos-tts-plugin-server`. That plugin sends the text to a TTS server over the network.

## Documentation

| Page | What you get there |
| :--- | :--- |
| [Configuration](docs/configuration.md) | Each key that the service reads, and the plugins of the `extras` group |
| [Bus API](docs/bus-api.md) | The messages that the service receives and sends |
| [Playback service](docs/playback-service.md) | Startup, fallback TTS, stop, and use from Python |
| [TTS and the playback queue](docs/tts.md) | The queue that plays speech and sounds, and audio ducking |
| [Transformers](docs/transformers.md) | Plugins that change the text before TTS or the audio after it |
| [Legacy audio service](docs/audio-service.md) | Media backends and their bus messages |
| [OVOS technical manual: audio service](https://openvoiceos.github.io/beta-technical-manual/audio-service/) | How this service fits into OpenVoiceOS |

[docs/index.md](docs/index.md) shows the path of one sentence through the service.

## Related projects

- [ovos-media](https://github.com/OpenVoiceOS/ovos-media), a separate media service that replaces the legacy audio service
- [ovos-plugin-manager](https://github.com/OpenVoiceOS/ovos-plugin-manager), which finds and loads the plugins
- [ovos-bus-client](https://github.com/OpenVoiceOS/ovos-bus-client), the messagebus client

## License

[Apache License 2.0](LICENSE).
