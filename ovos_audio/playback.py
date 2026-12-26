import random
from queue import Empty
from threading import Thread, Event
from weakref import WeakValueDictionary
from typing import Optional

from ovos_audio.transformers import TTSTransformersService
from ovos_bus_client.message import Message
from ovos_bus_client.util import get_message_lang
from ovos_spec_tools import SpecMessage
from ovos_config import Configuration
from ovos_plugin_manager.g2p import OVOSG2PFactory
from ovos_plugin_manager.templates.g2p import OutOfVocabulary, Grapheme2PhonemePlugin
from ovos_plugin_manager.templates.tts import StreamingTTSCallbacks, TTS, TTSContext
from ovos_utils.log import LOG
from ovos_utils.sound import play_audio, get_sound_duration
from time import time


class StreamingPlayback(StreamingTTSCallbacks):
    """OPM's player for one request. Only the synthesis thread writes and
    closes stdin, so a stop can interrupt a blocked write or wait."""

    def __init__(self, callbacks):
        super().__init__(callbacks.bus, callbacks.play_args, callbacks.config)
        self.cancelled = False
        self.ended = False

    def cancel(self):
        self.cancelled = True
        process = self._process
        if process is not None:
            process.terminate()

    def stream_start(self, message=None):
        if self.cancelled:
            return
        super().stream_start(message)
        if self.cancelled:  # stop during player startup
            self.cancel()

    def stream_chunk(self, chunk):
        if self.cancelled:
            return
        try:
            super().stream_chunk(chunk)
        except BrokenPipeError:
            if not self.cancelled:
                raise

    def stream_stop(self, listen=False, message=None):
        if self._process is None:
            return
        # Decide whether to listen only after the player has drained. A stop
        # can still arrive after the last chunk, while wait() blocks.
        try:
            self._process.stdin.close()
        except BrokenPipeError:
            if not self.cancelled:
                raise
        self._process.wait()
        self._process = None
        super().stream_stop(listen and not self.cancelled, message)
        self.ended = True


