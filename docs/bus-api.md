# Bus API

<!-- agent-hint
covers: the bus messages that ovos-audio receives and sends, session rules, stop and remote rendering
source: ovos_audio/service.py, ovos_audio/playback.py
generated: no
verify: python3 docs/check_examples.py
see: docs/audio-service.md, docs/playback-service.md
-->

This page is for a developer who sends requests to `ovos-audio` or waits for its signals. The messages of the legacy media backends are on the [legacy audio service](audio-service.md) page.

## Sessions

By default, the service plays audio only for the session `default`, which is the local device. It ignores `ovos.utterance.speak`, `ovos.audio.queue` and `ovos.audio.play_sound` from any other session. A remote client asks for the audio with `ovos.utterance.speak.b64`.

## Legacy names

The service subscribes to the `ovos.*` names. `ovos-bus-client` translates a legacy name to the `ovos.*` name, so a sender of a legacy name works. In the other direction, it also sends a signal of the service on the legacy name, when the signal has one. The environment variables `OVOS_BUS_MODERNIZE=false` and `OVOS_BUS_EMIT_LEGACY=false` turn these two translations off.

## Messages that the service handles

| Topic | Legacy name | Handler |
| :--- | :--- | :--- |
| `ovos.utterance.speak` | `speak` | `handle_speak` |
| `ovos.utterance.speak.b64` | `speak:b64_audio` | `handle_b64_audio` |
| `ovos.audio.queue` | `mycroft.audio.queue` | `handle_queue_audio` |
| `ovos.audio.play_sound` | `mycroft.audio.play_sound` | `handle_instant_play` |
| `ovos.audio.stop` | `mycroft.audio.speech.stop` | `handle_stop` |
| `ovos.stop` | `mycroft.stop` | `handle_stop` |
| `ovos.audio.is_speaking` | `mycroft.audio.speak.status` | `handle_speak_status` |
| `ovos.languages.tts` | none | `handle_get_languages_tts` |
| `opm.tts.query` | none | `handle_opm_tts_query` |
| `opm.g2p.query` | none | `handle_opm_g2p_query` |
| `opm.audio.query` | none | `handle_opm_audio_query` |

### Data of each request

| Topic | Fields in `data` |
| :--- | :--- |
| `ovos.utterance.speak` | `utterance` (required), `expect_response` |
| `ovos.utterance.speak.b64` | `utterance` (required), `listen` |
| `ovos.audio.queue` | `uri` or `binary_data`, `audio_ext`, `viseme`, `listen` |
| `ovos.audio.play_sound` | `uri` or `binary_data`, `audio_ext`, `force_unmute` |

`binary_data` is the audio as a hex string. `audio_ext` is its file type, and the default is `wav`. `ovos.audio.queue` also accepts `filename` in the place of `uri`.

The text of a speech request can hold SSML. The TTS plugin removes the tags that it does not support.

## Messages that the service sends

