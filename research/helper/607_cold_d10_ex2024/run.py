"""607 cold D10 ex-2024 yearly excess-diff signs/magnitudes (602 extension): after removing 2024 the pooled diff flips positive; which remaining years carry that flip (own-weight contributions, standardized yearly-diff averages, leave-one-more-year-out)? Descriptive only, no filter, no parameter scan. Copied from 602 run.py and appended (section E); 602 construction verbatim: is the pooled near-zero excess gap (D10 vs rest) present year by year or dominated by one year (2024 = 51.5% of D10 events)? Descriptive only, no filter. Original 597: cold crowded entry days: marginal stats by entry-day candidate-count decile (ex-ante known at entry), descriptive only, no filter. Event construction verbatim from 593/588 (zero new params): 9y panel elig/mask, gate above[s], s=t-1, buy t close (skip sealed limit-up/suspended), sell +10d close (defer sealed limit-down/suspended up to 60d/panel end), gate-open events only, net=gross-0.5%. Benchmark per 592: main-board daily equal-weight mret cumulated lvl[t+10]/lvl[t]-1, gross no cost. Bins: (A) rank deciles D1-D10 over 1078 entry days sorted by candidate count (ties split by date order, disclosed); (B) threshold top-decile cnt>=p90 value vs rest. Report event-weighted and day-equal net mean, benchmark, excess. Paper only."""

