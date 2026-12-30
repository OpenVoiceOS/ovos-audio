import base64
import json
import os
import warnings
from contextlib import contextmanager
from hashlib import md5
from os.path import exists
from queue import Empty, Queue
from tempfile import gettempdir
from threading import Thread, Lock
from typing import Optional

import binascii
from ovos_bus_client import Message, MessageBusClient
from ovos_bus_client.session import SessionManager
from ovos_config.config import Configuration
from ovos_plugin_manager.g2p import get_g2p_lang_configs, get_g2p_supported_langs, get_g2p_module_configs
from ovos_plugin_manager.tts import TTS
from ovos_plugin_manager.tts import get_tts_supported_langs, get_tts_lang_configs, get_tts_module_configs
from ovos_spec_tools import SpecMessage, standardize_lang
from ovos_utils.file_utils import resolve_resource_file
from ovos_utils.log import LOG, deprecated
from ovos_utils.metrics import Stopwatch
from ovos_utils.process_utils import ProcessStatus, StatusCallbackMap
from ovos_utils.skill_installer import ServiceInstaller
from ovos_utils.sound import play_audio

from ovos_audio.audio import AudioService
from ovos_audio.playback import PlaybackThread
from ovos_audio.transformers import DialogTransformersService
from ovos_audio.tts import TTSFactory
from ovos_audio.utils import report_timing, require_default_session


def on_ready():
    LOG.info('TTS service is ready.')


def on_alive():
    LOG.info('TTS service is alive.')


def on_started():
    LOG.info('TTS service started.')


def on_error(e='Unknown'):
    LOG.error(f'TTS service failed to launch ({e}).')


def on_stopping():
    LOG.info('TTS service is shutting down...')


def tts_config_hash(tts_config: dict, module: str) -> int:
    """Hash what decides whether a TTS engine has to be rebuilt.

    The module name is part of the hash: two plugins with no settings block
    hash the same block, and a swap between them must still rebuild.
    """
    return hash(json.dumps({"module": module,
                            "config": tts_config.get(module, {})},
                           sort_keys=True))


def _lang_options(cfgs: dict, lang: str, blacklist) -> list:
    blacklist = blacklist or []
    opts = []
    for engine, configs in cfgs.items():
        if engine in blacklist:
            continue
        plugin_display_name = engine.replace("_", " ").replace("-", " ").title()
        for voice in configs:
            voice["plugin_name"] = plugin_display_name
            voice["engine"] = engine
            voice["lang"] = voice.get("lang") or lang
            opts.append(voice)
    return opts


def _session_lang(message: Message) -> Optional[str]:
    """The language in the session of ``message.context``, None when it has none.

    SessionManager.get() keeps the session of its first call for a message, so
    it does not see a session that a transformer put in the context later.
    """
    lang = (message.context.get("session") or {}).get("lang")
    return standardize_lang(lang) if lang else None