| Topic | When |
| :--- | :--- |
| `ovos.audio.output.started` | The playback queue starts to play |
| `ovos.audio.output.ended` | The playback queue has no more audio |
| `ovos.mic.listen` | After the last audio, when its request asked to listen |
| `recognizer_loop:utterance_start` | Each queue entry starts. `data.duration` holds its length in seconds, when the service can read it |
| `ovos.audio.speech` | Reply to `ovos.utterance.speak.b64` |
| `ovos.audio.is_speaking` | Reply to a status request, with `{"speaking": true}` or `false` |
| `ovos.audio.play_sound.response` | The sound of `ovos.audio.play_sound` ended |
| `mycroft.stop.handled` | A stop found audio that played or a request that waited |
| `ovos.common_play.cork`, `ovos.common_play.uncork` | Around queue playback, with `tts.ocp_cork` |
| `ovos.common_play.duck`, `ovos.common_play.unduck` | Around queue playback, with `tts.ocp_duck`. A [streaming engine](tts.md#streaming-engines) also sends them around a stream |

The reply to a status request uses the request topic. The service also sends it on `mycroft.audio.is_speaking`. The reply to `ovos.audio.play_sound` also goes out as `mycroft.audio.play_sound.response`.

`ovos.languages.tts`, `opm.tts.query` and `opm.g2p.query` get a `.response` message. The reply to `ovos.languages.tts` holds `langs`. The two `opm` replies hold `plugins`, `langs`, `configs` and `options`. `opm.audio.query` is deprecated, and its reply is empty.

## Instant sounds

`ovos.audio.play_sound` does not use the queue. The sound can play over speech, and a stop does not interrupt it.

With `force_unmute`, the service reads the volume with `mycroft.volume.get`. When the volume is zero, the service asks for 80 percent. When the volume is above zero, it unmutes a muted device. After the sound, it restores the earlier state. The volume plugins read the request for 80 percent as full volume: [issue 289](https://github.com/OpenVoiceOS/ovos-audio/issues/289).

## Remote rendering

`ovos.utterance.speak.b64` makes the audio and plays nothing. The service answers with `ovos.audio.speech`:

| Field | Value |
| :--- | :--- |
| `audio` | The audio file as base64 |
| `listen` | The `listen` value of the request |
| `tts_id` | The name of the TTS plugin |
| `utterance` | The text of the request |

With `listen`, the service sends `ovos.mic.listen` after the reply.

This path has limits:

- It runs no dialog transformer and no TTS transformer: [issue 272](https://github.com/OpenVoiceOS/ovos-audio/issues/272).
- A synthesis error gives no reply and uses no fallback plugin: [issue 273](https://github.com/OpenVoiceOS/ovos-audio/issues/273).
- A HiveMind client does not get the reply: [issue 290](https://github.com/OpenVoiceOS/ovos-audio/issues/290).

## Stop

A stop on `ovos.stop` or `ovos.audio.stop` does these things when audio plays or a request waits:

- It stops the playback and empties the queue.
- It drops each speech request and queued sound that arrived before the stop and did not play.
- It sends `mycroft.stop.handled` with `{"by": "TTS"}`.

For a dropped request, the service sends no `ovos.mic.listen`. It sends `ovos.audio.output.ended` when no other audio plays or waits, so a sender that waits for the end continues.

A stop of the audio that plays does not cancel its listen signal. When that audio is the last audio of a request that asked to listen, the service sends `ovos.mic.listen` after the stop. [Issue 294](https://github.com/OpenVoiceOS/ovos-audio/issues/294) covers this.

A stop does not end the audio that a TTS engine streams (`enable_streaming`). The engine plays the text to the end. Then it opens the microphone, when the request asked to listen. See [streaming engines](tts.md#streaming-engines). [Issue 295](https://github.com/OpenVoiceOS/ovos-audio/issues/295) covers this.

A request that arrives after the stop plays. A stop has an effect on all sessions: [issue 265](https://github.com/OpenVoiceOS/ovos-audio/issues/265).

A skill that sends a stop after its confirmation sentence can lose that sentence: [ovos-workshop issue 778](https://github.com/OpenVoiceOS/ovos-workshop/issues/778).

## Failures

When synthesis fails and no fallback plugin speaks, the service logs the error. It sends no end signal. [Issue 286](https://github.com/OpenVoiceOS/ovos-audio/issues/286) covers this.

A streaming TTS engine sends its own start and end signals. Some of its failures send no end signal: [issue 293](https://github.com/OpenVoiceOS/ovos-audio/issues/293).

## Status requests

The service answers `mycroft.audio.is_alive` and `mycroft.audio.is_ready`. It is ready when a TTS engine loaded.

## Package installation

The service handles `ovos.pip.install` and `ovos.pip.uninstall`, with a list of names in `data.packages`. Set `data.service_name` to `ovos_audio` to address this service only. A request without a service name reaches each service that has an installer.

The key `skills.installer.allow_pip` must be `true`. The reply is `ovos.pip.install.complete` or `ovos.pip.install.failed`, and the same pair for `uninstall`.

---
[← Prev](configuration.md) · [Home](index.md) · [Next →](playback-service.md)