import os, hashlib, time, datetime as _dt
import numpy as np, pandas as pd
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
FILES=(f"{W}/data/cache_full5_9y.npz", f"{W}/bs_aligned_9y.npz")
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(FILES[0],allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(FILES[1],allow_pickle=False); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL9Y T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
with np.errstate(all="ignore"):
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
pr,pa,po=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
mask=elig&(pr>0.6)&(po<=0.2)&(pa<=0.2)
P=np.cumprod(1+Rc,axis=0)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
di={x:i for i,x in enumerate(days)}
exit_idx=np.full((T,N),T-1,dtype=int); ok_exit=traded&~dnS
for t in range(T-11,-1,-1):
    e=t+10; ex=np.full(N,e); bad_e=~ok_exit[e]
    for k in range(e+1,min(e+61,T)):
        fix=bad_e&ok_exit[k]; ex=np.where(fix,k,ex); bad_e=bad_e&~ok_exit[k]
        if not bad_e.any(): break
    exit_idx[t]=ex
cand_cold=np.zeros_like(mask)
cand_cold[1:]=mask[:-1]&traded[1:]&~luS[1:]
ev_cold=[np.array([]) for _ in range(T)]
for t in range(1,T-1):
    idx=np.where(cand_cold[t])[0]
    if len(idx): ev_cold[t]=P[exit_idx[t,idx],idx]/P[t,idx]-1.0
gate_open_entry=np.zeros(T,bool); gate_open_entry[1:]=above[:-1]

def seg_bounds(a,b):
    return di[next(x for x in days if x>=a)], max(i for i,x in enumerate(days) if x<=b)
ev_t=[]; ev_gross=[]
for t in range(1,T-1):
    if gate_open_entry[t] and len(ev_cold[t]):
        ev_t.extend([t]*len(ev_cold[t])); ev_gross.extend(ev_cold[t].tolist())
ev_t=np.array(ev_t); ev_gross=np.array(ev_gross); ev_net=ev_gross-0.005
years=np.array([int(days[t][:4]) for t in ev_t])
wk_key=np.array([f"{_dt.date.fromisoformat(days[t]).isocalendar()[0]}-{_dt.date.fromisoformat(days[t]).isocalendar()[1]:02d}" for t in ev_t])
print(f"REPRO n={len(ev_net)} net_mean={ev_net.mean()*100:+.3f}% net_med={np.median(ev_net)*100:+.3f}% win={(ev_net>0).mean()*100:.1f}%  (588 ref n=7923 mean~+0.104% med~-0.230%)")

# benchmark (592 def): lvl[t+10]/lvl[t]-1, nan if t+10 beyond panel
bench_day=np.full(T,np.nan)
bench_day[:T-10]=lvl[10:]/lvl[:T-10]-1
ev_bench=bench_day[ev_t]
print(f"BENCH finite={np.isfinite(ev_bench).sum()}/{len(ev_bench)} bench_event_mean={np.nanmean(ev_bench)*100:+.3f}% excess_event_mean={np.nanmean(ev_net-ev_bench)*100:+.3f}pp (592 ref finite=7920 bench +0.006% excess +0.097pp)")

df=pd.DataFrame({"t":ev_t,"net":ev_net,"gross":ev_gross,"bench":ev_bench,"year":years})
day=df.groupby("t").agg(cnt=("net","size"),day_net=("net","mean"),day_gross=("gross","mean"),
                        bench=("bench","first"),year=("year","first")).reset_index()
day["day_excess"]=day["day_net"]-day["bench"]
nd=len(day)
print(f"DAYS entry_days={nd} cnt mean={day.cnt.mean():.2f} med={day.cnt.median():.0f} p90={np.percentile(day.cnt,90):.0f} p95={np.percentile(day.cnt,95):.0f} max={day.cnt.max()} (593 ref 1078 days mean7.35 med5 p90 13 max104)")
for q in (50,80,90,95,99):
    print(f"CNT_PCT p{q}={np.percentile(day.cnt,q):.1f} days_cnt>={np.percentile(day.cnt,q):.0f}: {int((day.cnt>=np.percentile(day.cnt,q)).sum())} ({(day.cnt>=np.percentile(day.cnt,q)).mean()*100:.1f}% of days, {day.loc[day.cnt>=np.percentile(day.cnt,q),'cnt'].sum()/day.cnt.sum()*100:.1f}% of events)")

def stats(lab, dsel):
    """dsel: boolean over day rows. Event stats via merge back."""
    dd=day[dsel]; ts=set(dd.t)
    ev=df[df.t.isin(ts)]
    evf=ev[np.isfinite(ev.bench)]; ddf=dd[np.isfinite(dd.bench)]
    print(f"BIN {lab} days={len(dd)}({len(dd)/nd*100:.1f}%) events={len(ev)}({len(ev)/len(df)*100:.1f}%) "
          f"cnt_range={dd.cnt.min()}-{dd.cnt.max()} cnt_mean={dd.cnt.mean():.2f} "
          f"ev_net_mean={ev.net.mean()*100:+.3f}% ev_net_med={ev.net.median()*100:+.3f}% ev_win={(ev.net>0).mean()*100:.1f}% "
          f"day_net_mean={dd.day_net.mean()*100:+.3f}% day_net_med={dd.day_net.median()*100:+.3f}% day_win={(dd.day_net>0).mean()*100:.1f}% "
          f"ev_bench={evf.bench.mean()*100:+.3f}% day_bench={ddf.bench.mean()*100:+.3f}% "
          f"ev_excess={(evf.net-evf.bench).mean()*100:+.3f}pp day_excess={ddf.day_excess.mean()*100:+.3f}pp "
          f"ev_net@0.25%={(ev.gross.mean()-0.0025)*100:+.3f}% ev_net@1%={(ev.gross.mean()-0.01)*100:+.3f}% "
          f"day_net@0.25%={(dd.day_gross.mean()-0.0025)*100:+.3f}% day_net@1%={(dd.day_gross.mean()-0.01)*100:+.3f}%")
    return dd


print("\n=== A rank deciles (597 reproduction anchors) ===")
order=day.sort_values(["cnt","t"]).reset_index(drop=True)
order["decile"]=np.minimum((np.arange(nd)*10)//nd,9)+1
day=day.merge(order[["t","decile"]],on="t",how="left")
stats("D10_top_decile_rank", day.decile.values==10)
stats("D1-D9_rest_rank", day.decile.values<=9)
stats("ALL", np.ones(nd,bool))
d10=day[day.decile==10]
print(f"D10_YEARS "+" ".join(f"{y}:{int((d10.year==y).sum())}d/{int(d10.loc[d10.year==y,'cnt'].sum())}ev" for y in range(2018,2027)))
print(f"D10_SHARE_2024 days={(d10.year==2024).mean()*100:.1f}% events={d10.loc[d10.year==2024,'cnt'].sum()/d10.cnt.sum()*100:.1f}%")

def excess_pair(mask):
    """Return dict for D10 and rest under day-mask: ev/day excess (pp), counts."""
    out={}
    for lab,sel in (("D10",mask&(day.decile.values==10)),("REST",mask&(day.decile.values<=9))):
        dd=day[sel]; ev=df[df.t.isin(set(dd.t))]; evf=ev[np.isfinite(ev.bench)]; ddf=dd[np.isfinite(dd.bench)]
        out[lab]=dict(days=len(dd),events=len(ev),
            ev_net=ev.net.mean()*100 if len(ev) else np.nan,
            day_net=dd.day_net.mean()*100 if len(dd) else np.nan,
            ev_bench=evf.bench.mean()*100 if len(evf) else np.nan,
            day_bench=ddf.bench.mean()*100 if len(ddf) else np.nan,
            ev_exc=(evf.net-evf.bench).mean()*100 if len(evf) else np.nan,
            day_exc=ddf.day_excess.mean()*100 if len(ddf) else np.nan,
            cnt_mean=dd.cnt.mean() if len(dd) else np.nan)
    return out

print("\n=== B yearly D10 vs D1-D9 excess (net 0.5% minus equal-weight bench, pp) ===")
tot10=d10.cnt.sum(); totrest=day.loc[day.decile<=9,"cnt"].sum()
tot10d=len(d10); totrestd=int((day.decile<=9).sum())
signs_ev=[]; signs_day=[]
for y in range(2018,2027):
    r=excess_pair(day.year.values==y)
    a,b=r["D10"],r["REST"]
    if a["days"]==0:
        print(f"YEAR {y} D10 days=0 events=0 (no D10 day) REST days={b['days']} events={b['events']} rest_ev_excess={b['ev_exc']:+.3f}pp rest_day_excess={b['day_exc']:+.3f}pp diff=NA")
        continue
    dev=a["ev_exc"]-b["ev_exc"]; dday=a["day_exc"]-b["day_exc"]
    signs_ev.append(dev); signs_day.append(dday)
    print(f"YEAR {y} D10 days={a['days']}({a['days']/tot10d*100:.1f}%ofD10d) events={a['events']}({a['events']/tot10*100:.1f}%ofD10ev) cnt_mean={a['cnt_mean']:.2f} "
          f"D10_ev_net={a['ev_net']:+.3f}% D10_day_net={a['day_net']:+.3f}% D10_ev_bench={a['ev_bench']:+.3f}% D10_day_bench={a['day_bench']:+.3f}% "
          f"D10_ev_excess={a['ev_exc']:+.3f}pp D10_day_excess={a['day_exc']:+.3f}pp | "
          f"REST days={b['days']}({b['days']/totrestd*100:.1f}%ofRESTd) events={b['events']}({b['events']/totrest*100:.1f}%ofRESTev) "
          f"REST_ev_net={b['ev_net']:+.3f}% REST_day_net={b['day_net']:+.3f}% REST_ev_bench={b['ev_bench']:+.3f}% REST_day_bench={b['day_bench']:+.3f}% "
          f"REST_ev_excess={b['ev_exc']:+.3f}pp REST_day_excess={b['day_exc']:+.3f}pp | "
          f"DIFF_ev_excess={dev:+.3f}pp DIFF_day_excess={dday:+.3f}pp")
print(f"YEAR_SIGNS n_years_with_D10={len(signs_ev)} diff_ev_pos={sum(x>0 for x in signs_ev)} diff_ev_neg={sum(x<0 for x in signs_ev)} diff_day_pos={sum(x>0 for x in signs_day)} diff_day_neg={sum(x<0 for x in signs_day)} "
      f"median_diff_ev={np.median(signs_ev):+.3f}pp median_diff_day={np.median(signs_day):+.3f}pp mean_of_yearly_diff_ev={np.mean(signs_ev):+.3f}pp mean_of_yearly_diff_day={np.mean(signs_day):+.3f}pp")

print("\n=== C pooled and leave-one-year-out (LOYO) excess diff ===")
for lab,mask in [("POOLED_all",np.ones(nd,bool))]+[(f"ex{y}",day.year.values!=y) for y in range(2019,2027)]+[("2024only",day.year.values==2024),("2021-23",(day.year.values>=2021)&(day.year.values<=2023)),("2024-26",day.year.values>=2024)]:
    r=excess_pair(mask); a,b=r["D10"],r["REST"]
    print(f"POOL {lab} D10 {a['days']}d/{a['events']}ev ev_excess={a['ev_exc']:+.3f}pp day_excess={a['day_exc']:+.3f}pp ev_net={a['ev_net']:+.3f}% day_net={a['day_net']:+.3f}% | "
          f"REST {b['days']}d/{b['events']}ev ev_excess={b['ev_exc']:+.3f}pp day_excess={b['day_exc']:+.3f}pp ev_net={b['ev_net']:+.3f}% day_net={b['day_net']:+.3f}% | "
          f"DIFF_ev={a['ev_exc']-b['ev_exc']:+.3f}pp DIFF_day={a['day_exc']-b['day_exc']:+.3f}pp")

print("\n=== D contribution decomposition of pooled event excess (weight x yearly excess) ===")
# finite-bench event weights, matching excess_pair denominators
dfm=df.merge(day[["t","decile"]],on="t",how="left")
for lab,sel in (("D10",dfm.decile.values==10),("REST",dfm.decile.values<=9)):
    sub=dfm[sel&np.isfinite(dfm.bench.values)]; tot=len(sub); pooled=(sub.net-sub.bench).mean()*100
    parts=[]
    for y in range(2018,2027):
        sy=sub[sub.year==y]
        if len(sy): parts.append(f"{y}:w={len(sy)/tot*100:.1f}% exc={(sy.net-sy.bench).mean()*100:+.3f}pp contrib={len(sy)/tot*(sy.net-sy.bench).mean()*100:+.3f}pp")
    print(f"CONTRIB {lab} finite_events={tot} pooled_ev_excess={pooled:+.3f}pp "+" ".join(parts))
for lab,sel in (("D10",day.decile.values==10),("REST",day.decile.values<=9)):
    sub=day[sel&np.isfinite(day.bench.values)]; tot=len(sub); pooled=sub.day_excess.mean()*100
    parts=[]
    for y in range(2018,2027):
        sy=sub[sub.year==y]
        if len(sy): parts.append(f"{y}:w={len(sy)/tot*100:.1f}% exc={sy.day_excess.mean()*100:+.3f}pp contrib={len(sy)/tot*sy.day_excess.mean()*100:+.3f}pp")
    print(f"CONTRIB_DAY {lab} finite_days={tot} pooled_day_excess={pooled:+.3f}pp "+" ".join(parts))
print("\n=== E 607 ex-2024 yearly diff signs/magnitudes: which years carry the flip ===")
# --- reproduction asserts vs 602 output.txt (tolerance 0.002pp / exact counts) ---
_r=excess_pair(np.ones(nd,bool)); _x=excess_pair(day.year.values!=2024)
assert len(df)==7923 and _r["D10"]["days"]==107 and _r["D10"]["events"]==2671
assert _r["REST"]["days"]==971 and _r["REST"]["events"]==5252
assert abs((_r["D10"]["ev_exc"]-_r["REST"]["ev_exc"])-(-0.023))<0.002, _r
assert abs((_r["D10"]["day_exc"]-_r["REST"]["day_exc"])-(0.019))<0.002, _r
assert _x["D10"]["days"]==79 and _x["D10"]["events"]==1295
assert _x["REST"]["days"]==891 and _x["REST"]["events"]==4975
assert abs(_x["D10"]["ev_exc"]-0.665)<0.002 and abs(_x["REST"]["ev_exc"]-0.034)<0.002, _x
assert abs((_x["D10"]["ev_exc"]-_x["REST"]["ev_exc"])-0.631)<0.002, _x
assert abs((_x["D10"]["day_exc"]-_x["REST"]["day_exc"])-0.484)<0.002, _x
_ref_diff_ev={2019:-0.878,2020:-2.753,2021:1.550,2022:-0.073,2023:-0.030,2024:-1.830,2025:1.071,2026:0.199}
_ref_diff_day={2019:-0.685,2020:-2.775,2021:1.452,2022:0.418,2023:-0.231,2024:-1.725,2025:0.598,2026:-0.628}
for _y in _ref_diff_ev:
    _p=excess_pair(day.year.values==_y)
    assert abs((_p["D10"]["ev_exc"]-_p["REST"]["ev_exc"])-_ref_diff_ev[_y])<0.002, (_y,_p)
    assert abs((_p["D10"]["day_exc"]-_p["REST"]["day_exc"])-_ref_diff_day[_y])<0.002, (_y,_p)
print("ASSERT_602_REPRO ok n=7923 D10=107d/2671ev REST=971d/5252ev pooled_diff_ev=-0.023pp pooled_diff_day=+0.019pp ex2024 D10=79d/1295ev REST=891d/4975ev ex2024_diff_ev=+0.631pp ex2024_diff_day=+0.484pp yearly_diffs_match_602")

# finite-bench subsets, ex-2024 (contribution denominators match excess_pair)
_ev=dfm[np.isfinite(dfm.bench.values)&(dfm.year.values!=2024)].copy(); _ev["exc"]=_ev.net-_ev.bench
_dy=day[np.isfinite(day.bench.values)&(day.year.values!=2024)].copy()
def _contrib(sub, exc_col, decile_sel):
    s=sub[decile_sel]; tot=len(s); out={}
    for y in range(2018,2027):
        if y==2024: continue
        sy=s[s.year==y]
        out[y]=dict(n=len(sy), w=len(sy)/tot if tot else np.nan,
                    exc=sy[exc_col].mean()*100 if len(sy) else np.nan,
                    contrib=len(sy)/tot*sy[exc_col].mean()*100 if len(sy) else 0.0)
    return out, tot, s[exc_col].mean()*100
_ce10,_nte10,_pe10=_contrib(_ev,"exc",_ev.decile.values==10)
_ceR,_nteR,_peR=_contrib(_ev,"exc",_ev.decile.values<=9)
_cd10,_ntd10,_pd10=_contrib(_dy,"day_excess",_dy.decile.values==10)
_cdR,_ntdR,_pdR=_contrib(_dy,"day_excess",_dy.decile.values<=9)
print(f"EX2024_POOL finite_ev D10={_nte10} REST={_nteR} D10_ev_excess={_pe10:+.3f}pp REST_ev_excess={_peR:+.3f}pp DIFF_ev={_pe10-_peR:+.3f}pp | finite_days D10={_ntd10} REST={_ntdR} D10_day_excess={_pd10:+.3f}pp REST_day_excess={_pdR:+.3f}pp DIFF_day={_pd10-_pdR:+.3f}pp")
_rows=[]
for y in range(2018,2027):
    if y==2024: continue
    a,b=_ce10[y],_ceR[y]; a2,b2=_cd10[y],_cdR[y]
    if a["n"]==0:
        print(f"EX2024_YEAR {y} D10 finite_ev=0 (no D10 day) REST finite_ev={b['n']} rest_ev_excess={b['exc']:+.3f}pp rest_contrib_to_diff={-b['contrib']:+.3f}pp diff=NA")
        continue
    dev=a["exc"]-b["exc"]; dday=a2["exc"]-b2["exc"]
    _rows.append((y,dev,dday,a,b,a2,b2))
    print(f"EX2024_YEAR {y} D10 {a2['n']}d/{a['n']}ev w_ev={a['w']*100:.1f}% w_day={a2['w']*100:.1f}% D10_ev_excess={a['exc']:+.3f}pp D10_day_excess={a2['exc']:+.3f}pp | "
          f"REST {b2['n']}d/{b['n']}ev w_ev={b['w']*100:.1f}% w_day={b2['w']*100:.1f}% REST_ev_excess={b['exc']:+.3f}pp REST_day_excess={b2['exc']:+.3f}pp | "
          f"DIFF_ev={dev:+.3f}pp DIFF_day={dday:+.3f}pp sign_ev={'+' if dev>0 else '-'} sign_day={'+' if dday>0 else '-'} | "
          f"CONTRIB_TO_DIFF_ev={a['contrib']-b['contrib']:+.3f}pp (D10 {a['contrib']:+.3f} minus REST {b['contrib']:+.3f}) "
          f"CONTRIB_TO_DIFF_day={a2['contrib']-b2['contrib']:+.3f}pp (D10 {a2['contrib']:+.3f} minus REST {b2['contrib']:+.3f})")
_dev=np.array([r[1] for r in _rows]); _dday=np.array([r[2] for r in _rows])
print(f"EX2024_SIGNS years_with_D10={len(_rows)} diff_ev_pos={int((_dev>0).sum())} diff_ev_neg={int((_dev<0).sum())} diff_day_pos={int((_dday>0).sum())} diff_day_neg={int((_dday<0).sum())} "
      f"median_diff_ev={np.median(_dev):+.3f}pp median_diff_day={np.median(_dday):+.3f}pp equal_year_mean_diff_ev={_dev.mean():+.3f}pp equal_year_mean_diff_day={_dday.mean():+.3f}pp "
      f"range_ev={_dev.min():+.3f}..{_dev.max():+.3f}pp range_day={_dday.min():+.3f}..{_dday.max():+.3f}pp "
      f"abs_ge_1pp_ev={int((np.abs(_dev)>=1).sum())} abs_ge_0.5pp_ev={int((np.abs(_dev)>=0.5).sum())} abs_lt_0.1pp_ev={int((np.abs(_dev)<0.1).sum())}")
# standardized yearly-diff averages (same-year diff, one common weight vector; 2018 has no diff, weights renormalized over years with D10)
for _lab,_wsrc,_diffs in (("D10_ev_weights",_ce10,_dev),("REST_ev_weights",_ceR,_dev),("D10_day_weights",_cd10,_dday),("REST_day_weights",_cdR,_dday)):
    _w=np.array([_wsrc[r[0]]["w"] for r in _rows]); _w=_w/_w.sum()
    print(f"EX2024_STD {_lab} weighted_mean_yearly_diff={float((_w*_diffs).sum()):+.3f}pp weights="+" ".join(f"{r[0]}:{wi*100:.1f}%" for r,wi in zip(_rows,_w)))
# own-weight contribution ranking (sums to pooled ex-2024 diff, incl. 2018 rest-only term)
_ce={y:_ce10[y]["contrib"]-_ceR[y]["contrib"] for y in _ce10}
_cd={y:_cd10[y]["contrib"]-_cdR[y]["contrib"] for y in _cd10}
print("EX2024_CONTRIB_RANK_ev "+" ".join(f"{y}:{v:+.3f}pp" for y,v in sorted(_ce.items(),key=lambda kv:-kv[1]))+f" sum={sum(_ce.values()):+.3f}pp")
print("EX2024_CONTRIB_RANK_day "+" ".join(f"{y}:{v:+.3f}pp" for y,v in sorted(_cd.items(),key=lambda kv:-kv[1]))+f" sum={sum(_cd.values()):+.3f}pp")
print(f"EX2024_CONTRIB_POS_NEG_ev pos_sum={sum(v for v in _ce.values() if v>0):+.3f}pp neg_sum={sum(v for v in _ce.values() if v<0):+.3f}pp | day pos_sum={sum(v for v in _cd.values() if v>0):+.3f}pp neg_sum={sum(v for v in _cd.values() if v<0):+.3f}pp")
# leave-one-more-year-out on top of ex-2024 (+ the two large positive-diff years jointly, descriptive sensitivity only)
for _lab,_mask in [(f"ex2024_ex{y}",(day.year.values!=2024)&(day.year.values!=y)) for y in (2019,2020,2021,2022,2023,2025,2026)]+[("ex2024_ex2021_2025",(day.year.values!=2024)&(day.year.values!=2021)&(day.year.values!=2025))]:
    _p=excess_pair(_mask); a,b=_p["D10"],_p["REST"]
    print(f"EX2024_LOYO {_lab} D10 {a['days']}d/{a['events']}ev ev_excess={a['ev_exc']:+.3f}pp day_excess={a['day_exc']:+.3f}pp | REST {b['days']}d/{b['events']}ev ev_excess={b['ev_exc']:+.3f}pp day_excess={b['day_exc']:+.3f}pp | DIFF_ev={a['ev_exc']-b['ev_exc']:+.3f}pp DIFF_day={a['day_exc']-b['day_exc']:+.3f}pp")
for _lab,_sel in (("D10",dfm.decile.values==10),("REST",dfm.decile.values<=9)):
    _e=dfm[_sel&(dfm.year.values!=2024)]; _d=day[(day.decile.values==10 if _lab=="D10" else day.decile.values<=9)&(day.year.values!=2024)]
    print(f"EX2024_COST {_lab} ev_net@0.25%={(_e.gross.mean()-0.0025)*100:+.3f}% ev_net@0.5%={_e.net.mean()*100:+.3f}% ev_net@1%={(_e.gross.mean()-0.01)*100:+.3f}% ev_net_med={_e.net.median()*100:+.3f}% | day_net@0.25%={(_d.day_gross.mean()-0.0025)*100:+.3f}% day_net@0.5%={_d.day_net.mean()*100:+.3f}% day_net@1%={(_d.day_gross.mean()-0.01)*100:+.3f}%")
print(f"EX2024_TOP2 ev_2021_2025_contrib={_ce[2021]+_ce[2025]:+.3f}pp share_of_diff_ev={(_ce[2021]+_ce[2025])/(_pe10-_peR)*100:.1f}% day_2021_2025_contrib={_cd[2021]+_cd[2025]:+.3f}pp share_of_diff_day={(_cd[2021]+_cd[2025])/(_pd10-_pdR)*100:.1f}%")
print("TRIALS 1 frozen rule (597/602 verbatim); descriptive ex-2024 yearly sign/magnitude + own-weight contribution + standardized yearly-diff averages + leave-one-more-year-out; 0 new parameter sets, 0 filters derived, 0 scan")
print("NOTE decile cutoffs full-sample quantiles (in-sample descriptive, not a live rule); ex-2024 is a post-hoc removal of the dominant year, not an ex-ante rule; own-weight contributions mix each group's year weights (standardized averages shown alongside); overlapping 10d events, not a portfolio (no terminal/drawdown); bench gross no cost, candidate net incl 0.5% and deferrable exit, excess mixes cost+deferral+selection; yearly cells small in 2019-20/2026 and 2018 has no D10 day, sign counts are descriptive not significance (no t/cluster computed); extra slippage unverified; 2018 warmup-truncated, 2026 partial; survivorship/delisted unverified. Paper only, no candidate, no filter.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
