#!/usr/bin/env python3
"""437: true-OOS cumulative paper log from 2026-12-01 (W4 + 62 cold pool).

PREREGISTERED / FROZEN parameters (do NOT retune after seeing OOS results;
any change = new strategy, must restart OOS clock and say so):
  W4 (418 calibre): entry day t, 09:25 info set: t-1 limit-up (ret>=9.5%),
    t-2 no limit-up, rp60(t-1)<=0.5, main board, PIT non-ST at t-1,
    prev close>=3, open (daily-open proxy for auction, true indicative 未核实)
    in [0.96,0.97]x prev close -> buy t open, sell en+1 close (T+1),
    defer exit on no-trade / limit-down close. 10000 yuan 100-share lot
    feasibility check only; event-level log, no same-day selection rule.
  Cold (424 / 62 clean calibre): signal day t close: elig (main, traded,
    listed>=120d, close>=3, PIT non-ST, no |R|>25% prior 60d) &
    pr20>0.6 & pamt20<=0.2 & poff60<=0.2, gate main-EQW lvl>MA20 at t,
    t not sealed limit-up, latest fin by pubDate<=t not loss-making
    (netProfit<0 or epsTTM<0; no record/NaN excluded as unverified).
    Buy t+1 open (unfilled if no open / not traded / open<3 /
    open>=prev*1.095 sealed-LU proxy), hold 10 trading days,
    exit entry+10 close, defer sealed-LD/no-trade.
  Cost: net05 = gross - 0.005 roundtrip for both. OOS start fixed
  2026-12-01 by signal/entry date (W4: entry t; cold: signal t).
Daily rerun: after new panel data lands, rerun this script; the cumulative
CSV is deterministically regenerated from OOS_START to data cutoff, so
pending_entry/pending_exit rows auto-backfill. Unmatured returns are
written 未核实, never estimated. Paper only, no orders.
npz loaded allow_pickle=False; no .pkl touched. Trials: 0 parameter search.
"""
import os, sys, csv, hashlib, json, time
from collections import Counter
import numpy as np, pandas as pd

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
OOS_START = "2026-12-01"
PARAMS = dict(oos_start=OOS_START, cost_roundtrip=0.005,
    w4=dict(lu_prev_min=0.095, no_lu_prev2=True, rp60_max=0.5, prev_close_min=3.0,
            open_band=[0.96, 0.97], exit="en+1 close, defer no-trade/limit-down",
            lot_yuan=10000, lot_shares=100),
    cold=dict(listed_min=120, close_min=3.0, bad60_absR_max=0.25,
              pr20_gt=0.6, pamt20_le=0.2, poff60_le=0.2, gate="EQW lvl>MA20 at t",
              sealed_lu_excl=True, fin_loss_excl="netProfit<0 or epsTTM<0, pubDate<=t",
              entry="t+1 open", hold_trading_days=10,
              exit="entry+10 close, defer sealed-LD/no-trade"))
FP = hashlib.sha256(json.dumps(PARAMS, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
print(f"PREREG params_fingerprint_sha256={FP}")
print("PREREG " + json.dumps(PARAMS, ensure_ascii=False, sort_keys=True))
assert PARAMS["w4"]["open_band"] == [0.96, 0.97] and PARAMS["cold"]["hold_trading_days"] == 10

FILES = [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
         f"{W}/data/meta.csv", f"{W}/data/fin_bs.parquet"]
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
d = np.load(FILES[0], allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape; di = {x: i for i, x in enumerate(days)}
bs = np.load(FILES[1], allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} data_cutoff={days[-1]} oos_start={OOS_START}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)

# ---- W4 features ----
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)

def w4_precand(t):
    a = LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) \
        & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5)
    return np.where(a)[0]

# ---- cold features (424 verbatim logic) ----
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(invalid="ignore"):
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
pr20, pamt, poff = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
cold_mask = elig & (pr20 > 0.6) & (pamt <= 0.2) & (poff <= 0.2)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20

meta = pd.read_csv(FILES[2]); meta["code2"] = meta["code"].str.replace(".", "", regex=False)
name_map = dict(zip(meta.code2, meta.name))
print(f"META rows={len(meta)} syms_covered={sum(s in name_map for s in syms)}/{N}")
fin_by_code = {}; fin_status = "ok"
try:
    try:
        import pyarrow  # noqa
    except ImportError:
        cand = os.path.expanduser(
            "~/workspace/goals/goal-4/hidden_files/helper-20261212-0457/353_fin_filter/venv/lib/python3.12/site-packages")
        if os.path.isdir(cand): sys.path.insert(0, cand)
    fin = pd.read_parquet(FILES[3], engine="pyarrow")
    for c in ["epsTTM", "netProfit"]: fin[c] = pd.to_numeric(fin[c], errors="coerce")
    fin["code2"] = fin["code"].str.replace(".", "", regex=False)
    fin["pub"] = fin["pubDate"].astype(str).str[:10]
    fin["stat"] = fin["statDate"].astype(str).str[:10]
    fin = fin.sort_values(["pubDate", "statDate"])
    print(f"FIN rows={len(fin)} pub_max={fin['pub'].max()} stat_max={fin['stat'].max()}")
    for code, gg in fin.groupby("code2"):
        fin_by_code[code] = gg.groupby("pubDate").tail(1)
