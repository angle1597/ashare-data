#!/usr/bin/env python3
"""4051 停牌复牌跳空处理: 复牌首日不可成交假设下的收益变化 (62基线3071变体冻结引擎).
机制: 冷门票停牌后复牌首日常跳空且流动性/涨跌停使收盘价未必可成交; 基线引擎入场已要求
traded[t]、出场已在停牌/跌停日顺延, 但复牌首日仍按收盘价成交. 本项只加一层压力假设:
复牌首日不可成交(入场候选剔除该日 / 出场顺延至下一可成交日), 分入场-only/出场-only/两者
三格分解, 不调参不新增选股规则. 先复现0.5%全期终值中位2.7307 assert. formal_pass=0诊断项.
停牌判定口径写死: traded=isfinite(C)&(V>0)(引擎原口径); 停牌日=~traded; 复牌首日=
traded[t] & ~traded[t-1] & nhist[t-1]>=1(排除上市首日); 停牌段长=复牌前连续~traded天数.
真实停牌原因未核实(面板无原因字段, ~traded亦含数据缺失/退市后/上市前, 已用nhist排除上市前).
注意P_coarse用Rc(|R|>25%置0), 复牌跳空>25%在基线价矩阵中已被抹零, 本项量化该抹零规模.
对照组: elig宇宙日等权(日均Rc复利,无成本). 逐年=独立窗重置. 周t=30种子交易按入场ISO周均值t.
"""
import sys, os, time, pathlib, datetime
from collections import defaultdict
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
t0=time.time(); W=pathlib.Path.home()/"workspace"
d=np.load(W/"18w-work/data/cache_full5_v2.npz",allow_pickle=True)
bs=np.load(W/"18w-work/bs_aligned_v2.npz",allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV'); ISST=bs['isST'].astype(float).copy(); T,N=C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
# ---------- 冷门引擎信号层 (4005/3071 verbatim, 同4050) ----------
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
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
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P_coarse = np.cumprod(1+Rc, axis=0)

# ---------- 停牌/复牌口径 (写死) ----------
resume = np.zeros_like(traded)
resume[1:] = traded[1:] & ~traded[:-1] & (nhist[:-1] >= 1)
# 停牌段长: 每列连续~traded计数, 复牌日取前一日计数
susp_len = np.zeros((T, N), dtype=int)
for t in range(1, T):
    susp_len[t] = np.where(traded[t], 0, susp_len[t-1] + 1)
resume_len = np.zeros((T, N), dtype=int)  # 复牌日的停牌段长
resume_len[1:] = np.where(resume[1:], susp_len[:-1], 0)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f} cand_total={int(cn.sum())} cand_max={int(cn.max())}")
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
print(f"BURST_DAYS n={len(burst_sig)}/{len(sig)} share={len(burst_sig)/len(sig):.4f}")

# 复牌事件全景 (主板, FULL窗内)
win_resume = resume[s:e+1] & main[None, :]
rl = resume_len[s:e+1][win_resume]; rr = R[s:e+1][win_resume]
print(f"RESUME_EVENTS mainboard n={int(win_resume.sum())} susp_len med={np.median(rl):.0f} p90={np.percentile(rl,90):.0f} max={int(rl.max())} len1_share={np.mean(rl==1):.4f} len>=5_share={np.mean(rl>=5):.4f} len>=20_share={np.mean(rl>=20):.4f}")
print(f"RESUME_JUMP rawR mean={rr.mean():.4f} med={np.median(rr):.4f} p10={np.percentile(rr,10):.4f} p90={np.percentile(rr,90):.4f} abs>9.5%_share={np.mean(np.abs(rr)>0.095):.4f} abs>25%_share={np.mean(np.abs(rr)>0.25):.4f} n_abs>25={int((np.abs(rr)>0.25).sum())}")
for lo, hi, lab in [(1,1,'len1'),(2,4,'len2-4'),(5,19,'len5-19'),(20,10**9,'len>=20')]:
    m = (rl>=lo)&(rl<=hi)
    if m.sum(): print(f"RESUME_BY_LEN {lab} n={int(m.sum())} rawR_mean={rr[m].mean():.4f} rawR_med={np.median(rr[m]):.4f} abs>25_share={np.mean(np.abs(rr[m])>0.25):.4f}")

