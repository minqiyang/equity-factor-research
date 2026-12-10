from __future__ import annotations

import pandas as pd

from features.operators import (
    cross_sectional_rank,
    cross_sectional_zscore,
    validate_panel_data,
    winsorize_cross_sectional,
)


def cross_sectional_zscore_factor(factor: pd.DataFrame, ddof: int = 0) -> pd.DataFrame:
    return cross_sectional_zscore(factor, ddof=ddof)


def cross_sectional_rank_factor(
    factor: pd.DataFrame,
    method: str = "average",
    ascending: bool = True,
) -> pd.DataFrame:
    panel = validate_panel_data(factor, name="factor")
    return panel.rank(axis=1, method=method, ascending=ascending, pct=False)


def cross_sectional_percentile_rank_factor(
    factor: pd.DataFrame,
    method: str = "average",
    ascending: bool = True,
) -> pd.DataFrame:
    return cross_sectional_rank(factor, method=method, ascending=ascending)


def cross_sectional_winsorize_factor(
    factor: pd.DataFrame,
    *,
    lower_quantile: float = 0.01,
    upper_quantile: float = 0.99,
) -> pd.DataFrame:
    return winsorize_cross_sectional(
        factor,
        lower_quantile=lower_quantile,
        upper_quantile=upper_quantile,
    )


__all__ = [
    "cross_sectional_percentile_rank_factor",
    "cross_sectional_rank_factor",
    "cross_sectional_winsorize_factor",
    "cross_sectional_zscore_factor",
]
