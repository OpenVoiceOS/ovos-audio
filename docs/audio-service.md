# Legacy audio service

<!-- agent-hint
covers: the legacy media audio service, its backends, bus messages, ducking and settings
source: ovos_audio/audio.py, ovos_audio/service.py
generated: no
verify: python3 docs/check_examples.py
see: docs/configuration.md
-->

The legacy audio service plays music and streams for requests on `mycroft.audio.service.*`. It is a separate part of `ovos-audio`: speech and sounds do not need it.

[ovos-media](https://github.com/OpenVoiceOS/ovos-media) is a separate service that replaces it. To use `ovos-media`, set `enable_old_audioservice` to `false` and run `ovos-media`. The [technical manual](https://openvoiceos.github.io/beta-technical-manual/ovos-media/) describes it.

## Backends

A backend is a plugin that plays a URI. The service finds the installed plugins of the entry point group `mycroft.plugin.audioservice`. Each block under `Audio.backends` makes one backend. The name of the block is the name of the backend:

```json
{
  "enable_old_audioservice": true,
  "Audio": {
    "default-backend": "mpv",
    "backends": {
      "mpv": {"type": "ovos_mpv", "active": true}
    }
  }
}
```

The default `mycroft.conf` of `ovos-config` has the blocks `mpv`, `vlc`, `simple` and `OCP`, and `mpv` is the default backend. Your blocks add to these.

| Package | `type` |
| :--- | :--- |
| `ovos-media-plugin-cli` | `ovos_cli` |
| `ovos-media-plugin-mpv` | `ovos_mpv` |
| `ovos-media-plugin-spotify` | `ovos_spotify` |
| `ovos-media-plugin-chromecast` | `ovos_chromecast` |
| `ovos-media-plugin-vlc` | `ovos_vlc` |

The [`extras` group](configuration.md#what-the-extras-group-installs) installs the first four.

The service also loads OCP, which has its own bus API. OCP comes from `ovos-plugin-common-play`. The service loads it when the package is installed and `disable_ocp` is `false`. See the [OCP page](https://openvoiceos.github.io/beta-technical-manual/ocp-audio-plugin/) of the manual.

## Which backend plays

When the service starts a playback, it reads the type (the scheme) of the first URI. Then it sends each URI through the stream extractors of `ovos-plugin-manager`, which turn a page address into a stream address. It selects a backend that supports the type:

1. The backend whose name is in `data.utterance`.
2. The backend of `Audio.default-backend`. When no backend has that name, the first one that loaded.
3. The first backend that supports the type, in the order in which the service loaded the backends.

When no backend supports the type, the service sends `ovos.common_play.media.state` with the state for invalid media.

## Messages that it handles

| Topic | Handler | Effect |
| :--- | :--- | :--- |
| `mycroft.audio.service.play` | `_play` | Play `data.tracks`. `data.repeat` repeats them |
| `mycroft.audio.service.queue` | `_queue` | Add `data.tracks`, or play them when no backend is active |
| `mycroft.audio.service.pause` | `_pause` | Pause |
| `mycroft.audio.service.resume` | `_resume` | Resume |
| `mycroft.audio.service.stop` | `_stop` | Stop |
| `ovos.stop` | `_stop` | Stop |
| `mycroft.audio.service.next` | `_next` | Next track |
| `mycroft.audio.service.prev` | `_prev` | Previous track |
| `mycroft.audio.service.track_info` | `_track_info` | Reply on `mycroft.audio.service.track_info_reply` |
| `mycroft.audio.service.list_backends` | `_list_backends` | Reply with each backend |
| `mycroft.audio.service.set_track_position` | `_set_track_position` | Seek to `data.position`, in milliseconds |
| `mycroft.audio.service.get_track_position` | `_get_track_position` | Reply with `position`, in milliseconds |
| `mycroft.audio.service.get_track_length` | `_get_track_length` | Reply with `length`, in milliseconds |
| `mycroft.audio.service.seek_forward` | `_seek_forward` | Seek forward `data.seconds` |
| `mycroft.audio.service.seek_backward` | `_seek_backward` | Seek backward `data.seconds` |
| `ovos.audio.output.started` | `_lower_volume_on_speak` | Lower the volume |
| `ovos.audio.output.ended` | `_restore_volume_on_speak` | Restore the volume |
| `recognizer_loop:record_begin` | `_lower_volume_on_record` | Lower the volume |
| `recognizer_loop:record_end` | `_restore_volume_after_record` | Restore the volume when no speech follows |
| `ovos.utterance.handled` | `_restore_volume_on_handled` | Restore the volume when no speech plays |

A track is a URI, or a pair of a URI and a MIME type. When the service starts a playback, it drops the MIME type. When `mycroft.audio.service.queue` adds tracks to an active backend, the backend gets them unchanged: the service runs no stream extractor and does not drop the MIME type. A stop within one second of the start of a playback has no effect.

The service ignores these messages from a session other than `default`, unless [`validate_source`](playback-service.md#use-from-python) is `False`.

It also sends `mycroft.audio.playing_track` for each next track, `mycroft.audio.queue_end` after the last one, and `mycroft.stop.handled` after it stops a backend.

## Ducking

The service lowers the volume of the active backend during speech and during a recording. After a recording, it waits eight seconds for speech. When none comes, it restores the volume.

## Use from Python

```python
AudioService(bus, autoload=True, disable_ocp=False, validate_source=True)
```

| Parameter | Effect |
| :--- | :--- |
| `bus` | Bus client |
| `autoload` | Load the backends in the constructor |
| `disable_ocp` | Do not load OCP |
| `validate_source` | Handle only the session `default` |

`wait_for_load()` returns `True` when the backends are loaded. It waits for at most 180 seconds.

[Issue 86](https://github.com/OpenVoiceOS/ovos-audio/issues/86) reports tracks that end early with the VLC and mpv backends.

---
[← Prev](transformers.md) · [Home](index.md)
