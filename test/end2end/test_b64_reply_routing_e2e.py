"""The audio of `ovos.utterance.speak.b64` goes to the client that asked for it.

A bridge names the client in `context.source` of the request. OVOS-MSG-1 §5.2:
a `reply` moves it to `destination`, and the bridge relays by `destination`
(OVOS-BRIDGE-1 §3.2).
"""
import unittest

from ovos_bus_client.message import Message
from ovos_bus_client.session import Session
from ovos_spec_tools import SpecMessage
from ovoscope.audio import MockTTS, PlaybackServiceHarness

CONTEXT = {"source": "satellite", "destination": "agent",
           "session": Session("satellite-session").serialize()}


class TestB64ReplyRouting(unittest.TestCase):
    def ask(self, request, context):
        """The messages that a client gets for `request`, as (topic, message)."""
        got = []
        with PlaybackServiceHarness(tts=MockTTS(), modernize=True, emit_legacy=True) as h:
            for topic in ("ovos.audio.speech", "speak:b64_audio.response", "ovos.mic.listen"):
                h.bus.on(topic, lambda m, t=topic: got.append((t, m)))
            h.bus.emit(Message(request, {"utterance": "hello", "listen": True}, context))
        return got

    def test_each_answer_goes_to_the_client(self):
        for request in (SpecMessage.SPEAK_B64, "speak:b64_audio"):
            with self.subTest(request=request):
                got = self.ask(request, CONTEXT)
                self.assertCountEqual(
                    [topic for topic, _ in got],
                    ["ovos.audio.speech", "speak:b64_audio.response", "ovos.mic.listen"])
                for topic, message in got:
                    self.assertEqual(
                        (message.context["source"], message.context["destination"],
                         message.context["session"]["session_id"]),
                        ("agent", "satellite", "satellite-session"), topic)

    def test_a_request_with_no_route_gets_no_route(self):
        for _, message in self.ask(SpecMessage.SPEAK_B64, {}):
            self.assertNotIn("destination", message.context)


if __name__ == "__main__":
    unittest.main()
