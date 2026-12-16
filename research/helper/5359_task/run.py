#!/usr/bin/env python3
"""5359 62未恢复回撤段构成审计(续5351):2026-02-25峰后持仓事件与逐种子未恢复16/30构成,只审计.
口径复用5351/5200冻结:62 T信号T+1收盘买,8槽,持10日,候选>20爆发日不进槽,30种子0-29,
@0.5%主读数(逐笔净=r-0.005);中位曲线=30种子日盯市逐日中位;回撤段=峰(历史新高)->谷->
首次回到>=峰值,未回到记未恢复(截至2026-11-30).本项新试验0,不调参、不立过滤、不改冻结.
明细复刻:同5200 run()逻辑逐字复跑并多记槽位资本/峰谷持仓快照,断言终值/曲线/逐笔数与原引擎一致;
槽位盈亏增量=cap_exit-cap_entry(@0.5%,初始权益=1单位),峰后剩余盈亏=cap_exit-cap_entry*P[峰]/P[入场].
formal_pass=0."""
import datetime as dt
import numpy as np
from collections import Counter, defaultdict

COSTS = [0.0025, 0.005, 0.01]
COST = 0.005

def episodes(curve):
    curve = np.asarray(curve, float); eps = []
    peak_i, peak_v = 0, curve[0]; trough_i, trough_v = 0, curve[0]
    for i in range(1, len(curve)):
        if curve[i] >= peak_v:
            if trough_v < peak_v:
                eps.append(dict(peak=peak_i, peak_v=peak_v, trough=trough_i, trough_v=trough_v,
                                rec=i, depth=trough_v / peak_v - 1))
            peak_i, peak_v = i, curve[i]; trough_i, trough_v = i, curve[i]
        elif curve[i] < trough_v:
            trough_i, trough_v = i, curve[i]
    if trough_v < peak_v:
        eps.append(dict(peak=peak_i, peak_v=peak_v, trough=trough_i, trough_v=trough_v,
                        rec=None, depth=trough_v / peak_v - 1))
    return eps

def weekly_t(x):
    x = np.asarray(x, float); return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))

def q(a, p): return float(np.percentile(np.asarray(a, float), p))
def med(a): return float(np.median(np.asarray(a, float)))

# ---------- 冻结引擎(5200,同5351截取方式) ----------
src = open('/home/hatch/workspace/5200_task/run.py').read()
cut = src.index('o=run(curve=True')
g = {}; exec(src[:cut], g)
run, days, syms, mret = g['run'], g['days'], g['syms'], g['mret']
mask, traded, luS, dnS, elig, P = g['mask'], g['traded'], g['luS'], g['dnS'], g['elig'], g['P']
o = run(curve=True, collect=True)
assert abs(med(o['fin'][:, 1]) - 2.7307) < 5e-4, "62 replica fail"
s, e = o['s'], o['e']; ddates = days[s:e + 1]
curves = o['curves'][:, :, 1]                      # (30,T) @0.5%
medcurve = np.median(curves, axis=0)
eps = episodes(medcurve); worst = min(eps, key=lambda x: x['depth'])
peak_r, trough_r = worst['peak'], worst['trough']
peak_g, trough_g = s + peak_r, s + trough_r
assert ddates[peak_r] == '2026-02-25' and ddates[trough_r] == '2026-07-22' and worst['rec'] is None
print(f"[62 FULL] terminal_med@0.25/0.5/1%=" + "/".join(f"{med(o['fin'][:,ci]):.4f}" for ci in range(3)) +
      f" p10@0.5%={q(o['fin'][:,1],10):.4f} p90@0.5%={q(o['fin'][:,1],90):.4f} trades_med={med(o['ntr']):.0f} days={len(ddates)} {ddates[0]}..{ddates[-1]}")
