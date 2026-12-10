from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

import research.m55_driver as d
from research import m55_index_tilt as tilt
from research.m4_7_sp500_pit_rerun import RunnerStop
from test_m55_driver import CAL, OPEN, Member, make_data, month_end, row, small_members, world_frames


pytestmark = pytest.mark.xdist_group("m55_exit_gap")

SEGMENT = {"anchor": month_end(CAL, "1984-12"), "end": month_end(CAL, "1989-12")}
START = row(CAL, "1970-03-01")
EXITS = {"rebalance": (900031, month_end(CAL, "1986-06")), "mid_month": (900032, row(CAL, "1987-03-15")),
         "end_row": (900033, SEGMENT["end"]), "back_and_rejoin": (900034, row(CAL, "1985-05-15")),
         "back_and_delist": (900035, row(CAL, "1985-09-15"))}
BACK = {"back_and_rejoin": row(CAL, "1986-02-01"), "back_and_delist": row(CAL, "1986-04-01")}
REJOIN = row(CAL, "1987-01-02")
DELIST = row(CAL, "1988-03-15")
STAYS, STOPS = 900036, 900037
STOPS_FROM = row(CAL, "1988-06-15")
UNCOVERED = {"no_index_exit": None, "halt_before_exit": row(CAL, "1988-07-01")}


def before(date: pd.Timestamp) -> pd.Timestamp:
    return CAL[CAL.get_loc(date) - 1]


def set_gap(frames: dict, permno: int, first: pd.Timestamp, last: pd.Timestamp = CAL[-1]) -> None:
    dsf = frames["crsp_dsf_v2"]
    dsf.loc[(dsf["permno"] == permno) & dsf["dlycaldt"].between(first, last), ["dlyprc", "dlyret"]] = np.nan


def set_spell_end(frames: dict, permno: int, end: pd.Timestamp) -> None:
    spells = frames["crsp_dsp500list_v2"]
    spells.loc[spells["permno"] == permno, "mbrenddt"] = end


def add_spell(frames: dict, permno: int, start: pd.Timestamp) -> None:
    frames["crsp_dsp500list_v2"] = pd.concat([frames["crsp_dsp500list_v2"], pd.DataFrame(
        {"permno": [permno], "indno": [1000502], "mbrstartdt": [start], "mbrenddt": [OPEN]})], ignore_index=True)


def exit_world(stops: str | None = None) -> dict[str, pd.DataFrame]:
    members = small_members(CAL) + [
        Member(EXITS["rebalance"][0], 0.02, spell=(START, EXITS["rebalance"][1])),
        Member(EXITS["mid_month"][0], 0.04, spell=(START, EXITS["mid_month"][1])),
        Member(EXITS["end_row"][0], 0.06, spell=(START, EXITS["end_row"][1])),
        Member(EXITS["back_and_rejoin"][0], 0.01, spell=(START, EXITS["back_and_rejoin"][1])),
        Member(EXITS["back_and_delist"][0], 0.03, spell=(START, OPEN), last=DELIST, delist=("MER", "UNAV", "CASH"),
               y_return=0.10),
        Member(STAYS, 0.05, spell=(START, OPEN))]
    if stops:
        members.append(Member(STOPS, 0.02, spell=(START, UNCOVERED[stops] or OPEN)))
    frames = world_frames(members, CAL)
    for name, (permno, exit_row) in EXITS.items():
        set_gap(frames, permno, exit_row, before(BACK[name]) if name in BACK else CAL[-1])
    set_spell_end(frames, EXITS["back_and_delist"][0], EXITS["back_and_delist"][1])
    add_spell(frames, EXITS["back_and_rejoin"][0], REJOIN)
    if stops:
        set_gap(frames, STOPS, STOPS_FROM)
    return frames


def random_signals(frames: dict) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(5)
    prices = frames["prices"]
    return {s: pd.DataFrame(rng.standard_normal(prices.shape), index=prices.index, columns=prices.columns)
            for s in tilt.SIGNAL_IDS}


def run_world(world: dict[str, pd.DataFrame], run: str) -> dict:
    frames = d.segment_frames(make_data(world), run, SEGMENT)
    inputs = d.inputs_for(frames, random_signals(frames), SEGMENT["anchor"], SEGMENT["end"])
    built = tilt.build_targets(inputs)
    rows = frames["prices"].index
    events = tilt.terminal_events(built["disappearances"], rows, run)
    costs = tilt.dated_cost_frame(rows, tilt.COST_SCHEDULE, 1.0)
    books = {book: tilt.run_book(inputs, target, events, costs) for book, target in built["targets"].items()}
    return {"frames": frames, "built": built, "books": books}


