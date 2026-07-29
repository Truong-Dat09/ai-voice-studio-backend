from __future__ import annotations

import math
import struct
import wave
from collections.abc import Iterable, Sequence
from pathlib import Path


class KokoroAudioError(RuntimeError):
    pass


def write_mono_wav(
    path: Path,
    segments: Iterable[Sequence[float]],
    *,
    sample_rate: int,
    volume: float,
) -> float:
    if sample_rate <= 0:
        raise ValueError("sample_rate phải lớn hơn 0")
    if not 0.0 < volume <= 2.0:
        raise ValueError("volume phải nằm trong khoảng (0, 2]")

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f"{path.name}.part")
    frame_count = 0

    try:
        with wave.open(str(temporary), "wb") as output:
            output.setnchannels(1)
            output.setsampwidth(2)
            output.setframerate(sample_rate)
            for segment in segments:
                frames = bytearray()
                for raw_sample in segment:
                    sample = float(raw_sample)
                    if not math.isfinite(sample):
                        sample = 0.0
                    sample = max(-1.0, min(1.0, sample * volume))
                    frames.extend(struct.pack("<h", round(sample * 32_767)))
                    frame_count += 1
                output.writeframes(frames)
        if frame_count == 0:
            raise KokoroAudioError("Kokoro không sinh ra mẫu âm thanh nào")
        temporary.replace(path)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise

    return frame_count / sample_rate
