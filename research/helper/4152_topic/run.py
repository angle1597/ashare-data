#!/usr/bin/env python3
"""4152 62规则参数邻域: 价格门槛3元+-0.5 x 财报门槛, 各格扣0.5%终值中位. paper only, formal_pass=0.
预定邻域网格(写死,全报不挑优,不扫阈值救活): 价格门槛 {2.5,3.0,3.5} x 财报门 {无门, netProfit>=0, epsTTM>=0} = 9格.
价格门槛进入 elig(Cf>=门槛), 故分位宇宙与冷门三过滤随门槛重算; 其余冻结: 主板/PIT isST<0.5/nhist>=120/
bad60=0, 冷门三过滤(20日涨幅分位>0.6+20日均成交额分位<=0.2+相对60日高回撤分位<=0.2), 信号t-1,
入场t收盘, 持10日T+1, 8槽, 爆发日候选>20不进槽, 30种子0-29, 窗口2021-01-04..2026-11-30, 往返成本0.5%.
财报门沿4102/4049: fin_bs.parquet, pubDate对齐(信号日t-1时 pubDate<=t-1 最新报告), 只过滤入场候选,
无已知值剔除; 无扣非字段(4049已核). 基线格(3.0,无门)须复现2.7307 assert.
试验计数: 9格预定邻域描述, 非选优; 任一格高不报过线(样本内启发+多重试验未校正), formal_pass=0写死.
复跑: python3 run.py > output.txt (只读 ~/workspace/18w-work 本地面板+fin_bs)
"""
import pathlib, datetime, warnings, sys, os
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))  # pyarrow, 同4102
import numpy as np, pandas as pd
W = pathlib.Path.home() / "workspace"
d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float); T, N = C.shape
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=9 (prespecified 3x3 neighborhood grid, all cells reported, no selection)")
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
nhist = np.cumsum(traded, 0); P = np.cumprod(1+Rc, axis=0)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with warnings.catch_warnings():
    warnings.simplefilter("ignore"); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL62 window {days[s]}..{days[e]} days={e-s+1}")

# 财报 pubDate 对齐网格 (4102 逐字口径)
fin = pd.read_parquet(W / "18w-work/data/fin_bs.parquet")
fin['pub'] = pd.to_datetime(fin.pubDate, errors='coerce'); fin['stat'] = pd.to_datetime(fin.statDate, errors='coerce')
for c in ('netProfit', 'epsTTM'): fin[c] = pd.to_numeric(fin[c], errors='coerce')
fin['code2'] = fin.code.str.replace('.', '', regex=False)
cidx = {s_: i for i, s_ in enumerate(syms)}
fin = fin[fin.code2.isin(cidx) & fin.pub.notna() & fin.stat.notna()].copy()
print(f"FIN usable_rows={len(fin)} codes={fin.code2.nunique()}/{N} pub_range={fin.pub.min().date()}..{fin.pub.max().date()}")
day_ord = np.array([datetime.date.fromisoformat(x).toordinal() for x in days])
def align_grid(field):
    G = np.full((T, N), np.nan)
    f = fin.sort_values(['pub', 'stat'])
    for code2, g in f.groupby('code2', sort=False):
        keys = np.array([x.toordinal() for x in g.pub.dt.date])
        idx = np.searchsorted(keys, day_ord, side='right') - 1
        ok = idx >= 0; G[ok, cidx[code2]] = g[field].to_numpy(float)[idx[ok]]
    return G
GATES = {'none': None, 'netProfit>=0': align_grid('netProfit') >= 0, 'epsTTM>=0': align_grid('epsTTM') >= 0}

def build(price_floor):
    elig = main & traded & (nhist >= 120) & (Cf >= price_floor) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
    def pct(x):
        Pp = np.full_like(x, np.nan)
        for t in range(T):
            ii = np.where(elig[t])[0]
            if len(ii) < 300: continue
            o = np.argsort(np.argsort(x[t, ii])); Pp[t, ii] = (o+0.5)/len(ii)
        return Pp
    mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
    return elig, mask

def cand_lists(elig, mask, gate):
    out = {}
    for t in range(s, e):
        if int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t] & ~luS[t]
        if gate is not None: mm = mm & gate[t-1]
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run62(seed, cand_v, cost=0.005):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); entries = 0
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                cap[j] *= (1 + P[t, i]/P[ent[j], i] - 1 - cost); hold[j] = -1
        if t < e and t in cand_v:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cand_v[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; entries += 1
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
        eq[t-s] = v.sum()
    return eq, entries

for pf in (2.5, 3.0, 3.5):
    elig, mask = build(pf)
    cn = np.array([int(mask[t].sum()) for t in range(s, e)])
    print(f"FUNNEL price_floor={pf} cand_raw_total={int(cn.sum())} cand/day_median={np.median(cn):.1f} burst_days_gt20={int((cn>20).sum())}/{len(cn)} elig/day_median={np.median([int(elig[t].sum()) for t in range(s,e)]):.0f}")
    for gname, gate in GATES.items():
        cv = cand_lists(elig, mask, gate)
        ncand = sum(len(v) for v in cv.values())
        terms, dds, ents = [], [], []
        for sd in range(30):
            eq, nent = run62(sd, cv); terms.append(eq[-1]); ents.append(nent)
            dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
        terms = np.array(terms)
        print(f"CELL price_floor={pf} fin_gate={gname} candidates={ncand} entries_per_seed_median={np.median(ents):.0f} "
              f"term_median_cost005={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} dd_median={np.median(dds):.4f}")
        if pf == 3.0 and gname == 'none':
            assert abs(np.median(terms) - 2.7307) < 0.00005, "62 replica failed, stop"
            print("REPLICA_OK 62 baseline cell (3.0,none)=2.7307")
print("NOTE neighborhood description only; best cell must not be selected/reported as passing (in-sample inspired, multiple trials uncorrected)")
print("formal_pass=0 (parameter-neighborhood descriptive audit only; no threshold scan for selection, downgrade observation)")
