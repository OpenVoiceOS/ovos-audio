# PlaybackService

**Module:** `ovos_audio.service.PlaybackService`

`PlaybackService` is the top-level daemon for `ovos-audio`. It is a `Thread` subclass that:

1. Initialises the TTS plugin and optionally the fallback TTS
2. Starts the `PlaybackThread` for queued audio output
3. Initialises `DialogTransformersService` for pre-TTS text rewriting
4. Optionally starts the legacy `AudioService` for media playback backends
5. Registers all bus event handlers

---

## Constructor

```python
PlaybackService(
    ready_hook=on_ready,
    error_hook=on_error,
    stopping_hook=on_stopping,
    alive_hook=on_alive,
    started_hook=on_started,
    watchdog=lambda: None,
    bus=None,
    disable_ocp=None,
    validate_source=True,
    tts=None,
    disable_fallback=False
)
```

| Parameter | Description |
|---|---|
| `bus` | `MessageBusClient` instance. Created automatically if `None` |
| `disable_ocp` | Disable OCP inside `AudioService`. Reads `disable_ocp` from config if `None` |
| `validate_source` | If `True`, only handle audio from sessions with `session_id == "default"` (local mic only) |

| Parameter | Description |
|---|---|
| `tts` | Pre-created `TTS` instance. If provided, auto-reload on config change is disabled |
| `disable_fallback` | If `True`, never load or use the fallback TTS plugin |

`ProcessStatus` lifecycle hook parameters (`ready_hook`, etc.) follow the standard OVOS process status pattern.

---

## TTS Loading and Reload

On startup, `_maybe_reload_tts()` is called to load the configured TTS plugin. It is also registered as a config watcher so it fires whenever `mycroft.conf` changes.

```python
# In mycroft.conf
{
  "tts": {
    "module": "ovos-tts-plugin-mimic3",
    "ovos-tts-plugin-mimic3": { ... },
    "fallback_module": "ovos-tts-plugin-server",
    "preload_fallback": true
  }
}
```

Reload happens only when the config hash for the plugin's section changes. The old TTS instance is shut down before the new one is created.

---

## Fallback TTS

If the primary TTS plugin raises an exception during `execute_tts()`, `execute_fallback_tts()` is called.

The fallback TTS is:
- Loaded at startup if `preload_fallback: true` (default) and `fallback_module` is set
- Lazy-loaded on first failure otherwise
- Skipped if `disable_fallback=True` or if `fallback_module` equals `module`

When no engine can speak, the turn still ends. After the audio that is already in the queue, the `PlaybackThread` emits `ovos.audio.output.ended`, then `ovos.mic.listen` when the request had `expect_response`. When audio of an earlier request plays first, `ovos.audio.output.ended` carries the session of that audio, and a question in that audio still opens the microphone. It emits no `ovos.audio.output.started` when no audio of the request played. If a part of the utterance played and its end signal is already sent, the thread does not send it again. For an engine that streams its audio (`enable_streaming`), the callbacks of the engine send the start and end signals, and the `PlaybackThread` sends none. When such an engine fails before its player starts, no end signal goes out.

---

## Key Methods

### `handle_speak(message)`

Handles the `speak` bus event. Flow:

1. Record the stop generation that is current on arrival, before the wait for `playback_lock`
2. Acquire `playback_lock`
3. Drop the request if a stop arrived since step 1 (see `handle_stop`)
4. Extract `utterance` and `session` from the message
5. Run `DialogTransformersService.transform()` to optionally rewrite the text
6. Drop the request again if a stop arrived since step 1
7. Call `execute_tts(utterance, session_id, listen, message)`
8. If a stop arrived during synthesis, clear the playback queue and drop the request
9. Report timing metrics

### `execute_tts(utterance, ident, listen, message)`

Calls `tts.execute()` with the utterance. On failure, falls back to `execute_fallback_tts()`.

### `handle_queue_audio(message)`

Queues a sound file or binary audio blob for playback in the TTS thread (serialised with speech). A stop drops a sound that arrived before it and did not play yet, in the same way as for speech. Accepts:
- `uri`: file path or resource URI
- `binary_data`: hex-encoded byte string with optional `audio_ext`

### `handle_instant_play(message)`

Plays a sound immediately, bypassing the TTS queue. Supports optional volume-restore logic via `force_unmute`.

### `handle_b64_audio(message)`

Synthesizes an utterance and returns the audio base64-encoded on the bus instead of playing it. Useful for remote TTS integrations.

The `utterance` can contain SSML, the same as on `speak`.

When the main TTS fails, the fallback TTS synthesizes the utterance. When no engine can synthesize it, the reply has `audio` set to `null`, the same as the reply of the HiveMind audio protocol. With `listen`, `ovos.mic.listen` follows the reply in both cases.

### `handle_stop(message)`

Stops speech on `ovos.stop` and on `ovos.audio.stop` (legacy `mycroft.audio.speech.stop`). A stop applies to all sessions.

Each stop increments a stop generation counter. A `speak` or `ovos.audio.queue` request that arrived under an older generation and has not played yet is dropped. This includes a request that waits for `playback_lock` and a request in synthesis. Speech that arrives after the stop plays normally. The bus runs each handler on its own pool thread, so a request records its generation when its handler starts. A request whose handler starts after a later stop on the wire can read the newer generation and play.

