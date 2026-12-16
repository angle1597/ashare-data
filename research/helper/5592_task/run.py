#!/usr/bin/env python3
"""5592 62截断区边界t+10=样本末构成审计(续5587):边界1笔sh603057距10持满与截断区3笔逐笔对照,只审计不改冻结、不立过滤、不扫阈值。基底=5587脚本逐字复制后追加5592审计段(assert复现5587关键数:截断区3笔sh603813/sh600749/sz000850距9/2/2净@0.5%+0.0647/+0.0509/+0.0621、边界sh603057入场2026-11-16价16.5000距10持满净-0.0789、入场样本末前20交易日内7笔距分布2/9/10/12/20=2/1/1/2/1)。新增:边界笔与截断区3笔统一逐笔对照(入场/价/距/持有短缺/入场+10与样本末关系/样本末可卖性/路径封死与相对高低/三档成本净/30种子两臂成交占用/价格段与基线池归属/同股池内事件史),及边界区全池构成(入场+10=样本末全池笔数、距=10全池笔数与构成、样本末前20交易日7笔距分布复现)。formal_pass=0。
5587原题:62全池3笔样本末截断反例构成审计(续5582):sh603813/sh600749/sz000850距末可卖日9/2/2却非截尾的逐笔构成与修正恒等。只审计不改冻结、不立过滤。基底=5582脚本逐字复制后追加5587审计段(assert复现5582关键数)。
5582原题: 62截尾机械恒等边界构成审计(续5577):入场距末可卖日<10交易日恒等在22簇外<3笔的边界/反例构成。只审计不改冻结、不立过滤。
基底=5577脚本逐字复制后追加5582审计段(assert复现5577关键数:簇内179=137截尾+42非截尾、簇外635笔0截尾、2026截尾距末可卖日0-8/非截尾10-13/无9);末可卖日定义与5577一致(样本内最后 traded 且非跌停封死日)。推广到簇外635笔<3、全部814笔<3、>=3段与全部6969笔去过滤池:逐笔距末可卖日、反例A(距<10非截尾)/B(距>=10截尾)、边界9/10/11构成、簇外距分布与0截尾解释、修正恒等式校验。
5577原题:62截尾2026簇内延续构成审计(续5572):3簇15笔中12笔落簇首下一半月的逐簇/逐笔构成。只审计不改冻结、不立过滤。
信号/引擎/宇宙逐字复用5567(基线+去过滤两臂,30种子);
assert复现5567关键数:基线2.7307/去过滤1.3888@0.5%,<3段n=814/131.9日/18.55%,
截尾137笔/22只/top5、顺延151笔停牌99223日/跌停10日、半月05上6/05下4/06上22/
06下56/93=60.22%/07上48/95/07下1/71、实际成交截尾6.80笔/5506.4槽日。
5572段保留:逐年峰半月/簇首入场半月/步差/簇等权/2022与2026逐簇明细,assert复现其关键数
(2026年3簇15笔、12笔落簇首下一半月、峰07a等)。
新增(5577):2026年3截尾簇逐簇/逐笔构成(簇内全部22笔事件序号/入场日/半月/步差/入场价/
截尾与否/离场日/持有/净收益/顺延停牌跌停/ST/距末交易日与末可卖日交易日数)、
同半月3笔 vs 下一半月12笔构成对照(槽日/持有/价格段/净收益)、簇内7笔非截尾对照、
步差纯度(逐簇纯同半月/纯+1/混合,2026 vs pooled)、末可卖日阈值恒等式校验
(截尾 <=> 入场+10交易日之后无可卖日 <=> 末可卖日<入场+10)、2026年<3分母按半月x
是否在截尾簇内分解、30种子实际成交中2026截尾占用。逐笔退市/停牌成因未核实,不下断言。formal_pass=0。"""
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

# ---- 5562: entry-month concentration, censored clusters vs all lt3 ----
def mon(x): return int(days[x['t']][5:7])
noncen = [x for x in lt3 if not x['censored']]
dfr_noncen = [x for x in noncen if x['defer']]
cen_mc, lt3_mc, non_mc = Counter(map(mon, cen)), Counter(map(mon, lt3)), Counter(map(mon, noncen))
assert dict(sorted(cen_mc.items())) == {5: 10, 6: 78, 7: 49}
assert sum(v for k, v in lt3_mc.items() if 5 <= k <= 7) == 374
print(f'MONTH_TOT cen_n={len(cen)} cen_may_jul={sum(cen_mc.values())} ({sum(cen_mc.values())/len(cen):.2%}) '
      f'lt3_n={len(lt3)} lt3_may_jul=374 ({374/len(lt3):.2%}) lt3_outside={len(lt3)-374} '
      f'noncen_n={len(noncen)} noncen_may_jul={sum(v for k, v in non_mc.items() if 5 <= k <= 7)} '
      f'({sum(v for k, v in non_mc.items() if 5 <= k <= 7)/len(noncen):.2%}) '
      f'defer_noncen_n={len(dfr_noncen)} defer_noncen_months={dict(sorted(Counter(map(mon, dfr_noncen)).items()))}', flush=True)
# per calendar month: counts/shares/censor rate/expected under lt3 month mix/slotdays
for m in range(1, 13):
    cm, lm, nm = cen_mc.get(m, 0), lt3_mc.get(m, 0), non_mc.get(m, 0)
    exp = len(cen) * lm / len(lt3)
    sel = [x for x in cen if mon(x) == m]
    print(f'MONTH {m:02d} cen_n={cm} cen_share={cm/len(cen):.2%} cen_symbols={len(set(syms[x["i"]] for x in sel))} '
          f'lt3_n={lm} lt3_share={lm/len(lt3):.2%} noncen_n={nm} noncen_share={nm/len(noncen):.2%} '
          f'cen_rate_of_lt3={cm/lm if lm else float("nan"):.2%} expected_cen_under_lt3_mix={exp:.1f} '
          f'obs_over_exp={cm/exp if exp else float("nan"):.2f} '
          f'cen_slotdays={sum(x["hold"] for x in sel)} cen_slot_share={sum(x["hold"] for x in sel)/cen_slot:.2%} '
          f'cen_hold_mean={np.mean([x["hold"] for x in sel]) if sel else float("nan"):.1f} '
          f'cen_net_mean={np.mean([x["net"] for x in sel]) if sel else float("nan"):+.4f}', flush=True)
for lab, ms in [('may_jul', (5, 6, 7)), ('jun_jul', (6, 7)), ('outside_may_jul', tuple(m for m in range(1, 13) if m not in (5, 6, 7)))]:
    cm = sum(cen_mc.get(m, 0) for m in ms); lm = sum(lt3_mc.get(m, 0) for m in ms)
    exp = len(cen) * lm / len(lt3)
    print(f'WINDOW {lab} cen_n={cm} cen_share={cm/len(cen):.2%} lt3_n={lm} lt3_share={lm/len(lt3):.2%} '
          f'cen_rate_of_lt3={cm/lm:.2%} expected_cen={exp:.1f} obs_over_exp={cm/exp:.2f}', flush=True)
# half-month buckets inside May-Jul
def bucket(x):
    m, dd = mon(x), int(days[x['t']][8:10])
    return f'{m:02d}{"a" if dd <= 15 else "b"}'
for b in ['05a', '05b', '06a', '06b', '07a', '07b']:
    cm = sum(1 for x in cen if bucket(x) == b); lm = sum(1 for x in lt3 if bucket(x) == b)
    print(f'HALFMONTH {b} cen_n={cm} cen_share={cm/len(cen):.2%} lt3_n={lm} cen_rate_of_lt3={cm/lm if lm else float("nan"):.2%} '
          f'expected_cen={len(cen)*lm/len(lt3):.1f}', flush=True)
# entry timing inside season: calendar days since May 1 of entry year
def season_off(x):
    d0 = dt.date.fromisoformat(days[x['t']])
    return (d0 - dt.date(d0.year, 5, 1)).days
for lab, pool in [('cen', cen), ('lt3_may_jul', [x for x in lt3 if 5 <= mon(x) <= 7]),
                  ('noncen_may_jul', [x for x in noncen if 5 <= mon(x) <= 7])]:
    off = np.array([season_off(x) for x in pool])
    print(f'SEASON_OFF {lab} n={len(pool)} days_since_may1 min={off.min()} p25={np.percentile(off,25):.0f} '
          f'med={np.median(off):.0f} p75={np.percentile(off,75):.0f} max={off.max()} mean={off.mean():.1f}', flush=True)

# ---- year x month matrix + per-year window composition ----
for y in range(2021, 2027):
    cy = [x for x in cen if x['yr'] == y]; ly = [x for x in lt3 if x['yr'] == y]
    if not ly: continue
    cells = []
    for m in range(1, 13):
        cm = sum(1 for x in cy if mon(x) == m); lm = sum(1 for x in ly if mon(x) == m)
        if lm: cells.append(f'{m:02d}:{cm}/{lm}({cm/lm:.0%})')
    print(f'YEAR_MONTH {y} ' + ' '.join(cells), flush=True)
    for lab, ms in [('may_jul', (5, 6, 7)), ('jun_jul', (6, 7))]:
        cm = sum(1 for x in cy if mon(x) in ms); lm = sum(1 for x in ly if mon(x) in ms)
        exp = len(cy) * lm / len(ly) if ly else float('nan')
        print(f'YEAR_WINDOW {y} {lab} cen_n={cm}/{len(cy)} cen_share={cm/len(cy) if cy else float("nan"):.2%} '
              f'cen_symbols={len(set(syms[x["i"]] for x in cy if mon(x) in ms))} '
              f'lt3_n={lm}/{len(ly)} lt3_share={lm/len(ly):.2%} cen_rate_in={cm/lm if lm else float("nan"):.2%} '
              f'cen_rate_out={(len(cy)-cm)/(len(ly)-lm) if len(ly)>lm else float("nan"):.2%} '
              f'expected_cen_in_under_year_lt3_mix={exp:.1f} obs_over_exp={cm/exp if exp else float("nan"):.2f}', flush=True)
# month composition pooled by era
for lab, cond in [('2021-23', lambda y: y <= 2023), ('2024-26', lambda y: y >= 2024)]:
    cy = [x for x in cen if cond(x['yr'])]; ly = [x for x in lt3 if cond(x['yr'])]
    print(f'ERA {lab} cen_n={len(cy)} cen_months={dict(sorted(Counter(map(mon, cy)).items()))} '
          f'lt3_n={len(ly)} lt3_may_jul_share={sum(1 for x in ly if 5 <= mon(x) <= 7)/len(ly):.2%} '
          f'cen_rate_may_jul={len(cy)/sum(1 for x in ly if 5 <= mon(x) <= 7):.2%} '
          f'cen_rate_outside=0/{sum(1 for x in ly if not 5 <= mon(x) <= 7)}', flush=True)

# ---- cluster-level denominator: all lt3 events clustered per symbol, gap<=10 td ----
by_sym = defaultdict(list)
for x in lt3: by_sym[x['i']].append(x)
clusters = []
for i, xs in by_sym.items():
    xs = sorted(xs, key=lambda x: x['t']); cur = [xs[0]]
    for x in xs[1:]:
        if x['t'] - cur[-1]['t'] <= 10: cur.append(x)
        else: clusters.append(cur); cur = [x]
    clusters.append(cur)
cen_clusters = [c for c in clusters if any(x['censored'] for x in c)]
print(f'CLUSTER_LT3 total_clusters={len(clusters)} symbols={len(by_sym)} events_per_cluster_mean={len(lt3)/len(clusters):.2f} '
      f'cen_clusters={len(cen_clusters)} cen_cluster_share={len(cen_clusters)/len(clusters):.2%} '
      f'cen_events_in_cen_clusters={sum(1 for c in cen_clusters for x in c if x["censored"])} '
      f'noncen_events_in_cen_clusters={sum(1 for c in cen_clusters for x in c if not x["censored"])} '
      f'cen_cluster_size_mean={np.mean([len(c) for c in cen_clusters]):.2f} '
      f'noncen_cluster_size_mean={np.mean([len(c) for c in clusters if not any(x["censored"] for x in c)]):.2f}', flush=True)
