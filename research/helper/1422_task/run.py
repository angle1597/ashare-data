#!/usr/bin/env python3
"""1422 cold maskA vs eps candidate difference register, signal day 2026-12-11.
Paper only, no orders, 0 new params, no search. Reuses helper981 frozen Panel
(helper942 ext panel) + cache_fin_bs.parquet PIT epsTTM (1350 lineage:
eps = maskA & finite epsTTM & epsTTM>0 with pubDate<=signal day; gate=above[s]).
maskA sub-fields (elig parts + pr/po/pa percentiles) recomputed with the exact
formulas in helper981 Panel.build because Panel does not store pr/po/pa/amt20/
off60; recomputed maskA asserted identical to p.maskA on signal day.
isST 2026-12-09..11 placeholder False unverified (942/1350)."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "h981", os.path.expanduser("~/workspace/helper981/run.py"))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
SIG = "2026-12-11"
EPS_FROZEN_1211 = {"sz001234"}   # 1350/1415: eps paper candidate set on 2026-12-11

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def validate_books(eps_set, maska_set, w4_set, eps_frozen=EPS_FROZEN_1211):
    """Day-1 dual/triple-book anti-mixing check. Returns (ok, fails, overlaps).
    Rules: eps book must equal the frozen eps set exactly (no maskA research-pool
    names leaking in); eps subset of maskA; |maskA|==4 and |W4|==20 on 2026-12-11;
    every pairwise overlap is registered (printed), and eps/W4 overlap must be
    empty on this day (a name in both books = mixed record, fail)."""
    fails = []
    if eps_set != eps_frozen:
        fails.append(f"eps_book!={sorted(eps_frozen)} got={sorted(eps_set)}")
    if not eps_set <= maska_set:
        fails.append(f"eps_not_subset_maskA extra={sorted(eps_set - maska_set)}")
    if len(maska_set) != 4:
        fails.append(f"maskA_n={len(maska_set)}!=4")
    if len(w4_set) != 20:
        fails.append(f"w4_n={len(w4_set)}!=20")
    overlaps = {
        "eps&maskA": sorted(eps_set & maska_set),
        "eps&W4": sorted(eps_set & w4_set),
        "maskA&W4": sorted(maska_set & w4_set),
    }
    if overlaps["eps&W4"]:
        fails.append(f"eps_W4_overlap_unregistered={overlaps['eps&W4']}")
    if overlaps["maskA&W4"]:
        fails.append(f"maskA_W4_overlap_unregistered={overlaps['maskA&W4']}")
    return (len(fails) == 0), fails, overlaps

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = h.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser(
        '~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1422 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    s = p.di[SIG]
    assert p.days[-1] == SIG and s == p.T - 1, (p.days[-1], s, p.T)
    print(f"WINDOW1422 signal_day={SIG} idx={s} prev_day={p.days[s-1]} "
          f"panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())}")
    print("CONV1422 maskA=elig&(pr>0.6)&(po<=0.2)&(pa<=0.2) [helper981 build]; "
          "elig=main&traded&nhist>=120&Cf>=3&~ISST&bad60==0&finite(r20,off60)&amt20>0; "
          "eps=maskA&PIT_epsTTM>0(pubDate<=2026-12-11) [1350]; gate=above[s], "
          "gate_prev=above[s-1] [1415]; W4=LU[s]&~LU[s-1]&main&valid&~ISST&Cf>=3&rp60<=0.5; "
          "isST 2026-12-09..11 placeholder False unverified; trials=0; paper only")

    # ---- recompute maskA sub-fields exactly as helper981 Panel.build ----
    C, H, L, V = p.C, p.Cf * 0 + p.H, p.L, p.V
    Hf = np.where(np.isfinite(p.H), p.H, p.Cf)
    def rsum(x, w):
        cs = np.cumsum(x, 0, dtype=float); out = cs.copy()
        out[w:] = cs[w:] - cs[:-w]; return out
    bad60 = rsum(p.bad, 61)
    AMTc = np.where(p.traded, p.Cf * np.nan_to_num(V), 0.0)
    amt20 = rsum(AMTc, 20) / 20
    from numpy.lib.stride_tricks import sliding_window_view as sw
    hi60 = np.full_like(C, np.nan)
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
    off60 = p.Cf / hi60 - 1
    nhist = np.cumsum(p.traded, 0)
    elig = p.main & p.traded & (nhist >= 120) & (p.Cf >= 3) & (~p.ISST) \
        & (bad60 == 0) & np.isfinite(p.r20) & np.isfinite(off60) & (amt20 > 0)
    assert (elig[s] == p.elig[s]).all(), "elig recompute mismatch"
    def pct_row(x, el):
        out = np.full(p.N, np.nan); idx = np.where(el)[0]
        o = np.argsort(np.argsort(x[idx])); out[idx] = (o + 0.5) / len(idx)
        return out
    pr = pct_row(p.r20[s], elig[s]); pa = pct_row(amt20[s], elig[s])
    po = pct_row(off60[s], elig[s])
    maska_re = elig[s] & (pr > 0.6) & (po <= 0.2) & (pa <= 0.2)
    assert (maska_re == p.maskA[s]).all(), "maskA recompute mismatch"
    print(f"RECOMPUTE1422 elig_s={int(elig[s].sum())} maskA_s={int(p.maskA[s].sum())} "
          f"elig_match=1 maskA_match=1")

    # ---- PIT epsTTM as-of signal day (1350 verbatim logic) + next record ----
    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    eps_s = np.full(p.N, np.nan); pub_s = np.array([''] * p.N, dtype=object)
    nxt_s = np.array([''] * p.N, dtype=object)  # first pubDate>SIG (not PIT-usable)
    sym_idx = {x: i for i, x in enumerate(p.syms)}; matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = int(np.searchsorted(g['pubDate'].values, SIG, side='right') - 1)
        if k >= 0:
            eps_s[sym_idx[sym]] = float(g['epsTTM'].values[k])
            pub_s[sym_idx[sym]] = str(g['pubDate'].values[k])
        if k + 1 < len(g):
            nxt_s[sym_idx[sym]] = (f"{g['pubDate'].values[k+1]}:"
                                   f"{float(g['epsTTM'].values[k+1]):.4f}")
    gate, gate_prev = bool(p.above[s]), bool(p.above[s - 1])
    maska_idx = [int(i) for i in np.where(p.maskA[s])[0]]
    eps_idx = [i for i in maska_idx if np.isfinite(eps_s[i]) and eps_s[i] > 0]
    print(f"FUNNEL1422 fin_matched={matched}/{fin['code'].nunique()} "
          f"elig_s={int(elig[s].sum())} maskA_s={len(maska_idx)} "
          f"eps_candidates={len(eps_idx)} gate_above_s={int(gate)} "
          f"gate_above_prev={int(gate_prev)} panic_nDN_s={int(p.nDN[s])}")

    # ---- per-stock field-by-field register for the 4 maskA names ----
    for i in maska_idx:
        sym = p.syms[i]
        in_eps = i in eps_idx
        if in_eps:
            reason = "in_eps:epsTTM>0_PIT"
        elif not np.isfinite(eps_s[i]):
            reason = "not_in_eps:no_PIT_epsTTM_record_pubDate<=SIG"
        else:
            reason = "not_in_eps:epsTTM<=0_PIT"
        print(f"STOCK1422 sym={sym} in_maskA=1 in_eps={int(in_eps)} "
              f"price_Cf={p.Cf[s,i]:.4f} isST_s={int(p.ISST[s,i])}(placeholder_unverified) "
              f"traded_s={int(p.traded[s,i])} valid_s={int(p.valid[s,i])} "
              f"nhist={int(nhist[s,i])} bad60={int(bad60[s,i])} "
              f"r20={p.r20[s,i]:.4f} pr={pr[i]:.4f}(>0.6:{int(pr[i]>0.6)}) "
              f"off60={off60[s,i]:.4f} po={po[i]:.4f}(<=0.2:{int(po[i]<=0.2)}) "
              f"amt20={amt20[s,i]:.1f} pa={pa[i]:.4f}(<=0.2:{int(pa[i]<=0.2)}) "
              f"rp60={p.rp60[s,i]:.4f} LU_s={int(p.LU[s,i])} luS_s={int(p.luS[s,i])} "
              f"epsTTM_PIT={eps_s[i]:.4f} eps_pubDate={pub_s[i] or 'none'} "
              f"eps_finite={int(np.isfinite(eps_s[i]))} eps_pos={int(np.isfinite(eps_s[i]) and eps_s[i]>0)} "
              f"next_fin_record={nxt_s[i] or 'none'} reason={reason}")
    print("FIELDNOTE1422 name=unverified_no_source_in_panel; amt/turnover_12-09..11=NaN_unverified(942); "
          "eps_entry_day_filter=traded[entry]&~luS[entry]_pending_2026-12-14; "
          "gate_is_market_level_not_per_stock")

    # ---- three-book sets + anti-mixing validation on 2026-12-11 data ----
    w4_idx = [int(i) for i in np.where(
        p.LU[s] & ~p.LU[s - 1] & p.main & p.valid[s] & ~p.ISST[s]
        & (p.Cf[s] >= 3) & np.isfinite(p.rp60[s]) & (p.rp60[s] <= 0.5))[0]]
    eps_set = {p.syms[i] for i in eps_idx}
    maska_set = {p.syms[i] for i in maska_idx}
    w4_set = {p.syms[i] for i in w4_idx}
    print(f"BOOKS1422 eps_n={len(eps_set)} eps={sorted(eps_set)} "
          f"maskA_n={len(maska_set)} maskA={sorted(maska_set)} "
          f"W4_n={len(w4_set)} W4={sorted(w4_set)}")
    ok, fails, ov = validate_books(eps_set, maska_set, w4_set)
    print(f"VALIDATE1422 case=real_2026-12-11 ok={int(ok)} fails={fails} overlaps={ov}")
    # mutation tests: each must be caught (ok=0)
    muts = [
        ("eps_leaks_maskA_name", eps_set | {"sh603378"}, maska_set, w4_set),
        ("eps_missing_sz001234", set(), maska_set, w4_set),
        ("maskA_missing_one", eps_set, maska_set - {"sz002816"}, w4_set),
        ("w4_contains_eps_name", eps_set, maska_set, (w4_set - {"sh600127"}) | {"sz001234"}),
        ("w4_n19", eps_set, maska_set, w4_set - {"sh600127"}),
    ]
    caught = 0
    for name, e, m, w in muts:
        ok_m, fails_m, ov_m = validate_books(e, m, w)
        caught += int(not ok_m)
        print(f"VALIDATE1422 case=mut_{name} ok={int(ok_m)} fails={fails_m} overlaps={ov_m}")
    print(f"SUMMARY1422 maskA={len(maska_set)} eps={len(eps_set)} W4={len(w4_set)} "
          f"real_ok={int(ok)} mutations_caught={caught}/{len(muts)} "
          f"gate_above_s={int(gate)} gate_above_prev={int(gate_prev)}")
    print("NOTE1422 register only: no new backtest, no passing candidate claimed; "
          "eps book=1 name, maskA book=4 research pool, W4 book=20 pre-candidates; "
          "mixing the three books on day 1 is the failure this check guards. "
          "Paper only, no orders.")
    print("DONE1422")

if __name__ == "__main__":
    main()
