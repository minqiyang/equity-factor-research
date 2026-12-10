from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from backtest.long_short import LongShortBacktestResult, run_long_short_backtest


def _make_long_short_panels(
    n_days: int = 15,
    n_assets: int = 20,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    dates = pd.bdate_range("2025-01-06", periods=n_days)
    assets = [f"A{i:02d}" for i in range(n_assets)]
    np.random.seed(42)
    daily_returns = np.random.normal(0.0005, 0.01, size=(n_days, n_assets))
    price_matrix = 100.0 * np.cumprod(1.0 + daily_returns, axis=0)
    prices = pd.DataFrame(price_matrix, index=dates, columns=assets)

    signals = pd.DataFrame(
        {assets[i]: float(n_assets - i) for i in range(n_assets)},
        index=dates,
    )
    return prices, signals


def test_long_short_dollar_neutral_equal_weight() -> None:
    prices, signals = _make_long_short_panels(n_assets=20)

    result = run_long_short_backtest(
        prices,
        signals,
        rebalance_frequency="D",
        quantiles=10,
        weighting_scheme="equal",
        transaction_cost_bps=0.0,
        slippage_bps=0.0,
        gross_leverage=1.0,
    )

    assert isinstance(result, LongShortBacktestResult)
    assert result.assumptions["dollar_neutral"] is True
    assert result.assumptions["gross_leverage"] == 1.0

    for date in prices.index[2:]:
        net_row = result.net_holdings.loc[date]
        assert net_row.sum() == pytest.approx(0.0, abs=1e-10)
        assert net_row.abs().sum() == pytest.approx(1.0, abs=1e-10)

        assert result.long_holdings.loc[date, "A00"] == pytest.approx(0.25)
        assert result.long_holdings.loc[date, "A01"] == pytest.approx(0.25)

        assert result.short_holdings.loc[date, "A18"] == pytest.approx(0.25)
        assert result.short_holdings.loc[date, "A19"] == pytest.approx(0.25)


def test_long_short_rank_weighting() -> None:
    prices, signals = _make_long_short_panels(n_assets=20)

    result = run_long_short_backtest(
        prices,
        signals,
        rebalance_frequency="D",
        quantiles=10,
        weighting_scheme="rank",
        gross_leverage=1.0,
    )

    for date in prices.index[2:]:
        assert result.long_holdings.loc[date, "A00"] == pytest.approx(0.5 * (2.0 / 3.0))
        assert result.long_holdings.loc[date, "A01"] == pytest.approx(0.5 * (1.0 / 3.0))


def test_long_short_costs_and_turnover() -> None:
    prices, signals = _make_long_short_panels(n_assets=20)

    result = run_long_short_backtest(
        prices,
        signals,
        rebalance_frequency="D",
        quantiles=10,
        transaction_cost_bps=10.0,
        slippage_bps=5.0,
        gross_leverage=1.0,
    )

    assert result.transaction_costs.sum() > 0.0
    assert result.slippage_costs.sum() > 0.0
    assert result.total_trading_costs.sum() == pytest.approx(
        result.transaction_costs.sum() + result.slippage_costs.sum()
    )

    trade_dates = result.turnover[result.turnover > 0.0].index
    for date in trade_dates:
        assert result.returns.loc[date] < result.gross_returns.loc[date]


def test_long_short_equity_compounding() -> None:
    prices, signals = _make_long_short_panels(n_assets=20)

    result = run_long_short_backtest(
        prices,
        signals,
        initial_capital=10_000.0,
    )

    assert result.equity_curve.iloc[0] == 10_000.0
    for i in range(1, len(result.equity_curve)):
        prev_eq = result.equity_curve.iloc[i - 1]
        ret = result.returns.iloc[i]
        assert result.equity_curve.iloc[i] == pytest.approx(prev_eq * (1.0 + ret))


def test_long_short_decile_returns_and_spread() -> None:
    prices, signals = _make_long_short_panels(n_assets=20)

    result = run_long_short_backtest(
        prices,
        signals,
        rebalance_frequency="D",
        quantiles=10,
    )

    expected_cols = [f"D{i+1}" for i in range(10)]
    assert list(result.decile_returns.columns) == expected_cols

    rebal_dates = result.decile_returns.dropna().index
    for date in rebal_dates:
        d10 = result.decile_returns.loc[date, "D10"]
        d1 = result.decile_returns.loc[date, "D1"]
        assert result.spread_returns.loc[date] == pytest.approx(d10 - d1)


def test_long_short_validation_errors() -> None:
    prices, signals = _make_long_short_panels(n_assets=10)

    with pytest.raises(ValueError, match="quantiles"):
        run_long_short_backtest(prices, signals, quantiles=1)

    with pytest.raises(ValueError, match="weighting_scheme"):
        run_long_short_backtest(prices, signals, weighting_scheme="invalid")  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="transaction_cost_bps"):
        run_long_short_backtest(prices, signals, transaction_cost_bps=-1.0)


