#!/usr/bin/env python3
"""424: 62 cold-pool v2 daily paper candidate list, last 20 trading days replay.
Clean T+1 executable calibre (348/400): signal day t close -> t+1 open buy ->
hold 10 trading days, exit entry+10 close (deferred sealed-LD/no-trade).
62 rule (401/363/400): elig = main board, traded, listed>=120d, close>=3,
PIT non-ST, no |R|>25% prior 60d; cold mask pr20>0.6 & pamt20<=0.2 &
poff60<=0.2 (percentiles within elig[t]); gate main EQW level > 20d MA at t.
424 extra filters per TODO: signal-day not sealed limit-up (luS), latest
announced financials not loss-making, PIT by pubDate<=t (385/363 calibre:
latest pubDate, same pubDate last statDate; loss = netProfit<0 or epsTTM<0;
no record/NaN -> excluded and counted as unverified, never assumed pass).
Entry feasible: t+1 traded, open finite >=3, open < prev close*1.095
(sealed-LU-at-open proxy). Costs: gross + net after 0.5% roundtrip.
Unmatured rows: pending_entry/pending_exit, returns written 未核实.
Paper only, no orders. Trials: 1 descriptive replay, 0 parameter search.
"""
import os, sys, hashlib, csv, time
import numpy as np, pandas as pd
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
HERE = os.path.dirname(os.path.abspath(__file__))
FILES = [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
         f"{W}/data/meta.csv", f"{W}/data/fin_bs.parquet"]
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
d = np.load(FILES[0], allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(FILES[1], allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} data_cutoff={days[-1]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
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
mask = elig & (pr20 > 0.6) & (pamt <= 0.2) & (poff <= 0.2)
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

rows = []; funnel = []
for t in range(T-20, T):
    day = days[t]; gate = bool(above[t])
    cold = np.where(mask[t])[0]
    n_lu = int(sum(1 for i in cold if luS[t, i]))
    cand = [i for i in cold if not luS[t, i]]
    n_loss = n_unv = 0; final = []
    for i in cand:
        fl = fin_latest(syms[i], day)
        if fl is None or fl["loss"] == "未核实": n_unv += 1; continue
        if fl["loss"] == "是": n_loss += 1; continue
        final.append((i, fl))
    listed = final if gate else []
    funnel.append(dict(signal_date=day, elig=int(elig[t].sum()), cold=int(len(cold)),
                       gate_open=gate, lvl_over_ma20=round(float(lvl[t]/ma20[t]-1), 4),
                       sealed_lu_excluded=n_lu, fin_loss_excluded=n_loss,
                       fin_unverified_excluded=n_unv, pre_gate_final=len(final),
                       listed=len(listed)))
    print(f"DAY {day} elig={int(elig[t].sum())} cold={len(cold)} gate_open={gate} "
          f"lvl/ma20-1={lvl[t]/ma20[t]-1:+.4%} sealed_lu_excl={n_lu} fin_loss_excl={n_loss} "
          f"fin_unv_excl={n_unv} pre_gate_final={len(final)} listed={len(listed)}")
    for i, fl in listed:
        e = t+1
        row = dict(signal_date=day, sym=syms[i], name=name_map.get(syms[i], "名称未核实"),
                   signal_close=round(float(Cf[t, i]), 4),
                   pr20=round(float(pr20[t, i]), 4), pamt20=round(float(pamt[t, i]), 4),
                   poff60=round(float(poff[t, i]), 4),
                   r20=round(float(r20[t, i]), 4), off60=round(float(off60[t, i]), 4),
                   fin_pub=fl["pub"], fin_stat=fl["stat"],
                   netProfit=round(fl["net"], 2), epsTTM=round(fl["eps"], 6))
        if e > T-1:
            row.update(entry_date="next_trading_day_未核实", entry_open="未核实", gap_pct="未核实",
                       feasible="未核实", reason="pending_next_day_data",
                       exit_date_planned="未核实", exit_date_actual="未核实",
                       exit_close="未核实", gross_ret="未核实", net05_ret="未核实",
                       status="pending_entry")
        else:
            op = O[e, i]; reasons = []
            if not (np.isfinite(op) and op > 0): reasons.append("no_open_price")
            if not traded[e, i]: reasons.append("not_traded_entry_day")
            if np.isfinite(op) and op >= Cf[t, i]*1.095: reasons.append("sealed_lu_at_open_proxy")
            elif np.isfinite(op) and op < 3: reasons.append("open_below_3")
            feas = len(reasons) == 0
            row.update(entry_date=days[e],
                       entry_open=round(float(op), 4) if np.isfinite(op) else "未核实",
                       gap_pct=round(float(op/Cf[t, i]-1), 4) if np.isfinite(op) else "未核实",
                       feasible=feas, reason="ok" if feas else ";".join(reasons))
            if not feas:
                row.update(exit_date_planned=days[e+10] if e+10 <= T-1 else "未核实",
                           exit_date_actual="", exit_close="", gross_ret="", net05_ret="",
                           status="unfilled")
            else:
                ex = e+10
                while ex <= T-1 and not (traded[ex, i] and not dnS[ex, i]): ex += 1
                if ex > T-1:
                    row.update(exit_date_planned=days[e+10] if e+10 <= T-1 else "未核实",
                               exit_date_actual="未核实", exit_close="未核实",
                               gross_ret="未核实", net05_ret="未核实", status="pending_exit")
                else:
                    g = float(C[ex, i]/op-1)
                    row.update(exit_date_planned=days[e+10], exit_date_actual=days[ex],
                               exit_close=round(float(C[ex, i]), 4), gross_ret=round(g, 4),
                               net05_ret=round(g-0.005, 4), status="closed")
        rows.append(row)
        print(f"CAND {day} {row['sym']} {row['name']} close={row['signal_close']} "
              f"pr/pa/po={row['pr20']}/{row['pamt20']}/{row['poff60']} "
              f"fin pub={fl['pub']} stat={fl['stat']} net={fl['net']:.2f} eps={fl['eps']:.6f} "
              f"entry={row['entry_date']} open={row['entry_open']} feas={row['feasible']} "
              f"status={row['status']} gross={row['gross_ret']} net05={row['net05_ret']}")

from collections import Counter
st = Counter(r["status"] for r in rows)
closed = [r for r in rows if r["status"] == "closed"]
print(f"SUMMARY signal_days=20 {days[T-20]}..{days[-1]} gate_open_days={sum(f['gate_open'] for f in funnel)}/20 "
      f"listed_rows={len(rows)} status={dict(st)} "
      f"unique_syms={len(set(r['sym'] for r in rows))}")
print(f"FUNNEL_TOT cold={sum(f['cold'] for f in funnel)} sealed_lu_excl={sum(f['sealed_lu_excluded'] for f in funnel)} "
      f"fin_loss_excl={sum(f['fin_loss_excluded'] for f in funnel)} "
      f"fin_unv_excl={sum(f['fin_unverified_excluded'] for f in funnel)} "
      f"pre_gate_final={sum(f['pre_gate_final'] for f in funnel)} listed={len(rows)}")
if closed:
    g = np.array([r["gross_ret"] for r in closed]); net = g-0.005
    print(f"CLOSED n={len(closed)} mean_gross={g.mean():+.4f} median_gross={np.median(g):+.4f} "
          f"win={np.mean(g>0):.3f} mean_net05={net.mean():+.4f} median_net05={np.median(net):+.4f} "
          f"min={g.min():+.4f} max={g.max():+.4f}")
    by = {}
    for r in closed: by.setdefault(r["signal_date"], []).append(r["gross_ret"])
    for k in sorted(by): print(f"CLOSED_DAY {k} n={len(by[k])} mean_gross={np.mean(by[k]):+.4f}")
else:
    print("CLOSED n=0 (no matured trade in window; returns 未核实)")
# equal-weight per signal day, closed only, for reference (overlapping holds)
fields = ["signal_date","sym","name","signal_close","pr20","pamt20","poff60","r20","off60",
          "fin_pub","fin_stat","netProfit","epsTTM","entry_date","entry_open","gap_pct",
          "feasible","reason","exit_date_planned","exit_date_actual","exit_close",
          "gross_ret","net05_ret","status"]
with open(os.path.join(HERE, "candidates_20d.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=fields); w.writeheader(); w.writerows(rows)
with open(os.path.join(HERE, "funnel_20d.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(funnel[0].keys())); w.writeheader(); w.writerows(funnel)
print(f"WROTE candidates_20d.csv rows={len(rows)} funnel_20d.csv rows={len(funnel)}")
print(f"FIN_STATUS {fin_status} elapsed={time.time()-t0:.1f}s")
