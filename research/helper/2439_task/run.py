#!/usr/bin/env python3
"""2439 行业分层(代理组版): 冷门候选/入选与W4信号/入选按代码段8组分层。

行业字段核查: 面板cache_full5_v2仅O/C/H/L/V/days/syms, bs_aligned_v2仅
isST/amt/close_bs/days/syms, meta.csv仅code,name,ipoDate,outDate,type,status
——均无申万/证监会行业字段。本地另有ashare-data/research/data/cache_bk_members.pkl
(2386已核: 静态快照新浪板块成员, ~2026 crawl, 48板块, 旧宇宙覆盖2077/3223=64.4%,
非申万、非PIT、覆盖不全、成员可重叠), 本项不加载不采用。PIT申万一级=未找到/未核实。
代理=交易所+代码段前缀8组(600/601/603/605/000/001/002/003, 同2386), 非行业,
只描述集中度, 不做行业过滤、不选组。

口径: 冷门62 canonical(helper2394全宇宙: 8槽持10日, 信号日s门开, t=s+1开盘入场);
W4原格(helper2397: 带[0.96,0.97], rp60<=0.5, en开盘买en+1收盘卖顺延, 1万整手)。
层: 冷门候选=门开且次日可成交(假设计 t开盘->t+10收盘跌停/停牌顺延, 重叠不去重);
冷门入选=30种子实际成交合并; W4信号=全部247信号事件层; W4入选=30种子实际成交合并。
单笔净=r-cost(主报0.5%, 未按整手/槽位加权); log贡献: 冷门sum(log(1+r-cost)),
W4 sum(log(1+f*(r-cost)))(f=整手占比), 占比=组log和/全层log和。
宇宙占比=组内主板只数/3446; 代表比=入选笔数占比/宇宙占比。标>20%: 笔数占比或log占比>0.20。
基线assert: 冷门0.5%中位2.8759(2394)/候选5744/入选中位623; W4中位3.7996(2397)/信号247/入选中位150。
无参数搜索。纸面回测, 不动真钱, 不报新过线。
"""
import hashlib, json, os, datetime, sys
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1, F2 = f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"
for f, exp in ((F1, "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"),
               (F2, "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf")):
    h = hashlib.sha256(open(f, "rb").read()).hexdigest()
    print(f"INPUT {f} sha256={h} bytes={os.path.getsize(f)}", flush=True)
    assert h == exp

d = np.load(F1, allow_pickle=True); bs = np.load(F2, allow_pickle=True)
meta_head = open(f"{W}/data/meta.csv").readline().strip()
bk = os.path.expanduser("~/workspace/ashare-data/research/data/cache_bk_members.pkl")
print(f"INDUSTRY_CHECK panel_keys={list(d.files)} bs_keys={list(bs.files)} meta_header={meta_head}")
print(f"INDUSTRY_CHECK sina_bk_pkl_exists={os.path.exists(bk)} bytes={os.path.getsize(bk) if os.path.exists(bk) else 0} "
      f"(2386已核:静态新浪板块快照非申万非PIT覆盖2077/3223=64.4%旧宇宙,本项不加载不采用)")
print("INDUSTRY_DATA PIT申万一级=未找到(未核实) 证监会行业=未找到(未核实) 代理=代码段前缀8组(非行业) 只描述不做行业过滤")

O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float); AMTBS = bs["amt"].astype(float)
T, N = C.shape
PREFIX = ("600", "601", "603", "605", "000", "001", "002", "003")
main = np.array([s[-6:][:3] in PREFIX for s in syms])
pref = np.array([PREFIX.index(s[-6:][:3]) for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad
P = np.cumprod(1+Rc, axis=0)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01); COST = 0.005
univ_n = np.array([int((pref == k).sum()) for k in range(8)])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]}")
print("UNIVERSE prefix8 " + " ".join(f"{PREFIX[k]}:n={univ_n[k]} share={univ_n[k]/N:.4f}" for k in range(8)))
print("TRIALS strategies=2 layers=2(candidate/signal+selected) groups=8 seeds=30 costs=3_parallel param_search=0 industry_filter=0")

def weekly(curve):
    groups = {}
    for k in range(len(curve)):
        dt = datetime.date.fromisoformat(days[s0+k])
        groups.setdefault((days[s0+k][:4], dt.isocalendar()[1]), []).append(k)
    return np.array([curve[idx[-1]]/(curve[idx[0]-1] if idx[0] > 0 else 1.0)-1 for idx in groups.values()])
