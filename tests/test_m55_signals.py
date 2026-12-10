from __future__ import annotations

import math
import statistics
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

import research.m55_signals as sig
from research.m55_index_tilt import rebalance_dates
from research.m4_7_sp500_pit_rerun import RunnerStop


CAL = pd.bdate_range("1995-01-02", "2002-12-31", name="date")
PERMNOS = [101, 102, 103, 104, 105]
EXIT = pd.Timestamp("2001-06-29")
R = pd.Timestamp("2000-07-31")             # hand rebalance; its decision row t = r - 1 is 2000-07-28
T = pd.Timestamp("2000-07-28")
A = pd.Timestamp("2000-06-30")
A12 = pd.Timestamp("1999-06-30")
REBALANCES = rebalance_dates(CAL, pd.Timestamp("1997-12-31"), pd.Timestamp("2002-11-29"))
# Base quarters whose only row lacks an item (gvkey, datadate, items); 1999Q1 is q - 4 at R.
SPARSE = (("G101", "2001-03-31", ("epspxq",)), ("G102", "1999-03-31", ("epspxq",)),
          ("G103", "1999-03-31", ("epspxq", "ajexq")), ("G104", "1999-03-31", ("rdq",)),
          ("G105", "1999-03-31", ("ajexq",)))


def gvkey(p: int) -> str:
    return f"G{p}"


def ticker(p: int) -> str:
    return f"T{p}"


def base_inputs(seed: int = 3) -> sig.SignalInputs:
    rng = np.random.default_rng(seed)
    daily = []
    for k, p in enumerate(PERMNOS):
        ret = rng.normal(0.0004, 0.01, len(CAL))
        shrout = 1000.0 * (1.0 + 0.0002 * np.arange(len(CAL))) if p == 102 else np.full(len(CAL), 1000.0)
        daily.append(pd.DataFrame({"permno": p, "date": CAL, "ret": ret, "prc": (20.0 + 5 * k) * np.cumprod(1 + ret),
                                   "shrout": shrout, "cfacpr": 1.0, "cfacshr": 1.0}))
    daily = pd.concat(daily, ignore_index=True)
    members = pd.DataFrame({"permno": PERMNOS, "start": CAL[0], "end": [CAL[-1]] * 4 + [EXIT]})
    link = pd.DataFrame({"gvkey": [gvkey(p) for p in PERMNOS], "permno": PERMNOS,
                         "linkdt": pd.Timestamp("1990-01-01"), "linkenddt": pd.NaT})
    link["linkenddt"] = link["linkenddt"].astype("datetime64[ns]")
    ibes_link = pd.DataFrame({"ticker": [ticker(p) for p in PERMNOS], "permno": PERMNOS,
                              "sdate": pd.Timestamp("1990-01-01"), "edate": pd.NaT, "score": 0})
    ibes_link["edate"] = ibes_link["edate"].astype("datetime64[ns]")
    index_daily = pd.DataFrame({"date": CAL, "indno": sig.MARKET_INDNO, "ret": rng.normal(0.0004, 0.008, len(CAL))})
    annual, quarterly, ibes = [], [], []
    shares = {"revt": 0.8, "cogs": 0.5, "act": 0.4, "che": 0.1, "lct": 0.3, "dlc": 0.05, "txp": 0.01, "dp": 0.03,
              "seq": 0.4, "ceq": 0.38, "pstk": 0.02, "pstkrv": 0.02, "pstkl": 0.02, "txditc": 0.01, "lt": 0.6}
    for k, p in enumerate(PERMNOS):
        for n, year in enumerate(range(1992, 2002)):
            at = 100.0 * (1 + k) * 1.06 ** n * (1 + 0.02 * rng.standard_normal())
            datadate = pd.Timestamp(f"{year}-12-31")
            row = {"gvkey": gvkey(p), "datadate": datadate, "fyear": year, "known_date": datadate + pd.Timedelta(days=80),
                   "at": at}
            row.update({name: at * f * (1 + 0.05 * rng.standard_normal()) for name, f in shares.items()})
            annual.append(row)
        for datadate in pd.date_range("1992-03-31", "2002-09-30", freq="QE"):
            rdq = datadate + pd.Timedelta(days=25)
            quarterly.append({"gvkey": gvkey(p), "datadate": datadate, "fyearq": datadate.year,
                              "fqtr": datadate.quarter, "known_date": rdq + pd.Timedelta(days=5),
                              "epspxq": 1.0 + 0.1 * rng.standard_normal(), "ajexq": 1.0, "rdq": rdq})
        estimate = 2.0
        for month in pd.date_range("1994-01-01", "2002-12-01", freq="MS"):
            estimate += 0.02 * rng.standard_normal()
            statpers = month + pd.Timedelta(days=14)
            ibes.append({"ticker": ticker(p), "statpers": statpers, "fpedats": pd.Timestamp(f"{statpers.year}-12-31"),
                         "fpi": "1", "meanest": estimate})
    quarterly = pd.DataFrame(quarterly)
    for g, datadate, items in SPARSE:
        quarterly.loc[quarter_mask(quarterly, int(g[1:]), datadate), list(items)] = np.nan
    announcements = quarterly[["gvkey", "datadate", "fyearq", "fqtr", "rdq"]].copy()
    return sig.SignalInputs(daily=daily, members=members, fund_annual=pd.DataFrame(annual), fund_quarterly=quarterly,
                            announcements=announcements, link=link, ibes_link=ibes_link, ibes=pd.DataFrame(ibes),
                            index_daily=index_daily)


@pytest.fixture(scope="module")
def base() -> sig.SignalInputs:
    return base_inputs()


@pytest.fixture(scope="module")
def base_result(base: sig.SignalInputs) -> dict:
    return sig.build_signals(base, REBALANCES)


def at_r(inputs: sig.SignalInputs, permno: int = 101, rebalances: pd.DatetimeIndex | None = None) -> dict:
    result = sig.build_signals(inputs, pd.DatetimeIndex([R]) if rebalances is None else rebalances)
    out = {}
    for s in sig.SIGNAL_IDS:
        value = result["values"][s].loc[R, permno]
        out[s] = result["reasons"][s].loc[R, permno] if np.isnan(value) else float(value)
    return out


def edit(frame: pd.DataFrame, mask: pd.Series, **values) -> pd.DataFrame:
    frame = frame.copy()
    for column, value in values.items():
        frame.loc[mask, column] = value
    return frame


def daily_mask(inputs: sig.SignalInputs, permno: int, date: str | pd.Timestamp) -> pd.Series:
    return (inputs.daily["permno"] == permno) & (inputs.daily["date"] == pd.Timestamp(date))


def ibes_mask(inputs: sig.SignalInputs, p: int, statpers: str) -> pd.Series:
    return (inputs.ibes["ticker"] == ticker(p)) & (inputs.ibes["statpers"] == pd.Timestamp(statpers))


def quarter_mask(frame: pd.DataFrame, p: int, datadate: str) -> pd.Series:
    return (frame["gvkey"] == gvkey(p)) & (frame["datadate"] == pd.Timestamp(datadate))


def annual_mask(inputs: sig.SignalInputs, p: int, datadate: str) -> pd.Series:
    return (inputs.fund_annual["gvkey"] == gvkey(p)) & (inputs.fund_annual["datadate"] == pd.Timestamp(datadate))


def test_base_panel_shape_signs_and_typed_cells(base_result: dict) -> None:
    assert base_result["signs"] == {"S1": 1, "S2": 1, "S3": 1, "S4": 1, "S5": -1, "S6": -1, "S7": -1, "S8": 1}
    assert base_result["timing_contract"] == "after_close_signal_next_observed_close_v1"
    members = base_result["members"]
    assert list(members.columns) == PERMNOS and members.index.equals(REBALANCES)
    assert not members.loc[members.index > EXIT, 105].any() and members.loc[members.index <= EXIT, 105].all()
    for s in sig.SIGNAL_IDS:
        values = base_result["values"][s].to_numpy()
        reasons = base_result["reasons"][s].to_numpy()
        m = members.to_numpy()
        has_value = np.isfinite(values)
        has_reason = ~pd.isna(reasons)
        assert (has_value ^ has_reason)[m].all(), s
        assert not (has_value | has_reason)[~m].any(), s
        assert set(reasons[has_reason].tolist()) <= set(sig.REASONS), s
        assert has_value[m].mean() > 0.5, s


def test_reason_counts_match_cells_and_count_an_injected_gap(base: sig.SignalInputs, base_result: dict) -> None:
    counts = sig.reason_counts(base_result)
    members = base_result["members"]
    per_year = members.groupby(members.index.year).sum().sum(axis=1)
    for s in sig.SIGNAL_IDS:
        total = counts[counts["signal"] == s].groupby("year")["count"].sum()
        assert total.to_dict() == per_year.to_dict()
    # S1: the yearly FY1 roll breaks one revision of three, so December fiscal-year firms stay valid all year.
    s1 = counts[counts["signal"] == "S1"]
    assert set(s1["reason"]) == {"valid"}

    gap = replace(base, fund_annual=edit(base.fund_annual, annual_mask(base, 104, "1999-12-31"), revt=np.nan))
    after = sig.reason_counts(sig.build_signals(gap, REBALANCES))

    def count(frame: pd.DataFrame, year: int, reason: str) -> int:
        hit = frame[(frame["signal"] == "S4") & (frame["year"] == year) & (frame["reason"] == reason)]
        return int(hit["count"].sum())

    assert count(after, 2000, "missing_item") == count(counts, 2000, "missing_item") + 6
    assert count(after, 2001, "missing_item") == count(counts, 2001, "missing_item") + 6
    assert count(after, 2000, "valid") == count(counts, 2000, "valid") - 6


