#!/usr/bin/env python3
"""5363 62保留段供给枯竭构成审计(续5358):1182候选日中286日保留为0的年份/月份/候选数/
爆发日关系/被剔候选假设收益构成.只审计不立过滤,formal_pass=0,不改冻结,不做五线/奇偶分半判定,不报过线.
口径注意:候选=非爆发日冻结候选(爆发日42/1430沿冻结计数),故爆发日按构造不在候选日集合内、
与保留为0日重叠恒为0;另报与爆发日的相邻/距离关系作非构造性对照.
口径复用5355/5280:流通市值反推=bs_aligned_v2.amt(元)/(turn_aligned_v2.turn(%)/100),
逐日PIT非当前快照,无独立股本源交叉核对,精确值未核实;市值/截面排名取入场前一交易日(en-1,
缺失向前<=5日),当日主板截面百分位排名<=0.20为被剔段,>0.20为保留段.
候选=冻结入场候选(非爆发日,mask[t-1]&traded[t]&~luS[t]&elig[t],爆发日计数沿冻结不重算).
候选假设收益r10=P[exit]/P[t]-1,exit=首个>=t+10且traded&~dnS之日(同冻结成交离场规则,上限2026-11-30,
截尾计数单列);等权逐候选统计,重叠持有、无8槽/资金约束,不是组合终值.净收益=r-成本(加性).
对照三层:(1)候选层被剔vs保留;(2)冻结30种子池化成交被剔vs保留(含终值贡献delta);
(3)事前剔除重跑成交(替补进槽)vs冻结.年份按入场日年份."""
import contextlib, datetime as dt, io
import numpy as np
from collections import defaultdict

W = '/home/hatch/workspace/18w-work'
d = np.load(f'{W}/data/cache_full5_v2.npz', allow_pickle=True)
bs = np.load(f'{W}/bs_aligned_v2.npz', allow_pickle=True)
tn = np.load(f'{W}/turn_aligned_v2.npz', allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert list(bs['days']) == days and list(tn['days']) == days
assert list(bs['syms']) == syms and list(tn['syms']) == syms
C = d['C'].astype(float); amt = bs['amt'].astype(float); turn = tn['turn'].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
with np.errstate(divide='ignore', invalid='ignore'):
    CAP = np.where(np.isfinite(amt) & (amt > 0) & np.isfinite(turn) & (turn > 0), amt / (turn / 100.0), np.nan)
s_w = days.index('2021-01-04'); e_w = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window {days[s_w]}..{days[e_w]}")
print(f"FUNNEL cap_panel: mainboard_syms={int(main.sum())}/{N} cap_finite_frac_window={np.isfinite(CAP[s_w:e_w+1]).mean():.4f}")
RANK = np.full((T, N), np.nan)
for t in range(T):
    idx = np.where(main & np.isfinite(CAP[t]))[0]
    if len(idx) < 300:
        continue
    o = np.argsort(np.argsort(CAP[t, idx]))
    RANK[t, idx] = (o + 0.5) / len(idx)

def cap_at(en, i):
    for lag in range(1, 6):
        t = en - lag
        if t >= 0 and np.isfinite(CAP[t, i]):
            return float(CAP[t, i]), float(RANK[t, i]), lag
    return np.nan, np.nan, None

def tstat(x):
    x = np.asarray(x, float)
    if len(x) < 2 or x.std(ddof=1) == 0:
        return float('nan')
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))

# ---- 62 frozen engine (5200), stdout captured, replica asserted ----
src = open('/home/hatch/workspace/5200_task/run.py').read()
g62 = {}
with contextlib.redirect_stdout(io.StringIO()):
    exec(src[:src.index('# --- stratification')], g62)
o = g62['o']
assert abs(float(np.median(o['fin'][:, 1])) - 2.7307) < 5e-4
mask, traded, luS, dnS, elig, P, mret = g62['mask'], g62['traded'], g62['luS'], g62['dnS'], g62['elig'], g62['P'], g62['mret']
COSTS = [0.0025, 0.005, 0.01]
print(f"REPLICA 5200 engine frozen med@0.5%={np.median(o['fin'][:,1]):.4f} (target 2.7307)")

