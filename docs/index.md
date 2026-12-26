# ovos-audio documentation

<!-- agent-hint
covers: the path of a sentence through ovos-audio, a first bus request and the list of pages
source: ovos_audio/service.py, ovos_audio/playback.py
generated: no
verify: python3 docs/check_examples.py
see: README.md
-->

`ovos-audio` gives an OpenVoiceOS assistant its voice: a bus message goes in, and sound comes out.

```mermaid
flowchart LR
    S["ovos.utterance.speak"] --> D[dialog transformers]
    D --> T[TTS plugin]
    T --> Q[playback queue]
    A["ovos.audio.queue"] --> Q
    Q --> X[TTS transformers]
    X --> P[audio player]
    I["ovos.audio.play_sound"] --> P
```

## Quickstart

Install and start the service as the [README](../README.md) shows. Then ask it to play one of its own sounds. This request needs no TTS plugin:

```python
from ovos_bus_client import Message, MessageBusClient

bus = MessageBusClient()
bus.run_in_thread()
bus.connected_event.wait()
reply = bus.wait_for_response(
    Message("ovos.audio.play_sound", {"uri": "snd/acknowledge.mp3"}), timeout=10)
print("played" if reply else "no reply")
bus.close()
```

## Pages

| Page | What you get there |
| :--- | :--- |
| [Configuration](configuration.md) | Set the TTS plugin, the fallback, the players and the other keys |
| [Bus API](bus-api.md) | Send a request to the service, and read its signals |
| [Playback service](playback-service.md) | Learn what happens from a request to the queue, and run the service from Python |
| [TTS and the playback queue](tts.md) | Learn how audio plays, and how the service lowers other media |
| [Transformers](transformers.md) | Change the text before TTS, or the audio after it |
| [Legacy audio service](audio-service.md) | Play music and streams through backend plugins |