def perturb_from(inputs: sig.SignalInputs, r: pd.Timestamp) -> sig.SignalInputs:
    daily = inputs.daily.copy()
    late = daily["date"] >= r
    market = ["ret", "prc", "shrout", "cfacpr", "cfacshr"]
    daily.loc[late, market] = daily.loc[late, market] * 1.7
    annual = inputs.fund_annual.copy()
    late = annual["known_date"] >= r
    annual.loc[late, list(sig.ANNUAL_ITEMS)] = annual.loc[late, list(sig.ANNUAL_ITEMS)] + 7.0
    revision = annual[annual["known_date"] < r].iloc[[-1, -11]].copy()
    revision["known_date"] = r
    revision[list(sig.ANNUAL_ITEMS)] = revision[list(sig.ANNUAL_ITEMS)] * 5.0
    annual = pd.concat([annual, revision], ignore_index=True)
    quarterly = inputs.fund_quarterly.copy()
    late = (quarterly["known_date"] >= r) | (quarterly["rdq"] >= r)
    quarterly.loc[late, "epspxq"] = quarterly.loc[late, "epspxq"] + 4.0
    quarterly.loc[late, "ajexq"] = 3.0
    quarterly.loc[late, "rdq"] = quarterly.loc[late, "rdq"] + pd.Timedelta(days=20)
    revision = quarterly[quarterly["known_date"] < r].copy()
    revision["known_date"] = r
    revision["epspxq"] = revision["epspxq"].fillna(1.0) * 3.0 + 1.0
    revision["ajexq"] = 2.0
    revision["rdq"] = revision["rdq"].fillna(revision["datadate"] + pd.Timedelta(days=25)) - pd.Timedelta(days=3)
    quarterly = pd.concat([quarterly, revision], ignore_index=True)
    announcements = inputs.announcements.copy()
    late = announcements["rdq"] >= r
    announcements.loc[late, "rdq"] = announcements.loc[late, "rdq"] + pd.Timedelta(days=20)
    ibes = inputs.ibes.copy()
    late = ibes["statpers"] >= r
    ibes.loc[late, "meanest"] = ibes.loc[late, "meanest"] + 9.0
    ibes.loc[late, "fpedats"] = pd.Timestamp("2099-12-31")
    index_daily = inputs.index_daily.copy()
    index_daily.loc[index_daily["date"] >= r, "ret"] = index_daily.loc[index_daily["date"] >= r, "ret"] * 1.7
    link = pd.concat([inputs.link, inputs.link.iloc[[1]].assign(gvkey="G999", linkdt=r)], ignore_index=True)
    ibes_link = pd.concat([inputs.ibes_link, inputs.ibes_link.iloc[[1]].assign(permno=103, sdate=r)],
                          ignore_index=True)
    members = pd.concat([inputs.members, pd.DataFrame({"permno": [106], "start": [r], "end": [CAL[-1]]})],
                        ignore_index=True)
    return sig.SignalInputs(daily=daily, members=members, fund_annual=annual, fund_quarterly=quarterly,
                            announcements=announcements, link=link, ibes_link=ibes_link, ibes=ibes,
                            index_daily=index_daily)


@pytest.mark.parametrize("r", [R, pd.Timestamp("2001-03-30"), pd.Timestamp("2002-01-31")])
def test_future_perturbation_leaves_every_signal_bit_identical(base: sig.SignalInputs, base_result: dict,
                                                               r: pd.Timestamp) -> None:
    after = sig.build_signals(perturb_from(base, r), REBALANCES)
    upto = REBALANCES[REBALANCES <= r]
    assert not after["members"].loc[upto, 106].any()
    assert after["members"].loc[REBALANCES > r, 106].all()
    for s in sig.SIGNAL_IDS:
        assert_frame_equal(after["values"][s].loc[upto, PERMNOS], base_result["values"][s].loc[upto],
                           check_exact=True)
        assert_frame_equal(after["reasons"][s].loc[upto, PERMNOS], base_result["reasons"][s].loc[upto])
    later = REBALANCES[REBALANCES > r]
    if len(later):
        changed = [s for s in sig.SIGNAL_IDS
                   if not after["values"][s].loc[later, PERMNOS].equals(base_result["values"][s].loc[later])]
        assert set(changed) == set(sig.SIGNAL_IDS)


def test_positive_controls_at_the_latest_usable_row(base: sig.SignalInputs) -> None:
    before = at_r(base)

    def changed(inputs: sig.SignalInputs) -> set[str]:
        after = at_r(inputs)
        return {s for s in sig.SIGNAL_IDS if after[s] != before[s]}

    # An annual record first known at r - 2 is usable at r; first known at r - 1 it is not, and the prior
    # fiscal year is the current one (S4, S5, S6, S8 change).
    fy1999 = annual_mask(base, 101, "1999-12-31")
    for known, expected in (("2000-07-27", set()), ("2000-07-28", {"S4", "S5", "S6", "S8"})):
        assert changed(replace(base, fund_annual=edit(base.fund_annual, fy1999, known_date=pd.Timestamp(known)))) \
            == expected

    q2 = quarter_mask(base.fund_quarterly, 101, "2000-06-30")
    for day, expected in (("2000-07-27", {"S2"}), ("2000-07-28", set())):
        quarterly = edit(base.fund_quarterly, q2, rdq=pd.Timestamp(day), known_date=pd.Timestamp(day))
        assert changed(replace(base, fund_quarterly=quarterly)) == expected

    # S3: usable from rdq + 2 trading days, so the last admitted report date is r - 3; the day +1 return is r - 2.
    a2 = quarter_mask(base.announcements, 101, "2000-06-30")
    s3_inputs = replace(base, announcements=edit(base.announcements, a2, rdq=pd.Timestamp("2000-07-26")))
    s3_before = at_r(s3_inputs)["S3"]
    assert isinstance(s3_before, float)
    for day, moves in (("2000-07-27", True), ("2000-07-28", False)):
        bumped = replace(s3_inputs, daily=edit(base.daily, daily_mask(base, 101, day), ret=0.05))
        assert (at_r(bumped)["S3"] != s3_before) == moves
        index = edit(base.index_daily, base.index_daily["date"] == pd.Timestamp(day), ret=0.05)
        assert (at_r(replace(s3_inputs, index_daily=index))["S3"] != s3_before) == moves
    late = replace(base, announcements=edit(base.announcements, a2, rdq=pd.Timestamp("2000-07-27")))
    assert at_r(late)["S3"] == at_r(replace(base, announcements=base.announcements[~a2]))["S3"]

    # S1: the June statistics date is usable from the June month end; the July one (before r) waits for 2000-07-31.
    june, july = ibes_mask(base, 101, "2000-06-15"), ibes_mask(base, 101, "2000-07-15")
    assert changed(replace(base, ibes=edit(base.ibes, june, meanest=7.0))) == {"S1"}
    assert changed(replace(base, ibes=edit(base.ibes, july, meanest=7.0))) == set()

    # S7 and S8 read shares at the month end before t's month, not at r - 2.
    assert changed(replace(base, daily=edit(base.daily, daily_mask(base, 101, A), shrout=1300.0))) == {"S7", "S8"}
    assert changed(replace(base, daily=edit(base.daily, daily_mask(base, 101, "2000-07-27"), shrout=1300.0))) \
        == set()


def test_s2_report_date_gate_alone(base: sig.SignalInputs) -> None:
    q2 = quarter_mask(base.fund_quarterly, 101, "2000-06-30")
    used = edit(base.fund_quarterly, q2, known_date=pd.Timestamp("2000-07-05"), rdq=pd.Timestamp("2000-07-27"))
    used_s2 = at_r(replace(base, fund_quarterly=used))["S2"]
    assert isinstance(used_s2, float) and used_s2 != at_r(base)["S2"]
    waiting = edit(used, q2, rdq=pd.Timestamp("2000-07-28"))
    assert at_r(replace(base, fund_quarterly=waiting))["S2"] == "not_yet_known"


def test_s1_statistics_date_on_the_decision_row(base: sig.SignalInputs) -> None:
    r = pd.Timestamp("2000-07-03")
    june = ibes_mask(base, 101, "2000-06-15")
    no_july = ~ibes_mask(base, 101, "2000-07-15")

    def s1(statpers: str, meanest: float) -> float | str:
        ibes = edit(base.ibes, june, statpers=pd.Timestamp(statpers), meanest=meanest)[no_july]
        return sig.build_signals(replace(base, ibes=ibes), pd.DatetimeIndex([r]))["values"]["S1"].loc[r, 101]

    for day in ("2000-06-30", "2000-07-03"):
        assert s1(day, 7.0) == s1(day, 2.0)
    assert s1("2000-06-29", 7.0) != s1("2000-06-29", 2.0)


