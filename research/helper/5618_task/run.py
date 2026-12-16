#!/usr/bin/env python3
"""5618 62冷门池候选层最差10笔与最好10笔归因(6258笔10日净收益@0.5%排序)。
引擎逐字复用5601_task/run.py前段(62冻结规则/SHA门/窗口2021-01-04..2026-11-30/8槽/
爆发日候选>20不进槽/信号次日收盘买持10日/跌停停牌顺延/30种子),assert复现2.7307;
仅追加候选层逐笔归因+剔除top10池均值/同种子重跑终值。原因只列本地可核实机械事实
(封死/ST/停牌/顺延),名称与涨跌原因未核实不编。formal_pass=0,不报过线。"""
import datetime as dt, hashlib, math, pathlib, time
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw

t0 = time.time()
W = pathlib.Path.home() / "workspace"
WORK = W / "18w-work"; DATA = WORK / "data"
COSTS = (0.0025, 0.005, 0.01)
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
assert sha(DATA/'cache_full5_v2.npz') == 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(WORK/'bs_aligned_v2.npz') == '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('SHA GATE PASSED v2', flush=True)
d = np.load(DATA/'cache_full5_v2.npz', allow_pickle=False)
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape; assert (T, N) == (1500, 3446)
bs = np.load(WORK/'bs_aligned_v2.npz', allow_pickle=False)
isST = bs['isST'].astype(bool); ISST = bs['isST'].astype(float)
assert list(bs['days']) == days and list(bs['syms']) == syms
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
yrs = np.array([int(x[:4]) for x in days])
s = days.index('2021-01-04'); e = days.index('2026-11-30')
print(f'v2 T={T} N={N} window {days[s]}..{days[e]}', flush=True)

# ================= 62 (verbatim 5540) =================
main = np.array([x[2:5] in ('600','601','603','605','000','001','002','003') for x in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig_base = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
elig_np = main & traded & (nhist >= 120) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, elig):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
def make_mask(elig):
    return elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
mask_base, mask_np = make_mask(elig_base), make_mask(elig_np)
P_coarse = np.cumprod(1+Rc, axis=0)
def cand_lists62(mask, elig, sealed_excl=True):
    out = {}
    for t in range(s, e):
        if int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t]
        if sealed_excl: mm = mm & ~luS[t]
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out
def pool_count(c): return sum(len(v) for v in c.values())
def exit62(t, i):
    for u in range(t+10, e+1):
        if traded[u, i] and not dnS[u, i]: return u
    return e
def run62(seed, cands, cost, force_lt3_10d=False):
    """verbatim 5540 run62; force_lt3_10d=True is diagnostic C only (non-executable)."""
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); trades = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e
                                           or (force_lt3_10d and Cf[ent[j], i] < 3)):
                r = P_coarse[t, i]/P_coarse[ent[j], i]-1; fac = 1 + r - cost
                cap[j] *= fac; trades.append((int(ent[j]), int(i), float(fac), int(t))); hold[j] = -1
        if t < e and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * P_coarse[t, hold[j]] / P_coarse[ent[j], hold[j]]
        eq[t-s] = v.sum()
    return eq, trades

cands_base = cand_lists62(mask_base, elig_base)
cands_np = cand_lists62(mask_np, elig_np)

# ================= 5618 top/bottom10 attribution (appended; engine above verbatim 5601) =================
# Candidate layer: every (entry t, sym i) in cands_base (6258). Hypothetical 10d net @0.5%:
# exit = exit62(t,i) (first traded & not dnS at >=t+10, else sample end e, same as engine);
# gross = P_coarse[exit]/P_coarse[t]-1; net = gross-0.005; fac = 1+net (engine fac口径).
# Reasons: only mechanically verifiable flags from local data (sealed luS/dnS, PIT isST,
# suspension=!traded, |R|>0.25 bad days, exit deferral/truncation). No name field in
# local data and no news/announcement check -> name & price-move cause = 未核实.
COST = 0.005
assert pool_count(cands_base) == 6258, pool_count(cands_base)
print(f'POOL candidates={pool_count(cands_base)} entry_days={len(cands_base)} '
      f'symbols={len({int(i) for v in cands_base.values() for i in v})}', flush=True)

# baseline engine terminal (assert 2.7307) + realized incidence of extremes
base_terms, base_trades, base_dds = [], [], []
for sd in range(30):
    eq, tr = run62(sd, cands_base, COST)
    base_terms.append(float(eq[-1])); base_trades.append(tr); base_dds.append(float(np.min(eq/np.maximum.accumulate(eq)-1)))
