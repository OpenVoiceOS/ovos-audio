# Transformers

<!-- agent-hint
covers: how to enable dialog and TTS transformers, their order and which requests they see
source: ovos_audio/transformers.py, ovos_audio/service.py, ovos_audio/playback.py
generated: no
verify: python3 docs/check_examples.py
see: docs/configuration.md
-->

A transformer is a plugin that changes a reply before the user hears it. A dialog transformer changes the text before TTS. A TTS transformer changes the audio file after TTS.

## Enable a plugin

The service loads a plugin only when the configuration names it. Install the plugin, then add its name to the section of its kind:

```json
{
  "dialog_transformers": {
    "ovos-dialog-normalizer-plugin": {}
  }
}
```

`ovos-dialog-normalizer-plugin` writes numbers and symbols as words. The `extras` group installs it.

| Section | Entry point group | Changes |
| :--- | :--- | :--- |
| `dialog_transformers` | `opm.transformer.dialog` | The text before TTS |
| `tts_transformers` | `opm.transformer.tts` | The audio file before playback |

`"active": false` in the block of a plugin turns it off. Restart the service after a change: [issue 118](https://github.com/OpenVoiceOS/ovos-audio/issues/118).

## Order

Plugins run in the order of their priority, lowest number first. The output of one plugin is the input of the next one. A list in `order` replaces the priorities. The service then runs only the plugins of the list, in that order.

```json
{
  "dialog_transformers": {
    "order": ["ovos-dialog-normalizer-plugin"]
  }
}
```

An error in a plugin is logged, and the next plugin runs.

A plugin that sets `canceled` and `cancel_reason` in the context stops the chain. `ovos-audio` still speaks the text.

## Which requests they see

Dialog transformers run for `ovos.utterance.speak` when the request names a skill in `data.meta.skill` or `context.skill_id`. They do not run for the skills in `dialog_transformers.blacklisted_skills`. Without this key, the list holds `skill-ovos-icanhazdadjokes.openvoiceos`.

TTS transformers run on each entry of the [playback queue](tts.md), queued sounds included.

Neither kind runs for `ovos.utterance.speak.b64`: [issue 272](https://github.com/OpenVoiceOS/ovos-audio/issues/272).

A plugin that translates sets the language of its text in `session.lang` of the context that it returns. The service then copies this language to `data.lang` of the request.

## Rewrite with a language model

The package `ovos-openai-plugin` has the dialog transformer `ovos-dialog-transformer-openai-plugin`. It sends the text to an OpenAI compatible API and speaks the answer. It needs `rewrite_prompt`, and the settings of the API such as `key`, `model` and `api_url`.

```json
{
  "dialog_transformers": {
    "ovos-dialog-transformer-openai-plugin": {
      "key": "sk-xxxx",
      "rewrite_prompt": "rewrite the text as if you were explaining it to a 5-year-old"
    }
  }
}
```

The manual pages on [dialog transformers](https://openvoiceos.github.io/beta-technical-manual/dialog-transformers/) and [TTS transformers](https://openvoiceos.github.io/beta-technical-manual/tts-transformers/) tell how to write a plugin.

---
[← Prev](tts.md) · [Home](index.md) · [Next →](audio-service.md)
