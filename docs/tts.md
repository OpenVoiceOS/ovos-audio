# TTS and the playback queue

<!-- agent-hint
covers: the TTS factory, the playback thread, queue entries, signals, ducking and mouth movements
source: ovos_audio/playback.py, ovos_audio/tts.py
generated: no
verify: python3 docs/check_examples.py
see: docs/playback-service.md, docs/transformers.md
-->

This page tells how audio goes from the TTS plugin to the speaker.

## TTS plugins

`ovos_audio.tts.TTSFactory` is a small wrapper of the factory of `ovos-plugin-manager`. It reads `tts.module` and builds that plugin. The [technical manual](https://openvoiceos.github.io/beta-technical-manual/tts-plugins/) lists TTS plugins.

## The playback queue

One `PlaybackThread` reads `TTS.queue` and plays one entry at a time. Speech and queued sounds use this queue, so they do not play at the same time. `ovos.audio.play_sound` does not use it.

A queue entry is a tuple:

```python
(audio_path, visemes, listen, tts_id, message)
```

| Item | Content |
| :--- | :--- |
| `audio_path` | The audio file |
| `visemes` | Mouth movements, or nothing |
| `listen` | Open the microphone after the audio |
| `tts_id` | Plugin, voice and language of the audio, or `sounds` for a queued sound |
| `message` | The request |

For each entry, the thread does these steps:

1. When the queue was idle before this entry, it sends `ovos.audio.output.started`.
2. It runs the [TTS transformers](transformers.md) on the file.
3. It sends `recognizer_loop:utterance_start`.
4. It plays the file and sends the mouth movements.
5. When the queue is empty, it sends `ovos.audio.output.ended`. When this last entry has `listen`, it then sends `ovos.mic.listen`.

The thread reads `listen` from the last entry only. A question that has more audio behind it in the queue does not open the microphone.

## Streaming engines

A streaming TTS plugin with `enable_streaming` can play its audio itself, while it synthesizes. That audio does not go through the queue: the plugin sends the start and end signals, and TTS transformers do not run on it.

For a streamed sentence, the plugin also sends `ovos.common_play.duck` and `ovos.common_play.unduck`, unless `tts.pulse_duck` is `true`. It does not read `ocp_cork` or `ocp_duck`. A fallback plugin reads `pulse_duck` only from its own block in `tts`.

## Ducking

These keys under `tts` control what happens to other media while the playback queue plays:

| Key | At the start of speech | At the end of speech |
| :--- | :--- | :--- |
| `ocp_cork` | `ovos.common_play.cork` | `ovos.common_play.uncork` |
| `ocp_duck` | `ovos.common_play.duck` | `ovos.common_play.unduck` |

`ocp_cork` has priority over `ocp_duck`. With `pulse_duck`, the service sends none of these messages. It starts the player with the PulseAudio role `phone`, and PulseAudio does the ducking.

The legacy audio service also lowers its own backend during speech. See [legacy audio service](audio-service.md#ducking).

## Mouth movements

When the TTS plugin gives no visemes, a grapheme-to-phoneme plugin can make them from the text. Set it with `g2p.module`:

```json
{
  "g2p": {"module": "ovos-g2p-plugin-mimic"}
}
```

`ovos-g2p-plugin-mimic` is part of the package `ovos-tts-plugin-mimic`. The thread loads the plugin at start. When the load fails, speech still plays.

---
[← Prev](playback-service.md) · [Home](index.md) · [Next →](transformers.md)
