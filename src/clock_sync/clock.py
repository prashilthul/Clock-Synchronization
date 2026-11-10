"""Physical clock model."""

from __future__ import annotations

from dataclasses import dataclass

PPM = 1e-6


@dataclass
class PhysicalClock:
    """A clock that starts away from true time and runs at its own rate.

    Readings are linear in true time: a clock that starts ``offset`` seconds
    ahead and runs ``drift_ppm`` parts per million fast reads
    ``t + offset + drift_ppm * 1e-6 * t``. The error therefore keeps growing
    while the clock is left alone, which is why synchronization is periodic.
    """

    offset: float
    drift_ppm: float

    def reading(self, true_time: float) -> float:
        """This clock's reading, in seconds since the simulated epoch."""
        return true_time + self.error(true_time)

    def error(self, true_time: float) -> float:
        """How far ahead of true time the clock reads, in seconds."""
        return self.offset + self.drift_ppm * PPM * true_time

    def step(self, correction: float) -> None:
        """Jump the clock by ``correction`` seconds.

        Only the offset changes. The drift rate is untouched, so the clock
        begins losing step again the moment the correction is applied.
        """
        self.offset += correction

    @property
    def drift_per_hour(self) -> float:
        """Seconds gained (positive) or lost (negative) per hour of true time."""
        return self.drift_ppm * PPM * 3600.0