def tstat(v):
    v = np.asarray(v, float)
    return float(v.mean()/(v.std(ddof=1)/np.sqrt(len(v)))) if len(v) > 2 and v.std(ddof=1) > 0 else float("nan")
def curve_stats(curves, eqw_curve):
    out = {}
    for ci, cost in enumerate(COSTS):
        cur = curves[:, :, ci]; fin = cur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        dts = days[s0:e0+1]
        def seg(y0, y1, cur=cur):
            idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
            base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
            return float(np.median(cur[:, idx[-1]]/base))
        wk = [weekly(curves[k, :, ci]) for k in range(len(curves))]
        wke = weekly(eqw_curve)
        out[str(cost)] = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
            p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
            segs=[seg(2021, 2023), seg(2024, 2026)], yrs=[seg(y, y) for y in range(2021, 2027)],
            wk_t_vs0_med=float(np.median([tstat(x) for x in wk])),
            wk_t_vsEQW_med=float(np.median([tstat(x-wke) for x in wk])),
            nweeks=int(len(wke)), eqw_terminal=float(eqw_curve[-1]),
            diff_vs_eqw=float(np.median(fin)-eqw_curve[-1]))
    return out
def print_curve(name, st):
    for c in COSTS:
        s = st[str(c)]
        print(f"{name} cost={c} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} "
              f"mdd_med={s['mdd_med']:.4f} mdd_worst={s['mdd_worst']:.4f} seg21-23={s['segs'][0]:.4f} seg24-26={s['segs'][1]:.4f} "
              f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(s['yrs'])) +
              f" wk_t_vs0_med={s['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={s['wk_t_vsEQW_med']:.3f} "
              f"eqw={s['eqw_terminal']:.4f} diff_vs_eqw={s['diff_vs_eqw']:+.4f} nweeks={s['nweeks']}")

def layer_stats(trades):
    """trades: list dict(i,r,logf) logf=log因子(0.5%成本). 返回全层+按组."""
    n = len(trades); tot_log = float(sum(x["logf"] for x in trades))
    out = dict(n=n, net_mean=float(np.mean([x["r"]-COST for x in trades])) if n else float("nan"),
               net_med=float(np.median([x["r"]-COST for x in trades])) if n else float("nan"),
               total_log=tot_log, by_group={})
    shares, logshares = [], []
    for k in range(8):
        sel = [x for x in trades if pref[x["i"]] == k]
        lg = float(sum(x["logf"] for x in sel))
        g = dict(n=len(sel), share=len(sel)/n if n else 0.0,
                 univ_share=float(univ_n[k]/N),
                 repr_ratio=(len(sel)/n)/(univ_n[k]/N) if n else float("nan"),
                 net_mean=float(np.mean([x["r"]-COST for x in sel])) if sel else float("nan"),
                 net_med=float(np.median([x["r"]-COST for x in sel])) if sel else float("nan"),
                 win=float(np.mean([x["r"]-COST > 0 for x in sel])) if sel else float("nan"),
                 log_sum=lg, log_share=lg/tot_log if tot_log != 0 else float("nan"),
                 flag20=bool((len(sel)/n > 0.20) or (tot_log > 0 and lg/tot_log > 0.20)) if n else False)
        out["by_group"][PREFIX[k]] = g; shares.append(g["share"]); logshares.append(g["log_share"])
    out["hhi_share"] = float(sum(s*s for s in shares))
    out["top2_share"] = float(sum(sorted(shares, reverse=True)[:2]))
    out["top2_log_share"] = float(sum(sorted([x for x in logshares if np.isfinite(x)], reverse=True)[:2])) if tot_log > 0 else float("nan")  # 总log<=0时占比符号翻转,不可读
    out["flag20_groups"] = [PREFIX[k] for k in range(8) if out["by_group"][PREFIX[k]]["flag20"]]
    return out
def print_layer(name, st):
    print(f"LAYER {name} n={st['n']} net_mean005={st['net_mean']:+.4f} net_med005={st['net_med']:+.4f} "
          f"total_log005={st['total_log']:+.4f} hhi_share={st['hhi_share']:.4f} top2_share={st['top2_share']:.4f} "
          f"top2_log_share={st['top2_log_share']:.4f} flag20={','.join(st['flag20_groups']) or 'none'}")
    for k in range(8):
        g = st["by_group"][PREFIX[k]]
        print(f"  GROUP {name} {PREFIX[k]} n={g['n']} share={g['share']:.4f} univ_share={g['univ_share']:.4f} "
              f"repr={g['repr_ratio']:.3f} net_mean005={g['net_mean']:+.4f} net_med005={g['net_med']:+.4f} win={g['win']:.3f} "
              f"log_sum={g['log_sum']:+.4f} log_share={g['log_share']:+.4f} flag20={int(g['flag20'])}")

