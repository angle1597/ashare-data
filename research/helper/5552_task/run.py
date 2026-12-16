#!/usr/bin/env python3
"""5552 62低价锁槽机制审计(续5540):<3段平均持有131.9日/顺延18.55%对终值塌缩的逐笔构成。
只审计不改冻结、不立过滤。62信号/引擎逐字复用5540 run.py(v2冻结宇宙,SHA门);
基线(含>=3)须复现2.7307、去过滤须复现1.3888@0.5%(assert),<3段须复现
n=814/hold_mean=131.9/defer=18.55%(assert)。
新增分解:(1)事件池<3按价档<1/1-2/2-3 x 持有桶的笔数/净均/胜率;
(2)30种子实际成交<3的笔数/槽日占用/对数贡献(槽权1/8近似,同5540);
(3)顺延笔的顺延天数构成(停牌/跌停封死日)与样本末截尾(exit=e)构成;
(4)诊断性反事实(非可执行、非策略):D=去过滤宇宙不变但入场剔<3候选
(隔离宇宙/爆发日变化 vs 锁槽);C=去过滤但<3强制t+10按Cf离场
(不可执行,隔离锁槽时长 vs <3本身10日价格漂移)。
formal_pass=0。"""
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
# diagnostic D: noprice universe/mask/burst unchanged, drop lt3 at entry only
cands_D = {t: np.array([i for i in ii if Cf[t, i] >= 3], dtype=int) for t, ii in cands_np.items()}
cands_D = {t: ii for t, ii in cands_D.items() if len(ii)}
print(f'62 pool baseline={pool_count(cands_base)} noprice={pool_count(cands_np)} diagD_entry_ge3={pool_count(cands_D)}', flush=True)

def weekly_t(trades):
    wk = {}
    for en, fac in trades:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + math.log(fac)
    x = np.array(list(wk.values()))
    if len(x) < 3 or x.std(ddof=1) == 0: return len(x), float('nan')
    return len(x), float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))

ARMS = [('baseline_ge3', cands_base, False), ('noprice', cands_np, False),
        ('diagD_np_univ_entry_ge3', cands_D, False), ('diagC_np_lt3_force10d_NONEXEC', cands_np, True)]
arm_res = {}
for label, cands, force in ARMS:
    terms_by, dds, ntrs, all_tr = {}, [], [], []
    for cost in COSTS:
        terms = []
        for sd in range(30):
            eq, trades = run62(sd, cands, cost, force_lt3_10d=force); terms.append(eq[-1])
            if cost == 0.005:
                dds.append(np.min(eq/np.maximum.accumulate(eq)-1)); ntrs.append(len(trades)); all_tr.append(trades)
        terms_by[cost] = terms
    terms = np.array(terms_by[0.005]); ms = int(np.argsort(terms)[15])
    nw, wt = weekly_t([(en, fac) for en, i, fac, ex in all_tr[ms]])
    meds = {c: float(np.median(terms_by[c])) for c in COSTS}
    print(f'ARM {label} med@0.25%={meds[0.0025]:.4f} med@0.5%={meds[0.005]:.4f} med@1%={meds[0.01]:.4f} '
          f'p10@0.5%={np.percentile(terms,10):.4f} p90@0.5%={np.percentile(terms,90):.4f} '
          f'dd_med@0.5%={np.median(dds):.4f} trades_med={np.median(ntrs):.0f} trades_mean={np.mean(ntrs):.2f} '
          f'weeks={nw} weekly_t={wt:.2f}', flush=True)
    arm_res[label] = dict(meds=meds, all_tr=all_tr, dds=dds)
    # segment slot-days + log contrib (30-seed mean), entry-price segments
    for g, cond in [('lt1', lambda p: p < 1), ('1to2', lambda p: 1 <= p < 2), ('2to3', lambda p: 2 <= p < 3),
                    ('lt3', lambda p: p < 3), ('ge3', lambda p: p >= 3), ('all', lambda p: True)]:
        cnt, slotd, contrib, nets = [], [], [], []
        for tr in all_tr:
            sel = [(en, i, fac, ex) for en, i, fac, ex in tr if cond(float(Cf[en, i]))]
            cnt.append(len(sel)); slotd.append(sum(ex-en for en, i, fac, ex in sel))
            contrib.append(sum(math.log(fac)/8 for en, i, fac, ex in sel))
            nets += [fac-1 for en, i, fac, ex in sel]
        print(f'ARM {label} TAKEN {g} cnt_mean={np.mean(cnt):.2f} slotdays_mean={np.mean(slotd):.1f} '
              f'contrib_log_mean={np.mean(contrib):+.4f} net_mean_pooled={np.mean(nets) if nets else float("nan"):+.4f} '
              f'win_pooled={np.mean(np.array(nets)>0) if nets else float("nan"):.2%}', flush=True)
    # two-segment approx slot-log (same as 5540)
    for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        vals = [float(np.prod([fac for en, i, fac, ex in tr if cond(int(yrs[en]))]) ** (1/8))
                if any(cond(int(yrs[en])) for en, i, fac, ex in tr) else np.nan for tr in all_tr]
        print(f'ARM {label} SEG {nm} approx_slotlog={float(np.nanmedian(vals)):.4f}', flush=True)

