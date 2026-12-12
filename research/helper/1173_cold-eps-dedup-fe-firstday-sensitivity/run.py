#!/usr/bin/env python3
"""1173: cold eps dedup FE first-day sensitivity.
1168: five both-side entry days 2024-04-01/02/03/08/10, 397 cells / 123 syms,
first-appearance dedup FE -0.0739 (W=27.3600) vs orig -0.0700, but dedup
weight 57.69% sits on 04-01. This item: sensitivity to that first day.
Two DISTINCT predeclared readings, both reported, neither selected:
 (A) LOO on deduped table: drop one entry day's deduped cells (stocks whose
     first appearance was that day leave entirely); ex-04-01 is the headline.
 (B) Re-dedup after dropping the 04-01 entry day from the pool: first
     appearance recomputed over 04-02..04-10 only, so a stock first seen
     04-01 re-enters at its next appearance. Plus cumulative-start readings
     (re-dedup from each later start day) as window-start sensitivity.
Also orig (non-dedup) LOO for contrast, weight concentration (HHI shares,
effective days=1/sum share^2), pooled supplementary diffs.
Descriptive only, trials=1, no filter, no scan, no picking the nicer variant.
Caliber verbatim 1168/1164/1159: helper981 Panel, PIT epsTTM (latest
pubDate<=t-1, kept=maskA&eps>0, removed=maskA&~kept), gate above[t-1],
traded[t]&~luS[t], entry t close, fwd10=P[t+10]/P[t]-1 gross, 2024-04.
P2 leg numbers copied from 1168 report (orig 1164). Offline."""
import os, sys, hashlib, warnings, importlib.util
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
        rows.append(dict(date=date, rn=len(r), kn=len(k),
                         rt=int(r.is_tail.sum()), kt=int(k.is_tail.sum()),
                         rmean=r.fwd.mean(), kmean=k.fwd.mean(),
                         rmed=r.fwd.median(), kmed=k.fwd.median()))
    return pd.DataFrame(rows), one

def fe_of(tab):
    if len(tab) == 0: return 0.0, float('nan')
    w = 1.0 / (1.0 / tab.rn + 1.0 / tab.kn)
    d = tab.rmean - tab.kmean
    return float(w.sum()), float((w * d).sum() / w.sum())

def conc(tab):
    """weight concentration: max share, HHI of shares, effective days"""
    w = 1.0 / (1.0 / tab.rn + 1.0 / tab.kn)
    s = w / w.sum()
    return float(s.max()), float((s ** 2).sum()), float(1.0 / (s ** 2).sum())

def show_tab(tag, tab, W, fe):
    for _, r in tab.iterrows():
        w = 1.0 / (1.0 / r.rn + 1.0 / r.kn)
        print(f"{tag} {r.date} rn={int(r.rn)} kn={int(r.kn)} rt={int(r.rt)} kt={int(r.kt)} "
              f"rmean={r.rmean:.4f} kmean={r.kmean:.4f} dmean={r.rmean-r.kmean:.4f} "
              f"dmed={r.rmed-r.kmed:.4f} w={w:.4f} w_share={w/W:.4f} "
              f"contrib={w*(r.rmean-r.kmean)/W:.4f}")

