"""A stop drops speech and sounds that arrived before it and did not play yet.

The bus runs every handler on its own pool thread, so a later `speak` waits on
`playback_lock` while an earlier one is in synthesis. The tests use that same
emitter and a TTS whose synthesis blocks until the test releases it.
"""
import os
import tempfile
import time
import unittest
from queue import Queue
from threading import Event, Lock
from unittest.mock import MagicMock, patch

from ovos_bus_client.message import Message
from ovos_spec_tools import SpecMessage
from ovos_utils.fakebus import FakeBus
from pyee.executor import ExecutorEventEmitter

from ovos_audio.service import PlaybackService


class FakePlayback:
    def __init__(self):
        self.queue = Queue()
        self._now_playing = None

    def clear(self):
        while not self.queue.empty():
            self.queue.get()


class GatedTTS:
    """Synthesis of an utterance blocks until its gate is opened, then queues
    the audio like the OPM TTS template does."""
    plugin_id = "gated-tts"

    def __init__(self, playback):
        self.playback = playback
        self.gates = {}
        self.executed = []

    def gate(self, utterance):
        self.gates[utterance] = Event()

    def execute(self, utterance, ident, listen=False, message=None):
        self.executed.append(utterance)
        if utterance in self.gates:
            self.gates[utterance].wait(5)
        self.playback.queue.put(utterance)


def settle():
    """Let the handler threads reach their next blocking point or finish."""
    time.sleep(0.3)


def wait_until(condition, timeout=2):
    end = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < end, "condition not reached"
        time.sleep(0.01)


class TestStopDropsPending(unittest.TestCase):
    def setUp(self):
        self.bus = FakeBus(emitter=ExecutorEventEmitter())
        self.playback = FakePlayback()
        self.tts = GatedTTS(self.playback)

        svc = PlaybackService.__new__(PlaybackService)
        svc.bus = self.bus
        svc.config = {}
        svc.lock = Lock()
        svc.playback_lock = Lock()
        svc.validate_source = False
        svc.tts = self.tts
        svc._tts_hash = svc._fallback_tts_hash = None
        svc.fallback_tts = None
        svc.disable_fallback = True
        svc._stop_generation = 0
        svc._pending_requests = set()
        svc._holder_arrived = None
        svc.dialog_transform = MagicMock()
        svc.dialog_transform.blacklisted_skills = []
        self.svc = svc

        self.bus.on(SpecMessage.SPEAK, svc.handle_speak)
        self.stop_done = Event()

        def stop_handler(message):
            svc.handle_stop(message)
            self.stop_done.set()

        self.bus.on(SpecMessage.AUDIO_STOP, stop_handler)
        self.bus.on(SpecMessage.AUDIO_QUEUE, svc.handle_queue_audio)

        self.seen = []
        for topic in ("mycroft.stop.handled", SpecMessage.AUDIO_OUTPUT_ENDED,
                      SpecMessage.MIC_LISTEN):
            self.bus.on(topic, lambda m: self.seen.append(m.msg_type))

    def tearDown(self):
        for event in self.tts.gates.values():
            event.set()
        self.bus.ee.shutdown()

    def speak(self, utterance, **data):
        self.bus.emit(Message(SpecMessage.SPEAK, {"utterance": utterance, **data}))

    def stop(self):
        """Send the stop and wait until a handler thread has processed it."""
        self.stop_done.clear()
        self.bus.emit(Message("mycroft.audio.speech.stop"))
        wait_until(self.stop_done.is_set)

    def queued(self):
        return list(self.playback.queue.queue)

    def test_speech_waiting_behind_synthesis_is_dropped(self):
        self.tts.gate("A")
        self.speak("A")
        wait_until(lambda: self.tts.executed == ["A"])
        self.speak("B")
        settle()

        self.stop()
        self.tts.gates["A"].set()
        settle()

        self.assertEqual(self.tts.executed, ["A"])
        self.assertEqual(self.queued(), [])

    def test_speech_in_synthesis_at_stop_is_not_queued(self):
        self.playback.queue.put("A")
        self.playback._now_playing = ("A",)
        self.tts.gate("B")
        self.speak("B")
        wait_until(lambda: self.tts.executed == ["B"])

        self.stop()
        self.assertEqual(self.queued(), [])
        self.tts.gates["B"].set()
        settle()

        self.assertEqual(self.queued(), [])

    def test_speech_after_stop_plays(self):
        self.tts.gate("B")
        self.speak("B")
        wait_until(lambda: self.tts.executed == ["B"])
        self.stop()
        self.speak("C")
        self.tts.gates["B"].set()
        wait_until(lambda: self.queued() == ["C"])

        self.assertEqual(self.tts.executed, ["B", "C"])

    def test_stop_with_nothing_pending_does_nothing(self):
        self.stop()
        settle()

        self.assertNotIn("mycroft.stop.handled", self.seen)

    def test_stop_with_pending_speech_is_handled(self):
        self.tts.gate("A")
        self.speak("A")
        wait_until(lambda: self.tts.executed == ["A"])
        self.stop()
        wait_until(lambda: "mycroft.stop.handled" in self.seen)

    def test_dropped_speech_ends_output_and_does_not_listen(self):
        self.tts.gate("A")
        self.speak("A")
        wait_until(lambda: self.tts.executed == ["A"])
        self.speak("B", expect_response=True)
        settle()

        self.stop()
        self.tts.gates["A"].set()
        settle()

        wait_until(lambda: self.seen.count(SpecMessage.AUDIO_OUTPUT_ENDED) == 2)
        settle()
        self.assertNotIn(SpecMessage.MIC_LISTEN, self.seen)

    def test_dropped_speech_keeps_output_open_while_audio_plays(self):
        self.playback._now_playing = ("A",)
        self.tts.gate("B")
        self.speak("B")
        wait_until(lambda: self.tts.executed == ["B"])
        self.stop()
        self.tts.gates["B"].set()
        settle()

        # the playback thread sends the end signal when the playing audio ends
        self.assertNotIn(SpecMessage.AUDIO_OUTPUT_ENDED, self.seen)

    def test_queued_sound_waiting_behind_synthesis_is_dropped(self):
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            sound = f.name
        self.addCleanup(os.unlink, sound)
        sound_queue = Queue()
        with patch("ovos_audio.service.TTS.queue", sound_queue):
            self.tts.gate("A")
            self.speak("A")
            wait_until(lambda: self.tts.executed == ["A"])
            self.bus.emit(Message(SpecMessage.AUDIO_QUEUE, {"uri": sound}))
            settle()

            self.stop()
            self.tts.gates["A"].set()
            settle()

            self.assertTrue(sound_queue.empty())

    def test_only_the_request_in_synthesis_at_the_stop_is_marked(self):
        self.tts.gate("B")
        self.speak("B")
        wait_until(lambda: self.tts.executed == ["B"])
        self.assertFalse(self.svc._holder_is_stopped())

        self.stop()
        self.assertTrue(self.svc._holder_is_stopped())

        self.tts.gate("C")
        self.speak("C")
        self.tts.gates["B"].set()
        wait_until(lambda: self.tts.executed == ["B", "C"])
        self.assertFalse(self.svc._holder_is_stopped())


