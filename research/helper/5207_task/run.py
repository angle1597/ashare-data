#!/usr/bin/env python3
"""5207 62池入场时点: 开盘/10点/收盘买入, T+1与涨停约束下终值比较.
冻结3071/5017/5193/5194口径: 主板含退市/PIT isST/上市>=120/价>=3/近60日无|日收益|>25%,
候选=20日涨幅分位>0.6+20日均额分位<=0.2+60日高回撤分位<=0.2; T信号, T+1入场, 8槽等权,
持至入场日+10收盘卖(封跌停/停牌顺延), 信号日候选>20爆发日不进槽, 30种子0-29.
三时点(同一退出日, 只差入场价/入场约束):
 close_exec    = 基线: T+1收盘买, 候选须当日elig+有成交+非封涨停(luS) [复现2.7307@0.5%]
 open_exec     = 可执行开盘: T+1开盘价买, 候选须信号日elig(T日已知)+当日有成交+开盘价有限>=3
                 +开盘跳空<+9.5%(开盘即涨停价视为买不进剔除); T+1下最早次日可卖, 退出+10日不受影响
 open_samepool = 诊断: 与close_exec同一候选池(用了当日elig/luS, 含未来信息)只换开盘价, 配对隔离价格效应
 10:00         = 分钟数据非全主板(本地原始1min仅17只, 试点73只聚合无10点价, HF止2026-08-07),
                 全池终值未核实; 只做17只子样本候选事件配对(开盘/10点/收盘同事件前向收益), 不报槽位终值.
第65项先验: 分钟子样本B层可执行版中位 开盘2.22/09:35 2.21/10:00 2.096/14:50 2.135, 周t<=0.64, 非全主板.
依赖 ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz; 须系统python3(numpy1.26.4,
venv numpy2.5抽样序列不同会破2.7307对账assert); 分钟段pyarrow由.venv-realtime子进程提供, 缺失时打印未核实.
"""
import os, glob, datetime as dt
import numpy as np
W = os.path.expanduser(os.environ.get("DATA18W", "~/workspace/18w-work"))
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
print(f"numpy={np.__version__}")
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window 2021-01-04..2026-11-30")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)                      # 收盘收益累积因子(粗复权沿3071)
gap = np.full_like(C, np.nan); gap[1:] = O[1:]/Cf[:-1] - 1   # 开盘跳空
open_ok = traded & np.isfinite(O) & (O >= 3) & (gap < 0.095)  # 开盘涨停价买不进剔除
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
eret = np.array([Rc[t, elig[t]].mean() if elig[t].any() else 0 for t in range(T)])
COSTS = [0.0025, 0.005, 0.01]
# 入场因子: close=P[t]; open=P[t-1]*O[t]/Cf[t-1]
def entry_factor(mode, t, i):
    return P[t, i] if mode == "close" else P[t-1, i]*O[t, i]/Cf[t-1, i]
def cand_idx(mode, t):
    if mode == "open_exec":
        return np.where(mask[t-1] & elig[t-1] & open_ok[t])[0]
    return np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]  # close_exec / open_samepool
def run(mode, start="2021-01-04", end="2026-11-30", nsim=30, curve=False):
    emode = "close" if mode == "close_exec" else "open"
    s = days.index(next(x for x in days if x >= start)); e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T; burst = 0; sigdays = 0; ncand = 0
    for t in range(s, e):
        sigdays += 1
        if int(mask[t-1].sum()) > 20: burst += 1; continue
        idx = cand_idx(mode, t); ncand += len(idx)
        if len(idx): cands[t] = idx
    nc = len(COSTS); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim); curves = []
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((8, nc), 1/8); hold = [-1]*8; ent = [0.0]*8; exd = [0]*8
        eq = np.zeros((e-s+1, nc)); ntl = 0
        for t in range(s, e+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/ent[j] - 1; cap[j] *= (1 + r - np.array(COSTS)); hold[j] = -1; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0); cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = entry_factor(emode, t, int(i)); exd[j] = t+10
            v = cap.copy()
            for j in range(8):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*P[t, i]/ent[j]
            eq[t-s] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = ntl
        if curve: curves.append(eq)
    return dict(fin=fin, mdd=mdd, ntr=ntr, burst=burst, sigdays=sigdays, ncand=ncand, s=s, e=e,
                curves=np.array(curves) if curve else None)
