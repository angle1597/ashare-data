#!/usr/bin/env python3
"""2010 W4 最大回撤与连亏分析: 最长连亏周数/回撤修复时间/最差10周.
W4冻结同stage2004/2009: t-1涨停>=9.5%且t-2未涨停, rp60<=0.5, 主板非ST(t-1)
价>=3, t开盘/前收 in [0.96,0.97]买, t+1收盘卖(跌停/缺失顺延), 单票1万整手
比例f, 两遍式, 30种子单选; 扣0.5%往返(另报0.25/1%终值供P2表).
口径:
- 种子净值: 交易点曲线(起点1 + 每笔退出后连乘 1+f*(r-cost)); 不含持仓期日终
  MTM, 故回撤是已实现口径, 可能低估盘中/隔夜浮亏. 峰/谷/修复均在交易点上判定:
  最大回撤=谷/此前峰-1; 修复=谷后首个净值>=峰的交易点; 未修复记censored.
  时长同时报交易日差(面板索引差)与日历日差; 起点峰日期记eval首日.
- 周: ISO周(周一为周首), 按买入日en归周. 种子周收益=该周入场笔连乘-1;
  事件等权周收益=该周全部信号净收益(r-0.5%)算术均值(满仓等权假设, 非可直接
  执行组合: 同日多信号实际只能单选/分仓, 仅作事件层对照).
- 连亏周: 主口径=活跃周(有入场/有信号)序列中周收益<0的连续段(无交易周不计入
  也不打断); 敏感性=日历周序列(无交易周收益0, 打断连亏). 另报最长连亏笔数.
- 最差10周: 事件等权周收益升序前10(附逐笔明细) + 30种子各自最差周的分布.
trials=1次描述分析, 不扫参数.
"""
import json
from collections import defaultdict
from datetime import date, timedelta
import numpy as np

WORK = '/home/hatch/workspace/18w-work'; DATA = WORK + '/data'
d = np.load(f'{DATA}/cache_full5_v2.npz', allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(x) for x in d['syms']]
T, N = C.shape
b = np.load(f'{WORK}/bs_aligned_v2.npz', allow_pickle=False)
ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
print(f'inspect cache keys={d.files} O/C/H/L/V {O.shape} days {days[0]}..{days[-1]} syms {N}')
print(f'inspect bs keys={b.files} isST {ISST.shape} amt {b["amt"].shape} axes aligned OK')
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; valid = np.isfinite(C) & ~bad
LU = valid & (R >= 0.095)
yrs = np.array([int(x[:4]) for x in days]); didx = {x: i for i, x in enumerate(days)}
s = didx['2021-01-04']; e = didx['2026-11-30']

# 等权对照(同2009代理)
Rc = np.where(bad, 0.0, R)
ew_ret = np.array([np.mean(Rc[t, main & valid[t] & ~ISST[t]]) for t in range(T)])
ew_level = np.cumprod(1 + ew_ret)
print(json.dumps(dict(ew_terminal_gross=round(float(ew_level[e]/ew_level[s-1]), 4)), ensure_ascii=False))

prevC = np.vstack([Cf[:1], Cf[:-1]]); open_ratio = O / prevC
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
rp60 = (Cf - L60) / (H60 - L60)

def exit_defer(en, i, x):
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

band = {}
for t in range(s+1, e):
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    v = [int(i) for i in cand if 0.96 <= open_ratio[t, i] <= 0.97]
    if v: band[t] = v
print('W4 signals', sum(len(v) for v in band.values()), 'days', len(band))

