#!/usr/bin/env python3
"""4225 退市股与ST摘帽/戴帽处理审计: 各主线(62/W4/等权)样本中退市/长停/ST占比与终值敏感性。
数据源仅本地 ~/workspace/data-3y 日线(2023-12-12..2026-12-14)。官方退市日未核实:
 '疑似退市/长缺席'=面板末60个交易日无行(事后定义,仅敏感性诊断,非可交易过滤);
 '长停'=相邻两行交易日序号差>=20; 'everST'=PIT isST观测期内曾=1。
PIT isST只到2026-12-08, 2026-12-09起缺失不回填(isST缺失=不合格/fail-closed)。
W4同4209中心格; 等权=全宇宙日等权收益复利; 62=冷门D文档规格在短面板复刻
 (elig加PIT isST==0门, r20p>0.6/amtp<=0.2/offp<=0.2, 8槽10日lag1, 候选>20爆发日不进槽,
  0.5%成本, 30种子中位; 非2021起全期62复现, 终值不可与全期数字比)。
剔除敏感性均为事后剔除(用未来信息识别疑似退市/everST/长停), 只量幸存者偏差方向/量级,
 不作可交易规则, 不跑五线/奇偶分半, formal_pass=0, 试验计数=1(审计)。"""
import pathlib, warnings, math
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
SRC=pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(SRC,usecols=["date","code","open","close","high","low","volume","isST"],dtype={"code":str})
df["code"]=df["code"].str.zfill(6); days=sorted(df["date"].unique())
def piv(c): return df.pivot(index="date",columns="code",values=c).reindex(days)
Cp=piv("close"); codes=list(Cp.columns)
C,O,H,L,V,ISST=[piv(c).values.astype(float) for c in ["close","open","high","low","volume","isST"]]
T,N=C.shape
print(f"DATA rows={len(df)} days={T} {days[0]}..{days[-1]} codes_with_rows={N} src=data-3y csv.gz universe3446_ref=4160/4161疑似退市171/3446(定义未核实,本项不复现该定义)")
print("DEF 疑似退市/长缺席=末60交易日无行(事后); 长停=相邻行序号差>=20; everST=PIT isST曾=1; 官方退市日未核实")
print("PIT isST缺失不回填: isST缺失日不合格(fail-closed); 剔除敏感性为事后剔除诊断,非可交易过滤")
# --- universe audit ---
finite=np.isfinite(C)
last_idx=np.where(finite.any(0), T-1-np.argmax(finite[::-1],axis=0), -1)
first_idx=np.argmax(finite,axis=0)
suspected=last_idx<=T-1-60
absent_end=last_idx<T-1
everST=np.nanmax(np.where(np.isfinite(ISST),ISST,0),axis=0)==1
maxgap=np.zeros(N,dtype=int)
for j in range(N):
    idx=np.where(finite[:,j])[0]
    if len(idx)>1: maxgap[j]=np.diff(idx).max()
longhalt=maxgap>=20; longhalt10=maxgap>=10
union=suspected|everST|longhalt
isST_cov=np.isfinite(ISST).sum(1)
full_days=[days[i] for i in range(T) if isST_cov[i]>0]
missing_isST=[days[i] for i in range(T) if isST_cov[i]==0]
print(f"ISST last_observed_day={full_days[-1]} missing_days={','.join(missing_isST)} n_missing={len(missing_isST)} st_count_last={int(np.nansum(ISST[days.index(full_days[-1])]))}")
print(f"UNIVERSE codes={N} suspected_delisted_longabsent60={int(suspected.sum())}({suspected.mean()*100:.2f}%) absent_at_end={int(absent_end.sum())}({absent_end.mean()*100:.2f}%) everST={int(everST.sum())}({everST.mean()*100:.2f}%) longhalt20={int(longhalt.sum())}({longhalt.mean()*100:.2f}%) longhalt10={int(longhalt10.sum())} union={int(union.sum())}({union.mean()*100:.2f}%)")
print(f"OVERLAP suspected&everST={int((suspected&everST).sum())} suspected&longhalt20={int((suspected&longhalt).sum())} everST&longhalt20={int((everST&longhalt).sum())} suspected_notST={int((suspected&~everST).sum())}")
# ST transitions: adjacent trading days only, both finite
prev,cur=ISST[:-1],ISST[1:]
both=np.isfinite(prev)&np.isfinite(cur)
dai=(both&(prev==0)&(cur==1)); zhai=(both&(prev==1)&(cur==0))
print(f"ST_TRANSITION adjacent_days 戴帽0to1={int(dai.sum())} codes={int((dai.sum(0)>0).sum())} 摘帽1to0={int(zhai.sum())} codes={int((zhai.sum(0)>0).sum())} total={int(dai.sum()+zhai.sum())}")
# transitions across row gaps (prev observed row not adjacent day): matrix-adjacent misses halt-spanning; count via per-code observed isST sequence
gap_tr=0; gap_dai=0; gap_zhai=0
for j in range(N):
    s=ISST[:,j]; ok=np.where(np.isfinite(s))[0]
    if len(ok)<2: continue
    d=np.diff(ok); ch=np.diff(s[ok])
    m=(d>1)&(ch!=0); gap_tr+=int(m.sum()); gap_dai+=int((m&(ch>0)).sum()); gap_zhai+=int((m&(ch<0)).sum())
