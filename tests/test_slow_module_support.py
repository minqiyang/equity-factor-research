"""The helpers of the slow modules return what the real functions return, and never hide a changed input or an error."""

from __future__ import annotations

import os
from fractions import Fraction

import numpy as np
import pandas as pd
import pytest

from backtest import portfolio
from slow_module_support import SNAPSHOTS_KEPT, in_child, reuse_engine_inputs, reuse_index_tilt_books
from research import m55_index_tilt as tilt


DATES = pd.bdate_range("2020-01-01", periods=6, name="date")


def _frame() -> pd.DataFrame:
    values = np.arange(18, dtype=float).reshape(6, 3) + 1.0
    values[1, 2] = np.nan
    return pd.DataFrame(values, index=DATES, columns=["a", "b", "c"])


FRAMES = {
    "float": _frame(), "float32": _frame().astype("float32"), "integer": _frame().fillna(0.0).astype("int64"),
    "boolean": _frame() > 5.0, "infinite": _frame().replace(4.0, np.inf), "negative_zero": _frame() * -0.0,
    "object": _frame().astype(object).replace(4.0, Fraction(1, 3)), "nullable": _frame().astype("Float64"),
    "mixed": _frame().assign(b=1, c=True), "no_columns": _frame().iloc[:, :0],
}


@pytest.mark.parametrize("name", FRAMES)
def test_reused_provenance_equals_the_real_provenance(name: str, monkeypatch) -> None:
    frame = FRAMES[name]
    real = portfolio._capture_source_frame_provenance(frame, role="prices")
    reuse_engine_inputs(monkeypatch)
    for _ in range(2):
        reused = portfolio._capture_source_frame_provenance(frame, role="prices")
        assert reused.original_cells == real.original_cells
        assert reused.original_state_digest == real.original_state_digest
        assert reused.original_dtype_names == real.original_dtype_names


def test_each_role_axis_and_value_keeps_its_own_digest(monkeypatch) -> None:
    frame = _frame()
    changed = frame.copy()
    changed.iloc[2, 1] = np.nextafter(changed.iloc[2, 1], np.inf)
    variants = [(frame, "prices"), (frame, "signals"), (changed, "prices"), (frame.iloc[::-1], "prices"),
                (frame.rename(columns={"a": "z"}), "prices"), (frame.set_axis(DATES + pd.Timedelta(days=1)), "prices")]
    real = [portfolio._source_state_digest(source, role=role) for source, role in variants]
    assert len(set(real)) == len(variants)
    reuse_engine_inputs(monkeypatch)
    for _ in range(2):
        assert [portfolio._source_state_digest(source, role=role) for source, role in variants] == real


def test_a_snapshot_dropped_from_the_kept_results_is_computed_again(monkeypatch) -> None:
    frames = [_frame() + step for step in range(SNAPSHOTS_KEPT + 2)]
    real = [portfolio._source_state_digest(frame, role="prices") for frame in frames]
    reuse_engine_inputs(monkeypatch)
    for _ in range(2):
        assert [portfolio._source_state_digest(frame, role="prices") for frame in frames] == real


def test_a_source_changed_after_the_capture_still_refuses(monkeypatch) -> None:
    reuse_engine_inputs(monkeypatch)
    prices, signals = _frame(), _frame() * 2.0
    provenance = portfolio.capture_backtest_source_provenance(prices, signals)
    portfolio._validate_backtest_source_provenance(prices=prices, signals=signals, source_provenance=provenance)
    prices.iloc[3, 0] += 1e-12
    with pytest.raises(portfolio.BacktestValidationError) as caught:
        portfolio._validate_backtest_source_provenance(prices=prices, signals=signals, source_provenance=provenance)
    assert caught.value.reason == "source_provenance_invalid"


def test_the_reused_membership_mask_is_a_separate_copy_and_keeps_every_refusal(monkeypatch) -> None:
    intervals = pd.DataFrame({
        "symbol": ["A", "B"], "permanent_id": ["a", "b"], "start_date": [DATES[0], DATES[2]],
        "end_date": [DATES[4], pd.NaT], "start_known_at": [DATES[0], DATES[2]], "end_known_at": [DATES[4], pd.NaT]})
    real = portfolio.build_pit_membership_mask(intervals, DATES, ["a", "b"], signal_lag_periods=1)
    lagged = portfolio.build_pit_membership_mask(intervals, DATES, ["a", "b"], signal_lag_periods=2)
    assert not real.equals(lagged)
    reuse_engine_inputs(monkeypatch)
    first = portfolio.build_pit_membership_mask(intervals, DATES, ["a", "b"], signal_lag_periods=1)
    first.iloc[:, :] = False
    pd.testing.assert_frame_equal(
        portfolio.build_pit_membership_mask(intervals, DATES, ["a", "b"], signal_lag_periods=1), real)
    pd.testing.assert_frame_equal(
        portfolio.build_pit_membership_mask(intervals, DATES, ["a", "b"], signal_lag_periods=2), lagged)
    for _ in range(2):
        with pytest.raises(ValueError, match="every price asset"):
            portfolio.build_pit_membership_mask(intervals, DATES, ["a", "x"], signal_lag_periods=1)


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


def test_a_child_process_returns_its_value_and_never_hides_an_error() -> None:
    def refuse() -> None:
        raise portfolio.BacktestValidationError("source_axes_invalid", "refused in the child")

    seen = []
    value, error = in_child(lambda: (seen.append(1), _frame())[1]), in_child(refuse)
    lost = in_child(lambda: os._exit(3))
    pd.testing.assert_frame_equal(value(), _frame())
    assert seen == []
    with pytest.raises(RuntimeError, match="refused in the child"):
        error()
    with pytest.raises(EOFError):
        lost()
