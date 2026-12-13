"""1878: unlabeled351 vintage-mismatch sensitivity via market cohort proxy benchmarks (based on 1873/1868 engine).
1873: benchmark vintage mismatch (based on 1868 engine). Original 1868 doc: 1851 industry-neutral excess re-estimated on pre-2015-IPO labeled subsample.
Engine/funnel/neutralization verbatim from 1851 run.py (PAT research/helper/1851_industry_neutral/run.py,
sha 697e84c1); 1863 corrected label vintage: bk_members ~2015 frozen snapshot, labeled IPO max 2015-06-29.
Subsets(orig): PRE2016 = labeled & IPO<=2015-12-31 (label-era); PRE2015 = labeled & IPO<2015-01-01 (strict);
IPO2015 complement. Descriptive only, no passing verdict, no threshold scan. Industry口径未核实, proxies are market-level only.
"""
import os, warnings, pickle, collections
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float); AMTBS = bs["amt"].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]} ndays={e0-s0+1}")

# ---------- industry map (restricted unpickler, as 24) ----------
class _Safe(pickle.Unpickler):
    _OK = {'dict':dict,'list':list,'tuple':tuple,'set':set,'frozenset':frozenset,'str':str,
           'int':int,'float':float,'bool':bool,'bytes':bytes,'bytearray':bytearray,
           'complex':complex,'slice':slice,'range':range}
    def find_class(self, module, name):
        if module == 'builtins' and name in self._OK: return self._OK[name]
        raise pickle.UnpicklingError(f'blocked {module}.{name}')
BKPATH = os.path.expanduser("~/workspace/ashare-data/research/data/cache_bk_members.pkl")
with open(BKPATH, 'rb') as f: bk = _Safe(f).load()
ind_names = list(bk.keys()); G = len(ind_names)
raw_members = sum(len(v) for v in bk.values())
code2ind = {}; multi = 0
for gi, name in enumerate(ind_names):
    for code in bk[name]:
        if code in code2ind: multi += 1
        else: code2ind[code] = gi
sym2idx = {x: i for i, x in enumerate(syms)}
stock_ind = np.full(N, -1, dtype=int)
for code, gi in code2ind.items():
    if code in sym2idx: stock_ind[sym2idx[code]] = gi
cov_all = int((stock_ind >= 0).sum()); cov_main = int(((stock_ind >= 0) & main).sum())
print(f"INDUSTRY source=cache_bk_members.pkl STATIC_snapshot(~2026_Sina,not_PIT,unverified_historical) boards={G} "
      f"raw_member_rows={raw_members} unique_codes={len(code2ind)} multi_board_dup_rows={multi} "
      f"covered_universe={cov_all}/{N}={cov_all/N:.4f} covered_main={cov_main}/{int(main.sum())}={cov_main/main.sum():.4f} "
      f"main_no_industry={int(main.sum())-cov_main}")
print("INDUSTRY_NAMES " + " | ".join(f"{g}:{ind_names[g]}(main{int(((stock_ind==g)&main).sum())})" for g in range(G)))

# industry daily EW sums: main members, traded, ~bad, t>0
ind_mask = main & (stock_ind >= 0)
M = np.zeros((G, N))
for g in range(G): M[g, stock_ind == g] = 1.0
valid_day = traded & ~bad & ind_mask[None, :] & (np.arange(T)[:, None] > 0)
ind_sum = (np.where(valid_day, Rc, 0.0)) @ M.T      # T x G
ind_cnt = valid_day.astype(float) @ M.T
# main-board EW (all main, for reference)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])

def ind_period_ret(ent, ex, i, ex_self=True):
    """compound daily industry EW over ent+1..ex; ex-self subtracts own Rc if counted that day."""
    g = stock_ind[i]
    if g < 0: return np.nan
    tot = 1.0
    for t in range(ent+1, ex+1):
        s, c = ind_sum[t, g], ind_cnt[t, g]
        if ex_self and valid_day[t, i]: s -= Rc[t, i]; c -= 1
        if c <= 0: continue
        tot *= (1 + s/c)
    return tot - 1

# ---------- 62 features (1844 verbatim) ----------
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
base_elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
elig_b = base_elig & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0)
def pct_within(x, elig):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
P = np.cumprod(1+Rc, axis=0)
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
mask = elig_b & (pct_within(r20, elig_b) > 0.6) & (pct_within(amt_raw, elig_b) <= 0.2) & (pct_within(off60, elig_b) <= 0.2)
cands = [None]*T
for t in range(s0, e0):
    if not above[t-1]: continue
    idx = np.where(mask[t-1] & traded[t] & elig_b[t])[0]
    if len(idx): cands[t] = idx
