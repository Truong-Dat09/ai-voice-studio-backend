from __future__ import annotations

SPEED_MIN = 0.5
SPEED_MAX = 2.0
SPEED_STEP = 0.05
PITCH_MIN = -12.0
PITCH_MAX = 12.0
VOLUME_MIN = 0.5
VOLUME_MAX = 1.5


def speed_steps() -> tuple[float, ...]:
    count = round((SPEED_MAX - SPEED_MIN) / SPEED_STEP)
    return tuple(round(SPEED_MIN + index * SPEED_STEP, 2) for index in range(count + 1))


def normalize_speed(value: float) -> float:
    if not SPEED_MIN <= value <= SPEED_MAX:
        raise ValueError("Tốc độ phải nằm trong khoảng 0.50x đến 2.00x")
    index = round((value - SPEED_MIN) / SPEED_STEP)
    return round(SPEED_MIN + index * SPEED_STEP, 2)


def validate_pitch(value: float) -> float:
    if not PITCH_MIN <= value <= PITCH_MAX:
        raise ValueError("Pitch phải nằm trong khoảng -12 đến +12 bán âm")
    return round(value, 2)


def validate_volume(value: float) -> float:
    if not VOLUME_MIN <= value <= VOLUME_MAX:
        raise ValueError("Âm lượng phải nằm trong khoảng 50% đến 150%")
    return round(value, 2)
