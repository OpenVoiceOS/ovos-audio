# Configuration

<!-- agent-hint
covers: the mycroft.conf keys that ovos-audio reads, sound files, players and the extras group
source: ovos_audio/service.py, ovos_audio/playback.py, ovos_audio/audio.py, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: docs/playback-service.md, docs/audio-service.md
-->

This page lists the settings of `ovos-audio`. The service reads them from `mycroft.conf` through `ovos-config`.

## Example

```json
{
  "tts": {
    "module": "ovos-tts-plugin-server",
    "fallback_module": "ovos-tts-plugin-phoonnx",
    "preload_fallback": true,
    "ocp_duck": true
  },
  "enable_old_audioservice": true,
  "disable_ocp": false
}
```

Put the settings of a TTS plugin in a block under `tts`, with the name of the plugin as the key. The documentation of the plugin lists its settings.

## Keys

The default is the value that the code of this repository uses when the key is not set. `none` means that the code gives no default.

| Key | Default | Effect |
| :--- | :--- | :--- |
| `tts.module` | none | Name of the TTS plugin |
| `tts.fallback_module` | none | Name of the TTS plugin that speaks when the main plugin fails |
| `tts.preload_fallback` | `true` | Load the fallback plugin at start, not at the first failure |
| `tts.pulse_duck` | none | `true`: let PulseAudio duck other media, and send no OCP message |
| `tts.ocp_cork` | `false` | `true`: pause OCP media during speech |
| `tts.ocp_duck` | `false` | `true`: lower OCP media during speech. `ocp_cork` has priority |
| `g2p.module` | none | Grapheme-to-phoneme plugin for mouth movements |
| `lang` | `en-us` | Language in the reply to `ovos.languages.tts` when the TTS plugin lists none |
| `enable_old_audioservice` | `true` | Load the [legacy audio service](audio-service.md) |
| `disable_ocp` | `false` | `true`: do not load OCP in the legacy audio service |
| `Audio.default-backend` | none | Name of the preferred legacy backend |
| `Audio.backends.OCP` | none | Settings for OCP |

`Audio.backends` also holds one block for each legacy backend. The keys `dialog_transformers` and `tts_transformers` are on the [transformers](transformers.md) page.

The audio that a [streaming TTS engine](tts.md#streaming-engines) plays does not follow `ocp_cork` or `ocp_duck`.

The default `mycroft.conf` of `ovos-config` sets `tts.module` to `ovos-tts-plugin-server` and sets no fallback plugin.

## Changes while the service runs

The service builds the TTS engine again when `tts.module` or the block of that plugin changes. It does the same for a preloaded fallback plugin. The shutdown of the old engine also stops the playback thread. Speech and queued sounds then do not play. Restart the service after one of these changes. [Issue 296](https://github.com/OpenVoiceOS/ovos-audio/issues/296) covers this.

It reads `pulse_duck`, `ocp_cork` and `ocp_duck` for each playback. It reads `g2p`, the `Audio` section, `enable_old_audioservice`, `disable_ocp` and the transformer sections at start only. Restart the service after you change one of them. [Issue 118](https://github.com/OpenVoiceOS/ovos-audio/issues/118) covers the transformer sections.

## Sound files

The `uri` of a request is a file path. The service does not accept a scheme such as `file://` or `http://`. A path that starts with `snd/` names a file of this package first. These files are in the package:

| Packaged file |
| :--- |
| `acknowledge.mp3` |
| `blop-mark-diangelo.wav` |
| `error.mp3` |
| `start_listening.wav` |

For any other path, `ovos-utils` looks for a file at that path, then in `~/.mycroft`, then in the `data_dir` folder, then in its own resources. Last, it looks in the resources of `ovos-workshop`, `ovos-gui` and a `mycroft` package, when they are installed. The service logs a warning and plays nothing when it finds no file.

## Audio players

`ovos-utils` selects the player program. These keys set the command, with `%1` in the place of the file. Without them, `ovos-utils` uses a player that it finds on the system.

| Key | File type |
| :--- | :--- |
| `play_wav_cmdline` | WAV |
| `play_mp3_cmdline` | MP3 |
| `play_ogg_cmdline` | OGG |

```json
{
  "play_wav_cmdline": "paplay %1 --stream-name=mycroft-voice"
}
```

## Plugin installation over the bus

The service can install Python packages into its own environment on request. The key `skills.installer.allow_pip` controls this, and it must be `true`. See [Bus API](bus-api.md#package-installation).

## What the extras group installs

| Package | Use |
| :--- | :--- |
| `ovos-dialog-normalizer-plugin` | Dialog transformer that writes numbers and symbols as words |
| `ovos-tts-plugin-server` | TTS through a TTS server |
| `phoonnx` | TTS on the device (`ovos-tts-plugin-phoonnx`) |
| `ovos-media-plugin-cli` | Legacy backend that uses a command line player |
| `ovos-media-plugin-mpv` | Legacy backend that uses mpv |
| `ovos-media-plugin-spotify` | Legacy backend for Spotify |
| `ovos-media-plugin-chromecast` | Legacy backend for Chromecast |
| `ovos_plugin_common_play` | OCP, with its stream extractors |

The group installs the plugins. It does not enable the dialog normalizer: add it to `dialog_transformers`. The group does not hold `ovos-media-plugin-vlc`, because its libvlc binding has a GPL or LGPL license. Install that package yourself if you want VLC.

---
[Home](index.md) · [Next →](bus-api.md)
