"""A `speak` that no TTS engine can synthesize still ends the turn.

OVOS-AUDIO-1 §3.2: `ovos.audio.output.ended` fires once the queue empties, also
"by giving up on the failed" segments. §4.4: `ovos.mic.listen` follows it, and
only a stop suppresses it.
"""
import base64
import time
import unittest
from threading import Event
from unittest.mock import MagicMock, patch

from ovos_bus_client.message import Message
from ovos_bus_client.session import Session
from ovos_plugin_manager.templates.tts import StreamingTTS, StreamingTTSCallbacks
from ovos_spec_tools import SpecMessage
from ovoscope.audio import MockTTS, PlaybackServiceHarness

STARTED = SpecMessage.AUDIO_OUTPUT_STARTED.value
ENDED = SpecMessage.AUDIO_OUTPUT_ENDED.value
LISTEN = SpecMessage.MIC_LISTEN.value
SPEECH = SpecMessage.AUDIO_SPEECH.value


class FailingTTS(MockTTS):
    """Raises for a sentence that contains "bad", after `before_failure`."""

    def __init__(self, **config):
        super().__init__(config={"enable_cache": False, **config})
        self.before_failure = lambda: None

    def get_tts(self, sentence, wav_file, lang=None, voice=None):
        if "bad" in sentence:
            self.before_failure()
            raise RuntimeError("no audio")
        return super().get_tts(sentence, wav_file, lang, voice)


class FailingStream(StreamingTTS):
    """Fails after the stream started; its callbacks send the end signals."""

    def init(self, bus, playback):
        super().init(bus, playback, StreamingTTSCallbacks(bus, play_args=["cat"]))

    async def stream_tts(self, sentence, **kwargs):
        raise RuntimeError("no audio")
        yield b""

    def __del__(self):
        """As MockTTS: a collected engine must not stop the shared playback thread."""


class FailedSynthesisCase(unittest.TestCase):
    def start(self, tts, fallback=None):
        h = PlaybackServiceHarness(tts=tts, modernize=True, validate_source=False)
        h.__enter__()
        self.addCleanup(h.__exit__, None, None, None)
        config = patch("ovos_audio.service.Configuration", return_value={"tts": {}})
        config.start()
        self.addCleanup(config.stop)
        h.svc._tts_hash = "main"
        h.svc.fallback_tts = fallback
        self.seen = []
        for topic in (STARTED, ENDED, LISTEN, SPEECH):
            h.bus.on(topic, self.seen.append)
        return h

    def topics(self):
        return [m.msg_type for m in self.seen]

    def assert_topics(self, *expected):
        end = time.monotonic() + 5
        while len(self.seen) < len(expected) and time.monotonic() < end:
            time.sleep(0.01)
        time.sleep(0.2)  # a second end signal would come now
        self.assertEqual(self.topics(), list(expected))

    @staticmethod
    def speak(h, utterance, listen=False, topic=SpecMessage.SPEAK, **context):
        h.bus.emit(Message(topic, {"utterance": utterance, "expect_response": listen,
                                   "listen": listen}, context))


class TestSpeakFails(FailedSynthesisCase):
    def test_plain_speak(self):
        self.speak(self.start(FailingTTS()), "bad")
        self.assert_topics(ENDED)

    def test_question_opens_the_microphone(self):
        self.speak(self.start(FailingTTS()), "bad", listen=True)
        self.assert_topics(ENDED, LISTEN)

    def test_signals_carry_the_session_of_the_request(self):
        self.speak(self.start(FailingTTS()), "bad", listen=True,
                   session=Session("kitchen").serialize())
        self.assert_topics(ENDED, LISTEN)
        self.assertEqual([m.context["session"]["session_id"] for m in self.seen],
                         ["kitchen", "kitchen"])

    def test_fallback_also_fails(self):
        self.speak(self.start(FailingTTS(), fallback=FailingTTS()), "bad", listen=True)
        self.assert_topics(ENDED, LISTEN)

    def test_fallback_speaks(self):
        fallback = MockTTS()
        self.speak(self.start(FailingTTS(), fallback=fallback), "bad", listen=True)
        self.assert_topics(STARTED, ENDED, LISTEN)
        self.assertEqual(fallback.spoken_utterances, ["bad"])

    def test_streaming_engine_sends_its_own_end(self):
        h = self.start(FailingStream(config={"enable_streaming": True, "enable_cache": False}))
        self.speak(h, "bad", listen=True)
        self.assert_topics(STARTED, ENDED, LISTEN)

    def test_stop_during_the_failed_synthesis(self):
        tts = FailingTTS()
        h = self.start(tts)
        tts.before_failure = lambda: h.svc.handle_stop(Message(SpecMessage.AUDIO_STOP))
        self.speak(h, "bad", listen=True)
        self.assert_topics(ENDED)


