#!/usr/bin/env python3
"""4237 data integrity audit: local npz panel + data-3y csv.gz. Descriptive only."""
import hashlib, os, sys
sys.stdout.reconfigure(line_buffering=True)
import numpy as np
import pandas as pd
from collections import Counter

HOME=os.path.expanduser("~")
PANEL=f"{HOME}/workspace/18w-work/data/cache_full5_v2.npz"
BS=f"{HOME}/workspace/18w-work/bs_aligned_v2.npz"
TURN=f"{HOME}/workspace/18w-work/turn_aligned_v2.npz"
CSV=f"{HOME}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"

def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''): h.update(b)
    return h.hexdigest()[:16]
def pct(a,b): return f"{100*a/b:.4f}" if b else "nan"
def q(x):
    x=np.asarray(x,dtype=float); x=x[np.isfinite(x)]
    if len(x)==0: return "n=0"
    return " ".join(f"{k}={v:.4f}" for k,v in zip(
        ["min","p1","p50","p99","max"],np.percentile(x,[0,1,50,99,100])))

for p in [PANEL,BS,TURN,CSV]:
    print(f"FILE {p} bytes={os.path.getsize(p)} sha16={sha(p)}")
print("trial_count=1 descriptive_audit no_threshold_scan_for_strategy formal_pass=0")

# ---------- A npz panel ----------
d=np.load(PANEL,allow_pickle=True); b=np.load(BS,allow_pickle=True); t=np.load(TURN,allow_pickle=True)
O,H,L,C,V=d['O'],d['H'],d['L'],d['C'],d['V']; days=np.array(d['days']); syms=np.array(d['syms'])
isST=b['isST']; amt=b['amt'].astype(float); cbs=b['close_bs'].astype(float); turn=t['turn'].astype(float)
T,N=C.shape
print(f"\n[A_NPZ_PANEL] shape={T}x{N} cells={T*N} days={days[0]}..{days[-1]} syms={N} dup_days={T-len(set(days))} dup_syms={N-len(set(syms))}")
print(f"align_bs_days={np.array_equal(days,b['days'])} align_bs_syms={np.array_equal(syms,b['syms'])} align_turn_days={np.array_equal(days,t['days'])} align_turn_syms={np.array_equal(syms,t['syms'])}")
dt=pd.to_datetime(days)
print("days_monotonic_increasing=",bool(np.all(np.diff(dt.values.astype('datetime64[D]').astype(int))>0)))
gaps=np.diff(dt.values.astype('datetime64[D]').astype(int))
print("calendar_gap_days_counts=",dict(sorted(Counter(gaps.tolist()).items())))
print(f"calendar_gap_max={gaps.max()} gaps_ge_8={(gaps>=8).sum()} list_ge_8="+",".join(f"{days[i]}->{days[i+1]}:{gaps[i]}" for i in np.where(gaps>=8)[0]))
# weekdays absent (includes holidays; NOT proof of missing trading day)
allwd=pd.bdate_range(dt[0],dt[-1]); dtset=set(dt); absent=[x for x in allwd if x not in dtset]
print(f"weekdays_in_span={len(allwd)} panel_days={T} weekdays_absent_incl_holidays={len(absent)} weekend_days_in_panel={int((dt.dayofweek>=5).sum())}")
for y in sorted(set(dt.year)):
    m=dt.year==y; print(f"year={y} panel_days={int(m.sum())} first={days[m][0]} last={days[m][-1]} finite_C={int(np.isfinite(C[m]).sum())}")
fin=np.isfinite(C)
for name,A in [('O',O),('H',H),('L',L),('C',C),('V',V),('amt',amt),('close_bs',cbs),('turn',turn)]:
    f=np.isfinite(A)
    print(f"finite_{name}={int(f.sum())} pct_cells={pct(f.sum(),T*N)} nonfinite={int((~f).sum())} nonpositive_finite={int((f&(A<=0)).sum())} zero_finite={int((f&(A==0)).sum())}")