def pooled(tag, ded):
    dr, dk = ded[ded.grp == 'removed'], ded[ded.grp == 'kept']
    print(f"{tag} not_FE rn={len(dr)} kn={len(dk)} pooled_rmean={dr.fwd.mean():.4f} "
          f"kmean={dk.fwd.mean():.4f} diff={dr.fwd.mean()-dk.fwd.mean():.4f} "
          f"dmed={dr.fwd.median()-dk.fwd.median():.4f} rtail_rate={dr.is_tail.mean():.4f} "
          f"ktail_rate={dk.is_tail.mean():.4f} dtail={dr.is_tail.mean()-dk.is_tail.mean():.4f}")

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = h.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1173 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    print(f"WINDOW1173 {p.days[a]}..{p.days[b]} ndays={b-a+1} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_unverified")
    print("RULE1173 descriptive only; A=LOO_drop_day_from_deduped_table(stocks_first_seen_that_day_leave) "
          "B=rededup_after_dropping_2024-04-01_entry_day_from_pool(first_appearance_over_04-02..04-10) "
          "plus cumulative-start rededup and orig LOO contrast; both A and B reported, neither selected; "
          "trials=1, no filter, no scan")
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
    print(f"FIN1173 rows={len(fin)} codes={fin['code'].nunique()} matched={matched} "
          f"pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
    mask_orig = p.maskA.copy()
    mask_new = mask_orig & np.isfinite(eps) & (eps > 0)
    cells = []
    for t in range(a, b):
        if int(p.days[t][:4]) != 2024 or not p.above[t-1] or t + 10 > b:
            continue
        for grp, m in (("kept", mask_new), ("removed", mask_orig & ~mask_new)):
            idx = np.where(m[t-1] & p.traded[t] & ~p.luS[t])[0]
            for i in idx:
                cells.append(dict(t=t, date=p.days[t], month=p.days[t][:7], grp=grp, i=int(i),
                                  sym=p.syms[i], fwd=float(p.P[t+10, i] / p.P[t, i] - 1)))
    df = pd.DataFrame(cells)
    df['is_tail'] = df['fwd'] <= -0.20
    apr = df[df.month == '2024-04'].copy()
    tab, one = daily_tab(apr)
    W_orig, fe_orig = fe_of(tab)
    dates5 = sorted(tab.date.tolist())
    sub = apr[apr.date.isin(dates5)].sort_values(['date', 'sym']).reset_index(drop=True)
    ded = sub.drop_duplicates('sym', keep='first').copy()
    dtab, _ = daily_tab(ded)
    W_ded, fe_ded = fe_of(dtab)
    w_first = 1.0 / (1.0 / dtab[dtab.date == dates5[0]].rn.iloc[0]
                     + 1.0 / dtab[dtab.date == dates5[0]].kn.iloc[0])
    # anchors vs 1168
    assert dates5 == ['2024-04-01', '2024-04-02', '2024-04-03', '2024-04-08', '2024-04-10']
    assert (len(sub), sub.sym.nunique(), len(ded)) == (397, 123, 123)
    assert abs(fe_orig - (-0.0700)) < 5.1e-5 and abs(W_orig - 95.0835) < 5.1e-5
    assert abs(fe_ded - (-0.0739)) < 5.1e-5 and abs(W_ded - 27.3600) < 5.1e-5
    assert abs(w_first / W_ded - 0.5769) < 5.1e-5
    print(f"ANCHOR1173 dates={','.join(dates5)} cells={len(sub)} unique_syms={sub.sym.nunique()} "
          f"dedup_cells={len(ded)} dedup_removed={int((ded.grp=='removed').sum())} "
          f"dedup_kept={int((ded.grp=='kept').sum())} orig_FE={fe_orig:.4f} orig_W={W_orig:.4f} "
          f"dedup_FE={fe_ded:.4f} dedup_W={W_ded:.4f} first_day={dates5[0]} "
          f"first_w={w_first:.4f} first_w_share={w_first/W_ded:.4f} matches_1168")
    ms, hhi, eff = conc(dtab)
    print(f"CONC1173 full_dedup max_share={ms:.4f} share_HHI={hhi:.4f} effective_days={eff:.4f} ndays={len(dtab)}")
    ms, hhi, eff = conc(tab)
    print(f"CONC1173 orig max_share={ms:.4f} share_HHI={hhi:.4f} effective_days={eff:.4f} ndays={len(tab)}")
    show_tab("FULLDEDUP1173", dtab, W_ded, fe_ded)

    # --- A: LOO on deduped table ---
    print("SECTION1173 A_LOO_on_deduped_table")
    loos = []
    for d in dates5:
        lt = dtab[dtab.date != d]
        Wl, fel = fe_of(lt)
        rest = ded[ded.date != d]
        loos.append(fel)
        ms, hhi, eff = conc(lt)
        print(f"LOO1173 drop={d} cells_left={len(rest)} rn_left={int((rest.grp=='removed').sum())} "
              f"kn_left={int((rest.grp=='kept').sum())} ndays={len(lt)} W={Wl:.4f} FE={fel:.4f} "
              f"delta_vs_full_dedup={fel-fe_ded:.4f} ratio_vs_full={fel/fe_ded:.4f} "
              f"max_share_left={ms:.4f} effective_days_left={eff:.4f}")
    print(f"LOOSUM1173 loo_FE_min={min(loos):.4f} loo_FE_max={max(loos):.4f} "
          f"loo_range={max(loos)-min(loos):.4f} full_dedup_FE={fe_ded:.4f} "
          f"all_loo_negative={all(x < 0 for x in loos)}")
    # ex-first detail table (A headline)
    ex_tab = dtab[dtab.date != dates5[0]]
    W_ex, fe_ex = fe_of(ex_tab)
    show_tab("EXFIRST_A1173", ex_tab, W_ex, fe_ex)
    pooled("EXFIRST_A_POOL1173", ded[ded.date != dates5[0]])
    pooled("FULLDEDUP_POOL1173", ded)

    # --- B: re-dedup after dropping 04-01 entry day from pool ---
    print("SECTION1173 B_rededup_excluding_first_entry_day")
    pool_b = sub[sub.date != dates5[0]].copy()
    ded_b = pool_b.drop_duplicates('sym', keep='first').copy()
    btab, bone = daily_tab(ded_b)
    W_b, fe_b = fe_of(btab)
    first_syms = set(sub[sub.date == dates5[0]].sym)
    reenter = ded_b[ded_b.sym.isin(first_syms)]
    print(f"REDEDUP1173 pool_cells_ex_first_day={len(pool_b)} pool_unique_syms={pool_b.sym.nunique()} "
          f"dedup_cells={len(ded_b)} dedup_removed={int((ded_b.grp=='removed').sum())} "
          f"dedup_kept={int((ded_b.grp=='kept').sum())} both_side_dates={len(btab)} one_side={bone} "
          f"W={W_b:.4f} FE={fe_b:.4f} delta_vs_full_dedup={fe_b-fe_ded:.4f} "
          f"ratio_vs_full={fe_b/fe_ded:.4f} delta_vs_exfirst_A={fe_b-fe_ex:.4f}")
    print(f"REENTER1173 first_day_syms={len(first_syms)} of_them_reappear_later="
          f"{len(first_syms & set(pool_b.sym))} reenter_in_rededup_cells={len(reenter)} "
          f"reenter_removed={int((reenter.grp=='removed').sum())} "
          f"reenter_kept={int((reenter.grp=='kept').sum())} "
          f"never_reappear={len(first_syms - set(pool_b.sym))}")
    show_tab("REDEDUPDAY1173", btab, W_b, fe_b)
    ms, hhi, eff = conc(btab)
    print(f"CONC1173 rededup_ex_first max_share={ms:.4f} share_HHI={hhi:.4f} "
          f"effective_days={eff:.4f} ndays={len(btab)}")
    pooled("REDEDUP_POOL1173", ded_b)
    # LOO within B
    bloos = []
    for d in sorted(btab.date):
        Wl, fel = fe_of(btab[btab.date != d]); bloos.append(fel)
        print(f"REDEDUPLOO1173 drop={d} W={Wl:.4f} FE={fel:.4f} delta_vs_rededup={fel-fe_b:.4f}")
    print(f"REDEDUPLOOSUM1173 loo_FE_min={min(bloos):.4f} loo_FE_max={max(bloos):.4f} rededup_FE={fe_b:.4f}")

    # --- cumulative start: re-dedup from each start day onward ---
    print("SECTION1173 cumulative_start_rededup")
    for s in dates5:
        pool_s = sub[sub.date >= s]
        ded_s = pool_s.drop_duplicates('sym', keep='first')
        stab, _ = daily_tab(ded_s)
        Ws, fes = fe_of(stab)
        ms, hhi, eff = conc(stab) if len(stab) > 1 else (1.0, 1.0, 1.0)
        print(f"START1173 start={s} pool_cells={len(pool_s)} dedup_cells={len(ded_s)} "
              f"rn={int((ded_s.grp=='removed').sum())} kn={int((ded_s.grp=='kept').sum())} "
              f"ndays={len(stab)} W={Ws:.4f} FE={fes:.4f} delta_vs_full_dedup={fes-fe_ded:.4f} "
              f"max_share={ms:.4f} effective_days={eff:.4f}")

    # --- orig (non-dedup) LOO contrast ---
    print("SECTION1173 orig_LOO_contrast")
    oloos = []
    for d in dates5:
        Wl, fel = fe_of(tab[tab.date != d]); oloos.append(fel)
        print(f"ORIGLOO1173 drop={d} W={Wl:.4f} FE={fel:.4f} delta_vs_orig={fel-fe_orig:.4f}")
    print(f"ORIGLOOSUM1173 loo_FE_min={min(oloos):.4f} loo_FE_max={max(oloos):.4f} orig_FE={fe_orig:.4f}")

    print(f"COMPARE1173 full_dedup_FE={fe_ded:.4f} full_W={W_ded:.4f} "
          f"exfirst_A_LOO_FE={fe_ex:.4f} exfirst_A_W={W_ex:.4f} "
          f"rededup_B_FE={fe_b:.4f} rededup_B_W={W_b:.4f} orig_FE={fe_orig:.4f} orig_W={W_orig:.4f} "
          f"A_minus_full={fe_ex-fe_ded:.4f} B_minus_full={fe_b-fe_ded:.4f} B_minus_A={fe_b-fe_ex:.4f}")
    print("P2SRC1173 leg terminal/mdd/segments copied verbatim from 1168 report (orig 1164/1159/1155/1149/1144, "
          "30 seeds, costs 0.25/0.5/1%); this item recomputes only April five-day dedup first-day sensitivity "
          "and asserts 1168 anchors; no engine rerun")
    print("TRIALS1173 trials=1 descriptive only; A/B/start variants are predeclared sensitivity readings of the "
          "same dedup FE, not candidate filters, none selected or ranked for trading; April selected on "
          "removed-tail outcome so magnitude upward-selected; ex-first cells are later first-appearances or "
          "re-entries within the same deep-fall segment, not independent validation")
    print("NOTE1173 fwd gross no cost, before held exclusion, no dnS/suspension deferral, differs from "
          "engine trades; pooled diffs do not cancel date effects; fin PIT same-day pub timing, delisted "
          "final-crash, Cf>=3 raw price unverified; 2026-12-09..11 isST placeholder unverified "
          "(outside 2024 window); paper only, no orders.")
    print("DONE1173")

if __name__ == "__main__":
    main()