assert len(cen_clusters) == 22
for m in range(1, 13):
    ac = [c for c in clusters if int(days[c[0]['t']][5:7]) == m]
    cc = [c for c in cen_clusters if int(days[c[0]['t']][5:7]) == m]
    exp = len(cen_clusters) * len(ac) / len(clusters)
    print(f'CLUSTER_MONTH {m:02d} lt3_clusters_first_entry={len(ac)} share={len(ac)/len(clusters):.2%} '
          f'cen_clusters_first_entry={len(cc)} share={len(cc)/len(cen_clusters):.2%} '
          f'cen_cluster_rate={len(cc)/len(ac) if ac else float("nan"):.2%} expected_cen_clusters={exp:.1f} '
          f'obs_over_exp={len(cc)/exp if exp else float("nan"):.2f}', flush=True)
for lab, ms in [('apr_jul', (4, 5, 6, 7)), ('may_jul', (5, 6, 7)), ('jun_jul', (6, 7)), ('jun_only', (6,))]:
    ac = [c for c in clusters if int(days[c[0]['t']][5:7]) in ms]
    cc = [c for c in cen_clusters if int(days[c[0]['t']][5:7]) in ms]
    exp = len(cen_clusters) * len(ac) / len(clusters)
    print(f'CLUSTER_WINDOW {lab} lt3_clusters={len(ac)} ({len(ac)/len(clusters):.2%}) cen_clusters={len(cc)} '
          f'({len(cc)/len(cen_clusters):.2%}) cen_cluster_rate={len(cc)/len(ac):.2%} expected={exp:.1f} obs_over_exp={len(cc)/exp:.2f}', flush=True)
for y in range(2021, 2027):
    ac = [c for c in clusters if c[0]['yr'] == y]
    cc = [c for c in cen_clusters if c[0]['yr'] == y]
    if not ac: continue
    print(f'CLUSTER_YEAR {y} lt3_clusters={len(ac)} cen_clusters={len(cc)} cen_cluster_rate={len(cc)/len(ac):.2%} '
          f'lt3_cluster_first_months={dict(sorted(Counter(int(days[c[0]["t"]][5:7]) for c in ac).items()))} '
          f'cen_cluster_first_months={dict(sorted(Counter(int(days[c[0]["t"]][5:7]) for c in cc).items()))}', flush=True)

# ---- the 22 censored clusters, one line each (sorted by first entry) ----
for c in sorted(cen_clusters, key=lambda c: c[0]['t']):
    i = c[0]['i']; sym = syms[i]
    u = e
    while u >= 0 and not traded[u, i]: u -= 1
    cen_in = [x for x in c if x['censored']]
    print(f'CEN_CLUSTER {sym} year={c[0]["yr"]} first_entry={days[c[0]["t"]]} last_entry={days[c[-1]["t"]]} '
          f'span_td={c[-1]["t"]-c[0]["t"]} events={len(c)} cen_events={len(cen_in)} '
          f'entry_months={dict(sorted(Counter(map(mon, cen_in)).items()))} '
          f'cross_month={len(set(map(mon, cen_in)))>1} last_traded={days[u]} last_traded_month={int(days[u][5:7]):02d}', flush=True)
print(f'CEN_CLUSTER_SUM cross_month_n={sum(1 for c in cen_clusters if len(set(mon(x) for x in c if x["censored"]))>1)}/22 '
      f'first_entry_months={dict(sorted(Counter(int(days[c[0]["t"]][5:7]) for c in cen_clusters).items()))} '
      f'first_cen_entry_months={dict(sorted(Counter(mon(min((x for x in c if x["censored"]), key=lambda x: x["t"])) for c in cen_clusters).items()))} '
      f'jun16_jul15_cen_n={sum(1 for x in cen if bucket(x) in ("06b", "07a"))} '
      f'jun16_jul15_lt3_n={sum(1 for x in lt3 if bucket(x) in ("06b", "07a"))}', flush=True)

# ---- 5567: half-month peak composition (24 half-months x year, peak vs rest, 07b cliff) ----
def half(x):
    m, dd = mon(x), int(days[x['t']][8:10])
    return f'{m:02d}{"a" if dd <= 15 else "b"}'
HALVES = [f'{m:02d}{ab}' for m in range(1, 13) for ab in ('a', 'b')]
cen_hc = Counter(map(half, cen)); lt3_hc = Counter(map(half, lt3)); non_hc = Counter(map(half, noncen))
assert (cen_hc['05a'], cen_hc['05b'], cen_hc['06a'], cen_hc['06b'], cen_hc['07a'], cen_hc['07b']) == (6, 4, 22, 56, 48, 1)
assert (lt3_hc['06b'], lt3_hc['07a'], lt3_hc['07b']) == (93, 95, 71)
assert abs(cen_hc['06b']/lt3_hc['06b'] - 0.6022) < 0.00005
print('ASSERT 5562 halfmonth 05a=6 05b=4 06a=22 06b=56/93=60.22% 07a=48/95 07b=1/71 OK', flush=True)
for b in HALVES:
    cm, lm, nm = cen_hc.get(b, 0), lt3_hc.get(b, 0), non_hc.get(b, 0)
    exp = len(cen) * lm / len(lt3) if lm else 0.0
    sel = [x for x in cen if half(x) == b]
    print(f'HALF24 {b} cen_n={cm} cen_share={cm/len(cen):.2%} cen_symbols={len(set(syms[x["i"]] for x in sel))} '
          f'lt3_n={lm} lt3_share={lm/len(lt3):.2%} noncen_n={nm} cen_rate_of_lt3={cm/lm if lm else float("nan"):.2%} '
          f'expected_cen={exp:.1f} obs_over_exp={cm/exp if exp else float("nan"):.2f} '
          f'cen_slotdays={sum(x["hold"] for x in sel)} cen_slot_share={sum(x["hold"] for x in sel)/cen_slot:.2%}', flush=True)
for lab, bs_ in [('peak_06b_07a', ('06b', '07a')), ('pre_peak_05a_06a', ('05a', '05b', '06a')),
                 ('cliff_07b', ('07b',)), ('may_jul_rest', ('05a', '05b', '06a', '07b')),
                 ('outside_may_jul', tuple(b for b in HALVES if b[:2] not in ('05', '06', '07'))),
                 ('non_peak_all', tuple(b for b in HALVES if b not in ('06b', '07a')))]:
    cm = sum(cen_hc.get(b, 0) for b in bs_); lm = sum(lt3_hc.get(b, 0) for b in bs_)
    exp = len(cen) * lm / len(lt3)
    sel = [x for x in cen if half(x) in bs_]
    print(f'HALFWINDOW {lab} cen_n={cm} cen_share={cm/len(cen):.2%} cen_symbols={len(set(syms[x["i"]] for x in sel))} '
          f'lt3_n={lm} lt3_share={lm/len(lt3):.2%} cen_rate_of_lt3={cm/lm if lm else float("nan"):.2%} '
          f'expected_cen={exp:.1f} obs_over_exp={cm/exp if exp else float("nan"):.2f} '
          f'cen_slot_share={sum(x["hold"] for x in sel)/cen_slot:.2%}', flush=True)
# year x half-month matrix (cen/lt3), only halves with lt3>0 that year
for y in range(2021, 2027):
    cy = [x for x in cen if x['yr'] == y]; ly = [x for x in lt3 if x['yr'] == y]
    if not ly: continue
    cells = []
    for b in HALVES:
        lm = sum(1 for x in ly if half(x) == b); cm = sum(1 for x in cy if half(x) == b)
        if lm: cells.append(f'{b}:{cm}/{lm}({cm/lm:.0%})')
    print(f'YEAR_HALF {y} ' + ' '.join(cells), flush=True)
    for lab, bs_ in [('peak_06b_07a', ('06b', '07a')), ('06b', ('06b',)), ('07a', ('07a',)), ('07b', ('07b',)), ('non_peak', tuple(b for b in HALVES if b not in ('06b', '07a')))]:
        cm = sum(1 for x in cy if half(x) in bs_); lm = sum(1 for x in ly if half(x) in bs_)
        print(f'YEAR_HALFWINDOW {y} {lab} cen_n={cm}/{len(cy)} cen_share_of_year={cm/len(cy) if cy else float("nan"):.2%} '
              f'lt3_n={lm}/{len(ly)} lt3_share_of_year={lm/len(ly):.2%} cen_rate={cm/lm if lm else float("nan"):.2%} '
              f'cen_symbols={len(set(syms[x["i"]] for x in cy if half(x) in bs_))} '
              f'lt3_symbols={len(set(syms[x["i"]] for x in ly if half(x) in bs_))}', flush=True)
for lab, cond in [('2021-23', lambda y: y <= 2023), ('2024-26', lambda y: y >= 2024)]:
    cy = [x for x in cen if cond(x['yr'])]; ly = [x for x in lt3 if cond(x['yr'])]
    for b in ('05a', '05b', '06a', '06b', '07a', '07b'):
        cm = sum(1 for x in cy if half(x) == b); lm = sum(1 for x in ly if half(x) == b)
        print(f'ERA_HALF {lab} {b} cen_n={cm}/{len(cy)} ({cm/len(cy) if cy else float("nan"):.2%}) lt3_n={lm}/{len(ly)} '
              f'cen_rate={cm/lm if lm else float("nan"):.2%}', flush=True)
# 10-day buckets Jun-Jul (cliff granularity, pooled + per year cen/lt3)
def bucket10(x):
    m, dd = mon(x), int(days[x['t']][8:10])
    return f'{m:02d}-{"01-10" if dd <= 10 else "11-20" if dd <= 20 else "21-end"}'
for b in ['06-01-10', '06-11-20', '06-21-end', '07-01-10', '07-11-20', '07-21-end']:
    cm = sum(1 for x in cen if bucket10(x) == b); lm = sum(1 for x in lt3 if bucket10(x) == b)
    per = ' '.join(f'{y}:{sum(1 for x in cen if x["yr"]==y and bucket10(x)==b)}/{sum(1 for x in lt3 if x["yr"]==y and bucket10(x)==b)}' for y in range(2021, 2027))
    print(f'BUCKET10 {b} cen_n={cm} lt3_n={lm} cen_rate={cm/lm if lm else float("nan"):.2%} per_year_cen_lt3 {per}', flush=True)
# peak-window per-symbol composition
peak_cen = [x for x in cen if half(x) in ('06b', '07a')]
peak_lt3 = [x for x in lt3 if half(x) in ('06b', '07a')]
pc = Counter(syms[x['i']] for x in peak_cen)
print(f'PEAK_SYMBOLS cen_n={len(peak_cen)} symbols={len(pc)} top={pc.most_common(8)} '
      f'lt3_n={len(peak_lt3)} lt3_symbols={len(set(syms[x["i"]] for x in peak_lt3))} '
      f'peak_cen_by_half_06b={cen_hc["06b"]} 07a={cen_hc["07a"]} '
      f'symbols_in_both_halves={len(set(syms[x["i"]] for x in peak_cen if half(x)=="06b") & set(syms[x["i"]] for x in peak_cen if half(x)=="07a"))}', flush=True)
