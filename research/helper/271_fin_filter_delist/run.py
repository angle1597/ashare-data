#!/usr/bin/env python3
"""Item 271: 62 + earnings-not-loss filter, before/after, effect on delisted-stock hits.
Old numbers cited: 236 (ablation: base 2.535 -> +fin 2.044 @0.5%), 246 (delist audit of
baseline 62: candidate delist share 2.053%, trades 365/20245=1.803%, 0 trapped),
248 (fin filter no day-level lookahead). New angle here: same delist-hit accounting
applied to the FILTERED variant and to the REMOVED candidate set (base minus filtered),
plus eps<0 rate among future-delist vs other candidates (does the filter
disproportionately remove future delists?), per-symbol delist table, trade returns.
Engine/mapping identical to 236/246/248: 62 D+gate lag1, 8 slots, hold 10d, T signal
T+1 close buy, r20 top40% & amt20 lowest20% & off60 deepest20% within eligible
(main, >=3, real daily non-ST, listed>=120d), gate main EQW>20d MA on entry day,
exit delayed while halted/limit-down-sealed, forced exit window end.
Fin: sort pubDate/statDate, last per pubDate, usable first trading day >=pubDate,
ffill, epsTTM<0 excluded, no record retained (248 audited).
Delist: meta.csv status=0, outDate in 2021-01-04..2026-11-30 (246 definition).
Trials: 2 variants x (full+2seg+4yr rolling) +1 random control, 30 seeds x 3 costs.
No parameter search.
"""
import os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from collections import Counter

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
day_ord = np.array([dt.date.fromisoformat(x).toordinal() for x in days])
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")
print(f"prefix counter: {dict(Counter(s[:5] for s in syms))}")
for f in ["data/cache_full5_v2.npz", "bs_aligned_v2.npz", "data/meta.csv", "data/fin_bs.parquet"]:
    print(f"dep {f}: exists={os.path.exists(os.path.join(W, f))}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
base_common = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
elig = base_common & main & (Cf >= 3) & (~ISST)

# ---- fin mapping (236/248 identical) ----
try: fin = pd.read_parquet(f"{W}/data/fin_bs.parquet", engine="pyarrow")
except Exception: fin = pd.read_parquet(f"{W}/data/fin_bs.parquet", engine="fastparquet")
fin["epsTTM"] = pd.to_numeric(fin["epsTTM"], errors="coerce")
fin["code2"] = fin["code"].str.replace(".", "", regex=False)
fin["pub"] = fin["pubDate"].astype(str).str[:10]
fin_s = fin.sort_values(["pubDate","statDate"]).reset_index(drop=True)
sidx = {s:i for i,s in enumerate(syms)}; days_arr = np.array(days)
eps_mat = np.full((T,N), np.nan)
for code, gg in fin_s.groupby("code2"):
    if code not in sidx: continue
    gg = gg.groupby("pubDate").tail(1)
    pos = np.searchsorted(days_arr, gg["pub"].values, side="left")
    for p, v in zip(pos, gg["epsTTM"].values):
        if p < T: eps_mat[p, sidx[code]] = v
ev = np.isfinite(eps_mat)
rows = np.where(ev, np.arange(T)[:,None], -1)
last_row = np.maximum.accumulate(rows, axis=0)
fin_known = last_row >= 0
jj = np.arange(N)[None,:]; safe = np.maximum(last_row, 0)
eps_ff = np.where(fin_known, eps_mat[safe, jj], np.nan)
fin_ok = np.ones((T,N), dtype=bool); fin_ok[fin_known] = ~(eps_ff[fin_known] < 0)
print(f"FIN rows={len(fin)} last_day_known_frac={fin_known[-1].mean():.3f} "
      f"eps<0_among_known_lastday={float((~fin_ok[-1]&fin_known[-1]).sum()/max(fin_known[-1].sum(),1)):.3f} (236/248: 0.986/0.331)")

def make_mask(elig_):
    def pct(x):
        P = np.full_like(x, np.nan)
        for t in range(T):
            idx = np.where(elig_[t])[0]
            if len(idx) < 300: continue
            o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
        return P
    return elig_ & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)

mask_base = make_mask(elig)
mask_fin = mask_base & fin_ok
mask_removed = mask_base & ~fin_ok
s0 = days.index("2021-01-04"); e0 = max(i for i,x in enumerate(days) if x <= "2026-11-30")