class TestPlaybackThreadDropsCancelledAudio(unittest.TestCase):
    """The real PlaybackThread with a fake player."""

    def setUp(self):
        from ovos_audio.playback import PlaybackThread
        self.bus = FakeBus()
        self.seen = []
        for topic in (SpecMessage.AUDIO_OUTPUT_STARTED, SpecMessage.AUDIO_OUTPUT_ENDED,
                      SpecMessage.MIC_LISTEN):
            self.bus.on(topic, lambda m: self.seen.append(m.msg_type))
        self.played = []
        patcher = patch("ovos_audio.playback.play_audio",
                        side_effect=lambda data: self.played.append(data))
        patcher.start()
        self.addCleanup(patcher.stop)
        with patch("ovos_audio.playback.Configuration", return_value={}):
            self.thread = PlaybackThread(Queue(), self.bus)
        self.thread.start()
        self.addCleanup(self.thread.shutdown)

    def put(self, name):
        self.thread.queue.put((name, None, True, "tts",
                               Message(SpecMessage.SPEAK, {"utterance": name})))

    def test_audio_of_a_cancelled_request_does_not_play_or_open_the_mic(self):
        self.thread.drop_incoming = lambda: True
        self.put("B.wav")
        wait_until(self.thread.queue.empty)
        settle()
        self.assertEqual(self.played, [])
        self.assertEqual(self.seen, [])

        self.thread.drop_incoming = lambda: False
        self.put("C.wav")
        wait_until(lambda: SpecMessage.MIC_LISTEN in self.seen)
        self.assertEqual(self.played, ["C.wav"])


if __name__ == "__main__":
    unittest.main()
