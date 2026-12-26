# Changelog

## [2.3.6a2](https://github.com/OpenVoiceOS/ovos-audio/tree/2.3.6a2) (2026-12-26)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.3.6a1...2.3.6a2)

**Merged pull requests:**

- docs: rewrite the README and add a docs folder [\#297](https://github.com/OpenVoiceOS/ovos-audio/pull/297) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [2.3.6a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.3.6a1) (2026-12-23)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.3.5a1...2.3.6a1)

**Merged pull requests:**

- fix: a translated dialog has the language of its new text in data.lang [\#282](https://github.com/OpenVoiceOS/ovos-audio/pull/282) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [2.3.5a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.3.5a1) (2026-12-23)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.3.4a2...2.3.5a1)

**Closed issues:**

- A track callback that arrives after a stop raises AttributeError and ends the thread of the player [\#277](https://github.com/OpenVoiceOS/ovos-audio/issues/277)

**Merged pull requests:**

- fix: ignore a stopped player in the track callback [\#280](https://github.com/OpenVoiceOS/ovos-audio/pull/280) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [2.3.4a2](https://github.com/OpenVoiceOS/ovos-audio/tree/2.3.4a2) (2026-12-23)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.3.4a1...2.3.4a2)

**Merged pull requests:**

- refactor: legibility pass on service, audio and playback [\#258](https://github.com/OpenVoiceOS/ovos-audio/pull/258) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [2.3.4a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.3.4a1) (2026-12-22)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.3.3a1...2.3.4a1)

**Merged pull requests:**

- fix: require Python 3.11 and stop installing on Python 3.10 [\#278](https://github.com/OpenVoiceOS/ovos-audio/pull/278) ([openvoiceos-bot](https://github.com/openvoiceos-bot))
- ci: publish the alpha when a fork pull request is merged [\#276](https://github.com/OpenVoiceOS/ovos-audio/pull/276) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [2.3.3a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.3.3a1) (2026-12-22)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.3.2a3...2.3.3a1)

## [2.3.2a3](https://github.com/OpenVoiceOS/ovos-audio/tree/2.3.2a3) (2026-12-22)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.3.2a2...2.3.2a3)

**Merged pull requests:**

- fix: raise ovos-dialog-normalizer-plugin extras floor to \>=0.1.0a1 [\#271](https://github.com/OpenVoiceOS/ovos-audio/pull/271) ([openvoiceos-bot](https://github.com/openvoiceos-bot))
- test: cover SSML filtering on speak path [\#270](https://github.com/OpenVoiceOS/ovos-audio/pull/270) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [2.3.2a2](https://github.com/OpenVoiceOS/ovos-audio/tree/2.3.2a2) (2026-12-06)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.3.2a1...2.3.2a2)

**Merged pull requests:**

- test: a stop after the confirmation drops it, by design [\#268](https://github.com/OpenVoiceOS/ovos-audio/pull/268) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [2.3.2a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.3.2a1) (2026-12-06)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.3.1a3...2.3.2a1)

**Closed issues:**

- Speech queued before a stop can still play after it [\#214](https://github.com/OpenVoiceOS/ovos-audio/issues/214)
- TestLegacy: SimpleOldAudioService has no attribute 'meta' under ovos-plugin-manager 2.12.1a1 [\#200](https://github.com/OpenVoiceOS/ovos-audio/issues/200)

**Merged pull requests:**

- fix: a stop drops speech that arrived before it [\#264](https://github.com/OpenVoiceOS/ovos-audio/pull/264) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [2.3.1a3](https://github.com/OpenVoiceOS/ovos-audio/tree/2.3.1a3) (2026-12-05)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.3.1a2...2.3.1a3)

**Merged pull requests:**

- chore: stop tracking uv.lock [\#262](https://github.com/OpenVoiceOS/ovos-audio/pull/262) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [2.3.1a2](https://github.com/OpenVoiceOS/ovos-audio/tree/2.3.1a2) (2026-12-03)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.3.1a1...2.3.1a2)

**Merged pull requests:**

- ci: install the extras with ovos-plugin-manager 3 [\#257](https://github.com/OpenVoiceOS/ovos-audio/pull/257) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [2.3.1a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.3.1a1) (2026-11-27)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.3.0a1...2.3.1a1)

**Merged pull requests:**

- fix: b64 path handles SSML in utterance, drop utterance\_ssml [\#255](https://github.com/OpenVoiceOS/ovos-audio/pull/255) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [2.3.0a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.3.0a1) (2026-11-27)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.12a1...2.3.0a1)

**Merged pull requests:**

- feat: optional utterance\_ssml on ovos.utterance.speak.b64 [\#253](https://github.com/OpenVoiceOS/ovos-audio/pull/253) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [2.2.12a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.12a1) (2026-11-27)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.11a2...2.2.12a1)

**Closed issues:**

- Test extra pins ovos-audio-plugin-simple, which caps ovos-plugin-manager below 3 [\#245](https://github.com/OpenVoiceOS/ovos-audio/issues/245)

**Merged pull requests:**

- fix: test extra resolves on ovos-plugin-manager 3 [\#251](https://github.com/OpenVoiceOS/ovos-audio/pull/251) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [2.2.11a2](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.11a2) (2026-11-27)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.11a1...2.2.11a2)

**Merged pull requests:**

- chore: allow ovos-media-plugin-spotify 1.x [\#247](https://github.com/OpenVoiceOS/ovos-audio/pull/247) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [2.2.11a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.11a1) (2026-11-27)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.10a2...2.2.11a1)

**Merged pull requests:**

- fix: allow ovos-media-plugin-chromecast 1.x and drop the chromecast\#51 xfail [\#248](https://github.com/OpenVoiceOS/ovos-audio/pull/248) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [2.2.10a2](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.10a2) (2026-11-27)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.10a1...2.2.10a2)

**Merged pull requests:**

- test: ovos-media-plugin-cli loads under ovos-plugin-manager 3 [\#244](https://github.com/OpenVoiceOS/ovos-audio/pull/244) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [2.2.10a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.10a1) (2026-11-27)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.9a4...2.2.10a1)

**Merged pull requests:**

- fix: allow ovos-media-plugin-mpv 2.x and drop the mpv\#35 xfail [\#242](https://github.com/OpenVoiceOS/ovos-audio/pull/242) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [2.2.9a4](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.9a4) (2026-11-27)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.9a3...2.2.9a4)

**Merged pull requests:**

- test: update default media plugin xfails to current plugin state [\#240](https://github.com/OpenVoiceOS/ovos-audio/pull/240) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [2.2.9a3](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.9a3) (2026-11-27)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.9a2...2.2.9a3)

**Merged pull requests:**

- test: legacy loader loads each default media plugin's AudioBackend shim [\#234](https://github.com/OpenVoiceOS/ovos-audio/pull/234) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [2.2.9a2](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.9a2) (2026-11-27)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.9a1...2.2.9a2)

**Merged pull requests:**

- ci: run build tests on every push to the integration branch [\#233](https://github.com/OpenVoiceOS/ovos-audio/pull/233) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [2.2.9a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.9a1) (2026-10-22)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.8a3...2.2.9a1)

**Merged pull requests:**

- fix\(deps\): accept ovos-plugin-manager 3 [\#221](https://github.com/OpenVoiceOS/ovos-audio/pull/221) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [2.2.8a3](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.8a3) (2026-10-16)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.8a2...2.2.8a3)

**Merged pull requests:**

- fix: ship the default sounds in the wheel again [\#219](https://github.com/OpenVoiceOS/ovos-audio/pull/219) ([goldyfruit](https://github.com/goldyfruit))

## [2.2.8a2](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.8a2) (2026-10-11)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.8a1...2.2.8a2)

**Merged pull requests:**

- fix: allow phoonnx 1.93 in the extras [\#217](https://github.com/OpenVoiceOS/ovos-audio/pull/217) ([goldyfruit](https://github.com/goldyfruit))
- chore\(packaging\): retire test/requirements.txt in favor of the test extra [\#215](https://github.com/OpenVoiceOS/ovos-audio/pull/215) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [2.2.8a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.8a1) (2026-09-18)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.7a3...2.2.8a1)

## [2.2.7a3](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.7a3) (2026-09-11)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.7a2...2.2.7a3)

**Merged pull requests:**

- docs: point manual links at OpenVoiceOS/beta-technical-manual [\#198](https://github.com/OpenVoiceOS/ovos-audio/pull/198) ([JarbasAl](https://github.com/JarbasAl))

## [2.2.7a2](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.7a2) (2026-09-11)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.7a1...2.2.7a2)

**Merged pull requests:**

- docs: fix stale recognizer\_loop:audio\_output\_\*/mycroft.mic.listen topic names [\#197](https://github.com/OpenVoiceOS/ovos-audio/pull/197) ([JarbasAl](https://github.com/JarbasAl))

## [2.2.7a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.7a1) (2026-09-11)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.6a2...2.2.7a1)

**Merged pull requests:**

- fix: point the extras at the renamed media plugin package [\#205](https://github.com/OpenVoiceOS/ovos-audio/pull/205) ([JarbasAl](https://github.com/JarbasAl))

## [2.2.6a2](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.6a2) (2026-09-10)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.6a1...2.2.6a2)

**Merged pull requests:**

- build: allow ovos-config 3.x [\#199](https://github.com/OpenVoiceOS/ovos-audio/pull/199) ([JarbasAl](https://github.com/JarbasAl))

## [2.2.6a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.6a1) (2026-09-10)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.5a1...2.2.6a1)

**Merged pull requests:**

- fix: drop deprecated no-op setup\_locale call [\#206](https://github.com/OpenVoiceOS/ovos-audio/pull/206) ([openvoiceos-bot](https://github.com/openvoiceos-bot))

## [2.2.5a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.5a1) (2026-09-09)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.4a1...2.2.5a1)

**Merged pull requests:**

- fix: read each transformer stage's own config section [\#201](https://github.com/OpenVoiceOS/ovos-audio/pull/201) ([JarbasAl](https://github.com/JarbasAl))

## [2.2.4a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.4a1) (2026-09-09)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.3a2...2.2.4a1)

**Merged pull requests:**

- fix: drive TestLegacy with the purpose-built legacy plugin [\#202](https://github.com/OpenVoiceOS/ovos-audio/pull/202) ([JarbasAl](https://github.com/JarbasAl))

## [2.2.3a2](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.3a2) (2026-08-31)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.3a1...2.2.3a2)

**Merged pull requests:**

- docs: cross-link the technical manual [\#180](https://github.com/OpenVoiceOS/ovos-audio/pull/180) ([JarbasAl](https://github.com/JarbasAl))

## [2.2.3a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.3a1) (2026-08-31)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.2a1...2.2.3a1)

**Closed issues:**

- handle\_instant\_play: FileNotFoundError names the resolved path \(None\), not the requested URI [\#190](https://github.com/OpenVoiceOS/ovos-audio/issues/190)

**Merged pull requests:**

- fix: contain crash-shaped exceptions in playback bus handlers [\#193](https://github.com/OpenVoiceOS/ovos-audio/pull/193) ([JarbasAl](https://github.com/JarbasAl))

## [2.2.2a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.2a1) (2026-08-31)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.1a2...2.2.2a1)

**Merged pull requests:**

- fix: include requested uri in \_resolve\_sound\_uri error message [\#191](https://github.com/OpenVoiceOS/ovos-audio/pull/191) ([JarbasAl](https://github.com/JarbasAl))

## [2.2.1a2](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.1a2) (2026-08-26)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.1a1...2.2.1a2)

## [2.2.1a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.1a1) (2026-08-26)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.0a2...2.2.1a1)

**Closed issues:**

- Changing tts.module does not reload the engine unless the new plugin has a config block [\#186](https://github.com/OpenVoiceOS/ovos-audio/issues/186)

**Merged pull requests:**

- fix: reload the TTS engine when the plugin changes [\#187](https://github.com/OpenVoiceOS/ovos-audio/pull/187) ([JarbasAl](https://github.com/JarbasAl))
- docs: rewrite README in Simplified Technical English [\#178](https://github.com/OpenVoiceOS/ovos-audio/pull/178) ([JarbasAl](https://github.com/JarbasAl))

## [2.2.0a2](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.0a2) (2026-08-15)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.2.0a1...2.2.0a2)

**Merged pull requests:**

- refactor: drop redundant legacy dual bus subscriptions [\#179](https://github.com/OpenVoiceOS/ovos-audio/pull/179) ([JarbasAl](https://github.com/JarbasAl))

## [2.2.0a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.2.0a1) (2026-08-11)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.1.1a2...2.2.0a1)

**Merged pull requests:**

- feat: run ServiceInstaller \(install plugins into the audio env over the bus\) [\#181](https://github.com/OpenVoiceOS/ovos-audio/pull/181) ([JarbasAl](https://github.com/JarbasAl))

## [2.1.1a2](https://github.com/OpenVoiceOS/ovos-audio/tree/2.1.1a2) (2026-07-17)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.1.1a1...2.1.1a2)

## [2.1.1a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.1.1a1) (2026-06-28)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.1.0a1...2.1.1a1)

## [2.1.0a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.1.0a1) (2026-06-27)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.0.2a1...2.1.0a1)

## [2.0.2a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.0.2a1) (2026-06-25)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.0.1a1...2.0.2a1)

## [2.0.1a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.0.1a1) (2026-06-25)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/2.0.0a1...2.0.1a1)

## [2.0.0a1](https://github.com/OpenVoiceOS/ovos-audio/tree/2.0.0a1) (2026-06-25)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/1.3.0a1...2.0.0a1)

## [1.3.0a1](https://github.com/OpenVoiceOS/ovos-audio/tree/1.3.0a1) (2026-06-24)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/1.2.3a1...1.3.0a1)

## [1.2.3a1](https://github.com/OpenVoiceOS/ovos-audio/tree/1.2.3a1) (2026-06-20)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/1.2.2a1...1.2.3a1)

## [1.2.2a1](https://github.com/OpenVoiceOS/ovos-audio/tree/1.2.2a1) (2026-06-06)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/1.2.1a1...1.2.2a1)

## [1.2.1a1](https://github.com/OpenVoiceOS/ovos-audio/tree/1.2.1a1) (2026-03-16)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/1.2.0...1.2.1a1)

## [1.2.0](https://github.com/OpenVoiceOS/ovos-audio/tree/1.2.0) (2026-03-11)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/1.2.0a1...1.2.0)

## [1.2.0a1](https://github.com/OpenVoiceOS/ovos-audio/tree/1.2.0a1) (2026-03-11)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/1.1.2a1...1.2.0a1)

## [1.1.2a1](https://github.com/OpenVoiceOS/ovos-audio/tree/1.1.2a1) (2026-01-23)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/1.1.1...1.1.2a1)

## [1.1.1](https://github.com/OpenVoiceOS/ovos-audio/tree/1.1.1) (2026-01-23)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/1.1.1a3...1.1.1)

## [1.1.1a3](https://github.com/OpenVoiceOS/ovos-audio/tree/1.1.1a3) (2026-01-23)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/1.1.1a2...1.1.1a3)

## [1.1.1a2](https://github.com/OpenVoiceOS/ovos-audio/tree/1.1.1a2) (2025-12-19)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/1.1.1a1...1.1.1a2)

## [1.1.1a1](https://github.com/OpenVoiceOS/ovos-audio/tree/1.1.1a1) (2025-12-18)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/1.1.0...1.1.1a1)

## [1.1.0](https://github.com/OpenVoiceOS/ovos-audio/tree/1.1.0) (2025-11-05)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/1.1.0a2...1.1.0)

## [1.1.0a2](https://github.com/OpenVoiceOS/ovos-audio/tree/1.1.0a2) (2025-11-05)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/1.1.0a1...1.1.0a2)

## [1.1.0a1](https://github.com/OpenVoiceOS/ovos-audio/tree/1.1.0a1) (2025-10-07)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/1.0.2a2...1.1.0a1)

## [1.0.2a2](https://github.com/OpenVoiceOS/ovos-audio/tree/1.0.2a2) (2025-07-07)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/1.0.2a1...1.0.2a2)

## [1.0.2a1](https://github.com/OpenVoiceOS/ovos-audio/tree/1.0.2a1) (2025-06-16)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/1.0.1...1.0.2a1)

## [1.0.1](https://github.com/OpenVoiceOS/ovos-audio/tree/1.0.1) (2025-06-08)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/1.0.1a1...1.0.1)

## [1.0.1a1](https://github.com/OpenVoiceOS/ovos-audio/tree/1.0.1a1) (2025-06-08)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/1.0.0a1...1.0.1a1)

## [1.0.0a1](https://github.com/OpenVoiceOS/ovos-audio/tree/1.0.0a1) (2025-03-06)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/0.4.1a1...1.0.0a1)

## [0.4.1a1](https://github.com/OpenVoiceOS/ovos-audio/tree/0.4.1a1) (2025-03-06)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/0.4.0...0.4.1a1)

## [0.4.0](https://github.com/OpenVoiceOS/ovos-audio/tree/0.4.0) (2025-03-06)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/0.4.0a1...0.4.0)

## [0.4.0a1](https://github.com/OpenVoiceOS/ovos-audio/tree/0.4.0a1) (2025-02-27)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/0.3.2...0.4.0a1)

## [0.3.2](https://github.com/OpenVoiceOS/ovos-audio/tree/0.3.2) (2025-01-25)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/0.3.2a2...0.3.2)

## [0.3.2a2](https://github.com/OpenVoiceOS/ovos-audio/tree/0.3.2a2) (2025-01-04)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/0.3.2a1...0.3.2a2)

## [0.3.2a1](https://github.com/OpenVoiceOS/ovos-audio/tree/0.3.2a1) (2024-11-25)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/0.3.1...0.3.2a1)

## [0.3.1](https://github.com/OpenVoiceOS/ovos-audio/tree/0.3.1) (2024-11-05)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/0.3.1a1...0.3.1)

## [0.3.1a1](https://github.com/OpenVoiceOS/ovos-audio/tree/0.3.1a1) (2024-11-05)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/0.3.0...0.3.1a1)

## [0.3.0](https://github.com/OpenVoiceOS/ovos-audio/tree/0.3.0) (2024-10-23)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/0.3.0a1...0.3.0)

## [0.3.0a1](https://github.com/OpenVoiceOS/ovos-audio/tree/0.3.0a1) (2024-10-23)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/0.2.5...0.3.0a1)

## [0.2.5](https://github.com/OpenVoiceOS/ovos-audio/tree/0.2.5) (2024-10-23)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/0.2.5a1...0.2.5)

## [0.2.5a1](https://github.com/OpenVoiceOS/ovos-audio/tree/0.2.5a1) (2024-10-23)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/0.2.4...0.2.5a1)

## [0.2.4](https://github.com/OpenVoiceOS/ovos-audio/tree/0.2.4) (2024-09-17)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/0.2.4a1...0.2.4)

## [0.2.4a1](https://github.com/OpenVoiceOS/ovos-audio/tree/0.2.4a1) (2024-09-17)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/0.2.3...0.2.4a1)

## [0.2.3](https://github.com/OpenVoiceOS/ovos-audio/tree/0.2.3) (2024-09-17)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/0.2.3a1...0.2.3)

## [0.2.3a1](https://github.com/OpenVoiceOS/ovos-audio/tree/0.2.3a1) (2024-09-17)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/0.2.2a1...0.2.3a1)

## [0.2.2a1](https://github.com/OpenVoiceOS/ovos-audio/tree/0.2.2a1) (2024-09-12)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/0.2.1...0.2.2a1)

## [0.2.1](https://github.com/OpenVoiceOS/ovos-audio/tree/0.2.1) (2024-09-12)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/0.2.1a1...0.2.1)

## [0.2.1a1](https://github.com/OpenVoiceOS/ovos-audio/tree/0.2.1a1) (2024-09-12)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/0.2.0...0.2.1a1)

## [0.2.0](https://github.com/OpenVoiceOS/ovos-audio/tree/0.2.0) (2024-09-11)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/0.2.0a1...0.2.0)

## [0.2.0a1](https://github.com/OpenVoiceOS/ovos-audio/tree/0.2.0a1) (2024-09-11)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/0.1.0...0.2.0a1)

## [0.1.0](https://github.com/OpenVoiceOS/ovos-audio/tree/0.1.0) (2024-09-10)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/0.1.0a1...0.1.0)

## [0.1.0a1](https://github.com/OpenVoiceOS/ovos-audio/tree/0.1.0a1) (2024-09-10)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2...0.1.0a1)

## [V0.0.2](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2) (2024-09-02)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a56...V0.0.2)

## [V0.0.2a56](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a56) (2024-08-06)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a55...V0.0.2a56)

## [V0.0.2a55](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a55) (2024-07-17)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a54...V0.0.2a55)

## [V0.0.2a54](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a54) (2024-07-17)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a53...V0.0.2a54)

## [V0.0.2a53](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a53) (2024-07-17)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a52...V0.0.2a53)

## [V0.0.2a52](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a52) (2024-07-05)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a51...V0.0.2a52)

## [V0.0.2a51](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a51) (2024-06-18)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a50...V0.0.2a51)

## [V0.0.2a50](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a50) (2024-06-06)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a49...V0.0.2a50)

## [V0.0.2a49](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a49) (2024-06-02)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a48...V0.0.2a49)

## [V0.0.2a48](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a48) (2024-05-30)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a47...V0.0.2a48)

## [V0.0.2a47](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a47) (2024-05-23)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a46...V0.0.2a47)

## [V0.0.2a46](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a46) (2024-05-13)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a45...V0.0.2a46)

## [V0.0.2a45](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a45) (2024-05-11)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a44...V0.0.2a45)

## [V0.0.2a44](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a44) (2024-05-09)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a43...V0.0.2a44)

## [V0.0.2a43](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a43) (2024-05-09)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a42...V0.0.2a43)

## [V0.0.2a42](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a42) (2024-04-29)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a41...V0.0.2a42)

## [V0.0.2a41](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a41) (2024-04-29)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a40...V0.0.2a41)

## [V0.0.2a40](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a40) (2024-04-29)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a39...V0.0.2a40)

## [V0.0.2a39](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a39) (2024-04-29)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a38...V0.0.2a39)

## [V0.0.2a38](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a38) (2024-03-10)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a37...V0.0.2a38)

## [V0.0.2a37](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a37) (2024-02-11)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a36...V0.0.2a37)

## [V0.0.2a36](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a36) (2024-02-07)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a35...V0.0.2a36)

## [V0.0.2a35](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a35) (2024-01-26)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a34...V0.0.2a35)

## [V0.0.2a34](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a34) (2024-01-12)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a33...V0.0.2a34)

## [V0.0.2a33](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a33) (2023-12-29)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a32...V0.0.2a33)

## [V0.0.2a32](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a32) (2023-12-29)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a31...V0.0.2a32)

## [V0.0.2a31](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a31) (2023-11-08)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a30...V0.0.2a31)

## [V0.0.2a30](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a30) (2023-11-05)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a29...V0.0.2a30)

## [V0.0.2a29](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a29) (2023-11-05)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a28...V0.0.2a29)

## [V0.0.2a28](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a28) (2023-10-27)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a27...V0.0.2a28)

## [V0.0.2a27](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a27) (2023-10-26)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a26...V0.0.2a27)

## [V0.0.2a26](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a26) (2023-10-26)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a25...V0.0.2a26)

## [V0.0.2a25](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a25) (2023-10-26)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a24...V0.0.2a25)

## [V0.0.2a24](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a24) (2023-10-18)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a23...V0.0.2a24)

## [V0.0.2a23](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a23) (2023-10-12)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a22...V0.0.2a23)

## [V0.0.2a22](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a22) (2023-10-09)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a21...V0.0.2a22)

## [V0.0.2a21](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a21) (2023-10-09)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a20...V0.0.2a21)

## [V0.0.2a20](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a20) (2023-10-08)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a19...V0.0.2a20)

## [V0.0.2a19](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a19) (2023-10-07)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a18...V0.0.2a19)

## [V0.0.2a18](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a18) (2023-09-26)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a17...V0.0.2a18)

## [V0.0.2a17](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a17) (2023-09-07)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a16...V0.0.2a17)

## [V0.0.2a16](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a16) (2023-08-21)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a15...V0.0.2a16)

## [V0.0.2a15](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a15) (2023-08-04)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a14...V0.0.2a15)

## [V0.0.2a14](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a14) (2023-06-21)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a13...V0.0.2a14)

## [V0.0.2a13](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a13) (2023-05-19)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a12...V0.0.2a13)

## [V0.0.2a12](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a12) (2023-05-18)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a11...V0.0.2a12)

## [V0.0.2a11](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a11) (2023-04-08)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a10...V0.0.2a11)

## [V0.0.2a10](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a10) (2023-04-05)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a9...V0.0.2a10)

## [V0.0.2a9](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a9) (2023-04-05)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a8...V0.0.2a9)

## [V0.0.2a8](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a8) (2023-04-05)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a7...V0.0.2a8)

## [V0.0.2a7](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a7) (2023-04-05)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a6...V0.0.2a7)

## [V0.0.2a6](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a6) (2023-04-04)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a5...V0.0.2a6)

## [V0.0.2a5](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a5) (2023-04-04)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a4...V0.0.2a5)

## [V0.0.2a4](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a4) (2023-04-04)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a3...V0.0.2a4)

## [V0.0.2a3](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a3) (2023-04-04)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a2...V0.0.2a3)

## [V0.0.2a2](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a2) (2023-04-04)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/V0.0.2a1...V0.0.2a2)

## [V0.0.2a1](https://github.com/OpenVoiceOS/ovos-audio/tree/V0.0.2a1) (2023-04-04)

[Full Changelog](https://github.com/OpenVoiceOS/ovos-audio/compare/3855d26909ac86f2cfd5f1c33331711b4915be43...V0.0.2a1)



\* *This Changelog was automatically generated by [github_changelog_generator](https://github.com/github-changelog-generator/github-changelog-generator)*