def show(tag, mode, o):
    print(f"[{tag} {mode}] burst={o['burst']}/{o['sigdays']} cand_events={o['ncand']} trades_med={np.median(o['ntr']):.0f} " +
          " ".join(f"cost{c*100:.2f}% med={np.median(o['fin'][:,ci]):.4f} p10={np.percentile(o['fin'][:,ci],10):.4f} "
                   f"p90={np.percentile(o['fin'][:,ci],90):.4f} mdd_med={np.median(o['mdd'][:,ci]):.4f}"
                   for ci, c in enumerate(COSTS)))
MODES = ["close_exec", "open_exec", "open_samepool"]
full = {}
for mode in MODES:
    full[mode] = run(mode, curve=True); show("FULL", mode, full[mode])
base = float(np.median(full["close_exec"]["fin"][:, 1]))
print(f"REPLICA close_exec cost0.50% med={base:.4f} target3071/5017/5194=2.7307 diff={base-2.7307:+.6f}")
assert abs(base - 2.7307) < 5e-4, "replica fail, stop"
for mode in ("open_exec", "open_samepool"):
    dseed = full[mode]["fin"][:, 1] - full["close_exec"]["fin"][:, 1]
    print(f"PAIRED {mode}-close_exec @0.5% med_diff={np.median(dseed):+.4f} mean_diff={dseed.mean():+.4f} win_seeds={int((dseed>0).sum())}/30")
# 漏斗: 非爆发日信号候选被各约束剔除数(全窗)
s, e = full["close_exec"]["s"], full["close_exec"]["e"]
raw = lu_ex = elig_ex = gap_ex = 0
for t in range(s, e):
    if int(mask[t-1].sum()) > 20: continue
    idx = np.where(mask[t-1])[0]; raw += len(idx)
    lu_ex += int(luS[t, idx].sum()); elig_ex += int((~elig[t, idx]).sum())
    gap_ex += int((gap[t, idx] >= 0.095).sum())
print(f"FUNNEL nonburst_raw_cand={raw} close_sealed_lu={lu_ex} not_elig_entryday={elig_ex} open_gap>=9.5%={gap_ex}")
for tag, kw in [("SEG2021-23", dict(end="2023-12-29")), ("SEG2024-26", dict(start="2024-01-02"))]:
    for mode in MODES: show(tag, mode, run(mode, **kw))
for y in range(2021, 2027):
    line = f"[YEAR {y}]"
    for mode in MODES:
        oo = run(mode, start=f"{y}-01-01", end=min(f"{y}-12-31", "2026-11-30"))
        line += f" {mode}={np.median(oo['fin'][:,1]):.4f}"
    print(line + " (@0.5%)")
def weekly_t(mode):
    o = full[mode]; cur = np.median(o["curves"][:, :, 1], axis=0); dd = days[o["s"]:o["e"]+1]
    lr = np.diff(np.log(cur)); br = mret[o["s"]+1:o["e"]+1]; wk = {}
    for i, x in enumerate(dd[1:]):
        key = dt.date.fromisoformat(x).isocalendar()[:2]; wk.setdefault(key, [0.0, 0.0])
        wk[key][0] += lr[i]; wk[key][1] += br[i]
    ex = np.array([wk[k][0]-wk[k][1] for k in sorted(wk)])
    return len(ex), ex.mean(), ex.mean()/(ex.std(ddof=1)/np.sqrt(len(ex)))
for mode in MODES:
    n, mu, tt = weekly_t(mode); print(f"WEEKLY {mode} n={n} excess_mean={mu:.6f} t={tt:.4f} (vs mainboard EQW, median curve @0.5%)")
print(f"CONTROL elig_EQW_terminal={np.prod(1+eret[s:e+1]):.4f} main_EQW_terminal={np.prod(1+mret[s:e+1]):.4f} "
      f"(同形随机沿5017/5194 med=0.6881@0.5%未重跑)")