def sim62(start='2021-01-04', end='2026-11-30', excl_small=False, collect=False):
    s = days.index(next(x for x in days if x >= start)); e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None] * T; burst = 0; sigdays = 0; cand_frozen = 0; cand_kept = 0; cand_nanrank = 0
    cand_recs = []
    for t in range(s, e):
        sigdays += 1
        if int(mask[t-1].sum()) > 20:
            burst += 1; continue
        idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        cand_frozen += len(idx)
        if collect:
            for i in idx:
                cand_recs.append((t, int(i)))
        if excl_small and len(idx):
            keep = []
            for i in idx:
                _, rk, lag = cap_at(t, int(i))
                if lag is None or not np.isfinite(rk):
                    cand_nanrank += 1; continue
                if rk > 0.20:
                    keep.append(i)
            idx = np.array(keep, dtype=int)
        cand_kept += len(idx)
        if len(idx):
            cands[t] = idx
    fin = np.zeros((30, 3)); mdd = np.zeros((30, 3)); ntr = np.zeros(30); curves = []; trades = []
    for k in range(30):
        rng = np.random.default_rng(k); cap = np.full((8, 3), 1/8); hold = [-1]*8; ent = [0]*8; exd = [0]*8
        eq = np.zeros((e-s+1, 3)); ntl = 0
        for t in range(s, e+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i] / P[ent[j], i] - 1
                    if collect:
                        trades.append(dict(seed=k, en=int(ent[j]), ex=int(t), i=int(i), r=float(r),
                                           delta=float(cap[j, 1] * (r - 0.005))))
                    cap[j] *= (1 + r - np.array(COSTS)); hold[j] = -1; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0); cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t + 10
            v = cap.copy()
            for j in range(8):
                if hold[j] >= 0:
                    v[j] = cap[j] * P[t, hold[j]] / P[ent[j], hold[j]]
            eq[t-s] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk - 1).min(0); ntr[k] = ntl
        curves.append(eq)
    return dict(fin=fin, mdd=mdd, ntr=ntr, burst=burst, sigdays=sigdays, s=s, e=e, trades=trades,
                curves=np.array(curves), cand_frozen=cand_frozen, cand_kept=cand_kept,
                cand_nanrank=cand_nanrank, cand_recs=cand_recs)

def show62(tag, oo):
    print(f"[{tag}] burst_days_frozen_count={oo['burst']}/{oo['sigdays']} cand_frozen={oo['cand_frozen']} "
          f"cand_kept={oo['cand_kept']} cand_nanrank_excluded={oo['cand_nanrank']} trades_med={np.median(oo['ntr']):.0f}")
    for ci, c in enumerate(COSTS):
        f = oo['fin'][:, ci]
        print(f"  cost{c*100:.2f}% med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
              f"mdd_med={np.median(oo['mdd'][:,ci]):.4f} seeds_lt1={int((f<1).sum())}/30")

def weekly_excess62(oo):
    cur = np.median(oo['curves'][:, :, 1], axis=0); dd = days[oo['s']:oo['e']+1]
    lr = np.diff(np.log(cur)); br = mret[oo['s']+1:oo['e']+1]; wk = {}
    for i, x in enumerate(dd[1:]):
        key = dt.date.fromisoformat(x).isocalendar()[:2]; wk.setdefault(key, [0.0, 0.0])
        wk[key][0] += lr[i]; wk[key][1] += br[i]
    ex = np.array([wk[k][0] - wk[k][1] for k in sorted(wk)])
    print(f"  WEEKLY@0.5% n={len(ex)} excess_mean={ex.mean():+.6f} t={tstat(ex):+.4f} (median curve vs mainboard EQW proxy)")

base = sim62(collect=True)
assert np.allclose(base['fin'], o['fin'], atol=1e-9), '62 frozen replica mismatch'
assert base['cand_frozen'] == 6258, base['cand_frozen']
filt = sim62(excl_small=True, collect=True)
assert filt['cand_frozen'] == 6258 and filt['cand_kept'] == 2076, (filt['cand_frozen'], filt['cand_kept'])
assert abs(float(np.median(filt['fin'][:, 1])) - 1.7775) < 5e-4
print('[assert] cand 6258->2076 and terminals frozen 2.7307 / excl20 1.7775 @0.5% match 5355')
show62('62 frozen', base); weekly_excess62(base)
show62('62 excl-small20 ex-ante', filt); weekly_excess62(filt)

# ---- annotate candidates ----
def exit_day(t, i):
    for x in range(t + 10, e_w + 1):
        if traded[x, i] and not dnS[x, i]:
            return x, False
    return e_w, True

