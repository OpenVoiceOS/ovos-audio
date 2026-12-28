"""A stop drops speech and sounds that arrived before it and did not play yet.

The bus runs every handler on its own pool thread, so a later `speak` waits on
`playback_lock` while an earlier one is in synthesis. The tests use that same
emitter and a TTS whose synthesis blocks until the test releases it.
"""
import os
import tempfile
import time
import unittest
import uuid
import wave
from queue import Queue
from threading import Event, Lock, Semaphore, Thread
from unittest.mock import MagicMock, PropertyMock, patch

from ovos_bus_client.message import Message
from ovos_spec_tools import SpecMessage
from ovos_utils.fakebus import FakeBus
from pyee.executor import ExecutorEventEmitter

from ovos_audio.service import PlaybackService


class FakePlayback:
    def __init__(self):
        self.queue = Queue()
        self._now_playing = None
        self.cancelled = []

    def cancel(self, message):
        self.cancelled.append(message)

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


def make_service(bus, tts):
    svc = PlaybackService.__new__(PlaybackService)
    svc.bus = bus
    svc.config = {}
    svc.lock = Lock()
    svc.playback_lock = Lock()
    svc.validate_source = False
    svc.tts = tts
    svc._tts_hash = svc._fallback_tts_hash = None
    svc.fallback_tts = None
    svc.disable_fallback = True
    svc._stop_generation = 0
    svc._pending_requests = set()
    svc._holder = None
    svc.dialog_transform = MagicMock()
    svc.dialog_transform.blacklisted_skills = []
    return svc


class TestStopDropsPending(unittest.TestCase):
    def setUp(self):
        self.bus = FakeBus(emitter=ExecutorEventEmitter())
        self.playback = FakePlayback()
        self.tts = GatedTTS(self.playback)

        svc = make_service(self.bus, self.tts)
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

    def test_only_the_request_in_synthesis_at_the_stop_is_cancelled(self):
        self.tts.gate("B")
        self.speak("B")
        wait_until(lambda: self.tts.executed == ["B"])

        self.stop()
        self.assertEqual([m.data["utterance"] for m in self.playback.cancelled], ["B"])

        self.tts.gate("C")
        self.speak("C")
        self.tts.gates["B"].set()
        wait_until(lambda: self.tts.executed == ["B", "C"])
        self.assertEqual([m.data["utterance"] for m in self.playback.cancelled], ["B"])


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
        message = Message(SpecMessage.SPEAK, {"utterance": name})
        self.thread.queue.put((name, None, True, "tts", message))
        return message

    def test_audio_of_a_cancelled_request_does_not_play_or_open_the_mic(self):
        cancelled = self.put("B.wav")
        self.thread.cancel(cancelled)
        wait_until(self.thread.queue.empty)
        settle()
        self.assertEqual(self.played, [])
        self.assertEqual(self.seen, [])

        self.put("C.wav")
        wait_until(lambda: SpecMessage.MIC_LISTEN in self.seen)
        self.assertEqual(self.played, ["C.wav"])

    def test_cancel_holds_after_the_tts_plugin_changes_the_message(self):
        message = Message(SpecMessage.SPEAK, {"utterance": "One. Two."})
        self.thread.cancel(message)
        # the TTS template of ovos-plugin-manager does this for each chunk
        message.data["utterance"] = "Two."
        self.thread.queue.put(("B.wav", None, True, "tts", message))

        self.put("C.wav")
        wait_until(lambda: SpecMessage.MIC_LISTEN in self.seen)
        self.assertEqual(self.played, ["C.wav"])

    def test_a_request_with_equal_content_is_not_cancelled(self):
        cancelled = Message(SpecMessage.SPEAK, {"utterance": "same"})
        self.thread.cancel(cancelled)

        self.put("same")
        wait_until(lambda: SpecMessage.MIC_LISTEN in self.seen)
        self.assertEqual(self.played, ["same"])


