#!/usr/bin/env python3
"""902 897带仓4日存量仓逐笔构成(纸面,只描述不立规则,trials=0).

对象:897的9个极端跌停日中带仓的4日(段43:2024-04-15/16,段58:
2025-04-07/08;其余5日零仓)前一交易日收盘存量仓逐笔构成.
引擎逐字沿用897(run897.py)/869/864/858 cold_curves(候选mask[t-1]、
门above[t]同日收盘口径348错位已知、8槽持10日、入场t收盘、离场日
扣往返成本、30 seeds;锚终值2.5349/675笔/门关613),仅新增前收快照
记录,不改任何规则/参数/RNG消耗.
逐笔口径(与897一致,0.5%成本列):w_prev=前收占用槽市值/前收净值;
ret_day=P[t]/P[t-1]-1(P=cumprod(1+Rc),Rc为引擎收益,|R|>0.25置0);
contrib=w_prev*ret_day.当日离场笔另扣成本拖累cap_j/前收净值*0.5%,
gross-cost_drag与净值当日简单收益逐seed对账.剩余持有期rem_prev=
exd-(t-1)(前收距计划离场交易日数),rem_day=exd-t.零新参零搜索.
"""
import os, warnings, hashlib
warnings.filterwarnings('ignore')
import numpy as np
BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for f in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz'):
    h = hashlib.sha256(open(f'{BASE}/{f}', 'rb').read()).hexdigest()
    print(f'MANIFEST902 {f} sha256={h}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'PANEL902 {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
COSTS = np.array([0.0025, 0.005, 0.01])
print(f'WINDOW902 S={days[S]} E={days[E]} trading_days={E-S+1} analysis_days={E-S}')

# ---- 公共特征(897/869/858逐字) ----
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0., R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2); off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(off60) <= 0.2) & (pct(amt20) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m_ew = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_ew[t]].mean() if m_ew[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
ma20 = np.full(T, np.nan); _cs = np.cumsum(lvl)
ma20[19:] = (_cs[19:] - np.concatenate([[0], _cs[:-20]]))/20
above = lvl > ma20

# 897/892极端日常量:(日期,跌停家数,段号,段长,段内位,恐慌簇内位,簇长)
EXTREME = [
    ('2022-04-25', 720, 14, 22, 12, 3, 4),
    ('2022-04-26', 218, 14, 22, 13, 4, 4),
    ('2024-04-15', 258, 43, 13, 4, 1, 2),
    ('2024-04-16', 724, 43, 13, 5, 2, 2),
    ('2025-04-07', 2342, 58, 17, 7, 1, 2),
    ('2025-04-08', 130, 58, 17, 8, 2, 2),
    ('2026-07-13', 183, 75, 51, 38, 1, 1),
    ('2026-07-17', 209, 75, 51, 42, 1, 2),
    ('2026-07-20', 251, 75, 51, 43, 2, 2),
]
CARRY = [e for e in EXTREME if e[2] in (43, 58)]   # 897带仓4日
SNAP_T = {didx[e[0]]-1 for e in EXTREME}           # 9极端日前收快照日

# ---- 冷门62引擎(897逐字)+前收逐笔快照记账(不耗RNG) ----
def cold_track(nsim=30):
    cands = {}
    for t in range(S, E):
        if above[t]:
            idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
            if len(idx): cands[t] = idx
    fin = np.zeros((nsim, 3)); curves = []; ntrs = []
    occ = np.zeros((nsim, E-S)); share = np.zeros((nsim, E-S))
    nent = np.zeros((nsim, E-S)); nexit = np.zeros((nsim, E-S))
    snaps = {}   # (seed,t_prev) -> [(slot,sym_idx,ent,exd,cap05,v05,eq05)]
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((8, 3), 1/8); hold = [-1]*8
        ent = [0]*8; exd = [0]*8; eq = np.zeros((E-S+1, 3)); ntr = 0
        for t in range(S, E+1):
            nx = 0
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == E):
                    cap[j] *= (P[t, i]/P[ent[j], i]-COSTS); hold[j] = -1; ntr += 1; nx += 1
            ne = 0
            if t < E and t in cands:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    cl = [i for i in cands[t] if i not in set(h for h in hold if h >= 0)]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+10; ne += 1
            v = cap.copy()
            for j in range(8):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-S] = v.sum(0)
            if t < E:
                held = [j for j in range(8) if hold[j] >= 0]
                occ[k, t-S] = len(held)
                share[k, t-S] = float(v[held, 1].sum()/eq[t-S, 1]) if held else 0.0
                nent[k, t-S] = ne; nexit[k, t-S] = nx
                if t in SNAP_T:
                    snaps[(k, t)] = [(j, int(hold[j]), int(ent[j]), int(exd[j]),
                                      float(cap[j, 1]), float(v[j, 1]), float(eq[t-S, 1]))
                                     for j in held]
        fin[k] = eq[-1]; curves.append(eq); ntrs.append(ntr)
    return fin, np.array(curves), ntrs, occ, share, nent, nexit, snaps

