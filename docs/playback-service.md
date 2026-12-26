# Playback service

<!-- agent-hint
covers: startup, the path of a speech request, TTS loading and fallback, status and use from Python
source: ovos_audio/service.py, ovos_audio/__main__.py
generated: no
verify: python3 docs/check_examples.py
see: docs/bus-api.md, docs/tts.md
-->

`PlaybackService` in `ovos_audio/service.py` is the service that the `ovos-audio` command runs. This page tells what it does with a request, and how to run it from Python.

## Startup

The service does these steps:

1. It connects to the messagebus and subscribes to its [topics](bus-api.md).
2. It loads the dialog transformers.
3. It starts the playback thread, which loads the TTS transformers.
4. It loads the TTS plugin, then the fallback plugin.
5. It loads the [legacy audio service](audio-service.md), when `enable_old_audioservice` is `true`.

## The path of a speech request

The service synthesizes one `ovos.utterance.speak` request at a time. For each request:

1. It waits for the request before it to finish.
2. It runs the [dialog transformers](transformers.md), when the request names a skill in `data.meta.skill` or `context.skill_id`.
3. It gives the text to the TTS plugin. The plugin synthesizes the audio and puts it in the [playback queue](tts.md).

The TTS plugin takes the language from the session of the message. After a translation by a dialog transformer, the plugin can get the language of the original text: [issue 284](https://github.com/OpenVoiceOS/ovos-audio/issues/284).

A [stop](bus-api.md#stop) that arrives during these steps drops the request. It does not end audio that a [streaming engine](tts.md#streaming-engines) plays: [issue 295](https://github.com/OpenVoiceOS/ovos-audio/issues/295).

## Fallback TTS

The fallback plugin speaks when the main plugin raises an error during synthesis. Set it with `tts.fallback_module`. It gets the full text of the request, so a user can hear a part two times: [issue 287](https://github.com/OpenVoiceOS/ovos-audio/issues/287).

With `preload_fallback` set to `true`, the service loads the fallback plugin at start. It does not preload a fallback that has the same name as the main plugin. With `false`, it loads the fallback at the first failure.

The fallback covers synthesis errors only. When the main plugin fails to load at start, the service reports an error. It then has no TTS engine, does not use the fallback and does not watch the configuration. Correct the configuration and restart the service.

When only the preloaded fallback plugin fails to load, the service reports an error. It then becomes ready with the main plugin. It does not watch the configuration in this case.

## Status

| State | When |
| :--- | :--- |
| started | The constructor begins |
| alive | The service thread runs |
| ready | A TTS engine loaded |
| error | The main TTS plugin or the preloaded fallback plugin did not load |
| stopping | `shutdown()` runs |

## Use from Python

```python
from ovos_audio.service import PlaybackService
from ovos_utils import wait_for_exit_signal

service = PlaybackService(disable_ocp=True)
service.daemon = True
service.start()
wait_for_exit_signal()
service.shutdown()
```

| Parameter | Default | Effect |
| :--- | :--- | :--- |
| `ready_hook` | log line | Called when the state is ready |
| `error_hook` | log line | Called with the error |
| `stopping_hook` | log line | Called at shutdown |
| `alive_hook` | log line | Called when the thread runs |
| `started_hook` | log line | Called when the constructor begins |
| `watchdog` | empty function | Accepted and not used |
| `bus` | `None` | Bus client. With `None`, the service makes a `MessageBusClient` |
| `disable_ocp` | `None` | With `None`, the service reads `disable_ocp` from the configuration |
| `validate_source` | `True` | Play only requests of the session `default` |
| `tts` | `None` | A TTS engine that you made |
| `disable_fallback` | `False` | Do not load the fallback plugin at start |

With `tts`, the service builds no engine, reloads nothing and uses no fallback plugin. It does not call `init` on your engine. Call `service.tts.init(service.bus, service.playback_thread)` before the first request.

With `disable_fallback=True`, the service still loads the fallback plugin when the main plugin fails and `tts.fallback_module` is set.

---
[← Prev](bus-api.md) · [Home](index.md) · [Next →](tts.md)
