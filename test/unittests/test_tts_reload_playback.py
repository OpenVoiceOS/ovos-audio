"""Regression tests for TTS reload keeping the shared PlaybackThread alive.

Covers issue #296:
- Reloading the main TTS engine calls shutdown() on the old engine without
  terminating PlaybackThread; subsequent queued audio still plays.
- Reloading the preloaded fallback TTS engine also leaves PlaybackThread alive.
- Concurrent handle_stop() during reload never sees TTS.playback as None.
- Garbage-collecting a retired TTS engine or retired PlaybackThread never
  stops the active PlaybackThread or clears the replacement queue.
- If a custom TTS plugin directly stops PlaybackThread inside shutdown(),
  reloading replaces it cleanly (preserving enclosure and queued items) instead
  of raising ``RuntimeError: threads can only be started once``, even if the
  replacement TTS fails to initialize.
- Real PlaybackService.shutdown() still stops and joins PlaybackThread cleanly
  with no leaked thread.
"""
import gc
import unittest
from concurrent.futures import ThreadPoolExecutor
from queue import Queue
from threading import Event, Lock
from unittest.mock import MagicMock, patch

from ovos_bus_client.message import Message
from ovos_plugin_manager.templates.tts import TTS, TTSValidator
from ovos_spec_tools import SpecMessage
from ovos_utils.fakebus import FakeBus

from ovos_audio.playback import PlaybackThread
from ovos_audio.service import PlaybackService


class _DummyValidator(TTSValidator):
    def validate_dependencies(self):
        pass

    def validate_lang(self):
        pass

    def validate_connection(self):
        pass

    def get_tts_class(self):
        return _RealShutdownTTS


class _RealShutdownTTS(TTS):
    """Minimal TTS subclass that inherits the real TTS.shutdown() / TTS.stop()."""

    def __init__(self, config=None):
        super().__init__(config=config or {}, validator=_DummyValidator(self))
        self.shutdown_called = False

    def get_tts(self, sentence, wav_file, lang=None):
        return wav_file, None

    def shutdown(self):
        self.shutdown_called = True
        super().shutdown()


class _SlowShutdownTTS(_RealShutdownTTS):
    """TTS subclass that pauses inside shutdown() so concurrent handlers can run."""

    def __init__(self, entered: Event, release: Event, config=None):
        super().__init__(config=config)
        self._entered = entered
        self._release = release

    def shutdown(self):
        self._entered.set()
        self._release.wait(timeout=3)
        super().shutdown()


class _DirectStopTTS(_RealShutdownTTS):
    """TTS subclass that stops a captured PlaybackThread reference directly."""

    def __init__(self, thread_to_stop, config=None):
        super().__init__(config=config)
        self._thread_to_stop = thread_to_stop

    def shutdown(self):
        self.shutdown_called = True
        self._thread_to_stop.stop()