fin, cur, ntr, occ, share, nent, nexit, snaps = cold_track()
med_curve = np.median(cur[:, :, 1], axis=0)
gate = above[S:E]
print(f'ANCHOR902 term_c0.250%={np.median(fin[:,0]):.4f} term_c0.500%={np.median(fin[:,1]):.4f} term_c1.000%={np.median(fin[:,2]):.4f} p10={np.percentile(fin[:,1],10):.4f} p90={np.percentile(fin[:,1],90):.4f} ntr_med={np.median(ntr):.0f} (897载3.1188/2.5349/1.6756 p10=2.1854 p90=2.9467,675笔)')
print(f'GATE902 analysis_days={E-S} open={int(gate.sum())} closed={int((~gate).sum())} share_closed_mean={share[:,~gate].mean():.4f} occ_closed_mean={occ[:,~gate].mean():.4f} share_open_mean={share[:,gate].mean():.4f} (897载613/1430,0.2628,2.1204)')
spells = []; i = 0
while i < len(gate):
    if not gate[i]:
        j = i
        while j+1 < len(gate) and not gate[j+1]: j += 1
        spells.append((i, j)); i = j+1
    else: i += 1
print(f'SPELLS902 n_closed_spells={len(spells)} total_closed_days={sum(b-a+1 for a,b in spells)} (897载78段/613日)')
logr = np.diff(np.log(cur[:, :, 1]), axis=1)

# ---- 897锚点核对:9极端日5零仓4带仓(前收口径) ----
zero_dates, carry_dates = [], []
for (dt, dn, spell, slen, pos, runpos, runlen) in EXTREME:
    t = didx[dt]; ii = t-S
    a, bnd = spells[spell-1]
    ok = (bnd-a+1 == slen) and (ii-a+1 == pos) and (not gate[ii])
    assert ok, (dt, spell, days[S+a], days[S+bnd], ii-a+1)
    sp, op = share[:, ii-1], occ[:, ii-1]
    snap_n = sum(len(snaps[(k, t-1)]) for k in range(30))
    assert snap_n == int(op.sum()), (dt, snap_n, op.sum())
    lab = 'zero' if sp.max() == 0 else 'carry'
    (zero_dates if lab == 'zero' else carry_dates).append(dt)
    print(f'ANCHOR9_902 date={dt} dn892={dn} spell={spell} pos={pos}/{slen} prevclose={days[t-1]} share_prev_mean={sp.mean():.4f} med={np.median(sp):.4f} frac_zero={float((sp==0).mean()):.4f} occ_prev_mean={op.mean():.4f} snap_positions_seedpool={snap_n} class={lab} spell_match897=PASS')
assert zero_dates == ['2022-04-25', '2022-04-26', '2026-07-13', '2026-07-17', '2026-07-20'], zero_dates
assert carry_dates == [e[0] for e in CARRY], carry_dates
print(f'ANCHOR9_902 n_extreme=9 n_zero={len(zero_dates)} n_carry={len(carry_dates)} zero_dates={zero_dates} carry_dates={carry_dates} match897=PASS')

