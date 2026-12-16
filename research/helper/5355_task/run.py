#!/usr/bin/env python3
"""5355 小市值偏差剔除:剔除市值最小20%后三主线62/548/632结论是否成立(只记录事实).
市值代理口径复用5280并标注:本地无股本/市值字段,流通市值反推=
bs_aligned_v2.amt(元)/(turn_aligned_v2.turn(%)/100)=成交额/换手率,等价收盘价x流通股本,
逐日PIT非当前快照;无独立股本源交叉核对,turn仅4位小数,精确值未核实.
时点:入场前一交易日(en-1)收盘市值/截面排名(入场前已知,无前视);缺失向前<=5日取最近有限值并计数.
主口径(事前可执行):市值日当日主板截面(主板&市值有限)百分位排名<=0.20为最小20%,剔除,保留>0.20.
两种读数:(A)事后剔除=从冻结成交/事件中删最小20%看剩余净均值/周t/终值贡献份额(无替补);
(B)事前重跑=入场候选/可买事件先剔最小20%再进槽/篮子,其余冻结全同(62爆发日计数沿冻结候选数不重算,
分位宇宙不重算;548/632随机对照池同步剔最小20%),30种子0-29,成本0.25/0.5/1%.
对照口径:各主线自身池内市值20分位事后剔除(池切点含全样本信息,仅事后描述,不可事前执行).
formal_pass=0:只审计不立过滤、不改冻结、不做五线/分半判定、不报过线;新增事前格1/线共3格,历史累计试次未核实."""
import datetime as dt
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
t_ex = days.index('2025-06-30')
for code in ['sh601398', 'sh600519', 'sh600000', 'sz000001']:
    i = syms.index(code); sh = CAP[:, i] / C[:, i]; sh = sh[np.isfinite(sh)]
    print(f"CAP_SANITY {code} 2025-06-30 floatcap_yi={CAP[t_ex, i]/1e8:.1f} implied_float_shares_yi_p10/p50/p90="
          f"{np.percentile(sh,10)/1e8:.2f}/{np.percentile(sh,50)/1e8:.2f}/{np.percentile(sh,90)/1e8:.2f} n={len(sh)}")
RANK = np.full((T, N), np.nan)
for t in range(T):
    idx = np.where(main & np.isfinite(CAP[t]))[0]
    if len(idx) < 300:
        continue
    o = np.argsort(np.argsort(CAP[t, idx]))
    RANK[t, idx] = (o + 0.5) / len(idx)
# cap threshold (yi) at rank 0.20 on a few dates, for scale
for ds in ['2021-01-04', '2023-12-29', '2026-11-30']:
    t = days.index(ds); v = CAP[t][main & np.isfinite(CAP[t])]
    print(f"CAP_XSEC {ds} n_finite={len(v)} q20_yi={np.percentile(v,20)/1e8:.2f} q50_yi={np.percentile(v,50)/1e8:.2f}")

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

def annotate(recs):
    lagc = defaultdict(int); kept = []
    for x in recs:
        cap, rk, lag = cap_at(x['en'], x['i'])
        lagc[lag] += 1
        if lag is None:
            continue
        kept.append(dict(x, cap=cap, rank=rk, lag=lag))
    return kept, dict(sorted((str(k), v) for k, v in lagc.items()))

def stats(tag, recs):
    if not recs:
        print(f"  {tag} n=0"); return
    g = np.array([x['r'] for x in recs]); caps = np.array([x['cap'] for x in recs])
    rks = np.array([x['rank'] for x in recs])
    wk = defaultdict(list)
    for x in recs:
        wk[dt.date.fromisoformat(days[x['en']]).isocalendar()[:2]].append(x['r'] - 0.005)
    wser = np.array([np.mean(wk[k]) for k in sorted(wk)])
    uniq = len({(x['en'], x['i']) for x in recs})
    print(f"  {tag} n={len(recs)} uniq_en_i={uniq} cap_med_yi={np.median(caps)/1e8:.2f} rank_med={np.median(rks):.4f} "
          f"net_mean@0.25/0.5/1%={g.mean()-0.0025:+.6f}/{g.mean()-0.005:+.6f}/{g.mean()-0.01:+.6f} "
          f"net_med@0.5%={np.median(g)-0.005:+.6f} win@0.5%={(g>0.005).mean():.4f} "
          f"event_t@0.5%={tstat(g-0.005):+.4f} weekly_t@0.5%={tstat(wser):+.4f} n_weeks={len(wser)}")