# 07b cliff: the single censored event + per-year/per-symbol lt3 composition
cen07b = [x for x in cen if half(x) == '07b']; lt307b = [x for x in lt3 if half(x) == '07b']
for x in cen07b:
    cl = [c for c in cen_clusters if any(z['t'] == x['t'] and z['i'] == x['i'] for z in c)]
    print(f'CLIFF07B_CEN sym={syms[x["i"]]} entry={days[x["t"]]} yr={x["yr"]} hold_td={x["hold"]} net@0.5%={x["net"]:+.4f} '
          f'cluster_first_entry={days[cl[0][0]["t"]] if cl else "NA"} cluster_cen_events={sum(1 for z in cl[0] if z["censored"]) if cl else "NA"}', flush=True)
print(f'CLIFF07B_TOT cen_n={len(cen07b)} lt3_n={len(lt307b)} lt3_symbols={len(set(syms[x["i"]] for x in lt307b))} '
      f'noncen_n={len(lt307b)-len(cen07b)} defer_noncen_n={sum(1 for x in lt307b if x["defer"] and not x["censored"])} '
      f'lt3_hold_mean={np.mean([x["hold"] for x in lt307b]):.1f} lt3_hold_med={np.median([x["hold"] for x in lt307b]):.0f} '
      f'expected_cen_under_lt3_mix={len(cen)*len(lt307b)/len(lt3):.1f}', flush=True)
for y in range(2021, 2027):
    ly = [x for x in lt307b if x['yr'] == y]; cy = [x for x in cen07b if x['yr'] == y]
    print(f'CLIFF07B_YEAR {y} cen_n={len(cy)} lt3_n={len(ly)} lt3_symbols={len(set(syms[x["i"]] for x in ly))} '
          f'cen_rate={len(cy)/len(ly) if ly else float("nan"):.2%} '
          f'peak_cen_same_year={sum(1 for x in peak_cen if x["yr"]==y)} peak_lt3_same_year={sum(1 for x in peak_lt3 if x["yr"]==y)}', flush=True)
c07 = Counter(syms[x['i']] for x in lt307b)
cen_syms = set(syms[x['i']] for x in cen)
print(f'CLIFF07B_SYMBOLS lt3_top={c07.most_common(10)} symbols_also_censored_elsewhere={sorted(set(c07) & cen_syms)} '
      f'n_such={len(set(c07) & cen_syms)}/{len(c07)} '
      f'events_from_cen_symbols={sum(v for k, v in c07.items() if k in cen_syms)}/{len(lt307b)}', flush=True)
# cluster first-entry half for lt3 events entering in 07b vs peak (continuation vs new trigger)
ev_cluster = {}
for c in clusters:
    for x in c: ev_cluster[(x['t'], x['i'])] = c
for lab, pool in [('07b', lt307b), ('peak_06b_07a', peak_lt3)]:
    first_halves = Counter(half(ev_cluster[(x['t'], x['i'])][0]) for x in pool)
    print(f'CLUSTER_FIRST_HALF_OF_ENTRY {lab} events={len(pool)} first_entry_half_dist={dict(sorted(first_halves.items()))} '
          f'events_in_cen_clusters={sum(1 for x in pool if any(z["censored"] for z in ev_cluster[(x["t"], x["i"])]))}', flush=True)


# ---- 5572: peak-position drift by year: peak half-month + cluster first-entry half ----
# half ordinal: 01a=1 .. 12b=24 (calendar half-month of entry)
def half_ord(x):
    m, dd = mon(x), int(days[x['t']][8:10])
    return (m-1)*2 + (1 if dd <= 15 else 2)
def ord_label(o):
    return f'{(o+1)//2:02d}{"a" if o % 2 == 1 else "b"}'
def wquantile_ord(pool):
    o = np.array(sorted(half_ord(x) for x in pool), float)
    return o
