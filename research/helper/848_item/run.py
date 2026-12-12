#!/usr/bin/env python3
"""848 cold pool (same question as 531; independent rerun, NOT independent evidence) x market-cap tiers (small/mid/large).
Field audit: cache_full5_v2 (OCHLV/days/syms) and bs_aligned_v2 (isST/amt/close_bs)
have NO shares/mktcap field (501 amt20 proxy). BUT data/fin_bs.csv.gz (baostock)
has totalShare/liqaShare with pubDate/statDate -> PIT total cap =
close_bs[s] * totalShare(latest pubDate<=s). Tier = daily elig-universe tercile
of PIT total cap at signal day s (small<=1/3<mid<=2/3<large). Cross-checks:
float cap close_bs*liqaShare, proxy amt_bs/(turn/100), strict pubDate<s,
amt20 proxy (liquidity, NOT cap). Clean calibre 478/501/518: elig[s]
r20>0.6 & amt20<=0.2 & off60<=0.2, gate above[s], t=s+1 close buy skip
sealed-limit/susp, hold10 close sell defer sealed-down/susp, K=8 slot-equal,
seeds0..29, baseline must reproduce 1.9264 @0.5%. Paper only, no orders."""
import os, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
FILES = [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
         f"{W}/turn_aligned_v2.npz", f"{W}/data/fin_bs.csv.gz"]
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}", flush=True)
print(f"ENV numpy={np.__version__} pandas={pd.__version__} scipy={stats.__name__}")
d = np.load(FILES[0], allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]; T, N = C.shape
bs = np.load(FILES[1], allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float); CB = bs["close_bs"].astype(float)
tu = np.load(FILES[2], allow_pickle=False)
assert list(tu["days"]) == days and list(tu["syms"]) == syms
TURN = tu["turn"].astype(float)
print(f"DATA_KEYS cache={list(d.files)} bs={list(bs.files)} turn={list(tu.files)} "
      f"-> no shares/mktcap in panels; fin_bs has totalShare/liqaShare+pubDate (see FIN lines)")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o + 0.5)/len(idx)
    return P_
pr, pa, po = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
mask = elig & (pr > 0.6) & (pa <= 0.2) & (po <= 0.2)
P = np.cumprod(1 + Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1 + mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
di = {x: i for i, x in enumerate(days)}; S, E = di["2021-01-04"], di["2026-11-30"]
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1} gate_above_s_days={int(above[S-1:E-1].sum())}")
base_n = int(elig[S-1:E-1].sum()); print(f"FUNNEL elig_signal_stockdays={base_n} per_day={base_n/(E-S-1):.1f}")
print(f"FUNNEL mask={int(mask[S-1:E-1].sum())} per_day={mask[S-1:E-1].sum()/(E-S-1):.2f} "
      f"zero_cand_signal_days={int((mask[S-1:E-1].sum(1)==0).sum())}/{E-S-1}")
last_tr = np.where(traded.any(0), T-1-np.argmax(traded[::-1], 0), -1); gone = main & (last_tr < E-20)
print(f"DELIST_PROXY main_last_trade_before_{days[E-20]}={int(gone.sum())}/{int(main.sum())} (delisted vs long-suspension not distinguished, unverified)")

# ---------- fin_bs PIT share grids (526 method) ----------
fin = pd.read_csv(f"{W}/data/fin_bs.csv.gz", dtype=str, keep_default_na=False)
print("FIN_SOURCE fin_bs.csv.gz (converted from fin_bs.parquet; parquet unreadable by system python, no pyarrow)")
fin["code6"] = fin["code"].str.replace(".", "", regex=False).str[-6:]
codes = {s[-6:]: i for i, s in enumerate(syms)}
fin["si"] = fin["code6"].map(codes)
n_unmapped = int(fin["si"].isna().sum()); fin = fin[fin["si"].notna()].copy()
for c in ["totalShare", "liqaShare"]:
    fin[c] = pd.to_numeric(fin[c], errors="coerce")