class PlaybackService(Thread):
    def __init__(self, ready_hook=on_ready, error_hook=on_error,
                 stopping_hook=on_stopping, alive_hook=on_alive,
                 started_hook=on_started, watchdog=lambda: None,
                 bus=None, disable_ocp=None, validate_source=True,
                 tts: Optional[TTS] = None,
                 disable_fallback: bool = False):
        super(PlaybackService, self).__init__()

        LOG.info("Starting Audio Service")
        callbacks = StatusCallbackMap(on_ready=ready_hook, on_error=error_hook,
                                      on_stopping=stopping_hook,
                                      on_alive=alive_hook,
                                      on_started=started_hook)
        self.playback_lock = Lock()
        self.status = ProcessStatus('audio', callback_map=callbacks)
        self.status.set_started()

        self.config = Configuration()
        self.tts: Optional[TTS] = tts
        self._tts_hash = None
        self.lock = Lock()
        self.disable_reload = tts is not None
        self.disable_fallback = disable_fallback
        self.fallback_tts: Optional[TTS] = None
        self._fallback_tts_hash = None
        # bumped by every stop; a request that arrived under an older value is dropped
        self._stop_generation = 0
        self._pending_requests = set()
        # (message, stop generation on arrival) of the request that holds playback_lock
        self._holder = None
        self.validate_source = validate_source

        if not bus:
            bus = MessageBusClient()
            bus.run_in_thread()
        self.bus = bus
        self.status.bind(self.bus)
        self.init_messagebus()
        # pip installs over the bus, gated by 'skills.installer.allow_pip'
        self.installer = ServiceInstaller(self.bus, service_name="ovos_audio")
        self.dialog_transform = DialogTransformersService(self.bus)
        if TTS.queue is None:
            TTS.queue = Queue()
        self.playback_thread = PlaybackThread(TTS.queue, self.bus)
        self.playback_thread.start()

        try:
            self._maybe_reload_tts()
            if not self.disable_reload:
                Configuration.set_config_watcher(self._maybe_reload_tts)
        except Exception as e:
            LOG.exception(e)
            self.status.set_error(e)

        self.audio = None
        self.audio_enabled = self.config.get("enable_old_audioservice", True)  # TODO default to False soon
        if disable_ocp is None:
            disable_ocp = self.config.get("disable_ocp", False)  # TODO default to True soon
        self.disable_ocp = disable_ocp
        LOG.debug(f"legacy audio service enabled: {self.audio_enabled}")
        if self.audio_enabled:
            try:
                self.audio = AudioService(self.bus, disable_ocp=disable_ocp,
                                          validate_source=validate_source)
            except Exception as e:
                LOG.exception(e)

    @staticmethod
    def get_tts_lang_options(lang, blacklist=None):
        """Voice configs for a UI, each with "engine", "lang" and "plugin_name" set."""
        return _lang_options(get_tts_lang_configs(lang=lang, include_dialects=True),
                             lang, blacklist)

    @staticmethod
    def get_g2p_lang_options(lang, blacklist=None):
        """G2P configs for a UI, each with "engine", "lang" and "plugin_name" set."""
        return _lang_options(get_g2p_lang_configs(lang=lang, include_dialects=True),
                             lang, blacklist)

    @staticmethod
    @deprecated("audio service moved to ovos-media", "0.1.0")
    def get_audio_options(blacklist=None):
        warnings.warn(
            "'get_audio_options' is deprecated and will be removed in a future release.",
            DeprecationWarning,
            stacklevel=2,
        )
        return []

    def handle_opm_tts_query(self, message):
        """ Responds to opm.tts.query with data about installed plugins

        Response message.data will contain:
        "langs" - list of supported languages
        "plugins" - {lang: [list_of_plugins]}
        "configs" - {plugin_name: {lang: [list_of_valid_configs]}}
        "options" - {lang: [list_of_valid_ui_metadata]}
        """
        plugs = get_tts_supported_langs()
        configs = {}
        opts = {}
        for lang, m in plugs.items():
            for p in m:
                configs[p] = get_tts_module_configs(p)
            opts[lang] = self.get_tts_lang_options(lang)

        data = {
            "plugins": plugs,
            "langs": list(plugs.keys()),
            "configs": configs,
            "options": opts
        }
        self.bus.emit(message.response(data))

    def handle_opm_g2p_query(self, message):
        """ Responds to opm.g2p.query with data about installed plugins

        Response message.data will contain:
        "langs" - list of supported languages
        "plugins" - {lang: [list_of_plugins]}
        "configs" - {plugin_name: {lang: [list_of_valid_configs]}}
        "options" - {lang: [list_of_valid_ui_metadata]}
        """
        plugs = get_g2p_supported_langs()
        configs = {}
        opts = {}
        for lang, m in plugs.items():
            for p in m:
                configs[p] = get_g2p_module_configs(p)
            opts[lang] = self.get_g2p_lang_options(lang)

        data = {
            "plugins": plugs,
            "langs": list(plugs.keys()),
            "configs": configs,
            "options": opts
        }
        self.bus.emit(message.response(data))

    @deprecated("audio service moved to ovos-media", "0.1.0")
    def handle_opm_audio_query(self, message):
        warnings.warn(
            "'handle_opm_audio_query' is deprecated and will be removed in a future release.",
            DeprecationWarning,
            stacklevel=2,
        )
        self.bus.emit(message.response({"plugins": [], "configs": {}, "options": {}}))

    def run(self):
        self.status.set_alive()
        if self.audio_enabled:
            LOG.info("Legacy AudioService enabled")
            if not self.disable_ocp:
                LOG.warning("OCP has moved to ovos-media, if you already migrated to ovos-media "
                            'set "disable_ocp": true in mycroft.conf')
            if self.audio.wait_for_load():
                if len(self.audio.service) == 0:
                    LOG.warning('No audio backends loaded! '
                                'Audio playback is not available')
                    LOG.info("Running audio service in TTS only mode")
        if self.tts:
            self.status.set_ready()
        else:
            self.status.set_error('No TTS loaded')

    def handle_b64_audio(self, message):
        """OVOS-AUDIO-1 §3.4 remote-client rendering: synthesise and emit the
        audio b64-encoded on 'ovos.audio.speech' instead of playing it."""
        sess = SessionManager.get(message)
        stopwatch = Stopwatch()
        stopwatch.start()
        utterance = message.data['utterance']
        listen = message.data.get("listen", False)
        sentence = self.tts.validate_ssml(utterance)

        ctxt = self.tts._get_ctxt({"message": message})
        wav, _ = self.tts.synth(sentence, ctxt)
        # wav is an AudioFile from the TTS cache; str() gives its path
        with open(str(wav), "rb") as f:
            audio = f.read()

        b64_audio = base64.b64encode(audio).decode("utf-8")
        payload = {"audio": b64_audio,
                   "listen": listen,
                   'tts_id': self.tts.plugin_id,
                   "utterance": utterance}
        # The bus client's emit_legacy flag mirrors this onto the legacy
        # speak:b64_audio.response; a hand-emitted legacy reply would go on the wire twice.
        self.bus.emit(message.forward(SpecMessage.AUDIO_SPEECH, payload))
        if listen:
            # OVOS-AUDIO-1 §3.4: re-open the remote client's mic, after the audio
            self.bus.emit(message.forward(SpecMessage.MIC_LISTEN))

        stopwatch.stop()
        report_timing(sess.session_id, stopwatch,
                      {'utterance': utterance,
                       'tts': self.tts.plugin_id})

    @require_default_session()
    def handle_speak(self, message):
        # no new queue entries until this synthesis finishes
        with self._pending_request(message) as arrived:
            if arrived != self._stop_generation:
                LOG.info("speech dropped, a stop arrived after it")
                self._end_dropped(message)
                return

            message.context = message.context or {}

            if 'ident' in message.context:
                LOG.warning("'ident' context metadata is deprecated, use session_id instead")

            sess = SessionManager.get(message)

            stopwatch = Stopwatch()
            stopwatch.start()

            utterance = message.data.get('utterance')

            skill_id = message.data.get("meta", {}).get("skill") or message.context.get("skill_id")
            if skill_id and skill_id not in self.dialog_transform.blacklisted_skills:
                dialog_lang = _session_lang(message) or sess.lang
                utt2, message.context = self.dialog_transform.transform(dialog=utterance,
                                                                        context=message.context,
                                                                        sess=sess)
                if utterance != utt2:
                    LOG.debug(f"original dialog: {utterance}")
                    LOG.info(f"dialog transformed to: {utt2}")
                    utterance = utt2
                    # a dialog transformer gets no data, so a translator names
                    # the language of its text in the session it returns
                    # (OVOS-TRANSFORM-1 §3.0, writeback to data.lang)
                    new_lang = _session_lang(message)
                    if new_lang and new_lang != dialog_lang:
                        message.data["lang"] = new_lang

            listen = message.data.get('expect_response', False)
            if arrived != self._stop_generation:
                LOG.info("speech dropped, a stop arrived after it")
                self._end_dropped(message)
                return

            self.execute_tts(utterance, sess.session_id, listen, message)

            if arrived != self._stop_generation:
                LOG.info("speech dropped, a stop arrived during synthesis")
                self.tts.playback.clear()
                self._end_dropped(message)
                return

            stopwatch.stop()
            plugin_id = self.tts.plugin_id if self.tts else ""
            report_timing(sess.session_id, stopwatch,
                          {'utterance': utterance,
                           'tts': plugin_id})

    @contextmanager
    def _pending_request(self, message: Message):
        """Mark a speech or sound request as waiting, then hold playback_lock
        for it. Yields the stop generation that was current on arrival."""
        token = object()
        arrived = self._stop_generation
        self._pending_requests.add(token)
        try:
            with self.playback_lock:
                self._holder = (message, arrived)
                try:
                    yield arrived
                finally:
                    self._holder = None
        finally:
            self._pending_requests.discard(token)

    def _end_dropped(self, message: Message):
        """Tell the sender of a dropped request that no audio will play for it.
        When audio still plays or waits, the playback thread sends the end
        signal once the queue drains."""
        if not self.is_speaking and self.tts.playback.queue.empty():
            self.bus.emit(message.forward(SpecMessage.AUDIO_OUTPUT_ENDED))

    @staticmethod
    def _shutdown_tts(tts: TTS):
        """Shut down a replaced TTS engine without stopping the shared playback thread.

        ``TTS.shutdown()`` calls ``self.stop()``, which invokes
        ``TTS.playback.stop()`` and permanently sets ``_terminated`` on the
        shared ``PlaybackThread``. ``TTS.__del__()`` also calls ``shutdown()``
        during garbage collection. Neutralizing ``stop`` on the retired
        instance avoids clearing the class attribute ``TTS.playback`` (which
        concurrent handlers read without holding ``self.lock``), and
        neutralizing ``shutdown`` on real instances afterwards prevents
        ``__del__()`` from stopping playback later.
        """
        if isinstance(tts, TTS):
            tts.stop = lambda: None
        try:
            tts.shutdown()
        finally:
            if isinstance(tts, TTS) and "shutdown" not in tts.__dict__:
                tts.shutdown = lambda: None

    def _ensure_playback_thread(self):
        """Replace ``self.playback_thread`` if it was stopped or died."""
        if not isinstance(self.playback_thread, PlaybackThread):
            return
        old = self.playback_thread
        if not old._terminated and (old.ident is None or old.is_alive()):
            return

        old_queue = old.queue
        old._terminated = True
        old._do_playback.set()
        # Detach the retired thread from the shared queue so old.__del__() ->
        # shutdown() -> clear_queue() cannot wipe the replacement queue.
        old.queue = Queue()
        if old.ident is not None:
            old.join(timeout=3)

        new_queue = Queue()
        new_thread = PlaybackThread(new_queue, self.bus)
        new_thread.enclosure = old.enclosure
        TTS.queue = new_queue
        TTS.playback = new_thread
        self.playback_thread = new_thread

        while True:
            try:
                new_queue.put_nowait(old_queue.get_nowait())
            except Empty:
                break

        new_thread.start()

    def _maybe_reload_tts(self):
        """(Re)load the TTS, and preload the fallback TTS, when their config changed."""
        if self.disable_reload:
            LOG.debug("skipping TTS reload")
            return

        config = Configuration().get("tts", {})
        tts_m = config.get("module", "")
        ftts_m = config.get("fallback_module", "")
        _tts_hash = tts_config_hash(config, tts_m)
        _ftts_hash = tts_config_hash(config, ftts_m)

        if not self._tts_hash or self._tts_hash != _tts_hash:
            with self.lock:
                if self.tts:
                    self._shutdown_tts(self.tts)
                self._ensure_playback_thread()
                LOG.info("(re)loading TTS engine")
                self.tts = TTSFactory.create(config)
                self.tts.init(self.bus, self.playback_thread)
                self._tts_hash = _tts_hash

        if self.disable_fallback:
            LOG.debug("skipping fallback TTS reload")
            return

        if config.get("module", "") == config.get("fallback_module", "") or not config.get("fallback_module", ""):
            LOG.debug("Skipping fallback TTS init, fallback is empty or same as main TTS")
            return

        if not config.get('preload_fallback', True):
            LOG.debug("Skipping fallback TTS init")
            return

        if not self._fallback_tts_hash or \
                self._fallback_tts_hash != _ftts_hash:
            with self.lock:
                if self.fallback_tts:
                    self._shutdown_tts(self.fallback_tts)
                    # _get_tts_fallback builds an engine only when there is none
                    self.fallback_tts = None
                self._ensure_playback_thread()
                LOG.info("(re)loading fallback TTS engine")
                self._get_tts_fallback()
                self._fallback_tts_hash = _ftts_hash

    def execute_tts(self, utterance, ident, listen=False, message: Message = None):
        """Speak with the main TTS; on failure, with the fallback TTS."""
        LOG.info("Speak: " + utterance)
        with self.lock:
            try:
                self.tts.execute(utterance, ident, listen, message=message)
            except Exception as e:
                LOG.exception(f"TTS synth failed! {e}")
                if self._tts_hash != self._fallback_tts_hash:
                    self.execute_fallback_tts(utterance, ident, listen, message)

    def _get_tts_fallback(self) -> Optional[TTS]:
        if not self.fallback_tts:
            config = Configuration()
            engine = config.get('tts', {}).get("fallback_module", "")
            if not engine:
                return
            cfg = {"tts": {"module": engine,
                           engine: config.get('tts', {}).get(engine, {})}}
            self.fallback_tts = TTSFactory.create(cfg)
            self.fallback_tts.validator.validate()
            self.fallback_tts.init(self.bus, self.playback_thread)

        return self.fallback_tts

    def execute_fallback_tts(self, utterance, ident, listen, message: Message = None):
        try:
            tts = self._get_tts_fallback()
            if tts is None:
                LOG.error("No fallback TTS available and main TTS failed!")
                return
            LOG.debug("TTS fallback, utterance : " + str(utterance))
            tts.execute(utterance, ident, listen, message=message)
        except Exception as e:
            LOG.error(e)
            LOG.exception(f"TTS FAILURE! utterance : {utterance}")

    @property
    def is_speaking(self) -> bool:
        return self.tts.playback is not None and \
            self.tts.playback._now_playing is not None

    def handle_speak_status(self, message: Message):
        """OVOS-AUDIO-1 §5.3: answer a speaking-status query."""
        # the query and the reply share one topic: skip our own replies
        if "speaking" in message.data:
            return
        speaking = self.is_speaking
        self.bus.emit(message.reply(SpecMessage.AUDIO_IS_SPEAKING,
                                    {"speaking": speaking}))
        # legacy reply topic: the bus bridge does not mirror it
        self.bus.emit(message.reply("mycroft.audio.is_speaking",
                                    {"speaking": speaking}))

    def handle_stop(self, message: Message):
        self._stop_generation += 1
        stopping = self.is_speaking or bool(self._pending_requests)
        # a request that is still waiting or in synthesis notices the new generation
        self._pending_requests.clear()
        holder = self._holder
        # a holder from an older generation was pending when the stop arrived
        if holder is not None and holder[1] != self._stop_generation:
            self.tts.playback.cancel(holder[0])
        if stopping:
            self.tts.playback.clear()
            self.bus.emit(message.forward("mycroft.stop.handled", {"by": "TTS"}))

    @staticmethod
    def _resolve_sound_uri(uri: str) -> Optional[str]:
        if uri is None:
            return None
        if uri.startswith("snd/") or uri.startswith("snd\\"):
            local_uri = os.path.join(os.path.dirname(__file__), "res", uri)
            if os.path.isfile(local_uri):
                return local_uri
        audio_file = resolve_resource_file(uri)
        if audio_file is None or not exists(audio_file):
            raise FileNotFoundError(f"could not resolve sound uri: {uri}")
        return audio_file

    @staticmethod
    def _path_from_hexdata(hex_audio, audio_ext=None) -> str:
        """Write hex-encoded audio bytes to a temp file (default extension wav)."""
        fname = md5(hex_audio.encode("utf-8")).hexdigest()
        bindata = binascii.unhexlify(hex_audio)
        if not audio_ext:
            LOG.warning("audio extension not sent, assuming wav")
            audio_ext = "wav"

        audio_file = f"{gettempdir()}/{fname}.{audio_ext}"
        with open(audio_file, "wb") as f:
            f.write(bindata)
        return audio_file

    @require_default_session()
    def handle_queue_audio(self, message):
        """Queue a sound after the pending speech, so it never plays over TTS."""
        with self._pending_request(message) as arrived:
            if arrived != self._stop_generation:
                LOG.info("sound dropped, a stop arrived after it")
                self._end_dropped(message)
                return
            viseme = message.data.get("viseme")
            audio_file = message.data.get("uri") or \
                         message.data.get("filename")  # backwards compat
            hex_audio = message.data.get("binary_data")
            audio_ext = message.data.get("audio_ext")
            if hex_audio:
                audio_file = self._path_from_hexdata(hex_audio, audio_ext)

            if not audio_file:
                LOG.warning(f"{SpecMessage.AUDIO_QUEUE} message.data needs to provide "
                            f"'uri' or 'binary_data': {message.data}")
                return
            try:
                audio_file = self._resolve_sound_uri(audio_file)
            except FileNotFoundError as e:
                LOG.warning(f"{SpecMessage.AUDIO_QUEUE} could not resolve sound uri: {e}")
                return

            listen = message.data.get("listen", False)
            # queue entries: (data, visemes, listen, tts_id, message)
            TTS.queue.put((str(audio_file), viseme, listen, "sounds", message))

    @require_default_session()
    def handle_instant_play(self, message):
        """Play a sound at once, also over TTS."""
        audio_file = message.data.get("uri")
        hex_audio = message.data.get("binary_data")
        audio_ext = message.data.get("audio_ext")
        if hex_audio:
            audio_file = self._path_from_hexdata(hex_audio, audio_ext)
        if not audio_file:
            LOG.warning(f"{SpecMessage.AUDIO_PLAY_SOUND} message.data needs to provide "
                        f"'uri' or 'binary_data': {message.data}")
            return

        try:
            audio_file = self._resolve_sound_uri(audio_file)
        except FileNotFoundError as e:
            LOG.warning(f"{SpecMessage.AUDIO_PLAY_SOUND} could not resolve sound uri: {e}")
            return

        ensure_volume = message.data.get("force_unmute", False)
        if ensure_volume:
            volume_poll: Message = self.bus.wait_for_response(Message("mycroft.volume.get"), timeout=0.3)
            volume = volume_poll.data.get("percent", 0) if volume_poll else 80
            muted = volume_poll.data.get("muted", False) if volume_poll else False
            volume_changed = False
            if volume == 0:
                self.bus.emit(Message("mycroft.volume.set", {"percent": 80,
                                                             "play_sound": False}))
                volume_changed = True
            elif muted:
                self.bus.emit(Message("mycroft.volume.unmute"))

        play_audio(audio_file).wait()

        if ensure_volume:
            if volume_changed:
                self.bus.emit(Message("mycroft.volume.set", {"percent": volume,
                                                             "play_sound": False}))
            if muted:
                self.bus.emit(Message("mycroft.volume.mute"))

        # The bus bridge does not mirror derived '.response' topics, so a
        # legacy 'mycroft.audio.play_sound' caller needs its own reply.
        self.bus.emit(message.response({}))
        self.bus.emit(message.reply("mycroft.audio.play_sound.response", {}))

    def handle_get_languages_tts(self, message):
        tts_langs = self.tts.available_languages or \
                    [self.config.get('lang') or 'en-us']
        LOG.debug(f"Got tts_langs: {tts_langs}")
        self.bus.emit(message.response({'langs': list(tts_langs)}))

    def shutdown(self):
        self.status.set_stopping()
        if getattr(self, "installer", None):
            self.installer.shutdown()
        if self.playback_thread:
            self.playback_thread.shutdown()
            self.playback_thread.join()
        if self.audio:
            self.audio.shutdown()

    def init_messagebus(self):
        Configuration.set_config_update_handlers(self.bus)
        # Spec topics only: the bus client's modernize flag (OVOS_BUS_MODERNIZE)
        # mirrors each legacy topic (mycroft.stop, speak, speak:b64_audio,
        # mycroft.audio.*) onto its spec name. No legacy subscription exists here.
        self.bus.on('ovos.stop', self.handle_stop)  # OVOS-STOP-1 §5.3
        self.bus.on(SpecMessage.AUDIO_STOP, self.handle_stop)
        self.bus.on(SpecMessage.AUDIO_IS_SPEAKING, self.handle_speak_status)
        self.bus.on(SpecMessage.AUDIO_QUEUE, self.handle_queue_audio)
        self.bus.on(SpecMessage.AUDIO_PLAY_SOUND, self.handle_instant_play)
        self.bus.on(SpecMessage.SPEAK, self.handle_speak)
        self.bus.on(SpecMessage.SPEAK_B64, self.handle_b64_audio)
        self.bus.on('ovos.languages.tts', self.handle_get_languages_tts)
        self.bus.on("opm.tts.query", self.handle_opm_tts_query)
        self.bus.on("opm.audio.query", self.handle_opm_audio_query)
        self.bus.on("opm.g2p.query", self.handle_opm_g2p_query)
