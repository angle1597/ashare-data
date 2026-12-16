#!/usr/bin/env python3
"""5203 62池打乱标签检验: 打乱入池(信号)日期200次, 终值分布与真实对比.

冻结口径=3071/5017/5194爆发日版: 主板/含退市/PIT逐日isST剔除/上市>=120日/价>=3/
近60日无|单日收益|>25%; 候选=20日涨幅分位>0.6 + 20日均成交额分位<=0.2 +
相对60日高回撤分位<=0.2; T日信号/T+1收盘买(复核资格/有成交/非封涨停)/8槽等权/
持10日收盘卖/封跌停停牌顺延/信号日候选>20爆发日不进槽/无大盘门; 成本加性 cap*=(1+r-cost).
真实: 30种子0-29, 对账5194终值中位2.7307@0.5%.
打乱: 把信号日候选池整体(池内股票与池规模不变)随机重排到别的入场日, 爆发日规则
随池规模走, 入场日仍按真实日复核 elig/traded/非封涨停; 每置换用选股种子0-4跑5次取
终值中位为该置换统计量, 共200次. 主检验=全窗打乱; 敏感性=仅在同一自然年内打乱
(保留年度构成/资格时代). p=(1+#{null>=real})/201.
依赖本地缓存 ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz.
"""
import os, datetime as dt
import numpy as np

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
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
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o + 0.5)/len(idx)
    return P
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1 + Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
pool = [np.where(mask[t])[0] for t in range(T)]          # 信号日候选池(股票下标)
pooln = np.array([len(p) for p in pool])
COSTS = [0.0025, 0.005, 0.01]
Pl = P.tolist(); traded_l = traded.tolist(); dnS_l = dnS.tolist()

def build_cands(s, e, src_of_entry):
    """src_of_entry: dict/array entry_day t -> source signal day. 返回 cands dict, funnel统计."""
    cands = {}; burst = 0; raw = 0; kept = 0; ndays = 0
    for t in range(s, e):
        src = src_of_entry[t]; ndays += 1; raw += int(pooln[src])
        if pooln[src] > 20: burst += 1; continue
        idx = pool[src]
        if len(idx) == 0: continue
        ok = traded[t, idx] & ~luS[t, idx] & elig[t, idx]
        sel = idx[ok]
        kept += len(sel)
        if len(sel): cands[t] = sel.tolist()
    return cands, dict(burst=burst, ndays=ndays, raw_per_day=raw/ndays, kept_per_day=kept/ndays)

def engine(s, e, cands, seeds, curve=False):
    """8槽引擎, 与5194逐字同逻辑(选股rng=default_rng(seed).choice). 返回fin/mdd/ntr[/curves]."""
    nc = len(COSTS); fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc))
    ntr = np.zeros(len(seeds)); curves = []
    for ki, k in enumerate(seeds):
        rng = np.random.default_rng(k)
        cap = [[1/8]*nc for _ in range(8)]; hold = [-1]*8; ent = [0]*8; exd = [0]*8; ntl = 0
        eq = np.zeros((e - s + 1, nc)) if curve else None
        for t in range(s, e + 1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded_l[t][i] and not dnS_l[t][i] or t == e):
                    r = Pl[t][i]/Pl[ent[j]][i] - 1
                    cap[j] = [cap[j][c]*(1 + r - COSTS[c]) for c in range(nc)]
                    hold[j] = -1; ntl += 1
            if t < e and t in cands:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t + 10
            if curve:
                v = [0.0]*nc
                for j in range(8):
                    i = hold[j]
                    f = Pl[t][i]/Pl[ent[j]][i] if i >= 0 else 1.0
                    for c in range(nc): v[c] += cap[j][c]*f
                eq[t - s] = v
        # 终值=期末净值eq[-1]口径(5194): 未到期持仓按P[e]/P[ent]盯市,未扣成本
        fin[ki] = [sum(cap[j][c]*(Pl[e][hold[j]]/Pl[ent[j]][hold[j]] if hold[j] >= 0 else 1.0)
                       for j in range(8)) for c in range(nc)]
        ntr[ki] = ntl
        if curve:
            pk = np.maximum.accumulate(eq, 0); mdd[ki] = (eq/pk - 1).min(0); curves.append(eq)
    return fin, mdd, ntr, (np.array(curves) if curve else None)

def window(start, end):
    s = days.index(next(x for x in days if x >= start))
    e = max(i for i, x in enumerate(days) if x <= end)
    return s, e

# ---- 真实 ----
s, e = window("2021-01-04", "2026-11-30")
real_src = {t: t - 1 for t in range(s, e)}
cands_real, fun_real = build_cands(s, e, real_src)
fin_r, mdd_r, ntr_r, curves_r = engine(s, e, cands_real, list(range(30)), curve=True)
real_med = np.median(fin_r, 0)
print(f"[REAL] burst={fun_real['burst']}/{fun_real['ndays']} pool_raw/day={fun_real['raw_per_day']:.2f} "
      f"kept_after_entry_check/day={fun_real['kept_per_day']:.2f} trades_med={np.median(ntr_r):.0f}")
