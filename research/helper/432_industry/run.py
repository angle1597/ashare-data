#!/usr/bin/env python3
"""432: W4 industry concentration (Shenwan L1 requested, UNVERIFIED locally).

Coverage audit first: local industry sources checked explicitly below.
Shenwan L1 constituent mapping is NOT present locally (only the 31 SW L1
index names/counts, no stock->SW mapping; cninfo sample = 1 stock), so no
SW distribution is fabricated. Proxy = Sina 48-industry current snapshot
2026-12-11 (helper-45 csv, excl. cixingu), static non-PIT, survivorship
bias. Unmapped is NOT an industry and is kept separate, never dropped
silently.

W4 engine as 359/380: t-1 limit-up >=9.5%, t-2 not LU, rp60<=0.5, main
board incl delisted, PIT non-ST at t-1, prev close>=3, entry t open with
open/prevclose in [0.96,0.97], exit en+1 close (defer missing/limit-down),
single stock 10000 yuan, 100-share lot, sequential free=exit+1, uniform
pick among day candidates, entry t<2026-11-30. Anchor: integers
seed=359001 must reproduce 359/380 baseline medians.

New vs 380 (which excluded largest only inside mapped subset): full
signal distribution + HHI (mapped-renormalized and full-sample bounds
given unmapped split unknown) + FULL-sample exclusion arms that keep
unmapped signals (FULL_EXCL_LARGEST/TIE2/TOP3 vs FULL_BASE), plus
executed-trade industry shares in simulation. Largest = by signal count;
tie handled by also reporting the tied second industry arm (diagnostic,
identity data-derived, not a tradable filter). Common uniform stream
seed=432001, 10000 draws, paired. Costs 0.25/0.5/1%. Paper only.
No .pkl is unpickled; npz loaded allow_pickle=False."""
import os, hashlib, math, time, csv
from datetime import date
import numpy as np, pandas as pd
from scipy import stats

t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
NSIM = int(os.environ.get("NSIM", "10000"))
COSTS = np.array([0.0025, 0.005, 0.01]); CLAB = ["0.25%", "0.5%", "1%"]
IND_CSV = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-45/sina_industry_members.csv")
SW_CSV = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-45/index_first_info_sw.csv")
CNINFO_CSV = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-45/stock_industry_change_cninfo.csv")
META_CSV = f"{W}/data/meta.csv"
BK_PKL = os.path.expanduser(
    "~/workspace/ashare-data/research/data/cache_bk_members.pkl")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", IND_CSV,
          SW_CSV, CNINFO_CSV, META_CSV):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} "
          f"bytes={os.path.getsize(f)}")
print(f"AUDIT bk_members_pkl exists={os.path.exists(BK_PKL)} "
      f"bytes={os.path.getsize(BK_PKL) if os.path.exists(BK_PKL) else -1} "
      f"NOT_unpickled_per_instruction content_UNVERIFIED")

# ---- local industry-source coverage audit (no fabrication) ----
sw = pd.read_csv(SW_CSV, dtype=str)
print(f"AUDIT shenwan_L1 index_list rows={len(sw)} cols={list(sw.columns)} "
      f"has_stock_code_col={any('证券' in c or '股票' in c or c.lower()=='code' for c in sw.columns)} "
      f"constituent_mapping=ABSENT shenwan_L1_distribution=UNVERIFIED")
cn = pd.read_csv(CNINFO_CSV, dtype=str)
print(f"AUDIT cninfo_industry_change rows={len(cn)} "
      f"unique_stocks={cn.iloc[:,9].nunique() if cn.shape[1]>9 else 'NA'} "
      f"usable_as_mapping=NO_sample_only")
meta = pd.read_csv(META_CSV, dtype=str, nrows=5)
print(f"AUDIT meta_csv cols={list(meta.columns)} has_industry_col="
      f"{any('indust' in c.lower() or '行业' in c for c in meta.columns)}")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape; di = {x: i for i, x in enumerate(days)}
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003")
                 for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
s0 = di["2021-01-04"]; e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW entry {days[s0]}..{days[e0]} (t<2026-11-30) days={e0-s0+1}")
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)

