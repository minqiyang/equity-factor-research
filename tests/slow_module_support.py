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
import os
import pickle
import traceback
from collections import OrderedDict
from contextlib import contextmanager
from typing import Any, Callable, Hashable, Iterator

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


def share_segment_engine_pairs(patch: pytest.MonkeyPatch, processes: int) -> None:
    """Compute the engine pairs of one ``m55_driver.run_segment`` call in ``processes`` child processes.

    The first signal set runs in the caller, so every child starts with the capitalization-weighted books of the
    segment. ``run_segment`` still asks for the pairs in its own order, and the arguments of each request must be
    those that the child used. Call it after ``reuse_index_tilt_books``.
    """
    from research import m55_driver as driver

    signal_sets, engine_pair = driver.signal_sets, driver.engine_pair
    sets: dict[str, dict[str, Any]] = {}
    started: dict[str, tuple[tuple, Callable[[], Any]]] = {}

    def recorded_sets(*args: Any) -> dict[str, dict[str, Any]]:
        sets.clear()
        started.clear()
        sets.update(signal_sets(*args))
        return dict(sets)

    def shared_pair(frames: Any, signals: Any, start: Any, end: Any, period: str = "screen",
                    half_spread: Any = None, min_valid: int | None = None) -> Any:
        name = next((name for name, spec in sets.items() if spec["signals"] is signals), None)
        if name is None:
            return engine_pair(frames, signals, start, end, period, half_spread, min_valid)
        if name in started:
            (frames_used, *used), result = started[name]
            assert frames_used is frames and used == [start, end, period, id(half_spread), min_valid]
            return result()[name]
        value = engine_pair(frames, signals, start, end, period, half_spread, min_valid)
        rest = [other for other in sets if other != name]
        for share in (rest[k::processes] for k in range(processes)):
            result = _once(in_child(lambda share=share: {other: engine_pair(
                frames, sets[other]["signals"], start, end, period, half_spread, sets[other]["min_valid"])
                for other in share}))
            for other in share:
                started[other] = (frames, start, end, period, id(half_spread), sets[other]["min_valid"]), result
        return value

    patch.setattr(driver, "signal_sets", recorded_sets)
    patch.setattr(driver, "engine_pair", shared_pair)


@contextmanager
def shared_book_trials(patch: pytest.MonkeyPatch, name: str, log: list, processes: int, alone: int = 0) -> Iterator[None]:
    """Run the book trials of one M4 runner call in ``processes`` processes; ``name`` is the trial function.

    The first ``alone`` calls run in the caller. Then the process forks, and each process goes on with the same loop:
    call ``k`` is computed by process ``k % processes``, and a child sends its results to the caller in call order.
    The caller therefore returns every trial, and extends ``log`` with the engine calls of each trial, in the order
    of a run in one process. A trial that raises in a child is computed again in the caller, which raises the same
    error. A child records no trial and ends where the runner summarizes the families.
    """
    from research import m4_7_sp500_pit_rerun as runner

    trial, summarize, owner = getattr(runner, name), runner._summarize_families, os.getpid()
    calls, mine, receivers, children, senders = 0, 0, {}, [], []

    def fork() -> None:
        nonlocal mine
        for turn in range(1, processes):
            receiver, sender = multiprocessing.Pipe(duplex=False)
            child = os.fork()
            if child == 0:
                mine = turn
                senders.append(sender)
                for other in (receiver, *receivers.values()):
                    other.close()
                runner._Trials.add = lambda *args, **kwargs: {}
                return
            sender.close()
            receivers[turn] = receiver
            children.append(child)

    def shared(book: str, *args: Any, **kwargs: Any) -> Any:
        nonlocal calls
        k, calls = calls - alone, calls + 1
        if k < 0:
            return trial(book, *args, **kwargs)
        if k == 0:
            fork()
        turn, label = k % processes, (k, book, kwargs["cost"], kwargs["boundary"])
        if mine:
            if turn == mine:
                before = len(log)
                try:
                    message = label, trial(book, *args, **kwargs), log[before:]
                except Exception:
                    message = label, None, []
                senders[0].send(message)
            return {}, None
        if turn == 0:
            return trial(book, *args, **kwargs)
        sent, result, entries = receivers[turn].recv()
        assert sent == label
        if result is None:
            return trial(book, *args, **kwargs)
        log.extend(entries)
        return result

    def summarized(*args: Any, **kwargs: Any) -> Any:
        if mine:
            os._exit(0)
        return summarize(*args, **kwargs)

    patch.setattr(runner, name, shared)
    patch.setattr(runner, "_summarize_families", summarized)
    try:
        yield
    finally:
        if os.getpid() != owner:
            os._exit(1)
        for receiver in receivers.values():
            receiver.close()
        for child in children:
            os.waitpid(child, 0)


def _once(compute: Callable[[], Any]) -> Callable[[], Any]:
    kept: list[Any] = []

    def result() -> Any:
        if not kept:
            kept.append(compute())
        return kept[0]

    return result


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