def ex_post(name, recs, contrib_recs, terminals):
    kept, lagc = annotate(recs)
    ckept, _ = annotate(contrib_recs)
    tot_gain = float(np.mean(terminals) - 1.0)
    print(f"FUNNEL {name}: records={len(recs)} cap_lag_counts={lagc} classified={len(kept)} "
          f"unclassified={len(recs)-len(kept)} contrib_records={len(contrib_recs)} contrib_classified={len(ckept)}")
    print(f"[{name} EX-POST xsec rank<=0.20 excluded] terminal_frozen@0.5% med={np.median(terminals):.4f} mean_gain={tot_gain:+.4f}")
    small = [x for x in kept if x['rank'] <= 0.20]; big = [x for x in kept if x['rank'] > 0.20]
    print(f"  shares: excluded={len(small)/len(kept):.4f} kept={len(big)/len(kept):.4f}")
    stats('full   ', kept); stats('excl20 ', small); stats('kept80 ', big)
    for tag, sel in [('excl20', lambda x: x['rank'] <= 0.20), ('kept80', lambda x: x['rank'] > 0.20)]:
        cs = [x for x in ckept if sel(x)]
        cm = float(sum(x['delta'] for x in cs) / 30.0)
        print(f"  contrib {tag}: selected_pooled30={len(cs)} contrib_mean_per_seed={cm:+.4f} share_of_mean_gain={cm/tot_gain:+.4f}")
    # pool quintile对照 (ex-post only)
    caps = np.array([x['cap'] for x in kept]); cut = float(np.percentile(caps, 20))
    ps = [x for x in kept if x['cap'] <= cut]; pb = [x for x in kept if x['cap'] > cut]
    print(f"[{name} EX-POST pool-quintile对照 cut_yi={cut/1e8:.2f} excl_n={len(ps)} kept_n={len(pb)}]")
    stats('pool_excl20', ps); stats('pool_kept80', pb)
    return kept

# ================= 62 =================
src = open('/home/hatch/workspace/5200_task/run.py').read()
g62 = {}
exec(src[:src.index('# --- stratification')], g62)
o = g62['o']
assert abs(float(np.median(o['fin'][:, 1])) - 2.7307) < 5e-4
mask, traded, luS, dnS, elig, P, mret = g62['mask'], g62['traded'], g62['luS'], g62['dnS'], g62['elig'], g62['P'], g62['mret']
COSTS = [0.0025, 0.005, 0.01]

def sim62(start='2021-01-04', end='2026-11-30', excl_small=False, collect=False):
    s = days.index(next(x for x in days if x >= start)); e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None] * T; burst = 0; sigdays = 0; cand_frozen = 0; cand_kept = 0; cand_nanrank = 0
    for t in range(s, e):
        sigdays += 1
        if int(mask[t-1].sum()) > 20:
            burst += 1; continue
        idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        cand_frozen += len(idx)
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
                curves=np.array(curves), cand_frozen=cand_frozen, cand_kept=cand_kept, cand_nanrank=cand_nanrank)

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
    a = np.array([wk[k][0] for k in sorted(wk)]); b = np.array([wk[k][1] for k in sorted(wk)])
    ex = a - b
    print(f"  WEEKLY@0.5% n={len(ex)} excess_mean={ex.mean():+.6f} t={tstat(ex):+.4f} (median curve vs mainboard EQW proxy)")

