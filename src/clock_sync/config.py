"""Node parameters and run configuration."""

from __future__ import annotations

from dataclasses import dataclass, field

from .network import NetworkConfig


@dataclass(frozen=True)
class NodeSpec:
    """Fixed properties of one client: its starting error and its clock rate."""

    name: str
    initial_offset: float
    drift_ppm: float


# Offsets and rates in the hundreds of ppm so that drift is visible within a
# few simulated hours instead of being lost in the noise of real crystal
# tolerance (5-50 ppm would take days to show up on a chart).
DEFAULT_NODES: tuple[NodeSpec, ...] = (
    NodeSpec("N1", initial_offset=4.0, drift_ppm=800),
    NodeSpec("N2", initial_offset=-2.5, drift_ppm=-800),
    NodeSpec("N3", initial_offset=7.0, drift_ppm=1200),
    NodeSpec("N4", initial_offset=-1.0, drift_ppm=-600),
    NodeSpec("N5", initial_offset=2.0, drift_ppm=-1100),
    NodeSpec("N6", initial_offset=-5.0, drift_ppm=900),
)


def fleet(count: int) -> tuple[NodeSpec, ...]:
    """The first ``count`` default nodes, extended deterministically past six."""
    if count < 2:
        raise ValueError("a cluster needs at least two nodes")
    if count <= len(DEFAULT_NODES):
        return DEFAULT_NODES[:count]

    extra = tuple(
        NodeSpec(
            name=f"N{index + 1}",
            initial_offset=1.5 * (index + 1) * (1 if index % 2 == 0 else -1),
            drift_ppm=(600.0 + 100.0 * index) * (1 if index % 2 == 0 else -1),
        )
        for index in range(len(DEFAULT_NODES), count)
    )
    return DEFAULT_NODES + extra


@dataclass(frozen=True)
class SimConfig:
    """Everything needed to reproduce a run."""

    nodes: tuple[NodeSpec, ...] = DEFAULT_NODES
    duration: float = 6 * 3600.0
    step: float = 1.0
    sync_interval: float = 30 * 60.0
    seed: int = 42
    network: NetworkConfig = field(default_factory=NetworkConfig)
    realtime: bool = False
    speed: float = 60.0

    def __post_init__(self) -> None:
        if self.duration <= 0:
            raise ValueError("duration must be positive")
        if self.step <= 0:
            raise ValueError("step must be positive")
        if self.sync_interval <= 0:
            raise ValueError("sync interval must be positive")
        if self.realtime and self.speed <= 0:
            raise ValueError("realtime speed must be positive")