pool_tot = sum(len(c) for c in cands[s0:e0] if c is not None)
print(f"FUNNEL62 elig_days_med={np.median(elig_b[s0:e0].sum(1)):.0f} mask_days_med={np.median(mask[s0:e0].sum(1)):.0f} "
      f"gate_days={int(above[s0:e0].sum())}/{e0-s0} cand_days={sum(1 for c in cands[s0:e0] if c is not None)} cand_pool_total={pool_tot}")

def run62(k, cost, Hd=10):
    cash = 1.0; hold = -1; ent = 0; exd = 0; pend = -1
    eq = np.zeros(e0-s0+1); trades = []; held_days = []
    for t in range(s0, e0+1):
        if hold >= 0 and t >= exd and (traded[t, hold] and not dnS[t, hold] or t == e0):
            r = P[t, hold]/P[ent, hold]-1; cash *= (1+r-cost)
            trades.append((ent, t, hold, float(r))); hold = -1
        if t < e0:
            if pend >= 0 and traded[t, pend] and not luS[t, pend]:
                hold = pend; ent = t; exd = t+Hd; pend = -1
            if cands[t] is not None and hold < 0 and pend < 0:
                cl = [int(i) for i in cands[t]]
                rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                i = cl[0]
                if luS[t, i]:
                    rest = [x for x in cl[1:] if not luS[t, x]]
                    if rest: pend = rest[0]
                else:
                    hold = i; ent = t; exd = t+Hd
        if hold >= 0 and t > ent: held_days.append((t, hold))
        eq[t-s0] = cash*P[t, hold]/P[ent, hold] if hold >= 0 else cash
    return eq, trades, held_days

wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values())
def weekly(curves):
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS] for k in range(len(curves))])
def cell(name, curves):
    fin = curves[:, -1]; ext = np.hstack([np.ones((len(curves), 1)), curves])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    eqw = np.cumprod(1+mret[s0:e0+1]); we = weekly(eqw[None, :])[0]; w = weekly(curves)
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(curves))]
    te = [stats.ttest_rel(w[k], we).statistic for k in range(len(curves))]
    segs = []; yrs = []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = curves[:, idx[0]-1] if idx[0] > 0 else np.ones(len(curves))
        segs.append(float(np.median(curves[:, idx[-1]]/base)))
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = curves[:, idx[0]-1] if idx[0] > 0 else np.ones(len(curves))
        yrs.append(float(np.median(curves[:, idx[-1]]/base)))
    print(f"CELL {name} med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
          f"min={fin.min():.4f} max={fin.max():.4f} below1={(fin<1).mean():.4f} ge2={(fin>=2).mean():.4f} "
          f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} seg21_23={segs[0]:.4f} seg24_26={segs[1]:.4f} "
          f"yrs=" + " ".join(f"{2021+i}={y:.4f}" for i, y in enumerate(yrs)) +
          f" wk_t0_med={np.median(t0):.3f} wk_tEW_med={np.median(te):.3f} wk_tEW_p10={np.percentile(te,10):.3f} "
          f"eqw_term={eqw[-1]:.4f} nweeks={len(GROUPS)}")
    return fin

all_trades = []; seed_trades = []; held_all = []
meds = {}
for cost in [0.0025, 0.005, 0.01]:
    curves = []
    for k in range(30):
        eq, tr, hd = run62(k, cost); curves.append(eq)
        if cost == 0.005:
            seed_trades.append(tr); all_trades += tr; held_all += hd
    meds[cost] = float(np.median(cell(f"62_current_flat{cost}", np.array(curves))))
ok = all(abs(meds[c]-must) < 0.00005 for c, must in [(0.0025, 2.9899), (0.005, 2.3442), (0.01, 1.4380)])
print(f"ANCHOR62 meds={[round(meds[c],4) for c in [0.0025,0.005,0.01]]} must=[2.9899,2.3442,1.4380] match={ok}")
if not ok: print("STOP anchor mismatch"); raise SystemExit(1)
print(f"TRADES pooled_seeds={len(all_trades)} per_seed_med={np.median([len(x) for x in seed_trades]):.0f} "
      f"per_seed_range={min(len(x) for x in seed_trades)}-{max(len(x) for x in seed_trades)}")