base_terms = np.array(base_terms)
print(f'BASE terminal_med={np.median(base_terms):.4f} p10={np.percentile(base_terms,10):.4f} '
      f'p90={np.percentile(base_terms,90):.4f} dd_med={np.median(base_dds):.4f} '
      f'trades_med={np.median([len(t) for t in base_trades]):.0f}', flush=True)
assert abs(float(np.median(base_terms)) - 2.7307) < 5e-5, np.median(base_terms)
print('ASSERT reproduce_5601_baseline_med@0.5%=2.7307 OK', flush=True)
realized = {}
for tr in base_trades:
    for en, i, fac, ex in tr:
        realized[(en, i)] = realized.get((en, i), 0) + 1

rows = []
for t in sorted(cands_base):
    for i in cands_base[t]:
        i = int(i); u = int(exit62(t, i))
        gross = float(P_coarse[u, i]/P_coarse[t, i]-1); net = gross-COST; fac = 1+net
        hold = slice(t+1, u+1)
        defer = u-(t+10) if t+10 <= e else -1  # -1: truncated, t+10 beyond sample end
        rows.append(dict(t=t, i=i, u=u, gross=gross, net=net, fac=fac, hold_days=u-t,
                         defer=defer,
                         lu_days=int(luS[hold, i].sum()), dn_days=int(dnS[hold, i].sum()),
                         st_days=int(isST[hold, i].sum()), susp_days=int((~traded[hold, i]).sum()),
                         bad_days=int(bad[hold, i].sum()),
                         entry_st=bool(isST[t, i]), entry_lu=bool(luS[t, i]),
                         entry_px=float(Cf[t, i]), exit_px=float(Cf[u, i]),
                         seeds_traded=int(realized.get((t, i), 0))))
assert len(rows) == 6258
rows_sorted = sorted(rows, key=lambda r: r['net'], reverse=True)
top10, bot10 = rows_sorted[:10], rows_sorted[-10:][::-1]  # bot worst first

def reason(r):
    parts = []
    if r['defer'] > 0:
        # why deferred: days t+10..u-1 unsellable
        seg = slice(r['t']+10, r['u'])
        parts.append(f"离场顺延{r['defer']}日(跌停封死{int(dnS[seg, r['i']].sum())}日/停牌{int((~traded[seg, r['i']]).sum())}日)")
    elif r['defer'] < 0:
        parts.append(f"样本末截尾(持有{r['hold_days']}日<10)")
    elif r['u'] == e and not (traded[e, r['i']] and not dnS[e, r['i']]):
        parts.append('样本末截尾(末日不可卖)')
    else:
        parts.append('正常10日离场')
    parts.append(f"持有期涨停封死{r['lu_days']}日/跌停封死{r['dn_days']}日/ST{r['st_days']}日/停牌{r['susp_days']}日/|R|>25%异常{r['bad_days']}日")
    parts.append(f"入场ST={'是' if r['entry_st'] else '否'}")
    parts.append('名称/涨跌原因未核实')
    return ';'.join(parts)

for tag, grp in (('TOP', top10), ('BOT', bot10)):
    for k, r in enumerate(grp, 1):
        print(f"{tag}{k} code={syms[r['i']]} entry={days[r['t']]} exit={days[r['u']]} "
              f"net={r['net']:+.4f} gross={r['gross']:+.4f} fac={r['fac']:.4f} "
              f"entry_px={r['entry_px']:.2f} exit_px={r['exit_px']:.2f} hold={r['hold_days']}d "
              f"seeds_traded={r['seeds_traded']}/30 reason={reason(r)}", flush=True)

nets = np.array([r['net'] for r in rows]); facs = np.array([r['fac'] for r in rows])
logs = np.log(facs)
top_nets = np.array([r['net'] for r in top10]); bot_nets = np.array([r['net'] for r in bot10])
mask_ex = np.ones(len(rows), bool)
pos = {id(r): k for k, r in enumerate(rows)}
for r in top10: mask_ex[pos[id(r)]] = False
ex_nets, ex_logs = nets[mask_ex], logs[mask_ex]
print(f"POOLSTAT n={len(nets)} mean_net={nets.mean():+.6f} median_net={np.median(nets):+.6f} "
      f"win_rate={(nets>0).mean():.4f} sum_net={nets.sum():+.4f} sum_log={logs.sum():+.4f} "
      f"mean_log={logs.mean():+.6f} p10={np.percentile(nets,10):+.4f} p90={np.percentile(nets,90):+.4f}", flush=True)
