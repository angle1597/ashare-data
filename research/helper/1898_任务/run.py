"""1888: drift-extrapolation sensitivity of unlabeled351 proxy-excess interval under labeled234 bias drift 2021-23->2024-26 (engine verbatim 1883). Original 1883: labeled234 proxy-error calibration: market-cohort proxy excess minus true industry excess, per-trade diff distribution (based on 1878/1873 engine).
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



# ---------- 1883: labeled234 proxy error = proxy_exc - industry_exc = ind_bench - proxy_bench ----------
# Definitions fixed before running: same 13 market proxies as 1878 (9 static + samecoh/pm5/older/younger),
# same bench construction (ent,ex] daily EW compound, ex-self, main&traded&~bad, no isST filter in bench).
# True industry bench = ind_period_ret ex-self (1878 cov.ind). diff>0 means proxy overstates excess.
# Descriptive only: no selection among proxies, no threshold scan, no extrapolation to unlabeled351.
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
assert len(cov) == 234 and len(nocov) == 351, (len(cov), len(nocov))
print(f"CHECK labeled234={len(cov)} unlabeled351={len(nocov)} total={len(df)}")
print(f"IPO labeled={len(cov)} ipo_med={np.median(cov.iy):.0f} ipo_min={cov.iy.min()} ipo_max={cov.iy.max()} "
      f"labeled_cohorts=" + ",".join(f"{CN[c]}:{int((np.array([cohort(y) for y in cov.iy])==c).sum())}" for c in range(4)) +
      f" industries_hit={cov.g.nunique()}")
def stat(tag, x):
    x = np.array(x, float); x = x[np.isfinite(x)]
    se = x.std(ddof=1) / np.sqrt(len(x)) if len(x) > 1 else np.nan
    print(f"{tag} n={len(x)} mean={x.mean():.4f} med={np.median(x):.4f} sd={x.std(ddof=1):.4f} t={x.mean()/se:.3f} "
          f"se={se:.4f} ci95lo={x.mean()-1.96*se:.4f} ci95hi={x.mean()+1.96*se:.4f} "
          f"p10={np.percentile(x,10):.4f} p90={np.percentile(x,90):.4f} min={x.min():.4f} max={x.max():.4f} win={(x>0).mean():.4f}")
    return x
stat("LABELED234_gross", cov.r)
stat("LABELED234_industry_bench", cov.ind)
stat("LABELED234_industry_exc_true", cov.exc)
stat("LABELED234_industry_exc_net05", cov.exc - 0.005)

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

prox_names = [n for n, _ in GROUPS_DEF] + ["samecoh_mkt", "pm5_mkt", "older_mkt", "younger_mkt"]
recs = []; cache_agg = {}
for _, row in cov.iterrows():
    ent, ex, i, cy = int(row.ent), int(row.ex), int(row.i), int(row.iy); cc = cohort(cy)
    r = dict(ent=ent, ex=ex, i=i, yr=int(row.yr), g=int(row.g), r=float(row.r),
             ind=float(row.ind), exc=float(row.exc), cy=cy, cc=cc)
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
assert len(U) == 234
# identity check: diff defined both ways must agree
for name in prox_names:
    d1 = (U.r - U[name]) - U.exc; d2 = U.ind - U[name]
    assert np.max(np.abs(d1 - d2)) < 1e-12, name
print("CHECK diff_identity proxy_exc-minus-true_exc == ind_bench-minus-proxy_bench max_abs_err<1e-12 all13")

summary = {}
for name in prox_names:
    pexc = U.r - U[name]; diff = pexc - U.exc; ad = diff.abs()
    stat(f"PROXY_{name}_bench", U[name])
    stat(f"PROXY_{name}_exc", pexc)
    stat(f"ERR_{name}_diff_proxyexc_minus_trueexc", diff)
    stat(f"ERR_{name}_absdiff", ad)
    rmse = float(np.sqrt((diff**2).mean())); mae = float(ad.mean())
    corr_exc = float(np.corrcoef(pexc, U.exc)[0, 1]); corr_bench = float(np.corrcoef(U[name], U.ind)[0, 1])
    sign_agree = float((np.sign(pexc) == np.sign(U.exc)).mean())
    sign_agree_net = float((np.sign(pexc - 0.005) == np.sign(U.exc - 0.005)).mean())
    summary[name] = dict(bias=float(diff.mean()), med=float(diff.median()), sd=float(diff.std(ddof=1)),
                         mae=mae, rmse=rmse, p90abs=float(np.percentile(ad, 90)))
    print(f"ERRSUM_{name} bias={diff.mean():.4f} med={diff.median():.4f} sd={diff.std(ddof=1):.4f} "
          f"mae={mae:.4f} rmse={rmse:.4f} med_abs={ad.median():.4f} p90_abs={np.percentile(ad,90):.4f} max_abs={ad.max():.4f} "
          f"share_abs_gt0.5pp={(ad>0.005).mean():.4f} gt1pp={(ad>0.01).mean():.4f} gt2pp={(ad>0.02).mean():.4f} gt5pp={(ad>0.05).mean():.4f} "
          f"corr_exc={corr_exc:.4f} corr_bench={corr_bench:.4f} sign_agree={sign_agree:.4f} sign_agree_net05={sign_agree_net:.4f} "
          f"proxy_exc_mean={pexc.mean():.4f} true_exc_mean={U.exc.mean():.4f}")
biases = {n: summary[n]['bias'] for n in prox_names}
maes = {n: summary[n]['mae'] for n in prox_names}
rmses = {n: summary[n]['rmse'] for n in prox_names}
print(f"ERR_RANGE13 bias_min={min(biases.values()):.4f}({min(biases,key=biases.get)}) bias_max={max(biases.values()):.4f}({max(biases,key=biases.get)}) "
      f"bias_width_pp={(max(biases.values())-min(biases.values()))*100:.4f} "
      f"mae_min={min(maes.values()):.4f}({min(maes,key=maes.get)}) mae_max={max(maes.values()):.4f}({max(maes,key=maes.get)}) "
      f"rmse_min={min(rmses.values()):.4f}({min(rmses,key=rmses.get)}) rmse_max={max(rmses.values()):.4f}({max(rmses,key=rmses.get)})")
# reference magnitudes from 1878 (unlabeled351 proxy-choice interval width 0.3617pp) for scale only, not extrapolation
print(f"SCALE mae_over_1878_interval_width0.3617pp min={min(maes.values())/0.003617:.2f}x max={max(maes.values())/0.003617:.2f}x "
      f"rmse_over_width min={min(rmses.values())/0.003617:.2f}x max={max(rmses.values())/0.003617:.2f}x")
# segments / years / candidate cohort: bias & MAE ranges across 13 proxies (all reported, no selection)
for tag, sub in [("SEG21_23", U[U.yr <= 2023]), ("SEG24_26", U[U.yr >= 2024])] + \
                [(f"YR{y}", U[U.yr == y]) for y in range(2021, 2027)] + \
                [(f"CANDCOH_{CN[c]}", U[U.cc == c]) for c in range(4)]:
    if len(sub) == 0: print(f"{tag} n=0"); continue
    b = {n: float(((sub.r - sub[n]) - sub.exc).mean()) for n in prox_names}
    m = {n: float(((sub.r - sub[n]) - sub.exc).abs().mean()) for n in prox_names}
    print(f"{tag} n={len(sub)} true_exc_mean={sub.exc.mean():.4f} gross_mean={sub.r.mean():.4f} ind_bench_mean={sub.ind.mean():.4f} "
          f"bias13_interval=[{min(b.values()):.4f}({min(b,key=b.get)}),{max(b.values()):.4f}({max(b,key=b.get)})] "
          f"mae13_interval=[{min(m.values()):.4f}({min(m,key=m.get)}),{max(m.values()):.4f}({max(m,key=m.get)})] "
          f"allmain_bias={b['allmain']:.4f} allmain_mae={m['allmain']:.4f} samecoh_bias={b['samecoh_mkt']:.4f} samecoh_mae={m['samecoh_mkt']:.4f}")
# industry bench dispersion vs proxy bench dispersion (per-trade sd)
print(f"DISPERSION ind_bench_sd={U.ind.std(ddof=1):.4f} " +
      " ".join(f"{n}_bench_sd={U[n].std(ddof=1):.4f}" for n in prox_names))
print("TRIALS1883 proxies=13 pre-set as 1878, all reported, no selection; engine verbatim 1878/1873; new_param_search=0; "
      "labeled234 are old-IPO (frozen ~2015 map) so proxy error calibrated here does NOT extrapolate to unlabeled351/new-IPO industry口径未核实; descriptive only")

# ---------- 1888: bias drift 2021-23 -> 2024-26, correction sensitivity for unlabeled351 interval ----------
# Pre-set definitions (no scan, no selection, descriptive only):
#  bias_seg(p) = mean over labeled234 in seg of (proxy_exc - true_industry_exc); delta(p)=bias24-bias21.
#  Unlabeled351 proxy_exc(p)=r-proxy_bench(p), same 13 proxies/bench construction as 1883/1878.
#  Scenarios applied to unlabeled351 mean proxy excess per proxy, interval=[min_p,max_p] across 13:
#   S0 no correction; S1 subtract pooled labeled bias; S2 subtract segment-matched labeled bias per trade segment;
#   S3 drift-extrapolated uniform bias = bias24+delta (=2*bias24-bias21); S4 reverse-drift uniform bias = bias21-delta.
#   ENV envelope = [min_p(mean_p - max_{p,seg}bias_seg), max_p(mean_p - min_{p,seg}bias_seg)] (widest arithmetic bound).
#  All scenarios are arithmetic sensitivity only: labeled are all IPO<=2015, unlabeled mostly IPO>=2016,
#  so corrected numbers are NOT estimates of true industry excess for unlabeled (industry口径未核实).
print("===1888 DRIFT_AND_CORRECTION_SENSITIVITY===")
lab21 = U[U.yr <= 2023]; lab24 = U[U.yr >= 2024]
assert len(lab21) == 139 and len(lab24) == 95, (len(lab21), len(lab24))
bias_pool, bias21, bias24, delta, mae21, mae24 = {}, {}, {}, {}, {}, {}
for name in prox_names:
    d_all = (U.r - U[name]) - U.exc
    d21 = (lab21.r - lab21[name]) - lab21.exc
    d24 = (lab24.r - lab24[name]) - lab24.exc
    bias_pool[name], bias21[name], bias24[name] = float(d_all.mean()), float(d21.mean()), float(d24.mean())
    delta[name] = bias24[name] - bias21[name]
    mae21[name], mae24[name] = float(d21.abs().mean()), float(d24.abs().mean())
    se_d = float(np.sqrt(d21.var(ddof=1)/len(d21) + d24.var(ddof=1)/len(d24)))  # naive, segments treated independent
    print(f"DRIFT_{name} bias21={bias21[name]:.4f} bias24={bias24[name]:.4f} delta={delta[name]:.4f} "
          f"se_delta_naive={se_d:.4f} t_delta_naive={delta[name]/se_d:.3f} bias_pool={bias_pool[name]:.4f} "
          f"mae21={mae21[name]:.4f} mae24={mae24[name]:.4f} mae_delta={mae24[name]-mae21[name]:.4f}")
# anchor checks vs 1883 output.txt segment intervals (rounded 4dp)
chk = [(min(bias21.values()), -0.0002), (max(bias21.values()), 0.0017),
       (min(bias24.values()), 0.0021), (max(bias24.values()), 0.0043),
       (min(bias_pool.values()), 0.0013), (max(bias_pool.values()), 0.0026),
       (min(mae21.values()), 0.0200), (max(mae21.values()), 0.0218),
       (min(mae24.values()), 0.0184), (max(mae24.values()), 0.0238)]
assert all(abs(a-b) < 0.00005 for a, b in chk), chk
print("CHECK1888 labeled segment bias/mae intervals match 1883 output.txt (4dp) all10")
dv = np.array([delta[n] for n in prox_names])
print(f"DRIFT_RANGE13 delta_min={dv.min():.4f}({prox_names[int(dv.argmin())]}) delta_max={dv.max():.4f}({prox_names[int(dv.argmax())]}) "
      f"delta_mean={dv.mean():.4f} delta_med={np.median(dv):.4f} n_delta_pos={int((dv>0).sum())}/13 "
      f"bias21_interval=[{min(bias21.values()):.4f},{max(bias21.values()):.4f}] bias24_interval=[{min(bias24.values()):.4f},{max(bias24.values()):.4f}] "
      f"interval_mid_shift={(min(bias24.values())+max(bias24.values()))/2-(min(bias21.values())+max(bias21.values()))/2:.4f}")

# unlabeled351 proxy benches, same construction
urecs = []
for _, row in nocov.iterrows():
    ent, ex, i, cy = int(row.ent), int(row.ex), int(row.i), int(row.iy); cc = cohort(cy)
    r = dict(ent=ent, ex=ex, i=i, yr=int(row.yr), r=float(row.r), cy=cy, cc=cc)
    for name, _ in GROUPS_DEF:
        s, c, vm, nmem = GS[name]; r[name] = bench_ret(ent, ex, i, s, c, vm)
    r["samecoh_mkt"] = r[["coh_lt2000", "coh_2000_09", "coh_2010_15", "coh_ge2016"][cc]]
    for tag, years in [("pm5_mkt", [y for y in YEARS if abs(y - cy) <= 5]),
                       ("older_mkt", [y for y in YEARS if y < cy]),
                       ("younger_mkt", [y for y in YEARS if y > cy])]:
        key = (tag, cy)
        if key not in cache_agg: cache_agg[key] = agg_years(years)
        s, c, vm, nmem = cache_agg[key]; r[tag] = bench_ret(ent, ex, i, s, c, vm)
    urecs.append(r)
X = pd.DataFrame(urecs)
assert len(X) == 351
x21, x24 = X[X.yr <= 2023], X[X.yr >= 2024]
print(f"UNLAB351 n={len(X)} seg21_n={len(x21)} seg24_n={len(x24)} gross_mean={X.r.mean():.4f} gross_med={X.r.median():.4f} "
      f"gross21_mean={x21.r.mean():.4f} gross24_mean={x24.r.mean():.4f} "
      f"cohorts=" + ",".join(f"{CN[c]}:{int((X.cc==c).sum())}" for c in range(4)) +
      f" ge2016_share={(X.cc==3).mean():.4f} ipo_med={np.median(X.cy):.0f} ipo_min={X.cy.min()} ipo_max={X.cy.max()}")
for y in range(2021, 2027):
    sub = X[X.yr == y]
    print(f"UNLAB_YR{y} n={len(sub)} gross_mean={sub.r.mean() if len(sub) else np.nan:.4f}")

def interval(tag, vals):
    lo_n, hi_n = min(vals, key=vals.get), max(vals, key=vals.get)
    print(f"INTERVAL_{tag} lo={vals[lo_n]:.4f}({lo_n}) hi={vals[hi_n]:.4f}({hi_n}) width_pp={(vals[hi_n]-vals[lo_n])*100:.4f} "
          f"mid={(vals[lo_n]+vals[hi_n])/2:.4f} net05_lo={vals[lo_n]-0.005:.4f} net05_hi={vals[hi_n]-0.005:.4f} "
          f"all_pos={all(v>0 for v in vals.values())} all_net05_pos={all(v>0.005 for v in vals.values())}")
    return vals[lo_n], vals[hi_n]
mean_p = {n: float((X.r - X[n]).mean()) for n in prox_names}
mean21_p = {n: float((x21.r - x21[n]).mean()) for n in prox_names}
mean24_p = {n: float((x24.r - x24[n]).mean()) for n in prox_names}
for n in prox_names:
    print(f"UNLAB_{n} proxy_exc_mean={mean_p[n]:.4f} mean21={mean21_p[n]:.4f} mean24={mean24_p[n]:.4f} "
          f"S1_poolcorr={mean_p[n]-bias_pool[n]:.4f} "
          f"S2_segcorr={(len(x21)*(mean21_p[n]-bias21[n])+len(x24)*(mean24_p[n]-bias24[n]))/len(X):.4f} "
          f"S3_driftextra={mean_p[n]-(bias24[n]+delta[n]):.4f} S4_revdrift={mean_p[n]-(bias21[n]-delta[n]):.4f}")
S0 = dict(mean_p)
S1 = {n: mean_p[n] - bias_pool[n] for n in prox_names}
S2 = {n: (len(x21)*(mean21_p[n]-bias21[n]) + len(x24)*(mean24_p[n]-bias24[n]))/len(X) for n in prox_names}
S3 = {n: mean_p[n] - (bias24[n] + delta[n]) for n in prox_names}
S4 = {n: mean_p[n] - (bias21[n] - delta[n]) for n in prox_names}
lo0, hi0 = interval("S0_nocorr_unlab351", S0)
for tag, S in [("S1_poolbias", S1), ("S2_segbias", S2), ("S3_driftextra_bias24plusdelta", S3), ("S4_revdrift_bias21minusdelta", S4)]:
    lo, hi = interval(tag, S)
    print(f"SHIFT_{tag} lo_shift_pp={(lo-lo0)*100:.4f} hi_shift_pp={(hi-hi0)*100:.4f} mid_shift_pp={((lo+hi)-(lo0+hi0))/2*100:.4f} width_change_pp={((hi-lo)-(hi0-lo0))*100:.4f}")
bmax = max(list(bias21.values()) + list(bias24.values())); bmin = min(list(bias21.values()) + list(bias24.values()))
env_lo, env_hi = min(mean_p.values()) - bmax, max(mean_p.values()) - bmin
print(f"ENVELOPE segbias_extremes bias_min={bmin:.4f} bias_max={bmax:.4f} env_lo={env_lo:.4f} env_hi={env_hi:.4f} "
      f"env_width_pp={(env_hi-env_lo)*100:.4f} env_net05=[{env_lo-0.005:.4f},{env_hi-0.005:.4f}]")
# per-segment unlabeled intervals: raw vs segment-matched correction
for tag, mp, bp in [("SEG21", mean21_p, bias21), ("SEG24", mean24_p, bias24)]:
    interval(tag + "_S0_raw", mp)
    interval(tag + "_segcorr", {n: mp[n] - bp[n] for n in prox_names})
    interval(tag + "_driftextra_uniform", {n: mp[n] - (bias24[n] + delta[n]) for n in prox_names})
print("TRIALS1888 scenarios=5 pre-set (S0-S4)+envelope, proxies=13 pre-set as 1878/1883, all reported, no selection; "
      "new_param_search=0; drift from labeled234 (all IPO<=2015) applied to unlabeled351 (mostly IPO>=2016) is arithmetic "
      "sensitivity only, industry口径未核实, corrected values are not true-industry estimates; descriptive only")

# ---------- 1893: bookkeeping decomposition of 1888 ENV envelope width ----------
# Pre-set definitions (0 param search, descriptive only, industry口径未核实):
#  ENV=[min_p(mean_p)-bmax, max_p(mean_p)-bmin], bmax/bmin over 13 proxies x 2 segments of labeled bias.
#  Identity: W_env = A_proxy + (bmax-bmin), A_proxy=max_p(mean_p)-min_p(mean_p) (=1888 S0 width).
#  Primary split of (bmax-bmin), segment-mean reference:
#   B_drift = mean_p(bias24)-mean_p(bias21) (=mean delta, common segment-mean drift);
#   C_segcomp = (bmax-mean_p(bias24)) + (mean_p(bias21)-bmin)
#     = extreme-vs-segment-mean dispersion at the two ends (extremes drawn from different segments);
#   A+B+C = W_env exactly. NOTE: ENV construction uses no segment weights at all;
#   segment-weight (composition) effect is therefore NOT inside W_env and is quantified as memo ladder
#   S0->S1(pooled labeled weights 139/95)->S2(unlabeled weights 150/201)->ENV(extremes, unweighted).
#  Alternative allocation (reported, not chosen): two-path average between extreme proxies
#   p_bmax=(seg24 argmax), p_bmin=(seg21 argmin): drift_alt=(delta[p_bmax]+delta[p_bmin])/2,
#   within_alt=(bias21[p_bmax]-bias21[p_bmin] + bias24[p_bmax]-bias24[p_bmin])/2; A+drift_alt+within_alt=W_env.
#  Common drift shifts interval level/midpoint, not width; only differential/extreme parts widen.
print("===1893 ENV_WIDTH_DECOMPOSITION===")
pp = lambda x: x * 100
p_mean_hi, p_mean_lo = max(mean_p, key=mean_p.get), min(mean_p, key=mean_p.get)
A_proxy = mean_p[p_mean_hi] - mean_p[p_mean_lo]
seg_bias = [(bias21[n], n, "seg21") for n in prox_names] + [(bias24[n], n, "seg24") for n in prox_names]
bmax_v, p_bmax, seg_bmax = max(seg_bias); bmin_v, p_bmin, seg_bmin = min(seg_bias)
bias_range = bmax_v - bmin_v
W_env = env_hi - env_lo
mean_b21 = float(np.mean([bias21[n] for n in prox_names])); mean_b24 = float(np.mean([bias24[n] for n in prox_names]))
B_drift = mean_b24 - mean_b21
C_hi = bmax_v - mean_b24; C_lo = mean_b21 - bmin_v; C_segcomp = C_hi + C_lo
assert abs(bmax_v - bmax) < 1e-15 and abs(bmin_v - bmin) < 1e-15
assert abs((A_proxy + B_drift + C_segcomp) - W_env) < 1e-12
assert abs(B_drift - float(np.mean([delta[n] for n in prox_names]))) < 1e-12
print(f"ENV1893 env_lo={env_lo:.4f} env_hi={env_hi:.4f} W_env_pp={pp(W_env):.4f} env_mid={(env_lo+env_hi)/2:.4f} "
      f"S0_mid={(lo0+hi0)/2:.4f} mid_shift_pp={pp((env_lo+env_hi)/2-(lo0+hi0)/2):.4f} "
      f"mid_shift_formula_pp={pp(-(bmax_v+bmin_v)/2):.4f}")
print(f"EXTREMES mean_hi={mean_p[p_mean_hi]:.4f}({p_mean_hi}) mean_lo={mean_p[p_mean_lo]:.4f}({p_mean_lo}) "
      f"bmax={bmax_v:.4f}({p_bmax},{seg_bmax}) bmin={bmin_v:.4f}({p_bmin},{seg_bmin}) "
      f"mean_bias21={mean_b21:.4f} mean_bias24={mean_b24:.4f}")
print(f"DECOMP_PRIMARY A_proxy_pp={pp(A_proxy):.4f} share={A_proxy/W_env:.4f} "
      f"B_drift_segmean_pp={pp(B_drift):.4f} share={B_drift/W_env:.4f} "
      f"C_segcomp_extreme_pp={pp(C_segcomp):.4f} share={C_segcomp/W_env:.4f} "
      f"C_hi_pp={pp(C_hi):.4f} C_lo_pp={pp(C_lo):.4f} bias_range_pp={pp(bias_range):.4f} "
      f"sum_pp={pp(A_proxy+B_drift+C_segcomp):.4f} check_diff_pp={pp(A_proxy+B_drift+C_segcomp-W_env):.6f}")
# alternative two-path allocation between extreme proxies
drift_alt = (delta[p_bmax] + delta[p_bmin]) / 2
within_alt = ((bias21[p_bmax] - bias21[p_bmin]) + (bias24[p_bmax] - bias24[p_bmin])) / 2
assert abs((A_proxy + drift_alt + within_alt) - W_env) < 1e-12
print(f"DECOMP_ALT_TWOPATH A_proxy_pp={pp(A_proxy):.4f} share={A_proxy/W_env:.4f} "
      f"drift_alt_pp={pp(drift_alt):.4f} share={drift_alt/W_env:.4f} "
      f"within_alt_pp={pp(within_alt):.4f} share={within_alt/W_env:.4f} "
      f"delta_pbmax_pp={pp(delta[p_bmax]):.4f} delta_pbmin_pp={pp(delta[p_bmin]):.4f} "
      f"within_seg21_pp={pp(bias21[p_bmax]-bias21[p_bmin]):.4f} within_seg24_pp={pp(bias24[p_bmax]-bias24[p_bmin]):.4f} "
      f"sum_pp={pp(A_proxy+drift_alt+within_alt):.4f}")
print(f"BIAS_RANGES range21_pp={pp(max(bias21.values())-min(bias21.values())):.4f} "
      f"range24_pp={pp(max(bias24.values())-min(bias24.values())):.4f} "
      f"range_pool_pp={pp(max(bias_pool.values())-min(bias_pool.values())):.4f} "
      f"delta_range_pp={pp(max(delta.values())-min(delta.values())):.4f} "
      f"delta_min_pp={pp(min(delta.values())):.4f}({min(delta,key=delta.get)}) delta_max_pp={pp(max(delta.values())):.4f}({max(delta,key=delta.get)})")
# proxy component composition (memo, no proxy dropped from any interval)
sorted_means = sorted(mean_p.items(), key=lambda kv: kv[1])
print(f"PROXY_COMP lo={sorted_means[0][1]:.4f}({sorted_means[0][0]}) second_lo={sorted_means[1][1]:.4f}({sorted_means[1][0]}) "
      f"second_hi={sorted_means[-2][1]:.4f}({sorted_means[-2][0]}) hi={sorted_means[-1][1]:.4f}({sorted_means[-1][0]}) "
      f"hi_minus_secondhi_pp={pp(sorted_means[-1][1]-sorted_means[-2][1]):.4f} "
      f"width_excl_hi_memo_pp={pp(sorted_means[-2][1]-sorted_means[0][1]):.4f}")
# segment-composition memo ladder: widths S0/S1/S2/ENV and weight arithmetic
def width_of(vals): return max(vals.values()) - min(vals.values())
W0, W1, W2 = width_of(S0), width_of(S1), width_of(S2)
w21_lab, w24_lab = len(lab21)/234, len(lab24)/234
w21_unl, w24_unl = len(x21)/351, len(x24)/351
eff_diff = {n: (w24_unl - w24_lab) * delta[n] for n in prox_names}  # S2 effective bias minus S1 pooled bias
print(f"LADDER W_S0_pp={pp(W0):.4f} W_S1_pp={pp(W1):.4f} W_S2_pp={pp(W2):.4f} W_ENV_pp={pp(W_env):.4f} "
      f"inc_S0_S1_pp={pp(W1-W0):.4f} inc_S1_S2_pp={pp(W2-W1):.4f} inc_S2_ENV_pp={pp(W_env-W2):.4f} "
      f"inc_sum_pp={pp((W1-W0)+(W2-W1)+(W_env-W2)):.4f}")
print(f"WEIGHTS labeled21={len(lab21)}/234={w21_lab:.4f} labeled24={len(lab24)}/234={w24_lab:.4f} "
      f"unlabeled21={len(x21)}/351={w21_unl:.4f} unlabeled24={len(x24)}/351={w24_unl:.4f} "
      f"w24_diff={w24_unl-w24_lab:.4f} eff_bias_diff_mean_pp={pp(float(np.mean(list(eff_diff.values())))):.4f} "
      f"eff_bias_diff_range_pp=[{pp(min(eff_diff.values())):.4f},{pp(max(eff_diff.values())):.4f}]")
# proxy width by segment vs pooled (segment composition inside A_proxy, memo)
w21_proxy = width_of(mean21_p); w24_proxy = width_of(mean24_p)
print(f"PROXY_SEG_WIDTH seg21_pp={pp(w21_proxy):.4f} seg24_pp={pp(w24_proxy):.4f} pooled_pp={pp(A_proxy):.4f} "
      f"unlabeled_weighted_seg_width_pp={pp(w21_unl*w21_proxy+w24_unl*w24_proxy):.4f} "
      f"pooled_minus_weighted_pp={pp(A_proxy-(w21_unl*w21_proxy+w24_unl*w24_proxy)):.4f}")
print("CHECK1893 identities A+B+C=W_env and A+drift_alt+within_alt=W_env and ladder increments sum to W_env-W_S0, all <1e-12")
print("TRIALS1893 decomposition=2 pre-set allocations (segment-mean primary + extreme-proxy two-path) + memo ladder, "
      "proxies=13 pre-set as 1878/1883/1888, none dropped; new_param_search=0; ENV uses no segment weights; "
      "bias calibrated on labeled234 (all IPO<=2015) applied to unlabeled351 (mostly IPO>=2016) is arithmetic "
      "sensitivity only, industry口径未核实; descriptive only, no pass claim")

# ---------- 1898: envelope construction sensitivity: mean-version vs extreme-version ----------
# Question (from 1893 ladder): S2 (segment-weighted mean-bias correction, width 0.3806pp) -> ENV
#  (drop weights, global extremes over 13 proxies x 2 segments, width 0.8088pp) adds +0.4282pp.
#  How much is "taking extremes" vs "dropping weights", and how sensitive is ENV width to the
#  single extreme cells? Pre-set constructions only (0 param search, all reported, none chosen
#  as the interval; descriptive only, industry口径未核实):
#  M1 S2 weighted-mean (1893): per-proxy segment-matched bias, unlabeled weights 150/201.
#  M2 mean-envelope: bias set = {13-proxy segment-mean biases mean_b21, mean_b24} only;
#     [min_p(mean_p)-max(mean_b), max_p(mean_p)-min(mean_b)], width = A_proxy + B_drift exactly.
#  M3 pooled-mean uniform (memo): single bias = w21*mean_b21+w24*mean_b24; width = A_proxy (level shift only).
#  E1 weighted-extreme: per-segment envelopes ENV21/ENV24 (extremes within segment), endpoints
#     averaged with unlabeled segment weights; width = w21*W21 + w24*W24 (weights kept, extremes taken).
#  E2 global-extreme ENV (1893): weights dropped, extremes over all 26 proxy-segment bias cells.
#  Two paths M1->E2: I) M1->E1 (take extremes, keep weights) ->E2 (drop weights/globalize);
#     II) M1->M2 (collapse to segment-mean envelope: drop per-proxy bias + weights) ->E2 (take proxy extremes).
#     Path II first step is NOT pure weight-dropping; labelled as such. Allocation is order-dependent.
#  One-sided split of M1->E2 and M2->E2 widening into lower-end / upper-end parts.
#  Single-cell sensitivity (memo, no cell dropped from E2): replace bmax by 2nd-largest bias cell,
#     bmin by 2nd-smallest, both; same for mean_p extremes (2nd hi / 2nd lo proxy means).
print("===1898 ENVELOPE_MEAN_VS_EXTREME_SENSITIVITY===")
min_mp, max_mp = min(mean_p.values()), max(mean_p.values())
# M2 mean-envelope
mb_hi, mb_lo = max(mean_b21, mean_b24), min(mean_b21, mean_b24)
m2_lo, m2_hi = min_mp - mb_hi, max_mp - mb_lo
W_M2 = m2_hi - m2_lo
assert abs(W_M2 - (A_proxy + B_drift)) < 1e-12
# M3 pooled-mean uniform
b_pool_mean = w21_unl * mean_b21 + w24_unl * mean_b24
m3_lo, m3_hi = min_mp - b_pool_mean, max_mp - b_pool_mean
assert abs((m3_hi - m3_lo) - A_proxy) < 1e-12
# E1 weighted-extreme: per-segment envelopes
def seg_env(mp, bp):
    return min(mp.values()) - max(bp.values()), max(mp.values()) - min(bp.values())
e21_lo, e21_hi = seg_env(mean21_p, bias21)
e24_lo, e24_hi = seg_env(mean24_p, bias24)
W21, W24 = e21_hi - e21_lo, e24_hi - e24_lo
e1_lo = w21_unl * e21_lo + w24_unl * e24_lo
e1_hi = w21_unl * e21_hi + w24_unl * e24_hi
W_E1 = e1_hi - e1_lo
assert abs(W_E1 - (w21_unl * W21 + w24_unl * W24)) < 1e-12
# segment envelope width identities: Wseg = proxy width seg + bias range seg
assert abs(W21 - (w21_proxy + (max(bias21.values()) - min(bias21.values())))) < 1e-12
assert abs(W24 - (w24_proxy + (max(bias24.values()) - min(bias24.values())))) < 1e-12
s2_lo, s2_hi = min(S2.values()), max(S2.values())
print(f"CONSTRUCT1898 M1_S2_weighted_mean lo={s2_lo:.4f} hi={s2_hi:.4f} width_pp={pp(W2):.4f} mid={(s2_lo+s2_hi)/2:.4f}")
print(f"CONSTRUCT1898 M2_mean_envelope lo={m2_lo:.4f} hi={m2_hi:.4f} width_pp={pp(W_M2):.4f} mid={(m2_lo+m2_hi)/2:.4f} "
      f"mean_b21={mean_b21:.4f} mean_b24={mean_b24:.4f} width_check_AplusB_pp={pp(A_proxy+B_drift):.4f}")
print(f"CONSTRUCT1898 M3_pooled_mean_uniform_memo lo={m3_lo:.4f} hi={m3_hi:.4f} width_pp={pp(m3_hi-m3_lo):.4f} bias={b_pool_mean:.4f}")
print(f"CONSTRUCT1898 E1_weighted_extreme lo={e1_lo:.4f} hi={e1_hi:.4f} width_pp={pp(W_E1):.4f} mid={(e1_lo+e1_hi)/2:.4f} "
      f"ENV21=[{e21_lo:.4f},{e21_hi:.4f}] W21_pp={pp(W21):.4f} ENV24=[{e24_lo:.4f},{e24_hi:.4f}] W24_pp={pp(W24):.4f} "
      f"w21={w21_unl:.4f} w24={w24_unl:.4f}")
print(f"CONSTRUCT1898 E2_global_extreme_ENV lo={env_lo:.4f} hi={env_hi:.4f} width_pp={pp(W_env):.4f} mid={(env_lo+env_hi)/2:.4f}")
# width ratios vs E2 and vs M1
for tag, W in [("M1_S2", W2), ("M2_mean_env", W_M2), ("M3_pooled_mean", m3_hi-m3_lo), ("E1_weighted_extreme", W_E1), ("E2_global_extreme", W_env)]:
    print(f"WIDTH1898 {tag} width_pp={pp(W):.4f} share_of_E2={W/W_env:.4f} excess_over_M1_pp={pp(W-W2):.4f} shortfall_vs_E2_pp={pp(W_env-W):.4f}")
# two paths M1 -> E2 (total +0.4282pp from 1893)
total = W_env - W2
pI_1, pI_2 = W_E1 - W2, W_env - W_E1
pII_1, pII_2 = W_M2 - W2, W_env - W_M2
assert abs(pI_1 + pI_2 - total) < 1e-12 and abs(pII_1 + pII_2 - total) < 1e-12
print(f"PATH1898 total_M1_to_E2_pp={pp(total):.4f} share_of_E2_width={total/W_env:.4f}")
print(f"PATH1898 I_extremes_first M1_to_E1_pp={pp(pI_1):.4f} share_of_total={pI_1/total:.4f} "
      f"E1_to_E2_dropweights_pp={pp(pI_2):.4f} share_of_total={pI_2/total:.4f} sum_pp={pp(pI_1+pI_2):.4f}")
print(f"PATH1898 II_meanenv_first M1_to_M2_pp={pp(pII_1):.4f} share_of_total={pII_1/total:.4f} "
      f"M2_to_E2_proxy_extremes_pp={pp(pII_2):.4f} share_of_total={pII_2/total:.4f} sum_pp={pp(pII_1+pII_2):.4f} "
      f"note_M1_to_M2_mixes_drop_weights_and_collapse_proxy_bias_to_segment_mean")
print(f"PATH1898 allocation_gap_pp extremes_step_I_vs_II={pp(pI_1-pII_2):.4f} weights_step_I_vs_II={pp(pI_2-pII_1):.4f}")
# one-sided widening splits
for tag, lo_a, hi_a in [("M1_to_E2", s2_lo, s2_hi), ("M2_to_E2", m2_lo, m2_hi), ("E1_to_E2", e1_lo, e1_hi), ("M1_to_E1", s2_lo, s2_hi)]:
    lo_b, hi_b = (e1_lo, e1_hi) if tag == "M1_to_E1" else (env_lo, env_hi)
    low_w, up_w = lo_a - lo_b, hi_b - hi_a
    assert abs(low_w + up_w - ((hi_b-lo_b) - (hi_a-lo_a))) < 1e-12
    print(f"ONESIDED1898 {tag} lower_widen_pp={pp(low_w):.4f} upper_widen_pp={pp(up_w):.4f} sum_pp={pp(low_w+up_w):.4f} "
          f"lower_share={low_w/(low_w+up_w) if low_w+up_w != 0 else float('nan'):.4f}")
# single-cell sensitivity: 2nd extremes of bias cells and of proxy means (memo only)
bias_cells = sorted(seg_bias)  # (value, proxy, seg)
bmin2_v, p_bmin2, seg_bmin2 = bias_cells[1]
bmax2_v, p_bmax2, seg_bmax2 = bias_cells[-2]
for tag, blo, bhi in [("bmax_to_2nd", bmin_v, bmax2_v), ("bmin_to_2nd", bmin2_v, bmax_v), ("both_bias_to_2nd", bmin2_v, bmax2_v)]:
    W = (max_mp - blo) - (min_mp - bhi)
    print(f"CELLSENS1898 {tag} width_pp={pp(W):.4f} shrink_vs_E2_pp={pp(W_env-W):.4f} share_of_E2={W/W_env:.4f}")
print(f"CELLSENS1898 bias_cells bmin={bmin_v:.4f}({p_bmin},{seg_bmin}) bmin2={bmin2_v:.4f}({p_bmin2},{seg_bmin2}) "
      f"bmax={bmax_v:.4f}({p_bmax},{seg_bmax}) bmax2={bmax2_v:.4f}({p_bmax2},{seg_bmax2}) "
      f"gap_bmax_pp={pp(bmax_v-bmax2_v):.4f} gap_bmin_pp={pp(bmin2_v-bmin_v):.4f}")
sm = sorted_means
for tag, lo_mp, hi_mp in [("mean_hi_to_2nd", sm[0][1], sm[-2][1]), ("mean_lo_to_2nd", sm[1][1], sm[-1][1]),
                          ("both_mean_to_2nd", sm[1][1], sm[-2][1]),
                          ("all_four_to_2nd", sm[1][1], sm[-2][1])]:
    blo, bhi = (bmin2_v, bmax2_v) if tag == "all_four_to_2nd" else (bmin_v, bmax_v)
    W = (hi_mp - blo) - (lo_mp - bhi)
    print(f"CELLSENS1898 {tag} width_pp={pp(W):.4f} shrink_vs_E2_pp={pp(W_env-W):.4f} share_of_E2={W/W_env:.4f}")
print(f"CELLSENS1898 mean_cells lo={sm[0][1]:.4f}({sm[0][0]}) lo2={sm[1][1]:.4f}({sm[1][0]}) "
      f"hi2={sm[-2][1]:.4f}({sm[-2][0]}) hi={sm[-1][1]:.4f}({sm[-1][0]}) "
      f"gap_hi_pp={pp(sm[-1][1]-sm[-2][1]):.4f} gap_lo_pp={pp(sm[1][1]-sm[0][1]):.4f}")
# mean-vs-extreme bias range comparison (the bias-side width each construction admits)
print(f"BIASSIDE1898 extreme_range_pp={pp(bias_range):.4f} segment_mean_range_pp={pp(abs(B_drift)):.4f} "
      f"weighted_seg_range_pp={pp(w21_unl*(max(bias21.values())-min(bias21.values()))+w24_unl*(max(bias24.values())-min(bias24.values()))):.4f} "
      f"range21_pp={pp(max(bias21.values())-min(bias21.values())):.4f} range24_pp={pp(max(bias24.values())-min(bias24.values())):.4f} "
      f"extreme_over_mean_ratio={bias_range/abs(B_drift):.4f}")
print("CHECK1898 identities M2=A+B, M3=A, E1=w21*W21+w24*W24, Wseg=proxywidthseg+biasrangeseg, "
      "both paths sum to M1->E2 total, one-sided splits sum to width diffs, all <1e-12")
print("TRIALS1898 constructions=5 pre-set (M1 S2 weighted-mean, M2 segment-mean envelope, M3 pooled-mean memo, "
      "E1 weighted per-segment extreme, E2 global extreme ENV) + 2 pre-set paths + one-sided splits + "
      "2nd-extreme cell sensitivity memo; proxies=13 pre-set as 1878/1883/1888/1893, none dropped from E2; "
      "new_param_search=0; bias calibrated on labeled234 (all IPO<=2015) applied to unlabeled351 "
      "(mostly IPO>=2016) is arithmetic sensitivity only, industry口径未核实; descriptive only, no pass claim")