# ---------- dedup trades + neutralization ----------
dedup = {}
for ent, ex, i, r in all_trades: dedup[(ent, ex, i)] = r
rows = []
for (ent, ex, i), r in sorted(dedup.items()):
    ir = ind_period_ret(ent, ex, i, True); ir_incl = ind_period_ret(ent, ex, i, False)
    rows.append(dict(ent=ent, ex=ex, i=i, yr=int(days[ent][:4]), g=int(stock_ind[i]), r=r,
                     ind=ir, ind_incl=ir_incl, exc=r-ir if np.isfinite(ir) else np.nan,
                     exc_incl=r-ir_incl if np.isfinite(ir_incl) else np.nan,
                     hold=ex-ent, seed_count=sum(1 for tr in seed_trades if (ent, ex, i, r) in tr)))
df = pd.DataFrame(rows)
cov = df[df.g >= 0].copy(); nocov = df[df.g < 0]
print(f"DEDUP unique_trades={len(df)} with_industry={len(cov)}={len(cov)/len(df):.4f} no_industry={len(nocov)} "
      f"unique_stocks={df.i.nunique()} unique_stocks_cov={cov.i.nunique()} hold_days_med={df.hold.median():.0f} "
      f"seed_count_med={df.seed_count.median():.0f} seed_count_max={df.seed_count.max()}")
if len(nocov):
    print(f"NOIND gross_mean={nocov.r.mean():.4f} gross_med={nocov.r.median():.4f} stocks=" +
          ",".join(syms[i] for i in sorted(nocov.i.unique())[:20]))

def summ(tag, sub):
    if len(sub) == 0: print(f"{tag} n=0"); return
    for col in ['r', 'ind', 'exc']:
        x = sub[col].dropna().values
        t = x.mean()/(x.std(ddof=1)/np.sqrt(len(x))) if len(x) > 1 else np.nan
        print(f"{tag} {col} n={len(x)} mean={x.mean():.4f} med={np.median(x):.4f} sd={x.std(ddof=1):.4f} "
              f"t={t:.3f} win={(x>0).mean():.4f} p10={np.percentile(x,10):.4f} p90={np.percentile(x,90):.4f}")
    x = (sub.exc - 0.005).dropna().values
    print(f"{tag} exc_net05 n={len(x)} mean={x.mean():.4f} med={np.median(x):.4f} "
          f"t={x.mean()/(x.std(ddof=1)/np.sqrt(len(x))):.3f} win={(x>0).mean():.4f}")
    xi = sub.exc_incl.dropna().values
    print(f"{tag} exc_incl_self mean={xi.mean():.4f} med={np.median(xi):.4f} "
          f"t={xi.mean()/(xi.std(ddof=1)/np.sqrt(len(xi))):.3f}")
    # share of gross mean explained by industry
    print(f"{tag} ind_share_of_gross_mean={sub.ind.mean()/sub.r.mean() if sub.r.mean()!=0 else np.nan:.4f}")



# ---------- 1878: unlabeled351 market-cohort proxy sensitivity ----------
meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str)
meta['sym'] = meta.code.str.replace('.', '', regex=False)
ipo = dict(zip(meta.sym, meta.ipoDate))
def iyr(i):
    v = ipo.get(syms[i]); return int(v[:4]) if isinstance(v, str) and len(v) >= 4 else -1
iyears = np.array([iyr(i) for i in range(N)])
def cohort(y):
    return -1 if y < 0 else 0 if y < 2000 else 1 if y < 2010 else 2 if y <= 2015 else 3
COH = np.array([cohort(y) for y in iyears])
CN = ["<2000", "2000-09", "2010-15", ">=2016"]
df['iy'] = [iyears[i] for i in df.i]
cov = df[df.g >= 0].copy(); nocov = df[df.g < 0].copy()
print(f"IPO labeled={len(cov)} ipo_med={np.median(cov.iy):.0f} unlabeled={len(nocov)} ipo_med={np.median(nocov.iy):.0f} "
      f"unlabeled_cohorts=" + ",".join(f"{CN[c]}:{int((np.array([cohort(y) for y in nocov.iy])==c).sum())}" for c in range(4)))
print(f"UNLABELED351 gross_mean={nocov.r.mean():.4f} gross_med={nocov.r.median():.4f} sd={nocov.r.std(ddof=1):.4f} "
      f"t={nocov.r.mean()/(nocov.r.std(ddof=1)/np.sqrt(len(nocov))):.3f} win={(nocov.r>0).mean():.4f}")