class HookedQueue(Queue):
    """The playback thread blocks right after it took its first entry, until
    the test releases it."""

    def __init__(self):
        super().__init__()
        self.taken = Event()
        self.release = Event()
        self.next_get = Event()

    def get(self, block=True, timeout=None):
        if self.taken.is_set():
            self.next_get.set()
            return super().get(block, timeout=0.05)
        item = super().get(block, timeout)
        self.taken.set()
        self.release.wait(5)
        return item


class QueueingTTS:
    """Queues one audio entry like the OPM TTS template, then waits until the
    playback thread holds it."""
    plugin_id = "queueing-tts"

    def __init__(self, playback):
        self.playback = playback
        self.synthesising = Event()
        self.synthesised = Event()

    def execute(self, utterance, ident, listen=False, message=None):
        self.synthesising.set()
        self.synthesised.wait(5)
        self.playback.queue.put((utterance, None, listen, "tts", message))
        self.playback.queue.taken.wait(5)


class TestCancelledEntryTakenAtTheEndOfItsRequest(unittest.TestCase):
    """The playback thread takes the entry of a cancelled request when the
    request ends. The service state no longer shows the cancelled request, so
    the decision must come from the entry."""

    def setUp(self):
        from ovos_audio.playback import PlaybackThread
        self.bus = FakeBus()
        self.played = []
        self.played_event = Event()

        def play(data):
            self.played.append(data)
            self.played_event.set()

        patcher = patch("ovos_audio.playback.play_audio", side_effect=play)
        patcher.start()
        self.addCleanup(patcher.stop)
        with patch("ovos_audio.playback.Configuration", return_value={}):
            self.playback = PlaybackThread(HookedQueue(), self.bus)
        self.tts = QueueingTTS(self.playback)
        self.svc = make_service(self.bus, self.tts)
        self.svc.tts.playback = self.playback
        self.playback.start()
        self.addCleanup(self.stop_threads)
        self.handler = Thread(target=self.svc.handle_speak, daemon=True,
                              args=(Message(SpecMessage.SPEAK, {"utterance": "B.wav"}),))

    def stop_threads(self):
        self.tts.synthesised.set()
        self.playback.queue.release.set()
        self.handler.join(5)
        self.playback.shutdown()
        self.playback.join(5)

    def test_the_entry_is_dropped(self):
        self.handler.start()
        self.assertTrue(self.tts.synthesising.wait(5))
        self.svc.handle_stop(Message(SpecMessage.AUDIO_STOP))

        self.tts.synthesised.set()
        self.assertTrue(self.playback.queue.taken.wait(5))
        self.handler.join(5)
        self.assertFalse(self.handler.is_alive())
        self.assertIsNone(self.svc._holder)

        self.playback.queue.release.set()
        self.assertTrue(self.playback.queue.next_get.wait(5))
        self.assertEqual(self.played, [])

        self.playback.queue.put(("C.wav", None, False, "tts",
                                 Message(SpecMessage.SPEAK, {"utterance": "C"})))
        self.assertTrue(self.played_event.wait(5))
        self.assertEqual(self.played, ["C.wav"])


