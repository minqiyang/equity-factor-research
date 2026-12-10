from __future__ import annotations

import numpy as np
import pandas as pd
from pandas.api.types import is_bool_dtype, is_numeric_dtype


def validate_panel_data(data: pd.DataFrame, *, name: str = "data") -> pd.DataFrame:
    if not isinstance(data, pd.DataFrame):
        raise TypeError(f"{name} must be a pandas DataFrame")

    if not isinstance(data.index, pd.DatetimeIndex):
        raise TypeError(f"{name} must be indexed by a pandas DatetimeIndex")

    if data.empty:
        raise ValueError(f"{name} must not be empty")

    if data.index.has_duplicates:
        raise ValueError(f"{name} index must not contain duplicate dates")

    if not data.index.is_monotonic_increasing:
        raise ValueError(f"{name} index must be sorted in increasing date order")

    duplicate_columns = data.columns[data.columns.duplicated()].unique().tolist()
    if duplicate_columns:
        raise ValueError(
            f"{name} must not contain duplicate asset columns: {duplicate_columns}"
        )

    invalid_columns = [
        column for column in data.columns if is_bool_dtype(data[column].dtype) or not is_numeric_dtype(data[column].dtype)
    ]
    if invalid_columns:
        raise TypeError(
            f"{name} must contain numeric non-boolean dtypes only; "
            f"invalid columns: {invalid_columns}"
        )

    panel = data.astype(float)
    values = panel.to_numpy()
    if np.isinf(values).any():
        raise ValueError(f"{name} must contain finite numeric values or NaN")

    return panel


def delay(data: pd.DataFrame, periods: int = 1) -> pd.DataFrame:
    _validate_non_negative_integer(periods, "periods")
    panel = validate_panel_data(data)
    return panel.shift(periods)


def ts_delay(data: pd.DataFrame, periods: int = 1) -> pd.DataFrame:
    return delay(data, periods=periods)


def delta(data: pd.DataFrame, periods: int = 1) -> pd.DataFrame:
    _validate_positive_integer(periods, "periods")
    panel = validate_panel_data(data)
    return panel - panel.shift(periods)


def ts_delta(data: pd.DataFrame, periods: int = 1) -> pd.DataFrame:
    return delta(data, periods=periods)


def rolling_mean(data: pd.DataFrame, window: int) -> pd.DataFrame:
    _validate_positive_integer(window, "window")
    panel = validate_panel_data(data)
    return panel.rolling(window=window, min_periods=window).mean()


def ts_mean(data: pd.DataFrame, window: int) -> pd.DataFrame:
    return rolling_mean(data, window)


def ts_sum(data: pd.DataFrame, window: int) -> pd.DataFrame:
    _validate_positive_integer(window, "window")
    panel = validate_panel_data(data)
    return panel.rolling(window=window, min_periods=window).sum()


def rolling_std(data: pd.DataFrame, window: int, *, ddof: int = 0) -> pd.DataFrame:
    _validate_positive_integer(window, "window")
    _validate_non_negative_integer(ddof, "ddof")
    panel = validate_panel_data(data)
    return panel.rolling(window=window, min_periods=window).std(ddof=ddof)


def ts_std(data: pd.DataFrame, window: int, ddof: int = 0) -> pd.DataFrame:
    return rolling_std(data, window, ddof=ddof)


def rolling_min(data: pd.DataFrame, window: int) -> pd.DataFrame:
    _validate_positive_integer(window, "window")
    panel = validate_panel_data(data)
    return panel.rolling(window=window, min_periods=window).min()


def ts_min(data: pd.DataFrame, window: int) -> pd.DataFrame:
    return rolling_min(data, window)


def rolling_max(data: pd.DataFrame, window: int) -> pd.DataFrame:
    _validate_positive_integer(window, "window")
    panel = validate_panel_data(data)
    return panel.rolling(window=window, min_periods=window).max()


def ts_max(data: pd.DataFrame, window: int) -> pd.DataFrame:
    return rolling_max(data, window)


