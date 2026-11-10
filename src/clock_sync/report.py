"""Human-readable rendering of a run."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from rich import box
from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .config import SimConfig
from .simulation import RunResult, Sample, SyncEvent

EPOCH = datetime(2026, 1, 1, tzinfo=timezone.utc)

# Colour bands for the error column. The residual left by asymmetric delay is
# a few tens of milliseconds, so anything under SYNCED counts as synchronized.
SYNCED = 0.010
COARSE = 0.500


def clock_face(seconds: float) -> str:
    """A clock reading as wall-clock time, to the millisecond."""
    moment = EPOCH + timedelta(seconds=seconds)
    return moment.strftime("%H:%M:%S.%f")[:-3]


def duration_text(seconds: float) -> str:
    total = int(round(seconds))
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    parts = []
    if hours:
        parts.append(f"{hours}h")
    if hours or minutes:
        parts.append(f"{minutes:02d}m")
        parts.append(f"{secs:02d}s")
    else:
        parts.append(f"{secs}s")
    return " ".join(parts)


def milliseconds(seconds: float) -> str:
    return f"{seconds * 1000:+.1f}"


def _error(seconds: float) -> Text:
    magnitude = abs(seconds)
    if magnitude <= SYNCED:
        style = "green"
    elif magnitude <= COARSE:
        style = "yellow"
    else:
        style = "red"
    return Text(f"{milliseconds(seconds)} ms", style=style)


def print_scenario(config: SimConfig, console: Console) -> None:
    """Describe the cluster and the timing that is about to be simulated."""
    network = config.network
    facts = Table.grid(padding=(0, 2))
    facts.add_column(style="dim", justify="right")
    facts.add_column()
    facts.add_row("server", "perfect reference clock, no drift")
    facts.add_row("duration", duration_text(config.duration))
    facts.add_row("sample every", duration_text(config.step))
    facts.add_row("sync every", duration_text(config.sync_interval))
    facts.add_row(
        "one-way delay",
        f"{milliseconds(network.min_delay)} to {milliseconds(network.max_delay)} ms, "
        "each direction drawn independently",
    )
    facts.add_row(
        "server processing",
        f"{milliseconds(network.server_processing)} ms between T2 and T3",
    )
    facts.add_row("seed", f"{config.seed} (the same seed replays the run exactly)")
    facts.add_row(
        "mode",
        f"realtime at {config.speed:g}x"
        if config.realtime
        else "virtual time, fast-forward",
    )

    nodes = Table(box=box.SIMPLE_HEAD, header_style="bold", pad_edge=False)
    nodes.add_column("node")
    nodes.add_column("starts at", justify="right")
    nodes.add_column("drift", justify="right")
    nodes.add_column("gains per hour", justify="right")
    for spec in config.nodes:
        nodes.add_row(
            spec.name,
            f"{spec.initial_offset:+.2f} s",
            f"{spec.drift_ppm:+.0f} ppm",
            f"{spec.drift_ppm * 1e-6 * 3600:+.2f} s",
        )

    console.print(
        Panel(
            Group(facts, Text(""), nodes),
            title="[bold]Physical clock synchronization — Cristian's algorithm[/]",
            subtitle="[dim]NTP four-timestamp exchange[/]",
            border_style="cyan",
        )
    )


def print_sync(event: SyncEvent, total: int, console: Console) -> None:
    """Show one synchronization: the state before, the exchange, the state after."""
    console.rule(
        f"[bold]sync {event.index}/{total}[/] at [bold]{clock_face(event.true_time)}[/]",
        style="cyan",
    )
    console.print(_state_table("before", event, event.before))
    console.print(_timestamps_table(event))
    console.print(_estimates_table(event))
    console.print(_state_table("after", event, event.after, show_correction=True))

    worst = max(abs(value) for value in event.after.values())
    console.print(
        f"[dim]worst remaining error[/] {milliseconds(worst)} ms "
        "[dim]— the two directions of the link differ; the client cannot see "
        "that asymmetry (residual = (d_fwd - d_rev) / 2)[/]"
    )
    console.print()


def print_summary(result: RunResult, console: Console) -> None:
    """Final per-node table plus what the run demonstrated."""
    first_sync = result.syncs[0] if result.syncs else None
    last_sync = result.syncs[-1] if result.syncs else None
    final = result.samples[-1]
    # A sample is taken just before the sync due at the same instant, so when
    # the run ends on a sync the state at the end of the run is the corrected
    # one, not the last sample.
    final_errors = dict(final.errors)
    if last_sync is not None and abs(last_sync.true_time - final.true_time) < 1e-9:
        final_errors = dict(last_sync.after)

    table = Table(
        title="result by node",
        title_justify="left",
        box=box.SIMPLE_HEAD,
        pad_edge=False,
    )
    table.add_column("node")
    table.add_column("initial", justify="right")
    table.add_column("after first sync", justify="right")
    table.add_column("worst before a sync", justify="right")
    table.add_column("final", justify="right")
    for spec in result.nodes:
        name = spec.name
        initial = result.samples[0].errors[name]
        after_first = first_sync.after[name] if first_sync else None
        worst = (
            max(abs(event.before[name]) for event in result.syncs)
            if result.syncs
            else None
        )
        table.add_row(
            name,
            _error(initial),
            _error(after_first) if after_first is not None else Text("—"),
            _error(worst) if worst is not None else Text("—"),
            _error(final_errors[name]),
        )

    syncs = len(result.syncs)
    asymmetry = (
        result.config.network.max_delay - result.config.network.min_delay
    ) / 2
    console.print(table)
    console.print(
        f"[dim]{syncs} synchronization{'s' if syncs != 1 else ''} performed; "
        f"each one leaves at most ±{asymmetry * 1000:.1f} ms behind, because the "
        "two directions of the link differ by up to that much.[/]"
    )

    if last_sync is not None:
        tail = result.config.duration - last_sync.true_time
        if tail > 0:
            drift_after = {
                name: final_errors[name] - last_sync.after[name]
                for name in final_errors
            }
            console.print(
                f"[dim]In the {duration_text(tail)} since the last sync, drift alone "
                f"moved the clocks by {min(drift_after.values()) * 1000:+.1f} to "
                f"{max(drift_after.values()) * 1000:+.1f} ms — synchronization is a "
                "repeating task, not a one-time fix.[/]"
            )
        else:
            console.print(
                "[dim]The run ends on a synchronization; the worst-before column "
                "shows how far each clock had drifted by the previous one.[/]"
            )


def print_tick(sample: Sample, console: Console) -> None:
    """One dim status line for realtime runs."""
    readings = "  ".join(
        f"[bold]{name}[/] {milliseconds(error)}ms"
        for name, error in sample.errors.items()
    )
    console.print(f"[dim]{clock_face(sample.true_time)}[/]  {readings}")


def _state_table(
    title: str,
    event: SyncEvent,
    errors: dict[str, float],
    show_correction: bool = False,
) -> Table:
    corrections = {exchange.node: exchange.result.offset for exchange in event.exchanges}
    table = Table(
        title=title,
        title_justify="left",
        box=box.SIMPLE_HEAD,
        pad_edge=False,
    )
    table.add_column("node")
    table.add_column("local clock", justify="right")
    table.add_column("error", justify="right")
    if show_correction:
        table.add_column("correction applied", justify="right")
    for name, error in errors.items():
        row = [name, clock_face(event.true_time + error), _error(error)]
        if show_correction:
            row.append(Text(f"{milliseconds(corrections[name])} ms", style="dim"))
        table.add_row(*row)
    return table


def _timestamps_table(event: SyncEvent) -> Table:
    table = Table(
        title="four timestamps (T1/T4 client clock, T2/T3 server clock)",
        title_justify="left",
        box=box.SIMPLE_HEAD,
        pad_edge=False,
    )
    for label in ("node", "T1 sent", "T2 received", "T3 reply", "T4 arrived"):
        table.add_column(label, justify="left" if label == "node" else "right")
    for exchange in event.exchanges:
        result = exchange.result
        table.add_row(
            exchange.node,
            clock_face(result.t1),
            clock_face(result.t2),
            clock_face(result.t3),
            clock_face(result.t4),
        )
    return table


def _estimates_table(event: SyncEvent) -> Table:
    table = Table(
        title="estimates",
        title_justify="left",
        box=box.SIMPLE_HEAD,
        pad_edge=False,
    )
    table.add_column("node")
    table.add_column("RTT", justify="right")
    table.add_column("offset ms (server - client)", justify="right")
    table.add_column("residual ms", justify="right")
    for exchange in event.exchanges:
        result = exchange.result
        table.add_row(
            exchange.node,
            Text(f"{result.delay * 1000:.1f} ms"),
            Text(milliseconds(result.offset)),
            Text(milliseconds(result.residual)),
        )
    return table


def print_run(result: RunResult, console: Console) -> None:
    """Render a finished run in full."""
    print_scenario(result.config, console)
    total = len(result.syncs)
    for event in result.syncs:
        print_sync(event, total, console)
    print_summary(result, console)