def test_membership_uses_the_decision_row(base: sig.SignalInputs) -> None:
    members = pd.concat([edit(base.members, base.members["permno"] == 105, end=T),
                         pd.DataFrame({"permno": [106, 107], "start": [R, T], "end": [CAL[-1], CAL[-1]]})],
                        ignore_index=True)
    got = sig.build_signals(replace(base, members=members), pd.DatetimeIndex([R]))["members"].loc[R]
    assert got[got].index.tolist() == [101, 102, 103, 104, 105, 107]     # 105 leaves after t; 106 joins at r
    leaves = edit(base.members, base.members["permno"] == 105, end=pd.Timestamp("2000-07-27"))
    got = sig.build_signals(replace(base, members=leaves), pd.DatetimeIndex([R]))["members"].loc[R]
    assert got[got].index.tolist() == [101, 102, 103, 104]


def test_later_revisions_never_replace_first_reported_values(base: sig.SignalInputs) -> None:
    days = pd.DatetimeIndex(["2000-07-31", "2000-10-31", "2001-03-30"])
    expected = sig.build_signals(base, days)
    fy = base.fund_annual[annual_mask(base, 101, "1999-12-31") | annual_mask(base, 101, "1998-12-31")].copy()
    revisions = []
    for known in ("2000-07-27", "2000-10-16"):
        rows = fy.assign(known_date=pd.Timestamp(known))
        rows[list(sig.ANNUAL_ITEMS)] = rows[list(sig.ANNUAL_ITEMS)] + 40.0
        revisions.append(rows)
    quarters = base.fund_quarterly[(base.fund_quarterly["gvkey"] == "G101")
                                   & (base.fund_quarterly["known_date"] < pd.Timestamp("2000-07-01"))]
    q_revision = quarters.assign(known_date=pd.Timestamp("2000-07-20"), epspxq=quarters["epspxq"] + 1.0,
                                 ajexq=2.0, rdq=quarters["rdq"] + pd.Timedelta(days=2))
    inputs = replace(base, fund_annual=pd.concat([base.fund_annual, *revisions], ignore_index=True),
                     fund_quarterly=pd.concat([base.fund_quarterly, q_revision], ignore_index=True))
    got = sig.build_signals(inputs, days)
    changed = inputs.fund_annual.copy()
    changed.loc[changed["known_date"] == pd.Timestamp("2000-07-27"), "revt"] = 1.0
    got_changed = sig.build_signals(replace(inputs, fund_annual=changed), days)
    for s in ("S2", "S4", "S5", "S6", "S8"):
        assert_frame_equal(got["values"][s], expected["values"][s], check_exact=True)
        assert_frame_equal(got_changed["values"][s], expected["values"][s], check_exact=True)


def test_first_non_missing_item_is_used_from_its_own_row(base: sig.SignalInputs) -> None:
    first = edit(base.fund_annual, annual_mask(base, 101, "1999-12-31"), revt=np.nan)
    revision = base.fund_annual[annual_mask(base, 101, "1999-12-31")].assign(
        known_date=pd.Timestamp("2000-10-16"), revt=77.0, cogs=1.0)
    inputs = replace(base, fund_annual=pd.concat([first, revision], ignore_index=True))
    old = base.fund_annual[annual_mask(base, 101, "1999-12-31")].iloc[0]
    result = sig.build_signals(inputs, pd.DatetimeIndex(["2000-10-17", "2000-10-18"]))
    assert result["reasons"]["S4"][101].iloc[0] == "missing_item"
    assert result["values"]["S4"][101].iloc[1] == (77.0 - old["cogs"]) / old["at"]     # cogs stays first-reported


def hand_inputs(base: sig.SignalInputs) -> sig.SignalInputs:
    annual = base.fund_annual
    annual = edit(annual, annual_mask(base, 101, "1999-12-31"), at=110.0, revt=52.0, cogs=19.0, act=40.0, che=10.0,
                  lct=30.0, dlc=5.0, txp=2.0, dp=3.0, seq=40.0, pstkrv=2.0, txditc=1.0)
    annual = edit(annual, annual_mask(base, 101, "1998-12-31"), at=90.0, act=35.0, che=8.0, lct=26.0, dlc=4.0,
                  txp=1.0)
    eps = [1.0, 1.0, 1.0, 1.0, 1.01, 1.02, 1.03, 1.04, 1.06, 1.08, 1.10, 1.12, 1.16]
    quarterly = base.fund_quarterly.copy()
    for datadate, value in zip(pd.date_range("1997-03-31", "2000-03-31", freq="QE"), eps):
        quarterly.loc[quarter_mask(quarterly, 101, datadate), "epspxq"] = value
    # S3: the 2000Q2 announcement on 2000-07-25 (quarter end + 25 days); window 07-24 to 07-26.
    daily = base.daily.copy()
    index_daily = base.index_daily.copy()
    for day, stock, index in (("2000-07-24", 0.01, 0.002), ("2000-07-25", 0.02, 0.004), ("2000-07-26", -0.01, -0.002)):
        daily.loc[daily_mask(base, 101, day), "ret"] = stock
        index_daily.loc[index_daily["date"] == pd.Timestamp(day), "ret"] = index
    daily.loc[daily_mask(base, 101, A), ["prc", "shrout"]] = [25.0, 1100.0]
    daily.loc[daily_mask(base, 101, A12), "shrout"] = 1000.0
    ibes = base.ibes.copy()
    for statpers, value in (("2000-03-15", 2.0), ("2000-04-15", 2.1), ("2000-05-15", 2.1), ("2000-06-15", 2.3)):
        ibes.loc[ibes_mask(base, 101, statpers), "meanest"] = value
    for day, price in (("2000-03-31", 40.0), ("2000-04-28", 50.0), ("2000-05-31", 20.0)):
        daily.loc[daily_mask(base, 101, day), "prc"] = price
    return replace(base, daily=daily, fund_annual=annual, fund_quarterly=quarterly, ibes=ibes,
                   index_daily=index_daily)


S1_HAND = 3 * (0.1 / 40.0 + 0.0 / 50.0 + 0.2 / 20.0) / 3


def test_hand_computed_values(base: sig.SignalInputs) -> None:
    got = at_r(hand_inputs(base))
    assert got["S1"] == pytest.approx(S1_HAND, rel=1e-12)
    assert got["S2"] == pytest.approx(0.1 / statistics.stdev([0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08]),
                                      rel=1e-9)
    assert got["S3"] == pytest.approx(1.01 * 1.02 * 0.99 - 1.002 * 1.004 * 0.998, rel=1e-12)
    assert got["S4"] == pytest.approx((52.0 - 19.0) / 110.0, rel=1e-12)
    # Sloan: ((5 - 2) - (4 - 1 - 1) - 3) / ((110 + 90) / 2) = -2 / 100.
    assert got["S5"] == pytest.approx(-0.02, rel=1e-12)
    assert got["S6"] == pytest.approx(110.0 / 90.0 - 1.0, rel=1e-12)
    assert got["S7"] == pytest.approx(math.log(1.1), rel=1e-12)
    assert got["S8"] == pytest.approx((40.0 - 2.0 + 1.0) / (25.0 * 1100.0), rel=1e-12)


def test_s1_is_split_consistent(base: sig.SignalInputs) -> None:
    inputs = hand_inputs(base)
    daily = inputs.daily.copy()
    split = (daily["permno"] == 101) & (daily["date"] < pd.Timestamp("2000-05-01"))
    daily.loc[split, "cfacpr"] = 2.0
    daily.loc[daily_mask(base, 101, "2000-05-31"), "prc"] = 10.0
    ibes = inputs.ibes.copy()
    for statpers, value in (("2000-05-15", 1.05), ("2000-06-15", 1.15)):
        ibes.loc[ibes_mask(base, 101, statpers), "meanest"] = value
    assert at_r(replace(inputs, daily=daily, ibes=ibes))["S1"] == pytest.approx(S1_HAND, rel=1e-12)


def test_s1_stays_valid_through_the_fiscal_year_roll(base: sig.SignalInputs) -> None:
    ibes, daily = base.ibes.copy(), base.daily.copy()
    for statpers, value in (("2000-10-15", 2.0), ("2000-11-15", 2.1), ("2000-12-15", 2.4), ("2001-01-15", 1.0)):
        ibes.loc[ibes_mask(base, 101, statpers), "meanest"] = value
    for day, price in (("2000-10-31", 40.0), ("2000-11-30", 30.0)):
        daily.loc[daily_mask(base, 101, day), "prc"] = price
    day = pd.Timestamp("2001-02-28")
    result = sig.build_signals(replace(base, ibes=ibes, daily=daily), pd.DatetimeIndex([day]))
    assert result["values"]["S1"].loc[day, 101] == pytest.approx(3 * (0.1 / 40.0 + 0.3 / 30.0) / 2, rel=1e-12)