@pytest.fixture(scope="module")
def world() -> dict[str, pd.DataFrame]:
    return exit_world()


@pytest.fixture(scope="module")
def runs(world) -> dict[str, dict]:
    return {run: run_world(world, run) for run in d.RUNS}


@pytest.mark.parametrize("run", d.RUNS)
def test_exit_events_on_a_rebalance_row_and_on_the_end_row_settle_in_both_books(world, runs, run) -> None:
    out = runs[run]
    frames, built, books = out["frames"], out["built"], out["books"]
    names = {str(p): exit_row for p, exit_row in EXITS.values()}
    assert dict(zip(frames["exit_gap_events"]["permanent_id"], frames["exit_gap_events"]["effective_date"])) == names
    assert list(frames["exit_gap_d6_left_out"]["permanent_id"]) == [str(EXITS["back_and_delist"][0])]
    assert not frames["disappearances"]["permanent_id"].duplicated().any()
    table = built["rebalances"]
    for name in ("rebalance", "end_row"):
        permno, exit_row = EXITS[name]
        assert table.at[exit_row, "unknown_event_excluded"] == 1 and table.at[exit_row, "unknown_event_cw_share"] > 0
        for book in tilt.BOOKS:
            target = built["targets"][book].loc[exit_row]
            assert np.isnan(target[str(permno)]) and abs(target.sum() - 1.0) < 1e-12
    value = 0.0 if run == "last_close" else -1.0
    weights = {}
    for book, result in books.items():
        log = {e["permanent_id"]: e for e in result.terminal_event_log}
        for name, exit_row in names.items():
            event = log[name]
            assert (event["effective_date"], event["known_at"], event["reference_date"]) == (
                exit_row.isoformat(), exit_row.isoformat(), before(exit_row).isoformat())
            assert event["terminal_return"] == value and event["incoming_weight"] > 0.0
            assert result.holdings.loc[exit_row:, name].eq(0.0).all()
        summary = tilt.book_summary(result, built["targets"][book])
        held = d.r4_counts(summary, frames["disappearances"], SEGMENT["end"], run)
        unknown = set(frames["disappearances"].query("cause == 'unknown'")["permanent_id"])
        assert held["by_cause"]["unknown"]["held"] == sum(
            log[name]["incoming_weight"] > 0.0 for name in unknown if name in log) >= len(names)
        weights[book] = summary["weights"]
    exits = d.exit_map(make_data(world))
    report = d.exit_gap_report(frames, weights["cw"], exits, SEGMENT["end"])
    assert report == {"events": 5, "events_by_exit_class": {**dict.fromkeys(d.EXIT_CLASSES, 0), "current": 1,
                                                            "left_index": 3, "cash_merger": 1},
                      "held": 5, "held_by_exit_class": report["events_by_exit_class"],
                      "held_cw_weight_sum": report["held_cw_weight_sum"], "priced_again": 2, "held_priced_again": 2,
                      "eligible_again": 1, "d6_left_out": 1}
    assert report["held_cw_weight_sum"] == pytest.approx(sum(
        d.held_weight(weights["cw"], exit_row, name, inclusive=False) for name, exit_row in names.items()))


@pytest.mark.parametrize("run", d.RUNS)
def test_a_settled_column_that_trades_and_rejoins_later_is_never_held_again(world, runs, run) -> None:
    out = runs[run]
    frames, built, books = out["frames"], out["built"], out["books"]
    name = str(EXITS["back_and_rejoin"][0])
    for key in BACK:
        permno = str(EXITS[key][0])
        assert frames["path_break"].at[BACK[key], permno] and np.isfinite(frames["prices"].at[BACK[key], permno])
    table = built["rebalances"]
    again = table.index[[before(r) >= REJOIN for r in table.index]]
    assert len(again) > 30 and (table.loc[again, "settled_excluded"] >= 1).all()
    assert (table.loc[table.index.difference(again), "settled_excluded"] == 0).all()
    for book in tilt.BOOKS:
        assert built["targets"][book].loc[again, name].isna().all()
        for key in BACK:
            assert books[book].holdings.loc[EXITS[key][1]:, str(EXITS[key][0])].eq(0.0).all()
    weights = {book: tilt.book_summary(books[book], built["targets"][book])["weights"] for book in tilt.BOOKS}
    months = pd.period_range("1985-01", "1989-12", freq="M")
    assert d.path_break_positions(frames, weights, d.exit_map(make_data(world)), months, SEGMENT["end"]) == []


