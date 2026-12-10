from __future__ import annotations

from collections.abc import Mapping, Sequence

import numpy as np
import pandas as pd

from features.operators import validate_panel_data


def cross_sectional_demean(factor: pd.DataFrame) -> pd.DataFrame:
    panel = validate_panel_data(factor, name="factor")
    row_mean = panel.mean(axis=1)
    return panel.sub(row_mean, axis=0)


def cross_sectional_neutralize(
    factor: pd.DataFrame,
    risk_factors: pd.DataFrame | Sequence[pd.DataFrame] | Mapping[str, pd.DataFrame],
    *,
    add_intercept: bool = True,
    min_assets: int = 2,
) -> pd.DataFrame:
    if isinstance(min_assets, bool) or not isinstance(min_assets, int) or min_assets < 2:
        raise ValueError("min_assets must be an integer of at least 2")

    target_panel = validate_panel_data(factor, name="factor")

    rf_list: list[pd.DataFrame] = []
    if isinstance(risk_factors, pd.DataFrame):
        rf_list = [risk_factors]
    elif isinstance(risk_factors, Mapping):
        rf_list = list(risk_factors.values())
    elif isinstance(risk_factors, Sequence):
        rf_list = list(risk_factors)
    else:
        raise TypeError("risk_factors must be a DataFrame, sequence of DataFrames, or mapping")

    if not rf_list:
        raise ValueError("risk_factors must not be empty")

    validated_rfs: list[pd.DataFrame] = []
    for i, rf in enumerate(rf_list):
        rf_panel = validate_panel_data(rf, name=f"risk_factors[{i}]")
        if not rf_panel.index.equals(target_panel.index):
            raise ValueError(f"risk_factors[{i}] index must match factor index exactly")
        if not rf_panel.columns.equals(target_panel.columns):
            raise ValueError(f"risk_factors[{i}] columns must match factor columns exactly")
        validated_rfs.append(rf_panel)

    num_rf = len(validated_rfs)
    min_required = num_rf + (1 if add_intercept else 0)
    effective_min = max(min_assets, min_required)

    residual_panel = pd.DataFrame(
        np.nan,
        index=target_panel.index,
        columns=target_panel.columns,
        dtype=float,
    )

    y_values = target_panel.to_numpy(dtype=float)
    rf_values = [rf.to_numpy(dtype=float) for rf in validated_rfs]
    n_rows, n_cols = y_values.shape

    for row_idx in range(n_rows):
        y_row = y_values[row_idx]
        rf_rows = [rf[row_idx] for rf in rf_values]

        valid = np.isfinite(y_row)
        for rf_row in rf_rows:
            valid &= np.isfinite(rf_row)

        valid_count = int(np.sum(valid))
        if valid_count < effective_min:
            continue

        y_valid = y_row[valid]
        x_cols = [rf_row[valid] for rf_row in rf_rows]

        if add_intercept:
            ones = np.ones(valid_count, dtype=float)
            x_mat = np.column_stack([ones, *x_cols])
        else:
            x_mat = np.column_stack(x_cols)

        try:
            beta, residuals, rank, s = np.linalg.lstsq(x_mat, y_valid, rcond=None)
            predicted = np.dot(x_mat, beta)
            residual = y_valid - predicted
            residual_panel.iloc[row_idx, valid] = residual
        except np.linalg.LinAlgError:
            continue

    return residual_panel


def cross_sectional_group_neutralize(
    factor: pd.DataFrame,
    groups: pd.DataFrame | pd.Series | Mapping[str, object],
) -> pd.DataFrame:
    panel = validate_panel_data(factor, name="factor")
    output = pd.DataFrame(np.nan, index=panel.index, columns=panel.columns, dtype=float)

    if isinstance(groups, (Mapping, pd.Series)):
        group_series = pd.Series(groups)
        unique_groups = group_series.dropna().unique()

        for group_id in unique_groups:
            group_assets = group_series[group_series == group_id].index
            common_assets = panel.columns.intersection(group_assets)
            if len(common_assets) > 0:
                sub_panel = panel[common_assets]
                sub_mean = sub_panel.mean(axis=1)
                output[common_assets] = sub_panel.sub(sub_mean, axis=0)

    elif isinstance(groups, pd.DataFrame):
        if not groups.index.equals(panel.index) or not groups.columns.equals(panel.columns):
            raise ValueError("dynamic groups DataFrame must have identical index and columns to factor")

        for date in panel.index:
            y_row = panel.loc[date]
            g_row = groups.loc[date]
            valid = y_row.notna() & g_row.notna()

            if not valid.any():
                continue

            y_valid = y_row[valid]
            g_valid = g_row[valid]

            for group_id in g_valid.unique():
                g_mask = g_valid == group_id
                group_assets = g_valid.index[g_mask]
                vals = y_valid[group_assets]
                m = float(vals.mean())
                output.loc[date, group_assets] = vals - m
    else:
        raise TypeError("groups must be a Series, Mapping, or DataFrame")

    return output


__all__ = [
    "cross_sectional_demean",
    "cross_sectional_group_neutralize",
    "cross_sectional_neutralize",
]
