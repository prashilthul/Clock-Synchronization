"""Virtual-time driver: sampling, synchronization events and their record."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .clock import PhysicalClock
from .config import NodeSpec, SimConfig
from .network import Network
from .node import ClientNode
from .ntp import ExchangeResult
from .server import TimeServer


@dataclass(frozen=True)
class NodeExchange:
    """The exchange one node performed during a sync event."""

    node: str
    result: ExchangeResult


@dataclass(frozen=True)
class Sample:
    """Every node's clock state at one instant of true time."""

    true_time: float
    readings: dict[str, float]
    errors: dict[str, float]


@dataclass(frozen=True)
class SyncEvent:
    """One round of synchronization, with the error before and after it."""

    index: int
    true_time: float
    before: dict[str, float]
    after: dict[str, float]
    exchanges: tuple[NodeExchange, ...]


@dataclass(frozen=True)
class RunResult:
    """Everything a run produced, ready to be reported or plotted."""

    config: SimConfig
    nodes: tuple[NodeSpec, ...]
    samples: tuple[Sample, ...]
    syncs: tuple[SyncEvent, ...]


class Simulation:
    """Advances the cluster through simulated time.

    Sampling happens every ``step`` seconds. Synchronization happens every
    ``sync_interval`` seconds at that exact virtual timestamp, even when it
    falls between two samples. Both are driven by the same integer tick loop,
    so a run is fully determined by its configuration and seed.

    An exchange is treated as instantaneous at its scheduled sync time; the
    round-trip latency is still simulated and reported, but the correction is
    booked at the tick that requested it.
    """

    def __init__(self, config: SimConfig) -> None:
        self.config = config

    def run(
        self,
        on_sync: Callable[[SyncEvent], None] | None = None,
        on_tick: Callable[[Sample], None] | None = None,
    ) -> RunResult:
        """Run to completion, optionally observing events as they happen.

        ``on_sync`` fires after each synchronization, ``on_tick`` after each
        sample. The callbacks exist so the CLI can print and pace output in
        realtime mode without the simulation knowing about either.
        """
        config = self.config
        server = TimeServer()
        network = Network(config.network, config.seed)
        nodes = [
            ClientNode(spec.name, PhysicalClock(spec.initial_offset, spec.drift_ppm))
            for spec in config.nodes
        ]

        samples: list[Sample] = []
        syncs: list[SyncEvent] = []
        next_sync = config.sync_interval
        ticks = int(config.duration // config.step)

        for index in range(ticks + 1):
            true_time = index * config.step
            sample = _sample(nodes, true_time)
            samples.append(sample)

            # Syncs scheduled at or before this tick have now come due.
            while next_sync <= true_time + 1e-9:
                event = _synchronize(nodes, server, network, next_sync, len(syncs) + 1)
                syncs.append(event)
                if on_sync is not None:
                    on_sync(event)
                next_sync += config.sync_interval

            if on_tick is not None:
                on_tick(sample)

        return RunResult(
            config=config,
            nodes=config.nodes,
            samples=tuple(samples),
            syncs=tuple(syncs),
        )


def _sample(nodes: list[ClientNode], true_time: float) -> Sample:
    return Sample(
        true_time=true_time,
        readings={node.name: node.reading(true_time) for node in nodes},
        errors={node.name: node.error(true_time) for node in nodes},
    )


def _synchronize(
    nodes: list[ClientNode],
    server: TimeServer,
    network: Network,
    true_time: float,
    index: int,
) -> SyncEvent:
    before = {node.name: node.error(true_time) for node in nodes}
    exchanges = tuple(
        NodeExchange(node.name, node.synchronize(server, network, true_time))
        for node in nodes
    )
    after = {node.name: node.error(true_time) for node in nodes}
    return SyncEvent(
        index=index,
        true_time=true_time,
        before=before,
        after=after,
        exchanges=exchanges,
    )
