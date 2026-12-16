#!/usr/bin/env python3
"""5557 62截尾锁槽22只代码构成审计(续5552):137笔截尾集中22只的逐股/年份构成与停牌顺延窗。
只审计不改冻结、不立过滤。信号/引擎/宇宙逐字复用5552(基线+去过滤两臂,30种子);
assert复现5552关键数:基线2.7307/去过滤1.3888@0.5%,<3段n=814/131.9日/18.55%,
截尾137笔/22只/top5、顺延151笔停牌99223日/跌停10日、实际成交截尾6.80笔/5506.4槽日。
新增:22只逐股(笔数/入场窗/年份/价/持有/槽日/顺延窗/末次可交易日/末段连续不可交易长/
ST标记/实际成交占用)、入场年份x代码、价档/持有桶、入场簇集、顺延窗内可交易日。
逐笔退市状态未核实,不逐笔断言退市。formal_pass=0。"""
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
print(f'62 pool baseline={pool_count(cands_base)} noprice={pool_count(cands_np)}', flush=True)
def weekly_t(trades):
    wk = {}
    for en, fac in trades:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + math.log(fac)
    x = np.array(list(wk.values()))
    if len(x) < 3 or x.std(ddof=1) == 0: return len(x), float('nan')
    return len(x), float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))
ARMS = [('baseline_ge3', cands_base, False), ('noprice', cands_np, False)]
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

# ---- 5557: 137 censored / 22 symbols composition audit ----
from collections import Counter, defaultdict
cen = [x for x in lt3 if x['censored']]
dfr = [x for x in lt3 if x['defer']]
cnt = Counter(syms[x['i']] for x in cen)
tot_susp_all = sum(x['susp'] for x in dfr); tot_dn_all = sum(x['dn'] for x in dfr)
print(f'CENSORED n={len(cen)} symbols={len(cnt)} top5={cnt.most_common(5)} '
      f'top5_share={sum(v for _, v in cnt.most_common(5))/len(cen):.2%} '
      f'defer_n={len(dfr)} defer_symbols={len(set(syms[x["i"]] for x in dfr))} '
      f'defer_window_days={tot_susp_all+tot_dn_all} susp={tot_susp_all} dn={tot_dn_all}', flush=True)
assert len(cen) == 137 and len(cnt) == 22
assert cnt.most_common(5) == [('sz000606', 10), ('sz002417', 10), ('sh600385', 9), ('sh600896', 9), ('sz002433', 9)]
assert len(dfr) == 151 and tot_susp_all == 99223 and tot_dn_all == 10
print('ASSERT censored=137 symbols=22 top5 defer=151 susp=99223 dn=10 OK', flush=True)

cen_slot = sum(x['hold'] for x in cen); lt3_slot = sum(x['hold'] for x in lt3)
cen_susp = sum(x['susp'] for x in cen); cen_dn = sum(x['dn'] for x in cen)
print(f'CENSORED_TOT slotdays={cen_slot} share_lt3_slotdays={cen_slot/lt3_slot:.2%} '
      f'hold_mean={np.mean([x["hold"] for x in cen]):.1f} hold_med={np.median([x["hold"] for x in cen]):.0f} '
      f'hold_min={min(x["hold"] for x in cen)} hold_max={max(x["hold"] for x in cen)} '
      f'net_mean@0.5%={np.mean([x["net"] for x in cen]):+.4f} win={np.mean(np.array([x["net"] for x in cen])>0):.2%} '
      f'defer_window_days={cen_susp+cen_dn} susp={cen_susp} ({cen_susp/(cen_susp+cen_dn):.2%}) dn={cen_dn} '
      f'pure_susp_n={sum(1 for x in cen if x["dn"]==0)} pure_dn_n={sum(1 for x in cen if x["susp"]==0)} '
      f'mixed_n={sum(1 for x in cen if x["susp"]>0 and x["dn"]>0)}', flush=True)

# per-symbol table (sorted by censored n desc, then slotdays desc)
lt3_by_sym = Counter(syms[x['i']] for x in lt3)
ev_by_sym = Counter(syms[x['i']] for x in ev)
evkey = {(x['t'], x['i']): x for x in ev}
taken_by_sym = defaultdict(lambda: [0.0, 0.0])  # mean cnt, mean slotdays per seed
for tr in arm_res['noprice']['all_tr']:
    for en, i, fac, ex in tr:
        x = evkey.get((en, i))
        if x and x['censored']:
            taken_by_sym[syms[i]][0] += 1/30; taken_by_sym[syms[i]][1] += (ex-en)/30