cands = []; lagc = defaultdict(int); n_trunc = 0
for t, i in base['cand_recs']:
    cap, rk, lag = cap_at(t, i); lagc[lag] += 1
    assert lag is not None and np.isfinite(rk)
    ex, trunc = exit_day(t, i); n_trunc += int(trunc)
    cands.append(dict(en=t, i=i, yr=int(days[t][:4]), cap=cap, rank=rk,
                      r=float(P[ex, i] / P[t, i] - 1), ex=ex, trunc=trunc))
print(f"FUNNEL candidates={len(cands)} cap_lag_counts={dict(sorted((str(k), v) for k, v in lagc.items()))} "
      f"unclassified=0 r10_truncated_at_window_end={n_trunc} entry_days={len({x['en'] for x in cands})} "
      f"uniq_stocks={len({x['i'] for x in cands})}")

def stats(tag, recs, denom_n=None, denom_sum=None):
    if not recs:
        print(f"  {tag} n=0"); return None
    g = np.array([x['r'] for x in recs]); net = g - 0.005
    wk = defaultdict(list)
    for x in recs:
        wk[dt.date.fromisoformat(days[x['en']]).isocalendar()[:2]].append(x['r'] - 0.005)
    wser = np.array([np.mean(wk[k]) for k in sorted(wk)])
    share = f" share_n={len(recs)/denom_n:.4f}" if denom_n else ""
    sshare = f" share_sumnet={net.sum()/denom_sum:+.4f}" if denom_sum else ""
    print(f"  {tag} n={len(recs)}{share} uniq_stocks={len({x['i'] for x in recs})} entry_days={len({x['en'] for x in recs})} "
          f"cap_med_yi={np.median([x['cap'] for x in recs])/1e8:.2f} rank_med={np.median([x['rank'] for x in recs]):.4f} "
          f"net_mean@0.25/0.5/1%={g.mean()-0.0025:+.6f}/{g.mean()-0.005:+.6f}/{g.mean()-0.01:+.6f} "
          f"net_med@0.5%={np.median(net):+.6f} win@0.5%={(net>0).mean():.4f} "
          f"net_p10/p90@0.5%={np.percentile(net,10):+.4f}/{np.percentile(net,90):+.4f} "
          f"sum_net@0.5%={net.sum():+.4f}{sshare} weekly_t@0.5%={tstat(wser):+.4f} n_weeks={len(wser)}")
    return net

excl = [x for x in cands if x['rank'] <= 0.20]; kept = [x for x in cands if x['rank'] > 0.20]
print(f"[CANDIDATES total] frozen={len(cands)} excl20={len(excl)} kept80={len(kept)}")
tot_sum = sum(x['r'] - 0.005 for x in cands)
stats('full  ', cands); stats('excl20', excl, len(cands), tot_sum); stats('kept80', kept, len(cands), tot_sum)

# rank bins (audit only)
print('[CANDIDATES by cap-rank bin]')
for lo, hi in [(0, 0.10), (0.10, 0.20), (0.20, 1/3), (1/3, 0.50), (0.50, 1.01)]:
    sel = [x for x in cands if lo < x['rank'] <= hi] if lo > 0 else [x for x in cands if x['rank'] <= hi]
    stats(f'rank({lo:.2f},{hi:.2f}]', sel, len(cands), tot_sum)

# by year + segment: candidate composition
def by_period(tag, years):
    sel = [x for x in cands if x['yr'] in years]
    se = [x for x in sel if x['rank'] <= 0.20]; sk = [x for x in sel if x['rank'] > 0.20]
    # burst days in period (frozen count, entry-day year)
    burst_y = sum(1 for t in range(s_w, e_w) if int(days[t][:4]) in years and int(mask[t-1].sum()) > 20)
    sig_y = sum(1 for t in range(s_w, e_w) if int(days[t][:4]) in years)
    byday = defaultdict(lambda: [0, 0])
    for x in sel:
        byday[x['en']][0] += 1; byday[x['en']][1] += int(x['rank'] > 0.20)
    days_kept0 = sum(1 for v in byday.values() if v[1] == 0)
    days_kept_lt8 = sum(1 for v in byday.values() if v[1] < 8)
    print(f"[{tag}] burst_days={burst_y}/{sig_y} cand {len(sel)}->{len(sk)} excl={len(se)} "
          f"cand_days={len(byday)} days_kept0={days_kept0} days_kept_lt8={days_kept_lt8} "
          f"cand_per_day_med frozen={np.median([v[0] for v in byday.values()]):.1f} kept={np.median([v[1] for v in byday.values()]):.1f}")
    ssum = sum(x['r'] - 0.005 for x in sel)
    stats('full  ', sel); stats('excl20', se, len(sel), ssum); stats('kept80', sk, len(sel), ssum)