def ts_argmax(data: pd.DataFrame, window: int) -> pd.DataFrame:
    """Return the 1-based index of the trailing-window maximum.

    Index ``1`` is the oldest observation in the window and ``window`` is the
    current row. Ties keep the oldest maximum. Missing values inside the
    required window produce ``NaN``.
    """

    return _ts_arg_extremum(data, window, pick_max=True)


def ts_argmin(data: pd.DataFrame, window: int) -> pd.DataFrame:
    """Return the 1-based index of the trailing-window minimum.

    Index ``1`` is the oldest observation in the window and ``window`` is the
    current row. Ties keep the oldest minimum. Missing values inside the
    required window produce ``NaN``.
    """

    return _ts_arg_extremum(data, window, pick_max=False)


def rolling_corr(left: pd.DataFrame, right: pd.DataFrame, window: int) -> pd.DataFrame:
    _validate_minimum_integer(window, "window", minimum=2)
    left_panel, right_panel = _validate_matching_panel_data(left, right)
    result = left_panel.rolling(window=window, min_periods=window).corr(right_panel)
    return result.replace([np.inf, -np.inf], np.nan)


def ts_corr(x: pd.DataFrame, y: pd.DataFrame, window: int) -> pd.DataFrame:
    return rolling_corr(x, y, window)


def rolling_cov(
    left: pd.DataFrame,
    right: pd.DataFrame,
    window: int,
    *,
    ddof: int = 0,
) -> pd.DataFrame:
    _validate_minimum_integer(window, "window", minimum=2)
    _validate_non_negative_integer(ddof, "ddof")
    left_panel, right_panel = _validate_matching_panel_data(left, right)
    return left_panel.rolling(window=window, min_periods=window).cov(right_panel, ddof=ddof)


def ts_cov(x: pd.DataFrame, y: pd.DataFrame, window: int) -> pd.DataFrame:
    return rolling_cov(x, y, window)


def cross_sectional_rank(
    data: pd.DataFrame,
    *,
    method: str = "average",
    ascending: bool = True,
) -> pd.DataFrame:
    panel = validate_panel_data(data)
    return panel.rank(axis=1, method=method, ascending=ascending, pct=True)


def cs_rank(
    data: pd.DataFrame,
    *,
    method: str = "average",
    ascending: bool = True,
) -> pd.DataFrame:
    return cross_sectional_rank(data, method=method, ascending=ascending)


def decay_linear(data: pd.DataFrame, window: int) -> pd.DataFrame:
    _validate_positive_integer(window, "window")
    panel = validate_panel_data(data)
    weights = np.arange(1, window + 1, dtype=float)
    weight_sum = float(weights.sum())

    def _weighted(values: np.ndarray) -> float:
        if values.size != window or not np.isfinite(values).all():
            return np.nan
        return float(np.dot(values, weights) / weight_sum)

    return panel.rolling(window=window, min_periods=window).apply(
        _weighted,
        raw=True,
    )


def cross_sectional_zscore(data: pd.DataFrame, *, ddof: int = 0) -> pd.DataFrame:
    _validate_non_negative_integer(ddof, "ddof")
    panel = validate_panel_data(data)
    mean = panel.mean(axis=1, skipna=True)
    std = panel.std(axis=1, skipna=True, ddof=ddof).replace(0.0, np.nan)
    return panel.sub(mean, axis=0).div(std, axis=0)


def winsorize_cross_sectional(
    data: pd.DataFrame,
    *,
    lower_quantile: float = 0.01,
    upper_quantile: float = 0.99,
) -> pd.DataFrame:
    _validate_quantiles(lower_quantile, upper_quantile)
    panel = validate_panel_data(data)
    lower = panel.quantile(lower_quantile, axis=1)
    upper = panel.quantile(upper_quantile, axis=1)
    return panel.clip(lower=lower, upper=upper, axis=0)