rows = []
for sym, n in cnt.items():
    sel = sorted([x for x in cen if syms[x['i']] == sym], key=lambda x: x['t'])
    i = sel[0]['i']
    ts = [x['t'] for x in sel]
    # entry clusters: gap<=10 trading days joins a cluster
    clusters = [[ts[0]]]
    for t in ts[1:]:
        if t - clusters[-1][-1] <= 10: clusters[-1].append(t)
        else: clusters.append([t])
    # final non-traded stretch ending at e
    u = e
    while u >= 0 and not traded[u, i]: u -= 1
    last_traded = u; stretch_len = e - u
    traded_after_first_entry = int(traded[ts[0]:e+1, i].sum())
    rows.append(dict(sym=sym, n=n, sel=sel, i=i, clusters=clusters, last_traded=last_traded,
                     stretch_len=stretch_len, traded_after=traded_after_first_entry,
                     slot=sum(x['hold'] for x in sel)))
rows.sort(key=lambda r: (-r['n'], -r['slot'], r['sym']))
for r in rows:
    sel, sym, i = r['sel'], r['sym'], r['i']
    yrs_c = dict(sorted(Counter(x['yr'] for x in sel).items()))
    print(f'SYM {sym} cen_n={r["n"]} share={r["n"]/137:.2%} lt3_events={lt3_by_sym[sym]} '
          f'cen_of_lt3={r["n"]/lt3_by_sym[sym]:.2%} all_events={ev_by_sym[sym]} '
          f'entry_first={days[sel[0]["t"]]} entry_last={days[sel[-1]["t"]]} entry_span_td={sel[-1]["t"]-sel[0]["t"]} '
          f'entry_years={yrs_c} clusters_gap10={len(r["clusters"])} max_cluster={max(len(c) for c in r["clusters"])} '
          f'p_min={min(x["p"] for x in sel):.2f} p_max={max(x["p"] for x in sel):.2f} p_mean={np.mean([x["p"] for x in sel]):.2f} '
          f'hold_mean={np.mean([x["hold"] for x in sel]):.1f} hold_min={min(x["hold"] for x in sel)} hold_max={max(x["hold"] for x in sel)} '
          f'slotdays={r["slot"]} slot_share_cen={r["slot"]/cen_slot:.2%} '
          f'susp_days={sum(x["susp"] for x in sel)} dn_days={sum(x["dn"] for x in sel)} '
          f'net_mean={np.mean([x["net"] for x in sel]):+.4f} '
          f'last_traded={days[r["last_traded"]] if r["last_traded"]>=0 else "none"} final_nontraded_stretch_td={r["stretch_len"]} '
          f'traded_days_after_first_entry={r["traded_after"]} '
          f'st_entry_n={sum(1 for x in sel if isST[x["t"], i])} st_any_hold_n={sum(x["st_hold"] for x in sel)} st_at_end={bool(isST[e, i])} '
          f'taken_cnt_mean={taken_by_sym[sym][0]:.2f} taken_slotdays_mean={taken_by_sym[sym][1]:.1f}', flush=True)

# concentration tiers
for k in (1, 2, 5, 10, 15, 22):
    top = rows[:k]
    print(f'CONC_SYM top{k} cen_n={sum(r["n"] for r in top)} share={sum(r["n"] for r in top)/137:.2%} '
          f'slotdays={sum(r["slot"] for r in top)} slot_share={sum(r["slot"] for r in top)/cen_slot:.2%}', flush=True)
print(f'CONC_SYM n_dist={dict(sorted(Counter(cnt.values()).items(), reverse=True))} '
      f'singleton_symbols={sum(1 for v in cnt.values() if v==1)}', flush=True)

# by entry year
for y in range(2021, 2027):
    sel = [x for x in cen if x['yr'] == y]
    lt3y = [x for x in lt3 if x['yr'] == y]
    if not lt3y: continue
    print(f'YEAR_CEN {y} cen_n={len(sel)} share_cen={len(sel)/137:.2%} symbols={len(set(syms[x["i"]] for x in sel))} '
          f'lt3_n={len(lt3y)} cen_of_lt3={len(sel)/len(lt3y) if lt3y else float("nan"):.2%} '
          f'slotdays={sum(x["hold"] for x in sel)} slot_share={sum(x["hold"] for x in sel)/cen_slot:.2%} '
          f'hold_mean={np.mean([x["hold"] for x in sel]) if sel else float("nan"):.1f} '
          f'susp={sum(x["susp"] for x in sel)} dn={sum(x["dn"] for x in sel)} '
          f'p_mean={np.mean([x["p"] for x in sel]) if sel else float("nan"):.2f} '
          f'net_mean={np.mean([x["net"] for x in sel]) if sel else float("nan"):+.4f}', flush=True)
# year x symbol matrix (only nonzero)
for y in range(2021, 2027):
    c = Counter(syms[x['i']] for x in cen if x['yr'] == y)
    if c: print(f'YEAR_SYM {y} {dict(c.most_common())}', flush=True)

# price bands / hold buckets within censored
for g, cond in [('lt1', lambda p: p < 1), ('1to2', lambda p: 1 <= p < 2), ('2to3', lambda p: 2 <= p < 3)]:
    sel = [x for x in cen if cond(x['p'])]
    print(f'PRICE_CEN {g} n={len(sel)} share={len(sel)/137:.2%} symbols={len(set(syms[x["i"]] for x in sel))} '
          f'slotdays={sum(x["hold"] for x in sel)} slot_share={sum(x["hold"] for x in sel)/cen_slot:.2%} '
          f'hold_mean={np.mean([x["hold"] for x in sel]):.1f} net_mean={np.mean([x["net"] for x in sel]):+.4f}', flush=True)
