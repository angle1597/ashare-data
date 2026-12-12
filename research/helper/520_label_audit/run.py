"""520 历史涨停/退市/ST标签抽样核对.
本地无交易所公告/证券名称对照源(面板仅代码+OHLCV+isST+close_bs/amt),
故不给外部口径错误率(未核实), 只做内部一致性+跨源核对:
 涨停判定(luS: R>=9.5% & 收=高) vs 理论涨停价 round(前收*1.10/1.05(ST),2);
 isST vs 5%涨跌幅约束/孤立1日ST段/ST时段长度;
 退市(末成交日代理)后 cache vs bs(close_bs/amt) 是否还有行情;
 OHLC自洽; cache收盘 vs bs收盘跨源一致.
固定种子20261212分层抽200股日: 涨停候选50 + isST成交50 + 退市末20成交日50 + 一般成交50.
另报全面板总体率作对照. 窗口2021-01-04..2026-11-30, 主板3446只含退市代理."""
import os, hashlib, math, time
import numpy as np
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
FILES=(f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz")
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(FILES[0],allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(FILES[1],allow_pickle=False); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); CBS=bs["close_bs"].astype(float); AMTBS=bs["amt"].astype(float)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
di={x:i for i,x in enumerate(days)}; S,E=di["2021-01-04"],di["2026-11-30"]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} window={days[S]}..{days[E]} ndays={E-S+1}")
print("EXTERNAL_SOURCE exchange_announcement=none_local security_name=none_local external_error_rate=UNVERIFIED")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
win=np.zeros((T,N),bool); win[S:E+1]=True
prevC=np.full_like(C,np.nan); prevC[1:]=C[:-1]
R=np.full_like(C,np.nan); R[1:]=C[1:]/C[:-1]-1
hasprev=np.isfinite(prevC)&(prevC>0)
luS=traded&(R>=0.095)&(C>=H*0.999)          # 既有脚本涨停封板判定
dnS=traded&(R<=-0.095)&(C<=L*1.001)
lim=np.where(ISST,1.05,1.10)
theory_up=np.round(prevC*lim,2); theory_dn=np.round(prevC*(2-lim),2)  # ST 0.95 / 非ST 0.90
sealed_theory=traded&hasprev&(C>=theory_up-0.005)&(C>=H-0.005)
sealed_dn_theory=traded&hasprev&(C<=theory_dn+0.005)&(C<=L+0.005)
last_tr=np.where(traded.any(0),T-1-np.argmax(traded[::-1],0),-1)
gone=main&(last_tr<E-20)&(last_tr>=S)
print(f"DELIST_PROXY gone_main_last_trade_before_{days[E-20]}={int(gone.sum())}/{int(main.sum())} (delisted vs long-suspension not distinguished, unverified)")
# 退市末20个成交日掩码
tail=np.zeros((T,N),bool)
for i in np.where(gone)[0]:
    idx=np.where(traded[:,i])[0][-20:]; tail[idx,i]=True
# ---- 分层抽样 4x50 ----
rng=np.random.default_rng(20261212)
strata={
 "A_lu_candidate": win&luS,
 "B_isST_traded": win&traded&ISST,
 "C_delist_tail20": win&tail,
 "D_general_traded": win&traded,
}
sample={}  # (t,i)->stratum
for name,mask in strata.items():
    idx=np.argwhere(mask)
    pick=idx[rng.choice(len(idx),50,replace=False)]
    sample[name]=[(int(t),int(i)) for t,i in pick]
    yrs={}
    for t,i in sample[name]: yrs[days[t][:4]]=yrs.get(days[t][:4],0)+1
    print(f"SAMPLE {name} population={len(idx)} drawn=50 years={dict(sorted(yrs.items()))}")