def lot_fraction(p, cap=10000.0):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(cap // (p*100)) * 100
    return sh*p/cap if sh > 0 else 0.0

def run_seeds():
    runs = []
    for sd in range(30):
        rng = np.random.default_rng(sd); tl = []; free = s
        for en in sorted(band):
            if en < free or en >= e: continue
            idx = [i for i in band[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_defer(en, i, en+1)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x + 1
        taken = []; free2 = s
        for en, x, i in tl:
            if en < free2: continue
            f = lot_fraction(O[en, i])
            if f <= 0: continue
            taken.append(dict(en=en, ex=x, i=i, r=float(C[x, i]/O[en, i]-1),
                              f=float(f), yr=int(yrs[en])))
            free2 = x + 1
        runs.append(taken)
    return runs

runs = run_seeds()
COST = 0.005

def monday(daystr):
    dt = date.fromisoformat(daystr)
    return dt - timedelta(days=dt.weekday())

def maxdd_episode(curve, idxs):
    """curve[0]=1起点, idxs与curve等长(面板索引). 返回最大回撤段信息."""
    peak = 0; best = dict(dd=0.0, peak_k=0, trough_k=0)
    run_peak_k = 0
    for k in range(len(curve)):
        if curve[k] > curve[run_peak_k]: run_peak_k = k
        dd = curve[k]/curve[run_peak_k] - 1
        if dd < best['dd']:
            best = dict(dd=float(dd), peak_k=run_peak_k, trough_k=k)
    pk, tr = best['peak_k'], best['trough_k']
    rec = None
    for k in range(tr+1, len(curve)):
        if curve[k] >= curve[pk]: rec = k; break
    best.update(
        peak_idx=int(idxs[pk]), trough_idx=int(idxs[tr]),
        peak_date=days[idxs[pk]], trough_date=days[idxs[tr]],
        peak_val=float(curve[pk]), trough_val=float(curve[tr]),
        peak_to_trough_tdays=int(idxs[tr]-idxs[pk]),
        peak_to_trough_cdays=(date.fromisoformat(days[idxs[tr]])-date.fromisoformat(days[idxs[pk]])).days,
        recovered=rec is not None,
        recover_date=days[idxs[rec]] if rec is not None else None,
        trough_to_recover_tdays=int(idxs[rec]-idxs[tr]) if rec is not None else None,
        trough_to_recover_cdays=(date.fromisoformat(days[idxs[rec]])-date.fromisoformat(days[idxs[tr]])).days if rec is not None else None,
        peak_to_recover_tdays=int(idxs[rec]-idxs[pk]) if rec is not None else None,
        underwater_at_end_tdays=int(idxs[-1]-idxs[pk]) if rec is None else None,
    )
    return best

def longest_loss_streak(rets):
    best = cur = 0; best_end = -1
    for k, r in enumerate(rets):
        cur = cur+1 if r < 0 else 0
        if cur > best: best, best_end = cur, k
    return best, best_end

# ---- 终值(P2表) ----
for cost in (0.0025, 0.005, 0.01):
    terms = np.array([np.prod([1+t['f']*(t['r']-cost) for t in tr]) for tr in runs])
    print(json.dumps(dict(cost=cost, terminal_median=round(float(np.median(terms)), 4),
        p10=round(float(np.percentile(terms, 10)), 4), p90=round(float(np.percentile(terms, 90)), 4),
        n_trades_med=int(np.median([len(tr) for tr in runs]))), ensure_ascii=False))
terms = np.array([np.prod([1+t['f']*(t['r']-COST) for t in tr]) for tr in runs])
med_seed = int(np.argsort(terms)[15])
print(json.dumps(dict(median_seed=med_seed,
    seg21_23=round(float(np.median([np.prod([1+t['f']*(t['r']-COST) for t in tr if t['yr'] <= 2023] or [1.0]) for tr in runs])), 4),
    seg24_26=round(float(np.median([np.prod([1+t['f']*(t['r']-COST) for t in tr if t['yr'] >= 2024] or [1.0]) for tr in runs])), 4),
    yearly={y: round(float(np.median([np.prod([1+t['f']*(t['r']-COST) for t in tr if t['yr'] == y] or [1.0]) for tr in runs])), 4) for y in range(2021, 2027)}), ensure_ascii=False))

# ---- 种子层: 回撤/修复/连亏周 ----
all_mondays = []
cur = monday(days[s]); last_mon = monday(days[e-1])
while cur <= last_mon:
    all_mondays.append(cur); cur += timedelta(days=7)
seed_rows = []
for sd, tr in enumerate(runs):
    curve = np.cumprod([1.0] + [1+t['f']*(t['r']-COST) for t in tr])
    idxs = [s] + [t['ex'] for t in tr]
    ep = maxdd_episode(curve, idxs)
    wk = defaultdict(list)
    for t in tr: wk[monday(days[t['en']])].append(1+t['f']*(t['r']-COST))
    active = sorted(wk)
    wk_ret = [float(np.prod(wk[m])-1) for m in active]
    streak, send = longest_loss_streak(wk_ret)
    cal_ret = [float(np.prod(wk[m])-1) if m in wk else 0.0 for m in all_mondays]
    cal_streak, _ = longest_loss_streak(cal_ret)
    trade_streak, _ = longest_loss_streak([t['f']*(t['r']-COST) for t in tr])
    worst_wk_k = int(np.argmin(wk_ret)) if wk_ret else None
    seed_rows.append(dict(seed=sd, n=len(tr), terminal=float(terms[sd]), ep=ep,
        active_weeks=len(active), losing_weeks=int(sum(r < 0 for r in wk_ret)),
        streak_active=streak,
        streak_active_span=[str(active[send-streak+1]), str(active[send])] if streak else None,
        streak_calendar=cal_streak, streak_trades=trade_streak,
        worst_week=str(active[worst_wk_k]), worst_week_ret=float(wk_ret[worst_wk_k]),
        wk_ret=wk_ret, active=[str(m) for m in active]))

def dist(vals):
    a = np.array(vals, dtype=float)
    return dict(median=round(float(np.median(a)), 4), p10=round(float(np.percentile(a, 10)), 4),
                p90=round(float(np.percentile(a, 90)), 4),
                min=round(float(np.min(a)), 4), max=round(float(np.max(a)), 4))

print(json.dumps(dict(layer='seeds30',
    maxdd=dist([r['ep']['dd'] for r in seed_rows]),
    peak_to_trough_tdays=dist([r['ep']['peak_to_trough_tdays'] for r in seed_rows]),
    peak_to_trough_cdays=dist([r['ep']['peak_to_trough_cdays'] for r in seed_rows]),
    recovered_n=int(sum(r['ep']['recovered'] for r in seed_rows)),
    trough_to_recover_tdays=dist([r['ep']['trough_to_recover_tdays'] for r in seed_rows if r['ep']['recovered']]),
    trough_to_recover_cdays=dist([r['ep']['trough_to_recover_cdays'] for r in seed_rows if r['ep']['recovered']]),
    peak_to_recover_tdays=dist([r['ep']['peak_to_recover_tdays'] for r in seed_rows if r['ep']['recovered']]),
    streak_active_weeks=dist([r['streak_active'] for r in seed_rows]),
    streak_calendar_weeks=dist([r['streak_calendar'] for r in seed_rows]),
    streak_trades=dist([r['streak_trades'] for r in seed_rows]),
    active_weeks=dist([r['active_weeks'] for r in seed_rows]),
    losing_weeks=dist([r['losing_weeks'] for r in seed_rows]),
    worst_week_ret=dist([r['worst_week_ret'] for r in seed_rows]),
    ), ensure_ascii=False))
for tag, r in [('median_seed', seed_rows[med_seed]),
               ('worst_dd_seed', min(seed_rows, key=lambda x: x['ep']['dd'])),
               ('longest_streak_seed', max(seed_rows, key=lambda x: x['streak_active']))]:
    ep = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r['ep'].items()
          if k not in ('peak_k', 'trough_k', 'peak_idx', 'trough_idx')}
    print(json.dumps(dict(tag=tag, seed=r['seed'], n=r['n'],
        terminal=round(r['terminal'], 4), episode=ep,
        streak_active=r['streak_active'], streak_span=r['streak_active_span'],
        streak_calendar=r['streak_calendar'], streak_trades=r['streak_trades'],
        worst_week=r['worst_week'], worst_week_ret=round(r['worst_week_ret'], 4)), ensure_ascii=False))

# 种子最差周出现频次(同一周被多少种子列为最差)
freq = defaultdict(int)
for r in seed_rows: freq[r['worst_week']] += 1
print(json.dumps(dict(seed_worst_week_freq=sorted(freq.items(), key=lambda x: -x[1])[:10]), ensure_ascii=False))

# ---- 事件等权层 ----
ev_wk = defaultdict(list)   # monday -> [(en, ex, i, net)]
for t, v in band.items():
    for i in v:
        x = exit_defer(t, i, t+1)
        if x and x > t:
            ev_wk[monday(days[t])].append((t, x, i, float(C[x, i]/O[t, i]-1)-COST))
ev_active = sorted(ev_wk)
ev_wk_ret = np.array([np.mean([z[3] for z in ev_wk[m]]) for m in ev_active])
ev_curve = np.cumprod(np.concatenate([[1.0], 1+ev_wk_ret]))
# 周曲线索引: 起点s, 每周用该周最后买入日索引近似时点
ev_idxs = [s] + [max(z[0] for z in ev_wk[m]) for m in ev_active]
ev_ep = maxdd_episode(ev_curve, ev_idxs)
ev_streak, ev_send = longest_loss_streak(list(ev_wk_ret))
ev_cal = [float(np.mean([z[3] for z in ev_wk[m]])) if m in ev_wk else 0.0 for m in all_mondays]
ev_cal_streak, _ = longest_loss_streak(ev_cal)
wm_t = float(np.mean(ev_wk_ret)/(np.std(ev_wk_ret, ddof=1)/np.sqrt(len(ev_wk_ret))))
print(json.dumps(dict(layer='event_equal_weight_weekly',
    n_events=int(sum(len(v) for v in ev_wk.values())), active_weeks=len(ev_active),
    losing_weeks=int(sum(ev_wk_ret < 0)), weekly_mean=round(float(np.mean(ev_wk_ret)), 5),
    weekly_median=round(float(np.median(ev_wk_ret)), 5), weekly_t=round(wm_t, 3),
    weekly_compound_terminal=round(float(ev_curve[-1]), 4),
    maxdd=round(ev_ep['dd'], 4),
    peak_week=str(ev_active[ev_ep['peak_k']-1]) if ev_ep['peak_k'] > 0 else 'start',
    trough_week=str(ev_active[ev_ep['trough_k']-1]),
    peak_to_trough_active_weeks=int(ev_ep['trough_k']-ev_ep['peak_k']),
    peak_to_trough_cdays=ev_ep['peak_to_trough_cdays'],
    recovered=ev_ep['recovered'], recover_date=ev_ep['recover_date'],
    trough_to_recover_cdays=ev_ep['trough_to_recover_cdays'],
    streak_active=ev_streak,
    streak_span=[str(ev_active[ev_send-ev_streak+1]), str(ev_active[ev_send])] if ev_streak else None,
    streak_calendar=ev_cal_streak), ensure_ascii=False))

# ---- 全部回撤段: 已完成修复时长 + 最长水下期(含期末删失) ----
def all_episodes(curve, idxs):
    eps = []; pk = 0; tr = 0; in_dd = False
    for k in range(1, len(curve)):
        if not in_dd:
            if curve[k] >= curve[pk]: pk = k
            else: in_dd = True; tr = k
        else:
            if curve[k] < curve[tr]: tr = k
            if curve[k] >= curve[pk]:
                eps.append(dict(dd=float(curve[tr]/curve[pk]-1), pk=pk, tr=tr, rec=k,
                    peak_to_recover_tdays=int(idxs[k]-idxs[pk]),
                    trough_to_recover_tdays=int(idxs[k]-idxs[tr]),
                    peak_to_recover_cdays=(date.fromisoformat(days[idxs[k]])-date.fromisoformat(days[idxs[pk]])).days))
                pk = k; in_dd = False
    if in_dd:
        eps.append(dict(dd=float(curve[tr]/curve[pk]-1), pk=pk, tr=tr, rec=None,
            peak_to_recover_tdays=None, trough_to_recover_tdays=None,
            peak_to_recover_cdays=None,
            underwater_at_end_tdays=int(idxs[-1]-idxs[pk]),
            underwater_at_end_cdays=(date.fromisoformat(days[idxs[-1]])-date.fromisoformat(days[idxs[pk]])).days,
            peak_date=days[idxs[pk]], trough_date=days[idxs[tr]]))
    return eps

seed_eps = []
for sd, tr in enumerate(runs):
    curve = np.cumprod([1.0] + [1+t['f']*(t['r']-COST) for t in tr])
    idxs = [s] + [t['ex'] for t in tr]
    seed_eps.append(all_episodes(curve, idxs))
completed = [ep for eps in seed_eps for ep in eps if ep['rec'] is not None]
print(json.dumps(dict(layer='seeds30_all_episodes',
    episodes_per_seed=dist([len(eps) for eps in seed_eps]),
    completed_episodes_total=len(completed),
    completed_dd=dist([ep['dd'] for ep in completed]),
    completed_peak_to_recover_tdays=dist([ep['peak_to_recover_tdays'] for ep in completed]),
    completed_trough_to_recover_tdays=dist([ep['trough_to_recover_tdays'] for ep in completed]),
    completed_peak_to_recover_cdays=dist([ep['peak_to_recover_cdays'] for ep in completed]),
    longest_completed_repair_per_seed_tdays=dist(
        [max(ep['peak_to_recover_tdays'] for ep in eps if ep['rec'] is not None) for eps in seed_eps]),
    deepest_completed_dd_per_seed=dist(
        [min(ep['dd'] for ep in eps if ep['rec'] is not None) for eps in seed_eps]),
    final_underwater_seeds=int(sum(eps[-1]['rec'] is None for eps in seed_eps)),
    final_underwater_tdays=dist([eps[-1]['underwater_at_end_tdays'] for eps in seed_eps if eps[-1]['rec'] is None]),
    final_underwater_dd=dist([eps[-1]['dd'] for eps in seed_eps if eps[-1]['rec'] is None]),
    ), ensure_ascii=False))
ev_eps = all_episodes(ev_curve, ev_idxs)
ev_completed = [ep for ep in ev_eps if ep['rec'] is not None]
print(json.dumps(dict(layer='event_all_episodes', n_episodes=len(ev_eps),
    completed=len(ev_completed),
    completed_dd=dist([ep['dd'] for ep in ev_completed]),
    completed_peak_to_recover_cdays=dist([ep['peak_to_recover_cdays'] for ep in ev_completed]),
    longest_completed=dict(
        dd=round(max(ev_completed, key=lambda x: x['peak_to_recover_cdays'])['dd'], 4),
        cdays=max(ep['peak_to_recover_cdays'] for ep in ev_completed)),
    final_episode=ev_eps[-1] if ev_eps and ev_eps[-1]['rec'] is None else None),
    ensure_ascii=False))

print('WORST10_EVENT_WEEKS')
order = np.argsort(ev_wk_ret)[:10]
for rank, k in enumerate(order, 1):
    m = ev_active[k]; rows = sorted(ev_wk[m])
    print(json.dumps(dict(rank=rank, week_monday=str(m),
        week_ret=round(float(ev_wk_ret[k]), 5), n_events=len(rows),
        n_days=len(set(z[0] for z in rows)),
        cum_equity_after=round(float(ev_curve[k+1]), 4),
        events=[dict(sym=syms[i], buy=days[en], sell=days[x],
                     open_ratio=round(float(open_ratio[en, i]), 4),
                     net_ret=round(net, 5)) for en, x, i, net in rows]),
        ensure_ascii=False))
print('BEST3_EVENT_WEEKS')
for k in np.argsort(ev_wk_ret)[-3:][::-1]:
    print(json.dumps(dict(week_monday=str(ev_active[k]),
        week_ret=round(float(ev_wk_ret[k]), 5), n_events=len(ev_wk[ev_active[k]])), ensure_ascii=False))
print('DONE')
