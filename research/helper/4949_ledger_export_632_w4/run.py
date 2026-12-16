#!/usr/bin/env python3
"""HELPER 4949: 632/W4 per-trade ledger export layer (continuation of 4944).

Schema (4944/4948 fixed 9 fields):
candidate_id,code,signal_date,entry_date,entry_price,exit_date,exit_price,net_ret,status_label
status_label enum (4944): closed/deferred_exit (+sealed_unfilled/suspended/paper_open unused here).

W4: signal/entry/exit logic copied verbatim from 4943 run.py (frozen rule:
t-1 limit-up approx ret_c>=9.8%, t-2/t-3 no limit-up, pos60(t-1)<=0.5,
gap in [-4%,-3%], entry isST==0 fail-closed, open>=3; buy t open,
sell t+1 close, limit-down approx deferral <=5d). signal_date = t-1 trading
day of that code. net_ret cost 0.5% multiplicative: (1+gross)*(1-0.005)-1
(4943 口径). Anchor assert FINAL=111.
Data: ~/workspace/data-3y main-board daily to 2026-12-15 (4943 file).

632: signal + build(hold=5) logic copied verbatim from
~/workspace/18w-work/632_bidincseq_lowcold.py (A_hold5 primary grid only;
no basket/evaluate, no tuning, original JSON not overwritten).
signal_date = entry_date (buy signal_date open, per original comment).
net_ret = r - 0.005 additive (original event 口径 rs=r-COST; basket used
1+f*(r-COST) with lot fraction f, NOT in 9-field schema -> slot_weight gap).
Anchors asserted vs 632 JSON: funnel signal=49, A_hold5 event n=35,
skips st_en=6/lowprice=8, mean_net/med_net/hit rounded match.
SHA gates from original script kept.

Export only; no new backtest claim, no regime split. formal_pass=0.
"""
import csv
import datetime as dt
import glob
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

OUT = Path(__file__).resolve().parent
FIELDS = ["candidate_id", "code", "signal_date", "entry_date", "entry_price",
          "exit_date", "exit_price", "net_ret", "status_label"]


def write_ledger(name, rows):
    rows = sorted(rows, key=lambda r: (r["entry_date"], r["code"]))
    with open(OUT / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    return rows


def summarize(tag, rows):
    net = np.array([r["net_ret"] for r in rows], dtype=float)
    labels = {}
    for r in rows:
        labels[r["status_label"]] = labels.get(r["status_label"], 0) + 1
    print(f"{tag} ledger_rows={len(rows)} status={labels} "
          f"entry_range={rows[0]['entry_date']}..{rows[-1]['entry_date']} "
          f"distinct_codes={len({r['code'] for r in rows})}")
    print(f"{tag} net_ret@0.5% mean={net.mean():+.4f} median={np.median(net):+.4f} "
          f"p10={np.quantile(net, 0.1):+.4f} p90={np.quantile(net, 0.9):+.4f} "
          f"win={float((net > 0).mean()):.4f}")
    assert all(all(r[k] not in ("", None) for k in FIELDS) for r in rows)
    print(f"{tag} 9field_nonempty=OK")


# ---------------------------------------------------------------- W4 (4943)
print("== W4 export (4943 logic) ==")
DATA = Path.home() / "workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
print("w4_data_sha256", hashlib.sha256(DATA.read_bytes()).hexdigest())
df = pd.read_csv(DATA, dtype={"code": str}, parse_dates=["date"],
                 usecols=["date", "code", "open", "close", "prev_close", "isST"])
print(f"w4 rows={len(df)} codes={df.code.nunique()} "
      f"{df.date.min().date()}..{df.date.max().date()} isST_missing={int(df.isST.isna().sum())}")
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
    print(f"w4 funnel {name}: {int(mask.sum())}")
sig = df[mask].copy()
print(f"w4 FINAL={len(sig)} signal_days={sig.date.nunique()} "
      f"distinct_codes={sig.code.nunique()} "
      f"entry_range={sig.date.min().date()}..{sig.date.max().date()}")
assert len(sig) == 111, f"w4 FINAL {len(sig)} != 111 (4943 anchor)"

starts, lens = {}, {}
for code, sub in df.groupby("code", sort=False):
    starts[code] = sub.index[0]
    lens[code] = len(sub)
close = df.close.to_numpy()
ldn = df.limit_dn.to_numpy()
dates = df.date.to_numpy()

w4_rows, deferrals, drops, deferred_trades = [], 0, 0, 0
for r in sig.itertuples():
    s, p, j, ext = starts[r.code], r.pos_in_code, r.pos_in_code + 1, 0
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
        gross = close[s + j] / r.open - 1
        w4_rows.append(dict(
            candidate_id="W4", code=r.code,
            signal_date=str(pd.Timestamp(dates[s + p - 1]).date()),
            entry_date=str(r.date.date()), entry_price=round(float(r.open), 4),
            exit_date=str(pd.Timestamp(dates[s + j]).date()),
            exit_price=round(float(close[s + j]), 4),
            net_ret=round(float((1 + gross) * (1 - 0.005) - 1), 6),
            status_label="deferred_exit" if ext > 0 else "closed"))
        break
print(f"w4 trades_with_exit={len(w4_rows)} deferral_days={deferrals} "
      f"deferred_trades={deferred_trades} drops={drops}")
assert len(w4_rows) == 111 and drops == 0
w4_rows = write_ledger("w4_ledger.csv", w4_rows)
summarize("w4", w4_rows)
print("w4 reconcile: FINAL=111 ledger=111 deferral_days/deferred vs 4943 output (3/2) see report")
print("w4 net口径: (1+gross)*(1-0.005)-1 multiplicative, gross=exit_close/entry_open-1")

# --------------------------------------------------------------- 632 (orig)
print("\n== 632 export (original build(5) logic, A_hold5 only) ==")
WORK = "/home/hatch/workspace/18w-work"
DATA632 = WORK + "/data"
ANN = "/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified"
CAP, COST = 10000.0, 0.005


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


assert sha(f"{DATA632}/cache_full5_v2.npz") == \
    "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605", "cache SHA STOP"
assert sha(f"{WORK}/bs_aligned_v2.npz") == \
    "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf", "bs SHA STOP"
print("632 SHA GATE PASSED")
d = np.load(f"{DATA632}/cache_full5_v2.npz", allow_pickle=False)
O, C, V = d["O"].astype(float), d["C"].astype(float), d["V"].astype(float)
days = [str(x)[:10] for x in d["days"]]
syms = [str(s) for s in d["syms"]]
T, N = C.shape
assert (T, N) == (1500, 3446)
b = np.load(f"{WORK}/bs_aligned_v2.npz", allow_pickle=False)
isST = b["isST"].astype(bool)
assert list(b["days"]) == days and list(b["syms"]) == syms
day_idx = {x: i for i, x in enumerate(days)}
code_idx = {}
for i, s_ in enumerate(syms):
    code_idx.setdefault(s_[-6:], i)
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t])
    Cf[t, m] = Cf[t - 1, m]
