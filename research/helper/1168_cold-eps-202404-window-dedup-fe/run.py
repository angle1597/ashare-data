#!/usr/bin/env python3
"""1168: 2024-04 five entry-day candidate overlap dedup FE.
1164 found April FE -0.0700 evenly spread over 04-01..04-10 five entry
days (max contrib share 25.88%) but windows overlap = same deep-fall
segment. This item quantifies candidate overlap across the five days and
recomputes same-day FE after dedup. PREDECLARED single dedup rule (chosen
before running, only one): per stock (sym) keep ONLY its first appearance
among the five both-side entry days, with grp/fwd of that first day;
all later appearances dropped. Then per-day rn/kn/means/harmonic w and
dateFE on deduped cells vs original FE. Descriptive only, trials=1,
no filter, no scan. Caliber verbatim 1164/1159: helper981 Panel, PIT
epsTTM (latest pubDate<=t-1, kept=maskA&eps>0, removed=maskA&~kept),
gate above[t-1], traded[t]&~luS[t], entry t close, fwd10=P[t+10]/P[t]-1
gross, entry year 2024. P2 leg numbers copied from 1164/1159. Offline."""
import os, sys, hashlib, warnings, importlib.util, itertools
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    'h981', os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def daily_tab(sub):
    rows, one = [], []
    for date, g in sub.groupby('date'):
        r, k = g[g.grp == 'removed'], g[g.grp == 'kept']
        if len(r) == 0 or len(k) == 0:
            one.append((date, len(r), len(k))); continue
        rows.append(dict(date=date, t=int(g.t.iloc[0]), rn=len(r), kn=len(k),
                         rt=int(r.is_tail.sum()), kt=int(k.is_tail.sum()),
                         rmean=r.fwd.mean(), kmean=k.fwd.mean(),
                         rmed=r.fwd.median(), kmed=k.fwd.median()))
    return pd.DataFrame(rows), one