def test_s1_needs_two_valid_revisions(base: sig.SignalInputs) -> None:
    ibes = base.ibes.copy()
    for statpers, fpe in (("2000-05-15", "2001-06-30"), ("2000-06-15", "2001-12-31")):
        ibes.loc[ibes_mask(base, 101, statpers), "fpedats"] = pd.Timestamp(fpe)
    assert at_r(replace(base, ibes=ibes))["S1"] == "fpe_changed"
    gone = ibes_mask(base, 101, "2000-03-15") | ibes_mask(base, 101, "2000-04-15")
    assert at_r(replace(base, ibes=base.ibes[~gone]))["S1"] == "short_history"
    one_nan = edit(base.ibes, ibes_mask(base, 101, "2000-04-15"), meanest=np.nan)
    assert isinstance(at_r(replace(base, ibes=one_nan))["S1"], str)


@pytest.mark.parametrize(("items", "be"), [
    ({"seq": 40.0, "pstkrv": 2.0, "txditc": 1.0}, 39.0),
    ({"seq": np.nan, "ceq": 38.0, "pstk": 3.0, "pstkrv": np.nan, "pstkl": 2.5, "txditc": np.nan}, 38.5),
    ({"seq": np.nan, "ceq": np.nan, "at": 100.0, "lt": 70.0, "pstkrv": np.nan, "pstkl": np.nan, "pstk": 1.0,
      "txditc": 2.0}, 31.0),
])
def test_book_equity_fallbacks(base: sig.SignalInputs, items: dict, be: float) -> None:
    inputs = hand_inputs(base)
    inputs = replace(inputs, fund_annual=edit(inputs.fund_annual, annual_mask(base, 101, "1999-12-31"), **items))
    assert at_r(inputs)["S8"] == pytest.approx(be / (25.0 * 1100.0), rel=1e-12)


def test_s8_nonpositive_book_equity_and_missing_preferred(base: sig.SignalInputs) -> None:
    inputs = hand_inputs(base)
    mask = annual_mask(base, 101, "1999-12-31")
    assert at_r(replace(inputs, fund_annual=edit(inputs.fund_annual, mask, seq=2.0, txditc=0.0)))["S8"] \
        == "be_nonpositive"
    gone = edit(inputs.fund_annual, mask, pstkrv=np.nan, pstkl=np.nan, pstk=np.nan)
    assert at_r(replace(inputs, fund_annual=gone))["S8"] == "missing_item"


def test_s2_zero_spread_and_short_history(base: sig.SignalInputs) -> None:
    quarterly = base.fund_quarterly.copy()
    g101 = quarterly["gvkey"] == "G101"
    quarterly.loc[g101, "epspxq"] = 1.0
    assert at_r(replace(base, fund_quarterly=quarterly))["S2"] == "zero_denominator"
    quarterly = base.fund_quarterly.copy()
    for datadate in ("1998-03-31", "1998-06-30", "1998-09-30"):
        quarterly.loc[quarter_mask(quarterly, 101, datadate), "epspxq"] = np.nan
    assert at_r(replace(base, fund_quarterly=quarterly))["S2"] == "short_history"


def split_world(inputs: sig.SignalInputs, split: str = "1999-07-01") -> sig.SignalInputs:
    day = pd.Timestamp(split)
    daily = edit(inputs.daily, (inputs.daily["permno"] == 101) & (inputs.daily["date"] < day), cfacpr=2.0,
                 cfacshr=2.0)
    q = inputs.fund_quarterly
    after = (q["gvkey"] == "G101") & (q["known_date"] >= day)
    return replace(inputs, daily=daily, fund_quarterly=edit(q, after, epspxq=q.loc[after, "epspxq"] / 2.0))


def test_s2_split_between_known_dates_matches_the_no_split_world(base: sig.SignalInputs) -> None:
    """A 2-for-1 split on 1999-07-01, between the known dates of q - 4 (1999-04-30) and q (2000-04-30).

    First-known rows carry the basis of their own date: quarters known before the split keep pre-split EPS and
    ajexq 1; quarters known after it report post-split EPS (half) and ajexq 1. The share-factor ratio puts every
    EPS on the basis of q's known date, so S2 equals the no-split value (halving is exact, so bit-identical).
    """
    inputs = hand_inputs(base)
    expected = at_r(inputs)["S2"]
    split = split_world(inputs)
    assert at_r(split)["S2"] == expected
    assert at_r(replace(inputs, fund_quarterly=split.fund_quarterly))["S2"] != pytest.approx(expected, rel=1e-3)
    # O2-A1: a spin-off moves cfacpr only; S2 reads cfacshr, so it does not move.
    spin = edit(inputs.daily, (inputs.daily["permno"] == 101) & (inputs.daily["date"] < pd.Timestamp("1999-07-01")),
                cfacpr=1.25)
    assert at_r(replace(inputs, daily=spin))["S2"] == expected
    q = inputs.fund_quarterly
    no_factor = edit(inputs.daily, daily_mask(base, 101, "1999-04-30"), cfacshr=np.nan)
    assert at_r(replace(inputs, daily=no_factor))["S2"] == "missing_item"
    assert at_r(replace(inputs, daily=edit(inputs.daily, daily_mask(base, 101, "1999-04-30"), cfacpr=np.nan)))[
        "S2"] == expected
    for datadate in ("2000-03-31", "1999-03-31"):
        for ajexq in (np.nan, 0.0, -1.0):
            bad = edit(q, quarter_mask(q, 101, datadate), ajexq=ajexq)
            assert at_r(replace(inputs, fund_quarterly=bad))["S2"] == "missing_item"
    dropped = at_r(replace(inputs, fund_quarterly=edit(q, quarter_mask(q, 101, "1998-03-31"), epspxq=np.nan)))["S2"]
    assert dropped == pytest.approx(0.1 / statistics.stdev([0.08, 0.07, 0.06, 0.04, 0.03, 0.02]), rel=1e-12, abs=0)
    zero = edit(q, quarter_mask(q, 101, "1998-03-31"), ajexq=0.0)
    assert at_r(replace(inputs, fund_quarterly=zero))["S2"] == dropped


def sparse_quarter(q: pd.DataFrame, datadate: str, first: dict, fill: dict, known: str) -> pd.DataFrame:
    mask = quarter_mask(q, 101, datadate)
    row = q[mask].assign(known_date=pd.Timestamp(known), **fill)
    return pd.concat([edit(q, mask, **first), row], ignore_index=True)


def test_sparse_first_eps_after_split_must_keep_sue(base: sig.SignalInputs) -> None:
    """GPT-R2-M2: epspxq and ajexq of a quarter come from one row, the first row with an EPS.

    1999Q1: a row known 1999-04-30 with ajexq but no EPS, and the first EPS in a row known 1999-07-02. The pair
    is the July row; a split on 1999-07-01, between its rdq and that row, leaves its basis unknown (card
    m55-loader-r6, item 2). EPS first with no ajexq in its row is missing_item: no factor from another row.
    """
    inputs = hand_inputs(base)
    expected = at_r(inputs)["S2"]
    q = inputs.fund_quarterly
    eps = q.loc[quarter_mask(q, 101, "1999-03-31"), "epspxq"].iloc[0]
    factor_first = sparse_quarter(q, "1999-03-31", {"epspxq": np.nan}, {"epspxq": eps, "ajexq": 1.0}, "1999-07-02")
    world = replace(inputs, fund_quarterly=factor_first)
    assert at_r(world)["S2"] == expected
    assert at_r(split_world(world))["S2"] == "split_in_basis_window"
    eps_first = sparse_quarter(q, "1999-03-31", {"ajexq": np.nan}, {"epspxq": eps, "ajexq": 1.0}, "1999-07-02")
    world = replace(inputs, fund_quarterly=eps_first)
    assert at_r(world)["S2"] == "missing_item"
    assert at_r(split_world(world))["S2"] == "missing_item"
    for split in ("1999-04-15", "1999-07-01"):
        assert at_r(split_world(inputs, split))["S2"] == expected