# ================= 冷门62 canonical (2394) =================
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = (traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60)
        & main & (~ISST) & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0))
def pct_within(x, elig_):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig_[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) & (pct_within(off60, elig) <= 0.2)
m_eq = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_eq[t]].mean() if m_eq[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); above = lvl > pd.Series(lvl).rolling(20).mean().values
eqw = np.cumprod(1+mret[s0:e0+1])
with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
tradable_entry = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)
cands = [None]*T
for t in range(s0, e0):
    if not above[t-1]: continue
    idx = np.where(mask[t-1] & tradable_entry[t])[0]
    if len(idx): cands[t] = idx
elig_sd = int(sum(elig[s].sum() for s in range(s0-1, e0-1)))
cand_sd = int(sum(mask[s].sum() for s in range(s0-1, e0-1)))
gate_days = int(sum(above[s] for s in range(s0-1, e0-1)))
cand_tradable = int(sum(len(cands[t]) for t in range(s0, e0) if cands[t] is not None))
print(f"FUNNEL COLD elig_stockdays={elig_sd} cand_stockdays={cand_sd} gate_days={gate_days}/1430 cand_tradable={cand_tradable}")
# 候选层假设计收益(顺延同入选)
cold_cand = []
for t in range(s0, e0):
    if cands[t] is None: continue
    for i in cands[t]:
        i = int(i); ent_adj = P[t-1, i]*O[t, i]/Cf[t-1, i]; x = t+10
        while x < e0 and not (traded[x, i] and not dnS[x, i]): x += 1
        r = float(P[x, i]/ent_adj-1)
        cold_cand.append(dict(i=i, r=r, logf=float(np.log(max(1+r-COST, 1e-12)))))
# 入选层 30种子
curves = []; cold_sel = []; ntrs = []
for k in range(30):
    cap = np.full((8, 3), 1/8); hold = [-1]*8; ent_adj = [0.0]*8; exd = [0]*8
    eq = np.zeros((e0-s0+1, 3)); ntr = 0
    for t in range(s0, e0+1):
        if t < e0 and cands[t] is not None:
            free = [j for j in range(8) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in cands[t] if int(i) not in held]
                rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                for j, i in zip(free, cl):
                    hold[j] = i; exd[j] = t+10; ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
        for j in range(8):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                r = float(P[t, i]/ent_adj[j]-1)
                cap[j] *= (1+r-np.array(COSTS)); ntr += 1
                cold_sel.append(dict(i=int(i), r=r, logf=float(np.log(max(1+r-COST, 1e-12)))))
                hold[j] = -1
        v = cap.copy()
        for j in range(8):
            if hold[j] >= 0: v[j] = cap[j]*(P[t, hold[j]]/ent_adj[j])
        eq[t-s0] = v.sum(0)
    curves.append(eq); ntrs.append(ntr)
cold_curves = np.array(curves); cold_st = curve_stats(cold_curves, eqw)
print(f"SELECTED COLD trades_med={np.median(ntrs):.0f} range={min(ntrs)}..{max(ntrs)} pooled30={len(cold_sel)}")
print_curve("COLD", cold_st)
assert round(cold_st["0.005"]["med"], 4) == 2.8759, cold_st["0.005"]["med"]
assert cand_tradable == 5744 and int(np.median(ntrs)) == 623
print("ASSERT COLD baseline med005=2.8759 cand_tradable=5744 trades_med=623 OK (2394)")
cold_cand_st = layer_stats(cold_cand); cold_sel_st = layer_stats(cold_sel)
print_layer("cold_candidate", cold_cand_st); print_layer("cold_selected_pooled30", cold_sel_st)