elig_ew = np.zeros_like(valid)
elig_ew[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_ew.sum(axis=1)
ew_r = np.where(cnt > 0, np.where(elig_ew, R, 0).sum(axis=1)/np.maximum(cnt, 1), 0.0)
ew_r[0] = 0.0

# industry proxy map (346/380 method)
mem = pd.read_csv(IND_CSV, dtype=str)
mem_all = len(mem); mem = mem[mem.sector_name != "次新股"].copy()
sectors = sorted(mem.sector_name.unique()); sec_i = {s: k for k, s in enumerate(sectors)}
sym_i = {s[-6:]: j for j, s in enumerate(syms)}
ind = np.full(N, -1); dup = 0; not_in_panel = 0
for r in mem.itertuples():
    j = sym_i.get(r.code)
    if j is None:
        not_in_panel += 1; continue
    if ind[j] >= 0:
        dup += 1; continue
    ind[j] = sec_i[r.sector_name]
print(f"INDUSTRY proxy=Sina48_current_snapshot_2026-12-11_nonPIT shenwan_L1=UNVERIFIED "
      f"rows={mem_all} excl_xingu={len(mem)} sectors={len(sectors)} "
      f"panel_mapped={int((ind>=0).sum())}/{N} ({(ind>=0).mean():.4f}) "
      f"dup_ignored={dup} csv_codes_not_in_panel={not_in_panel}")

# W4 signals + funnel
sig = {}; stage = dict(lu_fresh=0, elig=0, rp60=0, band=0)
for t in range(2, T):
    if t < s0 or t >= e0: continue
    a = LU[t-1] & ~LU[t-2]
    stage["lu_fresh"] += int((a & main).sum())
    b = a & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3)
    stage["elig"] += int(b.sum())
    cand = np.where(b & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    stage["rp60"] += len(cand)
    if len(cand):
        op = O[t, cand]/Cf[t-1, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        stage["band"] += len(keep)
        if len(keep): sig[t] = keep.astype(int)
all_days = sorted(sig)
nsig = sum(len(v) for v in sig.values())
print(f"FUNNEL main_LU_fresh={stage['lu_fresh']} after_PITnonST_valid_ge3={stage['elig']} "
      f"after_rp60le0.5={stage['rp60']} after_band={stage['band']} "
      f"entry_days={len(sig)} cand_per_day={nsig/len(sig):.3f}")
sig_sym = np.concatenate([sig[t] for t in all_days])
sig_day = np.concatenate([np.full(len(sig[t]), t) for t in all_days])
mapped_mask = ind[sig_sym] >= 0
print(f"COVERAGE W4_signals={nsig} mapped={int(mapped_mask.sum())} "
      f"({mapped_mask.mean():.4f}) unmapped={int((~mapped_mask).sum())} "
      f"({1-mapped_mask.mean():.4f}) unique_signal_stocks={len(set(sig_sym.tolist()))} "
      f"unique_mapped_stocks={len(set(sig_sym[mapped_mask].tolist()))} "
      f"unique_unmapped_stocks={len(set(sig_sym[~mapped_mask].tolist()))}")

def prep(cand_by_day):
    out = {}
    for en, idx in cand_by_day.items():
        idx = np.asarray(idx, dtype=int)
        x = np.full(len(idx), en+1, dtype=int)
        for _ in range(T):
            xc = np.minimum(x, T-1)
            bad = (x < T) & (~np.isfinite(C[xc, idx]) |
                             (valid[xc, idx] & (R[xc, idx] <= -0.095)))
            if not bad.any(): break
            x = np.where(bad, x+1, x)
        ok = (x < T) & np.isfinite(C[np.minimum(x, T-1), idx]) & (x > en)
        xc = np.minimum(x, T-1)
        r = np.where(ok, C[xc, idx]/O[en, idx]-1, 0.0)
        p = O[en, idx]
        sh = np.where(np.isfinite(p) & (p > 0),
                      (10000.0//(np.where(p > 0, p, np.nan)*100))*100, 0)
        f = np.where(sh > 0, sh*p/10000.0, 0.0)
        out[en] = (x, r, f, ok)
    return out

PREP_FULL = prep(sig)
ev_rows = []
for t in all_days:
    x, r, f, ok = PREP_FULL[t]
    for k, i in enumerate(sig[t]):
        ev_rows.append(dict(date=days[t], yr=yrs[t], sym=syms[i], r=float(r[k]),
                            net05=float(r[k]-0.005), ok=bool(ok[k]),
                            ind=sectors[ind[i]] if ind[i] >= 0 else "UNMAPPED"))
ev = pd.DataFrame(ev_rows)
print(f"EVENT n={len(ev)} ok={int(ev.ok.sum())} mean={ev.r.mean():.4f} "
      f"median={ev.r.median():.4f} win={np.mean(ev.r>0):.3f} "
      f"t={ev.r.mean()/(ev.r.std(ddof=1)/math.sqrt(len(ev))):.2f} "
      f"net05_mean={ev.net05.mean():.4f} net05_sum={ev.net05.sum():.4f}")

# ---- distribution + HHI ----
g = ev[ev.ind != "UNMAPPED"].groupby("ind").agg(
    n=("r","size"), mean=("r","mean"), med=("r","median"),
    win=("r", lambda x: (x>0).mean()), net05_sum=("net05","sum"),
    stocks=("sym","nunique")).sort_values("n", ascending=False)
nm = int(mapped_mask.sum()); nu = nsig - nm
shares_m = g.n.values / nm
hhi_m = float((shares_m**2).sum())
shares_f = g.n.values / nsig
hhi_lower = float((shares_f**2).sum())          # unmapped split infinitely
hhi_upper = hhi_lower + (nu/nsig)**2            # unmapped all one industry
ent = float(-(shares_m*np.log(shares_m)).sum())
print(f"CONC mapped_industries_present={len(g)}/{len(sectors)} "
      f"HHI_mapped_renorm={hhi_m:.4f} eff_N={1/hhi_m:.2f} entropy={ent:.4f} "
      f"top1_share_mapped={shares_m[0]:.4f} top3={shares_m[:3].sum():.4f} "
      f"top5={shares_m[:5].sum():.4f} top10={shares_m[:10].sum():.4f}")
print(f"CONC full_sample HHI_bounds=[{hhi_lower:.4f},{hhi_upper:.4f}] "
      f"(lower=unmapped infinitely split, upper=unmapped single industry; "
      f"true value UNVERIFIED) unmapped_share={nu/nsig:.4f} "
      f"top1_share_full={shares_f[0]:.4f} top3_full={shares_f[:3].sum():.4f}")
largest = g.index[0]; second = g.index[1]; top3 = list(g.index[:3])
print(f"LARGEST {largest} n={int(g.n.iloc[0])} second={second} n={int(g.n.iloc[1])} "
      f"tie={int(g.n.iloc[0])==int(g.n.iloc[1])} top3={','.join(top3)} "
      f"n_top3={int(g.n.iloc[:3].sum())}")
print("DIST industry n share_mapped share_full mean med win net05_sum "
      "net05_share_of_total stocks")
for name, r in g.iterrows():
    print(f" DIST {name} n={int(r.n)} share_mapped={r.n/nm:.4f} "
          f"share_full={r.n/nsig:.4f} mean={r['mean']:.4f} med={r.med:.4f} "
          f"win={r.win:.3f} net05_sum={r.net05_sum:.4f} "
          f"net05_share={r.net05_sum/ev.net05.sum():.4f} stocks={int(r.stocks)}")
u = ev[ev.ind == "UNMAPPED"]
print(f" DIST UNMAPPED(not_industry) n={len(u)} share_full={len(u)/nsig:.4f} "
      f"mean={u.r.mean():.4f} med={u.r.median():.4f} win={np.mean(u.r>0):.3f} "
      f"net05_sum={u.net05.sum():.4f} net05_share={u.net05.sum()/ev.net05.sum():.4f} "
      f"stocks={u.sym.nunique()}")
for lab, yset in (("2021-23",{2021,2022,2023}),("2024-26",{2024,2025,2026}),
                  *((str(y),{y}) for y in range(2021,2027))):
    sub = ev[ev.yr.isin(yset)]; subm = sub[sub.ind != "UNMAPPED"]
    if len(subm) == 0:
        print(f"CONC_SEG {lab} n={len(sub)} mapped=0"); continue
    c = subm.ind.value_counts(); sh = c.values/len(subm)
    print(f"CONC_SEG {lab} n={len(sub)} mapped={len(subm)} "
          f"mapped_share={len(subm)/len(sub):.4f} top={c.index[0]}:{int(c.iloc[0])} "
          f"top1_share_mapped={sh[0]:.4f} HHI_mapped={float((sh**2).sum()):.4f} "
          f"industries={len(c)} mean_mapped={subm.r.mean():.4f} "
          f"mean_unmapped={sub[sub.ind=='UNMAPPED'].r.mean() if (sub.ind=='UNMAPPED').any() else float('nan'):.4f}")

# ---- arms ----
def filt(fn):
    out = {}
    for t in all_days:
        idx = sig[t]
        keep = np.array([fn(t, i) for i in idx], dtype=bool)
        if keep.any(): out[t] = idx[keep]
    return out
ARMS = [
    ("FULL_BASE", sig, None),
    ("FULL_EXCL_LARGEST", filt(lambda t,i: not (ind[i]>=0 and sectors[ind[i]]==largest)), "FULL_BASE"),
    ("FULL_EXCL_TIE2", filt(lambda t,i: not (ind[i]>=0 and sectors[ind[i]]==second)), "FULL_BASE"),
    ("FULL_EXCL_TOP3", filt(lambda t,i: not (ind[i]>=0 and sectors[ind[i]] in top3)), "FULL_BASE"),
    ("MAPPED_BASE", filt(lambda t,i: ind[i]>=0), None),
    ("MAPPED_EXCL_LARGEST", filt(lambda t,i: ind[i]>=0 and sectors[ind[i]]!=largest), "MAPPED_BASE"),
    ("UNMAPPED_ONLY", filt(lambda t,i: ind[i]<0), None),
]
KEY = {a[0] for a in ARMS}
for name, cand, _ in ARMS:
    n = sum(len(v) for v in cand.values())
    print(f"ARM_CAND {name}: signals={n} share_of_W4={n/nsig:.4f} entry_days={len(cand)}/{len(all_days)}")
print(f"TRIALS arms={len(ARMS)} x costs=3 = {len(ARMS)*3} cells + distribution/segment diagnostics; "
      f"primary=FULL_EXCL_LARGEST vs FULL_BASE (identity data-derived, diagnostic not filter); "
      f"Bonferroni alpha05/{len(ARMS)*3}={0.05/(len(ARMS)*3):.5f}; W4 rule full-sample chosen")
PREP = {name: prep(cand) for name, cand, _ in ARMS}
CAND = {name: cand for name, cand, _ in ARMS}

wk_key = {}
for t in range(s0, e0+1):
    y, m, dd = map(int, days[t].split("-"))
    wk_key[t] = date(y, m, dd).isocalendar()[:2]
weeks = sorted(set(wk_key.values())); wk_idx = {k: i for i, k in enumerate(weeks)}
ew_wk = np.zeros(len(weeks))
for t in range(s0, e0+1):
    ew_wk[wk_idx[wk_key[t]]] += math.log1p(ew_r[t])
ew_term = float(np.prod(1+ew_r[s0:e0+1]))
ew_eq = np.cumprod(1+ew_r[s0:e0+1])
print(f"BENCH main-board EW terminal={ew_term:.4f} "
      f"mdd={float((ew_eq/np.maximum.accumulate(ew_eq)-1).min()):.4f} weeks={len(weeks)}")

def simulate(name, entry_days, seed=432001, want_weekly=False,
             want_yearly=False, anchor_integers=False, track_ind=False):
    rng = np.random.default_rng(seed); n = NSIM
    free = np.full(n, s0, dtype=int)
    logterm = np.zeros((n, 3)); eq = np.ones((n, 3)); peak = np.ones((n, 3))
    mdd = np.zeros((n, 3)); ntr = np.zeros(n, dtype=int)
    wk = np.zeros((n, len(weeks))) if want_weekly else None
    yr_log = np.zeros((n, 6)) if want_yearly else None
    ind_tr = np.zeros((n, len(sectors)+1), dtype=int) if track_ind else None
    for en in all_days:
        u = rng.random(n) if not anchor_integers else None
        if en not in entry_days or en not in CAND[name]:
            continue
        idx = CAND[name][en]
        x, r, f, ok = PREP[name][en]
        j = rng.integers(len(idx), size=n) if anchor_integers else \
            np.minimum((u*len(idx)).astype(int), len(idx)-1)
        active = (en >= free) & ok[j]
        if not active.any(): continue
        free = np.where(active, x[j]+1, free)
        rec = active & (f[j] > 0)
        if rec.any():
            fac = 1 + f[j][:, None]*(r[j][:, None]-COSTS[None, :])
            fac = np.where(rec[:, None], fac, 1.0)
            logterm += np.log(fac); eq *= fac
            peak = np.maximum(peak, eq); mdd = np.minimum(mdd, eq/peak-1)
            ntr += rec
            if want_weekly: wk[:, wk_idx[wk_key[en]]] += np.log(fac[:, 1])
            if want_yearly: yr_log[:, yrs[en]-2021] += np.log(fac[:, 1])
            if track_ind:
                bucket = np.where(ind[idx[j]] >= 0, ind[idx[j]], len(sectors))
                rows = np.where(rec)[0]
                np.add.at(ind_tr, (rows, bucket[rows]), 1)
    return dict(term=np.exp(logterm), mdd=mdd, ntr=ntr, wk=wk,
                yr=np.exp(yr_log) if want_yearly else None, ind_tr=ind_tr)

anch = simulate("FULL_BASE", set(all_days), seed=359001, anchor_integers=True)
print(f"ANCHOR359 ntr_med={np.median(anch['ntr']):.0f} " +
      " ".join(f"fin{CLAB[ci]}med={np.median(anch['term'][:,ci]):.4f}" for ci in range(3)) +
      f" MDDmed05={np.median(anch['mdd'][:,1]):.4f} (359/380 cited 5.1714/3.6649/1.8365 MDD05=-0.3309 ntr=150)")

res = {}
for name, cand, base in ARMS:
    res[name] = simulate(name, set(all_days), want_weekly=True, want_yearly=True,
                         track_ind=(name == "FULL_BASE"))
    o = res[name]
    print(f"ARM {name} ntr_med={np.median(o['ntr']):.0f} ntr_p10={np.percentile(o['ntr'],10):.0f} "
          f"ntr_p90={np.percentile(o['ntr'],90):.0f}")
    for ci in range(3):
        v = o["term"][:, ci]
        print(f"ARM {name} cost={CLAB[ci]} FIN med={np.median(v):.4f} p10={np.percentile(v,10):.4f} "
              f"p90={np.percentile(v,90):.4f} share>1={np.mean(v>1):.4f} share>2={np.mean(v>2):.4f} "
              f"MDDmed={np.median(o['mdd'][:,ci]):.4f}")
    if base:
        b = res[base]["term"][:, 1]; v = o["term"][:, 1]
        print(f"PAIRED {name} vs {base} cost=0.5%: med_ratio={np.median(v)/np.median(b):.4f} "
              f"paired_ratio_med={np.median(v/b):.4f} share_sims_above={np.mean(v>b):.4f} "
              f"ntr_med_diff={np.median(o['ntr'])-np.median(res[base]['ntr']):.0f}")

# executed-trade industry concentration (FULL_BASE sims)
itr = res["FULL_BASE"]["ind_tr"].astype(float)
tot = itr.sum(axis=1, keepdims=True); shr = itr/np.maximum(tot, 1)
hhi_exec = (shr[:, :len(sectors)]**2).sum(axis=1)
mapped_tr = itr[:, :len(sectors)].sum(axis=1)
shr_m = itr[:, :len(sectors)]/np.maximum(mapped_tr[:, None], 1)
hhi_exec_m = (shr_m**2).sum(axis=1)
print(f"EXEC FULL_BASE trades_med={np.median(tot):.0f} "
      f"unmapped_trade_share_med={np.median(shr[:,-1]):.4f} "
      f"mapped_trade_share_med={np.median(mapped_tr/np.maximum(tot[:,0],1)):.4f} "
      f"HHI_exec_mapped_renorm_med={np.median(hhi_exec_m):.4f} "
      f"p10={np.percentile(hhi_exec_m,10):.4f} p90={np.percentile(hhi_exec_m,90):.4f} "
      f"max_mapped_industry_share_of_mapped_trades_med={np.median(shr_m.max(axis=1)):.4f}")
med_shr_m = np.median(shr_m, axis=0)
order = np.argsort(-med_shr_m)[:10]
print("EXEC_TOP10 median share of mapped trades: " +
      "; ".join(f"{sectors[k]}={med_shr_m[k]:.4f}" for k in order if med_shr_m[k] > 0))

for lab, yset in (("2021-23", {2021,2022,2023}), ("2024-26", {2024,2025,2026})):
    edays = {t for t in all_days if yrs[t] in yset}
    for name in ("FULL_BASE","FULL_EXCL_LARGEST","FULL_EXCL_TIE2","FULL_EXCL_TOP3",
                 "MAPPED_BASE","MAPPED_EXCL_LARGEST"):
        o = simulate(name, edays, seed=432101 if lab=="2021-23" else 432201)
        print(f"SEGMENT {lab} {name} ntr_med={np.median(o['ntr']):.0f} " +
              " ".join(f"fin{CLAB[ci]}med={np.median(o['term'][:,ci]):.4f}" for ci in range(3)) +
              f" MDDmed05={np.median(o['mdd'][:,1]):.4f}")
for yi, y in enumerate(range(2021, 2027)):
    print(f"YEARLY {y} cost=0.5% " + " ".join(
        f"{name}={np.median(res[name]['yr'][:,yi]):.4f}"
        for name in ("FULL_BASE","FULL_EXCL_LARGEST","MAPPED_BASE","MAPPED_EXCL_LARGEST")))
for name in ("FULL_BASE","FULL_EXCL_LARGEST","MAPPED_BASE","MAPPED_EXCL_LARGEST"):
    diff = res[name]["wk"] - ew_wk[None, :]
    ts = diff.mean(1)/(diff.std(1, ddof=1)/math.sqrt(len(weeks)))
    med_i = int(np.argsort(res[name]["term"][:, 1])[NSIM//2])
    t_med, p_med = stats.ttest_1samp(diff[med_i], 0)
    print(f"WEEKLY {name} vs EW cost=0.5% weeks={len(weeks)} per-draw t med={np.median(ts):.2f} "
          f"p10={np.percentile(ts,10):.2f} p90={np.percentile(ts,90):.2f} "
          f"median_terminal_draw t={t_med:.2f} p={p_med:.4f}")
for name, base in (("FULL_EXCL_LARGEST","FULL_BASE"), ("FULL_EXCL_TIE2","FULL_BASE"),
                   ("FULL_EXCL_TOP3","FULL_BASE"), ("MAPPED_EXCL_LARGEST","MAPPED_BASE")):
    diff = res[name]["wk"] - res[base]["wk"]
    sd = diff.std(1, ddof=1); sd[sd == 0] = np.nan
    ts = diff.mean(1)/(sd/math.sqrt(len(weeks)))
    print(f"WEEKLY_PAIRED {name} minus {base} cost=0.5%: mean_diff_med={np.median(diff.mean(1)):.5f} "
          f"per-draw t med={np.nanmedian(ts):.2f} p10={np.nanpercentile(ts,10):.2f} "
          f"p90={np.nanpercentile(ts,90):.2f} share_t>1.96={np.nanmean(ts>1.96):.4f} "
          f"share_t<-1.96={np.nanmean(ts<-1.96):.4f}")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE Shenwan L1 UNVERIFIED (no constituent mapping locally); Sina48 proxy "
      "non-PIT snapshot, unmapped kept separate; largest identity data-derived "
      "diagnostic, not a filter; auction fill/slippage UNVERIFIED; no true rolling "
      "OOS. Paper only, no orders.")