def test_s2_split_between_rdq_and_known_date_leaves_the_basis_unknown(base: sig.SignalInputs) -> None:
    """Card m55-loader-r6, item 2: the EPS document is dated from rdq to the known date, so a split ex-date in
    (rdq, known date] leaves its share basis unknown. q (2000Q1): rdq 2000-04-25, known 2000-04-30 (Sunday, factor
    row 2000-04-28). q - 4 (1999Q1): rdq 1999-04-25 (Sunday, factor row 1999-04-23), known 1999-04-30. Prior
    quarter 1998Q1: rdq 1998-04-25 (Saturday), known 1998-04-30; it drops its two differences. A split before rdq,
    on rdq, or after the known date keeps today's value."""
    inputs = hand_inputs(base)
    expected = at_r(inputs)["S2"]
    q = inputs.fund_quarterly
    six = at_r(replace(inputs, fund_quarterly=edit(q, quarter_mask(q, 101, "1998-03-31"), epspxq=np.nan)))["S2"]
    for split in ("2000-04-26", "2000-04-28", "1999-04-26", "1999-04-30"):
        assert at_r(split_world(inputs, split))["S2"] == "split_in_basis_window", split
    for split in ("1998-04-27", "1998-04-30"):
        assert at_r(split_world(inputs, split))["S2"] == six, split
    for split in ("2000-04-24", "2000-04-25", "2000-05-01", "1999-04-23", "1999-05-03", "1998-04-24", "1998-05-01"):
        assert at_r(split_world(inputs, split))["S2"] == expected, split
    d = inputs.daily
    hole = (d["permno"] == 101) & d["date"].between(pd.Timestamp("2000-02-01"), pd.Timestamp("2000-04-25"))
    assert at_r(replace(inputs, daily=d[~hole]))["S2"] == "stale"
    later = (d["permno"] != 101) | (d["date"] > pd.Timestamp("2000-04-25"))
    assert at_r(replace(inputs, daily=d[later]))["S2"] == "no_market_data"
    small = edit(d, (d["permno"] == 101) & (d["date"] < pd.Timestamp("2000-04-27")), cfacshr=1.0001)
    assert at_r(replace(inputs, daily=small))["S2"] == "split_in_basis_window"
    assert "split_in_basis_window" in sig.REASONS


def test_s2_factor_read_across_the_seal_is_not_known(base: sig.SignalInputs, monkeypatch) -> None:
    extra = pd.DataFrame({"permno": 999, "date": pd.to_datetime(["2019-07-29", "2019-07-30", "2020-08-03"]),
                          "ret": 0.0, "prc": 10.0, "shrout": 1.0, "cfacpr": 1.0, "cfacshr": 1.0})
    data = sig._Signals(replace(base, daily=pd.concat([base.daily, extra], ignore_index=True)))

    def read(date: str) -> float | str:
        day = np.datetime64(pd.Timestamp(date), "ns")
        return data.factor(999, "cfacshr", day, (pd.Timestamp(date) - pd.DateOffset(months=1)).to_datetime64())

    assert read("2019-07-30") == 1.0 and read("2020-08-03") == 1.0
    assert read("2019-07-31") == read("2019-08-05") == "no_market_data"
    inputs = hand_inputs(base)
    gap = (pd.Timestamp("2000-04-26"), pd.Timestamp("2000-06-01"))

    def sealed(world: sig.SignalInputs) -> sig.SignalInputs:
        return replace(world, daily=world.daily[~world.daily["date"].between(gap[0], gap[1], inclusive="left")],
                       index_daily=world.index_daily[~world.index_daily["date"].between(*gap, inclusive="left")])

    split = sealed(split_world(inputs, "2000-04-27"))
    assert isinstance(at_r(split)["S2"], float)
    monkeypatch.setattr(sig, "SEAL", gap)
    assert at_r(split)["S2"] == at_r(sealed(inputs))["S2"] == "no_market_data"


def test_s2_item_fill_rows_are_used_from_their_own_row(base: sig.SignalInputs) -> None:
    """O2-M1: an EPS, a pair, or an rdq missing in the first row and filled by a later row is usable from that
    row + 1: a fill known at r - 2 is read at r, a fill known at r - 1 is not."""
    inputs = hand_inputs(base)
    expected = at_r(inputs)["S2"]
    q = inputs.fund_quarterly
    six = at_r(replace(inputs, fund_quarterly=edit(q, quarter_mask(q, 101, "1998-03-31"), epspxq=np.nan)))["S2"]
    cases = [("2000-03-31", ("epspxq",), "missing_item"), ("2000-03-31", ("rdq",), "missing_item"),
             ("1999-03-31", ("epspxq",), "missing_item"), ("1999-03-31", ("epspxq", "ajexq"), "missing_item"),
             ("1999-03-31", ("rdq",), "missing_item"), ("1998-03-31", ("epspxq",), six),
             ("1998-03-31", ("rdq",), six), ("1998-03-31", ("epspxq", "ajexq", "rdq"), six)]
    for datadate, items, waiting in cases:
        original = q[quarter_mask(q, 101, datadate)].iloc[0]
        for known, want in (("2000-07-27", expected), ("2000-07-28", waiting)):
            sparse = sparse_quarter(q, datadate, dict.fromkeys(items, np.nan),
                                    {item: original[item] for item in items}, known)
            assert at_r(replace(inputs, fund_quarterly=sparse))["S2"] == want, (datadate, items, known)


def test_s2_factor_maximum_age_at_each_basis_date(base: sig.SignalInputs) -> None:
    inputs = hand_inputs(base)
    expected = at_r(inputs)["S2"]
    q = inputs.fund_quarterly
    six = at_r(replace(inputs, fund_quarterly=edit(q, quarter_mask(q, 101, "1998-03-31"), epspxq=np.nan)))["S2"]

    def without(first: str, last: str) -> sig.SignalInputs:
        d = inputs.daily
        gone = (d["permno"] == 101) & (d["date"] >= pd.Timestamp(first)) & (d["date"] <= pd.Timestamp(last))
        return replace(inputs, daily=d[~gone])

    assert at_r(without("2000-03-31", "2000-04-30"))["S2"] == expected
    assert at_r(without("2000-03-30", "2000-04-30"))["S2"] == "stale"
    assert at_r(without("1998-03-31", "1998-04-30"))["S2"] == expected
    assert at_r(without("1998-03-30", "1998-04-30"))["S2"] == six


def test_s2_items_before_market_data(base: sig.SignalInputs) -> None:
    inputs = hand_inputs(base)
    q = inputs.fund_quarterly
    gone = inputs.daily[inputs.daily["permno"] != 101]
    assert at_r(replace(inputs, daily=gone))["S2"] == "no_market_data"
    blank = edit(q, quarter_mask(q, 101, "1999-03-31"), epspxq=np.nan)
    assert at_r(replace(inputs, daily=gone, fund_quarterly=blank))["S2"] == "missing_item"


def test_split_after_the_decision_row_rescales_both_factors(base: sig.SignalInputs) -> None:
    """A 3-for-1 split on 2000-08-15, after t, multiplies every earlier CRSP factor by 3.

    This is the only perturbation test that is not bit-identical: S1, S2, and S7 read ratios of two factors,
    and the factor scaling can move the last bit, so it checks equality within 1e-12 relative (no absolute part).
    """
    inputs = hand_inputs(base)
    before = inputs.daily["date"] < pd.Timestamp("2000-08-15")
    daily = inputs.daily.copy()
    daily.loc[before, ["cfacpr", "cfacshr"]] = daily.loc[before, ["cfacpr", "cfacshr"]] * 3.0
    daily.loc[~before, "prc"] = daily.loc[~before, "prc"] / 3.0
    daily.loc[~before, "shrout"] = daily.loc[~before, "shrout"] * 3.0
    got, expected = at_r(replace(inputs, daily=daily)), at_r(inputs)
    for s in sig.SIGNAL_IDS:
        assert got[s] == pytest.approx(expected[s], rel=1e-12, abs=0), s


def test_s2_reads_only_quarters_whose_report_date_is_usable(base: sig.SignalInputs) -> None:
    inputs = hand_inputs(base)
    q = inputs.fund_quarterly
    late = edit(q, quarter_mask(q, 101, "1999-03-31"), rdq=pd.Timestamp("2001-01-02"))
    assert at_r(replace(inputs, fund_quarterly=late))["S2"] == "not_yet_known"
    no_rdq = edit(q, quarter_mask(q, 101, "1999-03-31"), rdq=pd.NaT)
    assert at_r(replace(inputs, fund_quarterly=no_rdq))["S2"] == "missing_item"
    six = at_r(replace(inputs, fund_quarterly=edit(q, quarter_mask(q, 101, "1998-03-31"), epspxq=np.nan)))["S2"]
    assert six == pytest.approx(0.1 / statistics.stdev([0.08, 0.07, 0.06, 0.04, 0.03, 0.02]), rel=1e-12, abs=0)
    for rdq in (pd.Timestamp("2001-01-02"), pd.NaT):
        dropped = edit(q, quarter_mask(q, 101, "1998-03-31"), rdq=rdq)
        assert at_r(replace(inputs, fund_quarterly=dropped))["S2"] == six
        moved = edit(dropped, quarter_mask(q, 101, "1998-03-31"), epspxq=9.0)
        assert at_r(replace(inputs, fund_quarterly=moved))["S2"] == six
    blank = edit(q, quarter_mask(q, 101, "2000-03-31"), rdq=pd.NaT)
    fill = q[quarter_mask(q, 101, "2000-03-31")].assign(known_date=pd.Timestamp("2000-10-02"),
                                                         rdq=pd.Timestamp("1999-01-04"))
    assert at_r(replace(inputs, fund_quarterly=pd.concat([blank, fill], ignore_index=True)))["S2"] == "missing_item"
    unknown = edit(q, quarter_mask(q, 101, "1998-03-31"), known_date=pd.Timestamp("2001-01-02"))
    assert at_r(replace(inputs, fund_quarterly=unknown))["S2"] == six
    assert at_r(replace(inputs, fund_quarterly=edit(unknown, quarter_mask(q, 101, "1998-03-31"), epspxq=9.0)))[
        "S2"] == six


