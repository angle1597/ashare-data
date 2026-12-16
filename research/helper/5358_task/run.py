#!/usr/bin/env python3
"""5358 62小市值依赖构成审计(续5355):剔最小20%后候选6258->2076的年份/收益构成与被剔段对照.
只审计不立过滤,formal_pass=0,不改冻结,不做五线/奇偶分半判定,不报过线.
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

print('formal_pass=0 (62 small-cap dependence composition audit only; no filter adopted, no definition change, '
      'no five-line/split-half judgement, no pass claim)')
print('rolling_OOS=UNVERIFIED(not run in this item; no true OOS, paper 0/30)')
print('control_diff_t=UNVERIFIED(not computed; weekly excess vs mainboard EQW proxy only)')
