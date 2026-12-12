#!/usr/bin/env python3
"""506 冷门池纸面跟踪台账模板 + 478基线复算.

自2026-12-14(周一)起每周记录候选/入场价/到期收益固定字段; 建模板+字段定义+
示例行(标未核实), 不含买入指令. P2基线数字引自478并在本脚本同数据复算.
口径同478干净口径. 纸面研究, 不下单.
"""
import os, hashlib, datetime as dt, time, csv
import numpy as np, pandas as pd
from scipy import stats
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}", flush=True)
FROZEN = (0.6,0.2,0.2)
print("TRIALS 1 frozen calibre x3 costs, no search; ledger template only")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
pr, pa, po = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
di = {x: i for i, x in enumerate(days)}
S, E = di["2021-01-04"], di["2026-11-30"]
gate = np.zeros(T, bool); gate[S:E] = above[S-1:E-1]
last_tr = np.where(traded.any(0), T-1-np.argmax(traded[::-1], 0), -1)
gone = main & (last_tr < E-20)
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1} gate_above_s_days={int(above[S-1:E-1].sum())} "
      f"delist_proxy_gone={int(gone.sum())}/{int(main.sum())} (delisted vs long-suspension unverified)")

def make_cand(mask):
    cand = [None]*T; skip = denom = 0
    for t in range(S, E):
        if above[t-1]:
            b = mask[t-1] & traded[t]; denom += int(b.sum())
            idx = np.where(b & ~luS[t])[0]; skip += int(b.sum()-len(idx))
            if len(idx): cand[t] = idx
    return cand, denom, skip

def run_port(cand_, seeds, start, end, K=8, Hd=10, costs=(0.0025, 0.005, 0.01)):
    costs = np.array(costs); nc = len(costs)
    fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
    curves = []; occ = np.zeros((len(seeds), end-start+1))
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); tl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    cap[j] *= (P[t, i]/P[ent[j], i] - costs); tl += 1; hold[j] = -1
            if t < end and gate[t] and cand_[t] is not None and len(cand_[t]):
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cand_[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            occ[si, t-start] = sum(1 for h in hold if h >= 0)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0)
        fin[si] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[si] = (eq/pk-1).min(0)
        curves.append(eq); ntr[si] = tl
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ)

COSTS = ["0.25%", "0.5%", "1%"]
def summ(o, ci=1):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))} occ={o['occ'].mean():.2f}")

# 472 baseline daily (same as 478)
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
elig_b = np.zeros_like(valid); elig_b[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_b.sum(1)
r_b = np.where(cnt > 0, np.where(elig_b, R, 0).sum(1)/np.maximum(cnt, 1), 0.0)
months = {}
for t in range(S, E):
    idx = np.where(elig_b[t])[0]; nxt = np.where(elig_b[t+1])[0]
    w = np.zeros(N); w[idx] = (1.0/len(idx))*(1+R[t, idx])/(1+r_b[t])
    tgt = np.zeros(N); tgt[nxt] = 1.0/len(nxt)
    months[days[t][:7]] = months.get(days[t][:7], 0.0) + 0.5*np.abs(w-tgt).sum()
def base_curve_win(start, end, rate):
    eq = np.ones(end-start+1); v = 1.0
    for i, t in enumerate(range(start, end+1)):
        v *= (1+r_b[t])
        if t == end or days[t+1][:7] != days[t][:7]: v *= (1-rate*months.get(days[t][:7], 0.0))
        eq[i] = v
    return eq
def weekly(dates, lr):
    out = {}
    for x, v in zip(dates, lr):
        kk = dt.date.fromisoformat(x).isocalendar()[:2]; out[kk] = out.get(kk, 0.0) + v
    return out


# funnel frozen
base = int(elig[S-1:E-1].sum())
print(f"FUNNEL elig_signal_stockdays={base} per_day={base/(E-S-1):.1f}")
mask = elig & (pr > FROZEN[0]) & (pa <= FROZEN[1]) & (po <= FROZEN[2])
cand, denom, skip = make_cand(mask)
tot = sum(len(c) for c in cand if c is not None)
print(f"FUNNEL frozen mask={int(mask[S-1:E-1].sum())} per_day={mask[S-1:E-1].sum()/(E-S-1):.2f} cand={tot} denom={denom} skip={skip} skip_rate={skip/max(denom,1):.4f}")
def yr_range(y):
    s0 = S if y == 2021 else di[next(x for x in days if x >= f"{y}-01-01")]
    e0 = E if y == 2026 else max(i for i, x in enumerate(days) if x <= f"{y}-12-31")
    return s0, e0
o = run_port(cand, range(30), S, E)
print("BASE478_RECALC_FULL " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS)))
for seg, a, b in (("2021-23", 2021, 2023), ("2024-26", 2024, 2026)):
    s0, _ = yr_range(a); _, e0 = yr_range(b)
    oo = run_port(cand, range(30), s0, e0)
    print(f"BASE478_RECALC_SEG {seg} " + " | ".join(f"{c} {summ(oo,ci)}" for ci, c in enumerate(COSTS)))