# ---- 带仓4日逐笔构成 ----
def q(x):
    x = np.asarray(x, float)
    return (f'mean={x.mean():.6f} med={np.median(x):.6f} p10={np.percentile(x,10):.6f} '
            f'p90={np.percentile(x,90):.6f} min={x.min():.6f} max={x.max():.6f}')

all_rows = []          # dict per position-day
per_seed_day = {}      # (dt,seed) -> dict gross/drag/net/logret/share/occ/conc
for (dt, dn, spell, slen, pos, runpos, runlen) in CARRY:
    t = didx[dt]; ii = t-S
    rows = []
    for k in range(30):
        grows, drag = [], 0.0
        for (slot, i, ent, exd, cap05, v05, eq05) in snaps[(k, t-1)]:
            w = v05/eq05
            ret = P[t, i]/P[t-1, i]-1
            contrib = w*ret
            exit_today = bool(t >= exd and (traded[t, i] and not dnS[t, i] or t == E))
            if exit_today:
                drag += cap05/eq05*COSTS[1]
            r = dict(dt=dt, spell=spell, seed=k, slot=slot, sym=syms[i], idx=i,
                     entry=days[ent], planned_exit=days[exd],
                     rem_prev=exd-(t-1), rem_day=exd-t, w=w, ret=float(ret),
                     ret_raw=float(R[t, i]), contrib=float(contrib),
                     exit_today=exit_today, dn_day=bool(dnS[t, i]),
                     traded_day=bool(traded[t, i]), bad_day=bool(bad[t, i]))
            rows.append(r); grows.append(r)
        gross = sum(r['contrib'] for r in grows)
        net_simple = cur[k, ii, 1]/cur[k, ii-1, 1]-1
        ws = np.array([r['w'] for r in grows]); cs = np.array([r['contrib'] for r in grows])
        acs = np.abs(cs)
        per_seed_day[(dt, k)] = dict(
            gross=gross, drag=drag, net=float(net_simple), logret=float(logr[k, ii-1]),
            recon_err=abs(gross-drag-net_simple), occ=len(grows),
            share=float(ws.sum()) if len(ws) else 0.0,
            max_w=float(ws.max()) if len(ws) else 0.0,
            max_w_inheld=float(ws.max()/ws.sum()) if len(ws) and ws.sum() > 0 else 0.0,
            max_abscontrib=float(acs.max()) if len(acs) else 0.0,
            max_abscontrib_share=float(acs.max()/acs.sum()) if len(acs) and acs.sum() > 0 else 0.0,
            hhi_w=float(((ws/ws.sum())**2).sum()) if len(ws) and ws.sum() > 0 else 0.0,
            hhi_abscontrib=float(((acs/acs.sum())**2).sum()) if len(acs) and acs.sum() > 0 else 0.0)
    rows.sort(key=lambda r: (r['seed'], r['slot']))
    all_rows += rows
    psd = [per_seed_day[(dt, k)] for k in range(30)]
    occs = np.array([p['occ'] for p in psd], float)
    print(f'DAY902 date={dt} spell={spell} pos={pos}/{slen} dn892={dn} prevclose={days[t-1]} positions_seedpool={len(rows)} distinct_syms={len(set(r["sym"] for r in rows))} occ_per_seed_mean={occs.mean():.4f} med={np.median(occs):.4f} min={occs.min():.0f} max={occs.max():.0f} exits_day_mean={nexit[:,ii].mean():.4f} entries_day_mean={nent[:,ii].mean():.4f}')
    print(f'DAY902 date={dt} occ_hist=' + str({int(v): int((occs == v).sum()) for v in sorted(set(occs))}))
    print(f'DAY902 date={dt} share_prev {q([p["share"] for p in psd])}')
    print(f'DAY902 date={dt} gross_contrib_per_seed {q([p["gross"] for p in psd])} pooled_sum={sum(r["contrib"] for r in rows):.6f}')
    print(f'DAY902 date={dt} cost_drag_per_seed {q([p["drag"] for p in psd])} net_simple_per_seed {q([p["net"] for p in psd])} logret_per_seed {q([p["logret"] for p in psd])} recon_max_abs_err={max(p["recon_err"] for p in psd):.3e}')
    print(f'DAY902 date={dt} conc_max_w {q([p["max_w"] for p in psd])}')
    print(f'DAY902 date={dt} conc_max_w_inheld {q([p["max_w_inheld"] for p in psd])}')
    print(f'DAY902 date={dt} conc_max_abscontrib {q([p["max_abscontrib"] for p in psd])}')
    print(f'DAY902 date={dt} conc_max_abscontrib_share_of_abs {q([p["max_abscontrib_share"] for p in psd])}')
    print(f'DAY902 date={dt} conc_hhi_w_inheld {q([p["hhi_w"] for p in psd])} effN_w_mean={np.mean([1/p["hhi_w"] for p in psd]):.4f}')
    print(f'DAY902 date={dt} conc_hhi_abscontrib {q([p["hhi_abscontrib"] for p in psd])} effN_abscontrib_mean={np.mean([1/p["hhi_abscontrib"] for p in psd]):.4f}')
    neg = [r for r in rows if r['contrib'] < 0]; posr = [r for r in rows if r['contrib'] > 0]
    zer = [r for r in rows if r['contrib'] == 0]
    print(f'DAY902 date={dt} sign_split n_neg={len(neg)} n_pos={len(posr)} n_zero={len(zer)} sum_neg_pooled={sum(r["contrib"] for r in neg):.6f} sum_pos_pooled={sum(r["contrib"] for r in posr):.6f} n_dn_day={sum(r["dn_day"] for r in rows)} n_not_traded_day={sum(not r["traded_day"] for r in rows)} n_bad_day={sum(r["bad_day"] for r in rows)} n_exit_today={sum(r["exit_today"] for r in rows)}')
    print(f'DAY902 date={dt} w_per_position {q([r["w"] for r in rows])}')
    print(f'DAY902 date={dt} ret_per_position {q([r["ret"] for r in rows])}')
    print(f'DAY902 date={dt} contrib_per_position {q([r["contrib"] for r in rows])}')
    # 入场批次(=剩余持有期,一一对应)构成
    for rem in sorted(set(r['rem_prev'] for r in rows)):
        g = [r for r in rows if r['rem_prev'] == rem]
        assert len(set(r['entry'] for r in g)) == 1
        print(f'COHORT902 date={dt} entry={g[0]["entry"]} planned_exit={g[0]["planned_exit"]} rem_prev={rem} rem_day={rem-1} n={len(g)} n_share={len(g)/len(rows):.4f} distinct_syms={len(set(r["sym"] for r in g))} w_sum_pooled={sum(r["w"] for r in g):.6f} w_mean={np.mean([r["w"] for r in g]):.6f} ret_mean={np.mean([r["ret"] for r in g]):.6f} contrib_sum_pooled={sum(r["contrib"] for r in g):.6f} contrib_per_seed_mean={sum(r["contrib"] for r in g)/30:.6f} contrib_share_signed={sum(r["contrib"] for r in g)/sum(r["contrib"] for r in rows):.4f} abscontrib_share={sum(abs(r["contrib"]) for r in g)/sum(abs(r["contrib"]) for r in rows):.4f}')
    # 逐票汇总(seed池化):持有seed数/权重和/贡献和,按|贡献和|降序前10(段58仅4只全列)
    sym_agg = {}
    for r in rows:
        a = sym_agg.setdefault(r['sym'], dict(n=0, w=0.0, c=0.0, ret=r['ret'], entry=r['entry']))
        a['n'] += 1; a['w'] += r['w']; a['c'] += r['contrib']
    for sym, a in sorted(sym_agg.items(), key=lambda kv: -abs(kv[1]['c']))[:10]:
        print(f'SYM902 date={dt} sym={sym} entry={a["entry"]} n_seeds_holding={a["n"]} w_sum_pooled={a["w"]:.6f} ret_day={a["ret"]:.6f} contrib_sum_pooled={a["c"]:.6f} contrib_per_seed_mean={a["c"]/30:.6f} abs_share_day_pooled={abs(a["c"])/sum(abs(x["contrib"]) for x in rows):.6f}')
    for lab, sel in (('most_neg5', sorted(rows, key=lambda r: r['contrib'])[:5]),
                     ('top5_by_contrib', sorted(rows, key=lambda r: r['contrib'])[-5:][::-1])):
        for r in sel:
            print(f'TOP902 date={dt} {lab} seed={r["seed"]} sym={r["sym"]} entry={r["entry"]} rem_prev={r["rem_prev"]} w={r["w"]:.6f} ret={r["ret"]:.6f} contrib={r["contrib"]:.6f} abs_share_day_pooled={abs(r["contrib"])/sum(abs(x["contrib"]) for x in rows):.6f}')
    for r in rows:
        print(f'POS902 date={dt} seed={r["seed"]} slot={r["slot"]} sym={r["sym"]} entry={r["entry"]} planned_exit={r["planned_exit"]} rem_prev={r["rem_prev"]} rem_day={r["rem_day"]} w_prev={r["w"]:.6f} ret_day={r["ret"]:.6f} ret_raw={r["ret_raw"]:.6f} contrib={r["contrib"]:.6f} exit_today={int(r["exit_today"])} dn_day={int(r["dn_day"])} traded_day={int(r["traded_day"])}')

