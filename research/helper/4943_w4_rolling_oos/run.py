#!/usr/bin/env python3
"""HELPER 4943: W4 frozen rule rolling OOS, train 2y / test 6m (continuation of 4933).

Frozen W4 (identical to 4923/4924): t-1 limit-up approx ret_c>=9.8%, t-2/t-3 no
limit-up, pos60(t-1)<=0.5 (60d close range position, NaN dropped), entry-day
open gap in [-4%,-3%], entry isST==0 (missing fail-closed), entry open>=3;
buy t open, sell t+1 close, limit-down approx deferral <=5 trading days.
No tuning, no window picking: first train window anchored at first data date
(2023-12-12), train=2 calendar years, test=6 calendar months, step=6 months
(non-overlapping tests), all windows reported incl. final partial window.
Train windows are report-only (rule frozen, nothing fitted/switched).
Basket terminal: entry-day equal-weight mean compounded daily (4923/4924
口径; overlapping holds imply fund-reuse assumption, not single-slot proof).
Costs 0.25/0.5/1% per trade: net=(1+gross)*(1-cost)-1.
Control: same-day eligible (isST==0, open>=3) main-board equal-weight gross
open t -> close t+1, signal-weighted (4924 approx口径, gross vs net noted).
Data: ~/workspace/data-3y main-board daily to 2026-12-15; isST missing
2026-12-09..15 fail-closed. Delisted completeness UNVERIFIED (4924).
formal_pass=0: W4 already decayed in 2026 + split-half failed earlier;
this item cannot revive it. Trials=1 frozen rule x rolling windows (eval).
"""
import hashlib
import numpy as np
import pandas as pd
from pathlib import Path
from dateutil.relativedelta import relativedelta

DATA = Path.home() / "workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
COSTS = [0.0025, 0.005, 0.01]
H = 1

print("sha256", hashlib.sha256(DATA.read_bytes()).hexdigest())
df = pd.read_csv(DATA, dtype={"code": str}, parse_dates=["date"],
                 usecols=["date", "code", "open", "close", "prev_close", "isST"])
print(f"rows={len(df)} codes={df.code.nunique()} {df.date.min().date()}..{df.date.max().date()} "
      f"isST_missing={int(df.isST.isna().sum())}")
df = df.sort_values(["code", "date"]).reset_index(drop=True)
g = df.groupby("code", sort=False)
df["ret_c"] = df.close / df.prev_close - 1
df["limit"] = df.ret_c >= 0.098
df["limit_dn"] = df.ret_c <= -0.098
roll = g["close"].rolling(60, min_periods=60)
mn = roll.min().reset_index(level=0, drop=True)
mx = roll.max().reset_index(level=0, drop=True)
df["pos60"] = (df.close - mn) / (mx - mn)
for k in (1, 2, 3):
    df[f"limit_m{k}"] = g["limit"].shift(k)
df["pos60_m1"] = g["pos60"].shift(1)
df["gap"] = df.open / df.prev_close - 1
df["pos_in_code"] = g.cumcount()

steps = [
    ("all_rows", pd.Series(True, index=df.index)),
    ("t-1_limit_approx>=9.8%", df.limit_m1 == True),   # noqa: E712
    ("t-2_no_limit", df.limit_m2 == False),            # noqa: E712
    ("t-3_no_limit", df.limit_m3 == False),            # noqa: E712
    ("pos60_t-1<=0.5(NaN dropped)", df.pos60_m1 <= 0.5),
    ("gap_in[-4%,-3%]", df.gap.between(-0.04, -0.03)),
    ("entry_isST==0(missing fail-closed)", df.isST == 0),
    ("entry_open>=3", df.open >= 3),
]
mask = pd.Series(True, index=df.index)
for name, cond in steps:
    mask &= cond.fillna(False)
    print(f"funnel {name}: {int(mask.sum())}")
sig = df[mask].copy()
print(f"FINAL={len(sig)} signal_days={sig.date.nunique()} distinct_codes={sig.code.nunique()} "
      f"entry_range={sig.date.min().date()}..{sig.date.max().date()}")
assert len(sig) == 111, f"FINAL {len(sig)} != 111 (4923/4924 frozen anchor)"

starts, lens = {}, {}
for code, sub in df.groupby("code", sort=False):
    starts[code] = sub.index[0]
    lens[code] = len(sub)
close = df.close.to_numpy()
ldn = df.limit_dn.to_numpy()
dates = df.date.to_numpy()

rows, deferrals, drops, deferred_trades = [], 0, 0, 0
for r in sig.itertuples():
    s, p, j, ext = starts[r.code], r.pos_in_code, r.pos_in_code + H, 0
    while True:
        if j >= lens[r.code]:
            drops += 1
            break
        if ldn[s + j] and ext < 5:
            ext += 1
            j += 1
            continue
        if ldn[s + j]:
            drops += 1
            break
        deferrals += ext
        deferred_trades += int(ext > 0)
        rows.append(dict(date=r.date, code=r.code, open=r.open,
                         exit_close=close[s + j], exit_date=pd.Timestamp(dates[s + j]),
                         defer=ext, gross=close[s + j] / r.open - 1))
        break
tr = pd.DataFrame(rows)
for c in COSTS:
    tr[f"net_{c}"] = (1 + tr.gross) * (1 - c) - 1
print(f"trades_with_exit={len(tr)} deferral_days={deferrals} deferred_trades={deferred_trades} drops={drops}")
assert len(tr) == 111 and drops == 0