# ---------- 组合引擎 (4005 verbatim + 复牌首日不可成交开关) ----------
def cand_lists(s_, e_, forbid_resume_entry=False):
    out = {}
    for t in range(s_, e_):
        if int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t] & ~luS[t]
        if forbid_resume_entry: mm = mm & ~resume[t]
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Pmat, Hd=10, forbid_resume_exit=False):
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    cap_ent = np.zeros(K)
    eq = np.zeros(e_-s_+1); trades = []
    for t in range(s_, e_+1):
        for j in range(K):
            i = hold[j]
            ok = traded[t, i] and not dnS[t, i] and not (forbid_resume_exit and resume[t, i])
            if i >= 0 and t >= exd[j] and (ok or t == e_):
                r = Pmat[t, i]/Pmat[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
                trades.append((ent[j], t, int(i), r, r-cost, cap_ent[j]))
        if t < e_ and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; cap_ent[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Pmat[t, hold[j]]/Pmat[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    return eq, trades

def stats(seeds, cost, s_, e_, cands, Pmat, forbid_resume_exit=False):
    terms, dds, ntr, all_tr, per_seed_tr = [], [], [], [], []
    for sd in seeds:
        eq, tr = run(sd, cost, s_, e_, cands, Pmat, forbid_resume_exit=forbid_resume_exit)
        terms.append(eq[-1]); ntr.append(len(tr)); all_tr += tr; per_seed_tr.append(tr)
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms = np.array(terms)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd=float(np.median(dds)),
                ntr=float(np.median(ntr)), trades=all_tr, per_seed=per_seed_tr)

seeds = list(range(30)); COST = 0.005
def win(a, b):
    return (days.index(next(x for x in days if x >= a)), max(i for i, x in enumerate(days) if x <= b))
def weekly_t(trades):
    g = defaultdict(list)
    for ent, _x, _i, _r, rn, _c in trades:
        dt = datetime.date.fromisoformat(days[ent]); g[dt.isocalendar()[:2]].append(rn)
    wm = np.array([np.mean(v) for v in g.values()])
    return len(wm), float(wm.mean()), float(wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm)))) if len(wm) > 1 else float('nan')
def ew_control(ss, ee):
    eq = [1.0]
    for t in range(ss+1, ee+1):
        m = elig[t-1] & traded[t]
        eq.append(eq[-1]*(1+(float(Rc[t, m].mean()) if m.sum() else 0.0)))
    eq = np.array(eq); return float(eq[-1]), float(np.min(eq/np.maximum.accumulate(eq)-1))

# 四格: 基线 / 入场顺延(复牌日不入) / 出场顺延(复牌日不出) / 两者
CONFIGS = [('BASE', False, False), ('NOENTRY_RESUME', True, False),
           ('NOEXIT_RESUME', False, True), ('NOBOTH_RESUME', True, True)]
WINDOWS = [('FULL','2021-01-04','2026-11-30'),('2021-23','2021-01-04','2023-12-31'),
           ('2024-26','2024-01-01','2026-11-30')]
WINDOWS += [(y, f'{y}-01-01', f'{y}-12-31') for y in ['2021','2022','2023','2024','2025','2026']]
base_full_trades = None
for lab, a, b in WINDOWS:
    ss, ee = win(a, b); ew, ewdd = ew_control(ss, ee)
    print(f"WINDOW {lab} {days[ss]}..{days[ee]} days={ee-ss+1} ew_term={ew:.4f} ew_dd={ewdd:.4f}")
    cfgs = CONFIGS if lab in ('FULL','2021-23','2024-26') else [CONFIGS[0], CONFIGS[3]]
    base_med = None
    for name, fe, fx in cfgs:
        cands = cand_lists(ss, ee, forbid_resume_entry=fe)
        st = stats(seeds, COST, ss, ee, cands, P_coarse, forbid_resume_exit=fx)
        nw, wm, wt = weekly_t(st['trades'])
        if name == 'BASE': base_med = st['med']
        print(f"CFG {lab} {name} med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} dd_med={st['dd']:.4f} trades_med={st['ntr']:.0f} weeks={nw} wk_mean={wm:.5f} wk_t={wt:.3f} diff_vs_base={st['med']-base_med:+.4f} ratio_vs_base={st['med']/base_med:.4f} ratio_vs_ew={st['med']/ew:.4f}")
        if lab == 'FULL' and name == 'BASE':
            assert abs(st['med']-2.7307) < 0.00005, "replica failed"
            print("REPLICA_OK med=2.7307")
            base_full_trades = st

