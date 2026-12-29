from pathlib import Path

import pytest


@pytest.fixture(scope="session")
def logs():
    return Path(__file__).parent / "fixtures" / "orca"


@pytest.fixture
def feed_until():
    """Pause a running parser immediately after a line in the reference log."""
    def feed(parser, lines, marker):
        for line in lines:
            calc = parser.feed(line)
            if marker in line:
                return calc
        pytest.fail(f"Expected a line containing {marker!r}")

    return feed