class TestStopHandledSignal(unittest.TestCase):
    def setUp(self):
        self.bus = FakeBus()
        self.playback = FakePlayback()
        self.tts = GatedTTS(self.playback)
        self.svc = make_service(self.bus, self.tts)
        self.seen = []
        self.bus.on("mycroft.stop.handled", self.seen.append)
        self.handler = None
        self.addCleanup(self.finish)

    def finish(self):
        for gate in self.tts.gates.values():
            gate.set()
        if self.handler:
            self.handler.join(5)

    def test_handled_when_audio_played(self):
        self.playback._now_playing = ("A",)
        self.svc.handle_stop(Message(SpecMessage.AUDIO_STOP))

        self.assertEqual([m.data for m in self.seen], [{"by": "TTS"}])

    def test_handled_when_a_request_is_pending(self):
        self.tts.gate("A")
        self.handler = Thread(target=self.svc.handle_speak, daemon=True,
                              args=(Message(SpecMessage.SPEAK, {"utterance": "A"}),))
        self.handler.start()
        wait_until(lambda: self.tts.executed == ["A"])
        self.svc.handle_stop(Message(SpecMessage.AUDIO_STOP))

        self.assertEqual([m.data for m in self.seen], [{"by": "TTS"}])

    def test_not_emitted_when_nothing_played_or_pending(self):
        self.svc.handle_stop(Message(SpecMessage.AUDIO_STOP))

        self.assertEqual(self.seen, [])

    def test_two_stops_for_one_pending_request_emit_it_once(self):
        self.tts.gate("A")
        self.handler = Thread(target=self.svc.handle_speak, daemon=True,
                              args=(Message(SpecMessage.SPEAK, {"utterance": "A"}),))
        self.handler.start()
        wait_until(lambda: self.tts.executed == ["A"])
        self.svc.handle_stop(Message(SpecMessage.AUDIO_STOP))
        self.svc.handle_stop(Message(SpecMessage.AUDIO_STOP))

        self.assertEqual(len(self.seen), 1)


class TestStopDuringTheStartOfALaterRequest(unittest.TestCase):
    def test_the_later_request_is_not_cancelled(self):
        playback = FakePlayback()
        tts = GatedTTS(playback)
        svc = make_service(FakeBus(), tts)
        tts.gate("late")
        in_stop, go = Event(), Event()
        self.addCleanup(tts.gates["late"].set)
        self.addCleanup(go.set)

        def is_speaking():
            # handle_stop reads this after the new generation, before the holder
            in_stop.set()
            go.wait(5)
            return False

        with patch.object(PlaybackService, "is_speaking", new_callable=PropertyMock,
                          side_effect=is_speaking):
            stop = Thread(target=svc.handle_stop, daemon=True,
                          args=(Message(SpecMessage.AUDIO_STOP),))
            stop.start()
            self.assertTrue(in_stop.wait(5))
            handler = Thread(target=svc.handle_speak, daemon=True,
                             args=(Message(SpecMessage.SPEAK, {"utterance": "late"}),))
            handler.start()
            wait_until(lambda: tts.executed == ["late"])
            go.set()
            stop.join(5)
            tts.gates["late"].set()
            handler.join(5)

        self.assertEqual(playback.cancelled, [])
        self.assertEqual(list(playback.queue.queue), ["late"])


class BlockingProcess:
    """A player process that plays until it is terminated."""

    def __init__(self):
        self.done = Event()

    def communicate(self):
        self.done.wait(5)

    wait = communicate

    def terminate(self):
        self.done.set()


class BlockingPlayerCase(unittest.TestCase):
    """The real PlaybackThread with a player that blocks."""

    def setUp(self):
        from ovos_audio.playback import PlaybackThread
        self.bus = FakeBus()
        self.seen = []
        for topic in (SpecMessage.AUDIO_OUTPUT_STARTED, SpecMessage.AUDIO_OUTPUT_ENDED,
                      SpecMessage.MIC_LISTEN):
            self.bus.on(topic, lambda m: self.seen.append(m.msg_type))
        self.played = []
        self.processes = []

        def play(data):
            process = BlockingProcess()
            self.processes.append(process)
            self.played.append(data)
            return process

        for target, kwargs in (("play_audio", {"side_effect": play}),
                               ("Configuration", {"return_value": {}})):
            patcher = patch(f"ovos_audio.playback.{target}", **kwargs)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.playback = PlaybackThread(Queue(), self.bus)
        self.addCleanup(self.stop_playback)

    def stop_playback(self):
        self.playback.shutdown()
        for process in self.processes:
            process.terminate()
        self.playback.join(5)


