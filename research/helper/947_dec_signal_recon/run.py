#!/usr/bin/env python3
"""947 冷门延段12月信号对账: 942延后面板(至2026-12-11)列2026-12-01..12-11
冷门候选/门状态/入场, 与921纸面日志26列模板逐字段对齐, 缺字段标未核实.
主口径=921/913/942: 信号日D, mask[D-1], 门engine=above[D](等权lvl>MA20同日收盘),
pool=mask[D-1]&traded[D]&~luS[D]&elig[D], 引擎D收盘入场8槽持10日;
纸面假设D+1开盘成交(921). 对照口径=943引擎: 门above[D-1], 候选
mask[D-1]&traded[D]&~luS[D](无elig[D]过滤), D收盘入场. 两口径差异逐日打印.
冻结规则不调参 trials=1. 全程冷门回测(2021-01-04..2026-12-11,30 seeds,三档成本)
仅供P2固定表锚定, 与942逐位对账. 12-09..11 isST源缺失占位False未核实(942).
实际纸面空槽/在持/选股seed未核实, 对账行非正式纸面信号. 纸面研究, 不下单."""
import os, csv, hashlib, warnings, datetime as dt
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.expanduser('~/workspace/helper942')
CACHE, BS = f'{SRC}/cache_full5_v3_ext.npz', f'{SRC}/bs_aligned_v3_ext.npz'
COSTS = (0.0025, 0.005, 0.01)
HEADER921 = ("record_id,row_type,signal_date,record_time,data_through,gate_above_prev,"
             "gate_above_engine,pool_n_provisional_0932,pool_n_engine,free_slots_before,"
             "slot_id,sym,pick_method,eps_ttm,signal_close_prev,assumed_exec_date,"
             "assumed_exec_open,exec_status,planned_exit_date,exit_price,ret_gross,"
             "cost_assumed,ret_net,status,rules_version,notes").split(',')