print(f"LABELED234 industry_exc_mean={cov.exc.mean():.4f} med={cov.exc.median():.4f} "
      f"t={cov.exc.mean()/(cov.exc.std(ddof=1)/np.sqrt(len(cov))):.3f} gross_mean={cov.r.mean():.4f}")

# daily sums/counts per static group and per IPO-year (valid: main & traded & ~bad & t>0, as 1873 market proxy; no isST filter in benchmark, verbatim)
valid_m = main[None, :] & traded & ~bad & (np.arange(T)[:, None] > 0)
def group_sums(mask):
    vm = valid_m & mask[None, :]
    return np.where(vm, Rc, 0.0).sum(1), vm.sum(1).astype(float), vm
GROUPS_DEF = [
    ("allmain", main),
    ("labeled_old", main & (stock_ind >= 0)),
    ("unlabeled", main & (stock_ind < 0)),
    ("coh_lt2000", main & (COH == 0)),
    ("coh_2000_09", main & (COH == 1)),
    ("coh_2010_15", main & (COH == 2)),
    ("coh_ge2016", main & (COH == 3)),
    ("pre2016", main & (iyears > 0) & (iyears <= 2015)),
    ("ge2010", main & (iyears >= 2010)),
]
GS = {}
for name, mask in GROUPS_DEF:
    s, c, vm = group_sums(mask); GS[name] = (s, c, vm, int(mask.sum()))
    print(f"GROUP {name} members={int(mask.sum())}")
YEARS = sorted(set(int(y) for y in iyears if y > 0))
YS = {}
for y in YEARS:
    s, c, vm = group_sums(main & (iyears == y)); YS[y] = (s, c, vm)
def bench_ret(ent, ex, i, s, c, vm):
    tot = 1.0
    for t in range(ent + 1, ex + 1):
        ss, cc = s[t], c[t]
        if vm[t, i]: ss -= Rc[t, i]; cc -= 1
        if cc > 0: tot *= 1 + ss / cc
    return tot - 1
def agg_years(years):
    s = sum(YS[y][0] for y in years); c = sum(YS[y][1] for y in years)
    vm = np.zeros_like(valid_m)
    for y in years: vm |= YS[y][2]
    return s, c, vm, int(sum(int((main & (iyears == y)).sum()) for y in years))

# per-trade proxy bench returns for unlabeled351 (+ same-cohort / pm5 / older / younger dynamic)
prox_names = [n for n, _ in GROUPS_DEF] + ["samecoh_mkt", "pm5_mkt", "older_mkt", "younger_mkt"]
recs = []
cache_agg = {}
for _, row in nocov.iterrows():
    ent, ex, i, cy = int(row.ent), int(row.ex), int(row.i), int(row.iy); cc = cohort(cy)
    r = dict(ent=ent, ex=ex, i=i, yr=int(row.yr), r=float(row.r), cy=cy, cc=cc)
    for name, _ in GROUPS_DEF:
        s, c, vm, nmem = GS[name]; r[name] = bench_ret(ent, ex, i, s, c, vm)
    coh_name = ["coh_lt2000", "coh_2000_09", "coh_2010_15", "coh_ge2016"][cc]
    r["samecoh_mkt"] = r[coh_name]
    for tag, years in [("pm5_mkt", [y for y in YEARS if abs(y - cy) <= 5]),
                       ("older_mkt", [y for y in YEARS if y < cy]),
                       ("younger_mkt", [y for y in YEARS if y > cy])]:
        key = (tag, cy)
        if key not in cache_agg: cache_agg[key] = agg_years(years)
        s, c, vm, nmem = cache_agg[key]; r[tag] = bench_ret(ent, ex, i, s, c, vm); r[tag + "_nmem"] = nmem
    recs.append(r)
U = pd.DataFrame(recs)
def stat(tag, x):
    x = np.array(x, float); x = x[np.isfinite(x)]
    se = x.std(ddof=1) / np.sqrt(len(x)) if len(x) > 1 else np.nan
    print(f"{tag} n={len(x)} mean={x.mean():.4f} med={np.median(x):.4f} sd={x.std(ddof=1):.4f} t={x.mean()/se:.3f} "
          f"se={se:.4f} ci95lo={x.mean()-1.96*se:.4f} ci95hi={x.mean()+1.96*se:.4f} "
          f"p10={np.percentile(x,10):.4f} p90={np.percentile(x,90):.4f} win={(x>0).mean():.4f}")
    return x