class TestLaterRequestFails(FailedSynthesisCase):
    """Audio of one session plays while the synthesis of another one fails."""

    def play_then_fail(self, first_listen, second_listen):
        h = self.start(FailingTTS())
        playing, over = Event(), Event()
        self.addCleanup(over.set)
        process = MagicMock()
        process.communicate.side_effect = lambda: (playing.set(), over.wait(5))
        with patch("ovos_audio.playback.play_audio", return_value=process):
            self.speak(h, "good", listen=first_listen, session=Session("first").serialize())
            self.assertTrue(playing.wait(5))
            self.speak(h, "bad", listen=second_listen, session=Session("second").serialize())
            over.set()
            self.assert_topics(STARTED, ENDED, *[LISTEN] * (first_listen or second_listen))
        return [m.context["session"]["session_id"] for m in self.seen]

    def test_a_question_that_played_opens_the_microphone(self):
        self.assertEqual(self.play_then_fail(True, False), ["first"] * 3)

    def test_a_question_that_failed_opens_the_microphone(self):
        self.assertEqual(self.play_then_fail(False, True), ["first", "first", "second"])

    def test_two_questions_open_the_microphone_once(self):
        self.assertEqual(self.play_then_fail(True, True), ["first"] * 3)

    def test_two_statements(self):
        self.assertEqual(self.play_then_fail(False, False), ["first"] * 2)


class TestSecondSentenceFails(FailedSynthesisCase):
    def setUp(self):
        self.tts = FailingTTS(sentence_tokenize=True)
        self.h = self.start(self.tts)

    def test_first_sentence_still_plays(self):
        playing, over = Event(), Event()
        self.addCleanup(over.set)
        process = MagicMock()
        process.communicate.side_effect = lambda: (playing.set(), over.wait(5))
        self.tts.before_failure = lambda: playing.wait(5)
        with patch("ovos_audio.playback.play_audio", return_value=process):
            self.speak(self.h, "This is good. This is bad.", listen=True)
            self.assertEqual(self.topics(), [STARTED])
            over.set()
            self.assert_topics(STARTED, ENDED, LISTEN)

    def test_first_sentence_is_over(self):
        ended = Event()
        self.h.bus.on(ENDED, lambda m: ended.set())
        self.tts.before_failure = lambda: ended.wait(5)
        self.speak(self.h, "This is good. This is bad.", listen=True)
        self.assert_topics(STARTED, ENDED, LISTEN)


class TestRemoteRenderingFails(FailedSynthesisCase):
    def test_no_engine_can_speak(self):
        self.speak(self.start(FailingTTS()), "bad", listen=True, topic=SpecMessage.SPEAK_B64)
        self.assert_topics(SPEECH, LISTEN)
        data = self.seen[0].data
        self.assertIsNone(data["audio"])
        self.assertEqual((data["utterance"], data["listen"]), ("bad", True))

    def test_fallback_synthesizes(self):
        self.speak(self.start(FailingTTS(), fallback=MockTTS()), "bad", topic=SpecMessage.SPEAK_B64)
        self.assert_topics(SPEECH)
        self.assertEqual(base64.b64decode(self.seen[0].data["audio"]), MockTTS.SILENT_WAV)


if __name__ == "__main__":
    unittest.main()