print(f"ST_TRANSITION across_gap(停牌/缺行跨越,时点未核实) total={gap_tr} 戴帽={gap_dai} 摘帽={gap_zhai}")
st_share=np.where(isST_cov>0, np.nansum(np.where(np.isfinite(ISST),ISST,0),axis=1)/np.maximum(isST_cov,1), np.nan)
print(f"ST_SHARE daily_mean%={np.nanmean(st_share)*100:.4f} last%={st_share[days.index(full_days[-1])]*100:.4f} max%={np.nanmax(st_share)*100:.4f}")

def share_line(name,mask_codes,total_codes=None):
    k=int(mask_codes.sum()); tot=total_codes if total_codes else N
    return f"{k}/{tot}({k/tot*100:.2f}%)" if tot else "0/0"
groups={"suspected":suspected,"everST":everST,"longhalt20":longhalt,"union":union}
# --- EW ---
ret=np.full_like(C,np.nan); ret[1:]=C[1:]/C[:-1]-1
ret_ok=np.zeros_like(ret,dtype=bool); ret_ok[1:]=np.isfinite(ret[1:])&(C[:-1]>0)
def ew_term(exclude=None,pit_nonst=False,end_idx=None):
    e=T if end_idx is None else end_idx+1
    r=ret[1:e]; ok=ret_ok[1:e].copy()
    if exclude is not None: ok=ok&~exclude[None,:]
    if pit_nonst: ok=ok&(ISST[1:e]==0)
    cnt=ok.sum(1); daily=np.where(cnt>0,np.nansum(np.where(ok,r,0),axis=1)/np.maximum(cnt,1),0.0)
    return float(np.prod(1+daily)), int(cnt.mean()) if len(cnt) else 0, int((cnt>0).sum())
base,_ ,_=ew_term(); base_trunc,_,_=ew_term(end_idx=days.index(full_days[-1]))
print(f"EW baseline_all terminal={base:.6f} baseline_to_isST_last({full_days[-1]})={base_trunc:.6f}")
t_pit,avg_n,nd=ew_term(pit_nonst=True)
print(f"EW pit_nonST_only terminal={t_pit:.6f} diff_vs_trunc%={(t_pit/base_trunc-1)*100:+.4f} avg_codes={avg_n} active_days={nd} note=isST缺失日无成分收益记0")
for gname,g in groups.items():
    t,an,_=ew_term(exclude=g)
    print(f"EW excl_{gname} codes_excl={int(g.sum())} terminal={t:.6f} diff_vs_baseline%={(t/base-1)*100:+.4f} avg_codes={an}")
# --- W4 ---
retC=C/np.vstack([np.full((1,N),np.nan),C[:-1]])-1
limit=(retC>=0.098); limit[~np.isfinite(retC)]=False
Cs=pd.DataFrame(C)
lo60=Cs.rolling(60,min_periods=60).min().values; hi60=Cs.rolling(60,min_periods=60).max().values
rp60=(C-lo60)/np.where(hi60-lo60==0,np.nan,hi60-lo60)
trades=[]
for ti in range(2,T-2):
    lim=limit[ti]&~limit[ti-1]&~limit[ti-2]
    ok=lim&(ISST[ti]==0)&(C[ti]>=3)&np.isfinite(rp60[ti])&(rp60[ti]<=0.5)
    gap=O[ti+1]/C[ti]-1
    band=ok&np.isfinite(gap)&(gap>=-0.04)&(gap<=-0.03)
    for j in np.where(band)[0]:
        if not all(np.isfinite(x) and x>0 for x in (O[ti+1,j],C[ti+1,j],C[ti+2,j])): continue
        trades.append(dict(entry=days[ti+1],ti=ti,j=int(j),code=codes[j],net=float(C[ti+2,j]/O[ti+1,j]-1-0.005)))
