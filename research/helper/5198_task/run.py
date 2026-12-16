#!/usr/bin/env python3
"""5198 62池ST/退市风险回看: 冻结3071/5017爆发日版(5193/5194同引擎逐笔复用)
主板含退市/PIT逐日isST剔除/上市>=120/价>=3/近60日无|单日|>25%;
候选=20日涨幅分位>0.6+20日均额分位<=0.2+60日高回撤分位<=0.2;
T信号/T+1收盘买(复核资格/成交/非封涨停)/8槽/持10日收盘卖/封跌停停牌顺延/信号日候选>20不进槽/30种子0-29.
两臂: A基线(冻结版本身无财报门) B=A+最近财报不亏(epsTTM>=0, fin_bs pubDate<=信号日PIT,同4476,缺失fail-closed).
事件: 入场后首次isST=True(PIT逐日, 不用当前ST名); 退市=meta status=0且outDate在窗内(同246/271, 仅作事后结局标签不作宇宙过滤).
损失: 实际逐笔毛/净收益 + 假想持有至首次ST日收盘/退市最后成交价.
formal_pass=0: 风险审计, 不报过线候选.
依赖 ~/workspace/18w-work/{data/cache_full5_v2.npz,bs_aligned_v2.npz,data/fin_bs.csv.gz,data/meta.csv}
"""
import os, datetime as dt
import numpy as np, pandas as pd
W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window 2021-01-04..2026-11-30 follow_to_panel_end={days[-1]}")
print(f"isST_true_stockdays={int(ISST.sum())} stocks_ever_ST_in_panel={int((ISST.sum(0)>0).sum())}")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    P=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
mask=elig&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])

# ---- 财报 PIT (4476同口径) ----
fin=pd.read_csv(f"{W}/data/fin_bs.csv.gz",dtype={'code':str})
print(f"FIN rows={len(fin)} pubDate {fin.pubDate.min()}..{fin.pubDate.max()} epsTTM_nan={int(fin.epsTTM.isna().sum())}")
fin=fin.dropna(subset=['pubDate','statDate']).copy(); fin['code6']=fin.code.str[-6:]
fin=fin.sort_values(['code6','statDate','pubDate']).drop_duplicates(subset=['code6','statDate'],keep='first')
code_idx={}
for i,sym in enumerate(syms): code_idx.setdefault(sym[-6:],i)
HAS=np.zeros((T,N),bool); EPS_OK=np.zeros((T,N),bool); EPS_NEG=np.zeros((T,N),bool)
days_arr=np.array(days)
for code6,g in fin.groupby('code6'):
    if code6 not in code_idx: continue
    i=code_idx[code6]; g=g.sort_values(['pubDate','statDate'])
    eff_pub=[]; eff_eps=[]; best=""
    for pub,stat,eps in zip(g.pubDate,g.statDate,g.epsTTM):
        if stat>best: best=stat; eff_pub.append(pub); eff_eps.append(eps)
    if not eff_pub: continue
    idx=np.searchsorted(np.array(eff_pub),days_arr,side='right')-1
    ok=idx>=0; ea=np.array(eff_eps,float)
    HAS[ok,i]=True
    EPS_OK[ok,i]=np.isfinite(ea[idx[ok]])&(ea[idx[ok]]>=0)
    EPS_NEG[ok,i]=np.isfinite(ea[idx[ok]])&(ea[idx[ok]]<0)

# ---- 退市结局标签 (246/271同口径, 事后标签) ----
meta=pd.read_csv(f"{W}/data/meta.csv",dtype=str)
meta["code2"]=meta["code"].str.replace(".","",regex=False); mm=meta.set_index("code2")
out_date=[None]*N; status=[None]*N
for i,s in enumerate(syms):
    if s in mm.index:
        status[i]=mm.at[s,"status"]; od=mm.at[s,"outDate"]
        out_date[i]=od if isinstance(od,str) and od else None
delist=np.array([status[i]=="0" and out_date[i] is not None and "2021-01-04"<=out_date[i]<="2026-11-30" for i in range(N)])
last_tr=np.full(N,-1)
for i in range(N):
    idx=np.where(traded[:,i])[0]
    if len(idx): last_tr[i]=idx[-1]
print(f"DELIST meta_status0={sum(1 for x in status if x=='0')} outDate_in_window={int(delist.sum())} traded={int((delist&(traded.sum(0)>0)).sum())}")

# 首次ST日矩阵: next_st[t,i]=t之后(含t)首个isST日, 无则-1 (逆向扫描)
next_st=np.full((T,N),-1,dtype=int); nxt=np.full(N,-1)
for t in range(T-1,-1,-1):
    nxt=np.where(ISST[t],t,nxt); next_st[t]=nxt

