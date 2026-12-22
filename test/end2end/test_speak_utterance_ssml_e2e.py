"""End-to-end test: SSML in the ``utterance`` of ``ovos.utterance.speak``.

The speak path reaches ``TTS.execute``, which applies ``validate_ssml``
before synthesis: an SSML TTS gets the SSML, a plain TTS gets the text
with the tags removed. This complements test_b64_utterance_ssml_e2e.py,
which covers the same contract on the b64 path.
"""
import unittest

from ovoscope.audio import MockTTS, PlaybackServiceHarness

PLAIN = "Once upon a time. There was a king."
SSML = '<speak>Once upon a time. <break time="500ms"/>There was a king.</speak>'


def make_tts(ssml_tags):
    """MockTTS with the given supported tags and the cache disabled.

    A cache hit would skip ``get_tts`` and never reach
    ``spoken_utterances`` on repeat runs, so the cache stays off.
    """
    tts = MockTTS()
    tts.ssml_tags = ssml_tags
    tts.enable_cache = False
    return tts


class TestSpeakUtteranceSSML(unittest.TestCase):

    def test_ssml_tts_gets_ssml(self):
        tts = make_tts(["speak", "break"])
        with PlaybackServiceHarness(tts=tts) as h:
            h.speak(SSML)
        self.assertEqual(tts.spoken_utterances, [SSML])

    def test_plain_tts_gets_tags_stripped(self):
        tts = make_tts([])
        with PlaybackServiceHarness(tts=tts) as h:
            h.speak(SSML)
        self.assertEqual(tts.spoken_utterances, [PLAIN])

    def test_plain_text_unchanged(self):
        for ssml_tags in (["speak", "break"], []):
            tts = make_tts(ssml_tags)
            with PlaybackServiceHarness(tts=tts) as h:
                h.speak(PLAIN)
            self.assertEqual(tts.spoken_utterances, [PLAIN])


if __name__ == "__main__":
    unittest.main()