trades.sort(key=lambda x:(x["entry"],x["code"]))
def term_of(ts): return float(np.prod([1+x["net"] for x in ts])) if ts else float("nan")
w4_codes=np.array(sorted({x["j"] for x in trades}))
print(f"W4 trades={len(trades)} unique_codes={len(w4_codes)} entry_range={trades[0]['entry']}..{trades[-1]['entry']} terminal_baseline={term_of(trades):.6f} net_mean%={np.mean([x['net'] for x in trades])*100:+.4f}")
for gname,g in groups.items():
    hit=[x for x in trades if g[x["j"]]]; rest=[x for x in trades if not g[x["j"]]]
    uc=int(g[w4_codes].sum())
    print(f"W4 {gname} trades={len(hit)}/{len(trades)}({len(hit)/len(trades)*100:.2f}%) unique_codes={uc}/{len(w4_codes)}({uc/len(w4_codes)*100:.2f}%) terminal_excl={term_of(rest):.6f} diff_vs_baseline%={(term_of(rest)/term_of(trades)-1)*100:+.4f} hit_net_mean%={(np.mean([x['net'] for x in hit])*100 if hit else float('nan')):+.4f}")
# ST during W4 holding (entry..exit isST finite)
st_hold=sum(1 for x in trades if np.any(ISST[x["ti"]+1:x["ti"]+3,x["j"]]==1))
dai_after=sum(1 for x in trades if dai[x["ti"]+1:,x["j"]].any() if x["ti"]+1<T-1)
print(f"W4 st_during_holding={st_hold}/{len(trades)} dai_after_entry_in_panel={dai_after}/{len(trades)}")
# --- 62 replica ---
traded=finite&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60b=np.full_like(C,np.nan); hi60b[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2); off60=Cf/hi60b-1
nhist=np.cumsum(traded,0)
elig=traded&(nhist>=120)&(Cf>=3)&(ISST==0)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    P=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
mask=elig&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
cand=mask.sum(1); cand_days=int((cand>0).sum()); burst_days=int((cand>20).sum())
cand_total=int(mask.sum()); cand_codes=np.where(mask.any(0))[0]
print(f"C62 cand_stock_days={cand_total} cand_days={cand_days} burst_gt20_days={burst_days} unique_cand_codes={len(cand_codes)} first_cand_day={days[int(np.argmax(cand>0))]} elig_last_isST_day={int(elig[days.index(full_days[-1])].sum())} elig_after_isST_missing={int(elig[-1].sum())}")
for gname,g in groups.items():
    sd=int(mask[:,g].sum()); uc=int(g[cand_codes].sum())
    print(f"C62 cand {gname} stock_days={sd}/{cand_total}({sd/cand_total*100:.2f}%) unique_codes={uc}/{len(cand_codes)}({uc/len(cand_codes)*100:.2f}%)")
P=np.cumprod(1+Rc,axis=0)
def run62(seed,exclude=None):
    rng=np.random.default_rng(seed); K,Hd,cost=8,10,0.005
    cap=np.full(K,1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; tl=[]; s=120; e=T-1
    for t in range(s,e+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e):
                r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-cost); hold[j]=-1; tl.append((ent[j],t,i,float(r)))
        if t<e and cand[t-1]<=20:
            mm=mask[t-1]&traded[t]&~luS[t]&elig[t]
            if exclude is not None: mm=mm&~exclude
            idx=np.where(mm)[0]; free=[j for j in range(K) if hold[j]<0]
            if free and len(idx):
                held={h for h in hold if h>=0}; cl=[i for i in idx if i not in held]
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
    v=cap.copy()
    for j in range(K):
        if hold[j]>=0: v[j]=cap[j]*P[e,hold[j]]/P[ent[j],hold[j]]
    return float(v.sum()),tl
def c62_variant(name,exclude):
    fins=[]; tl0=None
    for seed in range(30):
        f,tl=run62(seed,exclude); fins.append(f)
        if seed==0: tl0=tl
    med=float(np.median(fins)); p10=float(np.percentile(fins,10))
    print(f"C62 {name} terminal_median30={med:.6f} p10={p10:.6f} trades_seed0={len(tl0)}")
    return med,tl0
med0,tl0=c62_variant("baseline",None)
t_codes=np.array(sorted({i for _,_,i,_ in tl0}))
print(f"C62 seed0 unique_trade_codes={len(t_codes)} entry_range={days[tl0[0][0]]}..{days[tl0[-1][1]]}")
for gname,g in groups.items():
    hit=[x for x in tl0 if g[x[2]]]; uc=int(g[t_codes].sum())
    print(f"C62 seed0_trades {gname} trades={len(hit)}/{len(tl0)}({len(hit)/len(tl0)*100:.2f}%) unique_codes={uc}/{len(t_codes)}({uc/len(t_codes)*100:.2f}%)")
for gname,g in groups.items():
    med,_=c62_variant(f"excl_{gname}",g)
    print(f"C62 excl_{gname} diff_vs_baseline_median%={(med/med0-1)*100:+.4f}")
print("NOTE 退市最终损失(末收盘后归零/整理期)面板内未核实, EW/W4/62终值均未计该段; 疑似定义事后, 剔除版不可交易")
print("NOTE 62为短面板复刻(2024-06起候选), 非全期62终值复现; 与4160/4161的171/3446定义差异未核实")
print("formal_pass=0")