COSTS=[0.0025,0.005,0.01]
def run(mask_arm,start="2021-01-04",end="2026-11-30",nsim=30,curve=False,record=False):
    s=days.index(next(x for x in days if x>=start)); e=max(i for i,x in enumerate(days) if x<=end)
    cands=[None]*T; burst=0; sigdays=0
    for t in range(s,e):
        sigdays+=1
        if int(mask[t-1].sum())>20: burst+=1; continue  # 爆发日按基线候选数判定(5194同)
        idx=np.where(mask_arm[t-1]&traded[t]&~luS[t]&elig[t])[0]
        if len(idx): cands[t]=idx
    fin=np.zeros((nsim,3)); mdd=np.zeros((nsim,3)); ntr=np.zeros(nsim); curves=[]; trades=[]
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((8,3),1/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8
        eq=np.zeros((e-s+1,3)); ntl=0
        for t in range(s,e+1):
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==e):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-np.array(COSTS))
                    if record: trades.append((k,ent[j],t,i,r,t-exd[j]))
                    hold[j]=-1; ntl+=1
            if t<e and cands[t] is not None:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10
            v=cap.copy()
            for j in range(8):
                i=hold[j]
                if i>=0: v[j]=cap[j]*P[t,i]/P[ent[j],i]
            eq[t-s]=v.sum(0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=ntl
        if curve: curves.append(eq)
    return dict(fin=fin,mdd=mdd,ntr=ntr,burst=burst,sigdays=sigdays,s=s,e=e,trades=trades,
                curves=np.array(curves) if curve else None,cands=cands)

arms=[("A_baseline_nofin",mask),("B_epsTTM>=0",mask&EPS_OK)]
res={}
for name,mk in arms:
    o=run(mk,curve=True,record=True); res[name]=o
    print(f"[{name}] burst={o['burst']}/{o['sigdays']} trades_total={len(o['trades'])} trades_med={np.median(o['ntr']):.0f}")
    for ci,c in enumerate(COSTS):
        f=o['fin'][:,ci]
        print(f"  cost{c*100:.2f}% med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} mdd_med={np.median(o['mdd'][:,ci]):.4f}")
a_med=float(np.median(res["A_baseline_nofin"]['fin'][:,1])); b_med=float(np.median(res["B_epsTTM>=0"]['fin'][:,1]))
print(f"REPLICA A med@0.5%={a_med:.4f} target5194=2.7307 diff={a_med-2.7307:+.6f}")
print(f"REPLICA B med@0.5%={b_med:.4f} target4476=2.7502 diff={b_med-2.7502:+.6f}")
assert abs(a_med-2.7307)<5e-4 and abs(b_med-2.7502)<5e-4,"replica fail, stop"
for name,mk in arms:
    for tag,kw in [("SEG2021-23",dict(end="2023-12-29")),("SEG2024-26",dict(start="2024-01-02"))]:
        o=run(mk,**kw); print(f"[{name} {tag}] med@0.5%={np.median(o['fin'][:,1]):.4f} trades_med={np.median(o['ntr']):.0f}")
    ys=[]
    for y in range(2021,2027):
        o=run(mk,start=f"{y}-01-01",end=min(f"{y}-12-31","2026-11-30"))
        ys.append(f"{y}:{np.median(o['fin'][:,1]):.4f}")
    print(f"[{name} YEAR med@0.5%] "+" ".join(ys))
# 周t (A/B 中位曲线 vs 主板等权)
for name in res:
    o=res[name]; cur=np.median(o['curves'][:,:,1],axis=0); dd=days[o['s']:o['e']+1]
    lr=np.diff(np.log(cur)); br=mret[o['s']+1:o['e']+1]; wk={}
    for i,x in enumerate(dd[1:]):
        key=dt.date.fromisoformat(x).isocalendar()[:2]; wk.setdefault(key,[0.0,0.0])
        wk[key][0]+=lr[i]; wk[key][1]+=br[i]
    aa=np.array([wk[k][0] for k in sorted(wk)]); bb=np.array([wk[k][1] for k in sorted(wk)])
    ex=aa-bb; print(f"WEEKLY {name} n={len(ex)} excess_mean={ex.mean():.6f} t={ex.mean()/(ex.std(ddof=1)/np.sqrt(len(ex))):.4f}")
s0=res["A_baseline_nofin"]['s']; e0=res["A_baseline_nofin"]['e']
print(f"CONTROL mainboard_EQW_terminal={np.prod(1+mret[s0+1:e0+1]):.4f} (同形随机沿5017中位0.6881@0.5%未重跑)")

def enrich(trades):
    """trades:(seed,entry,exit,i,gross,delay) -> dict arrays"""
    ent=np.array([x[1] for x in trades]); ex=np.array([x[2] for x in trades])
    ii=np.array([x[3] for x in trades]); gr=np.array([x[4] for x in trades]); dl=np.array([x[5] for x in trades])
    st_day=np.array([next_st[min(e_+1,T-1),i] if e_+1<T else -1 for e_,i in zip(ent,ii)])
    return dict(ent=ent,ex=ex,ii=ii,gr=gr,dl=dl,st_day=st_day,
                st_hold=(st_day>=0)&(st_day<=ex), st_ever=st_day>=0,
                dl_ever=delist[ii],
                eps_ok=EPS_OK[ent-1,ii], eps_neg=EPS_NEG[ent-1,ii], has=HAS[ent-1,ii])
def stats(gr):
    if len(gr)==0: return "n=0"
    return (f"n={len(gr)} gross_mean={gr.mean():+.4f} med={np.median(gr):+.4f} win={np.mean(gr>0):.4f} "
            f"min={gr.min():+.4f} net05_mean={gr.mean()-0.005:+.4f} sum_gross={gr.sum():+.4f}")
for name in res:
    E=enrich(res[name]['trades']); n=len(E['gr'])
    print(f"\n== TRADES {name} n={n} unique_syms={len(set(E['ii'].tolist()))} ==")
    for lab,sel in [("ST_during_hold(entry..exit)",E['st_hold']),
                    ("ST_ever_after_entry(to_panel_end)",E['st_ever']),
                    ("delist_later(outDate_in_window)",E['dl_ever']),
                    ("ST_or_delist_ever",E['st_ever']|E['dl_ever']),
                    ("neither",~(E['st_ever']|E['dl_ever'])),("all",np.ones(n,bool))]:
        print(f"  {lab}: share={sel.mean():.5f} unique={len(set(E['ii'][sel].tolist()))} {stats(E['gr'][sel])}")
    # 固定horizon(分母=可完整观察者)
    for h in (60,250):
        obs=E['ent']+h<=T-1; hit=obs&(E['st_day']>=0)&(E['st_day']<=E['ent']+h)
        dlhit=obs&E['dl_ever']&np.array([out_date[i] is not None and out_date[i]<=days[min(e_+h,T-1)] for e_,i in zip(E['ent'],E['ii'])])
        print(f"  horizon{h}d observable_n={int(obs.sum())} ST_within={int(hit.sum())} share={hit.sum()/max(obs.sum(),1):.5f} delist_within={int(dlhit.sum())} share={dlhit.sum()/max(obs.sum(),1):.5f}")
    # 距离与假想持有损失
    sel=E['st_ever']
    if sel.any():
        gap=E['st_day'][sel]-E['ent'][sel]
        hold_st=np.array([Cf[sd,i]/Cf[e_,i]-1 for sd,e_,i in zip(E['st_day'][sel],E['ent'][sel],E['ii'][sel])])
        print(f"  ST_gap_days min={gap.min()} med={np.median(gap):.0f} max={gap.max()} hold_entry_to_STclose_mean={hold_st.mean():+.4f} med={np.median(hold_st):+.4f} min={hold_st.min():+.4f}")
    sel=E['dl_ever']
    if sel.any():
        gap=np.array([(dt.date.fromisoformat(out_date[i])-dt.date.fromisoformat(days[e_])).days for e_,i in zip(E['ent'][sel],E['ii'][sel])])
        hold_dl=np.array([Cf[last_tr[i],i]/Cf[e_,i]-1 for e_,i in zip(E['ent'][sel],E['ii'][sel])])
        print(f"  delist_gap_cal_days min={gap.min()} med={np.median(gap):.0f} max={gap.max()} hold_entry_to_lasttrade_mean={hold_dl.mean():+.4f} med={np.median(hold_dl):+.4f} min={hold_dl.min():+.4f}")
    neg=E['gr']<0
    for lab,sel in [("ST_ever",E['st_ever']),("delist",E['dl_ever'])]:
        print(f"  loss_share {lab}: neg_trades={int((neg&sel).sum())}/{int(neg.sum())} gross_loss_sum_share={E['gr'][neg&sel].sum()/E['gr'][neg].sum():.5f} drag_pp_per_trade={E['gr'][sel].sum()/n:+.6f}")
    print(f"  exit_delay>0 share={np.mean(E['dl']>0):.5f} max={E['dl'].max()} delay_STever_share={np.mean(E['dl'][E['st_ever']]>0) if E['st_ever'].any() else float('nan'):.5f}")
    # 逐只 ST/退市
    from collections import Counter
    for lab,sel in [("ST_during_hold",E['st_hold']),("ST_ever",E['st_ever']),("delist",E['dl_ever'])]:
        cnt=Counter(E['ii'][sel].tolist())
        rows=[]
        for i,c in cnt.most_common():
            sd=next_st[0,i]
            rows.append(f"{syms[i]}:trades={c},firstST_in_panel={days[sd] if sd>=0 else 'none'},outDate={out_date[i]},last_trade={days[last_tr[i]] if last_tr[i]>=0 else 'none'},last_close={Cf[last_tr[i],i]:.2f}")
        print(f"  SYMS {lab} unique={len(cnt)} | "+" ; ".join(rows))

# ---- 候选层 + eps分组 (基线候选, 非爆发日可进槽口径) ----
print("\n== CANDIDATE layer (A候选: 信号日mask, 非爆发日, T+1复核可进槽) ==")
cand=[]
for t in range(s0,e0):
    if int(mask[t-1].sum())>20: continue
    idx=np.where(mask[t-1]&traded[t]&~luS[t]&elig[t])[0]
    for i in idx: cand.append((t,int(i)))  # t=入场日, 信号日t-1
ent=np.array([x[0] for x in cand]); ii=np.array([x[1] for x in cand])
st_day=np.array([next_st[min(e_+1,T-1),i] if e_+1<T else -1 for e_,i in zip(ent,ii)])
C_=dict(ent=ent,ii=ii,st_day=st_day,st_ever=st_day>=0,dl_ever=delist[ii],
        eps_ok=EPS_OK[ent-1,ii],eps_neg=EPS_NEG[ent-1,ii],has=HAS[ent-1,ii])
print(f"cand_stockdays={len(ent)} unique={len(set(ii.tolist()))} ST_ever_share={C_['st_ever'].mean():.5f} unique_ST={len(set(ii[C_['st_ever']].tolist()))} delist_share={C_['dl_ever'].mean():.5f} unique_delist={len(set(ii[C_['dl_ever']].tolist()))}")
for h in (60,250):
    obs=ent+h<=T-1; hit=obs&(st_day>=0)&(st_day<=ent+h)
    print(f"  cand horizon{h}d observable_n={int(obs.sum())} ST_within_share={hit.sum()/max(obs.sum(),1):.5f} n={int(hit.sum())}")
for lab,sel in [("epsTTM>=0",C_['eps_ok']),("epsTTM<0",C_['eps_neg']),("eps_missing_or_nan",~(C_['eps_ok']|C_['eps_neg']))]:
    print(f"  CAND eps_group {lab}: n={int(sel.sum())} share={sel.mean():.4f} ST_ever={C_['st_ever'][sel].mean() if sel.any() else float('nan'):.5f} delist={C_['dl_ever'][sel].mean() if sel.any() else float('nan'):.5f} unique={len(set(ii[sel].tolist()))}")
# 交易层 eps 分组 (A臂逐笔, 同一随机路径内的分组对照)
E=enrich(res["A_baseline_nofin"]['trades'])
print("== TRADE eps groups (A臂逐笔分组) ==")
for lab,sel in [("epsTTM>=0",E['eps_ok']),("epsTTM<0",E['eps_neg']),("eps_missing_or_nan",~(E['eps_ok']|E['eps_neg']))]:
    print(f"  {lab}: share={sel.mean():.4f} ST_ever={E['st_ever'][sel].mean() if sel.any() else float('nan'):.5f} ST_hold={E['st_hold'][sel].mean() if sel.any() else float('nan'):.5f} delist={E['dl_ever'][sel].mean() if sel.any() else float('nan'):.5f} {stats(E['gr'][sel])}")
# 合格池参照: elig股日未来ST/退市占比(信号日口径抽样全量)
print("== ELIG reference (窗口内elig股日, 事后ST/退市) ==")
tt,ii2=np.where(elig[s0:e0])
st2=np.array([next_st[min(t+1,T-1),i]>=0 for t,i in zip(tt+s0,ii2)]) if False else None
# 向量化: next_st[t+1,i]>=0
st2=next_st[np.minimum(tt+s0+1,T-1),ii2]>=0
print(f"elig_stockdays={len(tt)} ST_ever_share={st2.mean():.5f} delist_share={delist[ii2].mean():.5f}")
print("formal_pass=0 (ST/退市风险审计;未做五线+奇偶分半,不报过线;冻结版无财报门,B臂为对照不采纳)")