allpts=[p for v in sample.values() for p in v]
print(f"SAMPLE total_drawn={len(allpts)} unique_stockdays={len(set(allpts))} unique_syms={len(set(i for t,i in allpts))} seed=20261212")
# ---- 逐项检查定义 ----
def checks(t,i):
    out={}
    out["ohlc_violation"]=bool(traded[t,i] and not (L[t,i]<=min(O[t,i],C[t,i])+0.001 and max(O[t,i],C[t,i])<=H[t,i]+0.001))
    both=np.isfinite(C[t,i]) and np.isfinite(CBS[t,i]) and C[t,i]>0
    out["price_cross_mismatch_gt0.1pct"]=bool(both and abs(C[t,i]-CBS[t,i])/C[t,i]>0.001) if both else None
    out["price_cross_mismatch_gt1pct"]=bool(both and abs(C[t,i]-CBS[t,i])/C[t,i]>0.01) if both else None
    out["luS_not_sealed_theory"]=bool(luS[t,i] and not sealed_theory[t,i]) if luS[t,i] else None
    out["sealed_theory_not_luS"]=bool(sealed_theory[t,i] and not luS[t,i]) if sealed_theory[t,i] else None
    out["st_limit_breach_absR_gt5.5pct"]=bool(abs(R[t,i])>0.055) if (ISST[t,i] and traded[t,i] and np.isfinite(R[t,i])) else None
    out["nonst_absR_gt10.5pct"]=bool(abs(R[t,i])>0.105) if ((not ISST[t,i]) and traded[t,i] and np.isfinite(R[t,i])) else None
    out["st_isolated_1day"]=bool(ISST[t,i] and not ISST[t-1,i] and not ISST[t+1,i]) if (ISST[t,i] and 0<t<T-1) else None
    if gone[i]:
        lt=last_tr[i]
        out["bs_quote_after_last_cache_trade"]=bool(np.isfinite(CBS[lt+1:,i]).any() and (np.nan_to_num(AMTBS[lt+1:,i])>0).any())
        out["cache_trade_after_last_cache_trade"]=bool(traded[lt+1:,i].any())  # 构造上恒False, 仅示同义反复
    else:
        out["bs_quote_after_last_cache_trade"]=None
        out["cache_trade_after_last_cache_trade"]=None
    return out
CHECK_NAMES=["ohlc_violation","price_cross_mismatch_gt0.1pct","price_cross_mismatch_gt1pct",
 "luS_not_sealed_theory","sealed_theory_not_luS","st_limit_breach_absR_gt5.5pct",
 "nonst_absR_gt10.5pct","st_isolated_1day","bs_quote_after_last_cache_trade",
 "cache_trade_after_last_cache_trade"]
def wilson(k,n):
    if n==0: return (float('nan'),float('nan'))
    z=1.96; p=k/n; den=1+z*z/n; c=(p+z*z/(2*n))/den
    h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return (max(0,c-h),min(1,c+h))
rows=[]
for name,pts in sample.items():
    for t,i in pts:
        ck=checks(t,i); rows.append((name,t,i,ck))
for name in list(strata)+["ALL"]:
    sub=[r for r in rows if name=="ALL" or r[0]==name]
    for cn in CHECK_NAMES:
        vals=[r[3][cn] for r in sub if r[3][cn] is not None]
        if vals:
            k=sum(vals); lo,hi=wilson(k,len(vals))
            print(f"CHECK stratum={name} check={cn} flagged={k}/{len(vals)} rate={k/len(vals):.4f} wilson95=[{lo:.4f},{hi:.4f}]")
anyflag=[any(v for v in r[3].values() if v) for r in rows]
print(f"CHECK stratum=ALL check=any_flag flagged={sum(anyflag)}/{len(rows)} rate={sum(anyflag)/len(rows):.4f}")
for seg,ys in [("2021-23",("2021","2022","2023")),("2024-26",("2024","2025","2026"))]:
    sub=[r for r in rows if days[r[1]][:4] in ys]
    k=sum(any(v for v in r[3].values() if v) for r in sub)
    print(f"SEGMENT {seg} sampled={len(sub)} any_flag={k} rate={k/max(len(sub),1):.4f}")
for y in ["2021","2022","2023","2024","2025","2026"]:
    sub=[r for r in rows if days[r[1]][:4]==y]
    k=sum(any(v for v in r[3].values() if v) for r in sub)
    print(f"YEAR {y} sampled={len(sub)} any_flag={k} rate={k/max(len(sub),1):.4f}" if sub else f"YEAR {y} sampled=0")
# 被标记者明细(至多15)
shown=0
for name,t,i,ck in rows:
    fl=[k for k,v in ck.items() if v]
    if fl and shown<15:
        print(f"FLAGGED {name} {days[t]} {syms[i]} isST={bool(ISST[t,i])} O={O[t,i]:.2f} H={H[t,i]:.2f} L={L[t,i]:.2f} C={C[t,i]:.2f} prevC={prevC[t,i]:.2f} R={R[t,i]:.4f} theory_up={theory_up[t,i]:.2f} close_bs={CBS[t,i]:.2f} flags={','.join(fl)}")
        shown+=1
print(f"FLAGGED_SHOWN={shown}")
# ---- 全面板总体率(对照) ----
def poprate(label,mask,denom):
    k=int((mask&denom).sum()); n=int(denom.sum())
    print(f"POP {label} flagged={k}/{n} rate={k/max(n,1):.6f}")
