#!/usr/bin/env python3
"""Item 63: cold-pool daily paper tracking (record only, no orders, no email).

Rule = item 62 final "D+gate lag1": main-board, real isST excluded, price>=3,
listed>=120d, no |ret|>25% in 60d, epsTTM<0 excluded (latest pubDate<=signal);
r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2; 8 slots x 1/8, hold 10 trading
days, entry = signal+1 close IF entry-day main-board EQW above 20d MA (gate
checked on entry day, so at signal time gate/entry price are 未核实), sealed
limit-up on entry day -> defer/skip, limit-down/suspension on sell day -> defer.

Daily run (after close, once that day's data has landed locally):
  python3 paper_track.py --paper-dir <research/helper/paper> \
      --seed-candidates <62_cold_final/candidates.csv>
Writes <paper-dir>/cold_<signal_date>.json where signal_date = latest trading
day actually present in local data (never invented). Prior open positions are
rebuilt from the seed batch + earlier cold_*.json files in --paper-dir, marked
to the latest close; closed trades, cumulative win rate / net return (0.5%
round-trip cost) / equity max drawdown (8-slot, cash for empty slots) reported.
Missing closes (e.g. data not yet crawled) are recorded as gaps, not filled.
"""
import argparse, datetime as dt, glob, json, os, sys
import numpy as np, pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--data-dir", default=os.path.expanduser("~/workspace/18w-work"))
ap.add_argument("--paper-dir", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "paper"))
ap.add_argument("--seed-candidates", default=None, help="62 candidates.csv (first batch, entry price known)")
ap.add_argument("--cost", type=float, default=0.005)
args = ap.parse_args()
W, PAPER = args.data_dir, os.path.abspath(args.paper_dir)
os.makedirs(PAPER, exist_ok=True)
RUN_DATE = dt.date.today().isoformat()

# ---------- load panel: cache v2 + every daily_bs day beyond it ----------
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST, AMT_BS = bs["isST"].astype(bool), bs["amt"].astype(float)
db = pd.read_parquet(f"{W}/data/daily_bs.parquet", engine="fastparquet")
db["code2"] = db["code"].str.replace(".", "", regex=False)
extra = sorted(x for x in db["date"].unique() if x > days[-1])
print(f"cache {days[0]}..{days[-1]} ({len(days)}d x {len(syms)}); daily_bs max {db['date'].max()}; extending {extra}")
for day in extra:
    row = db[db["date"] == day].set_index("code2")
    n = len(syms)
    o = np.full(n, np.nan); h = np.full(n, np.nan); l = np.full(n, np.nan)
    c = np.full(n, np.nan); v = np.full(n, np.nan); st = np.zeros(n, bool); am = np.full(n, np.nan)
    hit = 0
    for i, s in enumerate(syms):
        if s in row.index:
            r = row.loc[s]; hit += 1
            o[i], h[i], l[i], c[i] = r["open"], r["high"], r["low"], r["close"]
            v[i] = r["volume"] / 100.0; st[i] = bool(r["isST"]); am[i] = r["amount"]
    print(f"  {day}: matched {hit}, missing(no row -> not traded) {n-hit}")
    O, H, L, C, V = [np.vstack([x, y]) for x, y in zip((O, H, L, C, V), (o, h, l, c, v))]
    ISST, AMT_BS = np.vstack([ISST, st]), np.vstack([AMT_BS, am]); days.append(day)
T, N = C.shape
SIG = T - 1; SIG_DAY = days[SIG]
print(f"PANEL T={T} N={N} {days[0]}..{SIG_DAY}; signal_day={SIG_DAY} run_date={RUN_DATE}")
gaps = []
cur = dt.date.fromisoformat(SIG_DAY)
while cur < dt.date.today():
    cur += dt.timedelta(days=1)
    if cur.weekday() < 5:
        gaps.append(f"{cur.isoformat()} 收盘不在本地数据（未核实，不编价格/候选）")
print("DATA GAPS:", gaps if gaps else "none")

# ---------- features (identical formulas to 62_cold_final/run.py) ----------
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct_row(x, t):
    idx = np.where(elig[t])[0]; P = np.full(N, np.nan)
    if len(idx) >= 300:
        o = np.argsort(np.argsort(x[t, idx])); P[idx] = (o + 0.5) / len(idx)
    return P
r20p, amtp, offp = pct_row(r20, SIG), pct_row(amt20, SIG), pct_row(off60, SIG)
cand_mask = elig[SIG] & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1 + mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
print(f"FUNNEL {SIG_DAY}: main={int(main.sum())} traded={int(traded[SIG].sum())} eligible={int(elig[SIG].sum())} "
      f"r20>0.6={int((elig[SIG]&(r20p>0.6)).sum())} +amt<=0.2={int((elig[SIG]&(r20p>0.6)&(amtp<=0.2)).sum())} "
      f"+off<=0.2={int(cand_mask.sum())}; gate(signal day, info only) above20={bool(above[SIG])}")