def test_fiscal_keys_match_years_and_quarters(base: sig.SignalInputs) -> None:
    before = at_r(base)
    annual = edit(base.fund_annual, annual_mask(base, 101, "1999-12-31"), datadate=pd.Timestamp("1999-11-30"))
    assert at_r(replace(base, fund_annual=annual))["S6"] == before["S6"]
    q1 = quarter_mask(base.fund_quarterly, 101, "2000-03-31")
    quarterly = edit(base.fund_quarterly, q1, datadate=pd.Timestamp("2000-02-29"))
    assert at_r(replace(base, fund_quarterly=quarterly))["S2"] == before["S2"]


def test_s5_missing_item_share_by_year(base: sig.SignalInputs) -> None:
    txp = edit(base.fund_annual, annual_mask(base, 104, "1999-12-31"), txp=np.nan)
    share = sig.reason_share(sig.build_signals(replace(base, fund_annual=txp), REBALANCES), "S5", "missing_item")
    assert share.loc[1999] == 0.0
    # FY1999 is the current year from 2000-07 to 2001-06 and the prior year from 2001-07 to 2001-12.
    assert share.loc[2000] == pytest.approx(6 / 60) and share.loc[2001] == pytest.approx(12 / 54)


def test_max_age_annual(base: sig.SignalInputs) -> None:
    keep = ~((base.fund_annual["gvkey"] == "G101") & (base.fund_annual["datadate"] >= pd.Timestamp("1999-12-31")))
    for datadate, expected in (("1999-01-28", float), ("1999-01-27", "stale")):
        annual = edit(base.fund_annual[keep], annual_mask(base, 101, "1998-12-31")[keep],
                      datadate=pd.Timestamp(datadate))
        got = at_r(replace(base, fund_annual=annual))["S4"]
        assert isinstance(got, float) if expected is float else got == expected


def test_max_age_quarterly(base: sig.SignalInputs) -> None:
    q, a = base.fund_quarterly, base.announcements
    keep_q = ~((q["gvkey"] == "G101") & (q["datadate"] > pd.Timestamp("1999-12-31")))
    keep_a = ~((a["gvkey"] == "G101") & (a["datadate"] > pd.Timestamp("1999-12-31")))
    for rdq, valid in (("2000-01-28", True), ("2000-01-27", False)):
        quarterly = edit(q[keep_q], quarter_mask(q, 101, "1999-12-31")[keep_q], rdq=pd.Timestamp(rdq),
                         known_date=pd.Timestamp(rdq))
        announcements = edit(a[keep_a], quarter_mask(a, 101, "1999-12-31")[keep_a], rdq=pd.Timestamp(rdq))
        got = at_r(replace(base, fund_quarterly=quarterly, announcements=announcements))
        for s in ("S2", "S3"):
            assert isinstance(got[s], float) if valid else got[s] == "stale"


def test_max_age_ibes(base: sig.SignalInputs) -> None:
    ibes = base.ibes
    keep = ~((ibes["ticker"] == "T101") & (ibes["statpers"] > pd.Timestamp("2000-05-31"))
             & (ibes["statpers"] != pd.Timestamp("2000-08-15")))
    may = ibes_mask(base, 101, "2000-05-15")[keep]
    for statpers, valid in (("2000-05-28", True), ("2000-05-27", False)):
        got = at_r(replace(base, ibes=edit(ibes[keep], may, statpers=pd.Timestamp(statpers))))["S1"]
        assert isinstance(got, float) if valid else got == "stale"


def test_absent_anchor_row_is_never_filled(base: sig.SignalInputs) -> None:
    inputs = hand_inputs(base)
    gone = inputs.daily[~daily_mask(base, 101, A)]
    got = at_r(replace(inputs, daily=gone))
    assert got["S7"] == "no_market_data" and got["S8"] == "no_market_data"
    nan = edit(inputs.daily, daily_mask(base, 101, A), prc=np.nan, shrout=np.nan)
    got = at_r(replace(inputs, daily=nan))
    assert got["S7"] == "missing_item" and got["S8"] == "missing_item"
    assert at_r(replace(inputs, daily=inputs.daily[~daily_mask(base, 101, A12)]))["S7"] == "no_market_data"
    young = inputs.daily[~((inputs.daily["permno"] == 101) & (inputs.daily["date"] <= A12))]
    assert at_r(replace(inputs, daily=young))["S7"] == "short_history"
    may = daily_mask(base, 101, "2000-05-31")
    two = 3 * (0.0 / 50.0 + 0.1 / 40.0) / 2
    assert at_r(replace(inputs, daily=inputs.daily[~may]))["S1"] == pytest.approx(two, rel=1e-12)
    assert at_r(replace(inputs, daily=edit(inputs.daily, may, prc=np.nan)))["S1"] == pytest.approx(two, rel=1e-12)
    day = pd.Timestamp("2001-06-29")
    near = sig.build_signals(replace(base, daily=base.daily[~daily_mask(base, 105, "2001-05-31")]),
                             pd.DatetimeIndex([day]))
    assert near["reasons"]["S7"].loc[day, 105] == "no_market_data"
    assert near["reasons"]["S8"].loc[day, 105] == "no_market_data"


def test_s1_split_factor_maximum_age(base: sig.SignalInputs) -> None:
    inputs = hand_inputs(base)
    two = 3 * (0.0 / 50.0 + 0.2 / 20.0) / 2
    for last_row, expected in (("2000-02-15", S1_HAND), ("2000-02-14", two)):
        gone = (inputs.daily["permno"] == 101) & (inputs.daily["date"] > pd.Timestamp(last_row)) \
            & (inputs.daily["date"] <= pd.Timestamp("2000-03-15"))
        assert at_r(replace(inputs, daily=inputs.daily[~gone]))["S1"] == pytest.approx(expected, rel=1e-12)


def test_ambiguous_link_blanks_only_that_member(base: sig.SignalInputs, base_result: dict) -> None:
    extra = pd.DataFrame({"gvkey": ["G999"], "permno": [102], "linkdt": [pd.Timestamp("2000-01-03")],
                          "linkenddt": [pd.NaT]}).astype({"linkenddt": "datetime64[ns]"})
    result = sig.build_signals(replace(base, link=pd.concat([base.link, extra], ignore_index=True)), REBALANCES)
    later = REBALANCES[REBALANCES > pd.Timestamp("2000-01-04")]
    for s in ("S2", "S3", "S4", "S5", "S6", "S8"):
        assert (result["reasons"][s].loc[later, 102] == "ambiguous_link").all()
        assert result["values"][s].loc[later, 102].isna().all()
    for s in sig.SIGNAL_IDS:
        others = [p for p in PERMNOS if p != 102]
        assert_frame_equal(result["values"][s][others], base_result["values"][s][others], check_exact=True)
        if s in ("S1", "S7"):
            assert_frame_equal(result["values"][s], base_result["values"][s], check_exact=True)


def test_one_gvkey_on_two_permnos_and_no_link(base: sig.SignalInputs) -> None:
    link = base.link.copy()
    link.loc[link["permno"] == 104, "gvkey"] = "G103"
    got = at_r(replace(base, link=link), permno=103)
    assert all(got[s] == "ambiguous_link" for s in ("S2", "S3", "S4", "S5", "S6", "S8"))
    assert at_r(replace(base, link=link), permno=104)["S4"] == "ambiguous_link"
    got = at_r(replace(base, link=base.link[base.link["permno"] != 104]), permno=104)
    assert all(got[s] == "no_link" for s in ("S2", "S3", "S4", "S5", "S6", "S8"))
    assert isinstance(got["S1"], float) and isinstance(got["S7"], float)


def ibes_row(ticker_: str, permno: int, sdate: str, edate: str | None = None, score: int = 0) -> pd.DataFrame:
    return pd.DataFrame({"ticker": [ticker_], "permno": [permno], "sdate": [pd.Timestamp(sdate)],
                         "edate": [pd.Timestamp(edate) if edate else pd.NaT], "score": [score]}).astype(
        {"edate": "datetime64[ns]"})


