"""1873: benchmark vintage mismatch (based on 1868 engine). Original 1868 doc: 1851 industry-neutral excess re-estimated on pre-2015-IPO labeled subsample.
Engine/funnel/neutralization verbatim from 1851 run.py (PAT research/helper/1851_industry_neutral/run.py,
sha 697e84c1); 1863 corrected label vintage: bk_members ~2015 frozen snapshot, labeled IPO max 2015-06-29.
Subsets(orig): PRE2016 = labeled & IPO<=2015-12-31 (label-era); PRE2015 = labeled & IPO<2015-01-01 (strict);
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



# ---------- 1873: benchmark vintage composition vs candidate vintage ----------
meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str)
meta['sym'] = meta.code.str.replace('.', '', regex=False)
ipo = dict(zip(meta.sym, meta.ipoDate))
def iyr(i):
    v=ipo.get(syms[i]); return int(v[:4]) if isinstance(v,str) and len(v)>=4 else None
iyears=np.array([iyr(i) if iyr(i) is not None else -1 for i in range(N)])
def cohort(y):
    if y<0: return -1
    return 0 if y<2000 else 1 if y<2010 else 2 if y<=2015 else 3
COH=np.array([cohort(y) for y in iyears])
CN=["<2000","2000-09","2010-15",">=2016"]
df['ipo']=[ipo.get(syms[i]) for i in df.i]; df['iy']=[iyears[i] for i in df.i]
cov=df[df.g>=0].copy(); nocov=df[df.g<0].copy()
print(f"IPO labeled={len(cov)} ipo_med={np.median(cov.iy):.0f} max={cov.ipo.max()} unlabeled={len(nocov)} ipo_med={np.median(nocov.iy):.0f}")
bench=[i for i in range(N) if main[i] and stock_ind[i]>=0]
def comp(tag, idxs, weight_note="stocks"):
    ys=[iyears[i] for i in idxs]; n=len(idxs)
    sh=[np.mean([cohort(y)==c for y in ys]) if n else np.nan for c in range(4)]
    known=[y for y in ys if y>0]
    print(f"COMP {tag} n={n} ({weight_note}) ipo_med={np.median(known) if known else float('nan'):.0f} ipo_mean={np.mean(known) if known else float('nan'):.1f} "
          +" ".join(f"{CN[c]}={sh[c]:.4f}" for c in range(4))+f" noIPO={np.mean([y<0 for y in ys]):.4f}")
comp("BENCH_members_labeled_main", bench)
comp("MAIN_all", [i for i in range(N) if main[i]])
comp("MAIN_unlabeled", [i for i in range(N) if main[i] and stock_ind[i]<0])
comp("CAND_trades_labeled234", list(cov.i), "trades")
comp("CAND_trades_unlabeled351", list(nocov.i), "trades")
comp("CAND_unique_labeled", sorted(cov.i.unique()))
cand_pairs=[(t,int(i)) for t in range(s0,e0) if cands[t] is not None for i in cands[t]]
comp("CANDPOOL_labeled_stockdays", [i for _,i in cand_pairs if stock_ind[i]>=0], "stockdays")
comp("CANDPOOL_unlabeled_stockdays", [i for _,i in cand_pairs if stock_ind[i]<0], "stockdays")
# per-industry members
members={g:[i for i in bench if stock_ind[i]==g] for g in range(G)}
for g in range(G):
    tr=cov[cov.g==g]
    if len(tr)==0: continue
    by=[iyears[i] for i in members[g] if iyears[i]>0]
    print(f"IND {g}:{ind_names[g]} bench_n={len(members[g])} bench_ipo_med={np.median(by):.0f} trades={len(tr)} cand_ipo_med={np.median(tr.iy):.0f} gap_cand_minus_benchmed={np.median(tr.iy)-np.median(by):.0f}")
# per-trade sub-benchmarks
def sub_ret(ent,ex,i,pred):
    g=stock_ind[i]; mem=[j for j in members[g] if j!=i and pred(j)]
    if len(mem)<3: return np.nan, len(mem)
    tot=1.0; used=0
    for t in range(ent+1,ex+1):
        vals=[Rc[t,j] for j in mem if valid_day[t,j]]
        if vals: tot*=1+np.mean(vals); used+=1
    return (tot-1 if used else np.nan), len(mem)
recs=[]
for _,row in cov.iterrows():
    i=int(row.i); cy=iyears[i]; cc=cohort(cy)
    mem=[j for j in members[int(row.g)] if j!=i]
    by=[iyears[j] for j in mem if iyears[j]>0]
    r=dict(ent=row.ent,ex=row.ex,i=i,yr=row.yr,g=row.g,r=row.r,ind=row.ind,exc=row.exc,cy=cy,cc=cc,
           bench_n=len(mem),bench_med=np.median(by),bench_mean=np.mean(by),gap=cy-np.median(by),
           share_older=np.mean([y<cy for y in by]),share_younger=np.mean([y>cy for y in by]),
           share_samecoh=np.mean([cohort(y)==cc for y in by]))
    for tag,pred in [("samecoh",lambda j,cc=cc: cohort(iyears[j])==cc),
                     ("older",lambda j,cy=cy: 0<iyears[j]<cy),
                     ("younger",lambda j,cy=cy: iyears[j]>cy),
                     ("pm5",lambda j,cy=cy: abs(iyears[j]-cy)<=5),
                     ("coh0",lambda j: cohort(iyears[j])==0),
                     ("coh1",lambda j: cohort(iyears[j])==1),
                     ("coh2",lambda j: cohort(iyears[j])==2)]:
        v,nm=sub_ret(int(row.ent),int(row.ex),i,pred); r[tag]=v; r[tag+"_n"]=nm; r["exc_"+tag]=row.r-v
    recs.append(r)
R=pd.DataFrame(recs)
def stat(tag,x):
    x=np.array(x,float); x=x[np.isfinite(x)]
    t=x.mean()/(x.std(ddof=1)/np.sqrt(len(x))) if len(x)>1 else np.nan
    print(f"{tag} n={len(x)} mean={x.mean():.4f} med={np.median(x):.4f} sd={x.std(ddof=1):.4f} t={t:.3f} p10={np.percentile(x,10):.4f} p90={np.percentile(x,90):.4f} win={(x>0).mean():.4f}")
for col in ["bench_n","bench_med","gap","share_older","share_younger","share_samecoh"]:
    stat("TRADE_"+col, R[col])
for cc in range(3):
    sub=R[R.cc==cc]; print(f"CANDCOH {CN[cc]} trades={len(sub)} share={len(sub)/len(R):.4f}")
    for col in ["gap","share_older","share_younger","share_samecoh","exc","exc_samecoh"]:
        stat(f"  {CN[cc]}_{col}", sub[col])
stat("ORIG_ind",R.ind); stat("ORIG_exc",R.exc); stat("ORIG_exc_net05",R.exc-0.005)
for tag in ["samecoh","older","younger","pm5","coh0","coh1","coh2"]:
    stat(f"SUB_{tag}_benchret",R[tag]); stat(f"SUB_{tag}_exc",R["exc_"+tag]); stat(f"SUB_{tag}_exc_net05",R["exc_"+tag]-0.005)
    d=(R["exc_"+tag]-R.exc).dropna(); stat(f"SUB_{tag}_exc_minus_orig_paired",d)
    print(f"SUB_{tag} members_med={R[tag+'_n'].median():.0f} avail={R[tag].notna().mean():.4f}")
for tag,sub in [("SEG21_23",R[R.yr<=2023]),("SEG24_26",R[R.yr>=2024])]:
    stat(tag+"_orig_exc",sub.exc); stat(tag+"_samecoh_exc",sub.exc_samecoh); stat(tag+"_diff",sub.exc_samecoh-sub.exc); stat(tag+"_gap",sub.gap)
for y in range(2021,2027):
    sub=R[R.yr==y]; stat(f"YR{y}_orig_exc",sub.exc); stat(f"YR{y}_samecoh_exc",sub.exc_samecoh)
# market cohort proxy: old labeled main EW vs young (>=2016, any label status in main) EW over trade windows
def cohort_ew_ret(ent,ex,pred):
    mem=[i for i in range(N) if main[i] and pred(i)]; tot=1.0
    for t in range(ent+1,ex+1):
        vals=Rc[t,[j for j in mem if traded[t,j] and not bad[t,j]]]
        if len(vals): tot*=1+vals.mean()
    return tot-1
for tag,sub in [("LABELED234",cov),("UNLABELED351",nocov)]:
    old=[];young=[];gross=[]
    for _,row in sub.iterrows():
        old.append(cohort_ew_ret(int(row.ent),int(row.ex),lambda i: stock_ind[i]>=0))
        young.append(cohort_ew_ret(int(row.ent),int(row.ex),lambda i: iyears[i]>=2016))
        gross.append(row.r)
    old=np.array(old);young=np.array(young);gross=np.array(gross)
    stat(f"MKTCOH_{tag}_old_labeled_EW",old); stat(f"MKTCOH_{tag}_young2016_EW",young)
    stat(f"MKTCOH_{tag}_young_minus_old_paired",young-old)
    stat(f"MKTCOH_{tag}_gross_minus_old",gross-old); stat(f"MKTCOH_{tag}_gross_minus_young",gross-young)
print("TRIALS1873 definitions: cohorts <2000/2000-09/2010-15 pre-set, sub-benchmarks samecoh/older/younger/pm5/coh0-2 (7, descriptive, no selection); engine verbatim 1868/1851; new_param_search=0; descriptive only")