def fe_of(tab):
    if len(tab) == 0: return 0.0, float('nan')
    w = 1.0 / (1.0 / tab.rn + 1.0 / tab.kn)
    d = tab.rmean - tab.kmean
    return float(w.sum()), float((w * d).sum() / w.sum())

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = h.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1168 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    print(f"WINDOW1168 {p.days[a]}..{p.days[b]} ndays={b-a+1} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_unverified")
    print("RULE1168 descriptive only; PREDECLARED dedup=per sym keep first appearance only among "
          "2024-04 five both-side entry days (grp/fwd of first day), later appearances dropped; "
          "overlap rates + deduped same-day FE vs original FE -0.0700; trials=1, no filter, no scan")
    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    days_arr = np.array(p.days)
    eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}
    matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    print(f"FIN1168 rows={len(fin)} codes={fin['code'].nunique()} matched={matched} "
          f"pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
    mask_orig = p.maskA.copy()
    mask_new = mask_orig & np.isfinite(eps) & (eps > 0)
    lvl = np.cumprod(1 + p.mret)
    cells = []
    for t in range(a, b):
        if int(p.days[t][:4]) != 2024 or not p.above[t-1] or t + 10 > b:
            continue
        ew = lvl[t+10] / lvl[t] - 1
        for grp, m in (("kept", mask_new), ("removed", mask_orig & ~mask_new)):
            idx = np.where(m[t-1] & p.traded[t] & ~p.luS[t])[0]
            for i in idx:
                cells.append(dict(t=t, date=p.days[t], month=p.days[t][:7], grp=grp, i=int(i), sym=p.syms[i],
                                  fwd=float(p.P[t+10, i] / p.P[t, i] - 1), ew=float(ew)))
    df = pd.DataFrame(cells)
    df['is_tail'] = df['fwd'] <= -0.20
    apr = df[df.month == '2024-04'].copy()
    ar, ak = apr[apr.grp == 'removed'], apr[apr.grp == 'kept']
    assert (len(ar), int(ar.is_tail.sum()), len(ak), int(ak.is_tail.sum())) == (160, 61, 242, 7)
    tab, one = daily_tab(apr)
    W_apr, fe_apr = fe_of(tab)
    assert len(tab) == 5 and abs(fe_apr - (-0.0700)) < 5.1e-5 and abs(W_apr - 95.0835) < 5.1e-5
    print(f"ANCHOR1168 april removed_n={len(ar)} removed_tail_n={int(ar.is_tail.sum())} kept_n={len(ak)} "
          f"kept_tail_n={int(ak.is_tail.sum())} both_side_dates={len(tab)} W={W_apr:.4f} FE={fe_apr:.4f} "
          f"one_side={one} matches_1164")
    dates5 = sorted(tab.date.tolist())
    sub = apr[apr.date.isin(dates5)].sort_values(['date', 'sym']).reset_index(drop=True)
    print(f"CELLS1168 five_day_cells={len(sub)} removed={int((sub.grp=='removed').sum())} "
          f"kept={int((sub.grp=='kept').sum())} dates={','.join(dates5)}")
    # --- overlap structure ---
    cnt = sub.groupby('sym').size()
    uniq = len(cnt)
    hist = cnt.value_counts().sort_index()
    print(f"OVERLAP1168 unique_syms={uniq} cells={len(sub)} cells_per_sym={len(sub)/uniq:.4f} "
          f"repeat_cells={len(sub)-uniq} repeat_cell_share={(len(sub)-uniq)/len(sub):.4f} "
          f"syms_multi={int((cnt>=2).sum())} syms_multi_share={float((cnt>=2).mean()):.4f} "
          f"max_appear={int(cnt.max())} hist=" + ",".join(f"{int(k)}x:{int(v)}" for k, v in hist.items()))
    for grp in ('removed', 'kept'):
        g = sub[sub.grp == grp]; c = g.groupby('sym').size()
        print(f"OVERLAP1168 grp={grp} cells={len(g)} unique_syms={len(c)} cells_per_sym={len(g)/len(c):.4f} "
              f"repeat_cell_share={(len(g)-len(c))/len(g):.4f} syms_multi_share={float((c>=2).mean()):.4f} "
              f"max_appear={int(c.max())}")
    # grp switchers across appearances
    ngrp = sub.groupby('sym').grp.nunique()
    print(f"OVERLAP1168 grp_switcher_syms={int((ngrp>1).sum())} of {uniq}")
    # per-day new vs repeat (first-appearance accounting)
    seen = set()
    for d in dates5:
        g = sub[sub.date == d]
        new = g[~g.sym.isin(seen)]; rep = g[g.sym.isin(seen)]
        print(f"NEWREP1168 {d} n={len(g)} new_syms={len(new)} repeat_syms={len(rep)} "
              f"repeat_share={len(rep)/len(g):.4f} new_removed={int((new.grp=='removed').sum())} "
              f"new_kept={int((new.grp=='kept').sum())} rep_removed={int((rep.grp=='removed').sum())} "
              f"rep_kept={int((rep.grp=='kept').sum())}")
        seen |= set(g.sym)
    # pairwise overlap + window overlap
    sets = {d: set(sub[sub.date == d].sym) for d in dates5}
    tmap = {r.date: int(r.t) for _, r in tab.iterrows()}
    jac, ovl = [], []
    for d1, d2 in itertools.combinations(dates5, 2):
        inter = len(sets[d1] & sets[d2]); union = len(sets[d1] | sets[d2])
        j = inter / union; o = inter / min(len(sets[d1]), len(sets[d2]))
        gap = abs(tmap[d2] - tmap[d1]); wov = max(0, 10 - gap) / 10
        jac.append(j); ovl.append(o)
        print(f"PAIR1168 {d1} {d2} n1={len(sets[d1])} n2={len(sets[d2])} inter={inter} union={union} "
              f"jaccard={j:.4f} overlap_min={o:.4f} trading_gap={gap} fwd10_window_overlap={wov:.4f}")
    print(f"PAIRSUM1168 pairs={len(jac)} jaccard_min={min(jac):.4f} jaccard_max={max(jac):.4f} "
          f"jaccard_mean={np.mean(jac):.4f} overlap_min_min={min(ovl):.4f} overlap_min_max={max(ovl):.4f} "
          f"overlap_min_mean={np.mean(ovl):.4f}")
    adj_j = [len(sets[dates5[i]] & sets[dates5[i+1]]) / len(sets[dates5[i]] | sets[dates5[i+1]])
             for i in range(4)]
    print(f"PAIRSUM1168 adjacent_jaccard=" + ",".join(f"{x:.4f}" for x in adj_j) +
          f" adjacent_mean={np.mean(adj_j):.4f}")
    # --- dedup: first appearance only (predeclared) ---
    ded = sub.drop_duplicates('sym', keep='first').copy()
    assert len(ded) == uniq
    dtab, done = daily_tab(ded)
    # include one-side dedup days in printout via done
    W_ded, fe_ded = fe_of(dtab)
    print(f"DEDUP1168 rule=first_appearance_only dedup_cells={len(ded)} dropped={len(sub)-len(ded)} "
          f"dedup_removed={int((ded.grp=='removed').sum())} dedup_kept={int((ded.grp=='kept').sum())} "
          f"both_side_dates={len(dtab)} one_side={done} W={W_ded:.4f} FE={fe_ded:.4f}")
    tab_i = tab.set_index('date')
    for d in dates5:
        g = ded[ded.date == d]; r, k = g[g.grp == 'removed'], g[g.grp == 'kept']
        o = tab_i.loc[d]
        if len(r) and len(k):
            w = 1.0 / (1.0 / len(r) + 1.0 / len(k))
            print(f"DEDUPDAY1168 {d} orig_rn={int(o.rn)} orig_kn={int(o.kn)} orig_dmean={o.rmean-o.kmean:.4f} "
                  f"ded_rn={len(r)} ded_kn={len(k)} ded_rt={int(r.is_tail.sum())} ded_kt={int(k.is_tail.sum())} "
                  f"ded_rmean={r.fwd.mean():.4f} ded_kmean={k.fwd.mean():.4f} ded_dmean={r.fwd.mean()-k.fwd.mean():.4f} "
                  f"ded_dmed={r.fwd.median()-k.fwd.median():.4f} w={w:.4f} w_share={w/W_ded:.4f} "
                  f"contrib={w*(r.fwd.mean()-k.fwd.mean())/W_ded:.4f}")
        else:
            print(f"DEDUPDAY1168 {d} orig_rn={int(o.rn)} orig_kn={int(o.kn)} orig_dmean={o.rmean-o.kmean:.4f} "
                  f"ded_rn={len(r)} ded_kn={len(k)} one_side_excluded_from_dedup_FE")
    # pooled dedup diff (supplementary, NOT FE: first days differ across syms)
    dr, dk = ded[ded.grp == 'removed'], ded[ded.grp == 'kept']
    print(f"DEDUPPOOL1168 not_FE pooled_dedup_rmean={dr.fwd.mean():.4f} kmean={dk.fwd.mean():.4f} "
          f"diff={dr.fwd.mean()-dk.fwd.mean():.4f} rmed={dr.fwd.median():.4f} kmed={dk.fwd.median():.4f} "
          f"dmed={dr.fwd.median()-dk.fwd.median():.4f} rtail_rate={dr.is_tail.mean():.4f} "
          f"ktail_rate={dk.is_tail.mean():.4f} dtail={dr.is_tail.mean()-dk.is_tail.mean():.4f}")
    sr, sk = sub[sub.grp == 'removed'], sub[sub.grp == 'kept']
    print(f"ORIGPOOL1168 not_FE pooled_orig_rmean={sr.fwd.mean():.4f} kmean={sk.fwd.mean():.4f} "
          f"diff={sr.fwd.mean()-sk.fwd.mean():.4f} rtail_rate={sr.is_tail.mean():.4f} "
          f"ktail_rate={sk.is_tail.mean():.4f} dtail={sr.is_tail.mean()-sk.is_tail.mean():.4f}")
    # LOO on deduped FE if >=3 both-side days
    if len(dtab) >= 3:
        loos = []
        for d in dtab.date:
            _, f = fe_of(dtab[dtab.date != d]); loos.append(f)
            print(f"DEDUPLOO1168 drop={d} FE={f:.4f}")
        print(f"DEDUPLOO1168 loo_FE_min={min(loos):.4f} loo_FE_max={max(loos):.4f} dedup_FE={fe_ded:.4f}")
    print(f"COMPARE1168 orig_FE={fe_apr:.4f} orig_W={W_apr:.4f} dedup_FE={fe_ded:.4f} dedup_W={W_ded:.4f} "
          f"FE_diff_dedup_minus_orig={fe_ded-fe_apr:.4f} ratio_dedup_over_orig={fe_ded/fe_apr:.4f} "
          f"orig_cells={len(sub)} dedup_cells={len(ded)}")
    print("P2SRC1168 leg terminal/mdd/segments copied verbatim from 1164 report (orig 1159/1155/1149/1144, "
          "30 seeds, costs 0.25/0.5/1%); this item recomputes only April five-day candidate overlap/dedup "
          "and asserts 1164 anchors; no engine rerun")
    print("TRIALS1168 trials=1 descriptive only, dedup rule predeclared single (first-appearance), "
          "no alternative dedup tried, no threshold/filter scan; April selected on removed-tail outcome "
          "so magnitude upward-selected; dedup removes repeat counting but first-appearance days are "
          "front-loaded by construction, dedup FE is not an independent-sample estimate")
    print("NOTE1168 fwd gross no cost, before held exclusion, no dnS/suspension deferral, differs from "
          "engine trades; EW cancels within date in FE but dedup pooled diff does not cancel date effects; "
          "fin PIT same-day pub timing, delisted final-crash, Cf>=3 raw price unverified; "
          "2026-12-09..11 isST placeholder unverified (outside 2024 window); paper only, no orders.")
    print("DONE1168")

if __name__ == "__main__":
    main()
