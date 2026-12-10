from __future__ import annotations

import numpy as np
import pandas as pd

from features.operators import cross_sectional_zscore, validate_panel_data


def factor_product_interaction(
    factor_a: pd.DataFrame,
    factor_b: pd.DataFrame,
    *,
    standardize_inputs: bool = True,
    standardize_output: bool = True,
) -> pd.DataFrame:
    panel_a = validate_panel_data(factor_a, name="factor_a")
    panel_b = validate_panel_data(factor_b, name="factor_b")

    if not panel_a.index.equals(panel_b.index):
        raise ValueError("factor_a and factor_b must have identical date indexes")
    if not panel_a.columns.equals(panel_b.columns):
        raise ValueError("factor_a and factor_b must have identical asset columns")

    za = cross_sectional_zscore(panel_a) if standardize_inputs else panel_a
    zb = cross_sectional_zscore(panel_b) if standardize_inputs else panel_b

    product = za * zb
    if standardize_output:
        return cross_sectional_zscore(product)
    return product


def conditional_factor_rank(
    conditioning_factor: pd.DataFrame,
    target_factor: pd.DataFrame,
    *,
    n_bins: int = 5,
) -> pd.DataFrame:
    if not isinstance(n_bins, int) or n_bins < 2:
        raise ValueError("n_bins must be an integer >= 2")

    cond = validate_panel_data(conditioning_factor, name="conditioning_factor")
    target = validate_panel_data(target_factor, name="target_factor")

    if not cond.index.equals(target.index):
        raise ValueError("conditioning_factor and target_factor must have identical date indexes")
    if not cond.columns.equals(target.columns):
        raise ValueError("conditioning_factor and target_factor must have identical asset columns")

    result = pd.DataFrame(np.nan, index=cond.index, columns=cond.columns, dtype=float)

    for date in cond.index:
        c_row = cond.loc[date]
        t_row = target.loc[date]

        valid_mask = c_row.notna() & t_row.notna()
        n_valid = int(valid_mask.sum())
        if n_valid < n_bins:
            continue

        c_valid = c_row[valid_mask]
        t_valid = t_row[valid_mask]

        c_ranks = c_valid.rank(method="first", ascending=True)
        bins = pd.cut(c_ranks, bins=n_bins, labels=False)

        cond_ranks = pd.Series(np.nan, index=c_valid.index, dtype=float)
        for b in range(n_bins):
            in_bin = bins == b
            bin_size = int(in_bin.sum())
            if bin_size == 0:
                continue
            if bin_size == 1:
                cond_ranks[in_bin] = 0.5
            else:
                t_in_bin = t_valid[in_bin]
                bin_rank = t_in_bin.rank(method="average", ascending=True)
                cond_ranks[in_bin] = (bin_rank - 1.0) / (bin_size - 1.0)

        result.loc[date, valid_mask] = cond_ranks

    return result


def factor_quadrant_interaction(
    factor_a: pd.DataFrame,
    factor_b: pd.DataFrame,
    *,
    threshold_a: float = 0.0,
    threshold_b: float = 0.0,
) -> pd.DataFrame:
    panel_a = validate_panel_data(factor_a, name="factor_a")
    panel_b = validate_panel_data(factor_b, name="factor_b")

    if not panel_a.index.equals(panel_b.index):
        raise ValueError("factor_a and factor_b must have identical date indexes")
    if not panel_a.columns.equals(panel_b.columns):
        raise ValueError("factor_a and factor_b must have identical asset columns")

    valid_mask = panel_a.notna() & panel_b.notna()

    a_high = panel_a >= threshold_a
    b_high = panel_b >= threshold_b

    quadrant = pd.DataFrame(np.nan, index=panel_a.index, columns=panel_a.columns, dtype=float)

    quadrant[valid_mask & a_high & b_high] = 1.0
    quadrant[valid_mask & (~a_high) & (~b_high)] = -1.0
    quadrant[valid_mask & a_high & (~b_high)] = 0.5
    quadrant[valid_mask & (~a_high) & b_high] = -0.5

    return quadrant


__all__ = [
    "conditional_factor_rank",
    "factor_product_interaction",
    "factor_quadrant_interaction",
]
