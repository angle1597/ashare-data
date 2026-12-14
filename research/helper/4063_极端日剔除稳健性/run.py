#!/usr/bin/env python3
"""4063 极端日剔除稳健性: 62基线(3071变体冻结引擎,0.5%成本)收益集中度诊断.
机制: 若终值靠极少数极端日/极端交易撑起, 则样本外不可复制; 剔除后仍>1才算不靠尾部.
口径写死: (1)组合日层: 每种子取组合日收益(eq逐日比-1,含成本落账日)最高k天置零后复利,
  k=5主口径,10/20敏感性; (2)交易层: 每种子取已完成交易净收益(r-0.5%成本)最高k笔置零(该槽该笔因子=1,
  不补位、不换票,同槽后续交易及窗末未平仓市值同比例缩放), k=5主口径,10/20敏感性;
  附带贡献口径: 按cap_ent*净收益最高5笔同法剔除(仅对照定义敏感性).
对照组: elig宇宙日等权(日均Rc复利,无成本)同法剔最高k天. 两段=独立窗重置净值.
先复现0.5%全期终值中位2.7307 assert. formal_pass=0 诊断项不报过线.
"""
import sys, os, time, pathlib
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
t0=time.time(); W=pathlib.Path.home()/"workspace"
d=np.load(W/"18w-work/data/cache_full5_v2.npz",allow_pickle=True)
bs=np.load(W/"18w-work/bs_aligned_v2.npz",allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV'); ISST=bs['isST'].astype(float).copy(); T,N=C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
print(f"DATA_KEYS cache={list(d.files)} bs={list(bs.files)}")
# ---------- 冷门引擎信号层 (4005/3071 verbatim) ----------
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

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f} cand_total={int(cn.sum())} cand_max={int(cn.max())}")
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
print(f"BURST_DAYS n={len(burst_sig)}/{len(sig)} share={len(burst_sig)/len(sig):.4f}")