R = np.zeros((T, N))
R[1:] = Cf[1:] / Cf[:-1] - 1
R[~np.isfinite(R)] = 0
jdx = np.arange(N)
s = days.index("2021-01-04")
e = days.index("2026-11-30")
print(f"632 panel T={T} N={N} window={days[s]}..{days[e]} sym_sample={syms[:3]}")

rows_ann = []
for f in sorted(glob.glob(f"{ANN}/ann_classified_20??.csv")):
    rows_ann.append(pd.read_csv(f, usecols=["code", "signal_date", "category", "stage", "title"],
                                dtype={"code": str}))
allr = pd.concat(rows_ann, ignore_index=True)
allr["code"] = allr.code.astype(str).str.zfill(6)
allr["signal_date"] = allr.signal_date.astype(str).str[:10]
prior = allr[(allr.category == "contract") & (allr.title.str.contains("中标", na=False)) &
             (~allr.title.str.contains("终止|取消|候选人|预中标|拟中标", na=False))]
pmap = {}
for c, sd in zip(prior.code, prior.signal_date):
    pmap.setdefault(c, []).append(dt.date.fromisoformat(sd))
trig = allr[(allr.category == "increase") & (allr.stage == "plan") &
            (~allr.title.str.contains("终止|取消", na=False))].sort_values(
                ["code", "signal_date"]).drop_duplicates(["code", "signal_date"])
n_raw = len(trig)
seq = []
for _, row in trig.iterrows():
    dd = dt.date.fromisoformat(row.signal_date)
    if any(31 <= (dd - d0).days <= 365 for d0 in pmap.get(row.code, [])):
        seq.append((row.code, row.signal_date))
n_seq = len(seq)
keep, last = [], {}
for c, sd in seq:
    dd = dt.date.fromisoformat(sd)
    if c not in last or (dd - last[c]).days > 180:
        keep.append((c, sd))
        last[c] = dd
n_ctrl_raw = len(keep)
pos60 = np.full((T, N), np.nan)
for j0 in range(0, N, 512):
    w = sliding_window_view(Cf[:, j0:j0 + 512], 60, axis=0)
    mn_ = np.nanmin(w, axis=2)
    mx_ = np.nanmax(w, axis=2)
    pos60[59:, j0:j0 + 512] = np.where(
        mx_ > mn_, (Cf[59:, j0:j0 + 512] - mn_) / np.where(mx_ > mn_, mx_ - mn_, np.nan), np.nan)
inc = np.zeros((T, N), bool)
n_lowcold_drop = n_before = n_mapped = 0
for code, sd in keep:
    if sd not in day_idx or code not in code_idx:
        continue
    t, i = day_idx[sd], code_idx[code]
    n_mapped += 1
    if t < 61 or not (np.isfinite(pos60[t - 1, i]) and pos60[t - 1, i] <= 0.40
                      and Cf[t - 1, i] / Cf[t - 21, i] - 1 <= 0):
        n_lowcold_drop += 1
        continue
    n_before += 1
    inc[t, i] = True
