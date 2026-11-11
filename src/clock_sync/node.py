"""A client node: a named clock that can synchronize with the server."""

from __future__ import annotations

from dataclasses import dataclass

from .clock import PhysicalClock
from .network import Network
from .ntp import ExchangeResult, exchange
from .server import TimeServer


@dataclass
class ClientNode:
    """One machine in the simulated cluster."""

    name: str
    clock: PhysicalClock

    def reading(self, true_time: float) -> float:
        return self.clock.reading(true_time)

    def error(self, true_time: float) -> float:
        return self.clock.error(true_time)

    def synchronize(
        self, server: TimeServer, network: Network, true_time: float
    ) -> ExchangeResult:
        """Ask the server for the time and apply the correction it implies."""
        path = network.sample_path()
        result = exchange(self.clock, server, path, true_time)
        self.clock.step(result.offset)
        return result