class TestDiscardedLastEntry(BlockingPlayerCase):
    def test_it_ends_the_output_that_an_earlier_entry_started(self):
        self.playback.start()
        request = Message(SpecMessage.SPEAK, {"utterance": "One. Two."})
        self.playback.queue.put(("one.wav", None, False, "tts", request))
        wait_until(lambda: self.played == ["one.wav"])
        self.playback.cancel(request)
        self.playback.queue.put(("two.wav", None, True, "tts", request))
        self.processes[0].terminate()

        wait_until(lambda: SpecMessage.AUDIO_OUTPUT_ENDED in self.seen)
        self.assertEqual(self.seen, [SpecMessage.AUDIO_OUTPUT_STARTED,
                                     SpecMessage.AUDIO_OUTPUT_ENDED])
        self.assertEqual(self.played, ["one.wav"])


class TestStopBetweenTwoChunksOfTheTemplate(BlockingPlayerCase):
    """The TTS template of ovos-plugin-manager and the real handlers. The stop
    arrives while chunk 1 plays and chunk 2 is in synthesis."""

    def setUp(self):
        super().setUp()
        from ovos_plugin_manager.templates.tts import TTS
        second_in_synthesis = self.second_in_synthesis = Event()
        second_synthesised = self.second_synthesised = Event()

        class Engine(TTS):
            plugin_id = "two-chunk-tts"

            def get_tts(self, sentence, wav_file, **kwargs):
                if "Second" in sentence:
                    second_in_synthesis.set()
                    second_synthesised.wait(5)
                with wave.open(wav_file, "wb") as f:
                    f.setnchannels(1)
                    f.setsampwidth(2)
                    f.setframerate(16000)
                    f.writeframes(bytes(320))
                return wav_file, None

        for name in ("queue", "playback"):
            self.addCleanup(setattr, TTS, name, TTS.__dict__.get(name))
        TTS.queue = self.playback.queue
        tts = Engine(config={"sentence_tokenize": True, "enable_cache": False},
                     audio_ext="wav")
        tts.init(self.bus, self.playback)
        self.svc = make_service(self.bus, tts)
        # a tag of letters, so that no run reads the audio of another run
        tag = uuid.uuid4().hex.translate(str.maketrans("0123456789", "ghijklmnop"))
        self.handler = Thread(target=self.svc.handle_speak, daemon=True, args=(
            Message(SpecMessage.SPEAK, {"utterance": f"First sentence {tag}. Second sentence {tag}."}),))
        self.addCleanup(self.handler.join, 5)
        self.addCleanup(second_synthesised.set)

    def test_chunk_two_does_not_play(self):
        self.handler.start()
        self.assertTrue(self.second_in_synthesis.wait(5))
        wait_until(lambda: len(self.played) == 1)
        self.svc.handle_stop(Message(SpecMessage.AUDIO_STOP))

        # the handler clears the queue when synthesis ends: let the thread
        # take chunk 2 first
        clear = self.playback.clear

        def clear_after_the_entry_is_taken():
            wait_until(self.playback.queue.empty)
            clear()

        self.playback.clear = clear_after_the_entry_is_taken
        self.second_synthesised.set()
        self.handler.join(5)
        self.assertFalse(self.handler.is_alive())

        self.playback.queue.put(("marker.wav", None, False, "tts",
                                 Message(SpecMessage.SPEAK, {"utterance": "marker"})))
        wait_until(lambda: "marker.wav" in self.played, timeout=12)
        self.assertEqual(self.played[1:], ["marker.wav"])