for c, cost in enumerate(COSTS):
    f = fin_r[:, c]
    print(f"  cost{cost*100:.2f}% med={np.median(f):.4f} p10={np.percentile(f,10):.4f} "
          f"p90={np.percentile(f,90):.4f} mdd_med={np.median(mdd_r[:,c]):.4f}")
print(f"REPLICA med@0.5%={real_med[1]:.4f} target5194=2.7307 diff={real_med[1]-2.7307:+.6f}")
assert abs(real_med[1] - 2.7307) < 5e-4, "replica fail, stop"

# ---- 打乱200次 ----
entry_days = list(range(s, e)); sig_days = [t - 1 for t in entry_days]
def shuffle_run(mode, nperm=200, pick_seeds=(0, 1, 2, 3, 4)):
    null_med = np.zeros((nperm, len(COSTS))); null_all = []
    kept = []; burst = []; ntr_all = []
    years = {}
    for t, sg in zip(entry_days, sig_days): years.setdefault(days[sg][:4], []).append((t, sg))
    for i in range(nperm):
        rng = np.random.default_rng(520300 + i)
        if mode == "full":
            perm = rng.permutation(sig_days)
            src = {t: int(perm[k]) for k, t in enumerate(entry_days)}
        else:  # within-year
            src = {}
            for y, pairs in years.items():
                sgs = [sg for _, sg in pairs]; perm = rng.permutation(sgs)
                for (t, _), sg2 in zip(pairs, perm): src[t] = int(sg2)
        cands, fun = build_cands(s, e, src)
        fin, _, ntr, _ = engine(s, e, cands, list(pick_seeds), curve=False)
        null_med[i] = np.median(fin, 0); null_all.append(fin)
        kept.append(fun["kept_per_day"]); burst.append(fun["burst"]); ntr_all.append(np.median(ntr))
    return null_med, np.vstack(null_all), np.array(kept), np.array(burst), np.array(ntr_all)

for mode in ("full", "within_year"):
    nm, na, kept, burst, ntrn = shuffle_run(mode)
    print(f"[SHUFFLE {mode}] nperm=200 pick_seeds=0-4 kept/day med={np.median(kept):.2f} "
          f"burst med={np.median(burst):.0f} trades_med_of_perm={np.median(ntrn):.0f}")
    for c, cost in enumerate(COSTS):
        x = nm[:, c]; k = int((x >= real_med[c]).sum())
        print(f"  cost{cost*100:.2f}% null_med_of_meds={np.median(x):.4f} p10={np.percentile(x,10):.4f} "
              f"p90={np.percentile(x,90):.4f} mean={x.mean():.4f} sd={x.std(ddof=1):.4f} max={x.max():.4f} "
              f"real={real_med[c]:.4f} #null>=real={k}/200 p={(1+k)/201:.4f} "
              f"real_pct_rank={100*(x < real_med[c]).mean():.1f} "
              f"all1000_med={np.median(na[:,c]):.4f} all1000_#>=real={int((na[:,c] >= real_med[c]).sum())}/1000")

# ---- 两段/逐年/周t (真实, 沿5194口径复算) ----
for tag, (a, b) in [("SEG 2021-23", ("2021-01-04", "2023-12-29")), ("SEG 2024-26", ("2024-01-02", "2026-11-30"))]:
    ss, ee = window(a, b)
    cc, ff = build_cands(ss, ee, {t: t - 1 for t in range(ss, ee)})
    fin, mdd, ntr, _ = engine(ss, ee, cc, list(range(30)), curve=True)
    print(f"[{tag}] burst={ff['burst']}/{ff['ndays']} trades_med={np.median(ntr):.0f} " +
          " ".join(f"cost{COSTS[c]*100:.2f}% med={np.median(fin[:,c]):.4f}" for c in range(3)))
for y in range(2021, 2027):
    ss, ee = window(f"{y}-01-01", min(f"{y}-12-31", "2026-11-30"))
    cc, ff = build_cands(ss, ee, {t: t - 1 for t in range(ss, ee)})
    fin, mdd, ntr, _ = engine(ss, ee, cc, list(range(30)), curve=True)
    print(f"[YEAR {y}] cost0.50% med={np.median(fin[:,1]):.4f}")
cur = np.median(curves_r[:, :, 1], axis=0); dd = days[s:e+1]
lr = np.diff(np.log(cur)); br = mret[s+1:e+1]; wk = {}
for i, x in enumerate(dd[1:]):
    key = dt.date.fromisoformat(x).isocalendar()[:2]; wk.setdefault(key, [0.0, 0.0])
    wk[key][0] += lr[i]; wk[key][1] += br[i]
a = np.array([wk[k][0] for k in sorted(wk)]); b = np.array([wk[k][1] for k in sorted(wk)])
ex = a - b; tstat = ex.mean()/(ex.std(ddof=1)/np.sqrt(len(ex)))
print(f"WEEKLY real cost0.50% n={len(ex)} excess_mean={ex.mean():.6f} t={tstat:.4f} (vs mainboard EQW, median curve)")
print("formal_pass=0 (打乱标签审计;未做五线+代码末位奇偶分半,不报过线;62纸面HOLD 0/30不变)")
