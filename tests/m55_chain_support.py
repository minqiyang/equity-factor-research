"""Shorter runs of the M5.5 stage chain in the slow test modules, with the results of the plain run.

``reuse_index_tilt_books`` and ``reuse_rebalance_members`` keep the last results of two pure functions of
``m55_index_tilt``. The other helpers compute independent parts of a stage in child processes.
``test_m55_chain_support`` checks them.
"""

from __future__ import annotations

from typing import Any, Callable

import pandas as pd
import pytest

from research import m55_driver as driver
from research import m55_index_tilt as tilt
from slow_module_support import Recent, content, in_child


BOOKS_KEPT = 64
MEMBERS_KEPT = 4096


def reuse_index_tilt_books(patch: pytest.MonkeyPatch) -> None:
    """Keep the books of ``m55_index_tilt.run_book``. Use it for the stages of one world only: a comparison of two
    worlds, or of two code versions, needs a separate computation on each side."""
    run_book, books = tilt.run_book, Recent(BOOKS_KEPT)

    def reused(inputs: Any, target: pd.DataFrame, events: pd.DataFrame, costs: pd.DataFrame,
               rates: pd.DataFrame | None = None) -> Any:
        read = content(inputs.prices, inputs.start, inputs.end, inputs.intervals, target, events, costs, rates)
        return books.get((tilt.run_long_only_backtest, read), lambda: run_book(inputs, target, events, costs, rates))

    patch.setattr(tilt, "run_book", reused)


def reuse_rebalance_members(patch: pytest.MonkeyPatch) -> None:
    """Keep the member step of each rebalance, which reads no signal. Its scope is that of ``reuse_index_tilt_books``."""
    rebalance_members, members = tilt.rebalance_members, Recent(MEMBERS_KEPT)
    last: list[Any] = [(), b""]

    def reused(inputs: Any, date: pd.Timestamp, returns: pd.DataFrame, disappearances: pd.DataFrame,
               first_return: pd.Series) -> dict[str, Any]:
        read = (inputs.prices, inputs.eligible, inputs.market_equity, inputs.me_reason, returns, disappearances,
                first_return)
        if len(last[0]) != len(read) or any(old is not new for old, new in zip(last[0], read)):
            last[:] = read, content(*read)
        return dict(members.get((last[1], date), lambda: rebalance_members(
            inputs, date, returns, disappearances, first_return)))

    patch.setattr(tilt, "rebalance_members", reused)


def share_segment_engine_pairs(patch: pytest.MonkeyPatch, processes: int) -> None:
    """Compute the engine pairs of one ``m55_driver.run_segment`` call in ``processes`` child processes.

    The first signal set runs in the caller, so every child starts with the capitalization-weighted books of the
    segment. ``run_segment`` still asks for the pairs in its own order, and the arguments of each request must be
    those that the child used. A pair outside a segment runs its two loader runs in two processes. Call it after
    ``reuse_index_tilt_books``.
    """
    signal_sets, engine_pair = driver.signal_sets, driver.engine_pair
    sets: dict[str, dict[str, Any]] = {}
    started: dict[str, tuple[tuple, Callable[[], Any]]] = {}

    def one_run(run: str, args: tuple) -> dict[str, Any]:
        with pytest.MonkeyPatch.context() as only:
            only.setattr(driver, "RUNS", (run,))
            return engine_pair(*args)

    def both_runs(*args: Any) -> dict[str, Any]:
        first, second = driver.RUNS
        other = in_child(lambda: one_run(second, args))
        return {**one_run(first, args), **other()}

    def recorded_sets(*args: Any) -> dict[str, dict[str, Any]]:
        sets.clear()
        started.clear()
        sets.update(signal_sets(*args))
        return dict(sets)

    def shared_pair(frames: Any, signals: Any, start: Any, end: Any, period: str = "screen",
                    half_spread: Any = None, min_valid: int | None = None) -> Any:
        name = next((name for name, spec in sets.items() if spec["signals"] is signals), None)
        if name is None:
            return both_runs(frames, signals, start, end, period, half_spread, min_valid)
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


def start_check_segments_early(patch: pytest.MonkeyPatch) -> None:
    """Run the two check segments in child processes from the start of the confirm segment. They read only the data,
    the quotes, and the frozen shortlist, and the check stage must ask for them with the arguments used here."""
    run_segment = driver.run_segment
    early: dict[str, tuple[tuple, Callable[[], Any]]] = {}

    def run(data: Any, quotes: pd.DataFrame, segment: dict[str, Any], *rest: Any) -> dict[str, Any]:
        if segment["name"] in early:
            (data_used, quotes_used, *used), result = early.pop(segment["name"])
            assert data_used is data and quotes_used.equals(quotes) and used == [segment, *rest]
            return result()
        if segment["name"] == "confirm":
            plan = driver.segment_plan(driver.w.calendar(data))
            for name in ("check_pre_seal", "check_post_seal"):
                args = data, quotes, plan[name], *rest
                early[name] = args, in_child(lambda args=args: run_segment(*args))
        return run_segment(data, quotes, segment, *rest)

    patch.setattr(driver, "run_segment", run)


def _once(compute: Callable[[], Any]) -> Callable[[], Any]:
    kept: list[Any] = []

    def result() -> Any:
        if not kept:
            kept.append(compute())
        return kept[0]

    return result