print(f"finite_C_per_day {q(fin.sum(1))} last_day={days[-1]} finite_C_last={int(fin[-1].sum())} finite_C_prev={int(fin[-2].sum())}")
low=np.argsort(fin.sum(1))[:5]
print("lowest_finite_C_days="+",".join(f"{days[i]}:{int(fin[i].sum())}" for i in low))
# OHLC consistency where all finite
allf=np.isfinite(O)&np.isfinite(H)&np.isfinite(L)&fin
print(f"all_OHLC_finite={int(allf.sum())} H_lt_maxOC={int((allf&(H<np.maximum(O,C)-1e-9)).sum())} L_gt_minOC={int((allf&(L>np.minimum(O,C)+1e-9)).sum())} H_lt_L={int((allf&(H<L-1e-9)).sum())}")
print(f"C_finite_O_missing={int((fin&~np.isfinite(O)).sum())} C_finite_V_missing={int((fin&~np.isfinite(V)).sum())} C_finite_V_zero={int((fin&(V==0)).sum())} C_missing_V_finite_positive={int((~fin&np.isfinite(V)&(V>0)).sum())}")
print(f"C_finite_amt_missing={int((fin&~np.isfinite(amt)).sum())} C_finite_turn_missing={int((fin&~np.isfinite(turn)).sum())} C_finite_close_bs_missing={int((fin&~np.isfinite(cbs)).sum())}")
both=fin&np.isfinite(cbs); diff=np.abs(C-cbs)
print(f"C_vs_close_bs_both={int(both.sum())} absdiff_gt_0.005={int((both&(diff>0.005)).sum())} gt_0.05={int((both&(diff>0.05)).sum())} max_absdiff={np.nanmax(np.where(both,diff,np.nan)):.4f}")
# isST is bool: missing cannot be distinguished from False
print(f"isST_dtype={isST.dtype} isST_true_cells={int(isST.sum())} pct_cells={pct(isST.sum(),T*N)} isST_true_C_finite={int((isST&fin).sum())} isST_true_C_missing={int((isST&~fin).sum())} isST_false_C_finite={int(((~isST)&fin).sum())}")
print(f"isST_true_last_day={int(isST[-1].sum())} isST_true_last_finiteC={int((isST[-1]&fin[-1]).sum())} stocks_ever_isST={int(isST.any(0).sum())} isST_transitions={int((isST[1:]!=isST[:-1]).sum())}")
# per-stock presence / internal gaps (suspension vs missing indistinguishable)
cnt=fin.sum(0); ever=cnt>0
print(f"stocks_ever_finite_C={int(ever.sum())} never={int((~ever).sum())} finite_days_per_stock {q(cnt[ever])}")
first=np.where(ever,np.argmax(fin,axis=0),-1); last=np.where(ever,T-1-np.argmax(fin[::-1],axis=0),-1)
span=np.where(ever,last-first+1,0); internal_missing=np.where(ever,span-cnt,0)
print(f"internal_missing_cells_between_first_last={int(internal_missing.sum())} stocks_with_internal_missing={int((internal_missing>0).sum())} max_internal_missing_one_stock={int(internal_missing.max())}")
print(f"stocks_last_finite_before_final_day={int((ever&(last<T-1)).sum())} stocks_first_finite_after_first_day={int((ever&(first>0)).sum())} stocks_finite_on_last_day={int(fin[-1].sum())}")
# gap runs inside span
runlens=[]; resume_ret=[]; resume_gap=[]
for j in range(N):
    if not ever[j]: continue
    s=fin[first[j]:last[j]+1,j]; i=0
    while i<len(s):
        if not s[i]:
            k=i
            while k<len(s) and not s[k]: k+=1
            runlens.append(k-i)
            a=first[j]+i-1; bb=first[j]+k  # last before, first after
            if a>=0 and bb<T and C[a,j]>0:
                resume_ret.append(C[bb,j]/C[a,j]-1); resume_gap.append(k-i)
            i=k
        else: i+=1
runlens=np.array(runlens); resume_ret=np.array(resume_ret); resume_gap=np.array(resume_gap)
print(f"internal_gap_runs={len(runlens)} gap_run_len {q(runlens)} runs_ge5={int((runlens>=5).sum())} runs_ge20={int((runlens>=20).sum())} runs_ge60={int((runlens>=60).sum())} runs_ge250={int((runlens>=250).sum())}")
for th in [0.105,0.20,0.25,0.50]:
    print(f"resume_after_gap_absret_gt_{th}: n={int((np.abs(resume_ret)>th).sum())} pct_resumes={pct((np.abs(resume_ret)>th).sum(),len(resume_ret))}")
