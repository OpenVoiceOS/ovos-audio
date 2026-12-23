"""A dialog that a transformer translates is spoken with the language of its
new text in data.lang (OVOS-TRANSFORM-1 §3.0, OVOS-AUDIO-1 §3.2)."""
import unittest
from unittest.mock import patch

from ovos_bus_client.message import Message
from ovos_bus_client.session import Session
from ovos_plugin_manager.templates.transformers import DialogTransformer
from ovos_utils.fakebus import FakeBus

from ovos_audio.transformers import DialogTransformersService
from .test_service_handlers import _make_svc


class Translator(DialogTransformer):
    """Reports its output language as ovos-bidirectional-translation-plugin does."""

    def __init__(self, config=None):
        super().__init__("translator", 5, config)

    def transform(self, dialog, context=None):
        sess = Session.deserialize(context["session"])
        sess.lang = "pt-PT"
        context["session"] = sess.serialize()
        return "olá mundo", context


class Rewriter(DialogTransformer):
    def __init__(self, config=None):
        super().__init__("rewriter", 10, config)

    def transform(self, dialog, context=None):
        return dialog.upper(), context


class TestTranslatedDialogLang(unittest.TestCase):
    def _spoken(self, plugins, data_lang="en-US", session_id="s1", session_lang="en-US"):
        """(text, message) that reach the TTS for "hello world"."""
        with patch("ovos_audio.transformers.find_dialog_transformer_plugins",
                   return_value=plugins):
            transformers = DialogTransformersService(FakeBus(), {name: {} for name in plugins})
        svc = _make_svc()
        svc.dialog_transform = transformers
        session = Session(session_id).serialize()
        session["lang"] = session_lang
        data = {"utterance": "hello world"}
        if data_lang:
            data["lang"] = data_lang
        message = Message("speak", data, {"skill_id": "a.skill", "session": session})
        with patch("ovos_audio.service.report_timing"):
            svc.handle_speak(message)
        svc.tts.execute.assert_called_once()
        call = svc.tts.execute.call_args
        return call.args[0], call.kwargs["message"]

    def test_a_translated_dialog_has_the_language_of_its_text(self):
        for session_id in ("s1", "default"):
            with self.subTest(session_id=session_id):
                text, message = self._spoken({"translator": Translator}, session_id=session_id)
                self.assertEqual(text, "olá mundo")
                self.assertEqual(message.data["lang"], "pt-PT")

    def test_a_translated_dialog_without_a_language_gets_one(self):
        _, message = self._spoken({"translator": Translator}, data_lang=None)
        self.assertEqual(message.data["lang"], "pt-PT")

    def test_a_rewrite_after_the_translation_keeps_the_new_language(self):
        text, message = self._spoken({"translator": Translator, "rewriter": Rewriter})
        self.assertEqual(text, "OLÁ MUNDO")
        self.assertEqual(message.data["lang"], "pt-PT")

    def test_a_rewrite_in_the_same_language_leaves_the_data(self):
        # the skill can speak another language than the session: data.lang wins
        text, message = self._spoken({"rewriter": Rewriter}, data_lang="de-DE",
                                     session_lang="en-us")
        self.assertEqual(text, "HELLO WORLD")
        self.assertEqual(message.data, {"utterance": "hello world", "lang": "de-DE"})

    def test_an_untranslated_dialog_leaves_the_data(self):
        for data_lang in ("en-US", None):
            with self.subTest(data_lang=data_lang):
                text, message = self._spoken({}, data_lang=data_lang)
                self.assertEqual(text, "hello world")
                self.assertEqual(message.data.get("lang"), data_lang)


if __name__ == "__main__":
    unittest.main()
