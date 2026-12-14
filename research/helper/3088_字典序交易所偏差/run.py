#!/usr/bin/env python3
"""3088 冷门字典序选股交易所偏差归因 (只归因不改选股): paper only.
引擎逐字复用3081 (粗复权, 爆发日=信号日候选>20不进槽, 字典序确定性选股,
8槽等权持10日, 成本0.5%, T+1收盘买/持10日收盘卖/封跌停停牌顺延).
先复现3081: 字典序终值2.3442、入场sh占比0.7152 (n=913); 随机30种子
终值中位2.7307、入场sh占比中位0.5720 (assert, 不过停下).
归因分解 (全部描述性, 不试新排序/不扫阈值, 试验计数=0个新配置):
 A) 候选池 (信号日候选 / 非爆发信号候选 / 入场日可用候选) vs 入场构成, 逐年.
 B) 入场已平仓笔逐笔净收益 sh vs sz (均值/中位/胜率, 逐年).
 C) Oaxaca-Blinder 两项分解, 按入场笔等权近似 (非组合复利精确分解):
    mu_det - mu_ref = sum_g (w_det,g - w_ref,g)*mu_ref,g   [构成效应]
                    + sum_g w_det,g*(mu_det,g - mu_ref,g) [组内效应]
    ref1=随机30种子池化入场笔; ref2=入场日可用候选假想前向收益池.
 D) 候选未入场者假想前向收益 (同入场日收盘买/持10日收盘卖/顺延/扣0.5%),
    按 sh/sz 与 入场/未入场 对照; 期末10日内未到期者剔除并计数.
 E) cap加权损益按交易所精确会计分解 (已平仓+期末未平仓浮动 = 终值-1, assert).
formal_pass=0 (归因项, 不作过线判定).
"""
import sys, os, math, time
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np, pathlib
t0 = time.time()
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy(); isST = bs['isST']
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
is_sh = np.array([s.startswith('sh') for s in syms])

# ---------- 冷门引擎信号层 (3061/3081 verbatim) ----------
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P_coarse = np.cumprod(1+Rc, axis=0)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} cand_total={int(cn.sum())}")