base62 = sim62(collect=True)
assert np.allclose(base62['fin'], o['fin'], atol=1e-9), '62 frozen replica mismatch'
print('[62 EX-ANTE frozen replica] terminals match 5200 engine all30x3costs')
show62('62 frozen', base62); weekly_excess62(base62)
ex_post('62 burst-day', base62['trades'], base62['trades'], base62['fin'][:, 1])
filt62 = sim62(excl_small=True, collect=True)
show62('62 excl-small20 ex-ante', filt62); weekly_excess62(filt62)
for tag, kw in [('SEG 2021-23', dict(end='2023-12-29')), ('SEG 2024-26', dict(start='2024-01-02'))]:
    a = sim62(**kw); b = sim62(excl_small=True, **kw)
    print(f"[62 {tag}] frozen med@0.5%={np.median(a['fin'][:,1]):.4f} trades_med={np.median(a['ntr']):.0f} | "
          f"excl20 med@0.5%={np.median(b['fin'][:,1]):.4f} p10={np.percentile(b['fin'][:,1],10):.4f} "
          f"p90={np.percentile(b['fin'][:,1],90):.4f} trades_med={np.median(b['ntr']):.0f} cand {b['cand_frozen']}->{b['cand_kept']}")
for y in range(2021, 2027):
    kw = dict(start=f'{y}-01-01', end=min(f'{y}-12-31', '2026-11-30'))
    a = sim62(**kw); b = sim62(excl_small=True, **kw)
    print(f"[62 YEAR {y}] frozen med@0.5%={np.median(a['fin'][:,1]):.4f} | excl20 med@0.5%={np.median(b['fin'][:,1]):.4f} "
          f"trades_med {np.median(a['ntr']):.0f}->{np.median(b['ntr']):.0f}")

# ================= 548 / 632 =================
def basket_terms(basket, by, cost):
    vals, runs = [], []
    for sd in range(30):
        r = basket(by, sd); runs.append(r)
        v = 1.0
        for x in r['trades']:
            v *= 1 + x['f'] * (x['r'] - cost)
        vals.append(v)
    return np.array(vals), runs

def filter_by(by):
    out = {}; n0 = n1 = nnan = 0
    for t, lst in by.items():
        keep = []
        for x in lst:
            n0 += 1
            _, rk, lag = cap_at(x['en'], x['i'])
            if lag is None or not np.isfinite(rk):
                nnan += 1; continue
            if rk > 0.20:
                keep.append(x)
        n1 += len(keep)
        if keep:
            out[t] = keep
    return out, n0, n1, nnan