# ---------- 基线持仓期停牌/复牌暴露 (FULL, 30种子逐种子中位 + 池化分组收益) ----------
def trade_flags(ent, ex, i):
    hold_susp = int((~traded[ent+1:ex+1, i]).sum())          # 持仓期(含出场日)停牌天数
    hold_resume = int(resume[ent+1:ex+1, i].sum())           # 持仓期复牌首日次数
    return hold_susp, hold_resume, bool(resume[ent, i]), bool(resume[ex, i])
per = []
for tr in base_full_trades['per_seed']:
    fl = [trade_flags(ent, ex, i) for ent, ex, i, *_ in tr]
    per.append([len(tr), sum(f[0] > 0 for f in fl), sum(f[1] > 0 for f in fl),
                sum(f[2] for f in fl), sum(f[3] for f in fl),
                sum(max(0, ex-ent-10) for ent, ex, i, *_ in tr)])
per = np.array(per, float)
print(f"EXPOSURE per-seed-median trades={np.median(per[:,0]):.0f} hold_susp_trades={np.median(per[:,1]):.1f} hold_resume_trades={np.median(per[:,2]):.1f} entry_on_resume={np.median(per[:,3]):.1f} exit_on_resume={np.median(per[:,4]):.1f} exit_delay_days_total={np.median(per[:,5]):.1f}")
print(f"EXPOSURE share hold_susp={np.median(per[:,1]/per[:,0]):.4f} hold_resume={np.median(per[:,2]/per[:,0]):.4f} entry_on_resume={np.median(per[:,3]/per[:,0]):.4f} exit_on_resume={np.median(per[:,4]/per[:,0]):.4f}")
# 候选池复牌日占比 (FULL入场候选, 基线口径)
cands_base = cand_lists(s, e)
tot_c = sum(len(v) for v in cands_base.values())
res_c = sum(int(resume[t, v].sum()) for t, v in cands_base.items())
print(f"CAND_RESUME cand_total={tot_c} cand_on_resume={res_c} share={res_c/tot_c:.4f}")
# 池化分组净收益 (30种子池化, 描述性; 同票跨种子重复计)
groups = defaultdict(list)
for ent, ex, i, r, rn, _c in base_full_trades['trades']:
    hs, hr, er, xr = trade_flags(ent, ex, i)
    groups['all'].append(rn)
    groups['hold_susp' if hs > 0 else 'no_susp'].append(rn)
    if er: groups['entry_on_resume'].append(rn)
    if xr: groups['exit_on_resume'].append(rn)
    if hr > 0: groups['hold_resume'].append(rn)
for k in ['all','no_susp','hold_susp','hold_resume','entry_on_resume','exit_on_resume']:
    v = np.array(groups[k])
    if len(v) == 0:
        print(f"GROUP {k} n_pooled=0 net_mean=NA net_med=NA win_share=NA")
    else:
        print(f"GROUP {k} n_pooled={len(v)} net_mean={v.mean():.4f} net_med={np.median(v):.4f} win_share={np.mean(v>0):.4f}")
uniq = {}
for ent, ex, i, r, rn, _c in base_full_trades['trades']:
    uniq.setdefault((ent, i), (ex, rn))
u_susp = [(ex, rn) for (ent, i), (ex, rn) in uniq.items() if (~traded[ent+1:ex+1, i]).any()]
print(f"UNIQUE trades={len(uniq)} hold_susp_unique={len(u_susp)} share={len(u_susp)/len(uniq):.4f}")
print("TRIALS configs=4 (base+entry/exit/both resume-untradable), frozen rule, descriptive, no tuning")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