print(f"TOP10STAT mean_net={top_nets.mean():+.6f} sum_net={top_nets.sum():+.4f} "
      f"share_of_pool_sum_net={top_nets.sum()/nets.sum():.4f} "
      f"share_of_pool_sum_log={np.log(1+top_nets).sum()/logs.sum():.4f} "
      f"share_of_positive_sum={top_nets.sum()/nets[nets>0].sum():.4f} "
      f"count_share={10/len(nets):.4f}", flush=True)
print(f"BOT10STAT mean_net={bot_nets.mean():+.6f} sum_net={bot_nets.sum():+.4f} "
      f"share_of_negative_sum={bot_nets.sum()/nets[nets<0].sum():.4f}", flush=True)
print(f"EXTOP10 n={len(ex_nets)} mean_net={ex_nets.mean():+.6f} median_net={np.median(ex_nets):+.6f} "
      f"win_rate={(ex_nets>0).mean():.4f} sum_net={ex_nets.sum():+.4f} sum_log={ex_logs.sum():+.4f} "
      f"mean_delta={ex_nets.mean()-nets.mean():+.6f} mean_ratio={ex_nets.mean()/nets.mean():.4f}", flush=True)
# concentration ladder (diagnostic only)
for k in (1, 5, 10, 20, 63, 126):
    srt = np.sort(nets)[::-1][:k]
    print(f"CONC top{k} sum_net={srt.sum():+.4f} share_of_pool_sum_net={srt.sum()/nets.sum():.4f}", flush=True)
# year / symbol concentration of extremes
from collections import Counter
print(f"TOP10 years={dict(sorted(Counter(days[r['t']][:4] for r in top10).items()))} "
      f"distinct_codes={len({r['i'] for r in top10})}", flush=True)
print(f"BOT10 years={dict(sorted(Counter(days[r['t']][:4] for r in bot10).items()))} "
      f"distinct_codes={len({r['i'] for r in bot10})}", flush=True)
print(f"TOP10 seeds_traded_total={sum(r['seeds_traded'] for r in top10)} "
      f"BOT10 seeds_traded_total={sum(r['seeds_traded'] for r in bot10)} "
      f"(of 30 seeds x ~911 trades; candidate extreme != realized slot trade)", flush=True)

# terminal contribution: rerun engine same 30 seeds with exactly top10 (t,i) removed
# from candidate lists (slots refill from remaining candidates; lookahead-selected
# removal = diagnostic attribution only, NOT a tradable rule / filter).
top_set = {(r['t'], r['i']) for r in top10}
cands_ex = {}
for t, v in cands_base.items():
    vv = np.array([int(i) for i in v if (t, int(i)) not in top_set], dtype=int)
    if len(vv): cands_ex[t] = vv
assert pool_count(cands_ex) == 6258-10
ex_terms, ex_trades = [], []
for sd in range(30):
    eq, tr = run62(sd, cands_ex, COST)
    ex_terms.append(float(eq[-1])); ex_trades.append(tr)
ex_terms = np.array(ex_terms)
print(f"EXTOP10_TERMINAL med={np.median(ex_terms):.4f} p10={np.percentile(ex_terms,10):.4f} "
      f"p90={np.percentile(ex_terms,90):.4f} trades_med={np.median([len(t) for t in ex_trades]):.0f} "
      f"med_delta={np.median(ex_terms)-np.median(base_terms):+.4f} "
      f"med_ratio={np.median(ex_terms)/np.median(base_terms):.4f} "
      f"paired_med_ratio={np.median(ex_terms/base_terms):.4f} "
      f"seeds_lower={int((ex_terms<base_terms).sum())}/30", flush=True)

# pure same-path contribution (no refill / no RNG reshuffle): slot-log approx exp(sum log fac/8)
# per seed over realized trades; ex-top = drop only realized trades matching top10 (fac->1).
def slotlog(tr, drop=None):
    return math.exp(sum(math.log(fac)/8 for en,i,fac,ex in tr if not (drop and (en,i) in drop)))
sl_base=np.array([slotlog(tr) for tr in base_trades])
sl_ex=np.array([slotlog(tr, top_set) for tr in base_trades])
print(f"SLOTLOG base_med={np.median(sl_base):.4f} extop10_realized_med={np.median(sl_ex):.4f} "
      f"med_ratio={np.median(sl_ex)/np.median(sl_base):.4f} paired_med_ratio={np.median(sl_ex/sl_base):.4f} "
      f"seeds_with_top10={int(sum(any((en,i) in top_set for en,i,fac,ex in tr) for tr in base_trades))}/30", flush=True)
print(f'ELAPSED_SEC {time.time()-t0:.1f}', flush=True)
print('formal_pass=0')
print('DONE 5618')