for gmin in [1,5,20]:
    m=resume_gap>=gmin
    print(f"resume_gap_ge{gmin} n={int(m.sum())} absret_gt_0.25={int((m&(np.abs(resume_ret)>0.25)).sum())} absret_gt_0.105={int((m&(np.abs(resume_ret)>0.105)).sum())}")
# adjacent-day jumps (both finite, consecutive panel rows) - adjustment/split suspect
prev=C[:-1]; cur=C[1:]; adj=np.isfinite(prev)&np.isfinite(cur)&(prev>0)
ret=np.where(adj,cur/np.where(prev==0,np.nan,prev)-1,np.nan)
st_adj=isST[1:]|isST[:-1]
print(f"adjacent_pairs_both_finite={int(adj.sum())}")
for th in [0.095,0.105,0.15,0.20,0.25,0.50,1.0]:
    up=int((adj&(ret>th)).sum()); dn=int((adj&(ret<-th)).sum())
    print(f"adj_ret_abs_gt_{th}: total={up+dn} up={up} down={dn} pct_pairs={pct(up+dn,adj.sum())} nonST_either={int((adj&~st_adj&(np.abs(ret)>th)).sum())} ST_either={int((adj&st_adj&(np.abs(ret)>th)).sum())}")
for y in sorted(set(dt.year[1:])):
    m=(dt.year[1:]==y)
    print(f"adj_year={y} pairs={int(adj[m].sum())} absret_gt_0.105={int((adj[m]&(np.abs(ret[m])>0.105)).sum())} absret_gt_0.25={int((adj[m]&(np.abs(ret[m])>0.25)).sum())}")
# exact limit-like and zero-volume jumps; open gaps
print(f"adj_ret_in_9.5_10.5pct_up={int((adj&(ret>=0.095)&(ret<=0.105)).sum())} down={int((adj&(ret<=-0.095)&(ret>=-0.105)).sum())}")
og=np.where(np.isfinite(O[1:])&np.isfinite(prev)&(prev>0),O[1:]/np.where(prev==0,np.nan,prev)-1,np.nan)
ogf=np.isfinite(og)
for th in [0.105,0.25]:
    print(f"open_gap_abs_gt_{th}: n={int((ogf&(np.abs(og)>th)).sum())} pct={pct((ogf&(np.abs(og)>th)).sum(),ogf.sum())}")
idx=np.dstack(np.unravel_index(np.argsort(-np.abs(np.where(adj,ret,0)),axis=None)[:10],ret.shape))[0]
print("largest_adj_absret_top10="+"; ".join(f"{days[i+1]} {syms[j]} ret={ret[i,j]:.4f} Cprev={prev[i,j]:.4f} C={cur[i,j]:.4f} isST={bool(isST[i+1,j])}" for i,j in idx))
print(f"C_price_lt1_finite={int((fin&(C<1)).sum())} C_lt3_finite={int((fin&(C<3)).sum())} pct_finite_lt3={pct((fin&(C<3)).sum(),fin.sum())} C_max={np.nanmax(C):.4f}")
pref=Counter(s[2:5] for s in syms); print("sym_prefix_counts=",dict(sorted(pref.items())))


ratio=np.where(both&(cbs>0),C/np.where(cbs==0,np.nan,cbs),np.nan)
rf=np.isfinite(ratio)
print(f"C_over_close_bs n={int(rf.sum())} {q(ratio[rf])}")
for eps in [0.001,0.01,0.05]:
    print(f"ratio_abs_dev_from1_gt_{eps}: n={int((rf&(np.abs(ratio-1)>eps)).sum())} pct={pct((rf&(np.abs(ratio-1)>eps)).sum(),rf.sum())}")
