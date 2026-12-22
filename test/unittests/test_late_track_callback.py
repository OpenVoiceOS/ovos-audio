"""A player with its own thread can call track_start() during or after a stop."""
from unittest.mock import MagicMock, PropertyMock, patch

import pytest
from ovos_utils.fakebus import FakeBus

from ovos_audio.audio import AudioService


def _service():
    with patch("ovos_audio.audio.Configuration", return_value={"Audio": {}}):
        service = AudioService(FakeBus(), autoload=False, disable_ocp=True,
                               validate_source=False)
    service.current = MagicMock()
    service.current.name = "player"
    return service


@pytest.mark.xfail(strict=True, raises=AttributeError, reason="ovos-audio#277")
@pytest.mark.parametrize("track, topic", [
    (None, "mycroft.audio.queue_end"),
    ("song.mp3", "mycroft.audio.playing_track"),
])
def test_callback_after_a_stop(track, topic):
    service = _service()
    player = service.current
    emitted = []
    service.bus.on(topic, emitted.append)
    service._perform_stop()
    player.reset_mock()

    service.track_start(track)

    assert len(emitted) == 1
    assert player.method_calls == []


@pytest.mark.xfail(strict=True, raises=AttributeError, reason="ovos-audio#277")
@pytest.mark.parametrize("track", [None, "song.mp3"])
def test_stop_at_any_moment_of_the_callback(track):
    """The stop sets `current` to None between two reads of the callback."""
    service = _service()
    player = service.current
    for reads_before_stop in range(5):
        current = PropertyMock(
            side_effect=[player] * reads_before_stop + [None] * 5)
        with patch.object(AudioService, "current", current, create=True):
            service.track_start(track)
