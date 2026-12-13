"""1868: 1851 industry-neutral excess re-estimated on pre-2015-IPO labeled subsample.
Engine/funnel/neutralization verbatim from 1851 run.py (PAT research/helper/1851_industry_neutral/run.py,
sha 697e84c1); 1863 corrected label vintage: bk_members ~2015 frozen snapshot, labeled IPO max 2015-06-29.
Subsets: PRE2016 = labeled & IPO<=2015-12-31 (label-era); PRE2015 = labeled & IPO<2015-01-01 (strict);
IPO2015 complement. Descriptive only, no passing verdict, no threshold scan.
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


# ---------- 1868: IPO vintage subsets ----------
meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str)
meta['sym'] = meta.code.str.replace('.', '', regex=False)
ipo = dict(zip(meta.sym, meta.ipoDate)); nm = dict(zip(meta.sym, meta.name))
df['ipo'] = [ipo.get(syms[i]) for i in df.i]
cov = df[df.g >= 0].copy(); nocov = df[df.g < 0].copy()
print(f"IPO meta rows={len(meta)} dedup_trades={len(df)} labeled={len(cov)} labeled_with_ipo={cov.ipo.notna().sum()} "
      f"labeled_ipo_max={cov.ipo.max()} labeled_ipo_min={cov.ipo.min()} "
      f"unlabeled={len(nocov)} unlabeled_with_ipo={nocov.ipo.notna().sum()} unlabeled_ipo_med_year={np.median([int(x[:4]) for x in nocov.ipo.dropna()]):.0f}")
def subset(tag, sub):
    yrs=[int(x[:4]) for x in sub.ipo.dropna()]
    print(f"SUBSET {tag} n_trades={len(sub)} share_of_labeled234={len(sub)/len(cov):.4f} share_of_dedup585={len(sub)/len(df):.4f} "
          f"unique_stocks={sub.i.nunique()} ipo_med_year={np.median(yrs) if yrs else float('nan'):.0f} ipo_max={sub.ipo.max() if len(sub) else 'NA'}")
    summ(tag, sub)
    return sub
pre2016 = cov[cov.ipo <= "2015-12-31"]
pre2015 = cov[cov.ipo < "2015-01-01"]
ipo2015 = cov[(cov.ipo >= "2015-01-01") & (cov.ipo <= "2015-12-31")]
post2015_lab = cov[cov.ipo > "2015-12-31"]
subset("ALL_LABELED_1851", cov)
subset("PRE2016_LABELED", pre2016)
subset("PRE2015_STRICT_LABELED", pre2015)
subset("IPO2015_LABELED", ipo2015)
print(f"SUBSET POST2015_LABELED n_trades={len(post2015_lab)} (expect 0 per 1863)")
# identity check PRE2016 vs ALL
print(f"IDENTITY pre2016_equals_all_labeled={len(pre2016)==len(cov)} exc_mean_diff={pre2016.exc.mean()-cov.exc.mean():.10f}")
# segments for strict pre2015 and ipo2015
for tag, sub in [("PRE2015_SEG21_23", pre2015[pre2015.yr<=2023]), ("PRE2015_SEG24_26", pre2015[pre2015.yr>=2024]),
                 ("IPO2015_SEG21_23", ipo2015[ipo2015.yr<=2023]), ("IPO2015_SEG24_26", ipo2015[ipo2015.yr>=2024])]:
    print(f"SUBSET {tag} n_trades={len(sub)} unique_stocks={sub.i.nunique()}")
    summ(tag, sub)
for y in range(2021,2027):
    sub=pre2015[pre2015.yr==y]
    x=sub.exc.values; xn=x-0.005
    print(f"PRE2015_YR{y} n={len(sub)} exc_mean={x.mean() if len(x) else float('nan'):.4f} exc_t={x.mean()/(x.std(ddof=1)/np.sqrt(len(x))) if len(x)>1 else float('nan'):.3f} "
          f"net05_mean={xn.mean() if len(x) else float('nan'):.4f} net05_t={xn.mean()/(xn.std(ddof=1)/np.sqrt(len(xn))) if len(x)>1 else float('nan'):.3f}")
# unlabeled gross for selection-bias contrast (no industry excess possible)
x=nocov.r.values
print(f"UNLABELED gross n={len(x)} mean={x.mean():.4f} med={np.median(x):.4f} t={x.mean()/(x.std(ddof=1)/np.sqrt(len(x))):.3f} win={(x>0).mean():.4f} "
      f"ipo>=2016_share={np.mean([int(v[:4])>=2016 for v in nocov.ipo.dropna()]):.4f} unique_stocks={nocov.i.nunique()}")
# candidate pool shares
cand_pairs=[(t,int(i)) for t in range(s0,e0) if cands[t] is not None for i in cands[t]]
def cand_share(tag, pred):
    sd=sum(1 for _,i in cand_pairs if pred(i)); uniq=len(set(i for _,i in cand_pairs if pred(i)))
    print(f"CAND {tag} stockdays={sd}/{len(cand_pairs)}={sd/len(cand_pairs):.4f} unique_stocks={uniq}")
cand_share("all", lambda i: True)
cand_share("labeled_pre2016", lambda i: stock_ind[i]>=0 and isinstance(ipo.get(syms[i]),str) and ipo[syms[i]]<="2015-12-31")
cand_share("labeled_pre2015_strict", lambda i: stock_ind[i]>=0 and isinstance(ipo.get(syms[i]),str) and ipo[syms[i]]<"2015-01-01")
cand_share("labeled_ipo2015", lambda i: stock_ind[i]>=0 and isinstance(ipo.get(syms[i]),str) and "2015-01-01"<=ipo[syms[i]]<="2015-12-31")
cand_share("unlabeled", lambda i: stock_ind[i]<0)
cand_share("unlabeled_ipo>=2016", lambda i: stock_ind[i]<0 and isinstance(ipo.get(syms[i]),str) and ipo[syms[i]]>="2016-01-01")
# main board vintage shares
for tag, pred in [("main_labeled_pre2016", lambda i: main[i] and stock_ind[i]>=0 and isinstance(ipo.get(syms[i]),str) and ipo[syms[i]]<="2015-12-31"),
                  ("main_labeled_pre2015", lambda i: main[i] and stock_ind[i]>=0 and isinstance(ipo.get(syms[i]),str) and ipo[syms[i]]<"2015-01-01"),
                  ("main_labeled_ipo2015", lambda i: main[i] and stock_ind[i]>=0 and isinstance(ipo.get(syms[i]),str) and "2015-01-01"<=ipo[syms[i]]<="2015-12-31")]:
    n=sum(1 for i in range(N) if pred(i)); print(f"MAIN {tag} n={n}/{int(main.sum())}={n/main.sum():.4f}")
# industry benchmark membership vintage (benchmark itself = labeled main only)
bench=[i for i in range(N) if main[i] and stock_ind[i]>=0]
by=[int(ipo[syms[i]][:4]) for i in bench if isinstance(ipo.get(syms[i]),str)]
print(f"BENCH labeled_main_members={len(bench)} with_ipo={len(by)} ipo_med_year={np.median(by):.0f} ipo_max={max(ipo[syms[i]] for i in bench if isinstance(ipo.get(syms[i]),str))} ipo>=2016={np.mean([y>=2016 for y in by]):.4f}")
# OLS strict pre2015
for tag, sub in [("PRE2015_STRICT", pre2015), ("IPO2015", ipo2015)]:
    if len(sub)>2:
        s2,a2,rv2,pv2,_=stats.linregress(sub.ind.values, sub.r.values)
        print(f"OLS {tag} n={len(sub)} beta={s2:.4f} alpha={a2:.4f} corr={rv2:.4f} p={pv2:.4g}")
print("TRIALS1868 subsets=2 definitions (pre2016 label-era, pre2015 strict) + 2015 complement; "
      "engine/funnel/neutralization verbatim 1851; new_param_search=0; descriptive only, no passing verdict")
