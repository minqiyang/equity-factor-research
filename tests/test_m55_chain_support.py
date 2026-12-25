"""The helpers of the M5.5 chain return what the plain functions return for the same arguments."""

from __future__ import annotations

import os
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from m55_chain_support import (reuse_index_tilt_books, reuse_rebalance_members, share_segment_engine_pairs,
                               start_check_segments_early)
from research import m55_driver as driver
from research import m55_index_tilt as tilt


DATES = pd.bdate_range("2020-01-01", periods=6, name="date")


def _frame() -> pd.DataFrame:
    values = np.arange(18, dtype=float).reshape(6, 3) + 1.0
    values[1, 2] = np.nan
    return pd.DataFrame(values, index=DATES, columns=["a", "b", "c"])


def test_a_book_is_reused_only_for_equal_inputs_on_the_same_engine(monkeypatch) -> None:
    calls = []

    def run_book(inputs, target, events, costs, rates=None):
        calls.append(rates)
        return object()

    monkeypatch.setattr(tilt, "run_book", run_book)
    reuse_index_tilt_books(monkeypatch)
    empty = pd.DataFrame()
    inputs = tilt.TiltInputs.__new__(tilt.TiltInputs)
    for name, value in {"prices": _frame(), "start": DATES[0], "end": DATES[-1], "intervals": empty}.items():
        object.__setattr__(inputs, name, value)
    target = _frame().iloc[2:4]
    first = tilt.run_book(inputs, target, empty, empty)
    assert tilt.run_book(inputs, target.copy(), empty, empty) is first and len(calls) == 1
    changes = [(inputs, target * 2.0, empty, empty, None), (inputs, target, target, empty, None),
               (inputs, target, empty, target, None), (inputs, target, empty, empty, target)]
    for change in changes:
        assert tilt.run_book(*change) is not first
    object.__setattr__(inputs, "prices", _frame() + 1.0)
    assert tilt.run_book(inputs, target, empty, empty) is not first
    assert len(calls) == 2 + len(changes)
    object.__setattr__(inputs, "prices", _frame())
    monkeypatch.setattr(tilt, "run_long_only_backtest", lambda *args, **kwargs: None)
    assert tilt.run_book(inputs, target, empty, empty) is not first


def test_the_member_step_is_reused_only_for_equal_panels_and_dates(monkeypatch) -> None:
    calls = []

    def rebalance_members(inputs, date, returns, disappearances, first_return):
        calls.append(date)
        return {"sum": float(returns.sum().sum()), "date": date}

    monkeypatch.setattr(tilt, "rebalance_members", rebalance_members)
    reuse_rebalance_members(monkeypatch)
    panels = {name: _frame() for name in ("prices", "eligible", "market_equity", "me_reason")}
    others = _frame(), _frame(), _frame()["a"]
    first = tilt.rebalance_members(SimpleNamespace(**panels, signals=1), DATES[3], *others)
    first["date"] = None                               # a caller that edits its result changes no kept result
    equal = {name: _frame() for name in panels}
    again = tilt.rebalance_members(SimpleNamespace(**equal, signals=2), DATES[3], _frame(), _frame(), _frame()["a"])
    assert again == {"sum": first["sum"], "date": DATES[3]} and len(calls) == 1
    tilt.rebalance_members(SimpleNamespace(**panels), DATES[4], *others)
    assert len(calls) == 2
    for name in panels:
        tilt.rebalance_members(SimpleNamespace(**{**panels, name: _frame() * 2.0}), DATES[3], *others)
    for k in range(3):
        changed = [other * 2.0 if j == k else other for j, other in enumerate(others)]
        tilt.rebalance_members(SimpleNamespace(**panels), DATES[3], *changed)
    assert len(calls) == 2 + len(panels) + 3


def test_shared_engine_pairs_are_those_of_the_same_arguments(monkeypatch) -> None:
    here, frames, spread = os.getpid(), {"primary": _frame()}, _frame()
    sets = {name: {"signals": {"primary": name}, "min_valid": k} for k, name in enumerate("ABCDEF")}

    def engine_pair(frames, signals, start, end, period="screen", half_spread=None, min_valid=None):
        return {"set": signals["primary"], "span": (start, end, period), "min_valid": min_valid,
                "sum": float((frames["primary"] + half_spread).sum().sum()), "process": os.getpid()}

    monkeypatch.setattr(driver, "signal_sets", lambda *args: sets)
    monkeypatch.setattr(driver, "engine_pair", engine_pair)
    share_segment_engine_pairs(monkeypatch, processes=2)
    for span in ((1, 2), (3, 4)):                       # a second segment starts again
        for name, spec in driver.signal_sets().items():
            args = frames, spec["signals"], *span, "confirm", spread, spec["min_valid"]
            found = driver.engine_pair(*args)
            assert (found.pop("process") == here) == (name == "A")
            assert found == {k: v for k, v in engine_pair(*args).items() if k != "process"}
    with pytest.raises(AssertionError):
        driver.engine_pair(frames, sets["B"]["signals"], 9, 9, "confirm", spread, 1)


def test_a_pair_outside_a_segment_joins_its_two_loader_runs(monkeypatch) -> None:
    def engine_pair(*args):
        return {run: (args, os.getpid()) for run in driver.RUNS}

    monkeypatch.setattr(driver, "engine_pair", engine_pair)
    share_segment_engine_pairs(monkeypatch, processes=2)
    found = driver.engine_pair("frames", "signals", 1, 2)
    assert list(found) == list(driver.RUNS) == ["primary", "last_close"]
    assert {args for args, _ in found.values()} == {("frames", "signals", 1, 2, "screen", None, None)}
    assert found["primary"][1] == os.getpid() != found["last_close"][1]


def test_early_check_segments_need_the_arguments_of_the_check_stage(monkeypatch) -> None:
    names = "confirm", "check_pre_seal", "check_post_seal"
    plan, data, quotes = {name: {"name": name} for name in names}, object(), _frame()
    monkeypatch.setattr(driver, "segment_plan", lambda calendar: plan)
    monkeypatch.setattr(driver.w, "calendar", lambda data: DATES)
    monkeypatch.setattr(driver, "run_segment", lambda data, quotes, segment, *rest: {
        "segment": segment["name"], "rest": rest, "process": os.getpid()})
    start_check_segments_early(monkeypatch)
    for name in names:
        found = driver.run_segment(data, quotes.copy(), plan[name], ["S7"], {"a": 1})
        assert (found["segment"], found["rest"]) == (name, (["S7"], {"a": 1}))
        assert (found["process"] == os.getpid()) == (name == "confirm")
    driver.run_segment(data, quotes, plan["confirm"], ["S7"], {"a": 1})
    with pytest.raises(AssertionError):
        driver.run_segment(data, quotes, plan["check_pre_seal"], ["S3"], {"a": 1})
    assert driver.run_segment(data, quotes, plan["check_pre_seal"], ["S3"], {"a": 1})["process"] == os.getpid()