# 入场日候选池大小(解释distinct_syms;897引擎cands同式重算,只描述)
for entry in sorted(set(r['entry'] for r in all_rows)):
    t = didx[entry]
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0] if above[t] else np.array([], int)
    held = set(r['sym'] for r in all_rows if r['entry'] == entry)
    print(f'ENTRYPOOL902 entry={entry} gate_open={bool(above[t])} cand_pool_n={len(idx)} distinct_held_syms={len(held)} held_syms={sorted(held) if len(held) <= 8 else "n>8_not_listed"}')

# 相邻两日篮子连续性(同seed同票同入场日集合)
for d1, d2 in ((CARRY[0][0], CARRY[1][0]), (CARRY[2][0], CARRY[3][0])):
    s1 = set((r['seed'], r['sym'], r['entry']) for r in all_rows if r['dt'] == d1)
    s2 = set((r['seed'], r['sym'], r['entry']) for r in all_rows if r['dt'] == d2)
    print(f'CONT902 pair={d1}->{d2} n1={len(s1)} n2={len(s2)} identical_basket={s1 == s2} only_day1={len(s1-s2)} only_day2={len(s2-s1)}')

# ---- 4日汇总 ----
print(f'TOTAL902 position_days_seedpool={len(all_rows)} distinct_trades_seed_sym_entry={len(set((r["seed"],r["sym"],r["entry"]) for r in all_rows))} distinct_syms_union={len(set(r["sym"] for r in all_rows))}')
for spell in (43, 58):
    g = [r for r in all_rows if r['spell'] == spell]
    print(f'TOTAL902 spell={spell} position_days={len(g)} distinct_trades={len(set((r["seed"],r["sym"],r["entry"]) for r in g))} distinct_syms={len(set(r["sym"] for r in g))} contrib_sum_pooled={sum(r["contrib"] for r in g):.6f}')
