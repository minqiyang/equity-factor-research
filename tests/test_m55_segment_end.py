"""The confirm and check segments of the Milestone 5.5 driver read no value after their end row (card m55-confirm).

The world is the long world of ``test_m55_confirm``. No test reads the WRDS folder or opens a network connection.
"""

from __future__ import annotations

import pandas as pd
import pytest

import research.m55_driver as d
from test_m55_confirm import LONG_CAL, long_world_frames, make_quotes, quote_rows
from test_m55_driver import make_data, perturb_after


pytestmark = [pytest.mark.slow, pytest.mark.usefixtures("reused_engine_inputs")]


@pytest.mark.parametrize("name", ["confirm", "check_pre_seal"])
def test_values_after_a_segment_end_change_nothing_in_the_segment(name, monkeypatch) -> None:
    """R1 at the segment end: every value after the end row changes, the quotes too; the composite's series, the
    declarations, and the reports of the segment do not. The Family A panel is checked alone (no engine call)."""
    long_frames, real = long_world_frames(LONG_CAL), d.signal_sets
    monkeypatch.setattr(d, "signal_sets", lambda *args: {d.COMPOSITE: real(*args)[d.COMPOSITE]})
    plan = d.segment_plan(LONG_CAL)[name]
    trial = d.load_trial()[0]
    publication = next(o for o in trial["open_items"] if o["id"] == "OI-08")["publication_years"]
    found, family = [], []
    for frames in (long_frames, perturb_after(long_frames, plan["end"])):
        data = make_data(frames)
        table = d.quote_table(make_quotes(quote_rows(frames["crsp_dsf_v2"])), data)
        part = d.run_segment(data, table, plan, ["S7"], d.exit_map(data), publication, d.unseen_cells(data))
        found.append(part)
        family.append(d.family_a_panel(data, d.segment_frames(data, "primary", plan), plan["end"]))
    assert d.clean(found[0]["result"]) == d.clean(found[1]["result"])
    assert found[0]["declared"] == found[1]["declared"]
    for run in d.RUNS:
        for case in d.CASES:
            for book in ("tilt", "cw"):
                pd.testing.assert_series_equal(found[0]["series"][d.COMPOSITE][run][case][book],
                                               found[1]["series"][d.COMPOSITE][run][case][book])
    for factor in family[0]:
        pd.testing.assert_frame_equal(family[0][factor], family[1][factor])