# ---- 10:00 分钟子样本(非全主板, 未核实全池终值) ----
# 主引擎须系统python3(numpy1.26.4)复现2.7307; pyarrow在.venv-realtime, 缺失时子进程调用之.
MINUTE_CODE = r"""
import sys, json, os, glob
import numpy as np, pyarrow.parquet as pq
ev, raw = json.load(sys.stdin)   # ev: [code,date,prev,K,close_lu]  fwd(price)=K/price-1
files = sorted(glob.glob(os.path.expanduser("~/workspace/expert-lane-B/hfdata/*.parquet")))
codes = {os.path.basename(f)[:-8]: f for f in files}
need = {}
for code, date, prev, K, lu in ev: need.setdefault(code, set()).add(date)
px = {}
for code, dset in need.items():
    df = pq.read_table(codes[code], columns=["timestamp","open","close","volume"]).to_pandas()
    df = df[df.timestamp >= "2021-01-01"]
    df["date"] = df.timestamp.dt.strftime("%Y-%m-%d"); df["hm"] = df.timestamp.dt.strftime("%H:%M")
    df = df[df.date.isin(dset) & df.hm.isin(["09:30","10:00","15:00"])]
    for _, r in df.iterrows(): px[(code, r.date, r.hm)] = (float(r.open), float(r.close), float(r.volume))
rows = []; excl = dict(no_bar=0, open_lu=0, px10_lu=0, close_lu=0)
for code, date, prev, K, lu in ev:
    a = px.get((code, date, "09:30")); b = px.get((code, date, "10:00")); c = px.get((code, date, "15:00"))
    if not a or not b or not c or b[2] <= 0: excl["no_bar"] += 1; continue
    if a[0]/prev - 1 >= 0.095: excl["open_lu"] += 1; continue
    if b[1]/prev - 1 >= 0.095: excl["px10_lu"] += 1; continue
    if lu: excl["close_lu"] += 1; continue
    rows.append((code, K/a[0]-1, K/b[1]-1, K/c[1]-1))
print(f"MINUTE10 subset_files={len(files)} cand_events_in17={len(ev)} paired_events={len(rows)} "
      f"syms={len(set(r[0] for r in rows))} excl={excl} coverage_vs_raw={len(rows)/raw:.4%} (非全主板,全池10点终值未核实)")
if rows:
    arr = np.array([r[1:] for r in rows])
    for j, lab in enumerate(["open","10:00","close"]):
        print(f"MINUTE10 {lab} fwd_mean={arr[:,j].mean():+.4f} fwd_med={np.median(arr[:,j]):+.4f} win={np.mean(arr[:,j]>0):.4f}")
    for lab, dd_ in [("open-close", arr[:,0]-arr[:,2]), ("10:00-close", arr[:,1]-arr[:,2]), ("open-10:00", arr[:,0]-arr[:,1])]:
        tt = dd_.mean()/(dd_.std(ddof=1)/np.sqrt(len(dd_))) if len(dd_) > 1 else float("nan")
        print(f"MINUTE10 paired {lab} mean_diff={dd_.mean():+.4f} med_diff={np.median(dd_):+.4f} t={tt:.3f} n={len(dd_)}")
"""
try:
    import json, subprocess, sys
    codes17 = {os.path.basename(f)[:-8] for f in glob.glob(os.path.expanduser("~/workspace/expert-lane-B/hfdata/*.parquet"))}
    ev = []
    for t in range(s, e):
        if int(mask[t-1].sum()) > 20: continue
        for i in np.where(mask[t-1] & traded[t] & elig[t])[0]:
            code = syms[i][-6:]
            if code not in codes17: continue
            ex = t + 10
            while ex < e and not (traded[ex, i] and not dnS[ex, i]): ex += 1
            K = float(P[ex, i]*Cf[t-1, i]/P[t-1, i])
            ev.append([code, days[t], float(Cf[t-1, i]), K, bool(luS[t, i])])
    try:
        import pyarrow  # noqa
        py = sys.executable
    except ImportError:
        py = os.path.expanduser("~/workspace/.venv-realtime/bin/python")
    r = subprocess.run([py, "-c", MINUTE_CODE], input=json.dumps([ev, raw]),
                       capture_output=True, text=True, timeout=600)
    print(r.stdout, end="")
    if r.returncode != 0:
        print(f"MINUTE10 未核实 (子进程exit={r.returncode}: {r.stderr.strip()[-300:]})")
except Exception as ex_:
    print(f"MINUTE10 未核实 (分钟段不可用: {type(ex_).__name__}: {ex_})")
print("PRIOR65 B层可执行版中位 open=2.22 09:35=2.21 10:00=2.096 14:50=2.135 周t<=0.64 分钟样本非全主板 (TODO第65项,未重跑)")
print("formal_pass=0 (入场时点审计;未对时点变体做五线+代码末位奇偶分半,不报过线;10点全池终值未核实)")