for lab, dts in (('spell43_pair', [CARRY[0][0], CARRY[1][0]]),
                 ('spell58_pair', [CARRY[2][0], CARRY[3][0]]),
                 ('carry4', [e[0] for e in CARRY])):
    gross_ps = [sum(per_seed_day[(dt, k)]['gross'] for dt in dts) for k in range(30)]
    net_ps = [sum(per_seed_day[(dt, k)]['net'] for dt in dts) for k in range(30)]
    log_ps = [sum(per_seed_day[(dt, k)]['logret'] for dt in dts) for k in range(30)]
    comp_ps = [float(np.prod([1+per_seed_day[(dt, k)]['net'] for dt in dts])-1) for k in range(30)]
    print(f'TOTAL902 {lab} gross_sum_per_seed {q(gross_ps)}')
    print(f'TOTAL902 {lab} net_simple_sum_per_seed {q(net_ps)} logret_sum_per_seed {q(log_ps)} compounded_4day_only_per_seed {q(comp_ps)}')
    if lab == 'carry4':
        share43 = [sum(per_seed_day[(dt, k)]['gross'] for dt in dts[:2]) /
                   sum(per_seed_day[(dt, k)]['gross'] for dt in dts) for k in range(30)]
        print(f'TOTAL902 carry4 spell43_share_of_gross_per_seed {q(share43)}')
        maxshare_ps = []
        for k in range(30):
            cs = [abs(r['contrib']) for r in all_rows if r['seed'] == k]
            maxshare_ps.append(max(cs)/sum(cs))
        print(f'TOTAL902 carry4 per_seed_max_single_abscontrib_share_of_own_abs {q(maxshare_ps)}')