for y in range(2021, 2027):
    by_period(f'CANDIDATES YEAR {y}', {y})
by_period('CANDIDATES SEG 2021-23', {2021, 2022, 2023})
by_period('CANDIDATES SEG 2024-26', {2024, 2025, 2026})

# ---- 5363 audit: zero-kept days composition ----
from collections import Counter
byday = defaultdict(list)
for x in cands:
    byday[x['en']].append(x)
cand_days = sorted(byday)
zero_days = [t for t in cand_days if all(x['rank'] <= 0.20 for x in byday[t])]
pos_days = [t for t in cand_days if any(x['rank'] > 0.20 for x in byday[t])]
burst_days = [t for t in range(s_w, e_w) if int(mask[t-1].sum()) > 20]
sig_days = list(range(s_w, e_w))
assert len(cands) == 6258 and len(kept) == 2076 and len(cand_days) == 1182, (len(cands), len(kept), len(cand_days))
assert len(zero_days) == 286 and len(pos_days) == 896, (len(zero_days), len(pos_days))
assert len(burst_days) == 42 and len(sig_days) == 1430, (len(burst_days), len(sig_days))
print(f"[5363 FUNNEL] sig_days={len(sig_days)} burst_days={len(burst_days)} nonburst_sig_days={len(sig_days)-len(burst_days)} "
      f"cand_days={len(cand_days)} nonburst_no_cand_days={len(sig_days)-len(burst_days)-len(cand_days)} "
      f"zero_kept_days={len(zero_days)}({len(zero_days)/len(cand_days):.4f} of cand_days) pos_kept_days={len(pos_days)}")
print(f"[5363 BURST-REL] burst_in_cand_days={len(set(burst_days)&set(cand_days))}/{len(burst_days)} "
      f"burst_overlap_zero={len(set(burst_days)&set(zero_days))}/{len(zero_days)} (both 0 by construction: cands are non-burst only)")
def dist_to_burst(t):
    return min(abs(t-b) for b in burst_days)
for tag, ds in [('zero', zero_days), ('pos', pos_days)]:
    dd = np.array([dist_to_burst(t) for t in ds])
    print(f"[5363 BURST-DIST {tag}] n_days={len(ds)} dist_med={np.median(dd):.1f} dist_mean={dd.mean():.2f} "
          f"within1={int((dd<=1).sum())}({(dd<=1).mean():.4f}) within5={int((dd<=5).sum())}({(dd<=5).mean():.4f})")
for tag, ds in [('zero', zero_days), ('pos', pos_days), ('burst', burst_days), ('cand_all', cand_days)]:
    mc = np.array([int(mask[t-1].sum()) for t in ds], float)
    print(f"[5363 MASKCNT {tag}] n_days={len(ds)} mask_prev_mean={mc.mean():.2f} med={np.median(mc):.1f} "
          f"p90={np.percentile(mc,90):.1f} max={mc.max():.0f}")
# consecutive zero runs (adjacent trading-day index t)
runs = []; cur = 1
for a, b in zip(zero_days, zero_days[1:]):
    if b == a + 1:
        cur += 1
    else:
        runs.append(cur); cur = 1
runs.append(cur)
print(f"[5363 ZERO-RUNS] n_runs={len(runs)} run_len_dist={dict(sorted(Counter(runs).items()))} max_run={max(runs)} "
      f"singleton_runs={sum(1 for r in runs if r==1)}")
# candidate-count distribution per day
for tag, ds in [('zero', zero_days), ('pos', pos_days), ('cand_all', cand_days)]:
    cc = np.array([len(byday[t]) for t in ds], float)
    kk = np.array([sum(1 for x in byday[t] if x['rank'] > 0.20) for t in ds], float)
    print(f"[5363 CANDPERDAY {tag}] n_days={len(ds)} cand_total={int(cc.sum())} cand/day mean={cc.mean():.4f} med={np.median(cc):.1f} "
          f"p90={np.percentile(cc,90):.1f} max={cc.max():.0f} kept/day mean={kk.mean():.4f} med={np.median(kk):.1f} max={kk.max():.0f} "
          f"cand_count_dist={dict(sorted(Counter(int(v) for v in cc).items()))}")
    if tag == 'pos':
        print(f"[5363 KEPTPERDAY pos] kept_count_dist={dict(sorted(Counter(int(v) for v in kk).items()))} "
              f"excl_share_per_day_med={np.median(1-kk/cc):.4f} excl_share_per_day_mean={np.mean(1-kk/cc):.4f}")