rprev=ratio[:-1]; rcur=ratio[1:]; radj=np.isfinite(rprev)&np.isfinite(rcur)&(rprev>0)
rstep=np.where(radj,rcur/np.where(rprev==0,np.nan,rprev)-1,np.nan)
print(f"ratio_adjacent_pairs={int(radj.sum())}")
for eps in [0.0005,0.001,0.01,0.05,0.20]:
    print(f"ratio_step_abs_gt_{eps}: n={int((radj&(np.abs(rstep)>eps)).sum())} up={int((radj&(rstep>eps)).sum())} down={int((radj&(rstep<-eps)).sum())} pct_pairs={pct((radj&(np.abs(rstep)>eps)).sum(),radj.sum())}")
print(f"stocks_ratio_ever_dev_gt_0.01={int((rf&(np.abs(ratio-1)>0.01)).any(0).sum())} stocks_ratio_step_gt_0.01_ever={int((radj&(np.abs(rstep)>0.01)).any(0).sum())}")

# ---------- B data-3y csv ----------
df=pd.read_csv(CSV,low_memory=False)
print(f"\n[B_DATA3Y_CSV] rows={len(df)} cols={list(df.columns)}")
print(f"date_min={df.date.min()} date_max={df.date.max()} distinct_dates={df.date.nunique()} distinct_symbols={df.symbol.nunique()} dup_date_symbol={int(df.duplicated(['date','symbol']).sum())}")
print("source_counts=",df.source.value_counts(dropna=False).to_dict())
for c in df.columns:
    print(f"missing_{c}={int(df[c].isna().sum())} pct={pct(df[c].isna().sum(),len(df))}")
byd=df.groupby('date').size()
print(f"rows_per_date {q(byd.values)} last_date_rows={int(byd.iloc[-1])} last3="+",".join(f"{k}:{v}" for k,v in byd.tail(3).items()))
print("lowest_rows_dates="+",".join(f"{k}:{v}" for k,v in byd.nsmallest(5).items()))
for c in ['isST','amount','turnover','volume','prev_close']:
    miss=df[df[c].isna()]
    if len(miss):
        print(f"missing_{c}_by_source={miss.source.value_counts().to_dict()} date_range={miss.date.min()}..{miss.date.max()} distinct_dates={miss.date.nunique()}")
print("isST_value_counts=",df.isST.value_counts(dropna=False).to_dict())
num=df[['open','high','low','close','volume','amount','prev_close','turnover']]
for c in num.columns:
    s=df[c]; print(f"nonpositive_{c}={int((s<=0).sum())} zero_{c}={int((s==0).sum())} max_{c}={s.max()}")
allf2=df[['open','high','low','close']].notna().all(1)
mx=np.maximum(df.open.values,df.close.values); mn=np.minimum(df.open.values,df.close.values)
print(f"csv_all_OHLC_present={int(allf2.sum())} H_lt_maxOC={int((allf2.values&(df.high.values<mx-1e-9)).sum())} L_gt_minOC={int((allf2.values&(df.low.values>mn+1e-9)).sum())} H_lt_L={int((allf2.values&(df.high.values<df.low.values-1e-9)).sum())}")
dates_sorted=sorted(df.date.unique()); dpos={d:i for i,d in enumerate(dates_sorted)}
sym_sorted=sorted(df.symbol.unique()); spos={s:i for i,s in enumerate(sym_sorted)}
di=df.date.map(dpos).values; si=df.symbol.map(spos).values
order=np.lexsort((di,si)); di_s,si_s=di[order],si[order]
close_s=df.close.values[order]; prevclose_s=df.prev_close.values[order]
same=np.zeros(len(df),bool); same[1:]=si_s[1:]==si_s[:-1]
prev_row_close=np.full(len(df),np.nan); prev_row_close[1:]=close_s[:-1]; prev_row_close[~same]=np.nan
prev_di=np.full(len(df),-999); prev_di[1:]=di_s[:-1]
adjrow=same&(di_s-prev_di==1)
chk=adjrow&np.isfinite(prevclose_s)&np.isfinite(prev_row_close)
dlt=np.abs(prevclose_s-prev_row_close)
print(f"csv_adjacent_row_pairs={int(adjrow.sum())} prev_close_vs_prev_row_close_checked={int(chk.sum())} absdiff_gt_0.005={int((chk&(dlt>0.005)).sum())} gt_0.05={int((chk&(dlt>0.05)).sum())} max={np.nanmax(np.where(chk,dlt,np.nan)):.4f}")
r=df.close.values/df.prev_close.values-1; rf=np.isfinite(r)&(df.prev_close.values>0)
print(f"csv_ret_vs_prev_close_n={int(rf.sum())}")
for th in [0.095,0.105,0.15,0.20,0.25,0.50]:
    print(f"csv_absret_vs_prevclose_gt_{th}: total={int((rf&(np.abs(r)>th)).sum())} up={int((rf&(r>th)).sum())} down={int((rf&(r<-th)).sum())} pct={pct((rf&(np.abs(r)>th)).sum(),rf.sum())}")