def test_ibes_link_score_and_ambiguity(base: sig.SignalInputs, base_result: dict) -> None:
    others = [p for p in PERMNOS if p != 102]
    weak = edit(base.ibes_link, base.ibes_link["permno"] == 102, score=2)
    result = sig.build_signals(replace(base, ibes_link=weak), REBALANCES)
    assert (result["reasons"]["S1"][102] == "no_link").all()
    assert_frame_equal(result["values"]["S1"][others], base_result["values"]["S1"][others], check_exact=True)
    for s in sig.SIGNAL_IDS[1:]:
        assert_frame_equal(result["values"][s], base_result["values"][s], check_exact=True)
    accepted = edit(base.ibes_link, base.ibes_link["permno"] == 102, score=1)
    assert_frame_equal(sig.build_signals(replace(base, ibes_link=accepted), REBALANCES)["values"]["S1"],
                       base_result["values"]["S1"], check_exact=True)
    shared = pd.concat([base.ibes_link, ibes_row("T103", 104, "1990-01-01")], ignore_index=True)
    assert at_r(replace(base, ibes_link=shared), permno=103)["S1"] == "ambiguous_link"
    assert at_r(replace(base, ibes_link=shared), permno=104)["S1"] == "ambiguous_link"
    two = pd.concat([base.ibes_link, ibes_row("T999", 103, "1990-01-01")], ignore_index=True)
    assert at_r(replace(base, ibes_link=two), permno=103)["S1"] == "ambiguous_link"
    adjacent = pd.concat([edit(base.ibes_link, base.ibes_link["permno"] == 103, edate=pd.Timestamp("2000-06-10")),
                          ibes_row("T999", 103, "2000-06-11")], ignore_index=True)
    june = ibes_mask(base, 103, "2000-06-15")
    rows = pd.concat([edit(base.ibes, june, statpers=pd.Timestamp("2000-06-05")),
                      base.ibes[june].assign(ticker="T999", statpers=pd.Timestamp("2000-06-20"))], ignore_index=True)
    one = pd.concat([edit(base.ibes, june, statpers=pd.Timestamp("2000-06-05"))], ignore_index=True)
    assert at_r(replace(base, ibes_link=adjacent, ibes=one), permno=103)["S1"] == at_r(base, permno=103)["S1"]
    assert at_r(replace(base, ibes_link=adjacent, ibes=rows), permno=103)["S1"] != at_r(base, permno=103)["S1"]
    again = pd.concat([base.ibes_link, ibes_row("T103", 103, "1999-01-04")], ignore_index=True)
    assert at_r(replace(base, ibes_link=again), permno=103) == at_r(base, permno=103)
    assert at_r(replace(base, ibes_link=base.ibes_link[base.ibes_link["permno"] != 104]), permno=104)["S1"] \
        == "no_link"
    ended = edit(base.ibes_link, base.ibes_link["permno"] == 104, edate=pd.Timestamp("2000-04-30"))
    assert at_r(replace(base, ibes_link=ended), permno=104)["S1"] == "stale"


def test_ibes_ticker_reuse_never_crosses_permnos(base: sig.SignalInputs) -> None:
    inputs = hand_inputs(base)
    link = edit(inputs.ibes_link, inputs.ibes_link["permno"].isin([101, 102]), edate=pd.Timestamp("2000-04-30"))
    link = pd.concat([link, ibes_row("T101", 102, "2000-05-01")], ignore_index=True)
    reused = replace(inputs, ibes_link=link)
    got = at_r(reused, permno=102)
    assert isinstance(got["S1"], float)
    old = edit(inputs.ibes, ibes_mask(base, 101, "2000-03-15"), meanest=200.0)
    assert at_r(replace(reused, ibes=old), permno=102)["S1"] == got["S1"]
    new = edit(inputs.ibes, ibes_mask(base, 101, "2000-05-15"), meanest=200.0)
    assert at_r(replace(reused, ibes=new), permno=102)["S1"] != got["S1"]
    assert at_r(reused, permno=101)["S1"] == "stale"


def test_future_weekend_estimate_must_not_change_s1(base: sig.SignalInputs) -> None:
    inputs = hand_inputs(base)
    for end, start, source, added, r, later in (
            ("2000-04-28", "2000-04-29", "2000-04-15", "2000-04-29", "2000-05-01", "2000-06-01"),
            ("2000-06-29", "2000-06-30", "2000-06-15", "2000-06-30", "2000-07-03", "2000-08-01")):
        link = edit(inputs.ibes_link, inputs.ibes_link["permno"] == 101, edate=pd.Timestamp(end))
        world = replace(inputs, ibes_link=pd.concat([link, ibes_row("NEW101", 101, start)], ignore_index=True))
        row = inputs.ibes[ibes_mask(base, 101, source)].assign(ticker="NEW101", statpers=pd.Timestamp(added))
        future = replace(world, ibes=pd.concat([world.ibes, row], ignore_index=True))
        days = pd.DatetimeIndex([r, later])
        got, expected = sig.build_signals(future, days), sig.build_signals(world, days)
        assert isinstance(expected["values"]["S1"].loc[r, 101], float)
        assert got["values"]["S1"].loc[r, 101] == expected["values"]["S1"].loc[r, 101]
        assert got["values"]["S1"].loc[later, 101] != expected["values"]["S1"].loc[later, 101]


def test_s1_link_label_reads_only_links_started_by_t(base: sig.SignalInputs, base_result: dict) -> None:
    none = replace(base, ibes_link=base.ibes_link[base.ibes_link["permno"] != 104])
    upto = REBALANCES[REBALANCES <= R]
    before = sig.build_signals(none, REBALANCES)["reasons"]["S1"]
    assert (before.loc[upto, 104] == "no_link").all()
    late = replace(none, ibes_link=pd.concat([none.ibes_link, ibes_row("T104", 104, "2001-06-01")],
                                             ignore_index=True))
    after = sig.build_signals(late, REBALANCES)["reasons"]["S1"]
    assert_frame_equal(after.loc[upto], before.loc[upto])
    assert (after.loc[REBALANCES >= pd.Timestamp("2001-06-01"), 104] != "no_link").all()


def test_link_dates_bound_the_join(base: sig.SignalInputs) -> None:
    for start, linked in (("2000-07-28", True), ("2000-07-29", False)):
        link = edit(base.link, base.link["permno"] == 101, linkdt=pd.Timestamp(start))
        assert (at_r(replace(base, link=link))["S4"] != "no_link") == linked
    for end, linked in (("2000-07-28", True), ("2000-07-27", False)):
        link = edit(base.link, base.link["permno"] == 101, linkenddt=pd.Timestamp(end))
        assert (at_r(replace(base, link=link))["S4"] != "no_link") == linked


def test_backfilled_history_is_short(base: sig.SignalInputs) -> None:
    old = (base.fund_annual["gvkey"] == "G103") & (base.fund_annual["datadate"] < pd.Timestamp("1999-12-31"))
    annual = edit(base.fund_annual, old, known_date=pd.Timestamp("2001-01-02"))
    got = at_r(replace(base, fund_annual=annual), permno=103)
    assert all(got[s] == "short_history" for s in ("S4", "S5", "S6", "S8"))
    assert at_r(replace(base, fund_annual=base.fund_annual[~old]), permno=103)["S4"] == "short_history"


def test_boundary_s7_lag_is_twelve_months(base: sig.SignalInputs) -> None:
    inputs = hand_inputs(base)
    for day, shares in (("1999-07-30", 1050.0), ("1999-05-28", 900.0)):
        inputs = replace(inputs, daily=edit(inputs.daily, daily_mask(base, 101, day), shrout=shares))
    assert at_r(inputs)["S7"] == pytest.approx(math.log(1.1), rel=1e-12)


def test_boundary_s2_needs_six_valid_differences(base: sig.SignalInputs) -> None:
    inputs = hand_inputs(base)
    q = inputs.fund_quarterly
    for datadate in ("1997-03-31", "1997-06-30"):
        q = edit(q, quarter_mask(q, 101, datadate), epspxq=np.nan)
    assert at_r(replace(inputs, fund_quarterly=q))["S2"] == pytest.approx(
        0.1 / statistics.stdev([0.03, 0.04, 0.05, 0.06, 0.07, 0.08]), rel=1e-12)
    q = edit(q, quarter_mask(q, 101, "1997-09-30"), epspxq=np.nan)
    assert at_r(replace(inputs, fund_quarterly=q))["S2"] == "short_history"


def test_boundary_s2_backfill_of_eight_quarters(base: sig.SignalInputs) -> None:
    """With q's EPS missing, eight known quarters give missing_item and seven give short_history.

    The six-difference rule needs at least 11 quarters for a value, so only the reason can show this rule.
    """
    q = base.fund_quarterly
    g101 = q["gvkey"] == "G101"
    for first, expected in (("1998-06-30", "missing_item"), ("1998-09-30", "short_history")):
        kept = q[~(g101 & (q["datadate"] < pd.Timestamp(first)))]
        kept = edit(kept, quarter_mask(kept, 101, "2000-03-31"), epspxq=np.nan)
        assert at_r(replace(base, fund_quarterly=kept))["S2"] == expected


def test_boundary_s3_backfill_of_eight_announcements(base: sig.SignalInputs) -> None:
    a = base.announcements
    g101 = a["gvkey"] == "G101"
    for first, valid in (("1998-09-30", True), ("1998-12-31", False)):
        kept = a[~(g101 & (a["datadate"] < pd.Timestamp(first)))]
        got = at_r(replace(base, announcements=kept))["S3"]
        assert isinstance(got, float) if valid else got == "short_history"


def test_boundary_annual_lag_must_be_known(base: sig.SignalInputs) -> None:
    annual = edit(base.fund_annual, annual_mask(base, 101, "1998-12-31"), known_date=pd.Timestamp("2001-01-02"))
    got = at_r(replace(base, fund_annual=annual))
    assert got["S5"] == "short_history" and got["S6"] == "short_history" and isinstance(got["S4"], float)


