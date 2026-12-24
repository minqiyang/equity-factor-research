"""Reuse of repeated pure calls and of expensive fixture values, and a second process, for the slow test modules.

The long synthetic runs call the engine hundreds of times on one price panel. Every call snapshots the same source
frames and builds the same membership mask again, and the M5.5 chain runs the same capitalization-weighted book once
for each signal set. The helpers here keep the last results of those pure functions. The key is the exact content of
the arguments, so a changed value, label, or dtype always reaches the real function, and an exception is never kept.
``test_slow_module_support`` checks each helper against the real function.
"""

from __future__ import annotations

import fcntl
import hashlib
import multiprocessing
import pickle
import traceback
from collections import OrderedDict
from typing import Any, Callable, Hashable

import numpy as np
import pandas as pd
import pytest


SNAPSHOTS_KEPT = 8
MASKS_KEPT = 8
BOOKS_KEPT = 64


class _Recent:
    """The most recently used results, at most ``size`` of them."""

    def __init__(self, size: int) -> None:
        self.size = size
        self.values: OrderedDict[Hashable, Any] = OrderedDict()

    def get(self, key: Hashable, compute: Callable[[], Any]) -> Any:
        if key not in self.values:
            self.values[key] = compute()
        self.values.move_to_end(key)
        while len(self.values) > self.size:
            self.values.popitem(last=False)
        return self.values[key]


def _content(*values: Any) -> bytes:
    return hashlib.sha256(pickle.dumps(values)).digest()


def _cells_key(frame: pd.DataFrame) -> Hashable | None:
    """The bytes and dtypes of the cells, or None for a column that is not a plain bool, integer, or float array."""
    if any(not isinstance(dtype, np.dtype) or dtype.kind not in "biuf" for dtype in frame.dtypes):
        return None
    digest = hashlib.sha256()
    for column in range(frame.shape[1]):
        digest.update(np.ascontiguousarray(frame.iloc[:, column].to_numpy()))
    return frame.shape, tuple(str(dtype) for dtype in frame.dtypes), digest.digest()


def reuse_engine_inputs(patch: pytest.MonkeyPatch) -> None:
    """Keep the source snapshots, their digests, and the membership masks of ``backtest.portfolio``."""
    from backtest import portfolio

    snapshot, state_digest = portfolio._snapshot_source_cells, portfolio._snapshot_state_digest
    membership = portfolio.build_pit_membership_mask
    snapshots, digests, masks = _Recent(SNAPSHOTS_KEPT), _Recent(SNAPSHOTS_KEPT), _Recent(MASKS_KEPT)

    def snapshot_source_cells(source: pd.DataFrame) -> Any:
        key = _cells_key(source)
        return snapshot(source) if key is None else snapshots.get(key, lambda: snapshot(source))

    def snapshot_state_digest(*, role: str, axis_fingerprint: tuple, dtype_names: tuple, cells: tuple) -> str:
        def compute() -> str:
            return state_digest(role=role, axis_fingerprint=axis_fingerprint, dtype_names=dtype_names, cells=cells)

        if not any(cells is kept for kept in snapshots.values.values()):
            return compute()
        # The entry holds ``cells``, so its id cannot pass to another object while the entry is kept.
        key = role, axis_fingerprint, dtype_names, id(cells)
        return digests.get(key, lambda: (compute(), cells))[0]

    def build_pit_membership_mask(intervals: Any, dates: pd.DatetimeIndex, assets: list[str], *,
                                  signal_lag_periods: int = 1) -> pd.DataFrame:
        key = _content(intervals, dates, assets, signal_lag_periods)
        return masks.get(key, lambda: membership(intervals, dates, assets,
                                                 signal_lag_periods=signal_lag_periods)).copy()

    patch.setattr(portfolio, "_snapshot_source_cells", snapshot_source_cells)
    patch.setattr(portfolio, "_snapshot_state_digest", snapshot_state_digest)
    patch.setattr(portfolio, "build_pit_membership_mask", build_pit_membership_mask)


def reuse_index_tilt_books(patch: pytest.MonkeyPatch) -> None:
    """Keep the books of ``m55_index_tilt.run_book``. Use it for the stages of one world only: a comparison of two
    worlds, or of two code versions, needs a separate computation on each side."""
    from research import m55_index_tilt as tilt

    run_book, books = tilt.run_book, _Recent(BOOKS_KEPT)

    def reused(inputs: Any, target: pd.DataFrame, events: pd.DataFrame, costs: pd.DataFrame,
               rates: pd.DataFrame | None = None) -> Any:
        content = _content(inputs.prices, inputs.start, inputs.end, inputs.intervals, target, events, costs, rates)
        return books.get((tilt.run_long_only_backtest, content),
                         lambda: run_book(inputs, target, events, costs, rates))

    patch.setattr(tilt, "run_book", reused)


def once_per_session(config: pytest.Config, tmp_path_factory: pytest.TempPathFactory, name: str,
                     compute: Callable[[], Any]) -> Any:
    """Compute ``name`` once per xdist session; every other worker loads its exact pickle.

    This is the pytest-xdist pattern for a once-only fixture: the lock and the pickle
    live in the temporary root that only this session's workers share. Only xdist
    workers carry ``config.workerinput``; outside a worker that root is shared across
    sessions, so the value is computed directly.
    """
    if not hasattr(config, "workerinput"):
        return compute()
    path = tmp_path_factory.getbasetemp().parent / f"{name}.pickle"
    with open(f"{path}.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if path.is_file():
            return pickle.loads(path.read_bytes())
        value = compute()
        path.write_bytes(pickle.dumps(value))
        return value


def in_child(compute: Callable[[], Any]) -> Callable[[], Any]:
    """Start ``compute`` in a forked process. The returned function waits for its value; an error in
    the child, with its traceback, is an error of the caller."""
    context = multiprocessing.get_context("fork")
    receiver, sender = context.Pipe(duplex=False)

    def run() -> None:
        try:
            message = True, compute()
        except Exception:
            message = False, traceback.format_exc()
        sender.send(message)

    process = context.Process(target=run)
    process.start()
    sender.close()

    def result() -> Any:
        with receiver:
            finished, value = receiver.recv()
        process.join()
        if not finished:
            raise RuntimeError(f"the child process failed:\n{value}")
        return value

    return result