except Exception as e:
    fin_status = f"unverified: {type(e).__name__}: {e}"; print(f"FIN {fin_status}")

def fin_latest(code, day):
    gg = fin_by_code.get(code)
    if gg is None: return None
    gg = gg[gg["pub"] <= day]
    if len(gg) == 0: return None
    r = gg.iloc[-1]; net, eps = float(r["netProfit"]), float(r["epsTTM"])
    if not (np.isfinite(net) or np.isfinite(eps)): loss = "未核实"
    else: loss = "是" if (net < 0 or eps < 0) else "否"
    return dict(pub=r["pub"], stat=r["stat"], net=net, eps=eps, loss=loss)

OOS_T = [t for t in range(T) if days[t] >= OOS_START]
FIELDS = ["strategy","signal_date","sym","name","signal_ref_price","entry_date","entry_price",
          "exit_date_planned","exit_date_actual","exit_price","gross_ret","net05_ret","status","detail"]

def build_rows(upto):
    """Cumulative OOS rows using data only up to index `upto` (backfill-safe)."""
    rows, day_lines = [], []
    for t in OOS_T:
        if t > upto: break
        # --- W4: signal known at t open ---
        pre = w4_precand(t); n_in = 0
        for i in pre:
            pc, op = Cf[t-1, i], O[t, i]
            if not (np.isfinite(op) and 0.96 <= op/pc <= 0.97): continue
            n_in += 1
            row = dict(strategy="W4", signal_date=days[t], sym=syms[i],
                       name=name_map.get(syms[i], "名称未核实"),
                       signal_ref_price=round(float(pc), 4), entry_date=days[t],
                       entry_price=round(float(op), 4),
                       exit_date_planned=days[t+1] if t+1 <= upto else "未核实",
                       detail=f"rp60={rp60[t-1,i]:.4f};open/prev={op/pc:.4f};lu_day={days[t-1]}")
            if not np.isfinite(V[t, i]) or V[t, i] <= 0:
                row.update(exit_date_actual="—", exit_price="—", gross_ret="—",
                           net05_ret="—", status="unfilled"); row["detail"] += ";no_volume_proxy"
            elif int(10000 // (op*100)) < 1:
                row.update(exit_date_actual="—", exit_price="—", gross_ret="—",
                           net05_ret="—", status="unfilled"); row["detail"] += ";lot_insufficient_10000"
            else:
                x = t+1
                while x <= upto and not (np.isfinite(C[x, i]) and not (valid[x, i] and R[x, i] <= -0.095)):
                    x += 1
                if x > upto:
                    row.update(exit_date_actual="未核实", exit_price="未核实", gross_ret="未核实",
                               net05_ret="未核实", status="pending_exit")
                else:
                    g = float(C[x, i]/op - 1)
                    row.update(exit_date_actual=days[x], exit_price=round(float(C[x, i]), 4),
                               gross_ret=round(g, 4), net05_ret=round(g-0.005, 4), status="closed")
                    if x > t+1: row["detail"] += f";exit_deferred_{x-(t+1)}d"
            rows.append(row)
        # --- cold: signal at t close ---
        gate = bool(above[t]); cold = np.where(cold_mask[t])[0]
        n_lu = int(sum(1 for i in cold if luS[t, i]))
        cand = [i for i in cold if not luS[t, i]]
        n_loss = n_unv = 0; final = []
        for i in cand:
            fl = fin_latest(syms[i], days[t])
            if fl is None or fl["loss"] == "未核实": n_unv += 1; continue
            if fl["loss"] == "是": n_loss += 1; continue
            final.append((i, fl))
        listed = final if gate else []
        day_lines.append(
            f"DAY {days[t]} w4_precand={len(pre)} w4_inband={n_in} | cold_elig={int(elig[t].sum())} "
            f"cold={len(cold)} gate_open={gate} lvl/ma20-1={lvl[t]/ma20[t]-1:+.4%} "
            f"sealed_lu_excl={n_lu} fin_loss_excl={n_loss} fin_unv_excl={n_unv} "
            f"pre_gate_final={len(final)} cold_listed={len(listed)}")
        for i, fl in listed:
            e = t+1
            row = dict(strategy="COLD62", signal_date=days[t], sym=syms[i],
                       name=name_map.get(syms[i], "名称未核实"),
                       signal_ref_price=round(float(Cf[t, i]), 4),
                       detail=(f"pr20={pr20[t,i]:.4f};pamt20={pamt[t,i]:.4f};poff60={poff[t,i]:.4f};"
                               f"fin_pub={fl['pub']};fin_stat={fl['stat']};netProfit={fl['net']:.2f};epsTTM={fl['eps']:.6f}"))
            if e > upto:
                row.update(entry_date="next_trading_day_未核实", entry_price="未核实",
                           exit_date_planned="未核实", exit_date_actual="未核实", exit_price="未核实",
                           gross_ret="未核实", net05_ret="未核实", status="pending_entry")
            else:
                op = O[e, i]; reasons = []
                if not (np.isfinite(op) and op > 0): reasons.append("no_open_price")
                if not traded[e, i]: reasons.append("not_traded_entry_day")
                if np.isfinite(op) and op >= Cf[t, i]*1.095: reasons.append("sealed_lu_at_open_proxy")
                elif np.isfinite(op) and op < 3: reasons.append("open_below_3")
                row.update(entry_date=days[e],
                           entry_price=round(float(op), 4) if np.isfinite(op) else "未核实",
                           exit_date_planned=days[e+10] if e+10 <= upto else "未核实")
                if reasons:
                    row.update(exit_date_actual="—", exit_price="—", gross_ret="—",
                               net05_ret="—", status="unfilled")
                    row["detail"] += ";" + ";".join(reasons)
                else:
                    x = e+10
                    while x <= upto and not (traded[x, i] and not dnS[x, i]): x += 1
                    if x > upto:
                        row.update(exit_date_actual="未核实", exit_price="未核实", gross_ret="未核实",
                                   net05_ret="未核实", status="pending_exit")
                    else:
                        g = float(C[x, i]/op - 1)
                        row.update(exit_date_actual=days[x], exit_price=round(float(C[x, i]), 4),
                                   gross_ret=round(g, 4), net05_ret=round(g-0.005, 4), status="closed")
                        if x > e+10: row["detail"] += f";exit_deferred_{x-(e+10)}d"
            rows.append(row)
    return rows, day_lines

rows, day_lines = build_rows(T-1)
for ln in day_lines: print(ln)
for r in rows:
    print("ROW " + " ".join(f"{k}={r[k]}" for k in FIELDS))
with open(os.path.join(HERE, "oos_cumulative.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
print(f"WROTE oos_cumulative.csv rows={len(rows)}")

for strat in ("W4", "COLD62"):
    sr = [r for r in rows if r["strategy"] == strat]
    st = Counter(r["status"] for r in sr)
    closed = [r for r in sr if r["status"] == "closed"]
    base = (f"SUMMARY {strat} oos_days={len([t for t in OOS_T])} {days[OOS_T[0]]}..{days[-1]} "
            f"rows={len(sr)} status={dict(st)}")
    if closed:
        net = np.array([r["net05_ret"] for r in closed]); gross = np.array([r["gross_ret"] for r in closed])
        base += (f" closed_net05_mean={net.mean():+.4f} med={np.median(net):+.4f} "
                 f"win_net05={np.mean(net>0):.3f} gross_mean={gross.mean():+.4f} "
                 f"worst_net05={net.min():+.4f} best_net05={net.max():+.4f} sum_net05={net.sum():+.4f}")
    else:
        base += " closed=0 returns=未核实(未到期,不编)"
    print(base)
print(f"SUMMARY ALL rows={len(rows)} status={dict(Counter(r['status'] for r in rows))} "
      f"note=event-level only; overlapping/same-day rows not compounded (no frozen selection rule)")

# backfill self-tests: truncated cutoffs must show pending, full run refills
full_by_key = {(r["strategy"], r["signal_date"], r["sym"]): r for r in rows}
for trunc_day in ("2026-12-03", "2026-12-04"):
    if trunc_day in di and di[trunc_day] < T-1:
        tr, _ = build_rows(di[trunc_day])
        pend = [r for r in tr if r["status"] in ("pending_entry", "pending_exit")]
        advanced = [r for r in pend
                    if full_by_key[(r["strategy"], r["signal_date"], r["sym"])]["status"] != r["status"]]
        print(f"BACKFILL_TEST trunc_cutoff={trunc_day} pending_then={len(pend)} "
              f"keys={[(r['strategy'],r['signal_date'],r['sym'],r['status']) for r in pend]} "
              f"advanced_in_full={len(advanced)}")

checks = []
checks.append(("all_rows_oos_start", all(r["signal_date"] >= OOS_START for r in rows)))
checks.append(("no_dup_keys", len(full_by_key) == len(rows)))
checks.append(("pending_returns_unverified", all(
    r["gross_ret"] == "未核实" and r["net05_ret"] == "未核实"
    for r in rows if r["status"] in ("pending_entry", "pending_exit"))))
checks.append(("closed_net_recompute", all(
    abs(r["net05_ret"] - (r["exit_price"]/r["entry_price"] - 1 - 0.005)) < 2e-4
    for r in rows if r["status"] == "closed")))
checks.append(("w4_open_band", all(
    0.96 <= r["entry_price"]/r["signal_ref_price"] <= 0.97
    for r in rows if r["strategy"] == "W4")))
checks.append(("cold_gate_open_days_only", all(
    bool(above[di[r["signal_date"]]]) for r in rows if r["strategy"] == "COLD62")))
checks.append(("exit_after_entry_T1", all(
    r["exit_date_actual"] > r["entry_date"] for r in rows if r["status"] == "closed")))
for name, okc in checks:
    print(f"CHECK {name} {'PASS' if okc else 'FAIL'}")
assert all(okc for _, okc in checks)
print(f"FIN_STATUS {fin_status} elapsed={time.time()-t0:.1f}s")
print("DONE")
