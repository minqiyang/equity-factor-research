"""T-SEG-7 in two halves: the runner on the clean segments and with every post-side value replaced.

Each half computes both runs on one machine with every second book trial, and compares the labels, every IC trial,
the equal-weight benchmark, and its own book trials. The two halves together compare every book trial.
"""

from __future__ import annotations

import json
from typing import Any


import m4_8_segment_support as sup
from slow_module_support import in_child
from test_m4_8_runner_v3 import _run


def _pre_parts(run: dict) -> dict:
    parts = {"labels": run["sidecar"]["labels"]["pre"]}
    for trial in run["trials"]:
        key = f"{trial['factor_id']}|{trial['hypothesis']}|{trial['book']}|{trial['cost_case']}"
        if trial["hypothesis"] == "rank_ic_mean" and "segment_id_by_month" in trial:  # pooled status spans both
            pre_months = {d for d, s in trial["segment_id_by_month"].items() if s == "pre"}
            parts[key] = ({d: v for d, v in trial["finite_pair_count_by_month"].items() if d in pre_months},
                          trial["descriptive"]["per_segment"]["pre"],
                          {d: v for d, v in trial["coverage_loss"]["by_month"].items() if d in pre_months})
        elif trial["status"] == "evaluated":
            parts[key] = trial["segments"]["pre"]
        else:
            parts[key] = trial["status"]
    parts["ew"] = run["sidecar"]["benchmarks"]["equal_weight_pit"]["segments"]["pre"]
    return parts


def _compared(run: dict) -> dict[str, Any]:
    kept = {(t["factor_id"], t["book"], t["cost_case"]) for t in run["trials"]
            if t["hypothesis"] == "book_return" and t["status"] == "evaluated"}
    trials = [(t["factor_id"], t["book"], t["cost_case"]) for t in run["trials"] if t["hypothesis"] == "book_return"]
    return {"pre": json.dumps(_pre_parts(run), sort_keys=True), "kept": kept, "trials": trials,
            "post": run["sidecar"]["benchmarks"]["equal_weight_pit"]["segments"]["post"]}


def check_poisoned_post_side(tmp_path_factory: Any, half: int) -> None:
    """Every post-side value replaced by another valid path leaves the pre segment byte-identical."""
    paths, other = sup.vendor_paths(), sup.vendor_paths(seed=99)
    post = slice(sup.ROW_END, None)
    for field in paths:
        paths[field].iloc[post] = other[field].iloc[post].to_numpy()
    folders = tmp_path_factory.mktemp("v3_poisoned"), tmp_path_factory.mktemp("v3_clean")
    poisoned = in_child(lambda: _compared(_run(folders[0], paths, half)))
    clean = _compared(_run(folders[1], None, half))
    dirty = poisoned()
    assert clean["pre"] == dirty["pre"]
    assert clean["post"] != dirty["post"]  # the poison reached the post segment
    assert len(clean["trials"]) == 6 * 3 * 2 + 63 * 2
    assert clean["kept"] == dirty["kept"] == {t for k, t in enumerate(clean["trials"]) if k // 2 % 2 == half}