r2=close_s/np.where(prev_row_close==0,np.nan,prev_row_close)-1; rf2=adjrow&np.isfinite(r2)&(prev_row_close>0)
for th in [0.105,0.25]:
    print(f"csv_adjacent_absret_gt_{th}: n={int((rf2&(np.abs(r2)>th)).sum())} pct_pairs={pct((rf2&(np.abs(r2)>th)).sum(),rf2.sum())}")
# internal gaps per symbol via bincount on sorted codes
cnt_s=np.bincount(si,minlength=len(sym_sorted))
first_di=np.full(len(sym_sorted),10**9); last_di=np.full(len(sym_sorted),-1)
np.minimum.at(first_di,si,di); np.maximum.at(last_di,si,di)
internal=(last_di-first_di+1)-cnt_s
print(f"csv_symbols={len(sym_sorted)} symbols_with_internal_missing={int((internal>0).sum())} internal_missing_cells={int(internal.sum())} max_one={int(internal.max())}")
last_mask=df.date.values==df.date.max()
print(f"csv_symbols_present_last_date={len(set(df.symbol.values[last_mask]))} symbols_absent_last_date={df.symbol.nunique()-len(set(df.symbol.values[last_mask]))}")
csv_syms=set(df.symbol); npz_syms=set(syms)
print(f"syms_csv_only={len(csv_syms-npz_syms)} syms_npz_only={len(npz_syms-csv_syms)} syms_common={len(csv_syms&npz_syms)}")
daypos={d:i for i,d in enumerate(days)}; sympos={s:i for i,s in enumerate(syms)}
odi=np.array([daypos.get(d,-1) for d in df.date.values]); osi=np.array([sympos.get(s,-1) for s in df.symbol.values])
ovm=(odi>=0)&(osi>=0)
npz_C=np.full(len(df),np.nan); npz_C[ovm]=C[odi[ovm],osi[ovm]]
npz_cbs=np.full(len(df),np.nan); npz_cbs[ovm]=cbs[odi[ovm],osi[ovm]]
npz_st=np.zeros(len(df),bool); npz_st[ovm]=isST[odi[ovm],osi[ovm]]
both2=ovm&np.isfinite(df.close.values)&np.isfinite(npz_C)
dd=np.abs(df.close.values-npz_C)
print(f"overlap_rows={int(ovm.sum())} overlap_both_close={int(both2.sum())} csv_close_npz_missing={int((ovm&np.isfinite(df.close.values)&~np.isfinite(npz_C)).sum())} csv_close_vs_npzC_absdiff_gt_0.005={int((both2&(dd>0.005)).sum())} gt_0.05={int((both2&(dd>0.05)).sum())} max_absdiff={np.nanmax(np.where(both2,dd,np.nan)):.4f}")
both3=ovm&np.isfinite(df.close.values)&np.isfinite(npz_cbs); dd3=np.abs(df.close.values-npz_cbs)
print(f"overlap_both_close_bs={int(both3.sum())} csv_close_vs_npz_close_bs_absdiff_gt_0.005={int((both3&(dd3>0.005)).sum())} gt_0.05={int((both3&(dd3>0.05)).sum())} max_absdiff={np.nanmax(np.where(both3,dd3,np.nan)):.4f}")
stchk=ovm&df.isST.notna().values
print(f"overlap_isST_checked={int(stchk.sum())} isST_mismatch_csv_vs_npz={int((stchk&((df.isST.values==1)!=npz_st)).sum())}")
print("csv_dates_not_in_npz=" + chr(44).join(sorted(set(df.date)-set(days))))
dmin,dmax=df.date.min(),df.date.max()
inrange=[d for d in days if dmin<=d<=dmax]
print(f"npz_dates_in_csv_range={len(inrange)} npz_dates_in_range_absent_csv={len(set(inrange)-set(df.date))} list="+chr(44).join(sorted(set(inrange)-set(df.date))))