# yearly
for y in range(2021, 2027):
    sig_y = [t for t in sig_days if int(days[t][:4]) == y]
    bur_y = [t for t in burst_days if int(days[t][:4]) == y]
    cd_y = [t for t in cand_days if int(days[t][:4]) == y]
    z_y = [t for t in zero_days if int(days[t][:4]) == y]
    p_y = [t for t in pos_days if int(days[t][:4]) == y]
    cz = sum(len(byday[t]) for t in z_y); ca = sum(len(byday[t]) for t in cd_y)
    print(f"[5363 YEAR {y}] sig={len(sig_y)} burst={len(bur_y)} cand_days={len(cd_y)} zero={len(z_y)}"
          f"({len(z_y)/len(cd_y):.4f} of cand_days,{len(z_y)/len(zero_days):.4f} of all zero) pos={len(p_y)} "
          f"cand_on_zero={cz}({cz/ca:.4f} of year cand) cand_year={ca} "
          f"cand/day zero_mean={np.mean([len(byday[t]) for t in z_y]):.4f} pos_mean={np.mean([len(byday[t]) for t in p_y]):.4f}")
for tag, yrs in [('2021-23', {2021,2022,2023}), ('2024-26', {2024,2025,2026})]:
    cd = [t for t in cand_days if int(days[t][:4]) in yrs]; z = [t for t in zero_days if int(days[t][:4]) in yrs]
    bur = [t for t in burst_days if int(days[t][:4]) in yrs]
    print(f"[5363 SEG {tag}] burst={len(bur)} cand_days={len(cd)} zero={len(z)}({len(z)/len(cd):.4f}) "
          f"cand_on_zero={sum(len(byday[t]) for t in z)} cand_seg={sum(len(byday[t]) for t in cd)}")
# monthly YYYY-MM and calendar month
mon = defaultdict(lambda: [0, 0, 0])  # cand_days, zero, cand_on_zero
cal = defaultdict(lambda: [0, 0])
for t in cand_days:
    ym = days[t][:7]; mon[ym][0] += 1; cal[int(days[t][5:7])][0] += 1
for t in zero_days:
    ym = days[t][:7]; mon[ym][1] += 1; mon[ym][2] += len(byday[t]); cal[int(days[t][5:7])][1] += 1
for ym in sorted(mon):
    a, z, cz = mon[ym]
    print(f"[5363 MONTH {ym}] cand_days={a} zero={z} zero_share={z/a:.4f} cand_on_zero={cz}")
for m in range(1, 13):
    a, z = cal[m]
    print(f"[5363 CALMONTH {m:02d}] cand_days={a} zero={z} zero_share={z/a:.4f}")
top_cnt = sorted(mon.items(), key=lambda kv: -kv[1][1])[:8]
top_share = sorted([(k, v) for k, v in mon.items() if v[0] >= 10], key=lambda kv: -kv[1][1]/kv[1][0])[:8]
print(f"[5363 MONTH-TOP count] {[(k, v[1], v[0]) for k, v in top_cnt]}")
print(f"[5363 MONTH-TOP share(cand_days>=10)] {[(k, v[1], v[0], round(v[1]/v[0],4)) for k, v in top_share]}")
print(f"[5363 MONTH-SUMMARY] n_months_with_cand={len(mon)} months_zero0={sum(1 for v in mon.values() if v[1]==0)} "
      f"months_zero_share_ge0.5={sum(1 for v in mon.values() if v[1]/v[0]>=0.5)} "
      f"zero_per_month_mean={np.mean([v[1] for v in mon.values()]):.4f} med={np.median([v[1] for v in mon.values()]):.1f} "
      f"max={max(v[1] for v in mon.values())}")
