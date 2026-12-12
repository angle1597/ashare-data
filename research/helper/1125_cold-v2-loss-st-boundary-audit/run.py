#!/usr/bin/env python3
"""1125 cold-pool v2 (maskA) entry audit: financial-loss / ST-removal boundary.
Paper only, no orders. trials=1, zero new strategy parameters.

maskA definition verbatim from helper981 Panel (cold_A leg):
  elig = main & traded & nhist>=120 & Cf>=3 & ~isST & bad60==0
         & finite(r20) & finite(off60) & amt20>0
  maskA = elig & pct(r20)>0.6 & pct(off60)<=0.2 & pct(amt20)<=0.2
NOTE: maskA has NO financial-loss filter (no eps/netProfit term). The audit
therefore checks two different things and keeps them separate:
  (a) rule-internal leak: sampled maskA cell violating its own stated filters
      (isST at signal day, Cf<3, non-main, nhist<120, bad60>0) - recomputed
      independently from panel arrays, not from the mask itself;
  (b) discipline leak: loss-making entrant under the standing discipline
      "no ST / price<3 / loss-making" - loss = latest published epsTTM<=0
      (t30b convention; netProfit<0 reported alongside), PIT by pubDate<=signal
      day, from local cache_fin_bs.parquet (code,pubDate,statDate,netProfit,
      epsTTM,...). Panel npz itself has no financial field.
ST-removal boundary: isST flips around entry - ST within prior 60 trading
days (recent removal / 摘帽), ST within next 60, entry-day (t+1) isST/Cf<3.
Sample: all maskA cells with signal day in 2021-01-04..2026-12-08 sorted by
(day, sym index); deterministic equidistant 50: idx=floor((k+0.5)*M/50),
k=0..49 (no RNG seed involved). 2026-12-09..11 excluded: isST placeholder
False / amount missing, unverified (942). Whole-pool rates also computed.
Requires pyarrow for the fin parquet (pip install pyarrow==17.0.0, or
PYTHONPATH=/tmp/pylibs); without it fin fields print as unverified.
Offline: reads local npz + local parquet only."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd

spec = importlib.util.spec_from_file_location(
    'h981', os.path.expanduser('~/workspace/helper981/run.py'))
h981 = importlib.util.module_from_spec(spec); spec.loader.exec_module(h981)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = h981.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser(
        '~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1125 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-08"]  # exclude 12-09..11 placeholder
    print(f"WINDOW1125 signal {p.days[a]}..{p.days[b]} ndays={b-a+1} "
          f"excluded_placeholder=2026-12-09..11(isST False占位,未核实) "
          f"panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())}")
    print("MASK1125 elig=main&traded&nhist>=120&Cf>=3&~isST&bad60==0&finite(r20,off60)&amt20>0; "
          "maskA=elig&pct_r20>0.6&pct_off60<=0.2&pct_amt20<=0.2 (helper981 verbatim); "
          "fin_filter_in_maskA=none(no eps/netProfit term); loss_def=latest pubDate<=signal epsTTM<=0 "
          "(t30b), netProfit<0 alongside; sample=equidistant50 idx=floor((k+0.5)*M/50) sorted(day,symidx), no RNG")

    # independent recomputation of elig components
    nhist = np.cumsum(p.traded, 0)
    def rsum(x, w):
        cs = np.cumsum(x, 0, dtype=float); out = cs.copy()
        out[w:] = cs[w:] - cs[:-w]; return out
    bad60 = rsum(p.bad, 61)

    cells = [(t, i) for t in range(a, b + 1) for i in np.where(p.maskA[t])[0]]
    M = len(cells)
    uniq = len({i for _, i in cells})
    per_year = {}
    for t, i in cells:
        per_year[p.days[t][:4]] = per_year.get(p.days[t][:4], 0) + 1
    print(f"POOL1125 maskA_cells={M} unique_syms={uniq} signal_days={len({t for t,_ in cells})} "
          + " ".join(f"yr{y}={per_year.get(str(y),0)}" for y in range(2021, 2027)))

    # ---- financials PIT lookup ----
    fin = None
    try:
        fin = pd.read_parquet(fin_path,
                              columns=['code', 'pubDate', 'statDate', 'netProfit', 'epsTTM'])
        fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
        fin['netProfit'] = pd.to_numeric(fin['netProfit'], errors='coerce')
        fin['pubDate'] = fin['pubDate'].astype(str)
        fin = fin.sort_values(['code', 'pubDate'])
        print(f"FIN1125 rows={len(fin)} codes={fin['code'].nunique()} "
              f"pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} "
              f"epsTTM_nan={int(fin['epsTTM'].isna().sum())} netProfit_nan={int(fin['netProfit'].isna().sum())}")
    except Exception as e:
        print(f"FIN1125 UNVERIFIED parquet unreadable: {type(e).__name__} (fin fields = 未核实)")
    fin_by = {}
    if fin is not None:
        for code, g in fin.groupby('code'):
            fin_by[code] = (g['pubDate'].values, g['statDate'].astype(str).values,
                            g['epsTTM'].values, g['netProfit'].values)
    def fin_at(t, i):
        """latest pubDate <= signal day; returns (pub, stat, eps, np_) or None."""
        if fin is None:
            return None
        s = p.syms[i]; code = s[:2] + '.' + s[2:]
        rec = fin_by.get(code)
        if rec is None:
            return None
        pubs, stats, epss, nps = rec
        k = int(np.searchsorted(pubs, p.days[t], side='right')) - 1
        if k < 0:
            return None
        return pubs[k], stats[k], float(epss[k]), float(nps[k])

    # ---- whole-pool audit (all maskA cells) ----
    def audit_cells(cell_list, tag):
        n = len(cell_list)
        leak_st = leak_px = leak_main = leak_hist = leak_bad = 0
        near3_31 = near3_33 = 0
        st_prior60 = st_prior20 = st_next60 = st_next20 = 0
        entry_st = entry_px3 = entry_sealed = entry_notraded = 0
        fin_ok = fin_missing = loss_eps = loss_np = loss_both = pub_same_day = 0
        eps_vals = []
        for t, i in cell_list:
            if p.ISST[t, i]: leak_st += 1
            if p.Cf[t, i] < 3: leak_px += 1
            if not p.main[i]: leak_main += 1
            if nhist[t, i] < 120: leak_hist += 1
            if bad60[t, i] != 0: leak_bad += 1
            if p.Cf[t, i] < 3.1: near3_31 += 1
            if p.Cf[t, i] < 3.3: near3_33 += 1
            if p.ISST[max(0, t-60):t, i].any(): st_prior60 += 1
            if p.ISST[max(0, t-20):t, i].any(): st_prior20 += 1
            if p.ISST[t+1:t+61, i].any(): st_next60 += 1
            if p.ISST[t+1:t+21, i].any(): st_next20 += 1
            if t + 1 < p.T:
                if p.ISST[t+1, i]: entry_st += 1
                if p.Cf[t+1, i] < 3: entry_px3 += 1
                if p.luS[t+1, i]: entry_sealed += 1
                if not p.traded[t+1, i]: entry_notraded += 1
            fr = fin_at(t, i)
            if fr is None or not np.isfinite(fr[2]):
                fin_missing += 1
            else:
                fin_ok += 1; eps_vals.append(fr[2])
                if fr[0] == p.days[t]: pub_same_day += 1
                le, ln = fr[2] <= 0, (np.isfinite(fr[3]) and fr[3] < 0)
                loss_eps += le; loss_np += ln; loss_both += (le and ln)
        r = lambda x: f"{x}/{n}={x/n:.4f}" if n else "0/0"
        print(f"AUDIT1125 {tag} n={n} rule_leak isST={leak_st} Cf<3={leak_px} nonmain={leak_main} "
              f"nhist<120={leak_hist} bad60>0={leak_bad}")
        print(f"AUDIT1125 {tag} boundary Cf<3.1={r(near3_31)} Cf<3.3={r(near3_33)} "
              f"ST_prior20={r(st_prior20)} ST_prior60={r(st_prior60)} "
              f"ST_next20={r(st_next20)} ST_next60={r(st_next60)} "
              f"entry_t+1 isST={r(entry_st)} Cf<3={r(entry_px3)} sealed_lu={r(entry_sealed)} notraded={r(entry_notraded)}")
        if fin is not None:
            print(f"AUDIT1125 {tag} fin fin_ok={fin_ok} fin_missing_or_epsNaN={fin_missing} "
                  f"loss_epsTTM<=0={loss_eps}/{fin_ok}={loss_eps/max(fin_ok,1):.4f} "
                  f"loss_netProfit<0={loss_np}/{fin_ok}={loss_np/max(fin_ok,1):.4f} both={loss_both} "
                  f"pub_same_day={pub_same_day} epsTTM_med={np.median(eps_vals):.4f} "
                  f"epsTTM_p10={np.percentile(eps_vals,10):.4f}")
        return dict(n=n, leak_st=leak_st, leak_px=leak_px, loss_eps=loss_eps,
                    fin_ok=fin_ok, fin_missing=fin_missing, st_prior60=st_prior60,
                    st_next60=st_next60, near3_33=near3_33, entry_st=entry_st,
                    entry_px3=entry_px3)

    pool = audit_cells(cells, "pool_all")

    # ---- equidistant 50 sample, per-name rows ----
    idxs = [int((k + 0.5) * M / 50) for k in range(50)]
    assert len(set(idxs)) == 50 and idxs == sorted(idxs)
    sample = [cells[j] for j in idxs]
    print(f"SAMPLE1125 M={M} idx_first={idxs[0]} idx_last={idxs[-1]} step~{M/50:.1f} "
          f"signal_range={p.days[sample[0][0]]}..{p.days[sample[-1][0]]}")
    samp = audit_cells(sample, "sample50")
    for k, (t, i) in enumerate(sample):
        fr = fin_at(t, i)
        if fr is None:
            fin_s = "fin=未核实(no PIT record)"
        else:
            fin_s = (f"pub={fr[0]} stat={fr[1]} epsTTM={fr[2]:.4f} netProfit={fr[3]:.0f} "
                     f"loss_eps={int(fr[2]<=0)} loss_np={int(np.isfinite(fr[3]) and fr[3]<0)}")
        prior60 = int(p.ISST[max(0, t-60):t, i].sum())
        next60 = int(p.ISST[t+1:t+61, i].sum())
        # last ST day before signal / first ST day after, if any within +-250d
        pre = np.where(p.ISST[max(0, t-250):t, i])[0]
        post = np.where(p.ISST[t+1:t+251, i])[0]
        last_st = p.days[max(0, t-250) + pre[-1]] if len(pre) else "-"
        first_st = p.days[t+1 + post[0]] if len(post) else "-"
        print(f"ROW1125 {k:02d} signal={p.days[t]} sym={p.syms[i]} Cf={p.Cf[t,i]:.2f} "
              f"isST={int(p.ISST[t,i])} nhist={int(nhist[t,i])} bad60={int(bad60[t,i])} "
              f"entry={p.days[t+1]} entry_Cf={p.Cf[t+1,i]:.2f} entry_isST={int(p.ISST[t+1,i])} "
              f"STdays_prior60={prior60} STdays_next60={next60} lastST_before={last_st} firstST_after={first_st} {fin_s}")

    # boundary case lists from sample (names only where boundary/loss)
    loss_names, near_names, flip_names = [], [], []
    for t, i in sample:
        fr = fin_at(t, i)
        if fr is not None and np.isfinite(fr[2]) and fr[2] <= 0:
            loss_names.append(f"{p.syms[i]}@{p.days[t]}(epsTTM={fr[2]:.4f},pub={fr[0]})")
        if p.Cf[t, i] < 3.3:
            near_names.append(f"{p.syms[i]}@{p.days[t]}(Cf={p.Cf[t,i]:.2f})")
        if p.ISST[max(0, t-60):t, i].any() or p.ISST[t+1:t+61, i].any():
            flip_names.append(f"{p.syms[i]}@{p.days[t]}(prior60ST={int(p.ISST[max(0,t-60):t,i].sum())}d,"
                              f"next60ST={int(p.ISST[t+1:t+61,i].sum())}d)")
    print(f"CASES1125 sample50 loss_eps_names={loss_names if loss_names else 'none'}")
    print(f"CASES1125 sample50 Cf<3.3_names={near_names if near_names else 'none'}")
    print(f"CASES1125 sample50 STflip_pm60_names={flip_names if flip_names else 'none'}")
    print(f"SUMMARY1125 pool_cells={pool['n']} rule_leak_total={pool['leak_st']+pool['leak_px']} "
          f"pool_loss_eps={pool['loss_eps']}/{pool['fin_ok']}={pool['loss_eps']/max(pool['fin_ok'],1):.4f} "
          f"sample50_loss_eps={samp['loss_eps']}/{samp['fin_ok']} "
          f"sample50_ST_prior60={samp['st_prior60']} sample50_ST_next60={samp['st_next60']} "
          f"pool_ST_prior60={pool['st_prior60']}/{pool['n']}={pool['st_prior60']/pool['n']:.4f} "
          f"pool_ST_next60={pool['st_next60']}/{pool['n']}={pool['st_next60']/pool['n']:.4f} "
          f"pool_Cf<3.3={pool['near3_33']}/{pool['n']}={pool['near3_33']/pool['n']:.4f}")
    print("TRIALS1125 trials=1; audit only, 0 new parameters, 0 search, no rule change proposed from sample; "
          "maskA inherited helper981, panel 942 ext, fin cache_fin_bs.parquet local")
    print("NOTE1125 2026-12-09..11 excluded (isST placeholder False, unverified); fin PIT by pubDate<=signal "
          "(same-day pub counted, intraday timing unverified); netProfit is report-period cumulative as stored, "
          "definition unverified beyond sign; fin coverage gaps = 未核实 not zero-loss; Cf is split-adjusted close "
          "(dividend adjustment unverified), Cf>=3 on adjusted price may differ from raw price>=3, raw-price check 未核实; "
          "isST PIT correctness itself not independently verified against exchange notices. Paper only, no orders.")
    print("DONE1125")

if __name__ == "__main__":
    main()
