import pytest

from clock_sync.config import DEFAULT_NODES, SimConfig, fleet


def test_fleet_takes_the_first_n_default_nodes():
    assert fleet(4) == DEFAULT_NODES[:4]


def test_fleet_extends_past_the_predefined_nodes():
    nodes = fleet(8)

    assert len(nodes) == 8
    assert len({node.name for node in nodes}) == 8


def test_fleet_rejects_a_cluster_that_cannot_disagree():
    with pytest.raises(ValueError):
        fleet(1)


def test_fleet_rejects_a_negative_count():
    with pytest.raises(ValueError):
        fleet(-2)


@pytest.mark.parametrize("field", ["duration", "step", "sync_interval"])
def test_config_rejects_non_positive_timings(field):
    with pytest.raises(ValueError):
        SimConfig(**{field: 0})


def test_realtime_requires_a_positive_speed():
    with pytest.raises(ValueError):
        SimConfig(realtime=True, speed=0)
