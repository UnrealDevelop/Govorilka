"""Тесты аудио-конвейера: чистая логика и буфер вывода, без звуковых устройств."""

import numpy as np

from core.media import (FRAME_BYTES, QUEUE_LIMIT, SAMPLES_PER_FRAME,
                        MicTrack, Speaker, downmix_to_mono, frame_level,
                        make_frame, pad_frame, silence)

I16 = lambda x: x.to_bytes(2, "little", signed=True)


def test_frame_size():
    assert SAMPLES_PER_FRAME == 960      # 20 мс при 48 кГц
    assert FRAME_BYTES == 1920           # 960 сэмплов * 2 байта


def test_silence_is_zero():
    s = silence()
    assert len(s) == FRAME_BYTES
    assert frame_level(s) == 0.0


def test_frame_level_quiet_and_loud():
    quiet = I16(1) * SAMPLES_PER_FRAME
    loud = I16(32767) * SAMPLES_PER_FRAME
    assert frame_level(quiet) < 0.001
    assert frame_level(loud) > 0.999


def test_pad_frame_short_and_exact():
    assert len(pad_frame(I16(1))) == FRAME_BYTES
    assert len(pad_frame(silence())) == FRAME_BYTES


def test_downmix_mono_passthrough():
    data = silence()
    assert downmix_to_mono(data, 1) == data


def test_downmix_stereo_averages_channels():
    stereo = (I16(100) + I16(200) + I16(-100) + I16(-200))
    mono = downmix_to_mono(stereo, 2)
    assert mono == I16(150) + I16(-150)


def test_make_frame_format():
    frame = make_frame(silence())
    assert frame.format.name == "s16"
    assert frame.layout.name == "mono"
    assert frame.samples == SAMPLES_PER_FRAME
    assert frame.sample_rate == 48000


def test_make_frame_pts_advances():
    """Регрессия: кадр без pts убивает таск отправки aiortc после первого кадра."""
    first = make_frame(silence(), pts=0)
    assert first.pts == 0
    assert first.time_base is not None
    second = make_frame(silence(), pts=SAMPLES_PER_FRAME)
    assert second.pts == SAMPLES_PER_FRAME


def test_mic_track_queue_drops_oldest():
    track = MicTrack()
    for _ in range(QUEUE_LIMIT + 10):
        track.feed(silence())
    assert track.pending_frames() == QUEUE_LIMIT


def test_mic_track_mute_ignores_audio():
    track = MicTrack()
    track.set_muted(True)
    track.feed(silence())
    assert track.pending_frames() == 0
    assert track._muted is True


def test_speaker_fill_writes_pcm():
    """Регрессия: bytes в numpy-буфер писать напрямую нельзя — только через frombuffer."""
    sp = Speaker()
    out = np.zeros((SAMPLES_PER_FRAME, 1), dtype=np.int16)
    sp._push(I16(1000) * SAMPLES_PER_FRAME)
    sp._fill(out, SAMPLES_PER_FRAME, None, None)
    assert out[0, 0] == 1000
    assert out[-1, 0] == 1000


def test_speaker_fill_silence_when_queue_empty():
    sp = Speaker()
    out = np.ones((SAMPLES_PER_FRAME, 1), dtype=np.int16)
    sp._fill(out, SAMPLES_PER_FRAME, None, None)
    assert not out.any()