class TestTtsReloadPlaybackThread(unittest.TestCase):
    def setUp(self):
        # Collect any unreferenced TTS instances from earlier tests before
        # starting our PlaybackThread, since TTS.__del__() calls TTS.playback.stop().
        gc.collect()
        self._prev_tts_playback = TTS.playback
        self._prev_tts_queue = TTS.queue
        self.bus = FakeBus()
        self.queue = Queue()
        TTS.queue = self.queue
        with patch("ovos_audio.playback.TTSTransformersService") as mock_tx:
            mock_tx.return_value.transform.side_effect = lambda data, ctx: (data, ctx)
            self.playback = PlaybackThread(self.queue, self.bus)
        self.playback.start()

        self.svc = PlaybackService.__new__(PlaybackService)
        self.svc.bus = self.bus
        self.svc.config = {}
        self.svc.lock = Lock()
        self.svc.playback_lock = Lock()
        self.svc.validate_source = False
        self.svc.tts = None
        self.svc._tts_hash = None
        self.svc.fallback_tts = None
        self.svc._fallback_tts_hash = None
        self.svc.disable_reload = False
        self.svc.disable_fallback = False
        self.svc._stop_generation = 0
        self.svc._pending_requests = set()
        self.svc._holder = None
        self.svc.dialog_transform = MagicMock()
        self.svc.playback_thread = self.playback
        self.svc.status = MagicMock()
        self.svc.audio = None
        self.svc.installer = None

    def tearDown(self):
        if self.svc.tts:
            PlaybackService._shutdown_tts(self.svc.tts)
            self.svc.tts = None
        if self.svc.fallback_tts:
            PlaybackService._shutdown_tts(self.svc.fallback_tts)
            self.svc.fallback_tts = None
        if self.svc.playback_thread and self.svc.playback_thread.is_alive():
            self.svc.playback_thread.shutdown()
            self.svc.playback_thread.join(timeout=5)
        if self.playback and self.playback.is_alive():
            self.playback.shutdown()
            self.playback.join(timeout=5)
        TTS.playback = self._prev_tts_playback
        TTS.queue = self._prev_tts_queue
        gc.collect()

    def _assert_playback_plays_entry(self, wav_path="/tmp/test_reload.wav"):
        played = []
        done = Event()

        def _fake_play_audio(path):
            played.append(path)
            proc = MagicMock()
            proc.communicate.return_value = (b"", b"")
            proc.wait.return_value = 0
            return proc

        self.bus.on(SpecMessage.AUDIO_OUTPUT_ENDED, lambda _m: done.set())
        with patch("ovos_audio.playback.play_audio", side_effect=_fake_play_audio), \
                patch("ovos_audio.playback.get_sound_duration", return_value=0.1):
            self.svc.playback_thread.queue.put(
                (wav_path, None, False, "test", Message(SpecMessage.SPEAK, {"utterance": "hi"}))
            )
            self.assertTrue(done.wait(timeout=3), "PlaybackThread did not play queued entry")
        self.assertEqual(played, [wav_path])

    def test_main_tts_reload_keeps_playback_thread_alive_and_plays(self):
        """Reloading tts.module shuts down the old engine without killing PlaybackThread."""
        tts_one = _RealShutdownTTS()
        tts_two = _RealShutdownTTS()

        cfg_one = {"tts": {"module": "plugin-one", "fallback_module": "", "preload_fallback": False}}
        with patch("ovos_audio.service.Configuration", return_value=cfg_one), \
                patch("ovos_audio.service.TTSFactory.create", return_value=tts_one):
            self.svc._maybe_reload_tts()

        self.assertIs(self.svc.tts, tts_one)
        self.assertIs(TTS.playback, self.playback)

        cfg_two = {"tts": {"module": "plugin-two", "fallback_module": "", "preload_fallback": False}}
        with patch("ovos_audio.service.Configuration", return_value=cfg_two), \
                patch("ovos_audio.service.TTSFactory.create", return_value=tts_two):
            self.svc._maybe_reload_tts()

        self.assertTrue(tts_one.shutdown_called)
        self.assertIs(self.svc.tts, tts_two)
        self.assertIs(self.svc.playback_thread, self.playback)
        self.assertFalse(self.svc.playback_thread._terminated)
        self.assertTrue(self.svc.playback_thread.is_alive())
        self.assertIs(TTS.playback, self.svc.playback_thread)

        # Garbage-collecting the retired TTS engine must not stop PlaybackThread via __del__
        del tts_one
        gc.collect()
        self.assertFalse(self.svc.playback_thread._terminated)
        self.assertTrue(self.svc.playback_thread.is_alive())

        self._assert_playback_plays_entry("/tmp/after_main_reload.wav")

    def test_fallback_tts_reload_keeps_playback_thread_alive(self):
        """Reloading a preloaded fallback TTS does not terminate PlaybackThread."""
        main_tts = _RealShutdownTTS()
        fb_one = _RealShutdownTTS()
        fb_two = _RealShutdownTTS()

        cfg_one = {
            "tts": {
                "module": "main",
                "fallback_module": "fb-one",
                "preload_fallback": True,
            }
        }
        with patch("ovos_audio.service.Configuration", return_value=cfg_one), \
                patch("ovos_audio.service.TTSFactory.create", side_effect=[main_tts, fb_one]):
            self.svc._maybe_reload_tts()

        self.assertIs(self.svc.fallback_tts, fb_one)

        cfg_two = {
            "tts": {
                "module": "main",
                "fallback_module": "fb-two",
                "preload_fallback": True,
            }
        }
        with patch("ovos_audio.service.Configuration", return_value=cfg_two), \
                patch("ovos_audio.service.TTSFactory.create", return_value=fb_two):
            self.svc._maybe_reload_tts()

        self.assertTrue(fb_one.shutdown_called)
        self.assertIs(self.svc.fallback_tts, fb_two)
        self.assertFalse(self.svc.playback_thread._terminated)
        self.assertTrue(self.svc.playback_thread.is_alive())

        self._assert_playback_plays_entry("/tmp/after_fallback_reload.wav")

    def test_concurrent_handle_stop_during_reload_has_no_attribute_error(self):
        """handle_stop() running concurrently with _shutdown_tts() never sees TTS.playback=None."""
        entered = Event()
        release = Event()
        tts_one = _SlowShutdownTTS(entered, release)
        tts_two = _RealShutdownTTS()

        cfg_one = {"tts": {"module": "slow", "fallback_module": "", "preload_fallback": False}}
        with patch("ovos_audio.service.Configuration", return_value=cfg_one), \
                patch("ovos_audio.service.TTSFactory.create", return_value=tts_one):
            self.svc._maybe_reload_tts()

        def _do_reload():
            cfg_two = {"tts": {"module": "next", "fallback_module": "", "preload_fallback": False}}
            with patch("ovos_audio.service.Configuration", return_value=cfg_two), \
                    patch("ovos_audio.service.TTSFactory.create", return_value=tts_two):
                self.svc._maybe_reload_tts()

        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(_do_reload)
            self.assertTrue(entered.wait(timeout=3))

            # TTS.playback must remain valid while shutdown() is executing
            self.assertIsNotNone(TTS.playback)
            self.svc._pending_requests.add(object())
            self.svc.handle_stop(Message("ovos.stop"))

            release.set()
            future.result(timeout=5)
        self.assertTrue(self.svc.playback_thread.is_alive())

    def test_reload_recovery_gc_does_not_clear_new_queue(self):
        """GC on a retired PlaybackThread must not wipe the replacement thread's queue."""
        enclosure = MagicMock()
        self.playback.enclosure = enclosure
        rogue_tts = _DirectStopTTS(self.playback)
        next_tts = _RealShutdownTTS()

        cfg_one = {"tts": {"module": "rogue", "fallback_module": "", "preload_fallback": False}}
        with patch("ovos_audio.service.Configuration", return_value=cfg_one), \
                patch("ovos_audio.service.TTSFactory.create", return_value=rogue_tts):
            self.svc._maybe_reload_tts()

        cfg_two = {"tts": {"module": "clean", "fallback_module": "", "preload_fallback": False}}
        with patch("ovos_audio.service.Configuration", return_value=cfg_two), \
                patch("ovos_audio.service.TTSFactory.create", return_value=next_tts), \
                patch("ovos_audio.playback.TTSTransformersService") as mock_tx:
            mock_tx.return_value.transform.side_effect = lambda data, ctx: (data, ctx)
            self.svc._maybe_reload_tts()

        self.assertTrue(rogue_tts.shutdown_called)
        self.assertFalse(self.playback.is_alive())
        self.assertIsNot(self.svc.playback_thread, self.playback)
        self.assertIsNot(self.svc.playback_thread.queue, self.playback.queue)
        self.assertIs(TTS.queue, self.svc.playback_thread.queue)
        self.assertIs(TTS.playback, self.svc.playback_thread)
        self.assertIs(self.svc.playback_thread.enclosure, enclosure)

        # Hold the new thread inside _play() on a first item so a second queued
        # item remains in TTS.queue while we drop references to the retired
        # PlaybackThread and rogue TTS and trigger gc.collect().
        first_started = Event()
        release_first = Event()
        all_done = Event()
        played = []

        def _fake_play_audio(path):
            played.append(path)
            if path == "/tmp/gc_first.wav":
                first_started.set()
                release_first.wait(timeout=3)
            proc = MagicMock()
            proc.communicate.return_value = (b"", b"")
            proc.wait.return_value = 0
            return proc

        self.bus.on(SpecMessage.AUDIO_OUTPUT_ENDED, lambda _m: all_done.set())
        with patch("ovos_audio.playback.play_audio", side_effect=_fake_play_audio), \
                patch("ovos_audio.playback.get_sound_duration", return_value=0.1):
            TTS.queue.put(
                ("/tmp/gc_first.wav", None, False, "test", Message(SpecMessage.SPEAK, {"utterance": "first"}))
            )
            self.assertTrue(first_started.wait(timeout=3), "New PlaybackThread did not start first item")

            TTS.queue.put(
                ("/tmp/gc_survives.wav", None, False, "test", Message(SpecMessage.SPEAK, {"utterance": "second"}))
            )
            self.playback = None
            del rogue_tts
            gc.collect()

            self.assertFalse(TTS.queue.empty(), "GC of retired PlaybackThread wiped the new queue")
            release_first.set()
            self.assertTrue(all_done.wait(timeout=3), "Queued item after GC did not finish playing")

        self.assertEqual(played, ["/tmp/gc_first.wav", "/tmp/gc_survives.wav"])
        self.assertFalse(self.svc.playback_thread._terminated)
        self.assertTrue(self.svc.playback_thread.is_alive())

    def test_failed_reload_after_direct_stop_still_leaves_live_playback_thread(self):
        """If TTSFactory.create() fails after a direct stop, TTS.playback is already updated."""
        rogue_tts = _DirectStopTTS(self.playback)

        cfg_one = {"tts": {"module": "rogue", "fallback_module": "", "preload_fallback": False}}
        with patch("ovos_audio.service.Configuration", return_value=cfg_one), \
                patch("ovos_audio.service.TTSFactory.create", return_value=rogue_tts):
            self.svc._maybe_reload_tts()

        cfg_two = {"tts": {"module": "broken", "fallback_module": "", "preload_fallback": False}}
        with patch("ovos_audio.service.Configuration", return_value=cfg_two), \
                patch("ovos_audio.service.TTSFactory.create", side_effect=RuntimeError("boom")), \
                patch("ovos_audio.playback.TTSTransformersService") as mock_tx:
            mock_tx.return_value.transform.side_effect = lambda data, ctx: (data, ctx)
            with self.assertRaises(RuntimeError):
                self.svc._maybe_reload_tts()

        self.assertIsNot(self.svc.playback_thread, self.playback)
        self.assertIs(TTS.playback, self.svc.playback_thread)
        self.assertFalse(self.svc.playback_thread._terminated)
        self.assertTrue(self.svc.playback_thread.is_alive())

    def test_service_shutdown_stops_and_joins_playback_thread(self):
        """PlaybackService.shutdown() cleanly stops and joins PlaybackThread after reloads."""
        tts_one = _RealShutdownTTS()
        tts_two = _RealShutdownTTS()

        cfg_one = {"tts": {"module": "plugin-one", "fallback_module": "", "preload_fallback": False}}
        with patch("ovos_audio.service.Configuration", return_value=cfg_one), \
                patch("ovos_audio.service.TTSFactory.create", return_value=tts_one):
            self.svc._maybe_reload_tts()

        cfg_two = {"tts": {"module": "plugin-two", "fallback_module": "", "preload_fallback": False}}
        with patch("ovos_audio.service.Configuration", return_value=cfg_two), \
                patch("ovos_audio.service.TTSFactory.create", return_value=tts_two):
            self.svc._maybe_reload_tts()

        self.assertTrue(self.svc.playback_thread.is_alive())
        self.svc.shutdown()
        self.assertTrue(self.svc.playback_thread._terminated)
        self.assertFalse(self.svc.playback_thread.is_alive())


if __name__ == "__main__":
    unittest.main()
