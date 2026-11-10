from clock_sync.network import Network, NetworkConfig

CONFIG = NetworkConfig(min_delay=0.020, max_delay=0.120, server_processing=0.002)


def test_same_seed_reproduces_the_same_delays():
    first = [Network(CONFIG, seed=42).sample_path() for _ in range(3)]
    second = [Network(CONFIG, seed=42).sample_path() for _ in range(3)]

    assert first == second


def test_different_seeds_give_different_delays():
    first = [Network(CONFIG, seed=1).sample_path() for _ in range(3)]
    second = [Network(CONFIG, seed=2).sample_path() for _ in range(3)]

    assert first != second


def test_delays_stay_within_the_configured_bounds():
    network = Network(CONFIG, seed=7)

    for _ in range(200):
        path = network.sample_path()
        assert CONFIG.min_delay <= path.forward <= CONFIG.max_delay
        assert CONFIG.min_delay <= path.reverse <= CONFIG.max_delay
        assert path.processing == CONFIG.server_processing


def test_directions_are_sampled_independently():
    network = Network(CONFIG, seed=42)
    paths = [network.sample_path() for _ in range(20)]

    assert any(path.forward != path.reverse for path in paths)


def test_round_trip_includes_both_legs_and_processing():
    path = Network(CONFIG, seed=42).sample_path()

    assert path.round_trip == path.forward + path.processing + path.reverse