def test_long_short_inverse_volatility_weighting() -> None:
    dates = pd.bdate_range("2025-01-06", periods=25)
    assets = [f"A{i:02d}" for i in range(20)]
    price_dict: dict[str, list[float]] = {}
    for a in assets:
        price_dict[a] = [100.0]
    for i in range(1, 25):
        for a in assets:
            if a in ("A01", "A19"):
                ret = 0.03 if i % 2 == 1 else -0.03
            else:
                ret = 0.003 if i % 2 == 1 else 0.001
            price_dict[a].append(price_dict[a][-1] * (1.0 + ret))

    prices = pd.DataFrame(price_dict, index=dates)
    signals = pd.DataFrame(
        {assets[i]: float(20 - i) for i in range(20)},
        index=dates,
    )

    result = run_long_short_backtest(
        prices,
        signals,
        rebalance_frequency="D",
        quantiles=10,
        weighting_scheme="inverse_volatility",
        volatility_window=10,
        min_volatility_periods=5,
        gross_leverage=1.0,
    )

    assert result.assumptions["weighting_scheme"] == "inverse_volatility"
    assert result.assumptions["volatility_window"] == 10
    assert result.assumptions["min_volatility_periods"] == 5

    for date in prices.index[10:]:
        assert result.net_holdings.loc[date].sum() == pytest.approx(0.0, abs=1e-6)
        assert result.long_holdings.loc[date, "A00"] > result.long_holdings.loc[date, "A01"]
        assert result.long_holdings.loc[date].sum() == pytest.approx(0.5, abs=1e-6)
        assert result.short_holdings.loc[date, "A18"] > result.short_holdings.loc[date, "A19"]
        assert result.short_holdings.loc[date].sum() == pytest.approx(0.5, abs=1e-6)


def test_long_short_inverse_volatility_causality_mutation() -> None:
    dates = pd.bdate_range("2025-01-06", periods=25)
    assets = [f"A{i:02d}" for i in range(20)]
    price_dict: dict[str, list[float]] = {a: [100.0] for a in assets}
    for i in range(1, 25):
        for a in assets:
            if a in ("A01", "A19"):
                ret = 0.03 if i % 2 == 1 else -0.03
            else:
                ret = 0.003 if i % 2 == 1 else 0.001
            price_dict[a].append(price_dict[a][-1] * (1.0 + ret))

    prices = pd.DataFrame(price_dict, index=dates)
    signals = pd.DataFrame(
        {assets[i]: float(20 - i) for i in range(20)},
        index=dates,
    )

    res_base = run_long_short_backtest(
        prices,
        signals,
        rebalance_frequency="D",
        quantiles=10,
        weighting_scheme="inverse_volatility",
        volatility_window=10,
        min_volatility_periods=5,
        signal_lag_periods=1,
        gross_leverage=1.0,
    )

    # Pick rebalance date t (index 15). Signal/vol cutoff is t-1 (index 14).
    t = dates[15]
    base_long_t = res_base.long_holdings.loc[t].copy()
    base_short_t = res_base.short_holdings.loc[t].copy()

    prices_mutated = prices.copy()
    prices_mutated.iloc[15:] = prices_mutated.iloc[15:] * 10.0

    res_mut = run_long_short_backtest(
        prices_mutated,
        signals,
        rebalance_frequency="D",
        quantiles=10,
        weighting_scheme="inverse_volatility",
        volatility_window=10,
        min_volatility_periods=5,
        signal_lag_periods=1,
        gross_leverage=1.0,
    )

    mut_long_t = res_mut.long_holdings.loc[t]
    mut_short_t = res_mut.short_holdings.loc[t]
    for a in assets:
        assert mut_long_t[a] == pytest.approx(base_long_t[a], abs=1e-10)
        assert mut_short_t[a] == pytest.approx(base_short_t[a], abs=1e-10)


def test_long_short_turnover_penalty() -> None:
    dates = pd.bdate_range("2025-01-06", periods=15)
    assets = [f"A{i:02d}" for i in range(20)]
    prices = pd.DataFrame(
        {a: [100.0 + j * 0.2 for j in range(15)] for a in assets},
        index=dates,
    )
    signal_data = {}
    for i, a in enumerate(assets):
        signal_data[a] = [
            float(20 - i) if j % 2 == 0 else float(i + 1)
            for j in range(15)
        ]
    signals = pd.DataFrame(signal_data, index=dates)

    res_no_penalty = run_long_short_backtest(
        prices,
        signals,
        rebalance_frequency="D",
        quantiles=10,
        weighting_scheme="equal",
        turnover_penalty_lambda=0.0,
    )

    res_with_penalty = run_long_short_backtest(
        prices,
        signals,
        rebalance_frequency="D",
        quantiles=10,
        weighting_scheme="equal",
        turnover_penalty_lambda=0.5,
    )

    assert res_with_penalty.assumptions["turnover_penalty_lambda"] == 0.5
    # Exact cancellation falls back to the fresh target to preserve gross one.
    pd.testing.assert_frame_equal(res_with_penalty.net_holdings, res_no_penalty.net_holdings)
    np.testing.assert_allclose(res_with_penalty.net_holdings.abs().sum(axis=1).iloc[1:], 1.0)
    assert res_with_penalty.turnover.sum() == pytest.approx(res_no_penalty.turnover.sum())

    assert (res_with_penalty.long_holdings >= -1e-10).all().all()
    assert (res_with_penalty.short_holdings >= -1e-10).all().all()
    for date in dates[1:]:
        assert res_with_penalty.net_holdings.loc[date].sum() == pytest.approx(0.0, abs=1e-6)
        assert res_with_penalty.long_holdings.loc[date].sum() == pytest.approx(0.5, abs=1e-6)
        assert res_with_penalty.short_holdings.loc[date].sum() == pytest.approx(0.5, abs=1e-6)


def test_long_short_volatility_and_turnover_validation() -> None:
    prices, signals = _make_long_short_panels(n_assets=10)

    with pytest.raises(ValueError, match="turnover_penalty_lambda"):
        run_long_short_backtest(prices, signals, turnover_penalty_lambda=-0.1)

    with pytest.raises(ValueError, match="turnover_penalty_lambda"):
        run_long_short_backtest(prices, signals, turnover_penalty_lambda=1.0)

    with pytest.raises(ValueError, match="volatility_window"):
        run_long_short_backtest(prices, signals, volatility_window=0)

    with pytest.raises(ValueError, match="min_volatility_periods"):
        run_long_short_backtest(prices, signals, volatility_window=10, min_volatility_periods=15)
