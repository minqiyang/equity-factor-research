"""Make test-local support modules importable without changing package layout, and shorten the slow modules."""

from __future__ import annotations

import gc
import sys
from pathlib import Path

import pytest


_TESTS_DIR = Path(__file__).resolve().parent
if str(_TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(_TESTS_DIR))

# The engine snapshots create millions of small objects; the default threshold scans them again and again.
gc.set_threshold(200_000, 50, 1000)


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Start the slow tests first, so that no long test begins when the other workers are done."""
    items.sort(key=lambda item: item.get_closest_marker("slow") is None)


@pytest.fixture(scope="module")
def reused_engine_inputs():
    """A slow module asks for this fixture in its ``pytestmark`` (``repeated_call_support.reuse_engine_inputs``)."""
    from repeated_call_support import reuse_engine_inputs

    with pytest.MonkeyPatch.context() as patch:
        reuse_engine_inputs(patch)
        yield