for f in (CACHE, BS):
    print(f"MANIFEST947 {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
d = np.load(CACHE); O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(BS); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"PANEL947 {T}x{N} {days[0]}..{days[-1]} main={int(main.sum())} ext_isST_unverified=2026-12-09..2026-12-11")
# ---- features: 921/942 verbatim formulas ----
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all='ignore'): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(off60) <= 0.2) & (pct(amt20) <= 0.2)
Rc = np.where(bad, 0., R); P = np.cumprod(1+Rc, axis=0)
m_ew = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_ew[t]].mean() if m_ew[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma20
di = {x: i for i, x in enumerate(days)}
# ---- Dec funnel + 921-aligned rows ----
dec = [x for x in days if '2026-12-01' <= x <= '2026-12-11']
print(f"DEC947 trading_days={dec} n={len(dec)}")
rows = []; funnel = []
for ds in dec:
    t = di[ds]
    pool_raw = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    pool_eng = pool_raw if above[t] else np.array([], dtype=int)
    pool943_raw = np.where(mask[t-1] & traded[t] & ~luS[t])[0]
    pool943 = pool943_raw if above[t-1] else np.array([], dtype=int)
    prov = int((mask[t-1] & elig[t-1]).sum())
    funnel.append((ds, bool(above[t-1]), bool(above[t]), int(mask[t-1].sum()), prov,
                   len(pool_raw), len(pool_eng), len(pool943_raw), len(pool943)))
    print(f"FUNNEL947 {ds} gate_prev={bool(above[t-1])} gate_engine={bool(above[t])} "
          f"mask_prev_n={int(mask[t-1].sum())} mask_prev_syms={sorted(syms[i] for i in np.where(mask[t-1])[0])} "
          f"pool_n_provisional_0932={prov} pool_raw_n={len(pool_raw)} pool_n_engine={len(pool_eng)} "
          f"pool_syms={sorted(syms[i] for i in pool_eng)} pool943_raw_n={len(pool943_raw)} "
          f"pool943_n={len(pool943)} pool943_syms={sorted(syms[i] for i in pool943)} "
          f"elig_n={int(elig[t].sum())} traded_n={int(traded[t].sum())} "
          f"isST_src={'unverified_placeholder_False' if ds >= '2026-12-09' else 'panel'}")
    base = dict(record_time='09:32', signal_date=ds, data_through=days[t-1],
                gate_above_prev=str(bool(above[t-1])), gate_above_engine=str(bool(above[t])),
                pool_n_provisional_0932=prov, pool_n_engine=len(pool_eng),
                free_slots_before='未核实(实际在持/空槽无纸面日志回填)',
                eps_ttm='未核实(875未定版:913引擎无eps过滤,frozen含eps过滤)',
                cost_assumed='0.005', rules_version='913引擎口径_DRAFT未定版(875门时点/eps待定版)')
    if len(pool_eng) == 0:
        reason = '门关(gate_engine=False)' if not above[t] else '门开但pool=0'
        rows.append({**base, 'record_id': f'RECON-{ds}-NO_SIGNAL', 'row_type': 'NO_SIGNAL_DAY',
                     'slot_id': '', 'sym': '', 'pick_method': '', 'signal_close_prev': '',
                     'assumed_exec_date': '', 'assumed_exec_open': '', 'exec_status': '',
                     'planned_exit_date': '', 'exit_price': '', 'ret_gross': '', 'ret_net': '',
                     'status': 'RECON_no_signal',
                     'notes': f'对账行非正式纸面信号;{reason};943口径pool943_n={len(pool943)}'
                              + (';isST未核实(延段占位)' if ds >= '2026-12-09' else '')})
    for k, i in enumerate(sorted(pool_eng, key=lambda i: syms[i]), 1):
        ex = t+1
        if ex < T and np.isfinite(O[ex, i]):
            exec_date, exec_open = days[ex], f'{O[ex, i]:.4f}'
            sealed = bool(traded[ex, i] and O[ex, i] >= Cf[t, i]*1.095 and Cf[ex, i] >= Hf[ex, i]*0.999)
            exec_status = '未核实(一字涨停疑似不可成交,规则未定版只记录)' if sealed else '假设成交(纸面D+1开盘,非引擎D收盘)'
        elif ex < T:
            exec_date, exec_open, exec_status = days[ex], '未核实(次日无开盘价/停牌)', '未核实'
        else:
            exec_date, exec_open, exec_status = '未核实(面板外下一交易日)', '未核实', '未核实'
        px = ex+10
        planned = days[px] if px < T else '未核实(面板外,成交后第10个交易日)'
        rows.append({**base, 'record_id': f'RECON-{ds}-{syms[i]}', 'row_type': 'SIGNAL',
                     'slot_id': '未核实(槽位顺序仅对账编号%d)' % k, 'sym': syms[i],
                     'pick_method': 'pool全取假设(pool<=8;实际空槽/抽取seed未核实)' if len(pool_eng) <= 8
                                    else '未核实(pool>8须记rng_seed,实际未记录)',
                     'signal_close_prev': f'{Cf[t-1, i]:.4f}',
                     'assumed_exec_date': exec_date, 'assumed_exec_open': exec_open,
                     'exec_status': exec_status, 'planned_exit_date': planned,
                     'exit_price': '', 'ret_gross': '', 'ret_net': '', 'status': 'RECON_open',
                     'notes': '对账行非正式纸面信号;引擎口径D收盘入场持10日,纸面D+1开盘假设差未核实'
                              + (';isST未核实(延段占位)' if ds >= '2026-12-09' else '')})
print(f"HEADER947 {','.join(HEADER921)} cols={len(HEADER921)}")
for r in rows:
    print('ROW947 ' + ','.join(f'"{r[h]}"' if ',' in str(r[h]) else str(r[h]) for h in HEADER921))
with open(f'{HERE}/paper_log_recon_20261201_1211.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=HEADER921); w.writeheader(); w.writerows(rows)
sig = [r for r in rows if r['row_type'] == 'SIGNAL']
print(f"ROWS947 total={len(rows)} signal_rows={len(sig)} no_signal_rows={len(rows)-len(sig)} "
      f"signal_days={sorted({r['signal_date'] for r in sig})} csv=paper_log_recon_20261201_1211.csv(local)")
for h in HEADER921:
    vals = [str(r[h]) for r in rows]
    print(f"FIELD947 {h} filled={sum(1 for v in vals if v and '未核实' not in v)} "
          f"unverified={sum(1 for v in vals if '未核实' in v)} blank={sum(1 for v in vals if not v)}")
gate_days = sum(1 for x in funnel if x[2]); gate_prev_days = sum(1 for x in funnel if x[1])
print(f"SUM947 dec_days={len(dec)} gate_engine_open_days={gate_days} gate_prev_open_days={gate_prev_days} "
      f"pool_engine_total={sum(x[6] for x in funnel)} pool943_total={sum(x[8] for x in funnel)} "
      f"mask_prev_total={sum(x[3] for x in funnel)} "
      f"gate_disagree_days={[x[0] for x in funnel if x[1] != x[2]]}")
# ---- full cold engine (942 verbatim) for P2 anchor + Dec entries by seed ----
S = di['2021-01-04']; e = di['2026-12-11']
cands = [None]*T
for t in range(S, e):
    if not above[t]: continue
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx): cands[t] = idx
fin = np.zeros((30, 3)); mdds = np.zeros((30, 3)); ntr = np.zeros(30)
curves = []; dec_entries = {x: [] for x in dec}; dec_sym_hits = {}
for kk in range(30):
    rng = np.random.default_rng(kk); cap = np.full((8, 3), 1/8)
    hold = [-1]*8; ent = [0]*8; exd = [0]*8; eq = np.zeros((e-S+1, 3)); tl = 0
    ent_dec = {x: 0 for x in dec}
    for t in range(S, e+1):
        for j in range(8):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS)); hold[j] = -1; tl += 1
        if t < e and cands[t] is not None:
            free = [j for j in range(8) if hold[j] < 0]
            if free:
                held = {h for h in hold if h >= 0}; cl = [i for i in cands[t] if i not in held]
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+10
                    if days[t] in ent_dec:
                        ent_dec[days[t]] += 1
                        dec_sym_hits[(days[t], syms[i])] = dec_sym_hits.get((days[t], syms[i]), 0)+1
        v = cap.copy()
        for j in range(8):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
        eq[t-S] = v.sum(0)
    fin[kk] = eq[-1]; mdds[kk] = (eq/np.maximum.accumulate(eq, 0)-1).min(0)
    ntr[kk] = tl; curves.append(eq)
    for x in dec: dec_entries[x].append(ent_dec[x])