assert abs(arm_res['baseline_ge3']['meds'][0.005] - 2.7307) < 0.00005
assert abs(arm_res['noprice']['meds'][0.005] - 1.3888) < 0.00005
print('ASSERT baseline 2.7307 noprice 1.3888 OK', flush=True)
lb, ln = math.log(arm_res['baseline_ge3']['meds'][0.005]), math.log(arm_res['noprice']['meds'][0.005])
lD = math.log(arm_res['diagD_np_univ_entry_ge3']['meds'][0.005])
lC = math.log(arm_res['diagC_np_lt3_force10d_NONEXEC']['meds'][0.005])
print(f'DECOMP log_terminal baseline={lb:.4f} noprice={ln:.4f} gap={ln-lb:+.4f} '
      f'diagD={lD:.4f} (D-noprice={lD-ln:+.4f}, D-baseline={lD-lb:+.4f}) '
      f'diagC_NONEXEC={lC:.4f} (C-noprice={lC-ln:+.4f}, C-baseline={lC-lb:+.4f})', flush=True)

# ---- event pool <3 decomposition (noprice pool, post-sealed) ----
ev = []
for t, ii in cands_np.items():
    for i in ii:
        i = int(i); ex = exit62(t, i); r = P_coarse[ex, i]/P_coarse[t, i]-1
        r10 = P_coarse[min(t+10, e), i]/P_coarse[t, i]-1
        # deferral window days t+10..ex-1 classification
        susp = dn = 0
        for u in range(t+10, ex):
            if not traded[u, i]: susp += 1
            elif dnS[u, i]: dn += 1
        ev.append(dict(t=t, i=i, ex=ex, p=float(Cf[t, i]), net=float(r-0.005), net10=float(r10-0.005),
                       yr=int(yrs[t]), hold=int(ex-t), defer=bool(ex > t+10),
                       censored=bool(ex == e and not (traded[e, i] and not dnS[e, i])),
                       susp=susp, dn=dn, st_hold=bool(isST[t:ex+1, i].any())))
lt3 = [x for x in ev if x['p'] < 3]; ge3 = [x for x in ev if x['p'] >= 3]
hold_mean = np.mean([x['hold'] for x in lt3]); defer_share = np.mean([x['defer'] for x in lt3])
print(f'EVENT noprice n={len(ev)} lt3 n={len(lt3)} ge3 n={len(ge3)} lt3 hold_mean={hold_mean:.1f} '
      f'hold_med={np.median([x["hold"] for x in lt3]):.0f} hold_max={max(x["hold"] for x in lt3)} '
      f'defer_share={defer_share:.2%} defer_n={sum(x["defer"] for x in lt3)}', flush=True)
assert len(lt3) == 814 and abs(hold_mean - 131.9) < 0.05 and abs(defer_share - 0.1855) < 0.0005
print('ASSERT lt3 n=814 hold_mean=131.9 defer=18.55% OK', flush=True)

def bucket(h):
    return 'h10' if h <= 10 else ('h11-20' if h <= 20 else ('h21-60' if h <= 60 else ('h61-250' if h <= 250 else 'h>250')))