class PlaybackThread(Thread):
    """Plays queued TTS audio and sounds, and sends visemes to the enclosure."""

    def __init__(self, queue=TTS.queue, bus=None):
        super().__init__(daemon=True)
        self.queue = queue or TTS.queue
        self._terminated = False
        self._processing_queue = False
        self._do_playback = Event()
        self.enclosure = None
        self.p = None
        self.bus = bus or None
        self._now_playing = None
        # requests that a stop cancelled, by identity: a Message compares by
        # content, and the TTS plugin changes it for each audio entry
        self._cancelled = WeakValueDictionary()
        self._started = Event()
        self.tts_transform = TTSTransformersService(self.bus)
        self.g2p = None
        if Configuration().get("g2p", {}).get("module"):
            LOG.debug("Loading Grapheme2Phoneme plugin for mouth movements")
            try:
                self.g2p: Optional[Grapheme2PhonemePlugin] = OVOSG2PFactory.create()
            except:  # not mission critical
                pass

    @property
    def is_running(self):
        return self._started.is_set() and not self._terminated

    def init(self, tts):
        """DEPRECATED! Init the TTS Playback thread."""
        self.set_bus(tts.bus)

    def set_bus(self, bus):
        self.bus = bus
        self.tts_transform.set_bus(bus)

    def clear_queue(self):
        """Remove all pending playbacks."""
        while not self.queue.empty():
            self.queue.get()
        try:
            self.p.terminate()
        except Exception:
            pass

    def begin_audio(self, message=None):
        """Perform beginning of speech actions."""
        if self.bus:
            cfg = Configuration().get("tts", {})
            if not cfg.get("pulse_duck"):  # with pulse_duck, pulseaudio ducks instead
                if cfg.get("ocp_cork", False):
                    self.bus.emit(Message("ovos.common_play.cork"))
                elif cfg.get("ocp_duck", False):
                    self.bus.emit(Message("ovos.common_play.duck"))
            message = message or Message(SpecMessage.SPEAK)
            self.bus.emit(message.forward(SpecMessage.AUDIO_OUTPUT_STARTED))
        else:
            LOG.warning("Speech started before bus was attached.")

    def end_audio(self, listen, message=None):
        if self.bus:
            cfg = Configuration().get("tts", {})
            if not cfg.get("pulse_duck"):
                if cfg.get("ocp_cork", False):
                    self.bus.emit(Message("ovos.common_play.uncork"))
                elif cfg.get("ocp_duck", False):
                    self.bus.emit(Message("ovos.common_play.unduck"))
            message = message or Message(SpecMessage.SPEAK)
            self.bus.emit(message.forward(SpecMessage.AUDIO_OUTPUT_ENDED))
            if listen:
                self.bus.emit(message.forward(SpecMessage.MIC_LISTEN))
        else:
            LOG.warning("Speech started before bus was attached.")

    def on_start(self, message=None):
        self.blink(0.5)
        if not self._processing_queue:
            self._processing_queue = True
            self.begin_audio(message)

    def on_end(self, listen=False, message=None):
        if self._processing_queue:
            self.end_audio(listen, message)
            self._processing_queue = False
        # the only safe time to curate the caches of all TTS objects
        TTSContext.curate_caches()
        self.blink(0.2)

    def _play(self):
        try:
            data, visemes, listen, tts_id, message = self._now_playing

            self.on_start(message)

            data, message.context = self.tts_transform.transform(data, message.context)

            # lets a GUI show the text while it plays
            if self.bus:
                try:
                    duration = get_sound_duration(data.replace('file://', ''))
                    message.data["duration"] = duration
                except Exception:
                    LOG.warning("Error while getting utterance audio duration")
                self.bus.emit(message.forward("recognizer_loop:utterance_start", message.data))

            self.p = play_audio(data)

            if not visemes and self.g2p is not None:
                try:
                    visemes = self.g2p.utterance2visemes(message.data["utterance"],
                                                         get_message_lang(message))
                except OutOfVocabulary:
                    pass
                except:
                    LOG.exception(f"Unexpected failure in G2P plugin: {self.g2p}")
            if visemes:
                self.show_visemes(visemes)
            if self.p:
                self.p.communicate()
                self.p.wait()

            if self.queue.empty():
                self.on_end(listen, message)
        except Empty:
            pass
        except Exception as e:
            LOG.exception(e)
            if self._processing_queue:
                self.on_end()
        self._now_playing = None

    def run(self, cb=None):
        """Play each queue entry (data, visemes, listen, tts_id, message) in turn."""
        LOG.info("PlaybackThread started")
        self._do_playback.set()
        self._started.set()
        while not self._terminated:
            self._do_playback.wait()
            try:
                data, visemes, listen, tts_id, message = self.queue.get(timeout=2)
                if id(message) in self._cancelled:
                    if self.queue.empty():
                        # an earlier entry of this request may have started
                        self.on_end(message=message)
                    continue
                self._now_playing = (data, visemes, listen, tts_id, message)
                self._play()
            except Empty:
                pass
            except Exception as e:
                LOG.error(e)

    def show_visemes(self, pairs):
        if self.enclosure:
            self.enclosure.mouth_viseme(time(), pairs)

    def pause(self):
        self._do_playback.clear()
        if self.p:
            self.p.terminate()

    def resume(self):
        if self._now_playing:
            self._play()
        self._do_playback.set()

    def cancel(self, message: Message):
        """Discard every entry that the request `message` queued, also an
        entry that a TTS plugin queues after this call."""
        self._cancelled[id(message)] = message

    def clear(self):
        """Clear all pending actions for the TTS playback thread."""
        self.clear_queue()

    def blink(self, rate=1.0):
        if self.enclosure and random.random() < rate:
            self.enclosure.eyes_blink("b")

    def stop(self):
        self._now_playing = None
        self._terminated = True
        self.clear_queue()

    def shutdown(self):
        self.stop()

    def __del__(self):
        self.shutdown()