curves = np.array(curves)
def st(v): return float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90))
for ci, c in enumerate(COSTS):
    tm, t10, t90 = st(fin[:, ci]); dm, d10, d90 = st(mdds[:, ci])
    print(f"LEG947 cost={c:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
          f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} ntr_med={int(np.median(ntr))} seeds=30")
med_k = int(np.argsort(fin[:, 1])[15]); med = curves[med_k, :, 1]
dd = days[S:e+1]; yrs = np.array([int(x[:4]) for x in dd])
seg1 = float(np.median([curves[k, np.where(yrs <= 2023)[0][-1], 1] for k in range(30)]))
print(f"SEG947 cost=0.500% 2021-23_med={seg1:.4f} 2024-26_ratio={float(np.median(fin[:,1]))/seg1:.4f} "
      f"(942比值口径,非独立起跑)")
yr = {}
for y in range(2021, 2027):
    idx = np.where(yrs == y)[0]
    yr[y] = round(float(med[idx[-1]]/(med[max(idx[0]-1, 0)] if y > 2021 else 1.0)), 4)
print(f"YEAR947 cost=0.500% medseed_yearly={yr}")
bl = np.concatenate([[1.0], np.cumprod(1+mret[S+1:e+1])])
print(f"BENCH947 ew_term={bl[-1]:.4f} ew_mdd={(bl/np.maximum.accumulate(bl)-1).min():.4f}")
def wk(v):
    lr = np.diff(np.log(np.maximum(v, 1e-12))); out = {}
    for i, ds in enumerate(dd[1:]):
        key = dt.date.fromisoformat(ds).isocalendar()[:2]; out[key] = out.get(key, 0)+lr[i]
    return out
a_, b_ = wk(med), wk(bl); keys = sorted(set(a_) & set(b_))
av = np.array([a_[k] for k in keys]); dfv = av-np.array([b_[k] for k in keys])
tt = lambda v: float(v.mean()/(v.std(ddof=1)/np.sqrt(len(v))))
print(f"WEEKLY947 n={len(keys)} t_self={tt(av):.3f} t_vs_bench={tt(dfv):.3f}")
r = med[1:]/med[:-1]-1; ry = yrs[1:]
print("ROLL947 pseudo_24m_median_curve " + " ".join(
    f"{y0}-{y0+1}:fac={np.prod(1+r[(ry>=y0)&(ry<=y0+1)]):.4f}" for y0 in range(2021, 2025))
    + " (规则全样本选定后冻结,伪样本外;真样本外即本对账前向记录,尚无到期收益)")
for x in dec:
    v = dec_entries[x]
    print(f"DECENTRY947 {x} engine_entries_30seeds med={np.median(v):.1f} min={min(v)} max={max(v)} "
          f"sym_seed_hits={ {s: n for (d0, s), n in sorted(dec_sym_hits.items()) if d0 == x} }")
print("ANCHOR947 942 cold62 end=2026-12-11 c0.5% med=2.5678 p10=2.2130 p90=2.9891 mdd_med=-0.2157 "
      "ntr_med=675 bench=1.3572 weekly=(304,2.072,1.345) (compare LEG947/BENCH947/WEEKLY947)")
print("TRIALS947 trials=1 frozen rule, no tuning, no scan; Dec rows are reconciliation not selection")
print("NOTE947 12-09..11 isST/amount/turnover source missing unverified (942); eps_ttm/free_slots/"
      "slot_id/pick seed unverified; planned exits beyond panel unverified, ret blank; "
      "943 gate/elig definition differs from 921/942, shown as comparator only; paper only, no orders")
print("DONE947")