for name, pool in [('lt3', lt3), ('ge3', ge3)]:
    for b in ['h10', 'h11-20', 'h21-60', 'h61-250', 'h>250']:
        sel = [x for x in pool if bucket(x['hold']) == b]
        if not sel: print(f'EVENT {name} {b} n=0', flush=True); continue
        net = np.array([x['net'] for x in sel])
        print(f'EVENT {name} {b} n={len(sel)} share={len(sel)/len(pool):.2%} hold_mean={np.mean([x["hold"] for x in sel]):.1f} '
              f'slotdays={sum(x["hold"] for x in sel)} slotday_share={sum(x["hold"] for x in sel)/sum(x["hold"] for x in pool):.2%} '
              f'net_mean={net.mean():+.4f} net_med={np.median(net):+.4f} win={np.mean(net>0):.2%} '
              f'net10_mean={np.mean([x["net10"] for x in sel]):+.4f} censored={sum(x["censored"] for x in sel)}', flush=True)
for g, cond in [('lt1', lambda p: p < 1), ('1to2', lambda p: 1 <= p < 2), ('2to3', lambda p: 2 <= p < 3)]:
    sel = [x for x in lt3 if cond(x['p'])]
    net = np.array([x['net'] for x in sel])
    print(f'EVENT lt3 PRICE {g} n={len(sel)} share={len(sel)/len(lt3):.2%} defer={np.mean([x["defer"] for x in sel]):.2%} '
          f'hold_mean={np.mean([x["hold"] for x in sel]):.1f} hold_med={np.median([x["hold"] for x in sel]):.0f} '
          f'net_mean={net.mean():+.4f} net_med={np.median(net):+.4f} win={np.mean(net>0):.2%} '
          f'net10_mean={np.mean([x["net10"] for x in sel]):+.4f} censored={sum(x["censored"] for x in sel)} '
          f'st_hold={np.mean([x["st_hold"] for x in sel]):.2%}', flush=True)
# deferral anatomy
dfr = [x for x in lt3 if x['defer']]; ndfr = [x for x in lt3 if not x['defer']]
print(f'DEFER lt3 defer_n={len(dfr)} nondefer_n={len(ndfr)} '
      f'defer_net_mean={np.mean([x["net"] for x in dfr]):+.4f} defer_win={np.mean(np.array([x["net"] for x in dfr])>0):.2%} '
      f'nondefer_net_mean={np.mean([x["net"] for x in ndfr]):+.4f} nondefer_win={np.mean(np.array([x["net"] for x in ndfr])>0):.2%} '
      f'defer_hold_mean={np.mean([x["hold"] for x in dfr]):.1f} defer_extra_days_mean={np.mean([x["hold"]-10 for x in dfr]):.1f} '
      f'defer_slotday_share_of_lt3={sum(x["hold"] for x in dfr)/sum(x["hold"] for x in lt3):.2%} '
      f'censored_n={sum(x["censored"] for x in lt3)} censored_of_defer={sum(x["censored"] for x in dfr)}/{len(dfr)}', flush=True)
tot_susp = sum(x['susp'] for x in dfr); tot_dn = sum(x['dn'] for x in dfr)
print(f'DEFER_CAUSE lt3 defer_window_days={tot_susp+tot_dn} suspended_days={tot_susp} ({tot_susp/(tot_susp+tot_dn):.2%}) '
      f'downlimit_sealed_days={tot_dn} ({tot_dn/(tot_susp+tot_dn):.2%}) '
      f'pure_susp_n={sum(1 for x in dfr if x["dn"]==0)} pure_dn_n={sum(1 for x in dfr if x["susp"]==0)} mixed_n={sum(1 for x in dfr if x["susp"]>0 and x["dn"]>0)}', flush=True)
# concentration: top-k longest holds share of lt3 slot-days (event pool)
holds_sorted = sorted((x['hold'] for x in lt3), reverse=True); tot_hold = sum(holds_sorted)
for k in (10, 20, 50, 100, 151):
    print(f'CONC lt3 top{k}_longest slotday_share={sum(holds_sorted[:k])/tot_hold:.2%} min_hold_in_topk={holds_sorted[k-1]}', flush=True)