def ts_rank(
    data: pd.DataFrame,
    window: int,
    *,
    method: str = "average",
    ascending: bool = True,
) -> pd.DataFrame:
    _validate_positive_integer(window, "window")
    panel = validate_panel_data(data)

    # pandas implements these tie rules in its native rolling kernel.
    if method in ("average", "min", "max"):
        return panel.rolling(window=window, min_periods=window).rank(
            method=method, ascending=ascending, pct=True
        )

    def rank_current(window_values: pd.Series) -> float:
        ranks = window_values.rank(method=method, ascending=ascending, pct=True)
        return float(ranks.iloc[-1])

    return panel.rolling(window=window, min_periods=window).apply(rank_current, raw=False)


def signed_power(data: pd.DataFrame, a: float) -> pd.DataFrame:
    if a <= 0:
        raise ValueError("a must be positive")

    panel = validate_panel_data(data)
    return np.sign(panel) * panel.abs().pow(a)


def scale(data: pd.DataFrame, a: float = 1.0, *, target_abs_sum: float | None = None) -> pd.DataFrame:
    scale_target = a if target_abs_sum is None else target_abs_sum
    if scale_target <= 0:
        raise ValueError("a must be positive")

    panel = validate_panel_data(data)
    abs_sum = panel.abs().sum(axis=1, skipna=True).replace(0.0, np.nan)
    return panel.div(abs_sum, axis=0) * scale_target


def safe_divide(numerator: pd.DataFrame, denominator: pd.DataFrame) -> pd.DataFrame:
    numerator_panel, denominator_panel = _validate_matching_panel_data(numerator, denominator)
    denominator_panel = denominator_panel.mask(denominator_panel == 0.0)

    with np.errstate(divide="ignore", invalid="ignore"):
        result = numerator_panel / denominator_panel

    return result.replace([np.inf, -np.inf], np.nan)


def _ts_arg_extremum(
    data: pd.DataFrame,
    window: int,
    *,
    pick_max: bool,
) -> pd.DataFrame:
    _validate_positive_integer(window, "window")
    panel = validate_panel_data(data)

    def _index(values: np.ndarray) -> float:
        if values.size != window or not np.isfinite(values).all():
            return np.nan
        location = int(np.argmax(values) if pick_max else np.argmin(values))
        return float(location + 1)

    return panel.rolling(window=window, min_periods=window).apply(_index, raw=True)


def _validate_matching_panel_data(
    left: pd.DataFrame,
    right: pd.DataFrame,
    *,
    left_name: str = "left",
    right_name: str = "right",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    left_panel = validate_panel_data(left, name=left_name)
    right_panel = validate_panel_data(right, name=right_name)

    if not left_panel.index.equals(right_panel.index):
        raise ValueError(f"{left_name} and {right_name} must have identical indexes")

    if not left_panel.columns.equals(right_panel.columns):
        raise ValueError(f"{left_name} and {right_name} must have identical columns")

    return left_panel, right_panel


def _validate_positive_integer(value: int, name: str) -> None:
    _validate_minimum_integer(value, name, minimum=1)


def _validate_non_negative_integer(value: int, name: str) -> None:
    _validate_minimum_integer(value, name, minimum=0)


def _validate_minimum_integer(value: int, name: str, *, minimum: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an integer")

    if value < minimum:
        raise ValueError(f"{name} must be at least {minimum}")


def _validate_quantiles(lower_quantile: float, upper_quantile: float) -> None:
    if not 0.0 <= lower_quantile < upper_quantile <= 1.0:
        raise ValueError("quantiles must satisfy 0 <= lower_quantile < upper_quantile <= 1")


__all__ = [
    "cross_sectional_rank",
    "cross_sectional_zscore",
    "cs_rank",
    "decay_linear",
    "delay",
    "delta",
    "rolling_corr",
    "rolling_cov",
    "rolling_max",
    "rolling_mean",
    "rolling_min",
    "rolling_std",
    "safe_divide",
    "scale",
    "signed_power",
    "ts_argmax",
    "ts_argmin",
    "ts_corr",
    "ts_cov",
    "ts_delay",
    "ts_delta",
    "ts_max",
    "ts_mean",
    "ts_min",
    "ts_rank",
    "ts_std",
    "ts_sum",
    "validate_panel_data",
    "winsorize_cross_sectional",
]