wtr=win&traded
poprate("ohlc_violation", ~( (L<=np.minimum(O,C)+0.001)&(np.maximum(O,C)<=H+0.001) ), wtr)
both=win&np.isfinite(C)&np.isfinite(CBS)&(C>0)
poprate("price_cross_mismatch_gt0.1pct", np.abs(C-CBS)/np.where(C>0,C,np.nan)>0.001, both)
poprate("price_cross_mismatch_gt1pct", np.abs(C-CBS)/np.where(C>0,C,np.nan)>0.01, both)
poprate("luS_not_sealed_theory", ~sealed_theory, win&luS)
poprate("sealed_theory_not_luS", ~luS, win&sealed_theory)
poprate("luS_total_share_of_traded", luS, wtr)
poprate("sealed_theory_share_of_traded", sealed_theory, wtr)
poprate("st_limit_breach_absR_gt5.5pct", np.abs(R)>0.055, win&traded&ISST&np.isfinite(R))
poprate("nonst_absR_gt10.5pct", np.abs(R)>0.105, win&traded&~ISST&np.isfinite(R))
poprate("isST_share_of_traded", ISST, wtr)
poprate("isST_on_nontraded", ISST, win&~traded)
# ST段长度/孤立段(全期, 主板)
spells=[]
for i in range(N):
    s=ISST[:,i]; ch=np.diff(np.concatenate(([0],s.view(np.int8),[0])))
    starts=np.where(ch==1)[0]; ends=np.where(ch==-1)[0]
    spells += list(ends-starts)
spells=np.array(spells)
print(f"ST_SPELLS n_spells={len(spells)} median_len={np.median(spells):.0f} len1={int((spells==1).sum())} len_le5={int((spells<=5).sum())} len_ge250={int((spells>=250).sum())} max_len={int(spells.max())}")
trans=int((ISST[1:]!=ISST[:-1]).sum())
print(f"ST_TRANSITIONS total={trans} per_sym={trans/N:.2f}")
# 退市跨源: gone股票末成交日后bs行情; 反向bs末有限日后cache成交
bs_after=0; cache_after_bs=0; gap_resume=0
for i in np.where(gone)[0]:
    lt=last_tr[i]
    if np.isfinite(CBS[lt+1:,i]).any() and (np.nan_to_num(AMTBS[lt+1:,i])>0).any(): bs_after+=1
    fin=np.where(np.isfinite(CBS[:,i])&(np.nan_to_num(AMTBS[:,i])>0))[0]
    if len(fin) and traded[fin[-1]+1:,i].any(): cache_after_bs+=1
for i in range(N):
    idx=np.where(traded[:,i])[0]
    if len(idx)>1 and (np.diff(idx)>=60).any(): gap_resume+=1
print(f"DELIST_CROSS gone={int(gone.sum())} bs_quote_after_last_cache_trade={bs_after} cache_trade_after_last_bs_quote={cache_after_bs}")
print(f"GAP_RESUME syms_with_trade_after_ge60day_gap={gap_resume}/{N}")
# 涨停不一致构成: luS但非理论封板时 R 分布
m=win&luS&~sealed_theory
if m.any():
    print(f"LU_MISMATCH_DETAIL n={int(m.sum())} R_median={np.nanmedian(R[m]):.4f} R_p10={np.nanpercentile(R[m],10):.4f} R_p90={np.nanpercentile(R[m],90):.4f} isST_share={ISST[m].mean():.4f} C_below_theory_median_pct={np.nanmedian((theory_up[m]-C[m])/theory_up[m])*100:.4f}")
m2=win&sealed_theory&~luS
if m2.any():
    print(f"LU_REVERSE_DETAIL n={int(m2.sum())} R_median={np.nanmedian(R[m2]):.4f} isST_share={ISST[m2].mean():.4f}")
mm=both&(np.abs(C-CBS)/np.where(C>0,C,np.nan)>0.001)
ratio=np.where(mm,CBS/np.where(C>0,C,np.nan),np.nan)
print(f"CROSS_RATIO n={int(mm.sum())} bs_gt_cache_share={np.nanmean(ratio[mm]>1):.4f} ratio_median={np.nanmedian(ratio):.4f} ratio_p90={np.nanpercentile(ratio,90):.4f} (qfq-vs-raw adjustment basis presumed, unverified)")
poprate("sealed_theory_not_luS_nonST_only", ~luS, win&sealed_theory&~ISST)
poprate("sealed_theory_ST_share", ISST, win&sealed_theory)
poprate("st_sealed_theory_share_of_ST_traded", sealed_theory, win&traded&ISST)
print(f"ELAPSED_SEC={time.time()-t0:.1f}")