print(f'CONC lt3 hold percentiles p50={np.percentile([x["hold"] for x in lt3],50):.0f} p80={np.percentile([x["hold"] for x in lt3],80):.0f} '
      f'p90={np.percentile([x["hold"] for x in lt3],90):.0f} p95={np.percentile([x["hold"] for x in lt3],95):.0f} p99={np.percentile([x["hold"] for x in lt3],99):.0f}', flush=True)
# per-year lt3 events + taken (noprice arm)
for y in range(2021, 2027):
    sel = [x for x in lt3 if x['yr'] == y]
    taken_y = [sum(1 for en, i, fac, ex in tr if int(yrs[en]) == y and Cf[en, i] < 3) for tr in arm_res['noprice']['all_tr']]
    slot_y = [sum(ex-en for en, i, fac, ex in tr if int(yrs[en]) == y and Cf[en, i] < 3) for tr in arm_res['noprice']['all_tr']]
    if sel:
        print(f'YEAR {y} lt3_event_n={len(sel)} defer={np.mean([x["defer"] for x in sel]):.2%} hold_mean={np.mean([x["hold"] for x in sel]):.1f} '
              f'net_mean={np.mean([x["net"] for x in sel]):+.4f} taken_mean={np.mean(taken_y):.2f} taken_slotdays_mean={np.mean(slot_y):.1f}', flush=True)
# worst/best lt3 events (audit listing, codes+dates only)
for lab, sel in [('WORST10', sorted(lt3, key=lambda x: x['net'])[:10]), ('LONGEST10', sorted(lt3, key=lambda x: -x['hold'])[:10])]:
    for x in sel:
        print(f'{lab} {syms[x["i"]]} entry={days[x["t"]]} p={x["p"]:.2f} exit={days[x["ex"]]} hold={x["hold"]} '
              f'net@0.5%={x["net"]:+.4f} censored={x["censored"]} susp={x["susp"]} dn={x["dn"]}', flush=True)
# slot occupancy: total slot-days available vs used (noprice vs baseline, 30-seed mean)
avail = 8 * (e - s)
for label in ('baseline_ge3', 'noprice', 'diagD_np_univ_entry_ge3', 'diagC_np_lt3_force10d_NONEXEC'):
    used = np.mean([sum(ex-en for en, i, fac, ex in tr) for tr in arm_res[label]['all_tr']])
    lt3_used = np.mean([sum(ex-en for en, i, fac, ex in tr if Cf[en, i] < 3) for tr in arm_res[label]['all_tr']])
    print(f'OCCUPANCY {label} avail_slotdays={avail} used_mean={used:.1f} used_share={used/avail:.2%} '
          f'lt3_slotdays_mean={lt3_used:.1f} lt3_share_of_used={lt3_used/used if used else float("nan"):.2%}', flush=True)
# distinct-symbol concentration (consecutive-day duplicate entries check)
from collections import Counter
for lab, sel in [('lt3', lt3), ('lt3_defer', dfr), ('lt3_censored', [x for x in lt3 if x['censored']])]:
    cnt = Counter(syms[x['i']] for x in sel)
    print(f'DISTINCT {lab} events={len(sel)} symbols={len(cnt)} top5={cnt.most_common(5)} '
          f'top5_share={sum(v for _, v in cnt.most_common(5))/len(sel):.2%}', flush=True)
# taken censored load per seed (noprice): trades whose exit is sample-end forced
ev_by_key = {(x['t'], x['i']): x for x in ev}
for lab in ('noprice',):
    cc, cs = [], []
    for tr in arm_res[lab]['all_tr']:
        sel = [(en, i, fac, ex) for en, i, fac, ex in tr if Cf[en, i] < 3 and ev_by_key[(en, i)]['censored']]
        cc.append(len(sel)); cs.append(sum(ex-en for en, i, fac, ex in sel))
    print(f'TAKEN_CENSORED {lab} lt3_censored_cnt_mean={np.mean(cc):.2f} slotdays_mean={np.mean(cs):.1f}', flush=True)
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5552')
