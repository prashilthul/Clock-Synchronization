import pytest

from clock_sync.clock import PhysicalClock


def test_reading_follows_offset_and_drift():
    clock = PhysicalClock(offset=4.0, drift_ppm=800)

    assert clock.reading(0.0) == pytest.approx(4.0)
    # 800 ppm over 3600 s = 2.88 s of additional error.
    assert clock.reading(3600.0) == pytest.approx(3600.0 + 4.0 + 2.88)


def test_error_grows_linearly_without_correction():
    clock = PhysicalClock(offset=-2.5, drift_ppm=-800)

    assert clock.error(0.0) == pytest.approx(-2.5)
    assert clock.error(1800.0) < clock.error(0.0)
    assert clock.error(1800.0) == pytest.approx(-2.5 - 1.44)


def test_step_moves_reading_by_exactly_the_correction():
    clock = PhysicalClock(offset=4.0, drift_ppm=800)

    clock.step(-4.0)

    assert clock.reading(0.0) == pytest.approx(0.0)


def test_drift_survives_a_correction():
    clock = PhysicalClock(offset=4.0, drift_ppm=1200)

    clock.step(-clock.error(0.0))

    assert clock.error(0.0) == pytest.approx(0.0)
    # One hour later the clock is fast again at its own rate.
    assert clock.error(3600.0) == pytest.approx(4.32)


def test_drift_per_hour():
    assert PhysicalClock(0.0, 800).drift_per_hour == pytest.approx(2.88)