day_ord = np.array([pd.Timestamp(x).toordinal() for x in days])
print(f"FIN rows={len(fin)} unmapped_rows={n_unmapped} codes={fin['code6'].nunique()} "
      f"pub {fin.pubDate.min()}..{fin.pubDate.max()} stat {fin.statDate.min()}..{fin.statDate.max()} "
      f"totalShare_missing={fin.totalShare.isna().mean():.4f} liqaShare_missing={fin.liqaShare.isna().mean():.4f} "
      f"totalShare_le0={int((fin.totalShare<=0).sum())} liqaShare_le0={int((fin.liqaShare<=0).sum())}")
panel_codes = set(s[-6:] for s, mm in zip(syms, main) if mm)
print(f"FIN panel_main_codes_absent_from_fin={len(panel_codes - set(fin['code6']))} fin_codes_not_in_panel_main={len(set(fin['code6']) - panel_codes)}")
def grid(field, strict=False):
    dord = np.array([pd.Timestamp(x).toordinal() for x in fin["pubDate"]])
    sord = np.array([pd.Timestamp(x).toordinal() for x in fin["statDate"]])
    eff = np.searchsorted(day_ord, dord, side="right" if strict else "left")
    si = fin["si"].to_numpy(dtype=int); val = fin[field].to_numpy(dtype=float)
    ok = eff < T
    eff, si, val, sord = eff[ok], si[ok], val[ok], sord[ok]
    order = np.lexsort((sord, eff))
    g = np.full((T, N), np.nan); has = np.zeros((T, N), bool)
    g[eff[order], si[order]] = val[order]; has[eff[order], si[order]] = True
    for t in range(1, T):
        miss = ~has[t]; g[t, miss] = g[t-1, miss]; has[t, miss] = has[t-1, miss]
    return g, has
TS, TS_has = grid("totalShare"); LS, _ = grid("liqaShare"); TS_strict, _ = grid("totalShare", strict=True)
# PIT caps at signal day s: close_bs[s] (unadjusted bs close) x shares known by s
CAP = np.where(np.isfinite(CB) & (CB > 0) & np.isfinite(TS) & (TS > 0), CB*TS, np.nan)
FCAP = np.where(np.isfinite(CB) & (CB > 0) & np.isfinite(LS) & (LS > 0), CB*LS, np.nan)
CAP_STRICT = np.where(np.isfinite(CB) & (CB > 0) & np.isfinite(TS_strict) & (TS_strict > 0), CB*TS_strict, np.nan)
PROXY = np.where(np.isfinite(AMT_BS) & (AMT_BS > 0) & np.isfinite(TURN) & (TURN > 0), AMT_BS/(TURN/100.0), np.nan)
cap_ok = elig & np.isfinite(CAP)
pcap = pct(np.log(np.where(np.isfinite(CAP), CAP, np.nan)), cap_ok)
pfcap = pct(np.log(np.where(np.isfinite(FCAP), FCAP, np.nan)), elig & np.isfinite(FCAP))
pproxy = pct(np.log(np.where(np.isfinite(PROXY), PROXY, np.nan)), elig & np.isfinite(PROXY))
pcap_strict = pct(np.log(np.where(np.isfinite(CAP_STRICT), CAP_STRICT, np.nan)), elig & np.isfinite(CAP_STRICT))
def tier_of(p):
    t = np.full((T, N), -1, dtype=int)
    t[np.isfinite(p) & (p <= 1/3)] = 0; t[np.isfinite(p) & (p > 1/3) & (p <= 2/3)] = 1
    t[np.isfinite(p) & (p > 2/3)] = 2
    return t
TIER = tier_of(pcap)
# price-basis diagnostic: cache C vs bs close_bs on traded main cells in window
sel = traded[S:E] & main & np.isfinite(CB[S:E]) & (CB[S:E] > 0)
ratio = (C[S:E][sel]/CB[S:E][sel])
print(f"PRICE_BASIS C/close_bs n={int(sel.sum())} med={np.median(ratio):.4f} p10={np.percentile(ratio,10):.4f} "
      f"p90={np.percentile(ratio,90):.4f} share_|ratio-1|>0.01={float((np.abs(ratio-1)>0.01).mean()):.4f} (cap uses close_bs, not Cf)")