def perturb(world: dict[str, pd.DataFrame], case: str) -> dict[str, pd.DataFrame]:
    out = {k: v.copy() for k, v in world.items()}
    dsf = out["crsp_dsf_v2"]
    if case == "event_row":
        permno = EXITS["rebalance"][0]
        mine = (dsf["permno"] == permno) & (dsf["dlycaldt"] > EXITS["rebalance"][1])
        dsf.loc[mine, "dlyprc"] = 30.0
        dsf.loc[mine, "dlyret"] = 0.001
        last = row(CAL, "1988-06-15")
        dsf.drop(dsf.index[mine & (dsf["dlycaldt"] > last)], inplace=True)
        dsf.loc[mine & (dsf["dlycaldt"] == last), ["dlydelflg", "dlyret"]] = ["Y", 0.05]
        out["crsp_stkdelists"] = pd.concat([out["crsp_stkdelists"], pd.DataFrame(
            {"permno": [permno], "delactiontype": ["MER"], "delreasontype": ["UNAV"], "delpaymenttype": ["CASH"]})],
            ignore_index=True)
        add_spell(out, permno, REJOIN)
        set_spell_end(out, STAYS, row(CAL, "1987-09-15"))
        set_gap(out, STAYS, row(CAL, "1987-09-15"))
    elif case == "row_before_event":
        mine = (dsf["permno"] == EXITS["rebalance"][0]) & (dsf["dlycaldt"] >= EXITS["rebalance"][1])
        dsf.loc[mine, ["dlyprc", "dlyret"]] = [30.0, 0.001]
    else:
        set_gap(out, EXITS["back_and_rejoin"][0], EXITS["back_and_rejoin"][1])
        spells = out["crsp_dsp500list_v2"]
        out["crsp_dsp500list_v2"] = spells[~((spells["permno"] == EXITS["back_and_rejoin"][0])
                                             & (spells["mbrstartdt"] == REJOIN))].reset_index(drop=True)
        delists = out["crsp_stkdelists"]
        out["crsp_stkdelists"] = delists[delists["permno"] != EXITS["back_and_delist"][0]].reset_index(drop=True)
    return out


R1_CASES = {"event_row": EXITS["rebalance"][1], "row_before_event": before(EXITS["rebalance"][1]),
            "returning_gap": EXITS["back_and_rejoin"][1]}


@pytest.mark.parametrize("run", d.RUNS)
@pytest.mark.parametrize("case", list(R1_CASES))
def test_rows_after_t_change_no_event_trade_holding_or_return_by_t(world, runs, case, run) -> None:
    t = R1_CASES[case]
    base, other = runs[run], run_world(perturb(world, case), run)
    for key in ("disappearances", "exit_gap_events"):
        known = [table[table["known_at"] <= t].sort_values("permanent_id").reset_index(drop=True)
                 for table in (base["frames"][key], other["frames"][key])]
        pd.testing.assert_frame_equal(*known)
    for book in tilt.BOOKS:
        pd.testing.assert_frame_equal(base["built"]["targets"][book].loc[:t], other["built"]["targets"][book].loc[:t])
        first, second = base["books"][book], other["books"][book]
        pd.testing.assert_series_equal(first.returns.loc[:t], second.returns.loc[:t])
        for field in ("holdings", "trade_weights"):
            pd.testing.assert_frame_equal(getattr(first, field).loc[:t], getattr(second, field).loc[:t])
    pd.testing.assert_frame_equal(base["built"]["rebalances"].loc[:t], other["built"]["rebalances"].loc[:t])
    after = slice(CAL[CAL.get_loc(t) + 1], SEGMENT["end"])
    assert not all(base["frames"][key].loc[after].equals(other["frames"][key].loc[after])
                   for key in ("prices", "eligible"))
    assert not all(base["frames"][key].equals(other["frames"][key])
                   for key in ("exit_gap_events", "exit_gap_d6_left_out"))


@pytest.mark.parametrize("run", d.RUNS)
@pytest.mark.parametrize("stops", list(UNCOVERED))
def test_a_held_gap_that_the_rule_does_not_cover_still_refuses_at_the_end_row(stops, run) -> None:
    world = exit_world(stops)
    frames = d.segment_frames(make_data(world), run, SEGMENT)
    assert str(STOPS) not in set(frames["disappearances"]["permanent_id"])
    assert len(frames["exit_gap_events"]) == len(EXITS)
    with pytest.raises(RunnerStop) as caught:
        run_world(world, run)
    assert caught.value.reason == "unresolved_disappearance" and SEGMENT["end"].date().isoformat() in str(
        caught.value)
