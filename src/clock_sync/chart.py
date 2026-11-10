"""Static plot of clock error over simulated time."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402  (backend must be set first)
from matplotlib.axes import Axes  # noqa: E402

from .simulation import RunResult  # noqa: E402

COLOURS = ("#1f77b4", "#d62728", "#2ca02c", "#9467bd", "#ff7f0e", "#8c564b")


def plot_run(result: RunResult, path: Path, title: str = "") -> Path:
    """Write the error-vs-time chart, one row per node, and return its path.

    A single shared panel puts four lines on top of each other and forces the
    vertical scale up to the largest starting offset, which hides the re-drift
    between syncs. Giving each node its own row with a shared time axis keeps
    the snap to zero and the slope that follows it readable, and still lines
    the sync events up across the whole cluster.
    """
    config = result.config
    count = len(result.nodes)
    figure, grid = plt.subplots(
        count,
        1,
        figsize=(11.0, 1.45 * count + 1.3),
        sharex=True,
        sharey=True,
        squeeze=False,
    )

    peak = max(
        [abs(value) for sample in result.samples for value in sample.errors.values()]
        + [
            abs(value)
            for event in result.syncs
            for value in event.after.values()
        ]
    )
    limit = max(peak * 1.08, 0.05)

    for row, (spec, colour) in enumerate(zip(result.nodes, COLOURS)):
        axes = grid[row][0]
        times, errors = _series(result, spec.name)
        axes.plot(times, errors, color=colour, linewidth=1.4)

        for event in result.syncs:
            axes.axvline(event.true_time / 3600, color="#b0b0b0", linewidth=0.8, zorder=0)
        axes.axhline(0.0, color="#333333", linewidth=0.9)

        axes.set_ylim(-limit, limit)
        axes.set_ylabel(f"{spec.name}\n{spec.drift_ppm:+.0f} ppm", rotation=0, labelpad=34)
        axes.grid(axis="y", alpha=0.22)
        axes.tick_params(axis="x", labelbottom=row == count - 1)
        _annotate_start(axes, result, spec.name, limit)

    grid[-1][0].set_xlabel("simulated time (hours)")
    figure.suptitle(
        title
        or (
            "Clock error against the server (seconds), synchronized every "
            f"{config.sync_interval / 60:.0f} min"
        ),
        fontsize=12,
    )
    figure.text(
        0.5,
        0.005,
        "grey vertical lines are synchronizations; error drops to the residual "
        "left by asymmetric delay, then grows at the node's drift rate",
        ha="center",
        fontsize=8.5,
        color="#555555",
    )
    figure.tight_layout(rect=(0, 0.03, 1, 0.95))

    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, dpi=150)
    plt.close(figure)
    return path


def _series(result: RunResult, name: str) -> tuple[list[float], list[float]]:
    """Error samples in hours and milliseconds, with the post-sync value added."""
    times = [sample.true_time / 3600 for sample in result.samples]
    errors = [sample.errors[name] * 1000 for sample in result.samples]
    for event in result.syncs:
        times.append(event.true_time / 3600)
        errors.append(event.after[name] * 1000)

    order = sorted(range(len(times)), key=times.__getitem__)
    # Seconds, so the y-axis reads as "+4 s" rather than "+4000 ms".
    return [times[i] for i in order], [errors[i] / 1000 for i in order]


def _annotate_start(axes: Axes, result: RunResult, name: str, limit: float) -> None:
    """Mark where the node started, since that point is often off the trend."""
    start = result.samples[0].errors[name]
    axes.annotate(
        f"starts {start:+.2f} s",
        xy=(0.0, start),
        xytext=(8, 6 if start >= 0 else -14),
        textcoords="offset points",
        fontsize=8,
        color="#444444",
        bbox={"boxstyle": "round,pad=0.2", "facecolor": "white", "edgecolor": "none"},
    )