print(f"CAP_COVERAGE elig_stockdays_window cap_finite={int(cap_ok[S-1:E-1].sum())}/{base_n} "
      f"share={cap_ok[S-1:E-1].sum()/base_n:.4f}")

# ---------- candidates ----------
gate = np.zeros(T, bool); gate[S:E] = above[S-1:E-1]
def build_cand(sig_mask):
    cand = [None]*T; skip = 0; denom = 0
    for t in range(S, E):
        if above[t-1]:
            b = sig_mask[t-1] & traded[t]; denom += int(b.sum())
            idx = np.where(b & ~luS[t])[0]; skip += int(b.sum() - len(idx))
            if len(idx): cand[t] = idx
    return cand, skip, denom
cand_all, skip, denom = build_cand(mask)
tot = sum(len(c) for c in cand_all if c is not None)
print(f"FUNNEL CLEAN cand_total={tot} denom={denom} skip_lu_or_susp={skip} skip_rate={skip/max(denom,1):.4f} "
      f"cand_from_gone={sum(int(gone[c].sum()) for c in cand_all if c is not None)} cand_days={sum(1 for c in cand_all[S:E] if c is not None)}")
TIER_NAMES = ["SMALL", "MID", "LARGE"]
cand_tier = {}
for k in range(3):
    cand_tier[k], sk, dn = build_cand(mask & (TIER == k))
    n = sum(len(c) for c in cand_tier[k] if c is not None)
    caps = np.concatenate([CAP[t-1, cand_tier[k][t]] for t in range(S, E) if cand_tier[k][t] is not None]) if n else np.array([np.nan])
    pas = np.concatenate([pa[t-1, cand_tier[k][t]] for t in range(S, E) if cand_tier[k][t] is not None]) if n else np.array([np.nan])
    print(f"TIER {TIER_NAMES[k]} cand={n} share_of_clean={n/tot:.4f} cand_days={sum(1 for c in cand_tier[k][S:E] if c is not None)} "
          f"cap_CNY p10={np.nanpercentile(caps,10):.4g} med={np.nanmedian(caps):.4g} p90={np.nanpercentile(caps,90):.4g} "
          f"amt20_pctile_med={np.nanmedian(pas):.4f}")
n_missing = tot - sum(sum(len(c) for c in cand_tier[k] if c is not None) for k in range(3))
caps_all = np.concatenate([CAP[t-1, cand_all[t]] for t in range(S, E) if cand_all[t] is not None])
print(f"TIER MISSING_CAP cand={n_missing} share={n_missing/tot:.4f}; ALL cand cap_CNY p10={np.nanpercentile(caps_all,10):.4g} "
      f"med={np.nanmedian(caps_all):.4g} p90={np.nanpercentile(caps_all,90):.4g}")
# tier agreement diagnostics on clean candidates (signal-day values)
def cand_vals(mat):
    return np.concatenate([mat[t-1, cand_all[t]] for t in range(S, E) if cand_all[t] is not None])
for lab, p in [("floatcap_liqa", pfcap), ("proxy_amt_turn", pproxy), ("totalcap_strict_pub", pcap_strict)]:
    a, b = cand_vals(pcap), cand_vals(p)
    ok = np.isfinite(a) & np.isfinite(b)
    ta = np.digitize(a[ok], [1/3, 2/3]); tb = np.digitize(b[ok], [1/3, 2/3])
    print(f"AGREE {lab} vs totalcap_tercile n={int(ok.sum())} same_tier_share={float((ta==tb).mean()):.4f} "
          f"spearman={stats.spearmanr(a[ok], b[ok]).statistic:.4f}")
a, b = cand_vals(CAP), cand_vals(PROXY); ok = np.isfinite(a) & np.isfinite(b) & (a > 0) & (b > 0)
print(f"AGREE proxy_vs_floatcap_level n={int(ok.sum())} med_ratio_proxy/floatcap={np.median(b[ok]/cand_vals(FCAP)[ok]):.4f} "
      f"(proxy~float cap, not total cap; amt20 alone is liquidity not cap)")
cand_rand, _, _ = build_cand(elig)

