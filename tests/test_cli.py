import argparse

import pytest

from clock_sync.cli import main, parse_duration


@pytest.mark.parametrize(
    ("text", "seconds"),
    [
        ("500ms", 0.5),
        ("30s", 30.0),
        ("30m", 1800.0),
        ("6h", 21600.0),
        ("90", 90.0),
        (" 2.5h ", 9000.0),
    ],
)
def test_parse_duration(text, seconds):
    assert parse_duration(text) == pytest.approx(seconds)


@pytest.mark.parametrize("text", ["", "abc", "10d", "1h30m"])
def test_parse_duration_rejects_nonsense(text):
    with pytest.raises(argparse.ArgumentTypeError):
        parse_duration(text)


def test_cli_runs_without_writing_a_chart(tmp_path):
    output = tmp_path / "never.png"

    code = main(
        [
            "--duration",
            "10m",
            "--sync-interval",
            "5m",
            "--step",
            "5s",
            "--no-chart",
            "--chart",
            str(output),
        ]
    )

    assert code == 0
    assert not output.exists()