for lo, hi, lab in [(0, 60, 'h<=60'), (61, 250, 'h61-250'), (251, 500, 'h251-500'), (501, 800, 'h501-800'), (801, 9999, 'h>800')]:
    sel = [x for x in cen if lo <= x['hold'] <= hi]
    if sel:
        print(f'HOLD_CEN {lab} n={len(sel)} share={len(sel)/137:.2%} symbols={len(set(syms[x["i"]] for x in sel))} '
              f'entry_years={dict(sorted(Counter(x["yr"] for x in sel).items()))} '
              f'slot_share={sum(x["hold"] for x in sel)/cen_slot:.2%}', flush=True)

# entry calendar month (censored vs all lt3)
for lab, pool in [('cen', cen), ('lt3', lt3)]:
    mc = Counter(int(days[x['t']][5:7]) for x in pool)
    print(f'MONTH {lab} n={len(pool)} by_entry_month={dict(sorted(mc.items()))} '
          f'may_jul_share={sum(v for k, v in mc.items() if 5 <= k <= 7)/len(pool):.2%} '
          f'jun_jul_share={sum(v for k, v in mc.items() if k in (6, 7))/len(pool):.2%}', flush=True)
print(f'MONTH_SYM first_entry_months={dict(sorted(Counter(int(days[r["sel"][0]["t"]][5:7]) for r in rows).items()))} '
      f'last_traded_months={dict(sorted(Counter(int(days[r["last_traded"]][5:7]) for r in rows).items()))}', flush=True)

# deferral-window anatomy per event: entry -> last traded lag, traded days inside hold
lags, traded_in_hold, first_unsell = [], [], Counter()
for x in cen:
    i, t = x['i'], x['t']
    td = np.where(traded[t:e+1, i])[0]
    lags.append(int(td[-1]) if len(td) else -1)  # trading days from entry to last traded day
    traded_in_hold.append(int(traded[t+10:e+1, i].sum()))
    if not traded[t+10, i]: first_unsell['suspended_at_t10'] += 1
    elif dnS[t+10, i]: first_unsell['downlimit_at_t10'] += 1
    else: first_unsell['sellable_at_t10_SHOULD_NOT_HAPPEN'] += 1
print(f'WINDOW entry_to_last_traded_td med={np.median(lags):.0f} p10={np.percentile(lags,10):.0f} p90={np.percentile(lags,90):.0f} '
      f'max={max(lags)} le10_n={sum(1 for v in lags if v<=10)} gt60_n={sum(1 for v in lags if v>60)} '
      f'traded_days_in_defer_window_mean={np.mean(traded_in_hold):.2f} max={max(traded_in_hold)} '
      f'zero_traded_in_window_n={sum(1 for v in traded_in_hold if v==0)} at_t10={dict(first_unsell)}', flush=True)
# symbols whose final stretch starts before/after last entry; stretch length distribution
print(f'WINDOW_SYM final_stretch_td min={min(r["stretch_len"] for r in rows)} med={np.median([r["stretch_len"] for r in rows]):.0f} '
      f'max={max(r["stretch_len"] for r in rows)} stretch_ge250_n={sum(1 for r in rows if r["stretch_len"]>=250)} '
      f'last_traded_before_last_entry_n={sum(1 for r in rows if r["last_traded"] < r["sel"][-1]["t"])} '
      f'st_at_end_n={sum(1 for r in rows if isST[e, r["i"]])}/22', flush=True)
# entry clustering overall
all_clusters = [c for r in rows for c in r['clusters']]
print(f'CLUSTER total_clusters_gap10={len(all_clusters)} events_per_cluster_mean={137/len(all_clusters):.2f} '
      f'singleton_clusters={sum(1 for c in all_clusters if len(c)==1)} '
      f'cluster_size_dist={dict(sorted(Counter(len(c) for c in all_clusters).items()))} '
      f'symbols_single_cluster={sum(1 for r in rows if len(r["clusters"])==1)}/22', flush=True)
# taken (actual basket) censored load, reproduce 5552
cc = [sum(1 for en, i, fac, ex in tr if evkey[(en, i)]['censored']) for tr in arm_res['noprice']['all_tr']]
cs = [sum(ex-en for en, i, fac, ex in tr if evkey[(en, i)]['censored']) for tr in arm_res['noprice']['all_tr']]
print(f'TAKEN_CENSORED cnt_mean={np.mean(cc):.2f} slotdays_mean={np.mean(cs):.1f} '
      f'symbols_ever_taken={sum(1 for v in taken_by_sym.values() if v[0] > 0)}/22', flush=True)
assert abs(np.mean(cc) - 6.80) < 0.005 and abs(np.mean(cs) - 5506.4) < 0.05
print('ASSERT taken_censored 6.80 / 5506.4 OK', flush=True)
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5557')
