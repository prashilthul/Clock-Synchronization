"""Command line entry point."""

from __future__ import annotations

import argparse
import re
import time
from pathlib import Path

from rich.console import Console

from . import __version__
from .chart import plot_run
from .config import SimConfig, fleet
from .network import NetworkConfig
from .report import print_run, print_scenario, print_summary, print_sync, print_tick
from .simulation import Simulation, Sample

DEFAULT_CHART = Path("chart/drift.png")

_UNITS = {"ms": 1e-3, "s": 1.0, "m": 60.0, "h": 3600.0}


def parse_duration(text: str) -> float:
    """Turn ``500ms``, ``30s``, ``30m``, ``6h`` or a bare number into seconds."""
    match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(ms|s|m|h)?\s*", text)
    if match is None:
        raise argparse.ArgumentTypeError(f"not a duration: {text!r}")
    return float(match.group(1)) * _UNITS[match.group(2) or "s"]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="clock-sync",
        description=(
            "Simulate nodes whose clocks start at different times and drift at "
            "different rates, then synchronize them with Cristian's algorithm "
            "using the NTP four-timestamp exchange."
        ),
        epilog=(
            "examples:\n"
            "  clock-sync\n"
            "  clock-sync --nodes 3 --duration 2h --sync-interval 10m\n"
            "  clock-sync --realtime --speed 300 --no-chart\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--nodes", type=int, default=4, help="client nodes (default 4)")
    parser.add_argument(
        "--duration",
        type=parse_duration,
        default=6 * 3600.0,
        help="simulated time to run (default 6h)",
    )
    parser.add_argument(
        "--step",
        type=parse_duration,
        default=1.0,
        help="sampling resolution (default 1s)",
    )
    parser.add_argument(
        "--sync-interval",
        type=parse_duration,
        default=30 * 60.0,
        help="time between synchronizations (default 30m)",
    )
    parser.add_argument(
        "--delay-min",
        type=parse_duration,
        default=0.020,
        help="fastest one-way delay (default 20ms)",
    )
    parser.add_argument(
        "--delay-max",
        type=parse_duration,
        default=0.120,
        help="slowest one-way delay (default 120ms)",
    )
    parser.add_argument(
        "--server-processing",
        type=parse_duration,
        default=0.002,
        help="server time between T2 and T3 (default 2ms)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="random seed; identical seeds replay a run exactly (default 42)",
    )
    parser.add_argument(
        "--realtime",
        action="store_true",
        help="pace the run instead of fast-forwarding",
    )
    parser.add_argument(
        "--speed",
        type=float,
        default=60.0,
        help="with --realtime, simulated seconds per real second (default 60)",
    )
    parser.add_argument(
        "--chart",
        type=Path,
        default=DEFAULT_CHART,
        help=f"where to write the chart (default {DEFAULT_CHART})",
    )
    parser.add_argument(
        "--no-chart",
        action="store_true",
        help="skip the chart",
    )
    parser.add_argument("--version", action="version", version=__version__)
    return parser


class RealtimePacer:
    """Sleeps between samples and prints a status line every few minutes."""

    def __init__(
        self, config: SimConfig, console: Console, status_every: float = 300.0
    ) -> None:
        self._delay = config.step / config.speed
        self._console = console
        self._status_every = status_every
        self._next_status = status_every

    def tick(self, sample: Sample) -> None:
        time.sleep(self._delay)
        if sample.true_time + 1e-9 >= self._next_status:
            self._next_status += self._status_every
            print_tick(sample, self._console)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    console = Console()

    if args.delay_min > args.delay_max:
        parser.error("--delay-min must not exceed --delay-max")

    try:
        config = SimConfig(
            nodes=fleet(args.nodes),
            duration=args.duration,
            step=args.step,
            sync_interval=args.sync_interval,
            seed=args.seed,
            network=NetworkConfig(
                min_delay=args.delay_min,
                max_delay=args.delay_max,
                server_processing=args.server_processing,
            ),
            realtime=args.realtime,
            speed=args.speed,
        )
    except ValueError as error:
        parser.error(str(error))

    simulation = Simulation(config)
    total = int(config.duration // config.sync_interval)

    if config.realtime:
        print_scenario(config, console)
        pacer = RealtimePacer(config, console)
        result = simulation.run(
            on_sync=lambda event: print_sync(event, total, console),
            on_tick=pacer.tick,
        )
        print_summary(result, console)
    else:
        result = simulation.run()
        print_run(result, console)

    if not args.no_chart:
        written = plot_run(result, args.chart)
        console.print(f"[dim]chart written to {written}[/]")

    return 0