abs_all = sorted((abs(r['contrib']) for r in all_rows), reverse=True)
print(f'TOTAL902 pooled_abscontrib_sum={sum(abs_all):.6f} pooled_signed_sum={sum(r["contrib"] for r in all_rows):.6f} largest_single_abs={abs_all[0]:.6f} largest_share_pooled_abs={abs_all[0]/sum(abs_all):.6f} top5_share_pooled_abs={sum(abs_all[:5])/sum(abs_all):.6f} top10_share_pooled_abs={sum(abs_all[:10])/sum(abs_all):.6f} hhi_pooled_abscontrib={sum((a/sum(abs_all))**2 for a in abs_all):.6f}')
big = max(all_rows, key=lambda r: abs(r['contrib']))
print(f'TOTAL902 largest_single_row date={big["dt"]} seed={big["seed"]} sym={big["sym"]} entry={big["entry"]} rem_prev={big["rem_prev"]} w={big["w"]:.6f} ret={big["ret"]:.6f} contrib={big["contrib"]:.6f}')
print(f'TOTAL902 w_per_position_all4 {q([r["w"] for r in all_rows])}')
print(f'TOTAL902 contrib_per_position_all4 {q([r["contrib"] for r in all_rows])}')
for rem in sorted(set(r['rem_prev'] for r in all_rows)):
    g = [r for r in all_rows if r['rem_prev'] == rem]
    print(f'COHORT902 all4 rem_prev={rem} n={len(g)} n_share={len(g)/len(all_rows):.4f} entries={sorted(set(r["entry"] for r in g))} w_mean={np.mean([r["w"] for r in g]):.6f} contrib_sum_pooled={sum(r["contrib"] for r in g):.6f} abscontrib_share={sum(abs(r["contrib"]) for r in g)/sum(abs(r["contrib"]) for r in all_rows):.4f}')
# P2辅助(897同口径)
dts = days[S:E+1]
i23 = max(i for i, x in enumerate(dts) if x <= '2023-12-29'); i24 = min(i for i, x in enumerate(dts) if x >= '2024-01-02')
yr = {}
for y in range(2021, 2027):
    idx = [i for i, x in enumerate(dts) if x[:4] == str(y)]
    yr[y] = round(float(med_curve[idx[-1]]/(med_curve[idx[0]-1] if idx[0] > 0 else 1.0)-1), 4)
mdd = float((med_curve/np.maximum.accumulate(med_curve)-1).min())
print(f'LINE902 mdd_medcurve={mdd:.4f} seg21-23={med_curve[i23]/med_curve[0]:.4f} seg24-26={med_curve[-1]/med_curve[i24-1]:.4f} yr_ret={yr}')
print('TRIALS902 trials=0 零新参零参数搜索;纯描述统计,只描述不立规则;极端日清单抄897/892,引擎逐字沿897,仅加前收快照')
print('NOTE902 paper only;w_prev=前收占用槽市值/前收净值(0.5%列),contrib=w_prev*ret_day,ret_day=P[t]/P[t-1]-1(引擎Rc口径,|R|>0.25置0);gross-cost_drag=净值当日简单收益逐seed对账;rem_prev=exd-(t-1);seed池化非独立,相邻两日为同一篮子重复计position-days;门above[t]同日收盘口径(348错位已知,lag1差未核实);滑点未核实;892跌停家数本项未复算')
print('DONE902')