class TestStopStreamingTTS(unittest.TestCase):
    """Use OPM's streaming template and callbacks, with a fake player process."""

    def setUp(self):
        from ovos_plugin_manager.templates.tts import (
            TTS,
            StreamingTTS,
            StreamingTTSCallbacks,
        )

        between_chunks = self.between_chunks = Event()
        resume = self.resume = Event()

        class Engine(StreamingTTS):
            plugin_id = "test-streaming-tts"

            def shutdown(self):
                # The template's destructor stops the class-wide playback thread.
                pass

            async def stream_tts(self, sentence, **kwargs):
                yield b"first"
                if sentence == "interrupt":
                    between_chunks.set()
                    resume.wait(5)
                yield b"last"

        bus = FakeBus()
        self.seen = []
        for topic in (SpecMessage.AUDIO_OUTPUT_STARTED, SpecMessage.AUDIO_OUTPUT_ENDED,
                      SpecMessage.MIC_LISTEN, "ovos.common_play.unduck"):
            bus.on(topic, lambda m: self.seen.append(m.msg_type))
        for name in ("queue", "playback"):
            self.addCleanup(setattr, TTS, name, getattr(TTS, name))
        playback = MagicMock(_now_playing=None)
        playback.queue.empty.return_value = True
        engine = Engine(config={"enable_streaming": True, "enable_cache": False})
        engine.init(bus, playback, callbacks=StreamingTTSCallbacks(bus, play_args=["player"]))
        self.svc = make_service(bus, engine)
        self.player, self.next_player = MagicMock(), MagicMock()
        popen = patch("ovos_plugin_manager.templates.tts.subprocess.Popen",
                      side_effect=[self.player, self.next_player])
        popen.start()
        self.addCleanup(popen.stop)

    def speak(self, text):
        self.svc.handle_speak(Message(SpecMessage.SPEAK, {"utterance": text,
                                                          "expect_response": True}))

    def interrupt(self, text, ready):
        handler = Thread(target=self.speak, args=(text,), daemon=True)
        handler.start()
        try:
            self.assertTrue(ready.wait(5))
            self.svc.handle_stop(Message(SpecMessage.AUDIO_STOP))
            self.player.terminate.assert_called_once_with()
        finally:
            self.resume.set()
            handler.join(5)
        self.assertFalse(handler.is_alive())
        self.player.wait.assert_called_once_with()
        self.assertEqual(self.seen, [SpecMessage.AUDIO_OUTPUT_STARTED,
                                     "ovos.common_play.unduck", SpecMessage.AUDIO_OUTPUT_ENDED])

    def test_stop_between_chunks_then_speak_again(self):
        self.interrupt("interrupt", self.between_chunks)
        self.player.stdin.write.assert_called_once_with(b"first")

        self.seen.clear()
        self.speak("next")
        self.next_player.terminate.assert_not_called()
        self.assertEqual([c.args[0] for c in self.next_player.stdin.write.call_args_list],
                         [b"first", b"last"])
        self.assertEqual(self.seen, [SpecMessage.AUDIO_OUTPUT_STARTED, "ovos.common_play.unduck",
                                     SpecMessage.AUDIO_OUTPUT_ENDED, SpecMessage.MIC_LISTEN])

    def test_wav_open_failure_reaps_player_before_fallback(self):
        callbacks = self.svc.tts.callbacks
        self.svc._tts_hash = "main"
        self.svc.fallback_tts = MagicMock()

        at_fallback = []
        self.svc.fallback_tts.execute.side_effect = lambda *args, **kwargs: at_fallback.append(
            (self.player.stdin.close.called, self.player.wait.called, self.svc.tts.callbacks))
        with patch("ovos_plugin_manager.templates.tts.open", side_effect=OSError("cannot create WAV")):
            self.speak("fail")

        self.assertEqual(at_fallback, [(True, True, callbacks)])
        self.player.stdin.close.assert_called_once_with()
        self.player.wait.assert_called_once_with()
        self.assertEqual(self.seen, [SpecMessage.AUDIO_OUTPUT_STARTED,
                                     "ovos.common_play.unduck", SpecMessage.AUDIO_OUTPUT_ENDED])

    def test_stop_during_a_write_does_not_start_the_fallback(self):
        writing = Event()

        def write(chunk):
            writing.set()
            self.resume.wait(5)
            raise BrokenPipeError

        self.player.stdin.write.side_effect = write
        self.player.stdin.close.side_effect = BrokenPipeError
        self.svc._tts_hash = "main"
        self.svc.fallback_tts = MagicMock()
        self.interrupt("write", writing)
        self.svc.fallback_tts.execute.assert_not_called()

    def test_stop_while_the_fallback_player_drains(self):
        draining = Event()

        def wait():
            draining.set()
            self.resume.wait(5)

        self.player.wait.side_effect = wait
        self.svc._tts_hash = "main"
        self.svc.fallback_tts = self.svc.tts
        self.svc.tts = MagicMock(playback=self.svc.fallback_tts.playback)
        self.svc.tts.execute.side_effect = RuntimeError("main TTS unavailable")
        self.interrupt("drain", draining)


