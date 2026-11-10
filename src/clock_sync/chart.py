"""Static plot of clock error over simulated time."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402  (backend must be set first)

from .simulation import RunResult  # noqa: E402

COLOURS = ("#1f77b4", "#d62728", "#2ca02c", "#9467bd", "#ff7f0e", "#8c564b")


def plot_run(result: RunResult, path: Path, title: str = "") -> Path:
    """Write the error-vs-time chart for every node and return its path.

    The line for each node comes from the samples, which are taken before a
    sync; the value just after each correction is inserted at the same time,
    so the correction appears as a vertical snap to the axis and the drift in
    between as the slope that follows it.
    """
    hours = [sample.true_time / 3600 for sample in result.samples]
    config = result.config

    figure, axes = plt.subplots(figsize=(12, 6))
    for index, spec in enumerate(result.nodes):
        errors = [sample.errors[spec.name] * 1000 for sample in result.samples]
        times = list(hours)
        for event in result.syncs:
            times.append(event.true_time / 3600)
            errors.append(event.after[spec.name] * 1000)
        order = sorted(range(len(times)), key=times.__getitem__)
        axes.plot(
            [times[i] for i in order],
            [errors[i] for i in order],
            linewidth=1.2,
            color=COLOURS[index % len(COLOURS)],
            label=f"{spec.name} ({spec.drift_ppm:+.0f} ppm)",
        )

    for event in result.syncs:
        axes.axvline(
            event.true_time / 3600,
            color="#999999",
            linestyle="--",
            linewidth=0.8,
            zorder=0,
        )
    axes.axhline(0, color="#444444", linewidth=0.8)

    if result.syncs:
        top = axes.get_ylim()[1]
        axes.text(
            result.syncs[0].true_time / 3600,
            top,
            " sync",
            color="#666666",
            va="top",
            fontsize=9,
        )

    axes.set_xlabel("simulated time (hours)")
    axes.set_ylabel("clock error vs server (ms)")
    axes.set_title(
        title
        or (
            f"clock error with a sync every "
            f"{config.sync_interval / 60:.0f} min, seed {config.seed}"
        )
    )
    axes.grid(alpha=0.25)
    axes.legend(loc="upper right", fontsize=9, frameon=False)
    figure.tight_layout()

    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, dpi=150)
    plt.close(figure)
    return path