for y in list(range(2021, 2027)) + [0]:  # 0 = pooled
    cy = cen if y == 0 else [x for x in cen if x['yr'] == y]
    ly = lt3 if y == 0 else [x for x in lt3 if x['yr'] == y]
    lab = 'pooled' if y == 0 else str(y)
    if not ly: continue
    chc, lhc = Counter(map(half, cy)), Counter(map(half, ly))
    # peak by censored count (ties: earliest half listed, all tied halves shown)
    if cy:
        mx = max(chc.values()); peak_cnt = sorted([b for b, v in chc.items() if v == mx])
        top3 = sorted(chc.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
        # peak by censor rate, unrestricted and denom>=5 (descriptive only)
        rates = [(b, chc.get(b, 0)/lhc[b], chc.get(b, 0), lhc[b]) for b in lhc if lhc[b] > 0]
        rmax = max(r for _, r, _, _ in rates)
        peak_rate = sorted([b for b, r, _, _ in rates if r == rmax])
        rates5 = [(b, r, c, l) for b, r, c, l in rates if l >= 5]
        rmax5 = max(r for _, r, _, _ in rates5) if rates5 else float('nan')
        peak_rate5 = sorted([b for b, r, _, _ in rates5 if r == rmax5])
        oc, ol = wquantile_ord(cy), wquantile_ord(ly)
        offc = np.array([season_off(x) for x in cy], float)
        offl = np.array([season_off(x) for x in ly if 5 <= mon(x) <= 7], float)
        print(f'PEAK_YEAR {lab} cen_n={len(cy)} lt3_n={len(ly)} '
              f'peak_by_cen_count={peak_cnt} cen_n_at_peak={mx} share={mx/len(cy):.2%} '
              f'lt3_at_peak={[lhc[b] for b in peak_cnt]} rate_at_peak={[f"{chc[b]/lhc[b]:.2%}" for b in peak_cnt]} '
              f'top3_cen_halves={[(b, v, lhc[b], f"{v/lhc[b]:.2%}") for b, v in top3]} '
              f'peak_by_rate={peak_rate} rate={rmax:.2%} cen_lt3={[(chc.get(b,0), lhc[b]) for b in peak_rate]} '
              f'peak_by_rate_denom_ge5={peak_rate5} rate={rmax5:.2%} cen_lt3={[(chc.get(b,0), lhc[b]) for b in peak_rate5]} '
              f'cen_half_ord_mean={oc.mean():.2f} med={np.median(oc):.1f}({ord_label(int(np.median(oc)))}) '
              f'lt3_half_ord_mean={ol.mean():.2f} med={np.median(ol):.1f} '
              f'cen_days_since_may1 p25={np.percentile(offc,25):.0f} med={np.median(offc):.0f} p75={np.percentile(offc,75):.0f} mean={offc.mean():.1f} '
              f'lt3_may_jul_days_since_may1 n={len(offl)} med={np.median(offl):.0f} mean={offl.mean():.1f}', flush=True)
    else:
        lmx = max(lhc.values())
        print(f'PEAK_YEAR {lab} cen_n=0 lt3_n={len(ly)} peak_by_cen_count=NONE '
              f'lt3_peak_half={sorted([b for b, v in lhc.items() if v == lmx])} lt3_n_at_peak={lmx}', flush=True)
    # lt3 denominator peak (count) for contrast
    lmx = max(lhc.values())
    print(f'LT3_PEAK_YEAR {lab} lt3_peak_by_count={sorted([b for b, v in lhc.items() if v == lmx])} '
          f'lt3_n_at_peak={lmx}/{len(ly)} ({lmx/len(ly):.2%}) cen_at_lt3_peak={sum(chc.get(b,0) for b in lhc if lhc[b]==lmx)}', flush=True)

# cluster first-entry half composition by year (cen clusters vs all lt3 clusters)
for y in list(range(2021, 2027)) + [0]:
    ac = clusters if y == 0 else [c for c in clusters if c[0]['yr'] == y]
    cc = cen_clusters if y == 0 else [c for c in cen_clusters if c[0]['yr'] == y]
    lab = 'pooled' if y == 0 else str(y)
    if not ac: continue
    af = Counter(half(c[0]) for c in ac); cf = Counter(half(c[0]) for c in cc)
    cells = []
    for b in HALVES:
        if af.get(b, 0): cells.append(f'{b}:cenCl{cf.get(b,0)}/lt3Cl{af[b]}({cf.get(b,0)/af[b]:.0%})')
    print(f'CLUSTER_FIRST_HALF_YEAR {lab} lt3_clusters={len(ac)} cen_clusters={len(cc)} '
          f'cen_cluster_rate={len(cc)/len(ac):.2%} ' + ' '.join(cells), flush=True)
    if cc:
        oc = np.array([half_ord(c[0]) for c in cc], float)
        oa = np.array([half_ord(c[0]) for c in ac], float)
        first_cen_half = Counter(half(min((x for x in c if x['censored']), key=lambda x: x['t'])) for c in cc)
        lag_td = [min(x['t'] for x in c if x['censored']) - c[0]['t'] for c in cc]
        lag_half = [half_ord(min((x for x in c if x['censored']), key=lambda x: x['t'])) - half_ord(c[0]) for c in cc]
        print(f'CLUSTER_FIRST_SUM {lab} cen_first_half_dist={dict(sorted(cf.items()))} '
              f'cen_first_half_ord_mean={oc.mean():.2f} med={np.median(oc):.1f}({ord_label(int(np.median(oc)))}) '
              f'lt3_first_half_ord_mean={oa.mean():.2f} med={np.median(oa):.1f} '
              f'first_cen_entry_half_dist={dict(sorted(first_cen_half.items()))} '
              f'lag_first_to_first_cen_td med={np.median(lag_td):.0f} mean={np.mean(lag_td):.1f} max={max(lag_td)} '
              f'lag_half_steps dist={dict(sorted(Counter(lag_half).items()))}', flush=True)

# censored event half relative to its cluster first-entry half (step difference)
for y in list(range(2021, 2027)) + [0]:
    cc = cen_clusters if y == 0 else [c for c in cen_clusters if c[0]['yr'] == y]
    lab = 'pooled' if y == 0 else str(y)
    if not cc: continue
    steps = Counter()
    mat = Counter()
    for c in cc:
        f = half(c[0])
        for x in c:
            if x['censored']:
                steps[half_ord(x) - half_ord(c[0])] += 1
                mat[(f, half(x))] += 1
    tot = sum(steps.values())
    print(f'CEN_EVENT_STEP_FROM_CLUSTER_FIRST {lab} cen_n={tot} steps={dict(sorted(steps.items()))} '
          f'same_half={steps.get(0,0)} ({steps.get(0,0)/tot:.2%}) plus1={steps.get(1,0)} ({steps.get(1,0)/tot:.2%}) '
          f'plus2plus={sum(v for k, v in steps.items() if k >= 2)} ({sum(v for k, v in steps.items() if k >= 2)/tot:.2%}) '
          f'minus={sum(v for k, v in steps.items() if k < 0)}', flush=True)
    print(f'CEN_EVENT_MATRIX {lab} first_half_x_event_half={dict(sorted(mat.items()))}', flush=True)
    # cluster-equal-weight: each cen cluster 1 vote at median censored-event half ordinal
    meds = []
    for c in cc:
        o = sorted(half_ord(x) for x in c if x['censored'])
        meds.append(float(np.median(o)))
    print(f'CLUSTER_EQUAL_WEIGHT {lab} cen_clusters={len(cc)} cluster_median_cen_half_ords={sorted(meds)} '
          f'mean={np.mean(meds):.2f} med={np.median(meds):.1f}({ord_label(int(np.median(meds)))})', flush=True)

# 2022 / 2026 per-cluster detail (drift years)
for y in (2022, 2026):
    for c in sorted([c for c in cen_clusters if c[0]['yr'] == y], key=lambda c: c[0]['t']):
        cen_in = [x for x in c if x['censored']]
        fc = min(cen_in, key=lambda x: x['t'])
        print(f'DRIFT_CLUSTER {y} {syms[c[0]["i"]]} first_entry={days[c[0]["t"]]}({half(c[0])}) '
              f'first_cen_entry={days[fc["t"]]}({half(fc)}) lag_td={fc["t"]-c[0]["t"]} '
              f'events={len(c)} cen_events={len(cen_in)} cen_event_halves={dict(sorted(Counter(map(half, cen_in)).items()))} '
              f'all_event_halves={dict(sorted(Counter(map(half, c)).items()))}', flush=True)
    # lt3 pool halves that year in May-Jul, for denominator contrast
    ly = [x for x in lt3 if x['yr'] == y]
    print(f'DRIFT_YEAR_LT3 {y} lt3_n={len(ly)} may_jul_halves=' +
          ' '.join(f'{b}:{sum(1 for x in cen if x["yr"]==y and half(x)==b)}/{sum(1 for x in ly if half(x)==b)}'
                   for b in ('05a','05b','06a','06b','07a','07b')), flush=True)


# era drift summary + lock asserts for 5572 headline numbers (observed this run, regression lock)
for lab, cond in [('2021-23', lambda y: y <= 2023), ('2024-26', lambda y: y >= 2024)]:
    cy = [x for x in cen if cond(x['yr'])]; cc = [c for c in cen_clusters if cond(c[0]['yr'])]
    chc = Counter(map(half, cy))
    oc = np.array([half_ord(x) for x in cy], float); of = np.array([half_ord(c[0]) for c in cc], float)
    off = np.array([season_off(x) for x in cy], float)
    print(f'ERA_DRIFT {lab} cen_n={len(cy)} cen_halves={dict(sorted(chc.items()))} '
          f'peak={max(chc, key=lambda b: chc[b])} cen_half_ord_mean={oc.mean():.2f} med={np.median(oc):.1f} '
          f'days_since_may1_med={np.median(off):.0f} mean={off.mean():.1f} '
          f'cen_clusters={len(cc)} first_half_dist={dict(sorted(Counter(half(c[0]) for c in cc).items()))} '
          f'first_half_ord_mean={of.mean():.2f} med={np.median(of):.1f}', flush=True)
peak_by_year = {}
for y in range(2022, 2027):
    chc = Counter(map(half, [x for x in cen if x['yr'] == y]))
    peak_by_year[y] = sorted([b for b, v in chc.items() if v == max(chc.values())])
assert peak_by_year == {2022: ['06a'], 2023: ['06b'], 2024: ['06b'], 2025: ['06b', '07a'], 2026: ['07a']}, peak_by_year
assert Counter(half(c[0]) for c in cen_clusters if c[0]['yr'] == 2022) == Counter({'04b': 1, '05a': 1, '06a': 4, '06b': 1})
assert Counter(half(c[0]) for c in cen_clusters if c[0]['yr'] == 2026) == Counter({'06a': 1, '06b': 2})
assert sum(1 for c in cen_clusters if c[0]['yr'] == 2026 for x in c if x['censored'] and half_ord(x) - half_ord(c[0]) == 1) == 12
print('ASSERT 5572 peak_by_year 2022=06a 2023/24=06b 2025=06b+07a 2026=07a; cluster_first 2022/2026; 2026 plus1_step=12 OK', flush=True)


# ---- 5577: 2026 intra-cluster continuation composition (3 clusters, 15 censored, 12 at step+1) ----
cc26 = sorted([c for c in cen_clusters if c[0]['yr'] == 2026], key=lambda c: c[0]['t'])
cen26 = [x for c in cc26 for x in c if x['censored']]
non26_in = [x for c in cc26 for x in c if not x['censored']]
def step_of(c, x): return half_ord(x) - half_ord(c[0])
plus1_26 = [x for c in cc26 for x in c if x['censored'] and step_of(c, x) == 1]
same_26 = [x for c in cc26 for x in c if x['censored'] and step_of(c, x) == 0]
assert len(cc26) == 3 and len(cen26) == 15 and len(plus1_26) == 12 and len(same_26) == 3
assert sorted(sum(1 for x in c if x['censored']) for c in cc26) == [3, 6, 6]
assert sum(len(c) for c in cc26) == len(cen26) + len(non26_in)
print(f'C26_TOT cen_clusters={len(cc26)} cen_n={len(cen26)} plus1_n={len(plus1_26)} ({len(plus1_26)/len(cen26):.2%}) '
      f'same_n={len(same_26)} ({len(same_26)/len(cen26):.2%}) cluster_events={sum(len(c) for c in cc26)} '
      f'noncen_in_clusters={len(non26_in)} cen_share_of_cluster_events={len(cen26)/sum(len(c) for c in cc26):.2%}', flush=True)
# per-cluster + per-event detail (all events in the 3 clusters, censored and not)
for c in cc26:
    i = c[0]['i']; sym = syms[i]
    u_tr = e
    while u_tr >= 0 and not traded[u_tr, i]: u_tr -= 1
    u_sell = e
    while u_sell >= 0 and not (traded[u_sell, i] and not dnS[u_sell, i]): u_sell -= 1
    cen_in = [x for x in c if x['censored']]; non_in = [x for x in c if not x['censored']]
    steps_cen = Counter(step_of(c, x) for x in cen_in)
    seq_cen = [k+1 for k, x in enumerate(c) if x['censored']]
    seq_non = [k+1 for k, x in enumerate(c) if not x['censored']]
    gaps = [c[k+1]['t'] - c[k]['t'] for k in range(len(c)-1)]
    fc = min(cen_in, key=lambda x: x['t'])
    # identity: censored <=> no sellable day in [t+10, e] <=> last_sellable < t+10
    pred = [bool(u_sell < x['t'] + 10) for x in c]
    assert pred == [bool(x['censored']) for x in c], sym
    print(f'C26_CLUSTER {sym} first_entry={days[c[0]["t"]]}({half(c[0])}) last_entry={days[c[-1]["t"]]}({half(c[-1])}) '
          f'span_td={c[-1]["t"]-c[0]["t"]} events={len(c)} cen={len(cen_in)} noncen={len(non_in)} '
          f'cen_steps={dict(sorted(steps_cen.items()))} cen_halves={dict(sorted(Counter(map(half, cen_in)).items()))} '
          f'noncen_halves={dict(sorted(Counter(map(half, non_in)).items()))} '
          f'all_halves={dict(sorted(Counter(map(half, c)).items()))} '
          f'first_cen_entry={days[fc["t"]]}({half(fc)}) lag_first_to_first_cen_td={fc["t"]-c[0]["t"]} '
          f'seq_cen={seq_cen} seq_noncen={seq_non} cen_is_suffix={seq_cen == list(range(seq_cen[0], len(c)+1))} '
          f'noncen_after_first_cen={sum(1 for x in non_in if x["t"] > fc["t"])} entry_gaps_td={gaps} '
          f'last_traded={days[u_tr]} last_sellable={days[u_sell]} '
          f'cen_slotdays={sum(x["hold"] for x in cen_in)} cen_hold_mean={np.mean([x["hold"] for x in cen_in]):.1f} '
          f'cen_hold_min={min(x["hold"] for x in cen_in)} cen_hold_max={max(x["hold"] for x in cen_in)} '
          f'cen_price_mean={np.mean([x["p"] for x in cen_in]):.4f} cen_price_min={min(x["p"] for x in cen_in):.4f} '
          f'cen_price_max={max(x["p"] for x in cen_in):.4f} cen_net_mean@0.5%={np.mean([x["net"] for x in cen_in]):+.4f} '
          f'cen_susp={sum(x["susp"] for x in cen_in)} cen_dn={sum(x["dn"] for x in cen_in)} '
          f'cen_st_hold_n={sum(x["st_hold"] for x in cen_in)}/{len(cen_in)} '
          f'noncen_hold={ [x["hold"] for x in non_in] } noncen_net_mean@0.5%={np.mean([x["net"] for x in non_in]) if non_in else float("nan"):+.4f} '
          f'pred_cen_by_last_sellable_eq_actual={pred == [bool(x["censored"]) for x in c]}', flush=True)
    for k, x in enumerate(c):
        print(f'C26_EVENT {sym} seq={k+1}/{len(c)} entry={days[x["t"]]} half={half(x)} step={step_of(c, x):+d} '
              f'price={x["p"]:.4f} censored={int(x["censored"])} exit={days[x["ex"]]} hold_td={x["hold"]} '
              f'net@0.5%={x["net"]:+.4f} defer={int(x["defer"])} susp={x["susp"]} dn={x["dn"]} st_hold={int(x["st_hold"])} '
              f'td_entry_to_last_traded={u_tr - x["t"]} td_entry_to_last_sellable={u_sell - x["t"]} '
              f'entry_plus10={days[min(x["t"]+10, e)]}', flush=True)
# same-half (3) vs next-half (12) composition
cen26_slot = sum(x['hold'] for x in cen26)
for lab, pool in [('same_half_step0', same_26), ('next_half_step_plus1', plus1_26), ('all_cen26', cen26),
                  ('noncen_in_c26_clusters', non26_in)]:
    if not pool: continue
    seg = Counter('lt1' if x['p'] < 1 else '1to2' if x['p'] < 2 else '2to3' for x in pool)
    print(f'C26_GROUP {lab} n={len(pool)} share_of_cen26={len(pool)/len(cen26):.2%} '
          f'symbols={sorted(set(syms[x["i"]] for x in pool))} halves={dict(sorted(Counter(map(half, pool)).items()))} '
          f'entry_range={days[min(x["t"] for x in pool)]}..{days[max(x["t"] for x in pool)]} '
          f'slotdays={sum(x["hold"] for x in pool)} slot_share_of_cen26={sum(x["hold"] for x in pool)/cen26_slot:.2%} '
          f'hold_mean={np.mean([x["hold"] for x in pool]):.1f} hold_med={np.median([x["hold"] for x in pool]):.0f} '
          f'hold_min={min(x["hold"] for x in pool)} hold_max={max(x["hold"] for x in pool)} '
          f'price_mean={np.mean([x["p"] for x in pool]):.4f} price_med={np.median([x["p"] for x in pool]):.4f} '
          f'price_min={min(x["p"] for x in pool):.4f} price_max={max(x["p"] for x in pool):.4f} price_segs={dict(sorted(seg.items()))} '
          f'net_mean@0.5%={np.mean([x["net"] for x in pool]):+.4f} net_med={np.median([x["net"] for x in pool]):+.4f} '
          f'win={np.mean(np.array([x["net"] for x in pool]) > 0):.2%} defer_n={sum(x["defer"] for x in pool)} '
          f'susp={sum(x["susp"] for x in pool)} dn={sum(x["dn"] for x in pool)} '
          f'st_hold_n={sum(x["st_hold"] for x in pool)}/{len(pool)}', flush=True)
assert sum(x['hold'] for x in same_26) + sum(x['hold'] for x in plus1_26) == cen26_slot
# step purity per censored cluster: 2026 vs pooled vs other years
def purity(cc):
    pure0 = pure1 = mixed = other = 0
    for c in cc:
        st = set(step_of(c, x) for x in c if x['censored'])
        if st == {0}: pure0 += 1
        elif st == {1}: pure1 += 1
        elif st <= {0, 1}: mixed += 1
        else: other += 1
    return pure0, pure1, mixed, other
for lab, cc in [('2026', cc26), ('pooled', cen_clusters),
                ('2022-25', [c for c in cen_clusters if c[0]['yr'] != 2026])] + \
               [(str(y), [c for c in cen_clusters if c[0]['yr'] == y]) for y in range(2022, 2026)]:
    p0, p1, mx, ot = purity(cc)
    print(f'C26_PURITY {lab} cen_clusters={len(cc)} pure_step0={p0} pure_step_plus1={p1} mixed_0_1={mx} has_step_ge2={ot}', flush=True)
assert purity(cc26) == (1, 2, 0, 0)
# 2026 lt3 denominator by half x inside/outside the 3 censored clusters
in_c26 = set((x['t'], x['i']) for c in cc26 for x in c)
lt3_26 = [x for x in lt3 if x['yr'] == 2026]
for b in ('06a', '06b', '07a'):
    pool = [x for x in lt3_26 if half(x) == b]
    inside = [x for x in pool if (x['t'], x['i']) in in_c26]
    outside = [x for x in pool if (x['t'], x['i']) not in in_c26]
    print(f'C26_DENOM {b} lt3_n={len(pool)} cen_n={sum(x["censored"] for x in pool)} '
          f'cen_rate={sum(x["censored"] for x in pool)/len(pool) if pool else float("nan"):.2%} '
          f'inside_c26_clusters n={len(inside)} cen={sum(x["censored"] for x in inside)} symbols={sorted(set(syms[x["i"]] for x in inside))} '
          f'outside n={len(outside)} cen={sum(x["censored"] for x in outside)} symbols={sorted(set(syms[x["i"]] for x in outside))}', flush=True)
print(f'C26_DENOM_TOT lt3_2026_n={len(lt3_26)} cen_n={sum(x["censored"] for x in lt3_26)} '
      f'inside_c26 n={sum(1 for x in lt3_26 if (x["t"], x["i"]) in in_c26)} '
      f'outside n={sum(1 for x in lt3_26 if (x["t"], x["i"]) not in in_c26)} '
      f'outside_cen={sum(x["censored"] for x in lt3_26 if (x["t"], x["i"]) not in in_c26)}', flush=True)
# actual basket load of the 2026 censored events (30 seeds, noprice arm)
evkey26 = {(x['t'], x['i']): x for x in ev}
cen26_keys = set((x['t'], x['i']) for x in cen26)
plus1_keys = set((x['t'], x['i']) for x in plus1_26)
for lab, keys in [('cen26_all', cen26_keys), ('cen26_plus1', plus1_keys),
                  ('cen26_same', cen26_keys - plus1_keys)] + \
                 [(syms[c[0]['i']], set((x['t'], x['i']) for x in c if x['censored'])) for c in cc26]:
    cnts = [sum(1 for en, i, fac, ex in tr if (en, i) in keys) for tr in arm_res['noprice']['all_tr']]
    slots = [sum(ex-en for en, i, fac, ex in tr if (en, i) in keys) for tr in arm_res['noprice']['all_tr']]
    print(f'C26_TAKEN {lab} pool_n={len(keys)} taken_cnt_mean={np.mean(cnts):.2f} taken_cnt_max={max(cnts)} '
          f'seeds_with_ge1={sum(1 for v in cnts if v >= 1)}/30 slotdays_mean={np.mean(slots):.1f}', flush=True)
print('ASSERT 5577 2026 cen_clusters=3 cen=15 plus1=12 same=3 purity=(1,2,0,0) last_sellable_identity OK', flush=True)

# taken (actual basket) censored load, reproduce 5557
evkey = {(x['t'], x['i']): x for x in ev}
ccnt = [sum(1 for en, i, fac, ex in tr if evkey[(en, i)]['censored']) for tr in arm_res['noprice']['all_tr']]
cslot = [sum(ex-en for en, i, fac, ex in tr if evkey[(en, i)]['censored']) for tr in arm_res['noprice']['all_tr']]
print(f'TAKEN_CENSORED cnt_mean={np.mean(ccnt):.2f} slotdays_mean={np.mean(cslot):.1f}', flush=True)
assert abs(np.mean(ccnt) - 6.80) < 0.005 and abs(np.mean(cslot) - 5506.4) < 0.05
print('ASSERT taken_censored 6.80 / 5506.4 OK', flush=True)

# ---- 5582: identity boundary/counterexample audit outside the 22 censored clusters ----
# last_sellable per symbol: last index <=e with traded & not dn-sealed (same def as 5577 C26 scan).
sellable = traded & ~dnS
last_sell_idx = np.full(N, -1, int); last_tr_idx = np.full(N, -1, int)
for i in range(N):
    w = np.where(sellable[:e+1, i])[0]
    if len(w): last_sell_idx[i] = int(w[-1])
    w = np.where(traded[:e+1, i])[0]
    if len(w): last_tr_idx[i] = int(w[-1])
def dist_ls(x): return int(last_sell_idx[x['i']] - x['t'])
in22_keys = set((x['t'], x['i']) for c in cen_clusters for x in c)
in22 = [x for x in lt3 if (x['t'], x['i']) in in22_keys]
out22 = [x for x in lt3 if (x['t'], x['i']) not in in22_keys]
assert len(in22) == 179 and len(out22) == 635 and len(in22) + len(out22) == len(lt3) == 814
assert sum(x['censored'] for x in in22) == 137 and sum(x['censored'] for x in out22) == 0
# 5577 key-number regression lock (2026 clusters / identity inside them)
cen26_d = [dist_ls(x) for x in cen26]; non26_d = [dist_ls(x) for x in non26_in]
assert (min(cen26_d), max(cen26_d)) == (0, 8) and (min(non26_d), max(non26_d)) == (10, 13)
assert 9 not in cen26_d + non26_d
print(f'ASSERT 5577-repro in22=179(137cen+42noncen) out22=635(0cen) cen26_dist=0..8 non26_dist=10..13 no9 OK', flush=True)

def pool_audit(lab, pool):
    ds = np.array([dist_ls(x) for x in pool], float)
    cen_ = np.array([bool(x['censored']) for x in pool])
    lt10 = ds < 10
    a = int((lt10 & ~cen_).sum())   # counterexample A: dist<10 yet not censored
    b = int((~lt10 & cen_).sum())   # counterexample B: dist>=10 yet censored
    print(f'ID5582_POOL {lab} n={len(pool)} symbols={len(set(x["i"] for x in pool))} cen_n={int(cen_.sum())} '
          f'dist_lt10_cen={int((lt10 & cen_).sum())} dist_lt10_noncen_counterA={a} '
          f'dist_ge10_cen_counterB={b} dist_ge10_noncen={int((~lt10 & ~cen_).sum())} '
          f'identity_match={len(pool)-a-b}/{len(pool)} ({(len(pool)-a-b)/len(pool):.2%}) '
          f'dist_min={ds.min():.0f} dist_p10={np.percentile(ds,10):.0f} dist_med={np.median(ds):.0f} '
          f'dist_p90={np.percentile(ds,90):.0f} dist_max={ds.max():.0f} '
          f'dist_lt10_n={int(lt10.sum())} dist_lt20_n={int((ds<20).sum())} '
          f'boundary9_n={int((ds==9).sum())} boundary9_cen={int(((ds==9)&cen_).sum())} '
          f'boundary10_n={int((ds==10).sum())} boundary10_cen={int(((ds==10)&cen_).sum())} '
          f'boundary11_n={int((ds==11).sum())} boundary11_cen={int(((ds==11)&cen_).sum())}', flush=True)
    return a, b
pools5582 = [('in22_lt3', in22), ('out22_lt3', out22), ('all_lt3', lt3),
             ('ge3', ge3), ('all_noprice_pool', ev)]
res5582 = {lab: pool_audit(lab, pool) for lab, pool in pools5582}
# structural proof checks: B impossible; every A must be sample-end truncation
# (t+10>e, exit forced to e, e sellable so not censored, dist=e-t in 1..9)
for lab, pool in pools5582:
    assert res5582[lab][1] == 0, lab
    for x in pool:
        if dist_ls(x) < 10 and not x['censored']:
            assert x['t'] + 10 > e and x['ex'] == e and sellable[e, x['i']] and dist_ls(x) == e - x['t'], (lab, syms[x['i']], days[x['t']])
print('ASSERT counterB=0 all pools; every counterA is t+10>e & exit=e & e-sellable OK', flush=True)
# refined identity: censored <=> dist<10 AND NOT(t+10>e AND sellable at e)
for lab, pool in pools5582:
    bad_ref = sum(1 for x in pool if bool(x['censored']) != bool(dist_ls(x) < 10 and not (x['t'] + 10 > e and sellable[e, x['i']])))
    print(f'ID5582_REFINED {lab} mismatch={bad_ref}/{len(pool)}', flush=True)
    assert bad_ref == 0, lab
# every counterexample A event, all pools (lt3 first, then ge3)
for lab, pool in [('lt3', lt3), ('ge3', ge3)]:
    cas = [x for x in pool if dist_ls(x) < 10 and not x['censored']]
    for x in sorted(cas, key=lambda x: (x['t'], syms[x['i']])):
        print(f'ID5582_COUNTERA {lab} sym={syms[x["i"]]} entry={days[x["t"]]} price={x["p"]:.4f} '
              f'dist_last_sellable={dist_ls(x)} last_sellable={days[last_sell_idx[x["i"]]]} '
              f'entry_plus10_td_beyond_e={x["t"]+10-e} exit={days[x["ex"]]} hold_td={x["hold"]} '
              f'net@0.5%={x["net"]:+.4f} in22={int((x["t"],x["i"]) in in22_keys)}', flush=True)
    print(f'ID5582_COUNTERA_TOT {lab} n={len(cas)}', flush=True)
# censored-side dist range (all lt3) + noncen inside 22 clusters
cen_d = [dist_ls(x) for x in cen]; non_in_d = [dist_ls(x) for x in in22 if not x['censored']]
print(f'ID5582_CEN_DIST n={len(cen_d)} min={min(cen_d)} max={max(cen_d)} dist_hist={dict(sorted(Counter(cen_d).items()))}', flush=True)
print(f'ID5582_NONCEN_IN22_DIST n={len(non_in_d)} min={min(non_in_d)} max={max(non_in_d)} '
      f'lt10_n={sum(1 for v in non_in_d if v<10)} eq10_n={sum(1 for v in non_in_d if v==10)} '
      f'eq11_n={sum(1 for v in non_in_d if v==11)} lt20_n={sum(1 for v in non_in_d if v<20)}', flush=True)
# out22 dist distribution: buckets / quantiles / last-sellable timing / exit shape
od = np.array([dist_ls(x) for x in out22], float)
buckets = [('<0', od < 0), ('0-8', (od >= 0) & (od <= 8)), ('9', od == 9), ('10', od == 10),
           ('11', od == 11), ('12-19', (od >= 12) & (od <= 19)), ('20-59', (od >= 20) & (od <= 59)),
           ('60-249', (od >= 60) & (od <= 249)), ('250-999', (od >= 250) & (od <= 999)), ('>=1000', od >= 1000)]
print('ID5582_OUT22_BUCKETS ' + ' '.join(f'{k}={int(v.sum())}({v.mean():.2%})' for k, v in buckets), flush=True)
print(f'ID5582_OUT22_DIST n={len(out22)} symbols={len(set(x["i"] for x in out22))} min={od.min():.0f} '
      f'p1={np.percentile(od,1):.0f} p5={np.percentile(od,5):.0f} p10={np.percentile(od,10):.0f} '
      f'p25={np.percentile(od,25):.0f} med={np.median(od):.0f} p75={np.percentile(od,75):.0f} '
      f'p90={np.percentile(od,90):.0f} max={od.max():.0f} mean={od.mean():.1f} '
      f'lt10_n={int((od<10).sum())} lt20_n={int((od<20).sum())} lt60_n={int((od<60).sum())} '
      f'ge250_n={int((od>=250).sum())} ({(od>=250).mean():.2%})', flush=True)
ls_e = [x for x in out22 if last_sell_idx[x['i']] == e]
ls_before = [x for x in out22 if last_sell_idx[x['i']] < e]
print(f'ID5582_OUT22_LASTSELLABLE at_e_n={len(ls_e)} ({len(ls_e)/len(out22):.2%}) '
      f'at_e_symbols={len(set(x["i"] for x in ls_e))} before_e_n={len(ls_before)} '
      f'before_e_symbols={len(set(x["i"] for x in ls_before))} '
      f'before_e_dist_min={min(dist_ls(x) for x in ls_before)} before_e_dist_med={np.median([dist_ls(x) for x in ls_before]):.0f} '
      f'last_sellable_eq_last_traded_n={sum(1 for x in out22 if last_sell_idx[x["i"]]==last_tr_idx[x["i"]])}', flush=True)
print(f'ID5582_OUT22_EXIT hold_eq10_n={sum(1 for x in out22 if x["hold"]==10)} '
      f'({np.mean([x["hold"]==10 for x in out22]):.2%}) defer_n={sum(x["defer"] for x in out22)} '
      f'hold_lt10_n={sum(1 for x in out22 if x["hold"]<10)} hold_max={max(x["hold"] for x in out22)} '
      f'entry_years={dict(sorted(Counter(x["yr"] for x in out22).items()))}', flush=True)
for y in range(2021, 2027):
    pool = [x for x in out22 if x['yr'] == y]
    if not pool: continue
    pd_ = [dist_ls(x) for x in pool]
    print(f'ID5582_OUT22_YEAR {y} n={len(pool)} cen_n=0 dist_min={min(pd_)} dist_med={np.median(pd_):.0f} '
          f'lt10_n={sum(1 for v in pd_ if v<10)} lt20_n={sum(1 for v in pd_ if v<20)} '
          f'boundary9_10_11={[sum(1 for v in pd_ if v==k) for k in (9,10,11)]}', flush=True)
# out22 near-boundary events (dist<20), each one
near = sorted([x for x in out22 if dist_ls(x) < 20], key=lambda x: (dist_ls(x), x['t'], syms[x['i']]))
for x in near:
    print(f'ID5582_OUT22_NEAR sym={syms[x["i"]]} entry={days[x["t"]]} price={x["p"]:.4f} dist={dist_ls(x)} '
      f'last_sellable={days[last_sell_idx[x["i"]]]} last_traded={days[last_tr_idx[x["i"]]]} '
      f'exit={days[x["ex"]]} hold_td={x["hold"]} defer={int(x["defer"])} net@0.5%={x["net"]:+.4f}', flush=True)
print(f'ID5582_OUT22_NEAR_TOT lt20_n={len(near)} symbols={len(set(x["i"] for x in near))}', flush=True)
# boundary 9/10/11 composition: lt3 events listed; all-pool counts by price seg/year
for k in (9, 10, 11):
    pool = [x for x in lt3 if dist_ls(x) == k]
    print(f'ID5582_BOUNDARY_LT3 dist={k} n={len(pool)} cen_n={sum(x["censored"] for x in pool)} '
          f'in22_n={sum(1 for x in pool if (x["t"],x["i"]) in in22_keys)} '
          f'years={dict(sorted(Counter(x["yr"] for x in pool).items()))} '
          f'symbols={sorted(set(syms[x["i"]] for x in pool))}', flush=True)
    for x in sorted(pool, key=lambda x: (x['t'], syms[x['i']])):
        print(f'ID5582_BOUNDARY_LT3_EVENT dist={k} sym={syms[x["i"]]} entry={days[x["t"]]} price={x["p"]:.4f} '
              f'censored={int(x["censored"])} in22={int((x["t"],x["i"]) in in22_keys)} '
              f'last_sellable={days[last_sell_idx[x["i"]]]} exit={days[x["ex"]]} hold_td={x["hold"]}', flush=True)
    pool_all = [x for x in ev if dist_ls(x) == k]
    seg = Counter('lt3' if x['p'] < 3 else 'ge3' for x in pool_all)
    print(f'ID5582_BOUNDARY_POOL dist={k} n={len(pool_all)} cen_n={sum(x["censored"] for x in pool_all)} '
          f'segs={dict(sorted(seg.items()))} years={dict(sorted(Counter(x["yr"] for x in pool_all).items()))}', flush=True)
# smallest-dist symbol per out22 symbol (closest approaches outside clusters)
best = {}
for x in out22:
    if x['i'] not in best or dist_ls(x) < dist_ls(best[x['i']]): best[x['i']] = x
for x in sorted(best.values(), key=lambda x: dist_ls(x))[:10]:
    print(f'ID5582_OUT22_CLOSEST_SYM sym={syms[x["i"]]} entry={days[x["t"]]} dist={dist_ls(x)} '
          f'last_sellable={days[last_sell_idx[x["i"]]]} exit={days[x["ex"]]} hold_td={x["hold"]}', flush=True)
for x in [x for x in ev if dist_ls(x) < 0]:
    print(f'ID5582_NEGDIST sym={syms[x["i"]]} entry={days[x["t"]]} price={x["p"]:.4f} dist={dist_ls(x)} '
          f'last_sellable={days[last_sell_idx[x["i"]]]} last_traded={days[last_tr_idx[x["i"]]]} '
          f'entry_traded={int(traded[x["t"],x["i"]])} entry_dn_sealed={int(dnS[x["t"],x["i"]])} '
          f'censored={int(x["censored"])} exit={days[x["ex"]]} hold_td={x["hold"]}', flush=True)
for x in [x for x in out22 if 20 <= dist_ls(x) <= 59]:
    print(f'ID5582_OUT22_20_59 sym={syms[x["i"]]} entry={days[x["t"]]} price={x["p"]:.4f} dist={dist_ls(x)} '
          f'last_sellable={days[last_sell_idx[x["i"]]]} exit={days[x["ex"]]} hold_td={x["hold"]}', flush=True)
print(f'ID5582_SUM out22_n={len(out22)} out22_cen=0 out22_counterA={res5582["out22_lt3"][0]} '
      f'all_lt3_counterA={res5582["all_lt3"][0]} all_pool_counterA={res5582["all_noprice_pool"][0]} '
      f'counterB_all=0 refined_mismatch_all=0 formal_pass=0', flush=True)



# ---- 5587: 3 sample-end truncation counterexamples, per-event composition + refined identity ----
# 5582 key-number regression lock
assert res5582 == {'in22_lt3': (0, 0), 'out22_lt3': (0, 0), 'all_lt3': (0, 0),
                   'ge3': (3, 0), 'all_noprice_pool': (3, 0)}, res5582
ca5587 = sorted([x for x in ev if dist_ls(x) < 10 and not x['censored']],
                key=lambda x: (x['t'], syms[x['i']]))
assert [(syms[x['i']], days[x['t']], round(x['p'], 4), dist_ls(x), x['hold']) for x in ca5587] == [
    ('sh603813', '2026-11-17', 21.96, 9, 9),
    ('sh600749', '2026-11-26', 10.02, 2, 2),
    ('sz000850', '2026-11-26', 3.13, 2, 2)]
assert [round(x['net'], 4) for x in ca5587] == [0.0647, 0.0509, 0.0621]
assert all(x['ex'] == e and last_sell_idx[x['i']] == e and last_tr_idx[x['i']] == e
           and x['t'] + 10 > e and sellable[e, x['i']] for x in ca5587)
print('ASSERT 5582-repro counterA=3 sh603813/sh600749/sz000850 dist=9/2/2 hold=9/2/2 '
      'net@0.5%=+0.0647/+0.0509/+0.0621 refined_mismatch=0 all pools OK', flush=True)

# per-event composition: signal/entry/exit, truncated hold, path sellability, nets at 3 costs
for x in ca5587:
    i, t = x['i'], x['t']
    path = list(range(t, e + 1))
    rel = [float(Cf[u, i] / Cf[t, i] - 1) for u in path]
    gross = float(P_coarse[e, i] / P_coarse[t, i] - 1)
    print(f'CA5587_EVENT sym={syms[i]} signal={days[t-1]} entry={days[t]} entry_idx={t} e_idx={e} '
          f'entry_to_e_td={e-t} dist_last_sellable={dist_ls(x)} entry_plus10_beyond_e_td={t+10-e} '
          f'price_entry={x["p"]:.4f} price_exit_e={float(Cf[e, i]):.4f} exit={days[x["ex"]]} '
          f'hold_td={x["hold"]} hold_shortfall_vs10_td={10-x["hold"]} censored={int(x["censored"])} '
          f'defer={int(x["defer"])} susp_deferwin={x["susp"]} dn_deferwin={x["dn"]} '
          f'st_hold={int(x["st_hold"])} st_entry={int(isST[t, i])} st_e={int(isST[e, i])} '
          f'gross={gross:+.4f} net@0.25%={gross-0.0025:+.4f} net@0.5%={x["net"]:+.4f} '
          f'net@1%={gross-0.01:+.4f} path_days={len(path)} path_traded={int(traded[path, i].sum())} '
          f'path_sellable={int(sellable[path, i].sum())} path_dn_sealed={int(dnS[path, i].sum())} '
          f'path_lu_sealed={int(luS[path, i].sum())} path_rel_min={min(rel):+.4f} path_rel_max={max(rel):+.4f} '
          f'last_sellable={days[last_sell_idx[i]]} last_traded={days[last_tr_idx[i]]} '
          f'sellable_at_e={int(sellable[e, i])} traded_at_e={int(traded[e, i])} dn_at_e={int(dnS[e, i])} '
          f'mask_np_signal={int(mask_np[t-1, i])} mask_base_signal={int(mask_base[t-1, i])} '
          f'elig_base_entry={int(elig_base[t, i])} pool_np_entryday_n={len(cands_np.get(t, []))} '
          f'pool_base_entryday_n={len(cands_base.get(t, []))} '
          f'in_baseline_pool={int(i in set(int(j) for j in cands_base.get(t, [])))}', flush=True)
    for u in path:
        print(f'CA5587_PATH sym={syms[i]} date={days[u]} td_from_entry={u-t} close={float(Cf[u, i]):.4f} '
              f'rel_entry={float(Cf[u, i]/Cf[t, i]-1):+.4f} ret_day={float(R[u, i]):+.4f} '
              f'traded={int(traded[u, i])} sellable={int(sellable[u, i])} dn_sealed={int(dnS[u, i])} '
              f'lu_sealed={int(luS[u, i])} st={int(isST[u, i])}', flush=True)
print(f'CA5587_TOT n={len(ca5587)} symbols={len(set(x["i"] for x in ca5587))} '
      f'entry_dates={dict(sorted(Counter(days[x["t"]] for x in ca5587).items()))} '
      f'dist_hist={dict(sorted(Counter(dist_ls(x) for x in ca5587).items()))} '
      f'hold_hist={dict(sorted(Counter(x["hold"] for x in ca5587).items()))} '
      f'shortfall_hist={dict(sorted(Counter(10-x["hold"] for x in ca5587).items()))} '
      f'slotdays={sum(x["hold"] for x in ca5587)} price_min={min(x["p"] for x in ca5587):.4f} '
      f'price_max={max(x["p"] for x in ca5587):.4f} net_mean@0.5%={np.mean([x["net"] for x in ca5587]):+.4f} '
      f'net_min@0.5%={min(x["net"] for x in ca5587):+.4f} net_max@0.5%={max(x["net"] for x in ca5587):+.4f} '
      f'win@0.5%={np.mean([x["net"] > 0 for x in ca5587]):.2%} '
      f'share_of_pool={len(ca5587)}/{len(ev)} ({len(ca5587)/len(ev):.4%}) '
      f'share_of_ge3={len(ca5587)}/{len(ge3)} ({len(ca5587)/len(ge3):.4%}) '
      f'share_of_dist_lt10={len(ca5587)}/{sum(1 for x in ev if dist_ls(x) < 10)}', flush=True)

# truncation zone composition: every pool event whose scheduled exit t+10 falls beyond e,
# plus the t+10==e boundary cohort; by entry date / price seg / sellable-at-e / censored
for lab, cond in [('t_plus10_gt_e', lambda x: x['t'] + 10 > e),
                  ('t_plus10_eq_e', lambda x: x['t'] + 10 == e),
                  ('t_plus10_ge_e', lambda x: x['t'] + 10 >= e),
                  ('entry_last20td_t_ge_e_minus20', lambda x: x['t'] >= e - 20)]:
    pool = [x for x in ev if cond(x)]
    print(f'CA5587_ZONE {lab} n={len(pool)} symbols={len(set(x["i"] for x in pool))} '
          f'entry_dates={dict(sorted(Counter(days[x["t"]] for x in pool).items()))} '
          f'lt3_n={sum(1 for x in pool if x["p"] < 3)} ge3_n={sum(1 for x in pool if x["p"] >= 3)} '
          f'cen_n={sum(x["censored"] for x in pool)} counterA_n={sum(1 for x in pool if dist_ls(x) < 10 and not x["censored"])} '
          f'sellable_at_e_n={sum(1 for x in pool if sellable[e, x["i"]])} '
          f'unsellable_at_e_n={sum(1 for x in pool if not sellable[e, x["i"]])} '
          f'last_sellable_eq_e_n={sum(1 for x in pool if last_sell_idx[x["i"]] == e)} '
          f'hold_hist={dict(sorted(Counter(x["hold"] for x in pool).items()))} '
          f'dist_hist={dict(sorted(Counter(dist_ls(x) for x in pool).items()))}', flush=True)
    for x in sorted(pool, key=lambda x: (x['t'], syms[x['i']])):
        print(f'CA5587_ZONE_EVENT {lab} sym={syms[x["i"]]} entry={days[x["t"]]} price={x["p"]:.4f} '
              f'dist={dist_ls(x)} hold_td={x["hold"]} exit={days[x["ex"]]} censored={int(x["censored"])} '
              f'sellable_at_e={int(sellable[e, x["i"]])} last_sellable={days[last_sell_idx[x["i"]]]} '
              f'net@0.5%={x["net"]:+.4f}', flush=True)
# entry-day candidate counts over the final 15 trading days (why the zone is this thin: descriptive)
for u in range(e - 14, e):
    print(f'CA5587_ENDDAYS date={days[u]} td_to_e={e-u} pool_np_n={len(cands_np.get(u, []))} '
          f'pool_base_n={len(cands_base.get(u, []))} mask_np_signal_prev_n={int(mask_np[u-1].sum())} '
          f'mask_base_signal_prev_n={int(mask_base[u-1].sum())}', flush=True)

# baseline (>=3 frozen) pool: same truncation audit on its own event set
base_ev = []
for t, ii in cands_base.items():
    for i in ii:
        i = int(i); ex = exit62(t, i)
        base_ev.append(dict(t=t, i=i, ex=ex, p=float(Cf[t, i]),
                            net=float(P_coarse[ex, i] / P_coarse[t, i] - 1 - 0.005),
                            hold=int(ex - t),
                            censored=bool(ex == e and not (traded[e, i] and not dnS[e, i]))))
for lab, pool in [('baseline_pool', base_ev), ('noprice_pool', ev), ('lt3', lt3), ('ge3', ge3)]:
    ca = [x for x in pool if dist_ls(x) < 10 and not x['censored']]
    cb = [x for x in pool if dist_ls(x) >= 10 and x['censored']]
    zone = [x for x in pool if x['t'] + 10 > e]
    print(f'CA5587_POOL {lab} n={len(pool)} cen_n={sum(x["censored"] for x in pool)} '
          f'dist_lt10_n={sum(1 for x in pool if dist_ls(x) < 10)} counterA_n={len(ca)} counterB_n={len(cb)} '
          f'identity_match={len(pool)-len(ca)-len(cb)}/{len(pool)} '
          f'({(len(pool)-len(ca)-len(cb))/len(pool):.2%}) trunc_zone_n={len(zone)} '
          f'trunc_zone_syms={sorted(set(syms[x["i"]] for x in zone))} '
          f'counterA_syms={sorted(set(syms[x["i"]] for x in ca))}', flush=True)

# refined identity, three equivalent forms, every pool incl. baseline
def pred_refined(x):
    return bool(dist_ls(x) < 10 and not (x['t'] + 10 > e and sellable[e, x['i']]))
def pred_mechanical(x):
    # engine: exit = first sellable in [t+10, e], else forced e; censored iff exit==e and e unsellable
    if x['t'] + 10 > e:
        return bool(not sellable[e, x['i']])
    return bool(not sellable[x['t'] + 10:e + 1, x['i']].any())
for lab, pool in [('in22_lt3', in22), ('out22_lt3', out22), ('all_lt3', lt3), ('ge3', ge3),
                  ('all_noprice_pool', ev), ('baseline_pool', base_ev)]:
    bad1 = sum(1 for x in pool if bool(x['censored']) != pred_refined(x))
    bad2 = sum(1 for x in pool if bool(x['censored']) != pred_mechanical(x))
    bad3 = sum(1 for x in pool if pred_refined(x) != pred_mechanical(x))
    print(f'CA5587_REFINED {lab} n={len(pool)} mismatch_dist_form={bad1} mismatch_mechanical_form={bad2} '
          f'forms_disagree={bad3}', flush=True)
    assert bad1 == 0 and bad2 == 0 and bad3 == 0, lab
# dist<10 decomposition (the only place the raw identity can break)
d10 = [x for x in ev if dist_ls(x) < 10]
print(f'CA5587_DISTLT10 n={len(d10)} cen_n={sum(x["censored"] for x in d10)} '
      f'counterA_n={sum(1 for x in d10 if not x["censored"])} '
      f'lt3_cen={sum(1 for x in d10 if x["p"] < 3 and x["censored"])} '
      f'lt3_counterA={sum(1 for x in d10 if x["p"] < 3 and not x["censored"])} '
      f'ge3_cen={sum(1 for x in d10 if x["p"] >= 3 and x["censored"])} '
      f'ge3_counterA={sum(1 for x in d10 if x["p"] >= 3 and not x["censored"])} '
      f'trunc_sellable_n={sum(1 for x in d10 if x["t"] + 10 > e and sellable[e, x["i"]])} '
      f'trunc_unsellable_n={sum(1 for x in d10 if x["t"] + 10 > e and not sellable[e, x["i"]])}', flush=True)
assert len(d10) == 140 and sum(x['censored'] for x in d10) == 137

# actual basket load of the 3 events (30 seeds, both arms)
ca_keys = set((x['t'], x['i']) for x in ca5587)
for lab in ('noprice', 'baseline_ge3'):
    cnts = [sum(1 for en, i, fac, ex in tr if (en, i) in ca_keys) for tr in arm_res[lab]['all_tr']]
    slots = [sum(ex - en for en, i, fac, ex in tr if (en, i) in ca_keys) for tr in arm_res[lab]['all_tr']]
    print(f'CA5587_TAKEN {lab} pool_n={len(ca_keys)} taken_cnt_mean={np.mean(cnts):.2f} '
          f'taken_cnt_max={max(cnts)} seeds_with_ge1={sum(1 for v in cnts if v >= 1)}/30 '
          f'slotdays_mean={np.mean(slots):.1f}', flush=True)
for x in ca5587:
    cnts = [sum(1 for en, i, fac, ex in tr if (en, i) == (x['t'], x['i']))
            for tr in arm_res['noprice']['all_tr']]
    print(f'CA5587_TAKEN_EVENT sym={syms[x["i"]]} entry={days[x["t"]]} '
          f'taken_seeds_noprice={sum(cnts)}/30', flush=True)
print('CA5587_SUM counterA=3 all_ge3 all_2026-11 dist=9/2/2 hold=9/2/2 shortfall=1/8/8 '
      'refined_mismatch=0 all pools incl baseline formal_pass=0', flush=True)



# ---- 5592: t+10==e boundary event vs 3 truncation-zone events, per-event contrast ----
# 5587 key-number regression lock (boundary + truncation zone + last-20td cohort)
bd5592 = sorted([x for x in ev if x['t'] + 10 == e], key=lambda x: (x['t'], syms[x['i']]))
tz5592 = sorted([x for x in ev if x['t'] + 10 > e], key=lambda x: (x['t'], syms[x['i']]))
assert [(syms[x['i']], days[x['t']], round(x['p'], 4), dist_ls(x), x['hold'], round(x['net'], 4))
        for x in bd5592] == [('sh603057', '2026-11-16', 16.5, 10, 10, -0.0789)], bd5592
assert [(syms[x['i']], days[x['t']], round(x['p'], 4), dist_ls(x), x['hold'], round(x['net'], 4))
        for x in tz5592] == [('sh603813', '2026-11-17', 21.96, 9, 9, 0.0647),
                             ('sh600749', '2026-11-26', 10.02, 2, 2, 0.0509),
                             ('sz000850', '2026-11-26', 3.13, 2, 2, 0.0621)], tz5592
assert tz5592 == ca5587
last20_5592 = sorted([x for x in ev if x['t'] >= e - 20], key=lambda x: (x['t'], syms[x['i']]))
assert len(last20_5592) == 7 and len(set(x['i'] for x in last20_5592)) == 5
assert dict(sorted(Counter(dist_ls(x) for x in last20_5592).items())) == {2: 2, 9: 1, 10: 1, 12: 2, 20: 1}
assert sum(1 for x in last20_5592 if x['p'] < 3) == 2 and sum(1 for x in last20_5592 if x['p'] >= 3) == 5
assert sum(x['censored'] for x in last20_5592) == 0
assert all(sellable[e, x['i']] and last_sell_idx[x['i']] == e for x in last20_5592)
print('ASSERT 5587-repro boundary=1 sh603057 2026-11-16 16.5000 dist10 hold10 net@0.5%=-0.0789 '
      'trunc_zone=3 dist9/2/2 net+0.0647/+0.0509/+0.0621 last20_n=7 dist_hist={2:2,9:1,10:1,12:2,20:1} OK', flush=True)

# unified per-event contrast: boundary (t+10==e) first, then truncation zone (t+10>e)
four5592 = bd5592 + tz5592
for lab, x in [('boundary_t10eq_e', bd5592[0])] + [('trunc_t10gt_e', x) for x in tz5592]:
    i, t = x['i'], x['t']
    path = list(range(t, e + 1))
    rel = [float(Cf[u, i] / Cf[t, i] - 1) for u in path]
    gross = float(P_coarse[x['ex'], i] / P_coarse[t, i] - 1)
    dn_days = [days[u] for u in path if dnS[u, i]]
    lu_days = [days[u] for u in path if luS[u, i]]
    susp_days = [days[u] for u in path if not traded[u, i]]
    rel_min_u = path[int(np.argmin(rel))]; rel_max_u = path[int(np.argmax(rel))]
    taken = {}
    for arm in ('noprice', 'baseline_ge3'):
        cnts = [sum(1 for en, j, fac, ex in tr if (en, j) == (t, i)) for tr in arm_res[arm]['all_tr']]
        slots = [sum(ex - en for en, j, fac, ex in tr if (en, j) == (t, i)) for tr in arm_res[arm]['all_tr']]
        taken[arm] = (sum(cnts), float(np.mean(slots)))
    sym_ev = sorted([y for y in ev if y['i'] == i], key=lambda y: y['t'])
    sym_base = sorted([y for y in base_ev if y['i'] == i], key=lambda y: y['t'])
    print(f'BD5592_EVENT {lab} sym={syms[i]} signal={days[t-1]} entry={days[t]} entry_idx={t} e_idx={e} '
          f'entry_to_e_td={e-t} dist_last_sellable={dist_ls(x)} t_plus10_minus_e_td={t+10-e} '
          f'price_entry={x["p"]:.4f} seg={"ge3" if x["p"] >= 3 else "lt3"} price_exit={float(Cf[x["ex"], i]):.4f} '
          f'exit={days[x["ex"]]} exit_eq_e={int(x["ex"] == e)} hold_td={x["hold"]} '
          f'hold_shortfall_vs10_td={10-x["hold"]} censored={int(x["censored"])} defer={int(x["defer"])} '
          f'susp_deferwin={x["susp"]} dn_deferwin={x["dn"]} st_hold={int(x["st_hold"])} '
          f'st_entry={int(isST[t, i])} st_e={int(isST[e, i])} gross={gross:+.4f} '
          f'net@0.25%={gross-0.0025:+.4f} net@0.5%={x["net"]:+.4f} net@1%={gross-0.01:+.4f} '
          f'path_days={len(path)} path_traded={int(traded[path, i].sum())} '
          f'path_sellable={int(sellable[path, i].sum())} path_dn_sealed={int(dnS[path, i].sum())} '
          f'dn_days={dn_days} path_lu_sealed={int(luS[path, i].sum())} lu_days={lu_days} '
          f'path_susp={len(susp_days)} susp_days={susp_days} '
          f'path_rel_min={min(rel):+.4f}@{days[rel_min_u]} path_rel_max={max(rel):+.4f}@{days[rel_max_u]} '
          f'last_sellable={days[last_sell_idx[i]]} last_traded={days[last_tr_idx[i]]} '
          f'sellable_at_e={int(sellable[e, i])} traded_at_e={int(traded[e, i])} dn_at_e={int(dnS[e, i])} '
          f'lu_at_e={int(luS[e, i])} ret_at_e={float(R[e, i]):+.4f} '
          f'mask_np_signal={int(mask_np[t-1, i])} mask_base_signal={int(mask_base[t-1, i])} '
          f'elig_base_entry={int(elig_base[t, i])} pool_np_entryday_n={len(cands_np.get(t, []))} '
          f'pool_base_entryday_n={len(cands_base.get(t, []))} '
          f'in_baseline_pool={int(i in set(int(j) for j in cands_base.get(t, [])))} '
          f'taken_seeds_noprice={taken["noprice"][0]}/30 slotdays_mean_noprice={taken["noprice"][1]:.1f} '
          f'taken_seeds_baseline={taken["baseline_ge3"][0]}/30 slotdays_mean_baseline={taken["baseline_ge3"][1]:.1f} '
          f'sym_events_noprice_pool={len(sym_ev)} sym_events_baseline_pool={len(sym_base)} '
          f'sym_entry_dates={[days[y["t"]] for y in sym_ev]}', flush=True)
    for u in path:
        print(f'BD5592_PATH {lab} sym={syms[i]} date={days[u]} td_from_entry={u-t} close={float(Cf[u, i]):.4f} '
              f'rel_entry={float(Cf[u, i]/Cf[t, i]-1):+.4f} ret_day={float(R[u, i]):+.4f} '
              f'traded={int(traded[u, i])} sellable={int(sellable[u, i])} dn_sealed={int(dnS[u, i])} '
              f'lu_sealed={int(luS[u, i])} st={int(isST[u, i])}', flush=True)
# entry spacing + aggregate contrast boundary vs truncation zone
b0 = bd5592[0]
print(f'BD5592_CONTRAST boundary_entry={days[b0["t"]]} trunc_entry_gaps_td={[x["t"]-b0["t"] for x in tz5592]} '
      f'boundary_hold={b0["hold"]} trunc_hold_hist={dict(sorted(Counter(x["hold"] for x in tz5592).items()))} '
      f'boundary_shortfall={10-b0["hold"]} trunc_shortfall_hist={dict(sorted(Counter(10-x["hold"] for x in tz5592).items()))} '
      f'boundary_slotdays={b0["hold"]} trunc_slotdays={sum(x["hold"] for x in tz5592)} '
      f'boundary_net@0.5%={b0["net"]:+.4f} trunc_net_mean@0.5%={np.mean([x["net"] for x in tz5592]):+.4f} '
      f'trunc_net_min@0.5%={min(x["net"] for x in tz5592):+.4f} trunc_net_max@0.5%={max(x["net"] for x in tz5592):+.4f} '
      f'all4_ge3={int(all(x["p"] >= 3 for x in four5592))} '
      f'all4_in_baseline={int(all(x["i"] in set(int(j) for j in cands_base.get(x["t"], [])) for x in four5592))} '
      f'all4_sellable_at_e={int(all(sellable[e, x["i"]] for x in four5592))} '
      f'all4_exit_eq_e={int(all(x["ex"] == e for x in four5592))} '
      f'all4_censored_n={sum(x["censored"] for x in four5592)} '
      f'all4_last_sellable_eq_e={int(all(last_sell_idx[x["i"]] == e for x in four5592))}', flush=True)

# boundary-zone full-pool composition: t+10==e / t+10>e / t+10>=e in every pool
for lab, pool in [('noprice_pool', ev), ('baseline_pool', base_ev), ('lt3', lt3), ('ge3', ge3)]:
    for zlab, cond in [('t10_eq_e', lambda x: x['t'] + 10 == e),
                       ('t10_gt_e', lambda x: x['t'] + 10 > e),
                       ('t10_ge_e', lambda x: x['t'] + 10 >= e)]:
        zp = [x for x in pool if cond(x)]
        print(f'BD5592_ZONE {lab} {zlab} n={len(zp)} symbols={len(set(x["i"] for x in zp))} '
              f'syms={sorted(set(syms[x["i"]] for x in zp))} '
              f'entry_dates={dict(sorted(Counter(days[x["t"]] for x in zp).items()))} '
              f'lt3_n={sum(1 for x in zp if x["p"] < 3)} ge3_n={sum(1 for x in zp if x["p"] >= 3)} '
              f'cen_n={sum(x["censored"] for x in zp)} '
              f'dist_hist={dict(sorted(Counter(dist_ls(x) for x in zp).items()))} '
              f'hold_hist={dict(sorted(Counter(x["hold"] for x in zp).items()))} '
              f'sellable_at_e_n={sum(1 for x in zp if sellable[e, x["i"]])} '
              f'unsellable_at_e_n={sum(1 for x in zp if not sellable[e, x["i"]])} '
              f'exit_eq_e_n={sum(1 for x in zp if x["ex"] == e)}', flush=True)
assert len([x for x in base_ev if x['t'] + 10 == e]) == 1
assert len([x for x in lt3 if x['t'] + 10 >= e]) == 0
assert len([x for x in ge3 if x['t'] + 10 == e]) == 1 and len([x for x in ge3 if x['t'] + 10 > e]) == 3

# dist==10 full-pool composition (the knife-edge cohort the boundary event sits in)
for lab, pool in [('noprice_pool', ev), ('baseline_pool', base_ev), ('lt3', lt3), ('ge3', ge3)]:
    dp = [x for x in pool if dist_ls(x) == 10]
    print(f'BD5592_DIST10 {lab} n={len(dp)} symbols={len(set(x["i"] for x in dp))} '
          f'cen_n={sum(x["censored"] for x in dp)} lt3_n={sum(1 for x in dp if x["p"] < 3)} '
          f'ge3_n={sum(1 for x in dp if x["p"] >= 3)} '
          f'entry_year_hist={dict(sorted(Counter(int(days[x["t"]][:4]) for x in dp).items()))} '
          f't10_lt_e_n={sum(1 for x in dp if x["t"] + 10 < e)} '
          f't10_eq_e_n={sum(1 for x in dp if x["t"] + 10 == e)} '
          f't10_gt_e_n={sum(1 for x in dp if x["t"] + 10 > e)} '
          f'hold_hist={dict(sorted(Counter(x["hold"] for x in dp).items()))} '
          f'defer_n={sum(1 for x in dp if x.get("defer", x["ex"] > x["t"] + 10))} '
          f'exit_eq_e_n={sum(1 for x in dp if x["ex"] == e)} '
          f'last_sellable_eq_e_n={sum(1 for x in dp if last_sell_idx[x["i"]] == e)} '
          f'last_sellable_eq_t10_n={sum(1 for x in dp if last_sell_idx[x["i"]] == x["t"] + 10)} '
          f'sellable_at_e_n={sum(1 for x in dp if sellable[e, x["i"]])} '
          f'net_mean@0.5%={np.mean([x["net"] for x in dp]) if dp else float("nan"):+.4f} '
          f'net_med@0.5%={np.median([x["net"] for x in dp]) if dp else float("nan"):+.4f} '
          f'win@0.5%={np.mean([x["net"] > 0 for x in dp]) if dp else float("nan"):.2%}', flush=True)
d10all = [x for x in ev if dist_ls(x) == 10]
# structural checks: dist==10 => never censored (counterB=0); t+10>e impossible (last_sell<=e);
# last_sellable==e within dist==10 forces t==e-10, i.e. exactly the boundary cohort
assert sum(x['censored'] for x in d10all) == 0
assert sum(1 for x in d10all if x['t'] + 10 > e) == 0
assert [syms[x['i']] for x in d10all if last_sell_idx[x['i']] == e] == ['sh603057']
assert all(x['hold'] >= 10 for x in d10all)
print(f'BD5592_DIST10_STRUCT n={len(d10all)} cen_n=0 t10_gt_e_n=0 last_sellable_eq_e_syms=[sh603057] '
      f'hold_min={min(x["hold"] for x in d10all)} hold_max={max(x["hold"] for x in d10all)} OK', flush=True)
# dist==10 events whose exit lands on e (boundary + deferred-into-e), each one
for x in sorted([x for x in d10all if x['ex'] == e], key=lambda x: (x['t'], syms[x['i']])):
    print(f'BD5592_DIST10_EXIT_E sym={syms[x["i"]]} entry={days[x["t"]]} price={x["p"]:.4f} '
          f'seg={"ge3" if x["p"] >= 3 else "lt3"} t10_minus_e_td={x["t"]+10-e} hold_td={x["hold"]} '
          f'defer={int(x["defer"])} censored={int(x["censored"])} sellable_at_e={int(sellable[e, x["i"]])} '
          f'last_sellable={days[last_sell_idx[x["i"]]]} net@0.5%={x["net"]:+.4f}', flush=True)

# last-20td cohort reproduction, per event (entry t>=e-20)
for x in last20_5592:
    print(f'BD5592_LAST20 sym={syms[x["i"]]} entry={days[x["t"]]} price={x["p"]:.4f} '
          f'seg={"ge3" if x["p"] >= 3 else "lt3"} dist={dist_ls(x)} t10_minus_e_td={x["t"]+10-e} '
          f'hold_td={x["hold"]} exit={days[x["ex"]]} censored={int(x["censored"])} '
          f'sellable_at_e={int(sellable[e, x["i"]])} last_sellable={days[last_sell_idx[x["i"]]]} '
          f'in_baseline_pool={int(x["i"] in set(int(j) for j in cands_base.get(x["t"], [])))} '
          f'net@0.5%={x["net"]:+.4f}', flush=True)
print(f'BD5592_LAST20_TOT n={len(last20_5592)} symbols={len(set(x["i"] for x in last20_5592))} '
      f'dist_hist={dict(sorted(Counter(dist_ls(x) for x in last20_5592).items()))} '
      f'lt3_n={sum(1 for x in last20_5592 if x["p"] < 3)} ge3_n={sum(1 for x in last20_5592 if x["p"] >= 3)} '
      f'cen_n={sum(x["censored"] for x in last20_5592)} '
      f'boundary_n={sum(1 for x in last20_5592 if x["t"] + 10 == e)} '
      f'trunc_n={sum(1 for x in last20_5592 if x["t"] + 10 > e)} '
      f'pre_boundary_n={sum(1 for x in last20_5592 if x["t"] + 10 < e)}', flush=True)
print('BD5592_SUM boundary=1 sh603057 dist10 hold10 shortfall0 net@0.5%=-0.0789 vs trunc=3 dist9/2/2 '
      'hold9/2/2 shortfall1/8/8 net_mean@0.5%=+0.0592 all4_ge3 all4_baseline all4_sellable_at_e formal_pass=0', flush=True)


print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5592')