class TestTargetedStopSequence(unittest.TestCase):
    """What ovos-core sends for a targeted stop (ovos-core#1083): the
    forwarded utterance as `ovos.audio.stop` with the skill id, one more
    mirrored stop when the bus client bridge is on, then the confirmation of
    the skill, and no stop after it."""

    def setUp(self):
        self.bus = FakeBus(emitter=ExecutorEventEmitter())
        self.playback = FakePlayback()
        self.tts = GatedTTS(self.playback)
        self.svc = make_service(self.bus, self.tts)
        self.stops_done = Semaphore(0)

        def stop_handler(message):
            self.svc.handle_stop(message)
            self.stops_done.release()

        self.bus.on(SpecMessage.AUDIO_STOP, stop_handler)
        self.bus.on(SpecMessage.SPEAK, self.svc.handle_speak)

    def tearDown(self):
        self.bus.ee.shutdown()

    def targeted_stop(self, copies):
        utterance = Message("recognizer_loop:utterance", {"utterances": ["stop"]},
                            {"session": {"session_id": "default"},
                             "utterance_id": "utt-1"})
        stop = utterance.forward(SpecMessage.AUDIO_STOP, {"skill_id": "timer.skill"})
        for _ in range(copies):
            self.bus.emit(stop.forward(SpecMessage.AUDIO_STOP, stop.data))
        for _ in range(copies):
            self.assertTrue(self.stops_done.acquire(timeout=5))

    def confirmation_is_queued(self, copies):
        self.tts.gate("old")
        self.bus.emit(Message(SpecMessage.SPEAK, {"utterance": "old"}))
        wait_until(lambda: self.tts.executed == ["old"])

        self.targeted_stop(copies)
        self.bus.emit(Message(SpecMessage.SPEAK, {"utterance": "timer stopped"}))
        self.tts.gates["old"].set()
        wait_until(lambda: self.tts.executed == ["old", "timer stopped"])
        wait_until(lambda: list(self.playback.queue.queue) == ["timer stopped"])

    def test_one_stop(self):
        self.confirmation_is_queued(1)

    def test_two_stops(self):
        self.confirmation_is_queued(2)

    def test_a_stop_after_the_confirmation_drops_it(self):
        """The sender must send no stop after the confirmation
        (docs/playback-service.md, `handle_stop`)."""
        self.tts.gate("old")
        self.bus.emit(Message(SpecMessage.SPEAK, {"utterance": "old"}))
        wait_until(lambda: self.tts.executed == ["old"])
        self.targeted_stop(1)
        self.tts.gate("timer stopped")
        self.bus.emit(Message(SpecMessage.SPEAK, {"utterance": "timer stopped"}))
        self.tts.gates["old"].set()
        wait_until(lambda: self.tts.executed == ["old", "timer stopped"])
        self.targeted_stop(1)
        self.tts.gates["timer stopped"].set()
        wait_until(lambda: not self.svc._pending_requests and self.svc.playback_lock.acquire(False))
        self.svc.playback_lock.release()
        self.assertEqual(list(self.playback.queue.queue), [])


if __name__ == "__main__":
    unittest.main()
