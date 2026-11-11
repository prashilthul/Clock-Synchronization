"""Reference time server."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TimeServer:
    """Authoritative clock.

    It neither drifts nor is offset: its reading is true time. Its processing
    delay is modelled on the network path (the gap between T2 and T3), because
    that is where it affects the exchange.
    """

    name: str = "time-server"

    def reading(self, true_time: float) -> float:
        return true_time