# hypothetical-return composition: zero-day (all excl) vs pos-day excl/kept/all
zero_c = [x for t in zero_days for x in byday[t]]
pos_c = [x for t in pos_days for x in byday[t]]
pos_excl = [x for x in pos_c if x['rank'] <= 0.20]; pos_kept = [x for x in pos_c if x['rank'] > 0.20]
assert len(zero_c) + len(pos_c) == 6258 and len(pos_kept) == 2076 and len(zero_c) + len(pos_excl) == 4182
print(f"[5363 RETURN-GROUPS] zero_cand={len(zero_c)} pos_cand={len(pos_c)} pos_excl={len(pos_excl)} pos_kept={len(pos_kept)}")
stats('zero_all_excl', zero_c, len(cands), tot_sum)
stats('pos_excl     ', pos_excl, len(cands), tot_sum)
stats('pos_kept     ', pos_kept, len(cands), tot_sum)
stats('pos_all      ', pos_c, len(cands), tot_sum)
# day-equal-weighted (per-day mean net@0.5%, then across days)
def day_equal(tag, ds, filt=None):
    vals = []
    for t in ds:
        sel = [x for x in byday[t] if filt is None or filt(x)]
        if sel:
            vals.append(np.mean([x['r'] - 0.005 for x in sel]))
    v = np.array(vals)
    print(f"[5363 DAYEQUAL {tag}] n_days={len(v)} daymean_net_mean={v.mean():+.6f} med={np.median(v):+.6f} "
          f"win_days={(v>0).mean():.4f} t_across_days={tstat(v):+.4f} p10/p90={np.percentile(v,10):+.4f}/{np.percentile(v,90):+.4f}")
day_equal('zero_all', zero_days)
day_equal('pos_excl', pos_days, lambda x: x['rank'] <= 0.20)
day_equal('pos_kept', pos_days, lambda x: x['rank'] > 0.20)
day_equal('pos_all', pos_days)
day_equal('cand_all', cand_days)
# rank-bin composition zero vs pos_excl (both <=0.20 by construction for zero)
for tag, sel in [('zero', zero_c), ('pos_excl', pos_excl)]:
    bins = []
    for lo, hi in [(0, 0.05), (0.05, 0.10), (0.10, 0.15), (0.15, 0.20)]:
        s = [x for x in sel if lo < x['rank'] <= hi] if lo > 0 else [x for x in sel if x['rank'] <= hi]
        bins.append(f"({lo:.2f},{hi:.2f}] n={len(s)}({len(s)/len(sel):.4f}) net_mean@0.5%={np.mean([x['r'] for x in s])-0.005:+.6f}")
    print(f"[5363 RANKBINS {tag}] " + " | ".join(bins))
zc = np.array([len(byday[t]) for t in zero_days], float)
print(f"[5363 DERIVED] zero_days_cand_le2={int((zc<=2).sum())}({(zc<=2).mean():.4f}) le5={int((zc<=5).sum())}({(zc<=5).mean():.4f}) "
      f"ge6={int((zc>=6).sum())}({(zc>=6).mean():.4f}) pos_days_kept1={sum(1 for t in pos_days if sum(1 for x in byday[t] if x['rank']>0.20)==1)}"
      f"({sum(1 for t in pos_days if sum(1 for x in byday[t] if x['rank']>0.20)==1)/len(pos_days):.4f} of pos) "
      f"pos_days_no_excl={sum(1 for t in pos_days if all(x['rank']>0.20 for x in byday[t]))} "
      f"top2_months_zero={top_cnt[0][1][1]+top_cnt[1][1][1]}({(top_cnt[0][1][1]+top_cnt[1][1][1])/len(zero_days):.4f} of zero) "
      f"zero_net_mean_ratio_vs_pos_excl={(np.mean([x['r'] for x in zero_c])-0.005)/(np.mean([x['r'] for x in pos_excl])-0.005):.4f} "
      f"zero_minus_pos_excl_net_mean={np.mean([x['r'] for x in zero_c])-np.mean([x['r'] for x in pos_excl]):+.6f}")
# yearly return of zero-day candidates vs pos_excl
for y in range(2021, 2027):
    zy = [x for x in zero_c if x['yr'] == y]; py = [x for x in pos_excl if x['yr'] == y]; ky = [x for x in pos_kept if x['yr'] == y]
    def nm(sel):
        return f"n={len(sel)} net_mean@0.5%={np.mean([x['r'] for x in sel])-0.005:+.6f} sum={sum(x['r']-0.005 for x in sel):+.4f} win={(np.array([x['r'] for x in sel])-0.005>0).mean():.4f}" if sel else "n=0"
    print(f"[5363 YEAR-RET {y}] zero: {nm(zy)} | pos_excl: {nm(py)} | pos_kept: {nm(ky)}")

