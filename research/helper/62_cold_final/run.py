#!/usr/bin/env python3
"""Item 62: cold-pool final rule (selected version) + first batch of candidates.
Selected version: D+gate lag1 = version D (8 slots, daily, hold 10d, 0.4/0.2/0.2)
  + market gate (main-board EQW level above its 20d MA on entry day), lag1 T+1 close entry.
Selection basis (v2, 30 seeds, 0.5% cost): highest p10 (2.185), lowest mdd (-0.216),
  no losing year, best rolling-OOS for the gate shape (fixed A+gate cum 1.712 vs fixed A 1.360).
  See 10_cold_v2/results.json + sel_check.txt. This script RE-RUNS the selected version
  standalone (same engine as 10_cold_v2/run.py) so the numbers below are reproduced here,
  then scans the latest signal day for the first paper batch.
Signal day: latest signal day with a non-empty pool, scanned back from 2026-12-09
  (the latest close in data). 2026-12-09 itself has 0 candidates (nearest miss offp 0.222,
  just above the 0.20 cutoff) -> no batch that day; the latest batch is signal 2026-12-08
  (3 candidates), entry 2026-12-09 close (price known from daily_bs / panel).
  Entry-day gate is checked on the ENTRY day (12-09: above 20d MA = True -> batch opens).
Entry: signal+1 close (lag1). 12-10 close prices are NOT in local data -> any batch with
  entry 12-10 would carry entry price 未核实; not needed here since entry is 12-09.
Sell: entry + 10 trading days (weekday calendar, no holiday in window; defer if
  limit-down-sealed / not traded, per rule).
Earnings filter: fin_bs.parquet, latest pubDate <= signal day, epsTTM < 0 excluded;
  no record -> NOT excluded (per params_lock_v2).
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)

# ---------- load v2 + extend panel to 2026-12-09 ----------
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]
syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
AMT_BS = bs["amt"].astype(float)
db = pd.read_parquet(f"{W}/data/daily_bs.parquet", engine="fastparquet")
db["code2"] = db["code"].str.replace(".", "", regex=False)
row09 = db[db["date"] == "2026-12-09"].set_index("code2")
print(f"daily_bs 2026-12-09 rows: {len(row09)}; cache syms: {len(syms)}")
o9 = np.full(len(syms), np.nan); h9 = np.full(len(syms), np.nan); l9 = np.full(len(syms), np.nan)
c9 = np.full(len(syms), np.nan); v9 = np.full(len(syms), np.nan)
isst9 = np.zeros(len(syms), dtype=bool); amt9 = np.full(len(syms), np.nan)
nmiss = 0
for i, s in enumerate(syms):
    if s in row09.index:
        r = row09.loc[s]
        o9[i], h9[i], l9[i], c9[i] = r["open"], r["high"], r["low"], r["close"]
        v9[i] = r["volume"] / 100.0  # shares -> lots (verified ratio exactly 100 on 12-08)
        isst9[i] = bool(r["isST"]); amt9[i] = r["amount"]
    else:
        nmiss += 1
print(f"12-09 row: matched {len(syms)-nmiss}, missing(no row -> not traded) {nmiss}")
O = np.vstack([O, o9]); H = np.vstack([H, h9]); L = np.vstack([L, l9]); C = np.vstack([C, c9]); V = np.vstack([V, v9])
ISST = np.vstack([ISST, isst9]); AMT_BS = np.vstack([AMT_BS, amt9])
days = days + ["2026-12-09"]
T, N = C.shape
print(f"PANEL extended: T={T} N={N} days {days[0]}..{days[-1]}")

# ---------- features (same formulas as 10_cold_v2/run.py) ----------
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0)
amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o + 0.5) / len(idx)
    return P
r20p = pct(r20); amtp = pct(amt20); offp = pct(off60)
mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1 + Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1 + mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

# ---------- slot engine (same as 10_cold_v2/run.py) ----------
def run(K=8, Hd=10, lag=1, costs=(0.0025, 0.005, 0.01), start="2021-01-04", end="2026-11-30",
        nsim=30, curve=False, mask_=None):
    mask_ = mask if mask_ is None else mask_
    s = days.index(next(x for x in days if x >= start))
    e = max(i for i, x in enumerate(days) if x <= end)
    okday = above.copy()  # gate: entry day must be above 20d MA
    cands = [None] * T
    for t in range(s, e):
        if not okday[t]: continue
        mm = mask_[t - lag] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs)
    fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim); curves = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K
        eq = np.zeros((e - s + 1, nc)); ntl = 0
        for t in range(s, e + 1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i] / P[ent[j], i] - 1
                    cap[j] *= (1 + r - np.array(costs)); hold[j] = -1; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0: v[j] = cap[j] * P[t, i] / P[ent[j], i]
            eq[t - s] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq / pk - 1).min(0); ntr[k] = ntl
        if curve: curves.append(eq)
    yrs = (e - s) / 243
    out = dict(fin=fin, mdd=mdd, ntr=ntr, yrs=yrs, s=s, e=e)
    if curve: out["curves"] = np.array(curves)
    return out

def summ(o, ci):
    f = o["fin"][:, ci]; md = o["mdd"][:, ci]; med = np.median(f)
    return dict(med=round(float(med), 3), p10=round(float(np.percentile(f, 10)), 3),
                p90=round(float(np.percentile(f, 90)), 3), cagr=round(float(med ** (1 / o["yrs"]) - 1), 3),
                mdd_med=round(float(np.median(md)), 3), ntr=int(np.median(o["ntr"])))
o = run(curve=True)
SEL = {f"cost{c}": summ(o, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))}
cur = o["curves"][:, :, 1]; d = np.array(days[o["s"]:o["e"] + 1]); yr = {}
for y in range(2021, 2027):
    idx = np.where([x[:4] == str(y) for x in d])[0]
    i0 = max(idx[0] - 1, 0); i1 = idx[-1]
    rr = cur[:, i1] / cur[:, i0] - 1 if y > 2021 else cur[:, i1] - 1
    yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
SEL["yearly_0.5%"] = yr
for seg, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
    SEL[seg] = summ(run(**kw), 1)
lr = np.diff(np.log(np.median(cur, axis=0))); br = mret[o["s"] + 1:o["e"] + 1]
wk = {}
for i, dd in enumerate(d[1:]):
    key = dt.date.fromisoformat(dd).isocalendar()[:2]
    wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[i]; wk[key][1] += br[i]
keys = sorted(wk)
a = np.array([wk[k][0] for k in keys]); b = np.array([wk[k][1] for k in keys])
tt, pp = stats.ttest_rel(a, b)
SEL["weekly_ttest_0.5%"] = dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a - b)), 4),
                                t=round(float(tt), 2), p=round(float(pp), 4))
print(f"SELECTED D+gate lag1 (re-run here): {SEL}", flush=True)
# random control, same slots + same gate, random eligible main-board non-ST stocks
o_rc = run(mask_=elig)
SEL["random_control_gated"] = {f"cost{c}": summ(o_rc, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))}
print(f"RANDOM-CONTROL gated D-shape lag1: {SEL['random_control_gated']}", flush=True)
print(f"SELECTION-CONTRIBUTION (selected med 0.5% minus random med): {SEL['cost0.005']['med'] - SEL['random_control_gated']['cost0.005']['med']:.3f}", flush=True)
json.dump(SEL, open(f"{OUT}/selected_version.json", "w"), ensure_ascii=False, indent=1, default=str)

# ---------- first batch: latest signal day with a non-empty pool (scan back from 12-09) ----------
print("\nSCAN last 8 trading days (signal day -> candidates, gate on ENTRY day):")
for t in range(T - 8, T):
    en = t + 1
    gate_en = bool(above[en]) if en < T else "未核实(needs next close)"
    print(f"  {days[t]}: cand {int(mask[t].sum())} | entry {days[en] if en < T else 'next trading day'} gate_above={gate_en}")
SIG = None
for t in range(T - 1, -1, -1):
    if int(mask[t].sum()) == 0:
        continue
    en = t + 1
    if en >= T:
        print(f"SKIP {days[t]}: pool {int(mask[t].sum())} but entry day beyond panel (entry price 未核实)")
        continue
    if not above[en]:
        print(f"SKIP {days[t]}: pool {int(mask[t].sum())} but entry-day gate False on {days[en]} (market below 20d MA)")
        continue
    SIG = t
    break
assert SIG is not None, "no executable batch found scanning back"
ENTRY = SIG + 1
print(f"BATCH signal day {days[SIG]} (t={SIG}): eligible {int(elig[SIG].sum())}, candidates {int(mask[SIG].sum())}, "
      f"entry {days[ENTRY]} gate_above={bool(above[ENTRY])}")
cand_idx = np.where(mask[SIG])[0]
# near-miss diagnostic for 2026-12-09 (zero-candidate day)
t9 = T - 1
a9 = elig[t9] & (r20p[t9] > 0.6) & (amtp[t9] <= 0.2)
print(f"NOTE 2026-12-09 signal: 0 candidates; two-of-three r20&amt passers {int(a9.sum())}, "
      f"closest offp among them {min([float(offp[t9, i]) for i in np.where(a9)[0]]) if a9.any() else 'n/a'} (cutoff 0.20) -> genuine thin day, no batch")

# earnings filter: latest pubDate <= 2026-12-09, epsTTM < 0 excluded; no record -> keep
fin = pd.read_parquet(f"{W}/data/fin_bs.parquet", engine="fastparquet")
fin["epsTTM"] = pd.to_numeric(fin["epsTTM"], errors="coerce")
fin["netProfit"] = pd.to_numeric(fin["netProfit"], errors="coerce")
fin["code2"] = fin["code"].str.replace(".", "", regex=False)
fin = fin[fin["pubDate"] <= days[SIG]].sort_values(["pubDate", "statDate"])
latest = fin.groupby("code2").tail(1).set_index("code2")
latest = latest[~latest.index.duplicated(keep="last")]
meta = pd.read_csv(f"{W}/data/meta.csv")
meta["code2"] = meta["code"].str.replace(".", "", regex=False)
names = meta.set_index("code2")["name"].to_dict()
# 12-10 limit-up pool (info only: entry was 12-09, so the binding check is luS on 12-09)
zt = pd.read_parquet("/home/hatch/workspace/ashare-data/research/data/zt_pool_20261210.parquet", engine="fastparquet")
zt_codes = set("sh" + str(c) if str(c).startswith("6") else "sz" + str(c) for c in zt["代码"].astype(str))
print(f"zt_pool 2026-12-10: {len(zt)} limit-up stocks (info only; batch entry was {days[ENTRY]})")

def amt20_true(i, t):
    vals = AMT_BS[max(0, t - 19):t + 1, i]
    vals = vals[np.isfinite(vals)]
    return float(np.mean(vals)) if len(vals) else float("nan")

pool_rows = []
for i in cand_idx:
    s = syms[i]
    ep = latest.loc[s, "epsTTM"] if s in latest.index else np.nan
    npf = latest.loc[s, "netProfit"] if s in latest.index else np.nan
    pub = str(latest.loc[s, "pubDate"])[:10] if s in latest.index else None
    pool_rows.append(dict(sym=s, code=s[2:], name=names.get(s, "未核实"),
                          close_signal=round(float(Cf[SIG, i]), 2),
                          r20=round(float(r20[SIG, i]), 4), r20p=round(float(r20p[SIG, i]), 3),
                          amt20_yuan=round(amt20_true(i, SIG), 0),
                          amtp=round(float(amtp[SIG, i]), 3),
                          off60=round(float(off60[SIG, i]), 4), offp=round(float(offp[SIG, i]), 3),
                          isST=bool(ISST[SIG, i]), listed_days=int(nhist[SIG, i]),
                          epsTTM=None if not np.isfinite(ep) else round(float(ep), 4),
                          netProfit_sign=("neg" if np.isfinite(npf) and npf < 0 else ("pos" if np.isfinite(npf) else "n/a")),
                          pubDate=pub,
                          entry_close=round(float(Cf[ENTRY, i]), 2),
                          entry_limitup_sealed=bool(luS[ENTRY, i]),
                          entry_amt=float(AMT_BS[ENTRY, i]) if np.isfinite(AMT_BS[ENTRY, i]) else None,
                          in_zt_1210=bool(s in zt_codes)))
COLS = ["sym", "code", "name", "close_signal", "r20", "r20p", "amt20_yuan", "amtp", "off60", "offp",
        "isST", "listed_days", "epsTTM", "netProfit_sign", "pubDate", "entry_close",
        "entry_limitup_sealed", "entry_amt", "in_zt_1210"]
pool = pd.DataFrame(pool_rows, columns=COLS)
pool.to_csv(f"{OUT}/candidates_pool.csv", index=False)
print(f"POOL (before earnings filter): {len(pool)}")
print(pool.to_string(index=False) if len(pool) else "empty")
kept = pool[(pool["epsTTM"].isna()) | (pool["epsTTM"] >= 0)].copy()
excluded = pool[(pool["epsTTM"].notna()) & (pool["epsTTM"] < 0)]
print(f"EARNINGS FILTER: kept {len(kept)}, excluded (epsTTM<0): {len(excluded)}")
if len(excluded):
    print(excluded[["sym", "name", "epsTTM", "pubDate"]].to_string(index=False))
kept = kept.sort_values(["offp", "amtp"]).reset_index(drop=True)
if len(kept) > 5:
    rng = np.random.default_rng(20261211)
    pick = sorted(rng.choice(len(kept), 5, replace=False).tolist())
    batch = kept.iloc[pick].copy()
    print(f"BATCH: pool {len(kept)} > 5, random draw seed 20261211 -> rows {pick}")
else:
    batch = kept.copy()
    print(f"BATCH: pool {len(kept)} <= 5, take all")
# sell date: entry + 10 trading days (weekday calendar; no public holiday 12-10..12-23)
d0 = dt.date.fromisoformat(days[ENTRY]); n = 0; cur = d0
while n < 10:
    cur += dt.timedelta(days=1)
    if cur.weekday() < 5:
        n += 1
SELL = cur.isoformat()
batch["signal_date"] = days[SIG]
batch["entry_date"] = days[ENTRY]
batch["entry_price"] = batch["entry_close"]
batch["sell_date"] = SELL
batch["buy_note"] = batch["entry_limitup_sealed"].map(lambda x: "入场日涨停封死:买不进,顺延/跳过" if x else "入场日收盘买")
batch["gate_note"] = f"入场日{days[ENTRY]}主板等权在20日线上方= True(已核对);卖出{SELL}收盘"
batch.to_csv(f"{OUT}/candidates.csv", index=False)
batch.to_json(f"{OUT}/candidates.json", orient="records", force_ascii=False, indent=1)
print("\nFIRST BATCH (3-5 candidates):")
print(batch[["sym", "code", "name", "close_signal", "entry_close", "r20", "amt20_yuan", "off60", "epsTTM", "entry_limitup_sealed", "buy_note"]].to_string(index=False))
print(f"\nSAVED candidates.csv ({len(batch)} rows) + candidates_pool.csv ({len(pool)} rows) + selected_version.json")
