"""Simulated network path between a client and the time server."""

from __future__ import annotations

import random
from dataclasses import dataclass


@dataclass(frozen=True)
class NetworkConfig:
    """Delay bounds in seconds for a single one-way trip."""

    min_delay: float = 0.020
    max_delay: float = 0.120
    server_processing: float = 0.002


@dataclass(frozen=True)
class PathDelays:
    """True delays of one request/reply exchange, in seconds."""

    forward: float
    processing: float
    reverse: float

    @property
    def round_trip(self) -> float:
        return self.forward + self.processing + self.reverse


class Network:
    """Draws one-way delays from a seeded random source.

    The two directions are sampled independently and are therefore usually
    unequal. That asymmetry cannot be seen in a round-trip measurement, so it
    is what leaves a small error behind after every correction.
    """

    def __init__(self, config: NetworkConfig, seed: int) -> None:
        self.config = config
        self.seed = seed
        self._random = random.Random(seed)

    def sample_path(self) -> PathDelays:
        """Delays for one request and its reply.

        Draw order is fixed (forward, then reverse) so that a seed reproduces a
        run exactly.
        """
        config = self.config
        forward = self._random.uniform(config.min_delay, config.max_delay)
        reverse = self._random.uniform(config.min_delay, config.max_delay)
        return PathDelays(forward, config.server_processing, reverse)
