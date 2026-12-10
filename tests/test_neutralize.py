from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from features.neutralize import (
    cross_sectional_demean,
    cross_sectional_group_neutralize,
    cross_sectional_neutralize,
)


def _panel(values: dict[str, list[float]], *, start: str = "2025-01-06") -> pd.DataFrame:
    first_col = next(iter(values.values()))
    dates = pd.bdate_range(start, periods=len(first_col))
    return pd.DataFrame(values, index=dates)


def test_cross_sectional_demean_hand_calculated() -> None:
    factor = _panel({"AAA": [1.0, 10.0], "BBB": [2.0, 20.0], "CCC": [3.0, 30.0]})

    result = cross_sectional_demean(factor)

    expected = _panel({"AAA": [-1.0, -10.0], "BBB": [0.0, 0.0], "CCC": [1.0, 10.0]})
    assert_frame_equal(result, expected)


def test_cross_sectional_demean_preserves_nans() -> None:
    factor = _panel({"AAA": [1.0], "BBB": [np.nan], "CCC": [3.0]})

    result = cross_sectional_demean(factor)

    expected = _panel({"AAA": [-1.0], "BBB": [np.nan], "CCC": [1.0]})
    assert_frame_equal(result, expected)


def test_cross_sectional_neutralize_single_risk_factor_orthogonality() -> None:
    x = _panel(
        {
            "A": [1.0, 2.0, 3.0],
            "B": [2.0, 3.0, 4.0],
            "C": [3.0, 4.0, 5.0],
            "D": [4.0, 5.0, 6.0],
            "E": [5.0, 6.0, 7.0],
        },
    )
    y = _panel(
        {
            "A": [2.0 + 0.1, 4.0 + 0.2, 6.0 + 0.3],
            "B": [4.0 - 0.2, 6.0 - 0.1, 8.0 + 0.0],
            "C": [6.0 + 0.5, 8.0 + 0.3, 10.0 - 0.2],
            "D": [8.0 - 0.1, 10.0 + 0.4, 12.0 + 0.1],
            "E": [10.0 + 0.0, 12.0 - 0.3, 14.0 + 0.4],
        },
    )

    residual = cross_sectional_neutralize(y, x, add_intercept=True)

    for date in y.index:
        res_row = residual.loc[date].to_numpy(dtype=float)
        x_row = x.loc[date].to_numpy(dtype=float)

        assert float(np.sum(res_row)) == pytest.approx(0.0, abs=1e-10)
        assert float(np.dot(x_row, res_row)) == pytest.approx(0.0, abs=1e-10)
        corr = np.corrcoef(x_row, res_row)[0, 1]
        assert float(corr) == pytest.approx(0.0, abs=1e-10)


def test_cross_sectional_neutralize_multiple_risk_factors() -> None:
    x1 = _panel(
        {
            "A": [1.0, 2.0],
            "B": [2.0, 1.0],
            "C": [3.0, 4.0],
            "D": [4.0, 3.0],
            "E": [5.0, 5.0],
        },
    )
    x2 = _panel(
        {
            "A": [0.5, 0.2],
            "B": [0.1, 0.4],
            "C": [0.8, 0.3],
            "D": [0.2, 0.7],
            "E": [0.9, 0.1],
        },
    )
    y = _panel(
        {
            "A": [3.0 * 1.0 - 1.5 * 0.5 + 0.1, 3.0 * 2.0 - 1.5 * 0.2 + 0.2],
            "B": [3.0 * 2.0 - 1.5 * 0.1 - 0.1, 3.0 * 1.0 - 1.5 * 0.4 + 0.0],
            "C": [3.0 * 3.0 - 1.5 * 0.8 + 0.3, 3.0 * 4.0 - 1.5 * 0.3 - 0.2],
            "D": [3.0 * 4.0 - 1.5 * 0.2 - 0.2, 3.0 * 3.0 - 1.5 * 0.7 + 0.1],
            "E": [3.0 * 5.0 - 1.5 * 0.9 + 0.0, 3.0 * 5.0 - 1.5 * 0.1 - 0.1],
        },
    )

    residual = cross_sectional_neutralize(y, [x1, x2], add_intercept=True)

    for date in y.index:
        res = residual.loc[date].to_numpy(dtype=float)
        v1 = x1.loc[date].to_numpy(dtype=float)
        v2 = x2.loc[date].to_numpy(dtype=float)

        assert float(np.sum(res)) == pytest.approx(0.0, abs=1e-10)
        assert float(np.dot(v1, res)) == pytest.approx(0.0, abs=1e-10)
        assert float(np.dot(v2, res)) == pytest.approx(0.0, abs=1e-10)


def test_cross_sectional_neutralize_preserves_nans() -> None:
    x = _panel({"A": [1.0], "B": [np.nan], "C": [3.0], "D": [4.0], "E": [5.0]})
    y = _panel({"A": [2.0], "B": [4.0], "C": [np.nan], "D": [8.0], "E": [10.0]})

    residual = cross_sectional_neutralize(y, x)

    assert pd.isna(residual.loc[y.index[0], "B"])
    assert pd.isna(residual.loc[y.index[0], "C"])

    valid_res = residual.loc[y.index[0], ["A", "D", "E"]].to_numpy(dtype=float)
    assert float(np.sum(valid_res)) == pytest.approx(0.0, abs=1e-10)


def test_cross_sectional_group_neutralize_static_mapping() -> None:
    factor = _panel(
        {
            "AAPL": [10.0, 20.0],
            "MSFT": [20.0, 30.0],
            "XOM": [5.0, 10.0],
            "CVX": [7.0, 14.0],
        },
    )
    groups = {
        "AAPL": "Tech",
        "MSFT": "Tech",
        "XOM": "Energy",
        "CVX": "Energy",
    }

    result = cross_sectional_group_neutralize(factor, groups)

    expected = _panel(
        {
            "AAPL": [-5.0, -5.0],
            "MSFT": [5.0, 5.0],
            "XOM": [-1.0, -2.0],
            "CVX": [1.0, 2.0],
        },
    )
    assert_frame_equal(result, expected)


def test_cross_sectional_group_neutralize_dynamic_groups() -> None:
    factor = _panel(
        {
            "A": [10.0, 20.0],
            "B": [20.0, 30.0],
            "C": [5.0, 10.0],
        },
    )
    groups = pd.DataFrame(
        {
            "A": ["G1", "G1"],
            "B": ["G1", "G2"],
            "C": ["G2", "G2"],
        },
        index=factor.index,
    )

    result = cross_sectional_group_neutralize(factor, groups)

    assert result.loc[factor.index[0], "A"] == pytest.approx(-5.0)
    assert result.loc[factor.index[0], "B"] == pytest.approx(5.0)
    assert result.loc[factor.index[0], "C"] == pytest.approx(0.0)

    assert result.loc[factor.index[1], "A"] == pytest.approx(0.0)
    assert result.loc[factor.index[1], "B"] == pytest.approx(10.0)
    assert result.loc[factor.index[1], "C"] == pytest.approx(-10.0)


def test_neutralize_input_validation_errors() -> None:
    y = _panel({"A": [1.0], "B": [2.0]})
    x = _panel({"A": [1.0], "C": [2.0]})

    with pytest.raises(ValueError, match="columns"):
        cross_sectional_neutralize(y, x)

    with pytest.raises(ValueError, match="min_assets"):
        cross_sectional_neutralize(y, y, min_assets=1)
