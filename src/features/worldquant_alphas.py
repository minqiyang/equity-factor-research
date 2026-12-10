from __future__ import annotations

import numpy as np
import pandas as pd

from features.operators import delta, rolling_max, rolling_min, validate_panel_data


def alpha_009(close: pd.DataFrame, window: int = 5) -> pd.DataFrame:
    _validate_window(window)
    close_panel = validate_panel_data(close, name="close")

    delta_close = delta(close_panel, periods=1)
    trailing_min = rolling_min(delta_close, window)
    trailing_max = rolling_max(delta_close, window)

    trend_continuation = trailing_min.gt(0.0) | trailing_max.lt(0.0)
    alpha = delta_close.where(trend_continuation, -delta_close)

    valid_inputs = delta_close.notna() & trailing_min.notna() & trailing_max.notna()
    return alpha.where(valid_inputs)


def alpha_012(close: pd.DataFrame, volume: pd.DataFrame) -> pd.DataFrame:
    close_panel, volume_panel = _validate_close_volume_panels(close, volume)
    close_delta = delta(close_panel, periods=1)
    volume_delta = delta(volume_panel, periods=1)

    return np.sign(volume_delta) * (-1.0 * close_delta)


def _validate_window(window: int) -> None:
    if isinstance(window, bool) or not isinstance(window, int):
        raise TypeError("window must be an integer")

    if window < 1:
        raise ValueError("window must be at least 1")


def _validate_close_volume_panels(
    close: pd.DataFrame,
    volume: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    close_panel = validate_panel_data(close, name="close")
    volume_panel = validate_panel_data(volume, name="volume")

    if not close_panel.index.equals(volume_panel.index):
        raise ValueError("close and volume must have identical indexes")

    if not close_panel.columns.equals(volume_panel.columns):
        raise ValueError("close and volume must have identical columns")

    if (volume_panel < 0.0).any().any():
        raise ValueError("volume must contain non-negative values when present")

    return close_panel, volume_panel


__all__ = ["alpha_009", "alpha_012"]