two = elig[SIG] & (r20p > 0.6) & (amtp <= 0.2)
if cand_mask.sum() == 0 and two.any():
    print(f"  zero-candidate day: closest offp among two-of-three passers = {float(np.nanmin(offp[two])):.3f} (cutoff 0.20)")

# ---------- earnings filter + names ----------
fin = pd.read_parquet(f"{W}/data/fin_bs.parquet", engine="fastparquet")
fin["epsTTM"] = pd.to_numeric(fin["epsTTM"], errors="coerce")
fin["code2"] = fin["code"].str.replace(".", "", regex=False)
fin = fin[fin["pubDate"] <= SIG_DAY].sort_values(["pubDate", "statDate"])
latest = fin.groupby("code2").tail(1).set_index("code2")
latest = latest[~latest.index.duplicated(keep="last")]
meta = pd.read_csv(f"{W}/data/meta.csv"); meta["code2"] = meta["code"].str.replace(".", "", regex=False)
names = meta.set_index("code2")["name"].to_dict()
def amt20_true(i, t):
    vals = AMT_BS[max(0, t - 19):t + 1, i]; vals = vals[np.isfinite(vals)]
    return float(np.mean(vals)) if len(vals) else None

def next_weekdays(day, k):
    cur, n = dt.date.fromisoformat(day), 0
    while n < k:
        cur += dt.timedelta(days=1)
        if cur.weekday() < 5: n += 1
    return cur.isoformat()
ENTRY_EST, SELL_EST = next_weekdays(SIG_DAY, 1), next_weekdays(SIG_DAY, 11)

# ---------- ledger: seed batch + prior cold_*.json ----------
positions = []  # dicts: sym,name,signal_date,entry_date,entry_price,sell_date,source
if args.seed_candidates and os.path.exists(args.seed_candidates):
    seed = pd.read_csv(args.seed_candidates, dtype={"code": str})
    for _, r in seed.iterrows():
        positions.append(dict(sym=r["sym"], code=str(r["code"]).zfill(6), name=r["name"],
                              signal_date=r["signal_date"], entry_date=r["entry_date"],
                              entry_price=float(r["entry_price"]), sell_date=r["sell_date"],
                              source="62_cold_final/candidates.csv"))
    print(f"LEDGER seed positions: {len(positions)}")
for f in sorted(glob.glob(os.path.join(PAPER, "cold_*.json"))):
    if os.path.basename(f) == f"cold_{SIG_DAY}.json": continue
    try: prev = json.load(open(f))
    except Exception as e: print(f"  skip unreadable {f}: {e}"); continue
    for c in prev.get("next_day_candidates", []):
        if c.get("entry_price") is not None:  # only confirmed entries join the ledger
            positions.append(dict(sym=c["sym"], code=c["code"], name=c["name"], signal_date=prev["signal_date"],
                                  entry_date=c["entry_date"], entry_price=c["entry_price"],
                                  sell_date=c["sell_date_est"], source=os.path.basename(f)))
sym_idx = {s: i for i, s in enumerate(syms)}
open_pos, closed = [], []
for p in positions:
    i = sym_idx.get(p["sym"])
    if i is None: p["status"] = "未核实(sym不在面板)"; open_pos.append(p); continue
    if p["sell_date"] <= SIG_DAY:
        t = max(j for j, x in enumerate(days) if x <= p["sell_date"])
        while t <= SIG and (not traded[t, i] or dnS[t, i]): t += 1  # defer limit-down/suspension
        if t <= SIG:
            p.update(status="closed", exit_date=days[t], exit_price=round(float(Cf[t, i]), 2),
                     gross_ret=round(float(Cf[t, i] / p["entry_price"] - 1), 4))
            p["net_ret"] = round(p["gross_ret"] - args.cost, 4); closed.append(p); continue
    p.update(status="open", latest_close=round(float(Cf[SIG, i]), 2), latest_date=SIG_DAY,
             mtm_ret=round(float(Cf[SIG, i] / p["entry_price"] - 1), 4),
             days_held=sum(1 for x in days if p["entry_date"] < x <= SIG_DAY))
    open_pos.append(p)
for p in open_pos + closed: print("POSITION", json.dumps(p, ensure_ascii=False))

