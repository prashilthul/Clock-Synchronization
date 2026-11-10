import pytest

from clock_sync.config import SimConfig, fleet
from clock_sync.simulation import Simulation

# Half an hour of simulated time between corrections, sampled every 30 s.
CONFIG = SimConfig(
    nodes=fleet(4),
    duration=5400.0,
    step=30.0,
    sync_interval=1800.0,
    seed=42,
)


def test_run_samples_to_the_end_at_the_configured_step():
    result = Simulation(CONFIG).run()

    assert len(result.samples) == 181
    assert result.samples[0].true_time == 0.0
    assert result.samples[-1].true_time == 5400.0


def test_syncs_happen_at_exact_multiples_of_the_interval():
    result = Simulation(CONFIG).run()

    assert [event.true_time for event in result.syncs] == [1800.0, 3600.0, 5400.0]
    assert [event.index for event in result.syncs] == [1, 2, 3]


def test_syncs_land_on_their_timestamp_even_between_samples():
    config = SimConfig(duration=100.0, step=7.0, sync_interval=30.0)

    result = Simulation(config).run()

    assert [event.true_time for event in result.syncs] == [30.0, 60.0, 90.0]
    assert 30.0 not in [sample.true_time for sample in result.samples]


def test_every_sync_pulls_all_nodes_within_the_delay_asymmetry_bound():
    result = Simulation(CONFIG).run()
    bound = (
        CONFIG.network.max_delay - CONFIG.network.min_delay
    ) / 2 + 1e-3  # leaves room for drift during the exchange

    for event in result.syncs:
        for name, error in event.after.items():
            assert abs(error) <= bound, f"{name} still off by {error:.4f}s"


def test_error_returns_between_syncs_at_the_clock_drift_rate():
    result = Simulation(CONFIG).run()
    first, second = result.syncs[0], result.syncs[1]

    # N1 drifts 800 ppm, so half an hour should cost it ~1.44 s.
    gained = second.before["N1"] - first.after["N1"]
    assert gained == pytest.approx(1.44, abs=0.05)

    # N2 runs the other way and becomes slower, i.e. more negative.
    lost = second.before["N2"] - first.after["N2"]
    assert lost < -1.0


def test_before_is_much_worse_than_after_every_time():
    result = Simulation(CONFIG).run()

    for event in result.syncs:
        worst_before = max(abs(value) for value in event.before.values())
        worst_after = max(abs(value) for value in event.after.values())
        assert worst_after < worst_before / 10


def test_a_seed_reproduces_the_run_exactly():
    first = Simulation(CONFIG).run()
    second = Simulation(CONFIG).run()

    assert first.samples == second.samples
    assert first.syncs == second.syncs


def test_different_seeds_change_the_residual_but_not_the_drift():
    first = Simulation(CONFIG).run()
    second = Simulation(SimConfig(
        nodes=fleet(4), duration=5400.0, step=30.0, sync_interval=1800.0, seed=7
    )).run()

    assert first.syncs[0].before == second.syncs[0].before
    assert first.syncs[0].after != second.syncs[0].after