# ---------- 组合引擎 (4005 verbatim, Hd=10) ----------
def cand_lists(s_, e_, keep=None):
    out = {}
    for t in range(s_, e_):
        if int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t] & ~luS[t]
        if keep is not None: mm = mm & keep
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Pmat, Hd=10):
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    cap_ent = np.zeros(K)
    eq = np.zeros(e_-s_+1); trades = []
    for t in range(s_, e_+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                r = Pmat[t, i]/Pmat[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
                trades.append((ent[j], t, int(i), r, r-cost, cap_ent[j], j))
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
    # 窗末未到期持仓不强制平仓, 按市值计入eq[-1] (与4050引擎一致); 单独返回供交易层重构
    open_pos = [(j, int(ent[j]), int(hold[j]), float(cap[j])) for j in range(K) if hold[j] >= 0]
    return eq, trades, open_pos

# ---------- 4063 极端日/极端交易剔除 ----------
from collections import Counter, defaultdict
import datetime
COST = 0.005; KS = (5, 10, 20); SEEDS = list(range(30))

def win(a, b):
    return (days.index(next(x for x in days if x >= a)),
            max(i for i, x in enumerate(days) if x <= b))

def dist(tag, arr, base=None):
    a = np.array(arr, float)
    extra = f" ratio_med={np.median(a/np.array(base)):.4f}" if base is not None else ""
    print(f"{tag} med={np.median(a):.4f} p10={np.percentile(a,10):.4f} p90={np.percentile(a,90):.4f} "
          f"min={a.min():.4f} max={a.max():.4f} share_gt1={(a>1).mean():.4f} share_gt2={(a>2).mean():.4f}{extra}")
    return a

def trade_removed(trades, k, key_idx, slot_final):
    # 槽终值含窗末未平仓市值; 剔除已完成笔因子置1 => 该槽终值除以被剔因子乘积(后续及未平仓同比例缩放)
    top = sorted(trades, key=lambda tr: tr[key_idx], reverse=True)[:k]
    div = np.ones(8)
    for tr in top: div[tr[6]] *= (1 + tr[4])
    return float((slot_final/div).sum()), float(slot_final.sum()), top

def analyze(label, a, b, full=False):
    ss, ee = win(a, b); cands = cand_lists(ss, ee)
    base, dds, ntr = [], [], []
    day_rem = {k: [] for k in KS}; tr_rem = {k: [] for k in KS}; contrib5 = []
    day_logshare = {k: [] for k in KS}; top_day_ret, kth_day_ret = [], []
    top_tr_rn, kth_tr_rn = [], []
    top_dates, top_trades, all_trades, seed_rows = Counter(), Counter(), [], []
    for sd in SEEDS:
        eq, tr, open_pos = run(sd, COST, ss, ee, cands, P_coarse)
        slot_final = np.full(8, 1.0/8)
        for t_ in tr: slot_final[t_[6]] *= (1 + t_[4])
        for j, ent_, i_, cap_ in open_pos:
            assert abs(slot_final[j]-cap_) < 1e-12
            slot_final[j] = cap_ * P_coarse[ee, i_]/P_coarse[ent_, i_]
        base.append(eq[-1]); ntr.append(len(tr)); all_trades += tr
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
        r = eq[1:]/eq[:-1]-1
        order = np.argsort(-r)
        top_day_ret.append(r[order[0]]); kth_day_ret.append(r[order[4]])
        for dt_i in order[:5]: top_dates[days[ss+1+dt_i]] += 1
        for k in KS:
            idx = order[:k]
            rem = eq[-1]/np.prod(1+r[idx])
            if sd == 0 and k == 5:  # 置零复利等价性校验
                r0 = r.copy(); r0[idx] = 0
                assert abs(np.prod(1+r0)-rem) < 1e-12
            day_rem[k].append(rem)
            day_logshare[k].append(np.sum(np.log1p(r[idx]))/np.log(eq[-1]) if eq[-1] > 1 else np.nan)
            trem, recon, top = trade_removed(tr, k, 4, slot_final)
            assert abs(recon-eq[-1]) < 1e-9, (recon, eq[-1])
            tr_rem[k].append(trem)
            if k == 5:
                top_tr_rn.append(top[0][4]); kth_tr_rn.append(top[-1][4])
                for t_ in top: top_trades[(syms[t_[2]], days[t_[0]], days[t_[1]])] += 1
        # 贡献口径: key=cap_ent*rn, 临时拼元组第8位
        trc = [t_ + (t_[5]*t_[4],) for t_ in tr]
        contrib5.append(trade_removed(trc, 5, 7, slot_final)[0])
        seed_rows.append((sd, eq[-1], day_rem[5][-1], day_rem[10][-1], day_rem[20][-1],
                          tr_rem[5][-1], tr_rem[10][-1], tr_rem[20][-1], contrib5[-1]))
    print(f"WINDOW {label} {days[ss]}..{days[ee]} days={ee-ss+1} seeds=30 trades_med={np.median(ntr):.0f} dd_med={np.median(dds):.4f}")
    dist(f"BASE {label}", base)
    if label == 'FULL':
        assert abs(np.median(base)-2.7307) < 0.00005, "replica failed"
        print("REPLICA_OK med=2.7307")
    for k in KS:
        dist(f"DAYREM {label} k={k}", day_rem[k], base)
        print(f"DAYREM {label} k={k} logshare_med={np.nanmedian(day_logshare[k]):.4f}")
        dist(f"TRADEREM {label} k={k}", tr_rem[k], base)
    dist(f"CONTRIBREM {label} k=5", contrib5, base)
    print(f"TOPDAY {label} max_ret_med={np.median(top_day_ret):.4f} fifth_ret_med={np.median(kth_day_ret):.4f}")
    print(f"TOPTR {label} max_rn_med={np.median(top_tr_rn):.4f} fifth_rn_med={np.median(kth_tr_rn):.4f}")
    if full:
        for row in seed_rows:
            print("SEED %d base=%.4f day5=%.4f day10=%.4f day20=%.4f tr5=%.4f tr10=%.4f tr20=%.4f contrib5=%.4f" % row)
        print("TOPDATES_FREQ " + " ".join(f"{d}:{c}" for d, c in top_dates.most_common(10)))
        print("TOPTRADES_FREQ " + " ".join(f"{s}@{e}..{x}:{c}" for (s, e, x), c in top_trades.most_common(10)))
        g = defaultdict(list)
        for ent, _x, _i, _r, rn, _c, _j in all_trades:
            g[datetime.date.fromisoformat(days[ent]).isocalendar()[:2]].append(rn)
        wm = np.array([np.mean(v) for v in g.values()])
        print(f"WEEKLY weeks={len(wm)} wk_mean={wm.mean():.5f} wk_t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.3f}")
        # elig日等权对照同法剔除
        eq = [1.0]
        for t in range(ss+1, ee+1):
            m = elig[t-1] & traded[t]
            eq.append(eq[-1]*(1+(float(Rc[t, m].mean()) if m.sum() else 0.0)))
        eq = np.array(eq); r = eq[1:]/eq[:-1]-1; order = np.argsort(-r)
        print(f"EW base={eq[-1]:.4f} dd={np.min(eq/np.maximum.accumulate(eq)-1):.4f} " +
              " ".join(f"day{k}rem={eq[-1]/np.prod(1+r[order[:k]]):.4f}" for k in KS))

analyze('FULL', '2021-01-04', '2026-11-30', full=True)
analyze('2021-23', '2021-01-04', '2023-12-31')
analyze('2024-26', '2024-01-01', '2026-11-30')
print("TRIALS configs=7 removal diagnostics/window (day3+trade3+contrib1), frozen rule, descriptive")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