# ================= W4原格 (2397) =================
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf-L60)/(H60-L60)
def exit_defer(en, i, x):
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_f(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000//(p*100))*100
    return sh*p/10000 if sh > 0 else 0.0
w4sig = {}; preband = 0
for en in range(s0+1, e0):
    t = en-1
    cand = np.where(LU[t] & ~LU[t-1] & main & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                    & np.isfinite(rp60[t]) & (rp60[t] <= 0.5))[0]
    preband += len(cand)
    if len(cand) == 0: continue
    op = O[en, cand]/Cf[t, cand]
    keep = cand[(op >= 0.96) & (op <= 0.97)]
    if len(keep): w4sig[en] = keep
nsig = sum(len(v) for v in w4sig.values())
print(f"FUNNEL W4 preband_candidates={preband} signals={nsig} signal_days={len(w4sig)} band=[0.96,0.97] rp60<=0.5")
w4_ev = []
for en, idx in sorted(w4sig.items()):
    for i in idx:
        i = int(i); x = exit_defer(en, i, en+1)
        if x is None or x <= en: continue
        r = float(C[x, i]/O[en, i]-1); f = lot_f(O[en, i])
        w4_ev.append(dict(i=i, r=r, logf=float(np.log(max(1+f*(r-COST), 1e-12)))))
curves = []; w4_sel = []; ntrs = []
for sd in range(30):
    rng = np.random.default_rng(sd); tl = []; free = s0
    for en in sorted(w4sig):
        if en < free: continue
        idx = w4sig[en][np.isfinite(O[en, w4sig[en]])]
        if len(idx) == 0: continue
        i = int(idx[rng.integers(len(idx))]); x = exit_defer(en, i, en+1)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x+1
    taken = []; free2 = s0
    for en, x, i in tl:
        if en < free2: continue
        f = lot_f(O[en, i])
        if f <= 0: continue
        r = float(C[x, i]/O[en, i]-1)
        taken.append(dict(en=en, ex=x, i=i, f=f, r=r,
                          logf=float(np.log(max(1+f*(r-COST), 1e-12)))))
        free2 = x+1
    eq = np.ones((e0-s0+1, 3)); cap = np.ones(3); ti = 0; cur = None
    taken_s = sorted(taken, key=lambda z: z["en"])
    for tt in range(s0, e0+1):
        while ti < len(taken_s) and taken_s[ti]["en"] == tt:
            cur = (taken_s[ti], cap.copy()); ti += 1
        if cur is not None:
            z, base = cur
            if tt < z["ex"]:
                eq[tt-s0] = base*(1-z["f"]+z["f"]*(Cf[tt, z["i"]]/O[z["en"], z["i"]]))
            elif tt == z["ex"]:
                cap = base*(1+z["f"]*(z["r"]-np.array(COSTS))); eq[tt-s0] = cap; cur = None
            else: eq[tt-s0] = cap
        else: eq[tt-s0] = cap
    curves.append(eq); ntrs.append(len(taken)); w4_sel.extend(taken)
w4_curves = np.array(curves); w4_st = curve_stats(w4_curves, eqw)
print(f"SELECTED W4 trades_med={np.median(ntrs):.0f} range={min(ntrs)}..{max(ntrs)} pooled30={len(w4_sel)}")
print_curve("W4", w4_st)
assert round(w4_st["0.005"]["med"], 4) == 3.7996, w4_st["0.005"]["med"]
assert nsig == 247 and int(np.median(ntrs)) == 150
print("ASSERT W4 baseline med005=3.7996 signals=247 trades_med=150 OK (2397)")
w4_ev_st = layer_stats(w4_ev); w4_sel_st = layer_stats(w4_sel)
print_layer("w4_signal_event", w4_ev_st); print_layer("w4_selected_pooled30", w4_sel_st)
print(f"EQW terminal={eqw[-1]:.4f}")
print("NOTE 代理组非行业; PIT申万一级/证监会行业未核实; 只描述集中度不做行业过滤; 不报新过线; 纸面回测不动真钱")
RESULTS = dict(industry="PIT申万一级未找到(未核实); 证监会行业未找到(未核实); 静态新浪板块快照非PIT未采用; 代理=代码段前缀8组(非行业)",
    panel=dict(T=T, N=N, first=days[0], last=days[-1], nav=f"{days[s0]}..{days[e0]}"),
    universe={PREFIX[k]: dict(n=int(univ_n[k]), share=float(univ_n[k]/N)) for k in range(8)},
    funnel=dict(cold_elig_stockdays=elig_sd, cold_cand_stockdays=cand_sd, gate_days=gate_days,
                cold_cand_tradable=cand_tradable, w4_preband=preband, w4_signals=nsig,
                w4_signal_days=len(w4sig)),
    cold=dict(curve=cold_st, candidate=cold_cand_st, selected_pooled30=cold_sel_st),
    w4=dict(curve=w4_st, signal_event=w4_ev_st, selected_pooled30=w4_sel_st),
    eqw_terminal=float(eqw[-1]))
json.dump(RESULTS, open(f"{HERE}/results.json", "w"), ensure_ascii=False, indent=2)
print(f"WROTE {HERE}/results.json")