# ---------- slot engine (501 slot_equal verbatim) ----------
def run_port(cand, seeds, start=S, end=E, K=8, Hd=10, costs=(0.0, 0.0025, 0.005, 0.01)):
    costs = np.array(costs); nc = len(costs)
    fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
    curves = []; occ = np.zeros((len(seeds), end-start+1))
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; alloc = [None]*K
        eq = np.zeros((end-start+1, nc)); tl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    gross = P[t, i]/P[ent[j], i]
                    cap[j] = alloc[j]*(gross - costs); tl += 1; hold[j] = -1; alloc[j] = None
            if t < end and gate[t] and cand[t] is not None and len(cand[t]):
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cand[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; alloc[j] = cap[j].copy()
            occ[si, t-start] = sum(1 for h in hold if h >= 0)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = alloc[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0)
        fin[si] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[si] = (eq/pk - 1).min(0)
        curves.append(eq); ntr[si] = tl
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ)
COSTS = ["0%", "0.25%", "0.5%", "1%"]
def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))}")
# 472 baseline
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
elig_b = np.zeros_like(valid); elig_b[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_b.sum(1); r_b = np.where(cnt > 0, np.where(elig_b, R, 0).sum(1)/np.maximum(cnt, 1), 0.0)
months = {}
for t in range(S, E):
    idx = np.where(elig_b[t])[0]; nxt = np.where(elig_b[t+1])[0]
    w = np.zeros(N); w[idx] = (1.0/len(idx))*(1+R[t, idx])/(1+r_b[t])
    tgt = np.zeros(N); tgt[nxt] = 1.0/len(nxt)
    months[days[t][:7]] = months.get(days[t][:7], 0.0) + 0.5*np.abs(w-tgt).sum()
def base_curve(rate):
    eq = np.ones(E-S+1); v = 1.0
    for i, t in enumerate(range(S, E+1)):
        v *= (1 + r_b[t])
        if t == E or days[t+1][:7] != days[t][:7]: v *= (1 - rate*months.get(days[t][:7], 0.0))
        eq[i] = v
    return eq
for rate, lab in ((0.0, "gross"), (0.0025, "0.25%"), (0.005, "0.5%"), (0.01, "1%")):
    eq = base_curve(rate); pk = np.maximum.accumulate(eq); s1 = eq[di["2023-12-29"]-S]
    print(f"BASE472 cost={lab} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f} seg21-23={s1:.4f} seg24-26={eq[-1]/s1:.4f}")
def weekly_vals(dates, lr):
    out = {}
    for x, v in zip(dates, lr):
        kk = dt.date.fromisoformat(x).isocalendar()[:2]; out[kk] = out.get(kk, 0.0) + v
    return np.array(list(out.values()))
dd = days[S+1:E+1]
wb_gross = weekly_vals(dd, np.diff(np.log(base_curve(0.0))))
def wk_of(o):
    curves = o["curves"][:, :, 2]; lr = np.diff(np.log(np.maximum(curves, 1e-12)), axis=1)
    return np.array([weekly_vals(dd, lr[i]) for i in range(lr.shape[0])]).mean(0)
def weekly_report(label, o, refs):
    wk = wk_of(o)
    for ref_wk, lab in refs:
        ex = wk - ref_wk; tt, pp = stats.ttest_1samp(ex, 0)
        print(f"WEEKLY {label}@0.5% vs {lab}: n={len(wk)} excess={ex.mean()*100:.4f}%/wk t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
    return wk
def seg_year(label, cand):
    for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
        s0 = di[next(x for x in days if x >= a)]; e0 = max(i for i, x in enumerate(days) if x <= b)
        o = run_port(cand, range(30), start=s0, end=e0)
        print(f"SEGMENT {seg} {label} standalone: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS)), flush=True)
    for y in range(2021, 2027):
        s0 = S if y == 2021 else di[next(x for x in days if x >= f"{y}-01-01")]
        e0 = E if y == 2026 else max(i for i, x in enumerate(days) if x <= f"{y}-12-31")
        o = run_port(cand, range(30), start=s0, end=e0)
        print(f"YEAR {y} {days[s0]}..{days[e0]} {label}: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS))
              + f" occ={o['occ'].mean():.2f}", flush=True)

print("TRIALS 848 (rerun of 531 question, same data/calibre): 3 cap tiers (predefined universe terciles, no threshold search) + BASE + RAND = 5 arms x 3 costs(+gross); "
      "prior family ~15000 sets; tiering is descriptive, picking best tier post hoc is selection")
arms = [("BASE_all", cand_all, range(30))] + \
       [(f"TIER_{TIER_NAMES[k]}", cand_tier[k], range(30)) for k in range(3)] + \
       [("RAND_elig", cand_rand, range(1000, 1030))]
wks = {}
for lab, cand, seeds in arms:
    o = run_port(cand, seeds)
    for ci, c in enumerate(COSTS):
        print(f"FULL {lab} cost={c}: {summ(o,ci)} occ_mean={o['occ'].mean():.2f}", flush=True)
    wks[lab] = wk_of(o)
for lab, cand, seeds in arms:
    refs = [(wb_gross, "BASE472_gross")]
    if lab != "BASE_all": refs.append((wks["BASE_all"], "BASE_all"))
    if lab != "RAND_elig": refs.append((wks["RAND_elig"], "RAND_elig"))
    wk = wks[lab]
    for ref_wk, rlab in refs:
        ex = wk - ref_wk; tt, pp = stats.ttest_1samp(ex, 0)
        print(f"WEEKLY {lab}@0.5% vs {rlab}: n={len(wk)} excess={ex.mean()*100:.4f}%/wk t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
for a_, b_ in [("TIER_SMALL", "TIER_MID"), ("TIER_SMALL", "TIER_LARGE"), ("TIER_MID", "TIER_LARGE")]:
    ex = wks[a_] - wks[b_]; tt, pp = stats.ttest_1samp(ex, 0)
    print(f"WEEKLY_DIFF {a_}-{b_}@0.5%: excess={ex.mean()*100:.4f}%/wk t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")

# event basket per tier (all clean candidates, overlapping, not independent)
def event(cand, label):
    rows = []
    for t in range(S, E):
        if cand[t] is None: continue
        for i in cand[t]:
            x = t + 10
            while x < E and not (traded[x, i] and not dnS[x, i]): x += 1
            if x >= E: continue
            rows.append((days[t], P[x, i]/P[t, i] - 1))
    g = np.array([r[1] for r in rows]); yrs = np.array([int(r[0][:4]) for r in rows])
    for cost in (0.0025, 0.005, 0.01):
        net = g - cost
        print(f"EVENT {label} cost={cost:.4f} n={len(g)} net_mean={net.mean()*100:.4f}% net_med={np.median(net)*100:.4f}% win={float((net>0).mean()):.4f}")
    net = g - 0.005
    k = int(np.ceil(0.05*len(net))); ex_top = np.sort(net)[:-k] if k else net
    print(f"EVENT {label} ex_top5pct@0.5% n={len(ex_top)} net_mean={ex_top.mean()*100:.4f}%")
    for seg, sel in [("2021-23", yrs <= 2023), ("2024-26", yrs >= 2024)] + [(str(y), yrs == y) for y in range(2021, 2027)]:
        if sel.sum():
            print(f"EVENT_SEG {label} {seg} n={int(sel.sum())} net_mean@0.5%={net[sel].mean()*100:.4f}% win={float((net[sel]>0).mean()):.4f}")
for lab, cand, seeds in arms[:4]:
    event(cand, lab)
for lab, cand, seeds in arms[:4]:
    seg_year(lab, cand)
print("NOTE PIT cap = close_bs[s]*totalShare(latest pubDate<=s); pubDate intraday timing unknown (strict agreement above); "
      "fin_bs restated values cannot be detected locally (no vintage archive) => revision lookahead unverified; "
      "shares update only at disclosure, cap between disclosures moves with price only; amt20 proxy is liquidity NOT cap "
      "(all candidates amt20 pctile<=0.2 by construction, tercile-by-amt20 would label ~all small); "
      "segment/year standalone=pseudo-OOS, no true rolling OOS; slippage beyond cost unverified; Cf split-only dividend unverified. Paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s")
print("DONE")