# ---------- 组合引擎 (3081 verbatim) ----------
def cand_lists(s_, e_, univ=None, random=False, skip_burst=False):
    out = {}
    for t in range(s_, e_):
        if skip_burst and int(mask[t-1].sum()) > 20: continue
        mm = (elig[t] & traded[t] & ~luS[t]) if random else (mask[t-1] & traded[t] & elig[t] & ~luS[t])
        if univ is not None: mm = mm & univ
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Pmat, record=False, deterministic=False):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    cap_ent = np.zeros(K)
    eq = np.zeros(e_-s_+1); trades = []; picks_log = []
    for t in range(s_, e_+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                r = Pmat[t, i]/Pmat[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
                trades.append((ent[j], t, int(i), r, r-cost, cap_ent[j]))
        if t < e_ and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            pick = []
            if free and cl:
                if deterministic:
                    pick = sorted(cl, key=lambda i: syms[i])[:len(free)]
                else:
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; cap_ent[j] = cap[j]
            if record:
                picks_log.append((t, len(cands[t]), len(cl), len(free), len(pick),
                                  tuple(int(i) for i in pick), tuple(sorted(int(h) for h in held))))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Pmat[t, hold[j]]/Pmat[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    open_pos = [(int(ent[j]), int(hold[j]), float(cap_ent[j]),
                 float(Pmat[e_, hold[j]]/Pmat[ent[j], hold[j]]-1))
                for j in range(K) if hold[j] >= 0]
    return eq, trades, picks_log, open_pos

cand_v = cand_lists(s, e, skip_burst=True)
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
print(f"BURST_DAYS n={len(burst_sig)}/{len(sig)} cand_on_burst={int(sum(int(mask[t].sum()) for t in burst_sig))}")

# ---------- 复现3081 ----------
eq, trades, log, open_pos = run(0, 0.005, s, e, cand_v, P_coarse, record=True, deterministic=True)
term = float(eq[-1]); dd = float(np.min(eq/np.maximum.accumulate(eq)-1))
entries = [(x[0], x[2]) for x in trades] + [(x[0], x[1]) for x in open_pos]  # (入场日, 股)
sh_share = float(np.mean([is_sh[i] for _, i in entries]))
print(f"DET_FULL term={term:.4f} dd={dd:.4f} trades={len(trades)} open_at_end={len(open_pos)} entries={len(entries)} entry_sh_share={sh_share:.4f} target_term=2.3442 target_sh=0.7152 target_n=913")
assert abs(term - 2.3442) < 0.00005 and abs(sh_share - 0.7152) < 0.00005 and len(entries) == 913, "3081 replica failed, stop"

rnd_terms, rnd_sh_median_list, rnd_trades_all = [], [], []
for sd in range(30):
    eqr, trr, _, opr = run(sd, 0.005, s, e, cand_v, P_coarse)
    rnd_terms.append(float(eqr[-1]))
    ent_r = [(x[0], x[2]) for x in trr] + [(x[0], x[1]) for x in opr]
    rnd_sh_median_list.append(float(np.mean([is_sh[i] for _, i in ent_r])))
    rnd_trades_all.extend(trr)  # 已平仓笔池化
rnd_med = float(np.median(rnd_terms)); rnd_sh_med = float(np.median(rnd_sh_median_list))
print(f"RANDOM30 term_median={rnd_med:.4f} entry_sh_share_median={rnd_sh_med:.4f} pooled_closed_trades={len(rnd_trades_all)} target_med=2.7307 target_sh_med=0.5720")
assert abs(rnd_med - 2.7307) < 0.00005 and abs(rnd_sh_med - 0.5720) < 0.00005, "3081 random replica failed, stop"
print("REPLICA_OK 3081 det term/sh-share + random30 medians")

# ---------- 工具 ----------
def yr(t): return int(days[t][:4])
def grp_stats(rets):
    a = np.asarray(rets, float)
    if len(a) == 0: return dict(n=0, mean=float('nan'), med=float('nan'), win=float('nan'), sd=float('nan'))
    return dict(n=len(a), mean=float(a.mean()), med=float(np.median(a)),
                win=float(np.mean(a > 0)), sd=float(a.std(ddof=1)) if len(a) > 1 else float('nan'))
def fmt(st): return f"n={st['n']} mean={st['mean']:+.4f} med={st['med']:+.4f} win={st['win']:.4f} sd={st['sd']:.4f}"

# ---------- A) 候选池 vs 入场构成 ----------
# 信号日候选 (mask, 按信号年); 非爆发信号候选; 入场日可用候选 (cand_v, 按入场年); 入场 (按入场年)
def comp_line(lab, items):  # items: list of (year, stock_idx)
    n = len(items); nsh = sum(1 for _, i in items if is_sh[i])
    print(f"COMP {lab} n={n} sh={nsh} sz={n-nsh} sh_share={nsh/n:.4f}" if n else f"COMP {lab} n=0")
    return n, nsh
sig_cand = [(yr(t), int(i)) for t in sig for i in np.where(mask[t])[0]]
sig_cand_nb = [(yr(t), int(i)) for t in sig if int(mask[t].sum()) <= 20 for i in np.where(mask[t])[0]]
avail_cand = [(yr(t), int(i)) for t, ii in cand_v.items() for i in ii]
entry_items = [(yr(t), i) for t, i in entries]
comp_line("signal_candidates_all", sig_cand)
comp_line("signal_candidates_nonburst", sig_cand_nb)
comp_line("entryday_available_candidates", avail_cand)
comp_line("entries_det", entry_items)
# 随机池化入场构成 (已平仓+未平仓需逐种子, 此处用已平仓池化并注明; 中位占比已在上)
rnd_closed_items = [(yr(x[0]), x[2]) for x in rnd_trades_all]
comp_line("entries_random30_pooled_closed", rnd_closed_items)
for y in range(2021, 2027):
    parts = []
    for lab, items in [('sig', sig_cand), ('sig_nb', sig_cand_nb), ('avail', avail_cand), ('entry', entry_items)]:
        sub = [i for yy, i in items if yy == y]; n = len(sub)
        nsh = sum(1 for i in sub if is_sh[i])
        parts.append(f"{lab}_n={n} {lab}_sh={nsh/n:.4f}" if n else f"{lab}_n=0")
    print(f"COMP_YEAR {y} " + " ".join(parts))
# 选入率 = 入场次数 / 入场日可用候选出现次数 (同股可多次出现, 非独立)
for lab, flag in [('sh', True), ('sz', False)]:
    na = sum(1 for _, i in avail_cand if is_sh[i] == flag)
    ne = sum(1 for _, i in entry_items if is_sh[i] == flag)
    print(f"SELECT_RATE {lab} entries={ne} avail_occurrences={na} rate={ne/na:.4f}")
# 竞争日: 可选(剔已持仓) > 空槽 的日子, 候选构成 vs 实际选入构成
comp_days = [x for x in log if x[2] > x[3] and x[3] > 0]
# 可选集 = cand_v[t] 剔 held
cd_cand, cd_pick = [], []
for (t, ncand, ncl, nfree, npick, picks, held) in comp_days:
    held_set = set(held)
    cd_cand += [int(i) for i in cand_v[t] if int(i) not in held_set]
    cd_pick += list(picks)
print(f"COMPETITION days={len(comp_days)}/{len(log)} cand_occ={len(cd_cand)} cand_sh_share={np.mean([is_sh[i] for i in cd_cand]):.4f} picks={len(cd_pick)} pick_sh_share={np.mean([is_sh[i] for i in cd_pick]):.4f}")
nocomp_pick = [i for (t, ncand, ncl, nfree, npick, picks, held) in log
               if not (ncl > nfree and nfree > 0) for i in picks]
print(f"NONCOMPETITION picks={len(nocomp_pick)} pick_sh_share={np.mean([is_sh[i] for i in nocomp_pick]):.4f} (含无空槽日0选入)")

# ---------- B) 入场笔净收益 sh vs sz ----------
det_sh = [x[4] for x in trades if is_sh[x[2]]]; det_sz = [x[4] for x in trades if not is_sh[x[2]]]
det_all = [x[4] for x in trades]
print(f"ENTRY_RET det_all {fmt(grp_stats(det_all))}")
print(f"ENTRY_RET det_sh {fmt(grp_stats(det_sh))}")
print(f"ENTRY_RET det_sz {fmt(grp_stats(det_sz))}")
a, b = np.array(det_sh), np.array(det_sz)
se = math.sqrt(a.var(ddof=1)/len(a) + b.var(ddof=1)/len(b)); tw = (a.mean()-b.mean())/se
print(f"ENTRY_RET det_sh_minus_sz mean_diff={a.mean()-b.mean():+.4f} welch_t={tw:.4f} p~{math.erfc(abs(tw)/math.sqrt(2)):.4f} (笔间重叠/同日相关, 独立性不成立, 仅描述)")
for y in range(2021, 2027):
    for lab, flag in [('sh', True), ('sz', False)]:
        sub = [x[4] for x in trades if yr(x[0]) == y and is_sh[x[2]] == flag]
        print(f"ENTRY_RET_YEAR {y} {lab} {fmt(grp_stats(sub))}")
    sub_all = [x[4] for x in trades if yr(x[0]) == y]
    print(f"ENTRY_RET_YEAR {y} all {fmt(grp_stats(sub_all))}")

# ---------- D) 候选假想前向收益 (入场/未入场 x sh/sz) ----------
pick_set = {(t, i) for (t, ncand, ncl, nfree, npick, picks, held) in log for i in picks}
held_set_day = {t: set(held) for (t, ncand, ncl, nfree, npick, picks, held) in log}
def fwd_net(t, i):
    """t收盘买, t+10起首个可卖日(有成交且非封跌停)收盘卖, 扣0.5%; t+10>e返回None(未到期)."""
    if t + 10 > e: return None
    x = t + 10
    while x < e and not (traded[x, i] and not dnS[x, i]): x += 1
    return float(P_coarse[x, i]/P_coarse[t, i] - 1 - 0.005)
fwd = {}  # (entered: bool, sh: bool) -> list of (year, net)
n_immature = 0; n_held_excl = 0
for t, ii in cand_v.items():
    for i in ii:
        i = int(i)
        if (t, i) not in pick_set and i in held_set_day.get(t, set()):
            n_held_excl += 1; continue  # 已持仓不可重复入场, 不计未入场机会
        r = fwd_net(t, i)
        if r is None: n_immature += 1; continue
        fwd.setdefault(((t, i) in pick_set, bool(is_sh[i])), []).append((yr(t), r))
print(f"FWD excluded_held_occurrences={n_held_excl} excluded_immature_t10_beyond_end={n_immature}")
# 可选池 = 入场日可用候选剔当日已持仓 (已持仓股在持仓期反复出现在候选表, 且入场偏sh故剔除后sh占比明显下降)
held_occ = [(yr(t), i) for t, ii in cand_v.items() for i in (int(x) for x in ii)
            if (t, i) not in pick_set and i in held_set_day.get(t, set())]
comp_line("entryday_held_candidate_occurrences_excluded", held_occ)
sel_sh = sum(len(v) for (en, g), v in fwd.items() if g)
sel_sz = sum(len(v) for (en, g), v in fwd.items() if not g)
print(f"COMP selectable_pool_matured n={sel_sh+sel_sz} sh={sel_sh} sz={sel_sz} sh_share={sel_sh/(sel_sh+sel_sz):.4f} (入场+未入场假想前向池, 剔已持仓/未到期)")
for lab, flag, nsel in [('sh', True, sel_sh), ('sz', False, sel_sz)]:
    ne = sum(1 for (en, g), v in fwd.items() if en and g == flag for _ in v)
    print(f"SELECT_RATE_SELECTABLE {lab} entered_matured={ne} selectable={nsel} rate={ne/nsel:.4f}")
for entered in (True, False):
    for flag, lab in [(True, 'sh'), (False, 'sz')]:
        sub = [r for _, r in fwd.get((entered, flag), [])]
        print(f"FWD {'entered' if entered else 'not_entered'} {lab} {fmt(grp_stats(sub))}")
    sub = [r for (en, _), v in fwd.items() if en == entered for _, r in v]
    print(f"FWD {'entered' if entered else 'not_entered'} all {fmt(grp_stats(sub))}")
for y in range(2021, 2027):
    parts = []
    for entered, elab in [(True, 'ent'), (False, 'not')]:
        for flag, lab in [(True, 'sh'), (False, 'sz')]:
            sub = [r for yy, r in fwd.get((entered, flag), []) if yy == y]
            st = grp_stats(sub)
            parts.append(f"{elab}_{lab}_n={st['n']} {elab}_{lab}_mean={st['mean']:+.4f} {elab}_{lab}_win={st['win']:.4f}")
    print(f"FWD_YEAR {y} " + " ".join(parts))
# 入场假想 vs 实际已平仓核对 (顺延口径一致应逐笔相等, 差仅期末未平仓3笔被剔)
ent_fwd = [r for (en, _), v in fwd.items() if en for _, r in v]
print(f"FWD entered_hypothetical_n={len(ent_fwd)} mean={np.mean(ent_fwd):+.4f} vs actual_closed_n={len(det_all)} mean={np.mean(det_all):+.4f}")

# ---------- C) Oaxaca-Blinder 分解 (入场笔等权) ----------
def oaxaca(lab, det_by_g, ref_by_g):
    """det_by_g/ref_by_g: {True: [rets], False: [rets]}; 返回并打印构成/组内."""
    nd = sum(len(v) for v in det_by_g.values()); nr = sum(len(v) for v in ref_by_g.values())
    mu_d = sum(sum(v) for v in det_by_g.values())/nd
    mu_r = sum(sum(v) for v in ref_by_g.values())/nr
    comp = within = 0.0; det_g = {}
    for g in (True, False):
        wd = len(det_by_g[g])/nd; wr = len(ref_by_g[g])/nr
        md = np.mean(det_by_g[g]); mr = np.mean(ref_by_g[g])
        comp += (wd - wr)*mr; within += wd*(md - mr)
        det_g[g] = (wd, wr, md, mr)
    assert abs((comp + within) - (mu_d - mu_r)) < 1e-12
    print(f"OAXACA {lab} mu_det={mu_d:+.4f} mu_ref={mu_r:+.4f} diff={mu_d-mu_r:+.4f} "
          f"composition={comp:+.4f} within={within:+.4f} comp_share_of_diff={comp/(mu_d-mu_r):.4f} "
          f"w_det_sh={det_g[True][0]:.4f} w_ref_sh={det_g[True][1]:.4f} "
          f"mu_det_sh={det_g[True][2]:+.4f} mu_ref_sh={det_g[True][3]:+.4f} "
          f"mu_det_sz={det_g[False][2]:+.4f} mu_ref_sz={det_g[False][3]:+.4f} n_det={nd} n_ref={nr}")
    return mu_d - mu_r, comp, within
det_by = {True: det_sh, False: det_sz}
rnd_by = {True: [x[4] for x in rnd_trades_all if is_sh[x[2]]],
          False: [x[4] for x in rnd_trades_all if not is_sh[x[2]]]}
print(f"ENTRY_RET random30_pooled_all {fmt(grp_stats([x[4] for x in rnd_trades_all]))}")
print(f"ENTRY_RET random30_pooled_sh {fmt(grp_stats(rnd_by[True]))}")
print(f"ENTRY_RET random30_pooled_sz {fmt(grp_stats(rnd_by[False]))}")
oaxaca("vs_random30_pooled", det_by, rnd_by)
# ref2: 入场日可用候选池 (入场+未入场假想前向, 剔已持仓/未到期)
cand_by = {g: [r for (en, gg), v in fwd.items() if gg == g for _, r in v] for g in (True, False)}
# det侧用入场假想前向与候选池同口径 (n=910? 见上核对)
det_fwd_by = {g: [r for _, r in fwd.get((True, g), [])] for g in (True, False)}
oaxaca("vs_available_candidate_pool_fwd", det_fwd_by, cand_by)
# 逐年 vs 随机池化
for y in range(2021, 2027):
    dy = {g: [x[4] for x in trades if yr(x[0]) == y and is_sh[x[2]] == g] for g in (True, False)}
    ry = {g: [x[4] for x in rnd_trades_all if yr(x[0]) == y and is_sh[x[2]] == g] for g in (True, False)}
    oaxaca(f"vs_random30_pooled_year{y}", dy, ry)
# 逐年 vs 候选池
for y in range(2021, 2027):
    dy = {g: [r for yy, r in fwd.get((True, g), []) if yy == y] for g in (True, False)}
    cy = {g: [r for (en, gg), v in fwd.items() if gg == g for yy, r in v if yy == y] for g in (True, False)}
    oaxaca(f"vs_candidate_pool_year{y}", dy, cy)

# ---------- E) cap加权损益精确会计分解 ----------
for lab, flag in [('sh', True), ('sz', False)]:
    pnl_closed = sum(x[5]*x[4] for x in trades if is_sh[x[2]] == flag)
    pnl_open = sum(x[2]*x[3] for x in open_pos if is_sh[x[1]] == flag)
    n_c = sum(1 for x in trades if is_sh[x[2]] == flag)
    n_o = sum(1 for x in open_pos if is_sh[x[1]] == flag)
    print(f"CAP_PNL {lab} closed_n={n_c} closed_pnl={pnl_closed:+.4f} open_n={n_o} open_mark_pnl={pnl_open:+.4f} total_pnl={pnl_closed+pnl_open:+.4f}")
pnl_tot = sum(x[5]*x[4] for x in trades) + sum(x[2]*x[3] for x in open_pos)
print(f"CAP_PNL total={pnl_tot:+.4f} term_minus_1={term-1:+.4f} diff={pnl_tot-(term-1):+.6f}")
assert abs(pnl_tot - (term - 1)) < 1e-9, "cap pnl identity failed"
for y in range(2021, 2027):
    parts = []
    for lab, flag in [('sh', True), ('sz', False)]:
        p = sum(x[5]*x[4] for x in trades if yr(x[0]) == y and is_sh[x[2]] == flag)
        parts.append(f"{lab}_closed_pnl={p:+.4f}")
    print(f"CAP_PNL_YEAR {y} " + " ".join(parts) + " (按入场年, 不含期末未平仓)")

print("TRIALS new_configs=0 (attribution only; no new sort key/threshold/rule)")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