print(f"[MEDCURVE MAXDD] depth={worst['depth']:.4f} peak={ddates[peak_r]}({worst['peak_v']:.4f}) "
      f"trough={ddates[trough_r]}({worst['trough_v']:.4f}) recovery=UNRECOVERED(asof {ddates[-1]}) "
      f"peak2trough_td={trough_r-peak_r} underwater_td={len(ddates)-1-peak_r} "
      f"trough2end_ret={medcurve[-1]/medcurve[trough_r]-1:+.4f} current_dd={medcurve[-1]/worst['peak_v']-1:.4f} end_val={medcurve[-1]:.4f}")

# ---------- 明细复刻(同run逻辑+槽位资本/快照),断言一致 ----------
cands = [None] * len(days); burst = 0; sigdays = 0; cand_cnt = {}
for t in range(s, e):
    sigdays += 1; cand_cnt[t] = int(mask[t - 1].sum())
    if cand_cnt[t] > 20: burst += 1; continue
    idx = np.where(mask[t - 1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx): cands[t] = idx
snap_days = {peak_g: 'peak', trough_g: 'trough', e: 'end'}
trades = []          # dict(seed,slot,ent,ex,i,r,cap_in,cap_out)
snaps = defaultdict(list)   # tag -> (seed,slot,i,ent,exd,cap05,mark_ratio)
occup = np.zeros((30, e - s + 1), int)
fin2 = np.zeros((30, 3)); curves2 = []
for k in range(30):
    rng = np.random.default_rng(k); cap = np.full((8, 3), 1 / 8)
    hold = [-1] * 8; ent = [0] * 8; exd = [0] * 8; cap_in = [0.0] * 8
    eq = np.zeros((e - s + 1, 3))
    for t in range(s, e + 1):
        for j in range(8):
            i = hold[j]
            if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                r = P[t, i] / P[ent[j], i] - 1
                cap_out = cap[j, 1] * (1 + r - COST)
                trades.append(dict(seed=k, slot=j, ent=ent[j], ex=t, i=int(i), r=float(r),
                                   cap_in=float(cap_in[j]), cap_out=float(cap_out)))
                cap[j] *= (1 + r - np.array(COSTS)); hold[j] = -1
        if t < e and cands[t] is not None:
            free = [j for j in range(8) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0); cl = [i for i in cands[t] if i not in held]
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10; cap_in[j] = cap[j, 1]
        occup[k, t - s] = sum(1 for h in hold if h >= 0)
        if t in snap_days:
            for j in range(8):
                i = hold[j]
                if i >= 0:
                    snaps[snap_days[t]].append(dict(seed=k, slot=j, i=int(i), ent=ent[j], exd=exd[j],
                                                    cap05=float(cap[j, 1]), mark=float(P[t, i] / P[ent[j], i])))
        v = cap.copy()
        for j in range(8):
            i = hold[j]
            if i >= 0: v[j] = cap[j] * P[t, i] / P[ent[j], i]
        eq[t - s] = v.sum(0)
    fin2[k] = eq[-1]; curves2.append(eq[:, 1])
assert np.allclose(fin2, o['fin'], atol=1e-12) and np.allclose(np.array(curves2), curves, atol=1e-12)
assert len(trades) == len(o['trades']) == int(o['ntr'].sum())
print(f"[REPLICA_DETAIL] fin/curves/trades identical to 5200 engine: trades_pooled={len(trades)} burst_days={burst}/{sigdays}")

# ---------- 峰后持仓事件构成 ----------
def net(x): return x['r'] - COST
def pnl(x): return x['cap_out'] - x['cap_in']
def stat(tag, sel):
    if not sel:
        print(f"[{tag}] n=0"); return
    nets = np.array([net(x) for x in sel])
    per_seed_n = [sum(1 for x in sel if x['seed'] == k) for k in range(30)]
    per_seed_pnl = [sum(pnl(x) for x in sel if x['seed'] == k) for k in range(30)]
    w = min(sel, key=net); b = max(sel, key=net)
    dur = np.array([x['ex'] - x['ent'] for x in sel])
    print(f"[{tag}] n_pooled={len(sel)} per_seed_n med={med(per_seed_n):.1f} min={min(per_seed_n)} max={max(per_seed_n)} "
          f"distinct_syms={len(set(x['i'] for x in sel))} net_mean={nets.mean():+.4f} net_med={med(nets):+.4f} "
          f"p10={q(nets,10):+.4f} p90={q(nets,90):+.4f} win={(nets>0).mean():.4f} share<=-0.10={(nets<=-0.10).mean():.4f} "
          f"share>=+0.10={(nets>=0.10).mean():.4f} slot_pnl_per_seed med={med(per_seed_pnl):+.4f} min={min(per_seed_pnl):+.4f} max={max(per_seed_pnl):+.4f} "
          f"dur_td med={med(dur):.1f} max={dur.max()} share_dur>10={(dur>10).mean():.4f}")
    print(f"[{tag} EXTREMES] worst {syms[w['i']]} seed{w['seed']} ent={days[w['ent']]} ex={days[w['ex']]} net={net(w):+.4f} | "
          f"best {syms[b['i']]} seed{b['seed']} ent={days[b['ent']]} ex={days[b['ex']]} net={net(b):+.4f}")

at_peak = [x for x in trades if x['ent'] <= peak_g < x['ex']]
entered_pt = [x for x in trades if peak_g < x['ent'] <= trough_g]
entered_te = [x for x in trades if trough_g < x['ent'] <= e]
entered_post = entered_pt + entered_te
exited_pt = [x for x in trades if peak_g < x['ex'] <= trough_g]
exited_te = [x for x in trades if trough_g < x['ex'] <= e]
stat("AT_PEAK_HOLDINGS ent<=peak<ex (full-trade net)", at_peak)
# 峰时持仓的峰后剩余收益/盈亏(剔除峰前已实现浮盈)
rem = np.array([x['cap_out'] - x['cap_in'] * P[peak_g, x['i']] / P[x['ent'], x['i']] for x in at_peak])
rem_ret = np.array([P[x['ex'], x['i']] / P[peak_g, x['i']] - 1 for x in at_peak])
rem_seed = [sum(rem[n] for n, x in enumerate(at_peak) if x['seed'] == k) for k in range(30)]
print(f"[AT_PEAK_REMAINING] n={len(at_peak)} gross_ret_peak2exit mean={rem_ret.mean():+.4f} med={med(rem_ret):+.4f} "
      f"win_gross={(rem_ret>0).mean():.4f} remaining_pnl_per_seed med={med(rem_seed):+.4f} min={min(rem_seed):+.4f} max={max(rem_seed):+.4f} "
      f"exit_by_trough_share={np.mean([x['ex']<=trough_g for x in at_peak]):.4f} ex_dates {days[min(x['ex'] for x in at_peak)]}..{days[max(x['ex'] for x in at_peak)]}")
stat("ENTERED peak<ent<=trough", entered_pt)
stat("ENTERED trough<ent<=end", entered_te)
stat("ENTERED post-peak all", entered_post)
stat("EXITED peak<ex<=trough", exited_pt)
stat("EXITED trough<ex<=end", exited_te)

# 入场月度队列(峰后)
print("[ENTRY_MONTH post-peak] month n_pooled per_seed_n_med net_mean net_med win slot_pnl_per_seed_med")
for ym in sorted(set(days[x['ent']][:7] for x in entered_post)):
    sel = [x for x in entered_post if days[x['ent']][:7] == ym]
    nets = np.array([net(x) for x in sel])
    print(f"  {ym} n={len(sel)} per_seed_med={med([sum(1 for x in sel if x['seed']==k) for k in range(30)]):.1f} "
          f"net_mean={nets.mean():+.4f} net_med={med(nets):+.4f} win={(nets>0).mean():.4f} "
          f"pnl_seed_med={med([sum(pnl(x) for x in sel if x['seed']==k) for k in range(30)]):+.4f}")
# 重复入场构成(峰后,池化与逐种子)
cnt = Counter(x['i'] for x in entered_post)
top = cnt.most_common(5)
print(f"[REPEAT post-peak] distinct={len(cnt)} trades={len(entered_post)} syms_entered>=10x_pooled={sum(1 for v in cnt.values() if v>=10)} "
      f"max_pooled_entries={top[0][1]} top5=" + ",".join(f"{syms[i]}:{c}" for i, c in top) +
      f" per_seed_distinct_med={med([len(set(x['i'] for x in entered_post if x['seed']==k)) for k in range(30)]):.1f} "
      f"per_seed_trades_med={med([sum(1 for x in entered_post if x['seed']==k) for k in range(30)]):.1f}")
# 峰/谷快照与占用/候选供给
for tag, gg_ in [('peak', peak_g), ('trough', trough_g)]:
    sn = snaps[tag]; marks = np.array([x['mark'] - 1 for x in sn])
    ages = np.array([gg_ - x['ent'] for x in sn])
    print(f"[SNAPSHOT {tag} {days[gg_]}] holdings_pooled={len(sn)} per_seed={len(sn)/30:.2f} distinct_syms={len(set(x['i'] for x in sn))} "
          f"mark_ret_since_entry mean={marks.mean():+.4f} med={med(marks):+.4f} win={(marks>0).mean():.4f} age_td med={med(ages):.1f} max={ages.max()}")
for tag, a, b in [('peak2trough', peak_r, trough_r), ('trough2end', trough_r, len(ddates) - 1),
                  ('post_peak', peak_r, len(ddates) - 1), ('pre_peak_2025', ddates.index('2025-01-02'), peak_r)]:
    occ = occup[:, a:b + 1]
    days_g = range(s + a, min(s + b, e - 1) + 1)
    bshare = np.mean([cand_cnt[t] > 20 for t in days_g]) if len(list(days_g)) else float('nan')
    print(f"[OCCUPANCY {tag}] td={b-a+1} mean_slots_filled={occ.mean():.4f} share_seed_days_full8={(occ==8).mean():.4f} "
          f"share_seed_days_<8={(occ<8).mean():.4f} burst_signal_day_share={bshare:.4f} cand_cnt_med={med([cand_cnt[t] for t in range(s+a, min(s+b, e-1)+1)]):.1f}")

# ---------- 逐种子未恢复16/30构成 ----------
rows = []
for k in range(30):
    c = curves[k]; se = episodes(c); w = min(se, key=lambda x: x['depth'])
    post = [x for x in entered_post if x['seed'] == k]
    rows.append(dict(seed=k, depth=w['depth'], peak=ddates[w['peak']], trough=ddates[w['trough']],
                     rec=ddates[w['rec']] if w['rec'] is not None else None,
                     uw=(w['rec'] if w['rec'] is not None else len(c) - 1) - w['peak'],
                     cur_dd=c[-1] / c.max() - 1, term=c[-1], at_peak=c[peak_r],
                     ret_pt=c[trough_r] / c[peak_r] - 1, ret_te=c[-1] / c[trough_r] - 1,
                     ret_pe=c[-1] / c[peak_r] - 1, n_post=len(post),
                     net_mean_post=np.mean([net(x) for x in post]) if post else float('nan'),
                     pnl_post=sum(pnl(x) for x in post),
                     worst_post=min([net(x) for x in post]) if post else float('nan')))
unrec = [r for r in rows if r['rec'] is None]; recd = [r for r in rows if r['rec'] is not None]
print(f"[PERSEED_MAXDD] unrecovered={len(unrec)}/30 recovered={len(recd)}/30 depth_med={med([r['depth'] for r in rows]):.4f} "
      f"p10={q([r['depth'] for r in rows],10):.4f} p90={q([r['depth'] for r in rows],90):.4f} worst={min(r['depth'] for r in rows):.4f}")
for r in rows:
    print(f"[SEED {r['seed']:02d}] maxdd={r['depth']:.4f} peak={r['peak']} trough={r['trough']} "
          f"recovery={r['rec'] or 'UNRECOVERED'} underwater_td={r['uw']} current_dd={r['cur_dd']:.4f} terminal={r['term']:.4f} "
          f"val@2026-02-25={r['at_peak']:.4f} ret_peak2trough={r['ret_pt']:+.4f} ret_trough2end={r['ret_te']:+.4f} ret_peak2end={r['ret_pe']:+.4f} "
          f"postpeak_entries={r['n_post']} postpeak_net_mean={r['net_mean_post']:+.4f} postpeak_slot_pnl={r['pnl_post']:+.4f} worst_postpeak_net={r['worst_post']:+.4f}")
for tag, grp in [('UNRECOVERED', unrec), ('RECOVERED', recd)]:
    print(f"[GROUP {tag}] n={len(grp)} seeds={','.join(str(r['seed']) for r in grp)}")
    print(f"[{tag} PEAK_DATES] " + " ".join(f"{d}:{c}" for d, c in sorted(Counter(r['peak'] for r in grp).items())))
    print(f"[{tag} TROUGH_MONTHS] " + " ".join(f"{d}:{c}" for d, c in sorted(Counter(r['trough'][:7] for r in grp).items())))
    for f in ['depth', 'uw', 'cur_dd', 'term', 'at_peak', 'ret_pt', 'ret_te', 'ret_pe', 'n_post', 'net_mean_post', 'pnl_post', 'worst_post']:
        v = [r[f] for r in grp]
        print(f"[{tag} {f}] med={med(v):+.4f} min={min(v):+.4f} max={max(v):+.4f}")
    print(f"[{tag} FLAGS] maxdd_peak_is_2026-02-25={sum(1 for r in grp if r['peak']=='2026-02-25')}/{len(grp)} "
          f"maxdd_peak_in_2026={sum(1 for r in grp if r['peak'][:4]=='2026')}/{len(grp)} "
          f"current_dd<=-0.20={sum(1 for r in grp if r['cur_dd']<=-0.20)}/{len(grp)} "
          f"ret_peak2end>0={sum(1 for r in grp if r['ret_pe']>0)}/{len(grp)} "
          f"maxdd_equals_current_dd={sum(1 for r in grp if abs(r['depth']-r['cur_dd'])<1e-9)}/{len(grp)}")

cur_eps = [episodes(curves[k])[-1] for k in range(30)]
print(f"[CURRENT_EPISODE all30] current_dd<0 seeds={sum(1 for r in rows if r['cur_dd']<0)}/30 "
      f"ret_2026-02-25_to_end>0 seeds={sum(1 for r in rows if r['ret_pe']>0)}/30 "
      f"(seed{','.join(str(r['seed']) for r in rows if r['ret_pe']>0)}) "
      f"current_episode_unrecovered={sum(1 for e_ in cur_eps if e_['rec'] is None)}/30")
print("[CURRENT_EPISODE_PEAK_MONTHS] " + " ".join(
    f"{d}:{c}" for d, c in sorted(Counter(ddates[e_['peak']][:7] for e_ in cur_eps).items())))

# ---------- P2 支撑读数(同5351口径) ----------
lr = np.diff(np.log(medcurve)); br = mret[s + 1:e + 1]; wk = {}
for i, x in enumerate(ddates[1:]):
    key = dt.date.fromisoformat(x).isocalendar()[:2]
    wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[i]; wk[key][1] += br[i]
ex = np.array([wk[k][0] - wk[k][1] for k in sorted(wk)])
print(f"[62 WEEKLY] weeks={len(ex)} excess_t_vs_EQW={weekly_t(ex):+.4f}")
for tag, kw in [("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))]:
    oo = run(**kw); print(f"[62 SEG {tag}] med@0.5%={med(oo['fin'][:,1]):.4f} trades_med={med(oo['ntr']):.0f}")
for y in range(2021, 2027):
    oo = run(start=f"{y}-01-01", end=min(f"{y}-12-31", "2026-11-30"))
    print(f"[62 YEAR {y} restart] med@0.5%={med(oo['fin'][:,1]):.4f} mdd_med@0.5%={med(oo['mdd'][:,1]):.4f} trades_med={med(oo['ntr']):.0f}")
print("rolling_OOS=UNVERIFIED(not run in this item; no true OOS, paper HOLD 0/30)")
print("formal_pass=0 (unrecovered-drawdown composition audit only; no pass claim, frozen unchanged, paper HOLD 0/30)")
print("DONE 5359")