sig632 = inc.copy()
sig632[:s] = False
sig632[e + 1:] = False
funnel = dict(inc_plan_raw=n_raw, sequence=n_seq, dedup=n_ctrl_raw, mapped=n_mapped,
              lowcold_drop=n_lowcold_drop, signal_before_window=n_before,
              signal=int(sig632.sum()), signal_days=int((sig632.sum(1) > 0).sum()))
print("632 FUNNEL", funnel)
sig_days = [t for t in range(s, e + 1) if sig632[t].any()]

_sell = np.isfinite(C) & (R > -0.095)
_next = np.full((T, N), T - 1, dtype=np.int32)
_nxt = np.full(N, T - 1, dtype=np.int32)
for _t in range(T - 1, -1, -1):
    _nxt = np.where(_sell[_t], _t, _nxt)
    _next[_t] = _nxt


def defer(ex):
    ex = np.minimum(_next[np.minimum(ex, T - 1), jdx], np.minimum(ex + 60, T - 1))
    return ex, (ex < T) & np.isfinite(C[ex, jdx]) & (R[ex, jdx] > -0.095)


# build(hold=5) verbatim, plus ledger capture
hold = 5
by, sk = {}, dict(no_open=0, st_en=0, sealed=0, lot0=0, exit_void=0, lowprice=0)
led632 = []
for t in sig_days:
    en, ex_tgt = t, t + hold - 1
    if ex_tgt >= T:
        continue
    sel = np.where(sig632[t])[0]
    if len(sel) == 0:
        continue
    ex_all, ok = defer(np.full(N, ex_tgt, dtype=np.int32))
    lst = []
    for i in sel:
        o = O[en, i]
        if not np.isfinite(o) or o <= 0:
            sk["no_open"] += 1
            continue
        if isST[en, i]:
            sk["st_en"] += 1
            continue
        if Cf[t - 1, i] < 3:
            sk["lowprice"] += 1
            continue
        if o >= 1.095 * Cf[t - 1, i]:
            sk["sealed"] += 1
            continue
        sh = int(CAP // (o * 100)) * 100
        if sh <= 0:
            sk["lot0"] += 1
            continue
        if not ok[i]:
            sk["exit_void"] += 1
            continue
        ex = int(ex_all[i])
        r_gross = float(C[ex, i] / o - 1)
        lst.append(dict(en=int(en), ex=ex, i=int(i), sym=syms[i],
                        f=float(sh * o / CAP), r=r_gross, date=days[t]))
        led632.append(dict(
            candidate_id="632", code=syms[i][-6:],
            signal_date=days[t], entry_date=days[en],
            entry_price=round(float(o), 4),
            exit_date=days[ex], exit_price=round(float(C[ex, i]), 4),
            net_ret=round(r_gross - COST, 6),
            status_label="deferred_exit" if ex > ex_tgt else "closed"))
    if lst:
        by[t] = lst
print(f"632 hold5 buyable={sum(len(v) for v in by.values())} days={len(by)} skips={sk}")
led632 = write_ledger("632_ledger.csv", led632)
summarize("632", led632)
print("632 net口径: r-0.005 additive (orig event rs); basket lot fraction f not in 9-field schema")

# reconcile vs stored 632 JSON (read-only)
ref = json.load(open(f"{WORK}/632_bidincseq_lowcold.json"))
net632 = np.array([r["net_ret"] for r in led632])
recon = dict(
    funnel_match=funnel == ref["funnel"],
    event_n_match=len(led632) == ref["grids"]["A_hold5"]["event"]["n"],
    skips_match=sk == ref["grids"]["A_hold5"]["skips"],
    mean_net_round4=round(float(net632.mean()), 4),
    mean_net_ref=ref["grids"]["A_hold5"]["event"]["mean_net"],
    med_net_round4=round(float(np.median(net632)), 4),
    med_net_ref=ref["grids"]["A_hold5"]["event"]["med_net"],
    hit_round3=round(float((net632 > 0).mean()), 3),
    hit_ref=ref["grids"]["A_hold5"]["event"]["hit"],
)
print("632 reconcile_vs_json", recon)
assert recon["funnel_match"] and recon["event_n_match"] and recon["skips_match"]
assert recon["mean_net_round4"] == recon["mean_net_ref"]
assert recon["med_net_round4"] == recon["med_net_ref"]
assert recon["hit_round3"] == recon["hit_ref"]
print(f"632 count_check signal={funnel['signal']} = ledger {len(led632)} + skips {sum(sk.values())} "
      f"-> {len(led632) + sum(sk.values())}")
assert funnel["signal"] == len(led632) + sum(sk.values())

# combined file for regime-split prep
both = write_ledger("ledger_632_w4.csv", led632 + w4_rows)
print(f"\ncombined ledger_632_w4.csv rows={len(both)} (632={len(led632)} + W4={len(w4_rows)})")
print("gaps: 4944 extra fields gross_ret/cost_rate/slot_weight/isST_entry/sealed_entry NOT in "
      "9-field export (632 f lot-fraction and sealed/ST skip reasons counted above only); "
      "skipped signals (632 st/lowprice) not ledger rows; W4 true seal approx 9.8% unverified; "
      "delisted completeness unverified both")
print("trials=0 new params (export of frozen rules only)")
print("formal_pass=0")