# ---- traded layer: frozen pooled vs rerun, by year ----
def annotate_trades(trades):
    out = []
    for x in trades:
        cap, rk, lag = cap_at(x['en'], x['i'])
        assert lag is not None
        out.append(dict(x, yr=int(days[x['en']][:4]), cap=cap, rank=rk))
    return out

ftr = annotate_trades(base['trades']); rtr = annotate_trades(filt['trades'])
tot_gain = float(np.mean(base['fin'][:, 1]) - 1.0)
print(f"[TRADES frozen pooled30] n={len(ftr)} uniq_en_i={len({(x['en'], x['i']) for x in ftr})} mean_gain@0.5%={tot_gain:+.4f}")
for tag, sel in [('excl20', [x for x in ftr if x['rank'] <= 0.20]), ('kept80', [x for x in ftr if x['rank'] > 0.20])]:
    g = np.array([x['r'] for x in sel]); cm = sum(x['delta'] for x in sel) / 30.0
    print(f"  frozen {tag} n_pooled={len(sel)} share={len(sel)/len(ftr):.4f} uniq_en_i={len({(x['en'], x['i']) for x in sel})} "
          f"net_mean@0.5%={g.mean()-0.005:+.6f} contrib_mean_per_seed={cm:+.4f} share_of_mean_gain={cm/tot_gain:+.4f}")
print(f"[TRADES rerun excl20 pooled30] n={len(rtr)} uniq_en_i={len({(x['en'], x['i']) for x in rtr})} "
      f"trades_med frozen={np.median(base['ntr']):.0f} rerun={np.median(filt['ntr']):.0f}")
for y in range(2021, 2027):
    fy = [x for x in ftr if x['yr'] == y]; fe = [x for x in fy if x['rank'] <= 0.20]; fk = [x for x in fy if x['rank'] > 0.20]
    ry = [x for x in rtr if x['yr'] == y]
    def nm(sel):
        return f"{np.mean([x['r'] for x in sel])-0.005:+.6f}" if sel else "NA"
    print(f"[TRADES YEAR {y}] frozen_pooled={len(fy)} excl={len(fe)}({len(fe)/len(fy):.4f}) kept={len(fk)} "
          f"net_mean excl={nm(fe)} kept={nm(fk)} contrib_share excl={sum(x['delta'] for x in fe)/30/tot_gain:+.4f} "
          f"kept={sum(x['delta'] for x in fk)/30/tot_gain:+.4f} | rerun_pooled={len(ry)} net_mean={nm(ry)}")

# segment/year terminal medians (anchor, same as 5355)
for tag, kw in [('SEG 2021-23', dict(end='2023-12-29')), ('SEG 2024-26', dict(start='2024-01-02'))]:
    a = sim62(**kw); b = sim62(excl_small=True, **kw)
    print(f"[62 {tag}] frozen med@0.5%={np.median(a['fin'][:,1]):.4f} trades_med={np.median(a['ntr']):.0f} | "
          f"excl20 med@0.5%={np.median(b['fin'][:,1]):.4f} p10={np.percentile(b['fin'][:,1],10):.4f} "
          f"p90={np.percentile(b['fin'][:,1],90):.4f} trades_med={np.median(b['ntr']):.0f} cand {b['cand_frozen']}->{b['cand_kept']}")
for y in range(2021, 2027):
    kw = dict(start=f'{y}-01-01', end=min(f'{y}-12-31', '2026-11-30'))
    a = sim62(**kw); b = sim62(excl_small=True, **kw)
    print(f"[62 YEAR {y}] frozen med@0.5%={np.median(a['fin'][:,1]):.4f} | excl20 med@0.5%={np.median(b['fin'][:,1]):.4f} "
          f"trades_med {np.median(a['ntr']):.0f}->{np.median(b['ntr']):.0f} cand {b['cand_frozen']}->{b['cand_kept']}")

print('formal_pass=0 (62 zero-kept-day supply-drought composition audit only; no filter adopted, no definition change, '
      'no five-line/split-half judgement, no pass claim)')
print('rolling_OOS=UNVERIFIED(not run in this item; no true OOS, paper 0/30)')
print('control_diff_t=UNVERIFIED(not computed; weekly excess vs mainboard EQW proxy only)')