for y in range(2021, 2027):
    s0, e0 = yr_range(y)
    oo = run_port(cand, range(30), s0, e0)
    eqb = base_curve_win(s0, e0, 0.0)
    print(f"BASE478_RECALC_YEAR {y} {days[s0]}..{days[e0]} " + " | ".join(f"{c} {summ(oo,ci)}" for ci, c in enumerate(COSTS)) + f" base_gross_term={eqb[-1]:.4f}")
eqb = base_curve_win(S, E, 0.0); eqb5 = base_curve_win(S, E, 0.005)
pk = np.maximum.accumulate(eqb)
print(f"BASE472_RECALC gross_term={eqb[-1]:.4f} mdd={(eqb/pk-1).min():.4f} term_0.5%={eqb5[-1]:.4f}")
dd = days[S+1:E+1]
curves = o["curves"][:, :, 1]
lr_seed = np.diff(np.log(np.maximum(curves, 1e-12)), axis=1)
wk = np.array([list(weekly(dd, lr_seed[i]).values()) for i in range(lr_seed.shape[0])]).mean(0)
for rate, blab in ((0.0, "BASE_gross"), (0.005, "BASE_0.5%")):
    eq = base_curve_win(S, E, rate)
    wb = np.array(list(weekly(dd, np.diff(np.log(eq))).values()))
    ex = wk - wb; tt, pp = stats.ttest_1samp(ex, 0)
    print(f"WEEKLY frozen@0.5% vs {blab}: n_weeks={len(wk)} excess_mean={ex.mean()*100:.4f}% excess_std={ex.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")

# ---- ledger template (fixed fields; example row unverified; no buy instruction) ----
FIELDS = ["week_id","signal_date","entry_date","symbol","name","r20_pct","amt20_pct","off60_pct",
          "gate_above","entry_close","exit_date_planned","exit_close","gross_ret","cost_assumed",
          "net_ret","status","notes"]
DEFS = {
 "week_id":"ISO周编号 YYYY-Www, 以信号日所在周计",
 "signal_date":"信号日 s (收盘后判定, elig[s]分位)",
 "entry_date":"入场日 t=s+1 交易日 (记录用, 非买入指令)",
 "symbol":"股票代码6位",
 "name":"股票简称 (填时核实, 未核实须标注)",
 "r20_pct":"信号日 r20 截面分位 (elig[s]内, >0.6)",
 "amt20_pct":"信号日 amt20 截面分位 (<=0.2)",
 "off60_pct":"信号日 off60 截面分位 (<=0.2)",
 "gate_above":"门 above[s] 0/1 (主板等权水平>20日均线)",
 "entry_close":"入场日 t 收盘价 (纸面入场价; 封涨停/停牌记 skip 并在 notes 说明)",
 "exit_date_planned":"计划到期日 = 入场后第10个交易日 (封跌停/停牌顺延, 实际日记 notes)",
 "exit_close":"到期日收盘价 (未到期留空)",
 "gross_ret":"exit_close/entry_close-1 (未到期留空)",
 "cost_assumed":"往返成本假设, 固定 0.005 (另可加列 0.0025/0.01 敏感性, 不改本列)",
 "net_ret":"gross_ret-cost_assumed (与回测逐笔扣口径一致)",
 "status":"candidate/open/closed/skip_limitup/skip_suspended 之一",
 "notes":"顺延/跳过原因/数据来源/未核实标注",
}
for k in FIELDS: print(f"FIELD {k}: {DEFS[k]}")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ledger_template.csv")
with open(out, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(FIELDS)
    w.writerow(["未核实","未核实","未核实","未核实","未核实","未核实","未核实","未核实",
                "未核实","未核实","未核实","","","","0.005","","candidate",
                "示例行: 全部未核实, 仅示字段格式, 非候选非买入指令"])
print(f"LEDGER_TEMPLATE written {out} fields={len(FIELDS)} example_row=unverified")
print("PROTOCOL start=2026-12-14 weekly: 每周一记录上周信号候选全集(非只记选中), "
      "到期后回填 exit_close/gross_ret/net_ret; 8槽占用与随机选股种子须另行登记, 未登记者标未核实; "
      "只记录不下单, 不含买入指令")
print(f"NOTE baseline cited from 478 and recalculated above; slippage beyond cost unverified; "
      f"Cf dividend unverified. Elapsed {time.time()-t0:.0f}s. Paper only, no orders.")
print("DONE")