# ---- delist definition (246) ----
meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str)
meta["code2"] = meta["code"].str.replace(".", "", regex=False)
mm = meta.set_index("code2")
out_date = [None]*N; status = [None]*N
for i, s in enumerate(syms):
    if s in mm.index:
        status[i] = mm.at[s, "status"]; od = mm.at[s, "outDate"]
        out_date[i] = od if isinstance(od, str) and od else None
ntraded = traded.sum(0)
last_tr = np.full(N, -1)
for i in range(N):
    idx = np.where(traded[:, i])[0]
    if len(idx): last_tr[i] = idx[-1]
delist = np.array([status[i] == "0" and out_date[i] is not None
                   and "2021-01-04" <= out_date[i] <= "2026-11-30" for i in range(N)])
out_ord = np.array([dt.date.fromisoformat(out_date[i]).toordinal() if delist[i] else -1 for i in range(N)])
print(f"UNIV meta_status0={sum(1 for x in status if x=='0')} delist_outDate_in_window={int(delist.sum())} "
      f"of_which_traded={int((delist&(ntraded>0)).sum())} (246: 203/176/174)")

# ---- candidate-layer delist exposure: base / filtered / removed ----
def exposure(mask_, label):
    win = mask_[s0:e0+1]
    tot = int(win.sum()); dl = int(win[:, delist].sum())
    uniq = int((win.sum(0) > 0).sum()); uniq_dl = int(((win.sum(0) > 0) & delist).sum())
    cp = win.sum(1)
    print(f"CAND {label}: total_cand_days={tot} mean/day={cp.mean():.2f} median={np.median(cp):.0f} "
          f"zero_days={int((cp==0).sum())} unique_syms={uniq}")
    print(f"CAND {label}: delist_cand_days={dl} share={dl/max(tot,1):.5f} unique_delist_syms={uniq_dl}")
    # signal -> outDate gaps for delist candidate-days
    ti, ii = np.where(win[:, delist]); ti = ti + s0
    dl_idx = np.where(delist)[0]
    if len(ti):
        gaps = out_ord[dl_idx[ii]] - day_ord[ti]
        for wd in (60, 250, 365, 730):
            cnt = int(((gaps >= 0) & (gaps <= wd)).sum())
            print(f"CAND {label}: delist_cand outDate_within{wd}d_after_signal={cnt} "
                  f"share_of_all_cand={cnt/max(tot,1):.5f} share_of_delist_cand={cnt/max(dl,1):.4f}")
        print(f"CAND {label}: delist_cand signal_to_outDate_days min={gaps.min()} median={int(np.median(gaps))} max={gaps.max()}")
    return tot, dl, uniq, uniq_dl

print(f"ELIG mean/day={elig[s0:e0+1].sum(1).mean():.1f} total={int(elig[s0:e0+1].sum())} "
      f"delist_share={elig[s0:e0+1][:,delist].sum()/elig[s0:e0+1].sum():.5f} "
      f"({int(elig[s0:e0+1][:,delist].sum())}) unique_delist={int(((elig[s0:e0+1].sum(0)>0)&delist).sum())} (246: 0.969%, 37870/3906323, 87)")
b = exposure(mask_base, "base62")
f_ = exposure(mask_fin, "plus_fin")
r_ = exposure(mask_removed, "removed_by_fin")
print(f"CAND removal_rate overall={r_[0]/b[0]:.4f} delist_cand_days={r_[1]/max(b[1],1):.4f} "
      f"nondelist_cand_days={(r_[0]-r_[1])/(b[0]-b[1]):.4f}")
print(f"CAND delist_share base={b[1]/b[0]:.5f} filtered={f_[1]/f_[0]:.5f} removed={r_[1]/max(r_[0],1):.5f} "
      f"ratio_filtered/base={(f_[1]/f_[0])/(b[1]/b[0]):.3f}")
# eps<0 rate among base candidates: future-delist vs not (mechanism check)
win_b = mask_base[s0:e0+1]
for lab, sel in [("delist", delist), ("nondelist", ~delist)]:
    sub = win_b[:, sel]; known = fin_known[s0:e0+1][:, sel][sub]
    neg = (~fin_ok[s0:e0+1][:, sel][sub])
    print(f"EPS base_cand {lab}: cand_days={int(sub.sum())} fin_known={int(known.sum())} "
          f"eps<0={int(neg.sum())} eps<0_rate={neg.sum()/max(sub.sum(),1):.4f}")
# eligible-layer eps<0 rate delist vs not, for reference
win_e = elig[s0:e0+1]
for lab, sel in [("delist", delist), ("nondelist", ~delist)]:
    sub = win_e[:, sel]; neg = (~fin_ok[s0:e0+1][:, sel][sub])
    print(f"EPS eligible {lab}: days={int(sub.sum())} eps<0_rate={neg.sum()/max(sub.sum(),1):.4f}")