# equity: 8 slots x 1/8 from first entry, cash otherwise; MTM daily
eq_dates, eq_vals, mdd = [], [], None
if positions:
    t0 = min(days.index(p["entry_date"]) for p in positions if p["entry_date"] in days)
    for t in range(t0, T):
        val = 1.0
        for p in positions:
            i = sym_idx[p["sym"]]; te = days.index(p["entry_date"])
            if t < te: continue
            px = p.get("exit_price") if (p in closed and days[t] >= p["exit_date"]) else Cf[t, i]
            val += (px / p["entry_price"] - 1 - (args.cost if p in closed and days[t] >= p["exit_date"] else 0)) / 8
        eq_dates.append(days[t]); eq_vals.append(round(float(val), 6))
    pk = np.maximum.accumulate(eq_vals); mdd = round(float((np.array(eq_vals) / pk - 1).min()), 4)
cum = dict(closed_n=len(closed),
           win_rate=(round(float(np.mean([p["net_ret"] > 0 for p in closed])), 4) if closed else None),
           mean_net_ret=(round(float(np.mean([p["net_ret"] for p in closed])), 4) if closed else None),
           median_net_ret=(round(float(np.median([p["net_ret"] for p in closed])), 4) if closed else None),
           open_n=len(open_pos), equity_latest=(eq_vals[-1] if eq_vals else None),
           equity_max_drawdown=mdd, cost_assumed=args.cost,
           note="closed_n=0 时胜率/收益为 null（未核实，不编）；equity 为 8 槽等权、空槽现金、未扣未平仓成本")
print("CUMULATIVE", json.dumps(cum, ensure_ascii=False))

# ---------- today's next-day candidates ----------
free_slots = max(0, 8 - len(open_pos))
rows, excluded = [], []
for i in np.where(cand_mask)[0]:
    s = syms[i]
    ep = float(latest.loc[s, "epsTTM"]) if s in latest.index and np.isfinite(latest.loc[s, "epsTTM"]) else None
    row = dict(sym=s, code=s[2:], name=names.get(s, "未核实"), close_signal=round(float(Cf[SIG, i]), 2),
               r20=round(float(r20[SIG, i]), 4), r20p=round(float(r20p[i]), 3),
               amt20_yuan=(round(amt20_true(i, SIG), 0) if amt20_true(i, SIG) else None),
               amtp=round(float(amtp[i]), 3), off60=round(float(off60[SIG, i]), 4), offp=round(float(offp[i]), 3),
               epsTTM=(round(ep, 4) if ep is not None else None),
               pubDate=(str(latest.loc[s, "pubDate"])[:10] if s in latest.index else None),
               entry_date_est=ENTRY_EST, entry_price=None, sell_date_est=SELL_EST,
               entry_note="入场日收盘买；入场价/大盘门/封涨停在入场日收盘后核实（信号时未核实）；门关或封涨停则不开仓/顺延")
    (excluded if (ep is not None and ep < 0) else rows).append(row)
rows.sort(key=lambda r: (r["offp"], r["amtp"]))
held = {p["sym"] for p in open_pos}
rows = [r for r in rows if r["sym"] not in held]
draw_seed = int(SIG_DAY.replace("-", ""))
if len(rows) > free_slots:
    rng = np.random.default_rng(draw_seed)
    pick = sorted(rng.choice(len(rows), free_slots, replace=False).tolist())
    print(f"CANDIDATES {len(rows)} > free_slots {free_slots}: random draw seed {draw_seed} -> {pick}")
    rows = [rows[j] for j in pick]
print(f"CANDIDATES signal={SIG_DAY} pool={int(cand_mask.sum())} earnings_excluded={len(excluded)} kept={len(rows)} free_slots={free_slots}")
for r in rows: print("CANDIDATE", json.dumps(r, ensure_ascii=False))

out = dict(item=63, rule="D+gate lag1 (62定稿): 8槽等权/持10日/T+1收盘买/门=入场日主板等权>20日线/无止盈止损",
           signal_date=SIG_DAY, run_date=RUN_DATE, data_latest_trading_day=SIG_DAY,
           entry_date_est=ENTRY_EST, sell_date_est=SELL_EST, data_gaps=gaps,
           funnel=dict(eligible=int(elig[SIG].sum()), pool=int(cand_mask.sum()),
                       earnings_excluded=len(excluded), kept=len(rows), free_slots=free_slots,
                       gate_signal_day_above20=bool(above[SIG])),
           next_day_candidates=rows, earnings_excluded_rows=excluded,
           prior_positions=open_pos + closed, cumulative=cum,
           equity_curve=dict(dates=eq_dates, values=eq_vals),
           disclaimer="只记录不下单不发邮件；纸面10万元口径；入场价/门未核实前不计入持仓")
path = os.path.join(PAPER, f"cold_{SIG_DAY}.json")
json.dump(out, open(path, "w"), ensure_ascii=False, indent=1)
print(f"WROTE {path} candidates={len(rows)} open={len(open_pos)} closed={len(closed)}")