A stop that arrives after a `speak` drops that speech, also when the speech is the confirmation that a stopped skill speaks. The sender thus sends its stop before the confirmation and none after it. `ovos-core` does so for a targeted stop from 3.7.14a1. From `ovos-workshop` 9.10.11a1, a `killable_intent` handler sends no speech stop for `ovos.stop`, and none for a targeted stop when it received the `ovos.audio.stop` of the same utterance. With an older release of one of them, a skill that is stopped while it speaks can lose its confirmation. `OVOSSkill.send_stop_signal` sends a second speech stop 0.5 s after the first, so a skill that calls it can lose the speech that follows (OpenVoiceOS/ovos-workshop#778).

When audio plays, or when a request is waiting or in synthesis, the stop clears the `PlaybackThread` queue and emits `mycroft.stop.handled`. When nothing is pending, the stop does nothing and emits nothing.

A dropped request queues no audio, so the `PlaybackThread` emits no end signal for it. When no audio plays and none waits in the queue, the service emits `ovos.audio.output.ended` for the dropped message, so that a sender that waits for the end of speech continues. It never emits `ovos.mic.listen` for a dropped request, also when the request had `expect_response`. When audio still plays or waits, the `PlaybackThread` emits the end signal when the queue is empty.

A stop cancels the request that holds `playback_lock`, when that request arrived before the stop: the `PlaybackThread` discards every audio entry that this request queues, also an entry that arrives after the stop. The entry carries the request message, so the decision does not depend on the service state when the thread takes the entry. The thread does not play a discarded entry, and it emits no start signal and no `ovos.mic.listen` for it. When an earlier entry of the same request started to play and its end signal is not sent yet, the thread sends it when it discards the last entry. An entry that started to play before the stop arrived is stopped by the queue clear, as for any speech that plays. The thread identifies a request by its message object, not by the content of the message: a `Message` compares and hashes by content, and the TTS template of ovos-plugin-manager changes `data["utterance"]` for each sentence. Thus the TTS plugin must queue the message object that it received, and it can change the content.

---

## `@require_default_session()`

A decorator defined in `ovos_audio.utils` that guards bus handlers: if `validate_source=True`, only messages from `session_id == "default"` (the local mic) are processed. Messages from remote satellites or HiveMind nodes are silently ignored.

---

## ProcessStatus

`PlaybackService` uses `ProcessStatus('audio', ...)` to track and broadcast its lifecycle state. Transitions:

| State | When |
|---|---|
| `started` | Constructor finished |
| `alive` | `run()` called |
| `ready` | TTS is loaded |

| State | When |
|---|---|
| `error` | TTS failed to load |
| `stopping` | `shutdown()` called |

---

## Bus Events Handled

| Event | Handler | Description |
|---|---|---|
| `speak` | `handle_speak` | Synthesize and play TTS (legacy topic) |
| `ovos.utterance.speak` | `handle_speak` | Spec-named NL response topic (OVOS-PIPELINE-1 §9.6) |
| `speak:b64_audio` | `handle_b64_audio` | Synthesize and return as base64 |
| `mycroft.stop` | `handle_stop` | Stop current TTS playback (legacy topic) |

| Event | Handler | Description |
|---|---|---|
| `ovos.stop` | `handle_stop` | Universal stop broadcast (OVOS-STOP-1 §5.3) |
| `mycroft.audio.speech.stop` | `handle_stop` | Stop current TTS playback |
| `mycroft.audio.speak.status` | `handle_speak_status` | Reply with `{"speaking": bool}` |
| `mycroft.audio.queue` | `handle_queue_audio` | Queue sound file in TTS thread |

| Event | Handler | Description |
|---|---|---|
| `mycroft.audio.play_sound` | `handle_instant_play` | Play sound immediately |
| `ovos.languages.tts` | `handle_get_languages_tts` | Reply with supported TTS languages |
| `opm.tts.query` | `handle_opm_tts_query` | Reply with TTS plugin metadata |
| `opm.g2p.query` | `handle_opm_g2p_query` | Reply with G2P plugin metadata |
| `opm.audio.query` | `handle_opm_audio_query` | Deprecated. Returns empty response |

## Bus Events Emitted

| Event | When |
|---|---|
| `mycroft.stop.handled` | After a stop that found audio playing or a request pending |
| `ovos.audio.output.ended` | Also for a request that a stop dropped, when no audio plays or waits |
| `mycroft.audio.is_speaking` | In reply to `mycroft.audio.speak.status` |

## Spec conformance

The service subscribes to **both** the spec-named topics and their legacy equivalents so
the two co-exist during the transition:

| Spec | Section | Spec topic | Legacy topic | Handler |
|---|---|---|---|---|
| OVOS-PIPELINE-1 | §9.6 | `ovos.utterance.speak` | `speak` | `handle_speak` |
| OVOS-STOP-1 | §5.3 | `ovos.stop` | `mycroft.stop` | `handle_stop` |

`ovos.utterance.speak` is the spec name for the natural-language response topic. `ovos.stop`
is the universal stop broadcast: per OVOS-STOP-1 §5.3 a non-skill component with
user-visible activity MUST cease on it. The legacy `AudioService` (media backends) mirrors
the same `ovos.stop` subscription. See [audio-service.md](audio-service.md).

---
[Home](index.md) · [tts.md →](tts.md)