# ---- engine (236/246/248 identical), records exits ----
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:,None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

def run(mask_, elig_, K=8, Hd=10, lag=1, costs=(0.0025,0.005,0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, record=False):
    s = days.index(next(x for x in days if x >= start)); e = max(i for i,x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        idx = np.where(mask_[t-lag] & traded[t] & elig_[t] & ~luS[t])[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin_ = np.zeros((nsim,nc)); mdd = np.zeros((nsim,nc)); ntr = np.zeros(nsim)
    curves = []; trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K,nc), 1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq = np.zeros((e-s+1,nc)); ntl=0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t,i] and not dnS[t,i] or t == e):
                    rr = P[t,i]/P[ent[j],i]-1; cap[j] *= (1+rr-np.array(costs)); hold[j]=-1; ntl+=1
                    if record: trades.append((k,i,ent[j],exd[j],t))
            if t < e and cands[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            v=cap.copy()
            for j in range(K):
                i=hold[j]
                if i>=0: v[j]=cap[j]*P[t,i]/P[ent[j],i]
            eq[t-s]=v.sum(0)
        fin_[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=ntl
        if curve: curves.append(eq)
    out=dict(fin=fin_,mdd=mdd,ntr=ntr,s=s,e=e,trades=trades)
    if curve: out["curves"]=np.array(curves)
    return out

def summ(o, ci):
    f=o["fin"][:,ci]; md=o["mdd"][:,ci]
    return dict(med=round(float(np.median(f)),3),p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3),mdd_med=round(float(np.median(md)),3),
                ntr=int(np.median(o["ntr"])))

def trade_audit(o, label):
    tr = o["trades"]
    dl = [x for x in tr if delist[x[1]]]
    trapped = [x for x in tr if x[4] == e0 and not traded[x[4], x[1]]]
    delays = np.array([t-exd for _,_,_,exd,t in tr])
    print(f"TRADES {label}: pooled={len(tr)} per_seed_median={int(np.median(o['ntr']))} "
          f"unique_syms={len(set(i for _,i,*_ in tr))}")
    print(f"TRADES {label}: delist_later={len(dl)} share={len(dl)/max(len(tr),1):.5f} "
          f"unique_delist={len(set(i for _,i,*_ in dl))} trapped_forced_end={len(trapped)} "
          f"trapped_delist={sum(1 for x in trapped if delist[x[1]])}")
    print(f"TRADES {label}: exit_delay median={np.median(delays):.0f} max={delays.max()} "
          f"share_gt0={float((delays>0).mean()):.4f} extra_slot_days_total={int(delays.sum())}")
    if dl:
        ge = [int(out_ord[i]-day_ord[ent]) for _,i,ent,_,_ in dl]
        gx = [int(out_ord[i]-day_ord[t]) for _,i,_,_,t in dl]
        print(f"TRADES {label}: delist entry_to_outDate_d min={min(ge)} median={int(np.median(ge))} "
              f"exit_to_outDate_d min={min(gx)} median={int(np.median(gx))}")
        for wd in (60,250,365):
            cnt = sum(1 for g in ge if 0 <= g <= wd)
            print(f"TRADES {label}: delist outDate_within{wd}d_after_entry={cnt}")
    # gross per-trade return (before cost), delist vs not
    for lab, sel in [("delist", dl), ("nondelist", [x for x in tr if not delist[x[1]]]), ("all", tr)]:
        if sel:
            rets = np.array([P[t,i]/P[ent,i]-1 for _,i,ent,_,t in sel])
            print(f"TRADES {label} gross_ret {lab}: n={len(rets)} mean={rets.mean():.4f} "
                  f"median={np.median(rets):.4f} win_rate={float((rets>0).mean()):.4f} min={rets.min():.4f}")
    return dl

results = {}
for nm, mk in [("base62", mask_base), ("plus_fin", mask_fin)]:
    o = run(mk, elig, curve=True, record=True); results[nm] = (o, mk)
    seg1 = summ(run(mk, elig, end="2023-12-29"),1); seg2 = summ(run(mk, elig, start="2024-01-02"),1)
    print(f"VARIANT {nm}: costs={{ {', '.join(f'cost{c}: {summ(o,ci)}' for ci,c in enumerate((0.0025,0.005,0.01)))} }} "
          f"seg2021_23={seg1} seg2024_26={seg2}")
    cur = o["curves"][:,:,1]; dts = np.array(days[o["s"]:o["e"]+1]); yr={}
    for y in range(2021,2027):
        idx=np.where([x[:4]==str(y) for x in dts])[0]; i0=max(idx[0]-1,0); i1=idx[-1]
        rr = cur[:,i1]/cur[:,i0]-1 if y>2021 else cur[:,i1]-1
        yr[y]=(round(float(np.median(rr)),3), round(float(np.percentile(rr,10)),3))
    print(f"VARIANT {nm} yearly_0.5% med/p10: {yr}")
    lr=np.diff(np.log(np.maximum(np.median(cur,axis=0),1e-12))); br=mret[o["s"]+1:o["e"]+1]; wk={}
    for i,dd in enumerate(dts[1:]):
        key=dt.date.fromisoformat(dd).isocalendar()[:2]; wk.setdefault(key,[0.0,0.0]); wk[key][0]+=lr[i]; wk[key][1]+=br[i]
    keys=sorted(wk); a=np.array([wk[k][0] for k in keys]); bb=np.array([wk[k][1] for k in keys])
    tt,pp=stats.ttest_rel(a,bb)
    print(f"VARIANT {nm} weekly t vs mainEQW: n_weeks={len(keys)} mean_wk_excess={np.mean(a-bb):.4f} t={tt:.2f} p={pp:.4f}")
    cum=1.0; parts={}
    for y in range(2023,2027):
        oy=run(mk, elig, start=f"{y}-01-01", end=f"{y}-12-31" if y<2026 else "2026-11-30")
        sy=summ(oy,1); parts[y]=sy; cum*=sy["med"]
    print(f"VARIANT {nm} ROLLING fixed-param yearly 0.5%: {parts} cum_product_of_medians={cum:.3f}")
    trade_audit(o, nm)

bench = float(lvl[e0]/lvl[s0-1]); bpk=np.maximum.accumulate(lvl[s0:e0+1]); bmdd=float((lvl[s0:e0+1]/bpk-1).min())
print(f"BENCH mainEQW terminal={bench:.3f} mdd={bmdd:.3f} alt lvl[e]/lvl[s]={lvl[e0]/lvl[s0]:.3f}")
o_rc = run(elig, elig)
print(f"RANDOM control gated: {{ {', '.join(f'cost{c}: {summ(o_rc,ci)}' for ci,c in enumerate((0.0025,0.005,0.01)))} }}")
for nm in ("base62","plus_fin"):
    print(f"SELECTION {nm} 0.5% med diff vs random: {summ(results[nm][0],1)['med']-summ(o_rc,1)['med']:.3f}")

# ---- per-delist-symbol table: candidates/trades before vs after filter ----
cb = Counter(); cf_ = Counter()
ti, ii = np.where(mask_base[s0:e0+1][:, delist]); dl_idx = np.where(delist)[0]
for j in ii: cb[int(dl_idx[j])] += 1
ti, ii = np.where(mask_fin[s0:e0+1][:, delist])
for j in ii: cf_[int(dl_idx[j])] += 1
tb = Counter(i for _,i,*_ in results["base62"][0]["trades"] if delist[i])
tf = Counter(i for _,i,*_ in results["plus_fin"][0]["trades"] if delist[i])
print("DELIST_SYM_TABLE sym | outDate | last_traded | last_price | cand_base | cand_fin | cand_removed | trades30_base | trades30_fin")
for i in sorted(set(cb) | set(tb) | set(tf), key=lambda i: -cb.get(i,0)):
    print(f"DELIST_SYM {syms[i]} | {out_date[i]} | {days[last_tr[i]] if last_tr[i]>=0 else '-'} | "
          f"{Cf[last_tr[i],i]:.2f} | {cb.get(i,0)} | {cf_.get(i,0)} | {cb.get(i,0)-cf_.get(i,0)} | {tb.get(i,0)} | {tf.get(i,0)}")
print(f"DELIST_SYM_TABLE rows={len(set(cb)|set(tb)|set(tf))} cand_base_sum={sum(cb.values())} cand_fin_sum={sum(cf_.values())} "
      f"trades_base_sum={sum(tb.values())} trades_fin_sum={sum(tf.values())}")
print("REPRO check: base62 med 3.119/2.535/1.676 mdd0.5=-0.216 ntr=675 cand 5.89/d delist_cand 173/8425=2.053% "
      "trades_delist 365/20245; plus_fin med 2.457/2.044/1.429 mdd0.5=-0.188 ntr=599 cand 3.69/d (236/246/248)")
print("TRIALS: 2 variants x (full+2 segments+4 yearly-rolling) + 1 random control, each 30 seeds x 3 costs; no parameter search")