for name, path, expect_n, expect_med, expect_seg in [
        ('548 qturn-lowcold', f'{W}/548_qturn_lowcold.py', 153, 1.9259, (1.3065, 1.4433)),
        ('632 bidincseq-lowcold', f'{W}/632_bidincseq_lowcold.py', 35, 1.5274, (1.1941, 1.2830))]:
    src = open(path).read()
    gg = {}
    exec(src[:src.index('out=dict(funnel=funnel')], gg)
    by, sk = gg['build'](5)
    ev = [x for v in by.values() for x in v]
    assert len(ev) == expect_n
    basket, Cf, O = gg['basket'], gg['Cf'], gg['O']
    s_idx, e_idx = gg['s'], gg['e']
    terms, runs = basket_terms(basket, by, 0.005)
    assert abs(float(np.median(terms)) - expect_med) < 5e-4
    sel_recs = []
    for sd, r in enumerate(runs):
        cap = 1.0
        for x in r['trades']:
            delta = cap * x['f'] * (x['r'] - 0.005)
            sel_recs.append(dict(seed=sd, en=x['en'], i=x['i'], r=x['r'], delta=float(delta)))
            cap += delta
        assert abs(cap - r['terminal']) < 1e-9
    print(f"[{name} FULL frozen] events={len(ev)} days={len(by)} taken_med={np.median([len(r['trades']) for r in runs]):.0f} skips={sk}")
    ex_post(name, ev, sel_recs, terms)
    by_f, n0, n1, nnan = filter_by(by)
    ev_f = [x for v in by_f.values() for x in v]
    print(f"[{name} EX-ANTE excl-small20] events {n0}->{n1} days {len(by)}->{len(by_f)} nanrank_excluded={nnan}")
    for tag, byx in [('frozen', by), ('excl20', by_f)]:
        for c in COSTS:
            vals, rx = basket_terms(basket, byx, c)
            print(f"  {tag} cost{c*100:.2f}% med={np.median(vals):.4f} p10={np.percentile(vals,10):.4f} "
                  f"p90={np.percentile(vals,90):.4f} taken_med={np.median([len(r['trades']) for r in rx]):.0f} seeds_lt1={int((vals<1).sum())}/30")
        _, rx = basket_terms(basket, byx, 0.005)
        # daily-mark MDD @0.5% (5280 method)
        curves = []
        for r in rx:
            eq = np.ones(e_idx - s_idx + 1); cap = 1.0; pos = s_idx
            for x in r['trades']:
                en, ex, i = x['en'], x['ex'], x['i']
                eq[pos-s_idx:en-s_idx] = cap
                for t in range(en, ex):
                    eq[t-s_idx] = cap * (1 + x['f'] * (Cf[t, i] / O[en, i] - 1))
                cap *= 1 + x['f'] * (x['r'] - 0.005); eq[ex-s_idx] = cap; pos = ex + 1
            eq[pos-s_idx:] = cap; curves.append(eq)
        mdds = np.array([float((c_ / np.maximum.accumulate(c_) - 1).min()) for c_ in curves])
        print(f"  {tag} full_mdd_daily_mark@0.5% med={np.median(mdds):.4f} worst_seed={mdds.min():.4f}")
        for stag, m in [('2021-23', lambda y: y <= 2023), ('2024-26', lambda y: y >= 2024)]:
            vals = []
            for r in rx:
                v = 1.0
                for x in r['trades']:
                    if m(x['yr']):
                        v *= 1 + x['f'] * (x['r'] - 0.005)
                vals.append(v)
            print(f"  {tag} SEG {stag} med@0.5%={np.median(vals):.4f}")
        for y in range(2021, 2027):
            ev_y = [x for x in (ev if tag == 'frozen' else ev_f) if x['yr'] == y]
            vals = []
            for r in rx:
                v = 1.0
                for x in r['trades']:
                    if x['yr'] == y:
                        v *= 1 + x['f'] * (x['r'] - 0.005)
                vals.append(v)
            print(f"  {tag} YEAR {y} events={len(ev_y)} med@0.5%={np.median(vals):.4f}")
    # random control, frozen pool vs small-excluded pool (same seeds 1000+sd)
    ctrl_by = gg['control'](5)
    ctrl_f, cn0, cn1, cnnan = filter_by(ctrl_by)
    for tag, byx, med in [('frozen', ctrl_by, float(np.median(terms))),
                          ('excl20', ctrl_f, float(np.median(basket_terms(basket, by_f, 0.005)[0])))]:
        cvals = []
        for sd in range(30):
            r = basket(byx, 1000 + sd); v = 1.0
            for x in r['trades']:
                v *= 1 + x['f'] * (x['r'] - 0.005)
            cvals.append(v)
        cmed = float(np.median(cvals))
        print(f"  control {tag}: pool_events={sum(len(v) for v in byx.values())} control_med@0.5%={cmed:.4f} "
              f"increment_vs_{tag}={med-cmed:+.4f} diff_t=UNVERIFIED(not computed)")
    print(f"  control funnel events {cn0}->{cn1} nanrank_excluded={cnnan}")

print('formal_pass=0 (small-cap exclusion audit only; no filter adopted, no definition change, '
      'no five-line/split-half judgement on filtered variant, no pass claim)')
print('rolling_OOS=UNVERIFIED(not run in this item; no true OOS, paper 0/30)')