def test_s8_market_data_before_book_equity(base: sig.SignalInputs) -> None:
    inputs = hand_inputs(base)
    annual = edit(inputs.fund_annual, annual_mask(base, 101, "1999-12-31"), seq=2.0, txditc=0.0)
    gone = inputs.daily[~daily_mask(base, 101, A)]
    assert at_r(replace(inputs, fund_annual=annual, daily=gone))["S8"] == "no_market_data"
    blank = edit(inputs.fund_annual, annual_mask(base, 101, "1999-12-31"), pstkrv=np.nan, pstkl=np.nan, pstk=np.nan)
    assert at_r(replace(inputs, fund_annual=blank, daily=gone))["S8"] == "missing_item"


def test_annual_value_waits_six_months_after_fiscal_end(base: sig.SignalInputs) -> None:
    days = pd.DatetimeIndex(["2000-06-30", "2000-07-03"])
    s6 = sig.build_signals(base, days)["values"]["S6"][101]
    at = base.fund_annual.set_index(["gvkey", "datadate"])["at"]
    assert s6.iloc[0] == at[("G101", pd.Timestamp("1998-12-31"))] / at[("G101", pd.Timestamp("1997-12-31"))] - 1
    assert s6.iloc[1] == at[("G101", pd.Timestamp("1999-12-31"))] / at[("G101", pd.Timestamp("1998-12-31"))] - 1


def test_missing_index_return_gives_no_market_data(base: sig.SignalInputs) -> None:
    inputs = hand_inputs(base)
    day = inputs.index_daily["date"] == pd.Timestamp("2000-07-25")
    assert at_r(replace(inputs, index_daily=edit(inputs.index_daily, day, ret=np.nan)))["S3"] == "no_market_data"
    assert at_r(replace(inputs, index_daily=inputs.index_daily[~day]))["S3"] == "no_market_data"
    daily = edit(inputs.daily, daily_mask(base, 104, "2000-07-25"), ret=np.nan)
    assert at_r(replace(inputs, daily=daily))["S3"] == at_r(inputs)["S3"]
    assert at_r(replace(inputs, daily=daily), permno=104)["S3"] == "no_market_data"


def coverage_panels(invalid: dict[pd.Timestamp, int], members: int = 10, start: str = "1990-01-31",
                    end: str = "1992-12-31") -> tuple[pd.DataFrame, pd.DataFrame]:
    index = pd.DatetimeIndex(pd.date_range(start, end, freq="ME"), name="date")
    member = pd.DataFrame(True, index=index, columns=range(members))
    reasons = pd.DataFrame(None, index=index, columns=range(members), dtype=object)
    for date, n in invalid.items():
        reasons.loc[date, list(range(n))] = "stale"
    return reasons, member


def test_real_start_at_the_80_percent_boundary() -> None:
    year = {d: 2 for d in pd.date_range("1990-01-31", "1990-12-31", freq="ME")}   # exactly 80 percent valid
    assert sig.real_start(*coverage_panels(year)) == 1990
    year[pd.Timestamp("1990-06-30")] = 3
    assert sig.real_start(*coverage_panels(year)) == 1991
    year[pd.Timestamp("1992-12-31")] = 3
    assert sig.real_start(*coverage_panels(year)) is None
    assert sig.real_start(*coverage_panels({pd.Timestamp("1991-03-31"): 3})) == 1992
    reasons, members = coverage_panels({})
    assert sig.real_start(reasons, members) == 1990
    members.loc[pd.Timestamp("1990-05-31")] = False
    assert sig.real_start(reasons, members) == 1991
    reasons, members = coverage_panels({d: 2 for d in pd.date_range("1990-01-31", "1992-12-31", freq="ME")}, 15)
    members[[10, 11, 12, 13, 14]] = False
    assert sig.real_start(reasons, members) == 1990


def test_real_start_needs_complete_years() -> None:
    def start(drop: list[str], first: str = "1990-01-31", last: str = "1992-12-31") -> int | None:
        reasons, members = coverage_panels({}, start=first, end=last)
        keep = ~reasons.index.isin(pd.DatetimeIndex(drop))
        return sig.real_start(reasons[keep], members[keep])

    assert start([]) == 1990
    assert start([], first="1989-07-31") == 1990
    assert start(["1990-06-30"]) == 1991
    assert start([str(d.date()) for d in pd.date_range("1991-01-31", "1991-12-31", freq="ME")]) == 1992
    assert start([], last="1992-11-30") is None
    assert start([], first="1990-01-31", last="1990-12-31") == 1990
    assert start([], first="1990-02-28", last="1990-12-31") is None


@pytest.mark.parametrize(("change", "reason"), [
    (lambda i: replace(i, daily=i.daily.drop(columns="cfacshr")), "schema_column_missing"),
    (lambda i: replace(i, fund_quarterly=i.fund_quarterly.drop(columns="rdq")), "schema_column_missing"),
    (lambda i: replace(i, daily=pd.concat([i.daily, i.daily.iloc[[5]]], ignore_index=True)), "duplicate_key"),
    (lambda i: replace(i, fund_annual=pd.concat([i.fund_annual, i.fund_annual.iloc[[3]]], ignore_index=True)),
     "duplicate_key"),
    (lambda i: replace(i, fund_annual=edit(i.fund_annual, i.fund_annual.index == 4,
                                           known_date=pd.Timestamp("1990-01-01"))), "known_before_datadate"),
    (lambda i: replace(i, fund_quarterly=edit(i.fund_quarterly, i.fund_quarterly.index == 4,
                                              known_date=pd.Timestamp("1990-01-01"))), "known_before_datadate"),
    (lambda i: replace(i, daily=edit(i.daily, i.daily.index == 9, prc=-3.0)), "schema_value_invalid"),
    (lambda i: replace(i, daily=edit(i.daily, i.daily.index == 9, ret=np.inf)), "schema_value_invalid"),
    (lambda i: replace(i, ibes=pd.concat([i.ibes, i.ibes.iloc[[7]].assign(
        statpers=i.ibes["statpers"].iloc[7] + pd.Timedelta(days=1))], ignore_index=True)), "duplicate_key"),
    (lambda i: replace(i, members=pd.concat([i.members, i.members.iloc[[0]].assign(
        start=pd.Timestamp("1999-01-04"))], ignore_index=True)), "spell_invalid"),
    (lambda i: replace(i, link=i.link.assign(gvkey=[None, "G102", "G103", "G104", "G105"])), "schema_key_missing"),
    (lambda i: replace(i, announcements=i.announcements.drop(columns="fqtr")), "schema_column_missing"),
    (lambda i: replace(i, index_daily=i.index_daily.drop(columns="ret")), "schema_column_missing"),
    (lambda i: replace(i, ibes_link=i.ibes_link.drop(columns="score")), "schema_column_missing"),
    (lambda i: replace(i, fund_quarterly=i.fund_quarterly.drop(columns="ajexq")), "schema_column_missing"),
    (lambda i: replace(i, index_daily=pd.concat([i.index_daily, i.index_daily.iloc[[3]]], ignore_index=True)),
     "duplicate_key"),
    (lambda i: replace(i, ibes_link=edit(i.ibes_link, i.ibes_link.index == 2, edate=pd.Timestamp("1989-01-01"))),
     "link_invalid"),
    (lambda i: replace(i, ibes=i.ibes.assign(fpi=1.0)), "schema_value_invalid"),
    (lambda i: replace(i, ibes=i.ibes.assign(fpi=1)), "schema_value_invalid"),
    (lambda i: replace(i, index_daily=edit(i.index_daily, i.index_daily.index == 5, date=pd.Timestamp("1995-01-07"))),
     "schema_date_invalid"),
    (lambda i: replace(i, index_daily=i.index_daily.assign(indno=1000500)), "schema_value_invalid"),
    (lambda i: replace(i, fund_annual=edit(i.fund_annual, i.fund_annual.index == 4, fyear=1995)),
     "fiscal_key_invalid"),
    (lambda i: replace(i, fund_quarterly=edit(i.fund_quarterly, i.fund_quarterly.index == 4, fqtr=5)),
     "fiscal_key_invalid"),
    (lambda i: replace(i, announcements=i.announcements.assign(
        fyearq=i.announcements["fyearq"].astype(float).where(i.announcements.index != 4, 1993.5))),
     "fiscal_key_invalid"),
])
def test_schema_violations_refuse(base: sig.SignalInputs, change, reason: str) -> None:
    with pytest.raises(RunnerStop) as stop:
        sig.build_signals(change(base), REBALANCES[:2])
    assert stop.value.reason == reason


def test_rebalance_rows_must_be_calendar_rows(base: sig.SignalInputs) -> None:
    for days in (pd.DatetimeIndex(["2000-07-29"]), pd.DatetimeIndex([CAL[0]]),
                 pd.DatetimeIndex(["2000-07-31", "2000-06-30"])):
        with pytest.raises(RunnerStop) as stop:
            sig.build_signals(base, days)
        assert stop.value.reason == "rebalance_invalid"
