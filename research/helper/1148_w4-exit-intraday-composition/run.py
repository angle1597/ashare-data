#!/usr/bin/env python3
"""1148 W4 exit-day intraday segment composition by year / head trades.

Descriptive decomposition ONLY of 1143's exit-day intraday log sum
+0.3661 (= current next-close sumlog 2.5067 - next-open sumlog 2.1406,
all 255 signals, event level, no lot/cost/single-ticket ordering).
Per signal: seg = log1p(r_current) - log1p(r_nextopen)
                = log(Cf[x_close] / sell_open[x_open])
with x_close = frozen 981 exit day (next close, defer past suspension /
close limit-down), x_open / sell_open = 1143 exit_open_day verbatim
(next tradable non-open-limit-down open). Year = entry year (1143
yrs_sig convention). Questions: is the +0.3661 net positive driven by
a few years / a few head trades? Concentration: gross pos/neg, top-k
cumulative vs net and vs gross positive, leave-top-k-out remainder,
leave-one-year-out, positive-contribution Herfindahl / effective N.
Secondary: same seg over executed trades per seed (30 seeds, frozen
981 run_w4 selection, cost irrelevant to seg; 0.5% anchor asserted).
No new rule, no parameter search, trials=0 descriptive (1143 grid
inherited). Offline, local npz only. Paper research, no orders."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np

spec = importlib.util.spec_from_file_location("h981", os.path.expanduser("~/workspace/helper981/run.py"))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, stats = h.Panel, h.stats

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def exit_open_day(p, en, i):
    """1143 verbatim: first day >en with tradable open not sealed limit-down."""
    x = en + 1; nd = 0; susp = 0; ld = 0
    while x < p.T:
        if not np.isfinite(p.O[x, i]) or p.O[x, i] <= 0 or not np.isfinite(p.C[x, i]):
            susp += 1; nd += 1; x += 1; continue
        if p.O[x, i] / p.Cf[x - 1, i] - 1 <= -0.095:
            ld += 1; nd += 1; x += 1; continue
        break
    return x, nd, susp, ld

def conc(tag, seg):
    """Concentration block for one seg array."""
    seg = np.asarray(seg, float); n = len(seg)
    pos = seg[seg > 0]; neg = seg[seg < 0]
    gross_pos = pos.sum(); gross_neg = neg.sum(); net = seg.sum()
    srt = np.sort(seg)[::-1]
    print(f"CONC1148 {tag} n={n} net={net:.4f} mean={seg.mean():.4f} med={np.median(seg):.4f} "
          f"win_seg_gt0={np.mean(seg>0):.4f} n_pos={len(pos)} n_neg={len(neg)} n_zero={int((seg==0).sum())} "
          f"gross_pos={gross_pos:.4f} gross_neg={gross_neg:.4f} "
          f"q10={np.percentile(seg,10):.4f} q90={np.percentile(seg,90):.4f} "
          f"max={seg.max():.4f} min={seg.min():.4f}")
    for k in (1, 3, 5, 10, 20, 25, 51):
        if k > n: continue
        topk = srt[:k].sum()
        print(f"TOPK1148 {tag} k={k} k_frac={k/n:.4f} topk_sum={topk:.4f} "
              f"share_of_net={topk/net if net!=0 else float('nan'):.4f} "
              f"share_of_gross_pos={topk/gross_pos if gross_pos!=0 else float('nan'):.4f} "
              f"remainder_after_remove_topk={net-topk:.4f}")
    for k in (1, 3, 5, 10):
        if k > n: continue
        botk = srt[-k:].sum()
        print(f"BOTK1148 {tag} k={k} botk_sum={botk:.4f} "
              f"share_of_gross_neg={botk/gross_neg if gross_neg!=0 else float('nan'):.4f} "
              f"remainder_after_remove_botk={net-botk:.4f}")
    if len(pos):
        sh = pos / gross_pos; hhi = float((sh ** 2).sum())
        print(f"HHI1148 {tag} pos_hhi={hhi:.4f} effective_n_pos={1/hhi:.2f} of n_pos={len(pos)} "
              f"(uniform would be {len(pos)})")
    return net, gross_pos, gross_neg

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]
    by = h.w4_events(p, a, b)
    sigs = [(en, i, op, x) for en in sorted(by) for (i, op, x) in by[en]]
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={len(sigs)}")
    print("CONV1148 descriptive only, trials=0, no new rule/parameter; seg per signal = "
          "log(Cf[x_close]/sell_open[x_open]) = 1143 log1p(r_current)-log1p(r_nextopen); "
          "x_close=frozen981 next-close exit (defer suspension/close-limit-down), "
          "x_open=1143 next tradable non-open-limit-down open; year=entry year; "
          "event level all signals, no lot/cost/single-ticket ordering (executed-seed block secondary)")

    rows = []
    for en, i, op, x in sigs:
        xo, nd, susp, ld = exit_open_day(p, en, i)
        sell_open = p.O[xo, i] if xo <= b else p.Cf[b, i]
        r_cur = p.Cf[x, i] / p.O[en, i] - 1
        r_no = sell_open / p.O[en, i] - 1
        seg = np.log1p(r_cur) - np.log1p(r_no)
        # pure exit-day intraday on the close-exit day itself, when its open exists
        pure = np.log(p.Cf[x, i] / p.O[x, i]) if (np.isfinite(p.O[x, i]) and p.O[x, i] > 0) else np.nan
        rows.append(dict(en=en, i=i, x=x, xo=xo, nd=nd, seg=float(seg), pure=float(pure),
                         yr=int(p.days[en][:4]), sym=p.syms[i]))
    seg = np.array([r['seg'] for r in rows]); yrs = np.array([r['yr'] for r in rows])
    pure = np.array([r['pure'] for r in rows])

    # ---- reconciliation with 1143 ----
    r_cur_all = np.array([p.Cf[r['x'], r['i']] / p.O[r['en'], r['i']] - 1 for r in rows])
    xo_sell = np.array([(p.O[r['xo'], r['i']] if r['xo'] <= b else p.Cf[b, r['i']]) / p.O[r['en'], r['i']] - 1
                        for r in rows])
    sum_cur = np.log1p(r_cur_all).sum(); sum_no = np.log1p(xo_sell).sum()
    print(f"RECON1148 n={len(rows)} sumlog_current={sum_cur:.4f} (1143: 2.5067) "
          f"sumlog_nextopen={sum_no:.4f} (1143: 2.1406) seg_net={seg.sum():.4f} (1143: +0.3661) "
          f"diff_check={sum_cur-sum_no-seg.sum():.2e}")
    assert abs(round(seg.sum(), 4) - 0.3661) < 5e-5, seg.sum()
    assert abs(round(sum_cur, 4) - 2.5067) < 5e-5 and abs(round(sum_no, 4) - 2.1406) < 5e-5

    # ---- exit-day alignment purity ----
    x_arr = np.array([r['x'] for r in rows]); xo_arr = np.array([r['xo'] for r in rows])
    en_arr = np.array([r['en'] for r in rows])
    print(f"ALIGN1148 x_close_eq_en_plus1={int((x_arr==en_arr+1).sum())}/{len(rows)} "
          f"x_open_eq_en_plus1={int((xo_arr==en_arr+1).sum())}/{len(rows)} "
          f"x_close_eq_x_open={int((x_arr==xo_arr).sum())}/{len(rows)} "
          f"mismatch={int((x_arr!=xo_arr).sum())} "
          f"pure_intraday_sumlog={np.nansum(pure):.4f} pure_nan={int(np.isnan(pure).sum())} "
          f"seg_minus_pure_on_mismatch={seg[x_arr!=xo_arr].sum()-np.nansum(pure[x_arr!=xo_arr]):.4f}")
    for r in rows:
        if r['x'] != r['xo']:
            print(f"MISMATCH1148 sym={r['sym']} entry={p.days[r['en']]} x_open={p.days[r['xo']] if r['xo']<p.T else 'past'} "
                  f"x_close={p.days[r['x']]} seg={r['seg']:.4f} pure_close_day_intraday={r['pure']:.4f}")
    cross_yr = sum(1 for r in rows if p.days[r['x']][:4] != str(r['yr']))
    print(f"ALIGN1148 exit_close_year_differs_from_entry_year={cross_yr}")
    al = x_arr == xo_arr
    print(f"ALIGN1148 aligned_n={int(al.sum())} aligned_seg_net={seg[al].sum():.4f} "
          f"aligned_mean={seg[al].mean():.4f} aligned_win={np.mean(seg[al]>0):.4f} "
          f"mismatch_n={int((~al).sum())} mismatch_seg_net={seg[~al].sum():.4f} "
          f"mismatch_all_negative={bool((seg[~al]<0).all())} "
          f"close_deferred_beyond_open={int((x_arr>xo_arr).sum())} "
          f"open_deferred_beyond_close={int((xo_arr>x_arr).sum())} "
          f"zero_seg_n={int((seg==0).sum())} zero_seg_aligned={int(((seg==0)&al).sum())}")
    for y in range(2021, 2027):
        m = yrs == y
        print(f"PURE1148 yr{y} n={int(m.sum())} pure_close_day_intraday_sumlog={np.nansum(pure[m]):.4f} "
              f"seg_net={seg[m].sum():.4f} mismatch_n={int((m&~al).sum())} "
              f"mismatch_seg_net={seg[m&~al].sum():.4f} aligned_seg_net={seg[m&al].sum():.4f}")

    # ---- overall concentration ----
    net, gross_pos, gross_neg = conc("all_signals", seg)

    # ---- by year ----
    print("YEAR1148 header: yr n seg_net share_of_total_net share_of_gross_pos mean med win "
          "gross_pos gross_neg top1 top3 top5 top5_share_gross_pos_year remainder_remove_top5 "
          "leave_this_year_out_net")
    for y in range(2021, 2027):
        m = yrs == y; s = seg[m]; srt = np.sort(s)[::-1]
        gp = s[s > 0].sum(); gn = s[s < 0].sum()
        top = lambda k: srt[:min(k, len(s))].sum()
        print(f"YEAR1148 yr{y} n={int(m.sum())} seg_net={s.sum():.4f} "
              f"share_of_total_net={s.sum()/net:.4f} share_of_gross_pos={gp/gross_pos:.4f} "
              f"mean={s.mean():.4f} med={np.median(s):.4f} win={np.mean(s>0):.4f} "
              f"gross_pos={gp:.4f} gross_neg={gn:.4f} top1={top(1):.4f} top3={top(3):.4f} top5={top(5):.4f} "
              f"top5_share_gross_pos_year={top(5)/gp if gp!=0 else float('nan'):.4f} "
              f"remainder_remove_top5={s.sum()-top(5):.4f} leave_this_year_out_net={net-s.sum():.4f}")
    for tag, m in (("seg21-23", yrs <= 2023), ("seg24-26", yrs >= 2024)):
        s = seg[m]
        print(f"SEG1148 {tag} n={int(m.sum())} seg_net={s.sum():.4f} share_of_total_net={s.sum()/net:.4f} "
              f"mean={s.mean():.4f} med={np.median(s):.4f} win={np.mean(s>0):.4f} "
              f"gross_pos={s[s>0].sum():.4f} gross_neg={s[s<0].sum():.4f}")
    # best/worst year dominance
    ynet = {y: seg[yrs == y].sum() for y in range(2021, 2027)}
    pos_years = {y: v for y, v in ynet.items() if v > 0}
    print(f"YEARDOM1148 positive_years={sorted(pos_years)} n_positive_years={len(pos_years)}/6 "
          f"sum_positive_years={sum(pos_years.values()):.4f} sum_negative_years={sum(v for v in ynet.values() if v<=0):.4f} "
          f"max_year={max(ynet, key=ynet.get)} max_year_net={max(ynet.values()):.4f} "
          f"max_year_share_of_net={max(ynet.values())/net:.4f} "
          f"top2_years_net={sum(sorted(ynet.values(), reverse=True)[:2]):.4f} "
          f"top2_share_of_net={sum(sorted(ynet.values(), reverse=True)[:2])/net:.4f}")

    # ---- head / tail trade listing ----
    order = np.argsort(seg)[::-1]
    print("HEAD1148 top10 trades by seg (entry_date sym exit_open_date exit_close_date yr seg_log seg_simple)")
    cum = 0.0
    for rank, idx in enumerate(order[:10], 1):
        r = rows[idx]; cum += r['seg']
        print(f"HEAD1148 rank={rank} entry={p.days[r['en']]} sym={r['sym']} "
              f"x_open={p.days[r['xo']] if r['xo']<p.T else 'past'} x_close={p.days[r['x']]} yr={r['yr']} "
              f"seg_log={r['seg']:.4f} seg_simple={np.expm1(r['seg']):.4f} cum_top={cum:.4f} cum_share_net={cum/net:.4f}")
    print("TAIL1148 bottom5 trades by seg")
    cum = 0.0
    for rank, idx in enumerate(order[-5:][::-1], 1):
        r = rows[idx]; cum += r['seg']
        print(f"TAIL1148 rank={rank} entry={p.days[r['en']]} sym={r['sym']} "
              f"x_open={p.days[r['xo']] if r['xo']<p.T else 'past'} x_close={p.days[r['x']]} yr={r['yr']} "
              f"seg_log={r['seg']:.4f} seg_simple={np.expm1(r['seg']):.4f} cum_bottom={cum:.4f}")
    # head trades by year composition
    for k in (5, 10, 20, 25):
        hy = yrs[order[:k]]
        comp = {int(y): int((hy == y).sum()) for y in range(2021, 2027) if (hy == y).any()}
        print(f"HEADYEAR1148 top{k} by_entry_year={comp}")

    # ---- secondary: executed trades per seed (frozen selection) ----
    seg_by_key = {(r['en'], r['i']): r['seg'] for r in rows}
    seed_net, seed_top5share, seed_n, terms = [], [], [], []
    for sd in range(30):
        eq, tr = h.run_w4(p, a, b, 0.005, sd, by)
        terms.append(eq[-1]); seed_n.append(len(tr))
        s = np.array([seg_by_key[(en, i)] for (en, x, i, r, capb, f, px) in tr])
        seed_net.append(s.sum())
        seed_top5share.append(np.sort(s)[::-1][:5].sum() / s.sum() if s.sum() != 0 else np.nan)
    tm, t10, t90 = stats(terms)
    print(f"EXEC1148 30seeds ntr_med={np.median(seed_n):.0f} current_term_med={tm:.4f} (1143 anchor 3.4146) "
          f"executed_seg_net_per_seed med={np.median(seed_net):.4f} p10={np.percentile(seed_net,10):.4f} "
          f"p90={np.percentile(seed_net,90):.4f} frac_seeds_net_gt0={np.mean(np.array(seed_net)>0):.4f} "
          f"top5_share_of_seed_net med={np.median(seed_top5share):.4f} "
          f"p10={np.percentile(seed_top5share,10):.4f} p90={np.percentile(seed_top5share,90):.4f}")
    assert abs(tm - 3.4146) < 5e-5, tm

    print("TRIALS1148 trials=0 descriptive decomposition of 1143 inherited grid; 0 searched, "
          "0 new parameters, no rule change proposed or tested; hist ~15000 param sets selection bias unchanged")
    print("NOTE1148 Dec2026 to 2026-12-11 incomplete, 12-09..11 isST placeholder False unverified; "
          "seg is event-level log decomposition (no lot f/cost/single-ticket ordering in primary block), "
          "not a tradable return by itself; auction fill / open-limit-down -9.5% approximation, adjusted "
          "O/Cf dividend treatment, delisted final-crash completeness, slippage beyond fixed cost, "
          "true OOS all unverified (inherited 1143). Paper research only, no orders.")
    print("DONE1148")

if __name__ == "__main__":
    main()