# control: eligible same-day gross open t -> close t+1 (4924 approx)
df["close_p1"] = g["close"].shift(-1)
elig = df[(df.isST == 0) & (df.open >= 3) & df.close_p1.notna()].copy()
elig["gross_ctrl"] = elig.close_p1 / elig.open - 1
ctrl_day = elig.groupby("date").gross_ctrl.mean()


def terminal(x):
    x = np.asarray(x, dtype=float)
    return float(np.prod(1 + x)) if len(x) else float("nan")


def maxdd(x):
    x = np.asarray(x, dtype=float)
    if not len(x):
        return float("nan")
    eq = np.cumprod(1 + x)
    return float((eq / np.maximum.accumulate(eq) - 1).min())


def weekly_t(day):
    """day: DataFrame with date + net_0.005 (entry-day basket). ISO-week mean t."""
    if not len(day):
        return float("nan"), 0, float("nan")
    iso = day.date.dt.isocalendar()
    wk = iso.year.astype(str) + "-" + iso.week.astype(str).str.zfill(2)
    w = day.groupby(wk)["net_0.005"].mean()
    if len(w) < 2 or w.std(ddof=1) == 0:
        return float("nan"), len(w), float(w.mean())
    return float(w.mean() / (w.std(ddof=1) / np.sqrt(len(w)))), len(w), float(w.mean())


def describe(label, sub):
    """sub: trades subset. Prints one block; returns dict."""
    day = sub.groupby("date")[[f"net_{c}" for c in COSTS]].mean().reset_index()
    r = sub["net_0.005"]
    wt, nw, wm = weekly_t(day)
    if len(sub):
        cd = np.array([ctrl_day.get(d, np.nan) for d in day.date])
        wts = sub.groupby("date").size().values.astype(float)
        ok = np.isfinite(cd)
        ctrl = float(np.average(cd[ok], weights=wts[ok])) if ok.any() else float("nan")
    else:
        ctrl = float("nan")
    print(f"[{label}] n_trades={len(sub)} n_days={len(day)} "
          f"range={sub.date.min().date() if len(sub) else 'NA'}..{sub.date.max().date() if len(sub) else 'NA'}")
    print("  terminal " + " ".join(f"cost{c*100:g}%={terminal(day[f'net_{c}']):.4f}" for c in COSTS)
          + f" maxDD@0.5%={maxdd(day['net_0.005']):.4f}")
    if len(sub):
        print(f"  per_trade@0.5% mean={r.mean():+.4f} median={r.median():+.4f} "
              f"p10={r.quantile(0.1):+.4f} p90={r.quantile(0.9):+.4f} win={float((r > 0).mean()):.4f}")
    print(f"  weekly_t@0.5%={wt:.3f} n_weeks={nw} weekly_mean={wm:+.4f}")
    print(f"  control_mean_gross_signal_weighted={ctrl:+.4f} (gross, no deferral; approx vs net basket)")
    return dict(n=len(sub), days=len(day), day=day, wt=wt, nw=nw, ctrl=ctrl,
                term={c: terminal(day[f"net_{c}"]) for c in COSTS})


# full-sample anchor (must match 4923/4924)
describe("FULL anchor 111", tr)

# rolling windows: anchor first train at first data date; train 2y, test 6m, step 6m
d0 = df.date.min()
data_end = df.date.max()
print(f"\nrolling anchor: first_train_start={d0.date()} train=2y test=6m step=6m data_end={data_end.date()}")
windows = []
k = 0
while True:
    train_start = d0 + relativedelta(months=6 * k)
    train_end = train_start + relativedelta(years=2)      # exclusive
    test_start = train_end
    test_end = test_start + relativedelta(months=6)       # exclusive
    if test_start > data_end:
        break
    windows.append((train_start, train_end, test_start, test_end))
    k += 1
print(f"n_windows={len(windows)} (all reported, none picked; last test may be partial vs data_end)")

test_parts = []
for i, (trs, tre, tes, tee) in enumerate(windows, 1):
    partial = " PARTIAL(test_end>data_end)" if tee - pd.Timedelta(days=1) > data_end else ""
    print(f"\n== window {i}: train {trs.date()}..{(tre - pd.Timedelta(days=1)).date()} "
          f"| test {tes.date()}..{(tee - pd.Timedelta(days=1)).date()}{partial} ==")
    describe(f"W{i} train(report-only)", tr[(tr.date >= trs) & (tr.date < tre)])
    sub = tr[(tr.date >= tes) & (tr.date < tee)]
    describe(f"W{i} TEST", sub)
    test_parts.append(sub)

stitched = pd.concat(test_parts).sort_values("date") if test_parts else tr.iloc[0:0]
print("\n== stitched TEST (non-overlapping tests concatenated) ==")
st = describe("STITCHED TEST", stitched)
# two segments of stitched test: first window vs rest (= window1 vs window2 here)
if len(windows) >= 2:
    describe("STITCHED seg window1", test_parts[0])
    describe("STITCHED seg window2+", pd.concat(test_parts[1:]))
# per-year within stitched test
for y in sorted(stitched.date.dt.year.unique()):
    describe(f"STITCHED year {y}", stitched[stitched.date.dt.year == y])

# code last-digit odd/even split-half on stitched test (descriptive; not a pass claim)
print("\n== split-half code last digit (stitched test, descriptive only) ==")
last_digit = stitched.code.str[-1].astype(int)
describe("odd half", stitched[last_digit % 2 == 1])
describe("even half", stitched[last_digit % 2 == 0])

print("\ntrials=1 frozen rule x rolling windows (evaluation, no parameter search, no window picking)")
print("unverified: true seal (9.8% approx), delisted completeness, auction executability")
print("formal_pass=0")
