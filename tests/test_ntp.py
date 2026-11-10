import pytest

from clock_sync.clock import PhysicalClock
from clock_sync.network import PathDelays
from clock_sync.ntp import exchange
from clock_sync.server import TimeServer

SERVER = TimeServer()


def test_offset_is_zero_for_symmetric_delay():
    result = exchange(
        client=PhysicalClock(offset=0.0, drift_ppm=0),
        server=SERVER,
        path=PathDelays(forward=0.05, processing=0.002, reverse=0.05),
        send_time=0.0,
    )

    assert result.delay == pytest.approx(0.1)
    assert result.offset == pytest.approx(0.0)


def test_delay_is_twice_one_way_and_excludes_server_processing():
    result = exchange(
        client=PhysicalClock(offset=0.0, drift_ppm=0),
        server=SERVER,
        path=PathDelays(forward=0.03, processing=0.010, reverse=0.03),
        send_time=0.0,
    )

    assert result.server_processing_time == pytest.approx(0.010)
    assert result.delay == pytest.approx(0.060)


@pytest.mark.parametrize("processing", [0.0, 0.002, 0.5])
def test_server_processing_does_not_bias_the_offset(processing):
    result = exchange(
        client=PhysicalClock(offset=0.0, drift_ppm=0),
        server=SERVER,
        path=PathDelays(forward=0.04, processing=processing, reverse=0.04),
        send_time=0.0,
    )

    assert result.offset == pytest.approx(0.0)


def test_client_behind_the_server_gets_a_positive_offset():
    # Three seconds slow, with equal delays so the estimate is exact.
    result = exchange(
        client=PhysicalClock(offset=-3.0, drift_ppm=0),
        server=SERVER,
        path=PathDelays(forward=0.05, processing=0.0, reverse=0.05),
        send_time=0.0,
    )

    assert result.offset == pytest.approx(3.0)
    assert result.true_offset == pytest.approx(3.0)
    assert result.residual == pytest.approx(0.0)


def test_client_ahead_of_the_server_gets_a_negative_offset():
    result = exchange(
        client=PhysicalClock(offset=7.0, drift_ppm=0),
        server=SERVER,
        path=PathDelays(forward=0.05, processing=0.0, reverse=0.05),
        send_time=0.0,
    )

    assert result.offset == pytest.approx(-7.0)


def test_asymmetric_delay_leaves_half_the_difference_as_residual():
    forward, reverse = 0.040, 0.060

    result = exchange(
        client=PhysicalClock(offset=0.0, drift_ppm=0),
        server=SERVER,
        path=PathDelays(forward=forward, processing=0.002, reverse=reverse),
        send_time=0.0,
    )

    assert result.offset == pytest.approx(-0.010)
    assert result.residual == pytest.approx((forward - reverse) / 2)

    # Applying the estimate leaves exactly that residual behind.
    client = PhysicalClock(offset=0.0, drift_ppm=0)
    client.step(result.offset)
    assert client.error(0.0) == pytest.approx(result.residual)


def test_residual_is_visible_even_when_the_clock_is_wrong():
    forward, reverse = 0.100, 0.020

    result = exchange(
        client=PhysicalClock(offset=-3.0, drift_ppm=0),
        server=SERVER,
        path=PathDelays(forward=forward, processing=0.0, reverse=reverse),
        send_time=0.0,
    )

    assert result.offset == pytest.approx(3.0 + (forward - reverse) / 2)
    assert result.residual == pytest.approx((forward - reverse) / 2)
