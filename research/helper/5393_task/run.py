#!/usr/bin/env python3
"""5393 sz002718前三笔构成审计(续5388):第二股前三笔+0.2886逐笔/种子成交入口与第四笔对照,只审计不立过滤;基座5388 62最大段去sh600421后26笔构成审计(续5383):余5股逐股/逐日构成与头部第二股来源,只审计不立过滤;基座5383 62最大9日段与sh600421集中构成审计(续5378):2024-10-30起段逐日/逐股与sh600421跨段九笔构成,只审计不立过滤;基座5378 62长段7+9日残差构成审计(续5373):7日/9日段逐段构成与残差+1.9495来源,只审计不立过滤;基座5373 62长段主导构成审计(续5368):>=4日22段中10日段/6日段负贡献与4日段正贡献逐段构成;基座同5368零日连枯段构成审计(续5363):286个保留为0日构成的137段连枯的段长/年份/月份/
段内候选数与假设收益构成,长段(>=4日)逐段清单及与单日段对照.只审计不立过滤,formal_pass=0,
不改冻结,不做五线/奇偶分半判定,不报过线.段=相邻交易日索引连续的保留为0日极大段(5363口径).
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


# ---- 5368 audit: consecutive zero-kept-day segments ----
segs = []
_start = zero_days[0]; _prev = zero_days[0]
for _t in zero_days[1:]:
    if _t == _prev + 1:
        _prev = _t
    else:
        segs.append(list(range(_start, _prev + 1))); _start = _prev = _t
segs.append(list(range(_start, _prev + 1)))
seg_len_dist = dict(sorted(Counter(len(x) for x in segs).items()))
assert len(zero_days) == 286 and len(segs) == 137, (len(zero_days), len(segs))
assert seg_len_dist == {1: 81, 2: 21, 3: 13, 4: 12, 6: 3, 7: 3, 9: 3, 10: 1}, seg_len_dist
assert sum(len(x) for x in segs) == 286
assert [t for x in segs for t in x] == zero_days
seg_cands = [[x for t in seg for x in byday[t]] for seg in segs]
assert sum(len(x) for x in seg_cands) == 804
print(f"[5368 ASSERT] zero_days=286 segments=137 seg_len_dist={seg_len_dist} cand_on_zero=804 reproduced")
print(f"[5368 SEG-SUMMARY] n_seg=137 n_days=286 mean_len={286/137:.4f} med_len={np.median([len(x) for x in segs]):.1f} "
      f"max_len={max(len(x) for x in segs)} cand_per_seg_mean={804/137:.4f} cand_per_seg_med={np.median([len(x) for x in seg_cands]):.1f} "
      f"cand_per_seg_max={max(len(x) for x in seg_cands)} cross_month_segs={sum(1 for x in segs if days[x[0]][:7]!=days[x[-1]][:7])} "
      f"cross_year_segs={sum(1 for x in segs if days[x[0]][:4]!=days[x[-1]][:4])}")

def seg_stats(tag, idxs):
    if not idxs:
        print(f"[5368 BYLEN {tag}] n_seg=0"); return
    nd = sum(len(segs[k]) for k in idxs)
    recs = [x for k in idxs for x in seg_cands[k]]
    g = np.array([x['r'] for x in recs]); net = g - 0.005
    day_vals = np.array([np.mean([x['r'] - 0.005 for x in seg_cands[k]]) if seg_cands[k] else np.nan for k in idxs])
    # per-day-equal: each zero day mean, then across days
    dv = np.array([np.mean([x['r'] - 0.005 for x in byday[t]]) for k in idxs for t in segs[k]])
    wk = defaultdict(list)
    for x in recs:
        wk[dt.date.fromisoformat(days[x['en']]).isocalendar()[:2]].append(x['r'] - 0.005)
    wser = np.array([np.mean(wk[k]) for k in sorted(wk)])
    print(f"[5368 BYLEN {tag}] n_seg={len(idxs)}({len(idxs)/137:.4f} of seg) n_days={nd}({nd/286:.4f} of zero_days) "
          f"cand={len(recs)}({len(recs)/804:.4f} of zero_cand,{len(recs)/6258:.4f} of all_cand) uniq_stocks={len({x['i'] for x in recs})} "
          f"cand/day={len(recs)/nd:.4f} cand/seg_mean={len(recs)/len(idxs):.4f} cand/seg_med={np.median([len(seg_cands[k]) for k in idxs]):.1f} "
          f"net_mean@0.25/0.5/1%={g.mean()-0.0025:+.6f}/{g.mean()-0.005:+.6f}/{g.mean()-0.01:+.6f} "
          f"net_med@0.5%={np.median(net):+.6f} win@0.5%={(net>0).mean():.4f} sum_net@0.5%={net.sum():+.4f}"
          f"(share_zero_sum={net.sum()/sum(x['r']-0.005 for x in zero_c):+.4f}) "
          f"dayequal_net_mean={dv.mean():+.6f} dayequal_med={np.median(dv):+.6f} win_days={(dv>0).mean():.4f} "
          f"segequal_net_mean={np.nanmean(day_vals):+.6f} weekly_t@0.5%={tstat(wser):+.4f} n_weeks={len(wser)}")

for L in sorted(seg_len_dist):
    seg_stats(f'len={L}', [k for k, x in enumerate(segs) if len(x) == L])
for tag, cond in [('len=1', lambda L: L == 1), ('len>=2', lambda L: L >= 2), ('len2-3', lambda L: 2 <= L <= 3),
                  ('len>=4', lambda L: L >= 4), ('len>=6', lambda L: L >= 6), ('all', lambda L: True)]:
    seg_stats(tag, [k for k, x in enumerate(segs) if cond(len(x))])

# year composition: segment attributed to start year; zero-days also by own year
for y in range(2021, 2027):
    idxs = [k for k, x in enumerate(segs) if int(days[x[0]][:4]) == y]
    idxs_long = [k for k in idxs if len(segs[k]) >= 4]
    zd_y = [t for t in zero_days if int(days[t][:4]) == y]
    recs = [x for k in idxs for x in seg_cands[k]]
    lens = [len(segs[k]) for k in idxs]
    print(f"[5368 YEAR start={y}] n_seg={len(idxs)}({len(idxs)/137:.4f}) seg_days_by_start={sum(lens)} "
          f"zero_days_in_year={len(zd_y)}({len(zd_y)/286:.4f}) len_mean={np.mean(lens):.4f} len_med={np.median(lens):.1f} len_max={max(lens)} "
          f"len_dist={dict(sorted(Counter(lens).items()))} long_ge4_seg={len(idxs_long)} long_days_by_start={sum(len(segs[k]) for k in idxs_long)} "
          f"cand_by_start={len(recs)} cand/day_by_start={len(recs)/sum(lens):.4f} "
          f"net_mean@0.25/0.5/1%={np.mean([x['r'] for x in recs])-0.0025:+.6f}/{np.mean([x['r'] for x in recs])-0.005:+.6f}/{np.mean([x['r'] for x in recs])-0.01:+.6f} "
          f"sum_net@0.5%={sum(x['r']-0.005 for x in recs):+.4f}")
for tag, yrs in [('2021-23', {2021,2022,2023}), ('2024-26', {2024,2025,2026})]:
    idxs = [k for k, x in enumerate(segs) if int(days[x[0]][:4]) in yrs]
    lens = [len(segs[k]) for k in idxs]; recs = [x for k in idxs for x in seg_cands[k]]
    print(f"[5368 SEG-YEAR {tag}] n_seg={len(idxs)} seg_days_by_start={sum(lens)} len_mean={np.mean(lens):.4f} len_max={max(lens)} "
          f"long_ge4={sum(1 for L in lens if L>=4)} singleton={sum(1 for L in lens if L==1)} cand={len(recs)} "
          f"net_mean@0.5%={np.mean([x['r'] for x in recs])-0.005:+.6f} sum_net@0.5%={sum(x['r']-0.005 for x in recs):+.4f}")

# month composition: segment start YYYY-MM and calendar month of start; zero days by own month for reference
mon_start = Counter(days[x[0]][:7] for x in segs)
mon_start_long = Counter(days[x[0]][:7] for x in segs if len(x) >= 4)
cal_start = Counter(int(days[x[0]][5:7]) for x in segs)
cal_start_long = Counter(int(days[x[0]][5:7]) for x in segs if len(x) >= 4)
cal_days = Counter(int(days[t][5:7]) for t in zero_days)
print(f"[5368 MONTH-START] n_start_months={len(mon_start)} top_by_seg={mon_start.most_common(10)} "
      f"top_long_ge4_start={mon_start_long.most_common(10)}")
for m in range(1, 13):
    print(f"[5368 CALMONTH-START {m:02d}] seg_start={cal_start.get(m,0)}({cal_start.get(m,0)/137:.4f}) "
          f"long_ge4_start={cal_start_long.get(m,0)} zero_days_in_month={cal_days.get(m,0)}({cal_days.get(m,0)/286:.4f})")

# position within segment (1st, 2nd, ... zero day of a segment)
for pos in range(1, 11):
    ds = [x[pos-1] for x in segs if len(x) >= pos]
    recs = [x for t in ds for x in byday[t]]
    if not ds:
        continue
    print(f"[5368 POSITION pos={pos}] n_days={len(ds)} cand={len(recs)} cand/day={len(recs)/len(ds):.4f} "
          f"net_mean@0.25/0.5/1%={np.mean([x['r'] for x in recs])-0.0025:+.6f}/{np.mean([x['r'] for x in recs])-0.005:+.6f}/{np.mean([x['r'] for x in recs])-0.01:+.6f} "
          f"win@0.5%={(np.array([x['r'] for x in recs])-0.005>0).mean():.4f} sum_net@0.5%={sum(x['r']-0.005 for x in recs):+.4f}")

# long segments >=4:逐段清单
long_idxs = [k for k, x in enumerate(segs) if len(x) >= 4]
print(f"[5368 LONG-GE4] n_seg={len(long_idxs)} n_days={sum(len(segs[k]) for k in long_idxs)}")
for k in long_idxs:
    seg = segs[k]; recs = seg_cands[k]; g = np.array([x['r'] for x in recs])
    print(f"[5368 LONG] {days[seg[0]]}..{days[seg[-1]]} len={len(seg)} cand={len(recs)} cand/day={len(recs)/len(seg):.4f} "
          f"cand_per_day_list={[len(byday[t]) for t in seg]} uniq_stocks={len({x['i'] for x in recs})} "
          f"net_mean@0.25/0.5/1%={g.mean()-0.0025:+.6f}/{g.mean()-0.005:+.6f}/{g.mean()-0.01:+.6f} "
          f"net_med@0.5%={np.median(g-0.005):+.6f} win@0.5%={((g-0.005)>0).mean():.4f} sum_net@0.5%={(g-0.005).sum():+.4f}")
# contrast single vs long, derived ratios
def _grp(cond):
    recs = [x for k, seg in enumerate(segs) if cond(len(seg)) for x in seg_cands[k]]
    nd = sum(len(seg) for seg in segs if cond(len(seg)))
    return recs, nd
s_recs, s_nd = _grp(lambda L: L == 1); l_recs, l_nd = _grp(lambda L: L >= 4); m_recs, m_nd = _grp(lambda L: L >= 2)
print(f"[5368 CONTRAST] single: seg=81 days={s_nd} cand={len(s_recs)} cand/day={len(s_recs)/s_nd:.4f} "
      f"net_mean@0.5%={np.mean([x['r'] for x in s_recs])-0.005:+.6f} sum={sum(x['r']-0.005 for x in s_recs):+.4f} | "
      f"multi_ge2: days={m_nd} cand={len(m_recs)} cand/day={len(m_recs)/m_nd:.4f} "
      f"net_mean@0.5%={np.mean([x['r'] for x in m_recs])-0.005:+.6f} sum={sum(x['r']-0.005 for x in m_recs):+.4f} | "
      f"long_ge4: days={l_nd} cand={len(l_recs)} cand/day={len(l_recs)/l_nd:.4f} "
      f"net_mean@0.5%={np.mean([x['r'] for x in l_recs])-0.005:+.6f} sum={sum(x['r']-0.005 for x in l_recs):+.4f} | "
      f"long_minus_single_net_mean={np.mean([x['r'] for x in l_recs])-np.mean([x['r'] for x in s_recs]):+.6f} "
      f"multi_minus_single_net_mean={np.mean([x['r'] for x in m_recs])-np.mean([x['r'] for x in s_recs]):+.6f}")

# ---- 5373 audit: long-segment (>=4d, 22 segs) dominance composition ----
# Focal: len=10 (1 seg) & len=6 (3 segs) negative sum contribution vs len=4 (12 segs)
# positive sum contribution, per-segment / per-stock / per-day / per-candidate.
# Audit only: leave-one-out below is arithmetic decomposition, NOT a filter/rule.
def _net(x):
    return x['r'] - 0.005
seg_sum = [sum(_net(x) for x in seg_cands[k]) for k in range(len(segs))]
long_sum = sum(seg_sum[k] for k in long_idxs)
zero_sum = sum(_net(x) for x in zero_c)
groups5373 = {}
for L in (4, 6, 7, 9, 10):
    groups5373[L] = [k for k in long_idxs if len(segs[k]) == L]
assert [len(groups5373[L]) for L in (4, 6, 7, 9, 10)] == [12, 3, 3, 3, 1]
assert sum(len(seg_cands[k]) for k in groups5373[4]) == 121
assert sum(len(seg_cands[k]) for k in groups5373[6]) == 69
assert sum(len(seg_cands[k]) for k in groups5373[10]) == 11
assert abs(sum(seg_sum[k] for k in groups5373[4]) - 2.2104) < 1e-3
assert abs(sum(seg_sum[k] for k in groups5373[6]) - (-1.1219)) < 1e-3
assert abs(sum(seg_sum[k] for k in groups5373[10]) - (-1.1586)) < 1e-3
assert abs(long_sum - 1.8794) < 1e-3 and abs(zero_sum - 3.5349) < 1e-3
print(f"[5373 ASSERT] long_ge4 segs=22 days=124 cand=327 sum_net@0.5%={long_sum:+.4f} zero_sum={zero_sum:+.4f} "
      f"L4 segs=12 cand=121 sum={sum(seg_sum[k] for k in groups5373[4]):+.4f} "
      f"L6 segs=3 cand=69 sum={sum(seg_sum[k] for k in groups5373[6]):+.4f} "
      f"L10 segs=1 cand=11 sum={sum(seg_sum[k] for k in groups5373[10]):+.4f} reproduced")

def grp_recs(idxs):
    return [x for k in idxs for x in seg_cands[k]]

def decomp(tag, idxs):
    recs = grp_recs(idxs); nd = sum(len(segs[k]) for k in idxs)
    nets = np.array([_net(x) for x in recs]); s = float(nets.sum())
    print(f"[5373 DECOMP {tag}] n_seg={len(idxs)} days={nd} cand={len(recs)} uniq={len({x['i'] for x in recs})} "
          f"cand/day={len(recs)/nd:.4f} cand/seg={len(recs)/len(idxs):.4f} net_mean@0.25/0.5/1%="
          f"{nets.mean()+0.0025:+.6f}/{nets.mean():+.6f}/{nets.mean()-0.005:+.6f} net_med={np.median(nets):+.6f} "
          f"win={(nets>0).mean():.4f} sum_net={s:+.4f} share_long_sum={s/long_sum:+.4f} share_zero_sum={s/zero_sum:+.4f} "
          f"identity_days_x_candperday_x_mean={nd*(len(recs)/nd)*nets.mean():+.4f} "
          f"cand_gross_pos={nets[nets>0].sum():+.4f}(n={int((nets>0).sum())}) cand_gross_neg={nets[nets<0].sum():+.4f}(n={int((nets<0).sum())}) "
          f"cap_med_yi={np.median([x['cap'] for x in recs])/1e8:.2f} rank_med={np.median([x['rank'] for x in recs]):.4f}")
    return s

for L in (4, 6, 7, 9, 10):
    decomp(f'len={L}', groups5373[L])
decomp('len>=4', long_idxs)
decomp('len>=6', [k for k in long_idxs if len(segs[k]) >= 6])
decomp('len4+7+9(pos_len_groups)', groups5373[4] + groups5373[7] + groups5373[9])
decomp('len6+10(neg_len_groups)', groups5373[6] + groups5373[10])
s4 = sum(seg_sum[k] for k in groups5373[4]); s6 = sum(seg_sum[k] for k in groups5373[6])
s10 = sum(seg_sum[k] for k in groups5373[10])
print(f"[5373 OFFSET] sum4={s4:+.4f} sum6={s6:+.4f} sum10={s10:+.4f} sum6+10={s6+s10:+.4f} "
      f"abs_neg6_10_over_sum4={abs(s6+s10)/s4:.4f} sum4_over_long={s4/long_sum:.4f} "
      f"abs_sum6_over_long={abs(s6)/long_sum:.4f} abs_sum10_over_long={abs(s10)/long_sum:.4f} "
      f"sum4+6+10={s4+s6+s10:+.4f} residual_len7+9={long_sum-(s4+s6+s10):+.4f} "
      f"mean_ratio_abs10_over_abs6={abs(s10/11)/abs(s6/69):.4f} cand_ratio_6_over_10={69/11:.4f}")

for L in (4, 6, 10):
    idxs = groups5373[L]; ss = np.array([seg_sum[k] for k in idxs]); recs = grp_recs(idxs)
    nets = np.sort(np.array([_net(x) for x in recs]))
    gross_abs_seg = float(np.abs(ss).sum()); shares_abs = np.abs(ss) / gross_abs_seg
    loso = np.array([ss.sum() - v for v in ss])
    print(f"[5373 GROUP-CONC len={L}] seg_sums_sorted_desc={[round(float(v),4) for v in np.sort(ss)[::-1]]} "
          f"n_pos_seg={int((ss>0).sum())} n_neg_seg={int((ss<0).sum())} seg_gross_pos={ss[ss>0].sum():+.4f} "
          f"seg_gross_neg={ss[ss<0].sum():+.4f} seg_gross_abs={gross_abs_seg:.4f} net_over_gross_abs={ss.sum()/gross_abs_seg:+.4f} "
          f"top1_abs_share_gross={shares_abs.max():.4f} top2_abs_share_gross={np.sort(shares_abs)[::-1][:2].sum():.4f} "
          f"HHI_abs_seg={float((shares_abs**2).sum()):.4f} seg_sum_med={np.median(ss):+.4f} "
          f"LOSO_group_sum_range=[{loso.min():+.4f},{loso.max():+.4f}] "
          f"cand_top1/3/5_sum={nets[-1]:+.4f}/{nets[-3:].sum():+.4f}/{nets[-5:].sum():+.4f} "
          f"cand_bot1/3/5_sum={nets[0]:+.4f}/{nets[:3].sum():+.4f}/{nets[:5].sum():+.4f}")
    # stock-level concentration in group
    bystock = defaultdict(list)
    for x in recs:
        bystock[x['i']].append(_net(x))
    stk = sorted(((sum(v), len(v), i) for i, v in bystock.items()), key=lambda z: -abs(z[0]))
    rep = Counter(len(v) for v in bystock.values())
    print(f"[5373 GROUP-STOCK len={L}] uniq={len(bystock)} cand={len(recs)} repeat_dist(cand_per_stock:stocks)={dict(sorted(rep.items()))} "
          f"stocks_ge3cand={sum(1 for v in bystock.values() if len(v)>=3)} stocks_ge5cand={sum(1 for v in bystock.values() if len(v)>=5)} "
          f"top_abs_stocks={[(syms[i], n, round(s,4)) for s, n, i in stk[:5]]} "
          f"top1_abs_stock_share_cand_gross_abs={abs(stk[0][0])/float(np.abs(nets).sum()):.4f}")
    # rank bins + start-year + position
    for lo, hi in [(0, 0.05), (0.05, 0.10), (0.10, 0.15), (0.15, 0.20)]:
        sel = [x for x in recs if (lo < x['rank'] <= hi if lo > 0 else x['rank'] <= hi)]
        if sel:
            print(f"[5373 RANKBIN len={L} ({lo:.2f},{hi:.2f}]] n={len(sel)}({len(sel)/len(recs):.4f}) "
                  f"net_mean={np.mean([_net(x) for x in sel]):+.6f} sum={sum(_net(x) for x in sel):+.4f}")
    yrs = sorted({int(days[segs[k][0]][:4]) for k in idxs})
    for y in yrs:
        yi = [k for k in idxs if int(days[segs[k][0]][:4]) == y]; yr = grp_recs(yi)
        print(f"[5373 YEAR len={L} start={y}] n_seg={len(yi)} cand={len(yr)} net_mean={np.mean([_net(x) for x in yr]):+.6f} "
              f"sum={sum(_net(x) for x in yr):+.4f}")
    for pos in range(1, L + 1):
        ds = [segs[k][pos-1] for k in idxs]; pr = [x for t in ds for x in byday[t]]
        print(f"[5373 POSITION len={L} pos={pos}] n_days={len(ds)} cand={len(pr)} cand/day={len(pr)/len(ds):.4f} "
              f"net_mean={np.mean([_net(x) for x in pr]):+.6f} sum={sum(_net(x) for x in pr):+.4f} "
              f"win={(np.array([_net(x) for x in pr])>0).mean():.4f}")

# per-segment focal detail, ranked by sum within group (desc)
for L in (4, 6, 10):
    idxs = sorted(groups5373[L], key=lambda k: -seg_sum[k])
    gsum = sum(seg_sum[k] for k in idxs); ggross = sum(abs(seg_sum[k]) for k in idxs)
    for rank_in, k in enumerate(idxs, 1):
        seg = segs[k]; recs = seg_cands[k]; nets = np.array([_net(x) for x in recs])
        bystock = defaultdict(list)
        for x in recs:
            bystock[x['i']].append(_net(x))
        stk = sorted(((sum(v), len(v), i) for i, v in bystock.items()), key=lambda z: -abs(z[0]))
        day_sums = [(days[t], len(byday[t]), sum(_net(x) for x in byday[t])) for t in seg]
        best_c = max(recs, key=_net); worst_c = min(recs, key=_net)
        print(f"[5373 SEG len={L} rank_by_sum={rank_in}/{len(idxs)}] {days[seg[0]]}..{days[seg[-1]]} cand={len(recs)} "
              f"cand/day={len(recs)/len(seg):.4f} uniq={len(bystock)} cand_per_uniq={len(recs)/len(bystock):.4f} "
              f"net_mean={nets.mean():+.6f} net_med={np.median(nets):+.6f} win={(nets>0).mean():.4f} sum={seg_sum[k]:+.4f} "
              f"share_group_net={seg_sum[k]/gsum:+.4f} share_group_gross_abs={abs(seg_sum[k])/ggross:.4f} "
              f"share_long={seg_sum[k]/long_sum:+.4f} share_zero={seg_sum[k]/zero_sum:+.4f} "
              f"cand_gross_pos={nets[nets>0].sum():+.4f}(n={int((nets>0).sum())}) cand_gross_neg={nets[nets<0].sum():+.4f}(n={int((nets<0).sum())}) "
              f"cap_med_yi={np.median([x['cap'] for x in recs])/1e8:.2f} rank_med={np.median([x['rank'] for x in recs]):.4f} "
              f"best_cand={days[best_c['en']]}/{syms[best_c['i']]}/{_net(best_c):+.4f} worst_cand={days[worst_c['en']]}/{syms[worst_c['i']]}/{_net(worst_c):+.4f} "
              f"top_abs_stock={syms[stk[0][2]]}/n={stk[0][1]}/sum={stk[0][0]:+.4f}/share_seg_cand_gross_abs={abs(stk[0][0])/float(np.abs(nets).sum()):.4f}")
        print(f"[5373 SEG-DAYS len={L} {days[seg[0]]}] " +
              " ".join(f"{d}:n{n}:{s:+.4f}" for d, n, s in day_sums))
        print(f"[5373 SEG-STOCKTOP len={L} {days[seg[0]]}] " +
              " ".join(f"{syms[i]}:n{n}:{s:+.4f}" for s, n, i in stk[:3]))

# len=10 single segment: every candidate + per-stock (only 11 cand / 3 stocks)
k10 = groups5373[10][0]
for x in sorted(seg_cands[k10], key=lambda z: (z['en'], z['i'])):
    print(f"[5373 SEG10-CAND] en={days[x['en']]} sym={syms[x['i']]} rank={x['rank']:.4f} cap_yi={x['cap']/1e8:.2f} net@0.5%={_net(x):+.6f}")
bystock10 = defaultdict(list)
for x in seg_cands[k10]:
    bystock10[x['i']].append(x)
for i, v in sorted(bystock10.items(), key=lambda kv: sum(_net(x) for x in kv[1])):
    print(f"[5373 SEG10-STOCK] sym={syms[i]} n={len(v)} entry_days={[days[x['en']] for x in v]} "
          f"net_mean={np.mean([_net(x) for x in v]):+.6f} sum={sum(_net(x) for x in v):+.4f} "
          f"share_seg_sum={sum(_net(x) for x in v)/seg_sum[k10]:+.4f}")

# leave-one-out arithmetic on long total (decomposition sensitivity, not a rule)
def loso_long(tag, drop_idxs):
    keep = [k for k in long_idxs if k not in set(drop_idxs)]; recs = grp_recs(keep)
    print(f"[5373 LOSO-LONG drop {tag}] dropped_seg={len(drop_idxs)} dropped_cand={sum(len(seg_cands[k]) for k in drop_idxs)} "
          f"dropped_sum={sum(seg_sum[k] for k in drop_idxs):+.4f} remaining_seg={len(keep)} remaining_cand={len(recs)} "
          f"remaining_sum={sum(seg_sum[k] for k in keep):+.4f} remaining_net_mean={np.mean([_net(x) for x in recs]):+.6f}")
loso_long('len10', groups5373[10]); loso_long('len6', groups5373[6]); loso_long('len4', groups5373[4])
loso_long('len6+10', groups5373[6] + groups5373[10])
top4 = max(groups5373[4], key=lambda k: seg_sum[k]); bot4 = min(groups5373[4], key=lambda k: seg_sum[k])
top6neg = min(groups5373[6], key=lambda k: seg_sum[k])
print(f"[5373 EXTREME-SEG] top_len4={days[segs[top4][0]]} sum={seg_sum[top4]:+.4f} bot_len4={days[segs[bot4][0]]} sum={seg_sum[bot4]:+.4f} "
      f"worst_len6={days[segs[top6neg][0]]} sum={seg_sum[top6neg]:+.4f}")
loso_long(f'top_len4_seg {days[segs[top4][0]]}', [top4])
loso_long(f'bot_len4_seg {days[segs[bot4][0]]}', [bot4])
loso_long(f'worst_len6_seg {days[segs[top6neg][0]]}', [top6neg])
loso_long('len10+worst_len6', groups5373[10] + [top6neg])

_ss4 = sorted((seg_sum[k] for k in groups5373[4]), reverse=True)
_ss6 = sorted((seg_sum[k] for k in groups5373[6]))
print(f"[5373 DERIVED] len4_top2/3/5_pos_seg_sum={sum(_ss4[:2]):+.4f}/{sum(_ss4[:3]):+.4f}/{sum(_ss4[:5]):+.4f} "
      f"shares_of_len4_net={sum(_ss4[:2])/s4:.4f}/{sum(_ss4[:3])/s4:.4f}/{sum(_ss4[:5])/s4:.4f} "
      f"len4_top_pos_plus_bot_neg={_ss4[0]+_ss4[-1]:+.4f} len4_neg5_seg_sum={sum(_ss4[7:]):+.4f} "
      f"len6_two_neg_seg_sum={sum(_ss6[:2]):+.4f} share_len6_net={sum(_ss6[:2])/s6:.4f} "
      f"len6_pos5plus6_sum={sum(_net(x) for k in groups5373[6] for t in segs[k][4:] for x in byday[t]):+.4f} "
      f"len10_pos3plus_sum={sum(_net(x) for t in segs[k10][2:] for x in byday[t]):+.4f} "
      f"abs_len10_over_top_len4_seg={abs(s10)/_ss4[0]:.4f} abs_len10_over_abs_bot_len4_seg={abs(s10)/abs(_ss4[-1]):.4f}")


# ---- 5378 audit: len=7 (3 segs) + len=9 (3 segs) residual composition (cont. 5373) ----
# Question: residual +1.9495 (=long +1.8794 minus len4+6+10 -0.0701) comes from
# which segment / stock / position. Audit only; LOSO is arithmetic, NOT a filter.
s7 = sum(seg_sum[k] for k in groups5373[7]); s9 = sum(seg_sum[k] for k in groups5373[9])
idx79 = groups5373[7] + groups5373[9]; s79 = s7 + s9
assert sum(len(seg_cands[k]) for k in groups5373[7]) == 65
assert sum(len(seg_cands[k]) for k in groups5373[9]) == 61
assert abs(s7 - 1.0080) < 1e-3 and abs(s9 - 0.9415) < 1e-3 and abs(s79 - 1.9495) < 1e-3
assert abs((s4 + s6 + s10) - (-0.0701)) < 1e-3 and abs(long_sum - ((s4 + s6 + s10) + s79)) < 1e-9
print(f"[5378 ASSERT] L7 segs=3 days=21 cand=65 sum={s7:+.4f} L9 segs=3 days=27 cand=61 sum={s9:+.4f} "
      f"L7+9 segs=6 days=48 cand=126 sum={s79:+.4f} L4+6+10={s4+s6+s10:+.4f} long={long_sum:+.4f} reproduced")
decomp('len7+9(residual)', idx79)
print(f"[5378 OFFSET] residual79={s79:+.4f} share_long={s79/long_sum:+.4f} share_zero={s79/zero_sum:+.4f} "
      f"s7_share79={s7/s79:.4f} s9_share79={s9/s79:.4f} long_minus_residual={long_sum-s79:+.4f} "
      f"mean7={s7/65:+.6f} mean9={s9/61:+.6f} mean79={s79/126:+.6f} cand/day7={65/21:.4f} cand/day9={61/27:.4f}")

def weekly_t_recs(recs):
    wk = defaultdict(list)
    for x in recs:
        wk[dt.date.fromisoformat(days[x['en']]).isocalendar()[:2]].append(_net(x))
    wser = np.array([np.mean(wk[k]) for k in sorted(wk)])
    return tstat(wser), len(wser)

for tag, idxs in [('len=7', groups5373[7]), ('len=9', groups5373[9]), ('len=7+9', idx79), ('len>=4', long_idxs)]:
    wt, nw = weekly_t_recs(grp_recs(idxs))
    print(f"[5378 WEEKLY {tag}] weekly_t@0.5%={wt:+.4f} n_weeks={nw}")

for L in (7, 9):
    idxs = groups5373[L]; ss = np.array([seg_sum[k] for k in idxs]); recs = grp_recs(idxs)
    nets = np.sort(np.array([_net(x) for x in recs]))
    gross_abs_seg = float(np.abs(ss).sum()); shares_abs = np.abs(ss) / gross_abs_seg
    loso = np.array([ss.sum() - v for v in ss])
    print(f"[5378 GROUP-CONC len={L}] seg_sums_sorted_desc={[round(float(v),4) for v in np.sort(ss)[::-1]]} "
          f"n_pos_seg={int((ss>0).sum())} n_neg_seg={int((ss<0).sum())} seg_gross_pos={ss[ss>0].sum():+.4f} "
          f"seg_gross_neg={ss[ss<0].sum():+.4f} seg_gross_abs={gross_abs_seg:.4f} net_over_gross_abs={ss.sum()/gross_abs_seg:+.4f} "
          f"top1_abs_share_gross={shares_abs.max():.4f} top2_abs_share_gross={np.sort(shares_abs)[::-1][:2].sum():.4f} "
          f"HHI_abs_seg={float((shares_abs**2).sum()):.4f} seg_sum_med={np.median(ss):+.4f} "
          f"LOSO_group_sum_range=[{loso.min():+.4f},{loso.max():+.4f}] "
          f"cand_gross_pos={nets[nets>0].sum():+.4f}(n={int((nets>0).sum())}) cand_gross_neg={nets[nets<0].sum():+.4f}(n={int((nets<0).sum())}) "
          f"cand_gross_abs={float(np.abs(nets).sum()):.4f} net_over_cand_gross_abs={ss.sum()/float(np.abs(nets).sum()):+.4f} "
          f"cand_top1/3/5_sum={nets[-1]:+.4f}/{nets[-3:].sum():+.4f}/{nets[-5:].sum():+.4f} "
          f"cand_bot1/3/5_sum={nets[0]:+.4f}/{nets[:3].sum():+.4f}/{nets[:5].sum():+.4f}")
    bystock = defaultdict(list)
    for x in recs:
        bystock[x['i']].append(_net(x))
    stk = sorted(((sum(v), len(v), i) for i, v in bystock.items()), key=lambda z: -abs(z[0]))
    stk_pos = sorted(((sum(v), len(v), i) for i, v in bystock.items()), key=lambda z: -z[0])
    rep = Counter(len(v) for v in bystock.values())
    print(f"[5378 GROUP-STOCK len={L}] uniq={len(bystock)} cand={len(recs)} repeat_dist(cand_per_stock:stocks)={dict(sorted(rep.items()))} "
          f"stocks_ge3cand={sum(1 for v in bystock.values() if len(v)>=3)} stocks_ge5cand={sum(1 for v in bystock.values() if len(v)>=5)} "
          f"top_abs_stocks={[(syms[i], n, round(s,4)) for s, n, i in stk[:5]]} "
          f"top_pos_stocks={[(syms[i], n, round(s,4)) for s, n, i in stk_pos[:3]]} "
          f"bot_stocks={[(syms[i], n, round(s,4)) for s, n, i in stk_pos[-3:]]} "
          f"top1_abs_stock_share_cand_gross_abs={abs(stk[0][0])/float(np.abs(nets).sum()):.4f} "
          f"stock_gross_pos={sum(s for s, n, i in stk if s>0):+.4f} stock_gross_neg={sum(s for s, n, i in stk if s<0):+.4f}")
    for lo, hi in [(0, 0.05), (0.05, 0.10), (0.10, 0.15), (0.15, 0.20)]:
        sel = [x for x in recs if (lo < x['rank'] <= hi if lo > 0 else x['rank'] <= hi)]
        if sel:
            print(f"[5378 RANKBIN len={L} ({lo:.2f},{hi:.2f}]] n={len(sel)}({len(sel)/len(recs):.4f}) uniq={len({x['i'] for x in sel})} "
                  f"net_mean={np.mean([_net(x) for x in sel]):+.6f} sum={sum(_net(x) for x in sel):+.4f} "
                  f"share_group_net={sum(_net(x) for x in sel)/ss.sum():+.4f} win={(np.array([_net(x) for x in sel])>0).mean():.4f}")
    for y in sorted({int(days[segs[k][0]][:4]) for k in idxs}):
        yi = [k for k in idxs if int(days[segs[k][0]][:4]) == y]; yr = grp_recs(yi)
        print(f"[5378 YEAR len={L} start={y}] n_seg={len(yi)} cand={len(yr)} uniq={len({x['i'] for x in yr})} "
              f"net_mean={np.mean([_net(x) for x in yr]):+.6f} sum={sum(_net(x) for x in yr):+.4f} share_group_net={sum(_net(x) for x in yr)/ss.sum():+.4f}")
    for pos in range(1, L + 1):
        ds = [segs[k][pos-1] for k in idxs]; pr = [x for t in ds for x in byday[t]]
        print(f"[5378 POSITION len={L} pos={pos}] n_days={len(ds)} cand={len(pr)} cand/day={len(pr)/len(ds):.4f} "
              f"net_mean={np.mean([_net(x) for x in pr]):+.6f} sum={sum(_net(x) for x in pr):+.4f} "
              f"share_group_net={sum(_net(x) for x in pr)/ss.sum():+.4f} win={(np.array([_net(x) for x in pr])>0).mean():.4f}")
    for tag, poss in [('pos1-3', range(0, 3)), ('pos4-6', range(3, 6)), ('pos7-end', range(6, L))]:
        pr = [x for k in idxs for t in [segs[k][p] for p in poss] for x in byday[t]]
        print(f"[5378 POSBUCKET len={L} {tag}] cand={len(pr)} net_mean={np.mean([_net(x) for x in pr]):+.6f} "
              f"sum={sum(_net(x) for x in pr):+.4f} share_group_net={sum(_net(x) for x in pr)/ss.sum():+.4f}")

# combined 7+9 concentration / stock / rank / year / position
ss79 = np.array([seg_sum[k] for k in idx79]); recs79 = grp_recs(idx79)
nets79 = np.sort(np.array([_net(x) for x in recs79]))
gross79 = float(np.abs(ss79).sum()); sh79 = np.abs(ss79) / gross79
loso79 = np.array([ss79.sum() - v for v in ss79])
print(f"[5378 GROUP-CONC len=7+9] seg_sums_sorted_desc={[round(float(v),4) for v in np.sort(ss79)[::-1]]} "
      f"n_pos_seg={int((ss79>0).sum())} n_neg_seg={int((ss79<0).sum())} seg_gross_pos={ss79[ss79>0].sum():+.4f} "
      f"seg_gross_neg={ss79[ss79<0].sum():+.4f} seg_gross_abs={gross79:.4f} net_over_gross_abs={ss79.sum()/gross79:+.4f} "
      f"top1/2/3_pos_seg_sum={np.sort(ss79)[::-1][0]:+.4f}/{np.sort(ss79)[::-1][:2].sum():+.4f}/{np.sort(ss79)[::-1][:3].sum():+.4f} "
      f"shares_of_residual79={np.sort(ss79)[::-1][0]/s79:.4f}/{np.sort(ss79)[::-1][:2].sum()/s79:.4f}/{np.sort(ss79)[::-1][:3].sum()/s79:.4f} "
      f"top1_abs_share_gross={sh79.max():.4f} HHI_abs_seg={float((sh79**2).sum()):.4f} seg_sum_med={np.median(ss79):+.4f} "
      f"LOSO_residual_range=[{loso79.min():+.4f},{loso79.max():+.4f}] "
      f"cand_gross_pos={nets79[nets79>0].sum():+.4f}(n={int((nets79>0).sum())}) cand_gross_neg={nets79[nets79<0].sum():+.4f}(n={int((nets79<0).sum())}) "
      f"cand_gross_abs={float(np.abs(nets79).sum()):.4f} net_over_cand_gross_abs={s79/float(np.abs(nets79).sum()):+.4f} "
      f"cand_top1/3/5/10_sum={nets79[-1]:+.4f}/{nets79[-3:].sum():+.4f}/{nets79[-5:].sum():+.4f}/{nets79[-10:].sum():+.4f} "
      f"cand_bot1/3/5/10_sum={nets79[0]:+.4f}/{nets79[:3].sum():+.4f}/{nets79[:5].sum():+.4f}/{nets79[:10].sum():+.4f}")
bystock79 = defaultdict(list)
for x in recs79:
    bystock79[x['i']].append(_net(x))
stk79 = sorted(((sum(v), len(v), i) for i, v in bystock79.items()), key=lambda z: -abs(z[0]))
stk79p = sorted(((sum(v), len(v), i) for i, v in bystock79.items()), key=lambda z: -z[0])
rep79 = Counter(len(v) for v in bystock79.values())
print(f"[5378 GROUP-STOCK len=7+9] uniq={len(bystock79)} cand={len(recs79)} repeat_dist={dict(sorted(rep79.items()))} "
      f"stocks_ge3cand={sum(1 for v in bystock79.values() if len(v)>=3)} stocks_ge5cand={sum(1 for v in bystock79.values() if len(v)>=5)} "
      f"top_abs_stocks={[(syms[i], n, round(s,4)) for s, n, i in stk79[:6]]} "
      f"top_pos_stocks={[(syms[i], n, round(s,4)) for s, n, i in stk79p[:5]]} "
      f"bot_stocks={[(syms[i], n, round(s,4)) for s, n, i in stk79p[-5:]]} "
      f"top1_pos_stock_share_residual={stk79p[0][0]/s79:.4f} top3_pos_stock_sum={sum(s for s, n, i in stk79p[:3]):+.4f} "
      f"top3_pos_share_residual={sum(s for s, n, i in stk79p[:3])/s79:.4f} "
      f"stock_gross_pos={sum(s for s, n, i in stk79 if s>0):+.4f} stock_gross_neg={sum(s for s, n, i in stk79 if s<0):+.4f}")
for lo, hi in [(0, 0.05), (0.05, 0.10), (0.10, 0.15), (0.15, 0.20)]:
    sel = [x for x in recs79 if (lo < x['rank'] <= hi if lo > 0 else x['rank'] <= hi)]
    if sel:
        print(f"[5378 RANKBIN len=7+9 ({lo:.2f},{hi:.2f}]] n={len(sel)}({len(sel)/len(recs79):.4f}) uniq={len({x['i'] for x in sel})} "
              f"net_mean={np.mean([_net(x) for x in sel]):+.6f} sum={sum(_net(x) for x in sel):+.4f} share_residual={sum(_net(x) for x in sel)/s79:+.4f}")
for y in sorted({int(days[segs[k][0]][:4]) for k in idx79}):
    yi = [k for k in idx79 if int(days[segs[k][0]][:4]) == y]; yr = grp_recs(yi)
    print(f"[5378 YEAR len=7+9 start={y}] n_seg={len(yi)} lens={[len(segs[k]) for k in yi]} cand={len(yr)} uniq={len({x['i'] for x in yr})} "
          f"net_mean={np.mean([_net(x) for x in yr]):+.6f} sum={sum(_net(x) for x in yr):+.4f} share_residual={sum(_net(x) for x in yr)/s79:+.4f}")
for pos in range(1, 10):
    ds = [segs[k][pos-1] for k in idx79 if len(segs[k]) >= pos]; pr = [x for t in ds for x in byday[t]]
    print(f"[5378 POSITION len=7+9 pos={pos}] n_days={len(ds)} cand={len(pr)} cand/day={len(pr)/len(ds):.4f} "
          f"net_mean={np.mean([_net(x) for x in pr]):+.6f} sum={sum(_net(x) for x in pr):+.4f} share_residual={sum(_net(x) for x in pr)/s79:+.4f} "
          f"win={(np.array([_net(x) for x in pr])>0).mean():.4f}")
for tag, poss in [('pos1-3', range(0, 3)), ('pos4-6', range(3, 6)), ('pos7-9', range(6, 9))]:
    pr = [x for k in idx79 for p in poss if p < len(segs[k]) for x in byday[segs[k][p]]]
    print(f"[5378 POSBUCKET len=7+9 {tag}] cand={len(pr)} net_mean={np.mean([_net(x) for x in pr]):+.6f} "
          f"sum={sum(_net(x) for x in pr):+.4f} share_residual={sum(_net(x) for x in pr)/s79:+.4f}")

# per-segment detail 7/9 ranked by sum, with 3-cost means + LOSO residual/long
for L in (7, 9):
    idxs = sorted(groups5373[L], key=lambda k: -seg_sum[k])
    gsum = sum(seg_sum[k] for k in idxs); ggross = sum(abs(seg_sum[k]) for k in idxs)
    for rank_in, k in enumerate(idxs, 1):
        seg = segs[k]; recs = seg_cands[k]; nets = np.array([_net(x) for x in recs])
        bystock = defaultdict(list)
        for x in recs:
            bystock[x['i']].append(_net(x))
        stk = sorted(((sum(v), len(v), i) for i, v in bystock.items()), key=lambda z: -abs(z[0]))
        day_sums = [(days[t], len(byday[t]), sum(_net(x) for x in byday[t])) for t in seg]
        best_c = max(recs, key=_net); worst_c = min(recs, key=_net)
        print(f"[5378 SEG len={L} rank_by_sum={rank_in}/{len(idxs)}] {days[seg[0]]}..{days[seg[-1]]} cand={len(recs)} "
              f"cand/day={len(recs)/len(seg):.4f} uniq={len(bystock)} cand_per_uniq={len(recs)/len(bystock):.4f} "
              f"net_mean@0.25/0.5/1%={nets.mean()+0.0025:+.6f}/{nets.mean():+.6f}/{nets.mean()-0.005:+.6f} "
              f"net_med={np.median(nets):+.6f} win={(nets>0).mean():.4f} sum={seg_sum[k]:+.4f} "
              f"share_group_net={seg_sum[k]/gsum:+.4f} share_group_gross_abs={abs(seg_sum[k])/ggross:.4f} "
              f"share_residual79={seg_sum[k]/s79:+.4f} share_long={seg_sum[k]/long_sum:+.4f} share_zero={seg_sum[k]/zero_sum:+.4f} "
              f"cand_gross_pos={nets[nets>0].sum():+.4f}(n={int((nets>0).sum())}) cand_gross_neg={nets[nets<0].sum():+.4f}(n={int((nets<0).sum())}) "
              f"cap_med_yi={np.median([x['cap'] for x in recs])/1e8:.2f} rank_med={np.median([x['rank'] for x in recs]):.4f} "
              f"best_cand={days[best_c['en']]}/{syms[best_c['i']]}/{_net(best_c):+.4f} worst_cand={days[worst_c['en']]}/{syms[worst_c['i']]}/{_net(worst_c):+.4f} "
              f"top_abs_stock={syms[stk[0][2]]}/n={stk[0][1]}/sum={stk[0][0]:+.4f}/share_seg_cand_gross_abs={abs(stk[0][0])/float(np.abs(nets).sum()):.4f} "
              f"LOSO_residual79_without={s79-seg_sum[k]:+.4f} LOSO_long_without={long_sum-seg_sum[k]:+.4f}")
        print(f"[5378 SEG-DAYS len={L} {days[seg[0]]}] " +
              " ".join(f"pos{j+1}:{d}:n{n}:{s:+.4f}" for j, (d, n, s) in enumerate(day_sums)))
        print(f"[5378 SEG-STOCKTOP len={L} {days[seg[0]]}] " +
              " ".join(f"{syms[i]}:n{n}:{s:+.4f}" for s, n, i in stk[:4]))

loso_long('len7', groups5373[7]); loso_long('len9', groups5373[9]); loso_long('len7+9', idx79)
for k in sorted(idx79, key=lambda k: -seg_sum[k]):
    loso_long(f"len{len(segs[k])}_seg {days[segs[k][0]]}", [k])
_top79 = sorted(idx79, key=lambda k: -seg_sum[k])
print(f"[5378 DERIVED] top_seg={days[segs[_top79[0]][0]]} len={len(segs[_top79[0]])} sum={seg_sum[_top79[0]]:+.4f} "
      f"share_residual={seg_sum[_top79[0]]/s79:.4f} top2_seg_sum={seg_sum[_top79[0]]+seg_sum[_top79[1]]:+.4f} "
      f"share_residual={(seg_sum[_top79[0]]+seg_sum[_top79[1]])/s79:.4f} "
      f"worst_seg={days[segs[_top79[-1]][0]]} len={len(segs[_top79[-1]])} sum={seg_sum[_top79[-1]]:+.4f} "
      f"residual_without_top_seg={s79-seg_sum[_top79[0]]:+.4f} long_without_top_seg={long_sum-seg_sum[_top79[0]]:+.4f} "
      f"long_without_top2_seg={long_sum-seg_sum[_top79[0]]-seg_sum[_top79[1]]:+.4f}")


# ---- 5383 audit: max 9d segment (2024-10-30..) daily/stock composition +
# sh600421 cross-segment 9 trades (cont. 5378). Audit only, no filter/threshold scan.
kmax = max(idx79, key=lambda k: seg_sum[k])
segM = segs[kmax]; recsM = seg_cands[kmax]; sM = seg_sum[kmax]
netsM = np.array([_net(x) for x in recsM])
assert days[segM[0]] == '2024-10-30' and days[segM[-1]] == '2024-11-11' and len(segM) == 9
assert len(recsM) == 34 and len({x['i'] for x in recsM}) == 6
assert abs(sM - 1.6912) < 1e-3 and abs(sM / s79 - 0.8675) < 1e-3
assert abs(s79 - 1.9495) < 1e-3
# sh600421 within residual (7+9) and within max segment
i421 = syms.index('sh600421')
r421_79 = sorted([x for x in recs79 if x['i'] == i421], key=lambda z: z['en'])
r421_M = [x for x in recsM if x['i'] == i421]
s421 = sum(_net(x) for x in r421_79); s421M = sum(_net(x) for x in r421_M)
assert len(r421_79) == 9 and len(r421_M) == 8
assert abs(s421 - 1.4544) < 1e-3 and abs(s421 / s79 - 0.7460) < 1e-3
assert abs(s421M - 1.5221) < 1e-3
print(f"[5383 ASSERT] residual79={s79:+.4f} max_seg {days[segM[0]]}..{days[segM[-1]]} len=9 cand=34 uniq=6 "
      f"sum={sM:+.4f} share_residual={sM/s79:.4f} sh600421_in79 n=9 sum={s421:+.4f} share_residual={s421/s79:.4f} "
      f"sh600421_in_maxseg n=8 sum={s421M:+.4f} share_seg={s421M/sM:.4f} reproduced")
grossM = float(np.abs(netsM).sum())
print(f"[5383 SEG-TOTAL] {days[segM[0]]}..{days[segM[-1]]} cand=34 uniq=6 cand/day={34/9:.4f} cand/uniq={34/6:.4f} "
      f"net_mean@0.25/0.5/1%={netsM.mean()+0.0025:+.6f}/{netsM.mean():+.6f}/{netsM.mean()-0.005:+.6f} "
      f"net_med={np.median(netsM):+.6f} win={(netsM>0).mean():.4f} sum={sM:+.4f} "
      f"cand_gross_pos={netsM[netsM>0].sum():+.4f}(n={int((netsM>0).sum())}) cand_gross_neg={netsM[netsM<0].sum():+.4f}(n={int((netsM<0).sum())}) "
      f"cand_gross_abs={grossM:.4f} net_over_gross_abs={sM/grossM:+.4f} "
      f"share_residual={sM/s79:+.4f} share_long={sM/long_sum:+.4f} share_zero={sM/zero_sum:+.4f} "
      f"cap_med_yi={np.median([x['cap'] for x in recsM])/1e8:.2f} rank_med={np.median([x['rank'] for x in recsM]):.4f} "
      f"weekly_t={weekly_t_recs(recsM)[0]:+.4f} n_weeks={weekly_t_recs(recsM)[1]}")

# daily composition with per-stock detail
cum = 0.0; day_sumsM = []
for pos, t in enumerate(segM, 1):
    dr = sorted(byday[t], key=lambda z: -_net(z)); dn = np.array([_net(x) for x in dr])
    ds = float(dn.sum()); cum += ds; day_sumsM.append(ds)
    detail = " ".join(f"{syms[x['i']]}:{_net(x):+.4f}(rk{x['rank']:.4f})" for x in dr)
    d421 = [x for x in dr if x['i'] == i421]
    print(f"[5383 DAY pos={pos}] {days[t]} n={len(dr)} uniq={len({x['i'] for x in dr})} "
          f"net_mean@0.25/0.5/1%={dn.mean()+0.0025:+.6f}/{dn.mean():+.6f}/{dn.mean()-0.005:+.6f} "
          f"win={(dn>0).mean():.4f} sum={ds:+.4f} share_seg={ds/sM:+.4f} share_residual={ds/s79:+.4f} "
          f"cum_sum={cum:+.4f} cum_share_seg={cum/sM:.4f} "
          f"gross_pos={dn[dn>0].sum():+.4f}(n={int((dn>0).sum())}) gross_neg={dn[dn<0].sum():+.4f}(n={int((dn<0).sum())}) "
          f"sh600421_n={len(d421)} sh600421_sum={sum(_net(x) for x in d421):+.4f} detail=[{detail}]")
ds_arr = np.array(day_sumsM)
order_day = np.argsort(-ds_arr)
print(f"[5383 DAY-CONC] day_sums_pos_order={[round(float(v),4) for v in ds_arr]} "
      f"n_pos_days={int((ds_arr>0).sum())}/9 n_neg_days={int((ds_arr<0).sum())}/9 "
      f"day_gross_pos={ds_arr[ds_arr>0].sum():+.4f} day_gross_neg={ds_arr[ds_arr<0].sum():+.4f} "
      f"day_gross_abs={float(np.abs(ds_arr).sum()):.4f} net_over_day_gross_abs={sM/float(np.abs(ds_arr).sum()):+.4f} "
      f"best_day=pos{int(order_day[0])+1}/{days[segM[int(order_day[0])]]}/{ds_arr[order_day[0]]:+.4f} share_seg={ds_arr[order_day[0]]/sM:.4f} "
      f"worst_day=pos{int(order_day[-1])+1}/{days[segM[int(order_day[-1])]]}/{ds_arr[order_day[-1]]:+.4f} "
      f"top2_days_sum={ds_arr[order_day[:2]].sum():+.4f} share_seg={ds_arr[order_day[:2]].sum()/sM:.4f} "
      f"top3_days_sum={ds_arr[order_day[:3]].sum():+.4f} share_seg={ds_arr[order_day[:3]].sum()/sM:.4f} "
      f"HHI_abs_day={float(((np.abs(ds_arr)/np.abs(ds_arr).sum())**2).sum()):.4f} "
      f"pos1-3_sum={ds_arr[:3].sum():+.4f} share_seg={ds_arr[:3].sum()/sM:.4f} "
      f"pos4-6_sum={ds_arr[3:6].sum():+.4f} share_seg={ds_arr[3:6].sum()/sM:.4f} "
      f"pos7-9_sum={ds_arr[6:].sum():+.4f} share_seg={ds_arr[6:].sum()/sM:.4f} "
      f"pos1-7_sum={ds_arr[:7].sum():+.4f} pos8-9_sum={ds_arr[7:].sum():+.4f}")
for tag, poss in [('pos1-3', range(0, 3)), ('pos4-6', range(3, 6)), ('pos7-9', range(6, 9))]:
    pr = [x for p in poss for x in byday[segM[p]]]
    print(f"[5383 POSBUCKET {tag}] cand={len(pr)} uniq={len({x['i'] for x in pr})} "
          f"net_mean={np.mean([_net(x) for x in pr]):+.6f} win={(np.array([_net(x) for x in pr])>0).mean():.4f} "
          f"sum={sum(_net(x) for x in pr):+.4f} share_seg={sum(_net(x) for x in pr)/sM:+.4f} "
          f"sh600421_n={sum(1 for x in pr if x['i']==i421)} sh600421_sum={sum(_net(x) for x in pr if x['i']==i421):+.4f}")

# per-stock composition in max segment, sorted by sum desc
bystockM = defaultdict(list)
for x in recsM:
    bystockM[x['i']].append(x)
stkM = sorted(bystockM.items(), key=lambda kv: -sum(_net(x) for x in kv[1]))
cum_stk = 0.0
for rnk, (i, v) in enumerate(stkM, 1):
    vn = np.array([_net(x) for x in sorted(v, key=lambda z: z['en'])]); vs = float(vn.sum()); cum_stk += vs
    print(f"[5383 STOCK rank={rnk}/6] {syms[i]} n={len(v)} share_cand={len(v)/34:.4f} "
          f"entry_days={[days[x['en']] for x in sorted(v, key=lambda z: z['en'])]} "
          f"positions={[segM.index(x['en'])+1 for x in sorted(v, key=lambda z: z['en'])]} "
          f"net_mean@0.25/0.5/1%={vn.mean()+0.0025:+.6f}/{vn.mean():+.6f}/{vn.mean()-0.005:+.6f} "
          f"net_med={np.median(vn):+.6f} win={(vn>0).mean():.4f} sum={vs:+.4f} share_seg={vs/sM:+.4f} "
          f"share_residual={vs/s79:+.4f} share_cand_gross_abs={abs(vs)/grossM:.4f} "
          f"cum_top_stocks_sum={cum_stk:+.4f} cum_share_seg={cum_stk/sM:.4f} "
          f"seg_without_this_stock_sum={sM-vs:+.4f} seg_without_n={34-len(v)} "
          f"seg_without_net_mean={(sM-vs)/(34-len(v)):+.6f} "
          f"rank_med={np.median([x['rank'] for x in v]):.4f} cap_med_yi={np.median([x['cap'] for x in v])/1e8:.2f} "
          f"per_trade_net={[round(float(z),4) for z in vn]}")
stk_sums = np.array([sum(_net(x) for x in v) for i, v in stkM])
print(f"[5383 STOCK-CONC] stock_sums_desc={[round(float(v),4) for v in stk_sums]} "
      f"stock_gross_pos={stk_sums[stk_sums>0].sum():+.4f}(n_stocks={int((stk_sums>0).sum())}) "
      f"stock_gross_neg={stk_sums[stk_sums<0].sum():+.4f}(n_stocks={int((stk_sums<0).sum())}) "
      f"top1_share_seg={stk_sums[0]/sM:.4f} top2_sum={stk_sums[:2].sum():+.4f} top2_share_seg={stk_sums[:2].sum()/sM:.4f} "
      f"top3_sum={stk_sums[:3].sum():+.4f} top3_share_seg={stk_sums[:3].sum()/sM:.4f} "
      f"HHI_abs_stock={float(((np.abs(stk_sums)/np.abs(stk_sums).sum())**2).sum()):.4f} "
      f"repeat_dist={dict(sorted(Counter(len(v) for v in bystockM.values()).items()))}")
# de-headed segment (arithmetic only)
for tag, drop_stocks in [('top1_stock_sh600421', {stkM[0][0]}),
                         ('top2_stocks', {stkM[0][0], stkM[1][0]}),
                         ('top3_stocks', {stkM[0][0], stkM[1][0], stkM[2][0]})]:
    keep = [x for x in recsM if x['i'] not in drop_stocks]; kn = np.array([_net(x) for x in keep])
    print(f"[5383 DEHEAD {tag}] dropped_stocks={[syms[i] for i in drop_stocks]} remaining_cand={len(keep)} "
          f"remaining_uniq={len({x['i'] for x in keep})} remaining_sum={kn.sum():+.4f} "
          f"remaining_net_mean@0.25/0.5/1%={kn.mean()+0.0025:+.6f}/{kn.mean():+.6f}/{kn.mean()-0.005:+.6f} "
          f"remaining_net_med={np.median(kn):+.6f} remaining_win={(kn>0).mean():.4f} "
          f"remaining_share_seg={kn.sum()/sM:+.4f} residual_without_dropped={s79-(sM-kn.sum()):+.4f} "
          f"long_without_dropped={long_sum-(sM-kn.sum()):+.4f}")
sn = np.sort(netsM)
for kk in (1, 3, 5, 8, 10):
    print(f"[5383 CAND-TAIL k={kk}] top{kk}_sum={sn[-kk:].sum():+.4f} share_seg={sn[-kk:].sum()/sM:.4f} "
          f"seg_without_top{kk}={sM-sn[-kk:].sum():+.4f} bot{kk}_sum={sn[:kk].sum():+.4f} "
          f"seg_without_bot{kk}={sM-sn[:kk].sum():+.4f}")
bestM = sorted(recsM, key=lambda z: -_net(z))[:5]; worstM = sorted(recsM, key=lambda z: _net(z))[:5]
print("[5383 CAND-BEST5] " + " ".join(f"{days[x['en']]}/{syms[x['i']]}/{_net(x):+.4f}" for x in bestM))
print("[5383 CAND-WORST5] " + " ".join(f"{days[x['en']]}/{syms[x['i']]}/{_net(x):+.4f}" for x in worstM))
for lo, hi in [(0, 0.05), (0.05, 0.10), (0.10, 0.15), (0.15, 0.20)]:
    sel = [x for x in recsM if (lo < x['rank'] <= hi if lo > 0 else x['rank'] <= hi)]
    if sel:
        print(f"[5383 RANKBIN ({lo:.2f},{hi:.2f}]] n={len(sel)}({len(sel)/34:.4f}) uniq={len({x['i'] for x in sel})} "
              f"net_mean={np.mean([_net(x) for x in sel]):+.6f} sum={sum(_net(x) for x in sel):+.4f} "
              f"share_seg={sum(_net(x) for x in sel)/sM:+.4f} win={(np.array([_net(x) for x in sel])>0).mean():.4f} "
              f"sh600421_n={sum(1 for x in sel if x['i']==i421)}")

# sh600421 nine trades across segments (within 7+9 residual)
seg_of_day = {}
for k in idx79:
    for p, t in enumerate(segs[k]):
        seg_of_day[t] = (k, p + 1)
cum421 = 0.0
for j, x in enumerate(r421_79, 1):
    k, pos = seg_of_day[x['en']]; cum421 += _net(x)
    print(f"[5383 SH600421 trade={j}/9] en={days[x['en']]} ex={days[x['ex']]} hold_td={x['ex']-x['en']} "
          f"seg={days[segs[k][0]]}..{days[segs[k][-1]]} seg_len={len(segs[k])} seg_pos={pos} seg_sum={seg_sum[k]:+.4f} "
          f"gross_r={x['r']:+.6f} net@0.25/0.5/1%={x['r']-0.0025:+.6f}/{_net(x):+.6f}/{x['r']-0.01:+.6f} "
          f"share_of_421_total={_net(x)/s421:+.4f} share_residual={_net(x)/s79:+.4f} share_its_seg={_net(x)/seg_sum[k]:+.4f} "
          f"cum421_sum={cum421:+.4f} cum_share_421_total={cum421/s421:.4f} "
          f"rank={x['rank']:.4f} cap_yi={x['cap']/1e8:.2f} trunc={x['trunc']}")
n421 = np.array([_net(x) for x in r421_79]); n421M = np.array([_net(x) for x in r421_M])
other421 = [x for x in r421_79 if x not in r421_M]
print(f"[5383 SH600421 TOTAL] n=9 entry_span={days[r421_79[0]['en']]}..{days[r421_79[-1]['en']]} "
      f"exit_span={days[min(x['ex'] for x in r421_79)]}..{days[max(x['ex'] for x in r421_79)]} "
      f"net_mean@0.25/0.5/1%={n421.mean()+0.0025:+.6f}/{n421.mean():+.6f}/{n421.mean()-0.005:+.6f} "
      f"net_med={np.median(n421):+.6f} win={(n421>0).mean():.4f} sum={s421:+.4f} share_residual={s421/s79:.4f} "
      f"share_long={s421/long_sum:.4f} share_zero={s421/zero_sum:.4f} "
      f"gross_pos={n421[n421>0].sum():+.4f}(n={int((n421>0).sum())}) gross_neg={n421[n421<0].sum():+.4f}(n={int((n421<0).sum())}) "
      f"best={days[max(r421_79, key=_net)['en']]}/{_net(max(r421_79, key=_net)):+.4f} "
      f"worst={days[min(r421_79, key=_net)['en']]}/{_net(min(r421_79, key=_net)):+.4f} "
      f"top1_share_421={n421.max()/s421:.4f} top3_sum={np.sort(n421)[-3:].sum():+.4f} top3_share_421={np.sort(n421)[-3:].sum()/s421:.4f} "
      f"top5_sum={np.sort(n421)[-5:].sum():+.4f} top5_share_421={np.sort(n421)[-5:].sum()/s421:.4f} "
      f"in_maxseg n=8 sum={s421M:+.4f} mean={n421M.mean():+.6f} med={np.median(n421M):+.6f} win={(n421M>0).mean():.4f} "
      f"share_421_total={s421M/s421:.4f} other_seg n={len(other421)} "
      f"detail={[(days[x['en']], round(_net(x),4)) for x in other421]} "
      f"residual_without_421={s79-s421:+.4f} long_without_421={long_sum-s421:+.4f} "
      f"maxseg_without_421={sM-s421M:+.4f}")
# context: sh600421 appearances in wider candidate layers (audit context only)
for tag, pool in [('all_cand6258', cands), ('excl20', excl), ('zero_day_cand804', zero_c),
                  ('long_ge4_cand327', grp_recs(long_idxs)), ('residual79_cand126', recs79)]:
    sel = [x for x in pool if x['i'] == i421]
    if sel:
        sn_ = np.array([_net(x) for x in sel])
        print(f"[5383 SH600421 CONTEXT {tag}] n={len(sel)} entry_days={len({x['en'] for x in sel})} "
              f"span={days[min(x['en'] for x in sel)]}..{days[max(x['en'] for x in sel)]} "
              f"net_mean={sn_.mean():+.6f} win={(sn_>0).mean():.4f} sum={sn_.sum():+.4f}")
    else:
        print(f"[5383 SH600421 CONTEXT {tag}] n=0")
print(f"[5383 DERIVED] maxseg_share_residual={sM/s79:.4f} sh600421_share_residual={s421/s79:.4f} "
      f"sh600421_in_maxseg_share_seg={s421M/sM:.4f} maxseg_ex421_sum={sM-s421M:+.4f} "
      f"maxseg_ex421_share_seg={(sM-s421M)/sM:.4f} residual_ex_maxseg={s79-sM:+.4f} "
      f"residual_ex_421={s79-s421:+.4f} long_ex_maxseg={long_sum-sM:+.4f} long_ex_421={long_sum-s421:+.4f} "
      f"best_day_share_seg={ds_arr.max()/sM:.4f} top_stock_cand_share={len(r421_M)/34:.4f}")


# ---- 5388 audit: max segment ex-sh600421 remaining 26 cand / 5 stocks (cont. 5383) ----
# Question: after dropping sh600421's 8 in-segment candidates, what do the remaining
# 26 consist of (per stock / per day), and where does head-2nd stock come from
# (entry days / per-trade net / seed replication in frozen pooled trades).
# Audit only: de-heading is arithmetic decomposition, NOT a filter/rule.
recsR = [x for x in recsM if x['i'] != i421]
netsR = np.array([_net(x) for x in recsR]); sR = float(netsR.sum())
i2 = stkM[1][0]; recs2 = sorted([x for x in recsM if x['i'] == i2], key=lambda z: z['en'])
s2 = sum(_net(x) for x in recs2)
# reproduction asserts vs 5383 conclusions
assert len(recsR) == 26 and len({x['i'] for x in recsR}) == 5
assert abs(sM - 1.6912) < 1e-3 and abs(sM / s79 - 0.8675) < 1e-3
assert abs(s421M - 1.5221) < 1e-3 and abs(s421M / sM - 0.9000) < 1e-3
assert abs((s421M + s2) / sM - 1.0619) < 1e-3, (s421M + s2) / sM
assert abs((sM - s421M - s2) - (-0.1046)) < 1e-3
assert abs(s421 - 1.4544) < 1e-3 and abs(s421 / s79 - 0.7460) < 1e-3
_all421 = [x for x in cands if x['i'] == i421]
assert len(_all421) == 50 and abs(sum(_net(x) for x in _all421) - (-0.0491)) < 1e-3
assert abs(sR - 0.1691) < 1e-3 and abs(sR - (sM - s421M)) < 1e-9
print(f"[5388 ASSERT] reproduced 5383: max_seg {days[segM[0]]}..{days[segM[-1]]} 9d cand=34 sum={sM:+.4f} "
      f"share_residual={sM/s79:.4f} sh600421_in_seg n=8 sum={s421M:+.4f} share_seg={s421M/sM:.4f} "
      f"head2_share_seg={(s421M+s2)/sM:.4f} seg_ex_head2={sM-s421M-s2:+.4f} "
      f"sh600421_in79 n=9 sum={s421:+.4f} share_residual={s421/s79:.4f} "
      f"sh600421_all_cand n=50 sum={sum(_net(x) for x in _all421):+.4f} "
      f"remaining_ex421 cand=26 uniq=5 sum={sR:+.4f}")
grossR = float(np.abs(netsR).sum())
print(f"[5388 REM-TOTAL] cand=26 uniq=5 entry_days={len({x['en'] for x in recsR})} "
      f"cand/day={26/9:.4f} cand/uniq={26/5:.4f} "
      f"net_mean@0.25/0.5/1%={netsR.mean()+0.0025:+.6f}/{netsR.mean():+.6f}/{netsR.mean()-0.005:+.6f} "
      f"net_med={np.median(netsR):+.6f} win={(netsR>0).mean():.4f} sum={sR:+.4f} "
      f"share_seg={sR/sM:+.4f} share_residual={sR/s79:+.4f} share_long={sR/long_sum:+.4f} "
      f"gross_pos={netsR[netsR>0].sum():+.4f}(n={int((netsR>0).sum())}) gross_neg={netsR[netsR<0].sum():+.4f}(n={int((netsR<0).sum())}) "
      f"gross_abs={grossR:.4f} net_over_gross_abs={sR/grossR:+.4f} "
      f"cap_med_yi={np.median([x['cap'] for x in recsR])/1e8:.2f} rank_med={np.median([x['rank'] for x in recsR]):.4f} "
      f"weekly_t={weekly_t_recs(recsR)[0]:+.4f} n_weeks={weekly_t_recs(recsR)[1]}")

# remaining per-day composition
cumR = 0.0; day_sumsR = []
for pos, t in enumerate(segM, 1):
    dr = sorted([x for x in byday[t] if x['i'] != i421], key=lambda z: -_net(z))
    dn = np.array([_net(x) for x in dr]); ds = float(dn.sum()); cumR += ds; day_sumsR.append(ds)
    detail = " ".join(f"{syms[x['i']]}:{_net(x):+.4f}(rk{x['rank']:.4f})" for x in dr)
    print(f"[5388 DAY pos={pos}] {days[t]} n={len(dr)} uniq={len({x['i'] for x in dr})} "
          f"net_mean@0.25/0.5/1%={dn.mean()+0.0025:+.6f}/{dn.mean():+.6f}/{dn.mean()-0.005:+.6f} "
          f"win={(dn>0).mean():.4f} sum={ds:+.4f} share_rem={ds/sR:+.4f} share_seg={ds/sM:+.4f} "
          f"cum_sum={cumR:+.4f} cum_share_rem={cumR/sR:.4f} "
          f"gross_pos={dn[dn>0].sum():+.4f}(n={int((dn>0).sum())}) gross_neg={dn[dn<0].sum():+.4f}(n={int((dn<0).sum())}) "
          f"detail=[{detail}]")
dsR = np.array(day_sumsR); orderR = np.argsort(-dsR)
print(f"[5388 DAY-CONC] day_sums_pos_order={[round(float(v),4) for v in dsR]} "
      f"n_pos_days={int((dsR>0).sum())}/9 n_neg_days={int((dsR<0).sum())}/9 "
      f"day_gross_pos={dsR[dsR>0].sum():+.4f} day_gross_neg={dsR[dsR<0].sum():+.4f} "
      f"day_gross_abs={float(np.abs(dsR).sum()):.4f} net_over_day_gross_abs={sR/float(np.abs(dsR).sum()):+.4f} "
      f"best_day=pos{int(orderR[0])+1}/{days[segM[int(orderR[0])]]}/{dsR[orderR[0]]:+.4f} share_rem={dsR[orderR[0]]/sR:.4f} "
      f"worst_day=pos{int(orderR[-1])+1}/{days[segM[int(orderR[-1])]]}/{dsR[orderR[-1]]:+.4f} share_rem={dsR[orderR[-1]]/sR:.4f} "
      f"top2_days_sum={dsR[orderR[:2]].sum():+.4f} share_rem={dsR[orderR[:2]].sum()/sR:.4f} "
      f"top3_days_sum={dsR[orderR[:3]].sum():+.4f} share_rem={dsR[orderR[:3]].sum()/sR:.4f} "
      f"HHI_abs_day={float(((np.abs(dsR)/np.abs(dsR).sum())**2).sum()):.4f}")
for tag, poss in [('pos1-3', range(0, 3)), ('pos4-6', range(3, 6)), ('pos7-9', range(6, 9)),
                  ('pos1-4', range(0, 4)), ('pos5-9', range(4, 9))]:
    pr = [x for p in poss for x in byday[segM[p]] if x['i'] != i421]
    pn = np.array([_net(x) for x in pr])
    print(f"[5388 POSBUCKET {tag}] cand={len(pr)} uniq={len({x['i'] for x in pr})} "
          f"net_mean={pn.mean():+.6f} net_med={np.median(pn):+.6f} win={(pn>0).mean():.4f} "
          f"sum={pn.sum():+.4f} share_rem={pn.sum()/sR:+.4f} "
          f"second_stock_n={sum(1 for x in pr if x['i']==i2)} second_stock_sum={sum(_net(x) for x in pr if x['i']==i2):+.4f}")

# remaining per-stock composition, sorted by sum desc
bystockR = defaultdict(list)
for x in recsR:
    bystockR[x['i']].append(x)
stkR = sorted(bystockR.items(), key=lambda kv: -sum(_net(x) for x in kv[1]))
cum_stkR = 0.0
for rnk, (i, v) in enumerate(stkR, 1):
    vv = sorted(v, key=lambda z: z['en']); vn = np.array([_net(x) for x in vv]); vs = float(vn.sum()); cum_stkR += vs
    print(f"[5388 STOCK rank={rnk}/5] {syms[i]} n={len(v)} share_cand_rem={len(v)/26:.4f} "
          f"entry_days={[days[x['en']] for x in vv]} positions={[segM.index(x['en'])+1 for x in vv]} "
          f"exit_days={[days[x['ex']] for x in vv]} "
          f"net_mean@0.25/0.5/1%={vn.mean()+0.0025:+.6f}/{vn.mean():+.6f}/{vn.mean()-0.005:+.6f} "
          f"net_med={np.median(vn):+.6f} win={(vn>0).mean():.4f} sum={vs:+.4f} share_rem={vs/sR:+.4f} "
          f"share_seg={vs/sM:+.4f} share_residual={vs/s79:+.4f} share_rem_gross_abs={abs(vs)/grossR:.4f} "
          f"gross_pos={vn[vn>0].sum():+.4f}(n={int((vn>0).sum())}) gross_neg={vn[vn<0].sum():+.4f}(n={int((vn<0).sum())}) "
          f"cum_top_stocks_sum={cum_stkR:+.4f} cum_share_rem={cum_stkR/sR:.4f} "
          f"rem_without_this_stock_sum={sR-vs:+.4f} rem_without_n={26-len(v)} "
          f"rem_without_net_mean={(sR-vs)/(26-len(v)):+.6f} "
          f"rank_range={min(x['rank'] for x in v):.4f}-{max(x['rank'] for x in v):.4f} rank_med={np.median([x['rank'] for x in v]):.4f} "
          f"cap_med_yi={np.median([x['cap'] for x in v])/1e8:.2f} cap_range_yi={min(x['cap'] for x in v)/1e8:.2f}-{max(x['cap'] for x in v)/1e8:.2f} "
          f"per_trade_net={[round(float(z),4) for z in vn]}")
stk_sumsR = np.array([sum(_net(x) for x in v) for i, v in stkR])
print(f"[5388 STOCK-CONC] stock_sums_desc={[round(float(v),4) for v in stk_sumsR]} "
      f"stock_gross_pos={stk_sumsR[stk_sumsR>0].sum():+.4f}(n_stocks={int((stk_sumsR>0).sum())}) "
      f"stock_gross_neg={stk_sumsR[stk_sumsR<0].sum():+.4f}(n_stocks={int((stk_sumsR<0).sum())}) "
      f"top1_share_rem={stk_sumsR[0]/sR:.4f} top2_sum={stk_sumsR[:2].sum():+.4f} top2_share_rem={stk_sumsR[:2].sum()/sR:.4f} "
      f"top3_sum={stk_sumsR[:3].sum():+.4f} top3_share_rem={stk_sumsR[:3].sum()/sR:.4f} "
      f"HHI_abs_stock={float(((np.abs(stk_sumsR)/np.abs(stk_sumsR).sum())**2).sum()):.4f} "
      f"repeat_dist={dict(sorted(Counter(len(v) for v in bystockR.values()).items()))}")

# remaining 26 pos/neg distribution
snR = np.sort(netsR)
print(f"[5388 DIST] n=26 n_pos={int((netsR>0).sum())}({(netsR>0).mean():.4f}) n_neg={int((netsR<0).sum())}({(netsR<0).mean():.4f}) "
      f"n_zero={int((netsR==0).sum())} gross_pos={netsR[netsR>0].sum():+.4f} gross_neg={netsR[netsR<0].sum():+.4f} "
      f"pos_mean={netsR[netsR>0].mean():+.6f} neg_mean={netsR[netsR<0].mean():+.6f} "
      f"min={netsR.min():+.4f} p10={np.percentile(netsR,10):+.4f} p25={np.percentile(netsR,25):+.4f} "
      f"med={np.median(netsR):+.4f} p75={np.percentile(netsR,75):+.4f} p90={np.percentile(netsR,90):+.4f} max={netsR.max():+.4f} "
      f"std={netsR.std(ddof=1):.4f}")
for kk in (1, 3, 5, 8, 12):
    print(f"[5388 CAND-TAIL k={kk}] top{kk}_sum={snR[-kk:].sum():+.4f} share_rem={snR[-kk:].sum()/sR:.4f} "
          f"rem_without_top{kk}={sR-snR[-kk:].sum():+.4f} bot{kk}_sum={snR[:kk].sum():+.4f} "
          f"rem_without_bot{kk}={sR-snR[:kk].sum():+.4f}")
bestR = sorted(recsR, key=lambda z: -_net(z))[:5]; worstR = sorted(recsR, key=lambda z: _net(z))[:5]
print("[5388 CAND-BEST5] " + " ".join(f"{days[x['en']]}/{syms[x['i']]}/{_net(x):+.4f}" for x in bestR))
print("[5388 CAND-WORST5] " + " ".join(f"{days[x['en']]}/{syms[x['i']]}/{_net(x):+.4f}" for x in worstR))
# sign by stock and by position bucket
for i, v in stkR:
    vn = np.array([_net(x) for x in v])
    print(f"[5388 SIGN-BY-STOCK {syms[i]}] n={len(v)} n_pos={int((vn>0).sum())} n_neg={int((vn<0).sum())} sum={vn.sum():+.4f}")
for lo, hi in [(0, 0.05), (0.05, 0.10), (0.10, 0.15), (0.15, 0.20)]:
    sel = [x for x in recsR if (lo < x['rank'] <= hi if lo > 0 else x['rank'] <= hi)]
    if sel:
        print(f"[5388 RANKBIN ({lo:.2f},{hi:.2f}]] n={len(sel)}({len(sel)/26:.4f}) uniq={len({x['i'] for x in sel})} "
              f"stocks={sorted({syms[x['i']] for x in sel})} "
              f"net_mean={np.mean([_net(x) for x in sel]):+.6f} sum={sum(_net(x) for x in sel):+.4f} "
              f"share_rem={sum(_net(x) for x in sel)/sR:+.4f} win={(np.array([_net(x) for x in sel])>0).mean():.4f}")

# head-2nd stock: identity, per-trade source, context layers
print(f"[5388 SECOND-ID] sym={syms[i2]} n_in_seg={len(recs2)} sum={s2:+.4f} share_rem={s2/sR:.4f} "
      f"share_seg={s2/sM:.4f} share_residual={s2/s79:.4f}")
cum2 = 0.0
for j, x in enumerate(recs2, 1):
    cum2 += _net(x)
    print(f"[5388 SECOND trade={j}/{len(recs2)}] en={days[x['en']]} ex={days[x['ex']]} hold_td={x['ex']-x['en']} "
          f"seg_pos={segM.index(x['en'])+1} gross_r={x['r']:+.6f} "
          f"net@0.25/0.5/1%={x['r']-0.0025:+.6f}/{_net(x):+.6f}/{x['r']-0.01:+.6f} "
          f"share_of_second_total={_net(x)/s2:+.4f} share_rem={_net(x)/sR:+.4f} share_seg={_net(x)/sM:+.4f} "
          f"cum_sum={cum2:+.4f} cum_share_second_total={cum2/s2:.4f} "
          f"rank={x['rank']:.4f} cap_yi={x['cap']/1e8:.2f} trunc={x['trunc']}")
n2 = np.array([_net(x) for x in recs2])
print(f"[5388 SECOND TOTAL] sym={syms[i2]} n={len(recs2)} entry_span={days[recs2[0]['en']]}..{days[recs2[-1]['en']]} "
      f"exit_span={days[min(x['ex'] for x in recs2)]}..{days[max(x['ex'] for x in recs2)]} "
      f"net_mean@0.25/0.5/1%={n2.mean()+0.0025:+.6f}/{n2.mean():+.6f}/{n2.mean()-0.005:+.6f} "
      f"net_med={np.median(n2):+.6f} win={(n2>0).mean():.4f} sum={s2:+.4f} "
      f"gross_pos={n2[n2>0].sum():+.4f}(n={int((n2>0).sum())}) gross_neg={n2[n2<0].sum():+.4f}(n={int((n2<0).sum())}) "
      f"best={days[max(recs2, key=_net)['en']]}/{_net(max(recs2, key=_net)):+.4f} "
      f"worst={days[min(recs2, key=_net)['en']]}/{_net(min(recs2, key=_net)):+.4f} "
      f"top1_share_second={n2.max()/s2:.4f} top3_sum={np.sort(n2)[-3:].sum():+.4f} top3_share_second={np.sort(n2)[-3:].sum()/s2:.4f} "
      f"first3_sum={n2[:3].sum():+.4f} first3_share_second={n2[:3].sum()/s2:.4f}")
for tag, pool in [('all_cand6258', cands), ('excl20', excl), ('kept80', kept),
                  ('zero_day_cand804', zero_c), ('long_ge4_cand327', grp_recs(long_idxs)),
                  ('residual79_cand126', recs79), ('maxseg34', recsM)]:
    sel = [x for x in pool if x['i'] == i2]
    if sel:
        sn_ = np.array([_net(x) for x in sel])
        print(f"[5388 SECOND CONTEXT {tag}] n={len(sel)} entry_days={len({x['en'] for x in sel})} "
              f"span={days[min(x['en'] for x in sel)]}..{days[max(x['en'] for x in sel)]} "
              f"net_mean={sn_.mean():+.6f} win={(sn_>0).mean():.4f} sum={sn_.sum():+.4f} "
              f"inseg_share_of_this_layer_sum={s2/sn_.sum():+.4f}" if sn_.sum() != 0 else
              f"[5388 SECOND CONTEXT {tag}] n={len(sel)} sum={sn_.sum():+.4f}")
    else:
        print(f"[5388 SECOND CONTEXT {tag}] n=0")

# seed replication: frozen pooled 30-seed trades (ftr) matching candidate entries.
# Candidate layer itself is one row per (en,i); replication count = how many of the
# 30 seeds actually traded that entry in the frozen 8-slot sim.
seed_cnt = Counter((x['en'], x['i']) for x in ftr)
seed_list = defaultdict(list)
for x in ftr:
    seed_list[(x['en'], x['i'])].append(x['seed'])
def seed_report(tag, recs):
    cnts = [seed_cnt.get((x['en'], x['i']), 0) for x in recs]
    pooled = sum(cnts); traded_entries = sum(1 for c in cnts if c > 0)
    seeds_involved = sorted({s for x in recs for s in seed_list.get((x['en'], x['i']), [])})
    print(f"[5388 SEED {tag}] cand_entries={len(recs)} entries_traded_in_any_seed={traded_entries} "
          f"pooled_seed_trades={pooled} pooled_per_cand_entry={pooled/len(recs):.4f} "
          f"seed_cnt_per_entry={cnts} seed_cnt_min/med/max={min(cnts)}/{float(np.median(cnts)):.1f}/{max(cnts)} "
          f"n_seeds_involved={len(seeds_involved)} seeds_involved={seeds_involved}")
    return cnts
seed_report('remaining26', recsR)
seed_report('sh600421_in_seg8', r421_M)
for i, v in stkR:
    seed_report(f"rem_stock_{syms[i]}", sorted(v, key=lambda z: z['en']))
# per-entry seed detail for second stock + remaining best/worst entries
for x in recs2:
    key = (x['en'], x['i'])
    trs = [y for y in ftr if (y['en'], y['i']) == key]
    print(f"[5388 SECOND SEED en={days[x['en']]}] cand_net@0.5%={_net(x):+.4f} pooled_seed_trades={len(trs)} "
          f"seeds={sorted(y['seed'] for y in trs)} trade_ex_days={sorted({days[y['ex']] for y in trs})} "
          f"trade_r_values={[round(float(y['r']),4) for y in sorted(trs, key=lambda z: z['seed'])]}")
# rerun (excl-small20) pooled trades matching remaining/second entries: by construction
# rank<=0.20 entries are excluded ex-ante, verify count rather than assume.
for tag, recs in [('remaining26', recsR), ('second', recs2), ('sh600421_in_seg8', r421_M)]:
    keys = {(x['en'], x['i']) for x in recs}
    m = [y for y in rtr if (y['en'], y['i']) in keys]
    print(f"[5388 SEED-RERUN-EXCL20 {tag}] pooled_seed_trades_matching_entries={len(m)} "
          f"(entries are rank<=0.20, excluded ex-ante in rerun)")


for x in sorted(recsR, key=lambda z: (z['en'], z['i'])):
    c = seed_cnt.get((x['en'], x['i']), 0)
    if c:
        print(f"[5388 SEED-ENTRY-TRADED] en={days[x['en']]} sym={syms[x['i']]} cand_net@0.5%={_net(x):+.4f} pooled_seed_trades={c}/30")
_tradedR = [x for x in recsR if seed_cnt.get((x['en'], x['i']), 0) > 0]
print(f"[5388 SEED-TRADED-ENTRIES-SUM] n_entries={len(_tradedR)} cand_net_sum@0.5%={sum(_net(x) for x in _tradedR):+.4f} "
      f"entries={[(days[x['en']], syms[x['i']], round(_net(x),4)) for x in sorted(_tradedR, key=lambda z: (z['en'], z['i']))]} "
      f"untraded_entries={26-len(_tradedR)} untraded_cand_net_sum={sR-sum(_net(x) for x in _tradedR):+.4f}")
for tag, ii in [('second_sz002718', i2), ('sh600421', i421)]:
    ent = sorted({(y['en'], y['ex']) for y in ftr if y['i'] == ii and '2024-10-01' <= days[y['en']] <= '2024-11-30'})
    print(f"[5388 SEED-POOL-WINDOW {tag}] distinct_en_ex_2024-10-01..11-30={[(days[a], days[b], seed_cnt.get((a, ii), 0)) for a, b in ent]}")

# de-head top2 (421 + second) detailed remainder
recsD2 = [x for x in recsM if x['i'] not in (i421, i2)]
netsD2 = np.array([_net(x) for x in recsD2]); sD2 = float(netsD2.sum())
assert len(recsD2) == 22 and abs(sD2 - (-0.1046)) < 1e-3
print(f"[5388 DEHEAD2] dropped=[sh600421,{syms[i2]}] remaining_cand=22 remaining_uniq={len({x['i'] for x in recsD2})} "
      f"remaining_sum={sD2:+.4f} net_mean@0.25/0.5/1%={netsD2.mean()+0.0025:+.6f}/{netsD2.mean():+.6f}/{netsD2.mean()-0.005:+.6f} "
      f"net_med={np.median(netsD2):+.6f} win={(netsD2>0).mean():.4f} n_pos={int((netsD2>0).sum())} n_neg={int((netsD2<0).sum())} "
      f"gross_pos={netsD2[netsD2>0].sum():+.4f} gross_neg={netsD2[netsD2<0].sum():+.4f} "
      f"share_seg={sD2/sM:+.4f} share_rem={sD2/sR:+.4f} "
      f"residual_without_head2={s79-(s421M+s2):+.4f} long_without_head2={long_sum-(s421M+s2):+.4f} "
      f"weekly_t={weekly_t_recs(recsD2)[0]:+.4f} n_weeks={weekly_t_recs(recsD2)[1]}")
for tag, poss in [('pos1-3', range(0, 3)), ('pos4-6', range(3, 6)), ('pos7-9', range(6, 9))]:
    pr = [x for p in poss for x in byday[segM[p]] if x['i'] not in (i421, i2)]
    pn = np.array([_net(x) for x in pr])
    print(f"[5388 DEHEAD2 POSBUCKET {tag}] cand={len(pr)} uniq={len({x['i'] for x in pr})} "
          f"net_mean={pn.mean():+.6f} win={(pn>0).mean():.4f} sum={pn.sum():+.4f}")
print(f"[5388 DERIVED] rem_share_seg={sR/sM:.4f} second_share_rem={s2/sR:.4f} second_share_seg={s2/sM:.4f} "
      f"head2_share_seg={(s421M+s2)/sM:.4f} seg_ex_head2={sD2:+.4f} rem_ex_second={sR-s2:+.4f} "
      f"rem_pos_share_cand={(netsR>0).mean():.4f} rem_best_day_share_rem={dsR.max()/sR:.4f} "
      f"second_first_entry_pos={segM.index(recs2[0]['en'])+1} second_last_entry_pos={segM.index(recs2[-1]['en'])+1}")

# ---- 5393 audit: sz002718 first-3 trades (+0.2886) composition (cont. 5388) ----
# Question: head-2nd stock sz002718's first 3 in-segment candidates: per-trade
# composition, seed-traded entry, and contrast vs its 4th trade. Audit only;
# leave-one-out / de-heading below is arithmetic decomposition, NOT a filter.
first3 = recs2[:3]; fourth = recs2[3]
n3 = np.array([_net(x) for x in first3]); s3 = float(n3.sum())
n4th = _net(fourth)
assert syms[i2] == 'sz002718' and len(recs2) == 4 and len(first3) == 3
assert abs(s2 - 0.2738) < 1e-3 and abs(s3 - 0.2886) < 1e-3 and abs(n4th - (-0.0148)) < 1e-3
assert abs(s3 / s2 - 1.0541) < 1e-3 and abs(sR - 0.1691) < 1e-3 and abs(sM - 1.6912) < 1e-3
assert [days[x['en']] for x in recs2] == ['2024-10-30', '2024-10-31', '2024-11-01', '2024-11-04']
assert [seed_cnt.get((x['en'], x['i']), 0) for x in recs2] == [0, 30, 0, 0]
print(f"[5393 ASSERT] reproduced 5388: second={syms[i2]} n=4 sum={s2:+.4f} first3_sum={s3:+.4f} "
      f"first3_share_second={s3/s2:.4f} fourth_net={n4th:+.4f} rem26_sum={sR:+.4f} seg_sum={sM:+.4f} "
      f"seed_cnts={[seed_cnt.get((x['en'], x['i']), 0) for x in recs2]}")
wt3, nw3 = weekly_t_recs(first3)
print(f"[5393 FIRST3-TOTAL] n=3 entry_span={days[first3[0]['en']]}..{days[first3[-1]['en']]} "
      f"positions={[segM.index(x['en'])+1 for x in first3]} exit_span={days[min(x['ex'] for x in first3)]}..{days[max(x['ex'] for x in first3)]} "
      f"net_mean@0.25/0.5/1%={n3.mean()+0.0025:+.6f}/{n3.mean():+.6f}/{n3.mean()-0.005:+.6f} "
      f"net_med={np.median(n3):+.6f} win={(n3>0).mean():.4f} sum={s3:+.4f} "
      f"share_second={s3/s2:+.4f} share_rem26={s3/sR:+.4f} share_seg={s3/sM:+.4f} "
      f"share_residual79={s3/s79:+.4f} share_long={s3/long_sum:+.4f} share_zero={s3/zero_sum:+.4f} "
      f"gross_pos={n3[n3>0].sum():+.4f}(n={int((n3>0).sum())}) gross_neg={n3[n3<0].sum():+.4f}(n={int((n3<0).sum())}) "
      f"gross_abs={float(np.abs(n3).sum()):.4f} std={n3.std(ddof=1):.4f} min={n3.min():+.4f} max={n3.max():+.4f} "
      f"rank_range={min(x['rank'] for x in first3):.4f}-{max(x['rank'] for x in first3):.4f} "
      f"cap_range_yi={min(x['cap'] for x in first3)/1e8:.2f}-{max(x['cap'] for x in first3)/1e8:.2f} "
      f"weekly_t={wt3:+.4f} n_weeks={nw3}")
# per-trade detail incl. price path within holding window (P closes, en..ex)
cum3 = 0.0
for j, x in enumerate(recs2, 1):
    if j <= 3:
        cum3 += _net(x)
    seg_path = P[x['en']:x['ex']+1, x['i']]
    rel = seg_path / P[x['en'], x['i']] - 1.0
    imax = int(np.argmax(rel)); imin = int(np.argmin(rel))
    trs = [y for y in ftr if (y['en'], y['i']) == (x['en'], x['i'])]
    print(f"[5393 TRADE {j}/4{' FIRST3' if j<=3 else ' FOURTH'}] en={days[x['en']]} ex={days[x['ex']]} "
          f"hold_td={x['ex']-x['en']} seg_pos={segM.index(x['en'])+1} "
          f"P_en={P[x['en'], x['i']]:.4f} P_ex={P[x['ex'], x['i']]:.4f} gross_r={x['r']:+.6f} "
          f"net@0.25/0.5/1%={x['r']-0.0025:+.6f}/{_net(x):+.6f}/{x['r']-0.01:+.6f} "
          f"share_first3={_net(x)/s3:+.4f} share_second={_net(x)/s2:+.4f} share_rem26={_net(x)/sR:+.4f} "
          f"share_seg={_net(x)/sM:+.4f} cum_first3={cum3:+.4f} cum_share_first3={cum3/s3:.4f} "
          f"rank={x['rank']:.4f} cap_yi={x['cap']/1e8:.2f} trunc={x['trunc']} "
          f"path_max_rel={rel[imax]:+.4f}@+{imax}td/{days[x['en']+imax]} path_min_rel={rel[imin]:+.4f}@+{imin}td/{days[x['en']+imin]} "
          f"seed_trades={len(trs)}/30 seed_ex={sorted({days[y['ex']] for y in trs})} "
          f"seed_r_uniq={[round(float(v),4) for v in sorted({y['r'] for y in trs})]}")
# concentration within first3 + leave-one-out arithmetic
sn3 = np.sort(n3)
print(f"[5393 FIRST3-CONC] sorted_net={[round(float(v),4) for v in sn3]} top1_share_first3={sn3[-1]/s3:.4f} "
      f"top2_sum={sn3[-2:].sum():+.4f} top2_share_first3={sn3[-2:].sum()/s3:.4f} "
      f"HHI_abs={float(((np.abs(n3)/np.abs(n3).sum())**2).sum()):.4f} "
      f"first_over_second_ratio={n3[0]/n3[1]:.4f} second_over_third_ratio={n3[1]/n3[2]:.4f} "
      f"max_min_ratio={n3.max()/n3.min():.4f} range={n3.max()-n3.min():.4f}")
for j, x in enumerate(first3, 1):
    keep = [y for k, y in enumerate(first3, 1) if k != j]
    kn = np.array([_net(y) for y in keep])
    print(f"[5393 FIRST3-LOO drop_trade{j} {days[x['en']]}] dropped_net={_net(x):+.4f} "
          f"remaining_n=2 remaining_sum={kn.sum():+.4f} remaining_mean={kn.mean():+.6f} "
          f"remaining_share_rem26={kn.sum()/sR:+.4f} rem26_without_this_trade={sR-_net(x):+.4f}")
# holding-window overlap (non-independence of adjacent-day repeat entries)
for a in range(4):
    for b in range(a+1, 4):
        xa, xb = recs2[a], recs2[b]
        lo = max(xa['en'], xb['en']); hi = min(xa['ex'], xb['ex'])
        print(f"[5393 OVERLAP trade{a+1}-trade{b+1}] entry_gap_td={xb['en']-xa['en']} exit_gap_td={xb['ex']-xa['ex']} "
              f"overlap_td={max(0, hi-lo)} overlap_span={days[lo]}..{days[hi]} "
              f"overlap_over_hold10={max(0, hi-lo)/10:.4f}")
_lo3 = max(x['en'] for x in first3); _hi3 = min(x['ex'] for x in first3)
_lo4 = max(x['en'] for x in recs2); _hi4 = min(x['ex'] for x in recs2)
print(f"[5393 OVERLAP-COMMON] first3_common={days[_lo3]}..{days[_hi3]} common_td={_hi3-_lo3} "
      f"all4_common={days[_lo4]}..{days[_hi4]} common_td={_hi4-_lo4} "
      f"first3_union={days[first3[0]['en']]}..{days[first3[-1]['ex']]} union_td={first3[-1]['ex']-first3[0]['en']} "
      f"all4_union_td={recs2[-1]['ex']-recs2[0]['en']}")
# seed-entry mechanics per entry date, reconstructed from frozen pooled trades:
# held_before_entry = pooled trades of that seed with en<t and ex>t (ex==t exits
# are processed before entries that day in sim62); free slots = 8 - held.
for j, x in enumerate(recs2, 1):
    t = x['en']
    held_per_seed = []; same_held = 0; entered_per_seed = []
    for k in range(30):
        held = [y for y in ftr if y['seed'] == k and y['en'] < t and y['ex'] > t]
        held_per_seed.append(len(held))
        same_held += int(any(y['i'] == i2 for y in held))
        entered_per_seed.append(sum(1 for y in ftr if y['seed'] == k and y['en'] == t))
    day_cand = byday[t]
    day_pooled = [y for y in ftr if y['en'] == t]
    print(f"[5393 SEED-MECH trade{j} en={days[t]}] cand_that_day={len(day_cand)} "
          f"cand_syms={sorted(syms[y['i']] for y in day_cand)} "
          f"pooled_entries_that_day={len(day_pooled)} distinct_entries={len({(y['en'], y['i']) for y in day_pooled})} "
          f"held_before_entry_per_seed_min/med/max={min(held_per_seed)}/{float(np.median(held_per_seed)):.1f}/{max(held_per_seed)} "
          f"free_slots_per_seed_min/med/max={8-max(held_per_seed)}/{8-float(np.median(held_per_seed)):.1f}/{8-min(held_per_seed)} "
          f"seeds_holding_sz002718_before_entry={same_held}/30 "
          f"entered_per_seed_dist={dict(sorted(Counter(entered_per_seed).items()))} "
          f"this_entry_seed_trades={seed_cnt.get((t, i2), 0)}/30")
# sz002718 pooled seed entries around the segment + candidate neighbours
pool2 = sorted({(y['en'], y['ex']) for y in ftr if y['i'] == i2})
print(f"[5393 SEED-POOL-ALL sz002718] distinct_pooled_entries={len(pool2)} "
      f"entries={[(days[a], days[b], seed_cnt.get((a, i2), 0)) for a, b in pool2]}")
all2 = sorted([x for x in cands if x['i'] == i2], key=lambda z: z['en'])
pos_in_all2 = [k for k, x in enumerate(all2) if x['en'] in {y['en'] for y in recs2}]
print(f"[5393 CAND-NEIGHBOURS sz002718] all_cand_n={len(all2)} seg4_indices_1based={[k+1 for k in pos_in_all2]}")
for k, x in enumerate(all2):
    if pos_in_all2[0] - 2 <= k <= pos_in_all2[-1] + 3:
        print(f"[5393 CAND-NEIGHBOUR idx={k+1}/{len(all2)}] en={days[x['en']]} ex={days[x['ex']]} "
              f"net@0.5%={_net(x):+.4f} rank={x['rank']:.4f} cap_yi={x['cap']/1e8:.2f} "
              f"seed_trades={seed_cnt.get((x['en'], i2), 0)}/30 in_seg4={x['en'] in {y['en'] for y in recs2}}")
# entry-day context: sz002718 share of that day's rem/seg candidate sum
for j, x in enumerate(recs2, 1):
    t = x['en']
    day_rem = [y for y in byday[t] if y['i'] != i421]
    day_seg = list(byday[t])
    print(f"[5393 DAY-CTX trade{j} {days[t]} pos={segM.index(t)+1}] rem_day_n={len(day_rem)} "
          f"rem_day_sum={sum(_net(y) for y in day_rem):+.4f} this_net={_net(x):+.4f} "
          f"this_share_rem_day={_net(x)/sum(_net(y) for y in day_rem):+.4f} "
          f"seg_day_n={len(day_seg)} seg_day_sum={sum(_net(y) for y in day_seg):+.4f} "
          f"this_share_seg_day={_net(x)/sum(_net(y) for y in day_seg):+.4f} "
          f"rem_day_others={[(syms[y['i']], round(_net(y),4)) for y in sorted(day_rem, key=lambda z: -_net(z)) if y['i'] != i2]}")
# first3 vs fourth contrast + de-heading arithmetic
print(f"[5393 FIRST3-VS-FOURTH] first3_mean={n3.mean():+.6f} fourth_net={n4th:+.6f} "
      f"mean_minus_fourth={n3.mean()-n4th:+.6f} first3_sum={s3:+.4f} fourth_share_first3={n4th/s3:+.4f} "
      f"abs_fourth_over_first3={abs(n4th)/s3:.4f} second_total={s2:+.4f} "
      f"first3_rank_range={min(x['rank'] for x in first3):.4f}-{max(x['rank'] for x in first3):.4f} fourth_rank={fourth['rank']:.4f} "
      f"first3_cap_range_yi={min(x['cap'] for x in first3)/1e8:.2f}-{max(x['cap'] for x in first3)/1e8:.2f} fourth_cap_yi={fourth['cap']/1e8:.2f} "
      f"first3_seed_traded_entries={sum(1 for x in first3 if seed_cnt.get((x['en'], i2), 0)>0)}/3 "
      f"first3_pooled_seed_trades={sum(seed_cnt.get((x['en'], i2), 0) for x in first3)} "
      f"fourth_seed_trades={seed_cnt.get((fourth['en'], i2), 0)}/30 "
      f"first3_seed_traded_cand_net_sum={sum(_net(x) for x in first3 if seed_cnt.get((x['en'], i2), 0)>0):+.4f} "
      f"first3_untraded_cand_net_sum={sum(_net(x) for x in first3 if seed_cnt.get((x['en'], i2), 0)==0):+.4f}")
for tag, base_sum, base_n in [('rem26', sR, 26), ('seg34', sM, 34), ('residual79_126', s79, 126),
                              ('long327', long_sum, 327), ('zero804', zero_sum, 804)]:
    print(f"[5393 DEHEAD-FIRST3 {tag}] base_n={base_n} base_sum={base_sum:+.4f} "
          f"without_first3_n={base_n-3} without_first3_sum={base_sum-s3:+.4f} "
          f"without_first3_mean={(base_sum-s3)/(base_n-3):+.6f} first3_share_base={s3/base_sum:+.4f}")
# context layers: first3 share of sz002718 sums in each layer
for tag, pool in [('all_cand6258', cands), ('excl20', excl), ('kept80', kept),
                  ('zero_day_cand804', zero_c), ('long_ge4_cand327', grp_recs(long_idxs)),
                  ('residual79_cand126', recs79), ('maxseg34', recsM), ('rem26', recsR)]:
    sel = [x for x in pool if x['i'] == i2]
    if sel:
        sn_ = np.array([_net(x) for x in sel])
        print(f"[5393 CONTEXT {tag}] sz002718_n={len(sel)} span={days[min(x['en'] for x in sel)]}..{days[max(x['en'] for x in sel)]} "
              f"net_mean={sn_.mean():+.6f} win={(sn_>0).mean():.4f} sum={sn_.sum():+.4f} "
              f"first3_share_layer_sz_sum={s3/sn_.sum():+.4f} layer_ex_first3_sum={sn_.sum()-s3:+.4f} "
              f"layer_ex_seg4_sum={sn_.sum()-s2:+.4f}")
    else:
        print(f"[5393 CONTEXT {tag}] sz002718_n=0")
print(f"[5393 DERIVED] first3_share_rem26={s3/sR:.4f} first3_share_seg={s3/sM:.4f} "
      f"rem26_ex_first3={sR-s3:+.4f} seg_ex_first3={sM-s3:+.4f} "
      f"seed_traded_share_first3_cand_net={sum(_net(x) for x in first3 if seed_cnt.get((x['en'], i2), 0)>0)/s3:.4f} "
      f"untraded_share_first3_cand_net={sum(_net(x) for x in first3 if seed_cnt.get((x['en'], i2), 0)==0)/s3:.4f}")

print('formal_pass=0 (sz002718 first-3 composition audit only; no filter adopted, '
      'no threshold scan, no definition change, no five-line/split-half judgement, no pass claim)')
print('rolling_OOS=UNVERIFIED(not run in this item; no true OOS, paper 0/30)')
print('control_diff_t=UNVERIFIED(not computed; weekly excess vs mainboard EQW proxy only)')