exc_means = {}
for name in prox_names:
    stat(f"PROXY_{name}_bench", U[name])
    e = stat(f"PROXY_{name}_exc", U.r - U[name]); exc_means[name] = e.mean()
    stat(f"PROXY_{name}_exc_net05", U.r - U[name] - 0.005)
    stat(f"PROXY_{name}_exc_minus_allmain_paired", (U.r - U[name]) - (U.r - U.allmain))
lo = min(exc_means, key=exc_means.get); hi = max(exc_means, key=exc_means.get)
print(f"SENS_proxy_choice_interval exc_mean_min={exc_means[lo]:.4f}({lo}) exc_mean_max={exc_means[hi]:.4f}({hi}) "
      f"width_pp={(exc_means[hi]-exc_means[lo])*100:.4f} net05_min={exc_means[lo]-0.005:.4f} net05_max={exc_means[hi]-0.005:.4f}")
coh4 = ["coh_lt2000", "coh_2000_09", "coh_2010_15", "coh_ge2016"]
lo4 = min(coh4, key=lambda n: exc_means[n]); hi4 = max(coh4, key=lambda n: exc_means[n])
print(f"SENS_cohort4_only exc_mean_min={exc_means[lo4]:.4f}({lo4}) exc_mean_max={exc_means[hi4]:.4f}({hi4}) width_pp={(exc_means[hi4]-exc_means[lo4])*100:.4f}")
# per-trade extremal (adversarial) bounds: bench = max/min across proxies each trade
for tag, cols in [("cohort4", coh4), ("all13", prox_names)]:
    bmax = U[cols].max(axis=1); bmin = U[cols].min(axis=1)
    stat(f"EXTREMAL_{tag}_bench_spread_max_minus_min", bmax - bmin)
    stat(f"EXTREMAL_{tag}_exc_if_bench_max", U.r - bmax)
    stat(f"EXTREMAL_{tag}_exc_if_bench_min", U.r - bmin)
# segments & years: proxy-choice interval per slice
for tag, sub in [("SEG21_23", U[U.yr <= 2023]), ("SEG24_26", U[U.yr >= 2024])] + \
                [(f"YR{y}", U[U.yr == y]) for y in range(2021, 2027)] + \
                [("COH_ge2016only", U[U.cc == 3]), ("COH_pre2016only", U[U.cc < 3])]:
    if len(sub) == 0: print(f"{tag} n=0"); continue
    means = {n: (sub.r - sub[n]).mean() for n in prox_names}
    l2 = min(means, key=means.get); h2 = max(means, key=means.get)
    stat(f"{tag}_gross", sub.r)
    print(f"{tag} n={len(sub)} exc_mean_interval=[{means[l2]:.4f}({l2}),{means[h2]:.4f}({h2})] width_pp={(means[h2]-means[l2])*100:.4f} "
          f"allmain_exc={means['allmain']:.4f} ge2016_exc={means['coh_ge2016']:.4f} labeled_old_exc={means['labeled_old']:.4f} samecoh_exc={means['samecoh_mkt']:.4f}")
# pooled 585 sensitivity: labeled234 industry exc (known) + unlabeled351 proxy exc
lab_sum = cov.exc.sum()
for name in prox_names:
    pooled = (lab_sum + (U.r - U[name]).sum()) / 585
    print(f"POOLED585 proxy={name} pooled_exc_mean={pooled:.4f} pooled_net05={pooled-0.005:.4f}")
pool_vals = [(lab_sum + (U.r - U[n]).sum()) / 585 for n in prox_names]
print(f"POOLED585_interval min={min(pool_vals):.4f} max={max(pool_vals):.4f} width_pp={(max(pool_vals)-min(pool_vals))*100:.4f}")
bmax = U[prox_names].max(axis=1); bmin = U[prox_names].min(axis=1)
print(f"POOLED585_extremal_all13 min={(lab_sum+(U.r-bmax).sum())/585:.4f} max={(lab_sum+(U.r-bmin).sum())/585:.4f}")
print("TRIALS1878 proxies=13 pre-set market-level (9 static groups + samecoh/pm5/older/younger), all reported, no selection; "
      "engine verbatim 1873/1868; new_param_search=0; industry口径未核实, market proxy cannot substitute industry benchmark; descriptive only")