# qfq-vs-raw threshold discordance + sina splice jump
disc=both&((C>=3)!=(cbs>=3))
print(f"price_ge3_discordance_C_vs_close_bs={int(disc.sum())} C_lt3_cbs_ge3={int((both&(C<3)&(cbs>=3)).sum())} C_ge3_cbs_lt3={int((both&(C>=3)&(cbs<3)).sum())} pct_both={pct(disc.sum(),both.sum())}")
print(f"ratio_dev_gt_0.01_last_npz_day={int((np.isfinite(ratio[-1])&(np.abs(ratio[-1]-1)>0.01)).sum())} finite_last={int(np.isfinite(ratio[-1]).sum())}")
for d0,d1 in [('2026-12-08','2026-12-09'),('2026-12-09','2026-12-10'),('2026-12-11','2026-12-14')]:
    a=df[df.date==d0].set_index('symbol').close; bb=df[df.date==d1].set_index('symbol').close
    common=a.index.intersection(bb.index); rr=bb[common]/a[common]-1
    print(f"splice_{d0}_to_{d1} common={len(common)} absret_gt_0.105={int((rr.abs()>0.105).sum())} gt_0.25={int((rr.abs()>0.25).sum())} gt_0.5={int((rr.abs()>0.5).sum())} max_absret={rr.abs().max():.4f} median_ret={rr.median():.4f}")

print("""
[IMPACT_MAP qualitative, no new strategy test]
I1 npz_max_date_earlier_than_csv_max: any conclusion labelled latest/recent/2026-decay on npz panel stops at npz max; csv extension rows lack isST/amount/turnover so cannot extend PIT-ST-filtered conclusions without imputation.
I2 isST_bool_no_missing_code: PIT isST exclusion (62/W4/baskets/548-style filters) cannot distinguish true non-ST from missing-encoded-False inside npz; csv sina segment isST explicitly missing.
I3 internal_missing_equals_suspension_or_missing: holding/exit deferral, candidate ageing, first/last appearance and delisting treatment all inherit this ambiguity; forward-fill conventions change returns around resumption.
I4 adjacent_absret_gt_25pct_and_resume_jumps: unadjusted/crude-adjustment breaks (split/dividend/resumption, cause unverified per event) contaminate momentum/cold/relative-position features and any return not winsorised/zeroed; zeroing |R|>25pct removes both data breaks and genuine resumption moves.
I5 prev_close_is_prev_row_close_not_official_preclose_in_csv: limit-up/down approximation and gap entries (W4 low-open, score-board first-board) misclassify ex-div/ex-rights days; official preclose absent.
I6 amount_turnover_missing_segments: liquidity/turnover/amount-rank features (62 amount quantile, score-board turnover) not computable on sina segment; volume present but amount absent breaks amount-based screens if extended.
I7 never_or_absent_symbols_and_last_day_absent: universe survivorship/delisting handling depends on retaining never-traded and absent-last-day symbols in denominator; dropping them inflates baskets.
I9 C_is_forward_adjusted_like_ratio_le1_steps_up_to_1_vs_close_bs_raw_and_csv_local_close_equals_C_but_sina_close_raw: price>=3 eligibility, low-price baskets, rp60 and limit approx on C are qfq-price based not traded-price based; splice-day jump counts above are the realised check (anchoring at panel end makes last-day ratio=1); future re-anchoring/rebuild would rescale historical C and break comparability of price-level filters across vintages. Cause/label of adjustment unverified beyond ratio pattern.\nI8 close_vs_close_bs_and_csv_vs_npz_mismatch_counts_above: if nonzero, price-source choice changes signals near thresholds (price>=3, limit approx, rp60); if zero, that channel is clean on overlap.
formal_pass=0""")
