#!/usr/bin/env python3
"""5205 62池最近12个月(2025-12..2026-11)单独表: 冻结3071/5017爆发日版(5193/5194/5197同引擎)
主板/含退市/PIT isST/上市>=120日/价>=3/近60日无|单日|>25%; 候选=20日涨幅分位>0.6+20日均额分位<=0.2
+相对60日高回撤分位<=0.2; T信号/T+1收盘买/8槽等权/持10日收盘卖/封跌停停牌顺延/信号日候选>20不进槽; 30种子0-29.
两口径: (A)连续NAV切片(2021起全程跑, 窗口前一交易日归一, 含跨窗持仓); (B)2025-12-01空仓重启.
伪OOS: 爆发日规则系全样本(至2026-11)启发后冻结, 本窗在启发样本内, 非真样本外; 真OOS只有纸面跟踪0/30.
依赖 ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz (DATA18W可覆盖根目录).
"""
import os, datetime as dt, warnings
warnings.filterwarnings("ignore")
import numpy as np
W=os.environ.get("DATA18W", os.path.expanduser("~/workspace/18w-work"))
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]}")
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
def eqw(cond):
    m=cond&traded&~bad&(np.arange(T)[:,None]>0)
    return np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
mret=eqw(main); eret=eqw(elig)
COSTS=[0.0,0.0025,0.005,0.01]; CLAB=["0%","0.25%","0.5%","1%"]
def run(start,end,nsim=30):
    s=days.index(next(x for x in days if x>=start)); e=max(i for i,x in enumerate(days) if x<=end)
    cands=[None]*T; burst=0
    for t in range(s,e):
        if int(mask[t-1].sum())>20: burst+=1; continue
        idx=np.where(mask[t-1]&traded[t]&~luS[t]&elig[t])[0]
        if len(idx): cands[t]=idx
    nc=len(COSTS); curves=[]; ntr=np.zeros(nsim); exits=[]
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((8,nc),1/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8
        eq=np.zeros((e-s+1,nc)); ntl=0; ex=[]
        for t in range(s,e+1):
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==e):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-np.array(COSTS)); hold[j]=-1; ntl+=1; ex.append((t,r))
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
        curves.append(eq); ntr[k]=ntl; exits.append(ex)
    return dict(curves=np.array(curves),ntr=ntr,burst=burst,s=s,e=e,exits=exits)
def mdd_of(curve):  # curve 1d
    pk=np.maximum.accumulate(curve); dd=curve/pk-1; i=int(np.argmin(dd))
    j=int(np.argmax(curve[:i+1])) if i>0 else 0
    return dd[i],j,i
# ---- 全程跑 + 锚点 ----
full=run("2021-01-04","2026-11-30")
fin=full['curves'][:,-1,2]; base_med=float(np.median(fin))
print(f"[FULL] burst={full['burst']} trades_med={np.median(full['ntr']):.0f} "
      f"REPLICA 0.5% med={base_med:.4f} target3071/5017=2.7307 diff={base_med-2.7307:+.6f}")
assert abs(base_med-2.7307)<5e-4
# ---- 窗口定位 ----
ws=days.index(next(x for x in days if x>="2025-12-01")); we=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"window {days[ws]}..{days[we]} trading_days={we-ws+1} base_day(归一)={days[ws-1]}")
months=sorted(set(x[:7] for x in days[ws:we+1])); assert len(months)==12, months
# 漏斗(信号日=窗口内交易日的前一日口径与引擎一致: 以窗口日t的信号日t-1计)
cand_n=np.array([int(mask[t-1].sum()) for t in range(ws,we+1)])
print(f"funnel signal_cands med={np.median(cand_n):.1f} mean={cand_n.mean():.2f} zero={int((cand_n==0).sum())} "
      f"burst(>20)={int((cand_n>20).sum())}/{len(cand_n)} max={cand_n.max()}")
# ---- A 连续NAV切片 ----
s0=full['s']; seg=full['curves'][:,ws-1-s0:we-s0+1,:]  # 含归一基日
norm=seg/seg[:,[0],:]
print("[A continuous-slice] 12m terminal per-seed ratio:")
for ci,lab in enumerate(CLAB):
    f=norm[:,-1,ci]; mdds=np.array([mdd_of(norm[k,:,ci])[0] for k in range(30)])
    print(f"  cost{lab} med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
          f"mdd_med={np.median(mdds):.4f} mdd_p10={np.percentile(mdds,10):.4f}")
med_curve=np.median(norm[:,:,2],axis=0)  # 0.5%中位曲线(基日=1)
dd,pi,ti=mdd_of(med_curve)
print(f"[A] median-curve(0.5%) terminal={med_curve[-1]:.4f} maxDD={dd:.4f} peak={days[ws-1+pi]} trough={days[ws-1+ti]}")
# ---- B 空仓重启 ----
rst=run("2025-12-01","2026-11-30")
print(f"[B restart] burst={rst['burst']} trades_med={np.median(rst['ntr']):.0f} trades_p10={np.percentile(rst['ntr'],10):.0f} p90={np.percentile(rst['ntr'],90):.0f}")
for ci,lab in enumerate(CLAB):
    f=rst['curves'][:,-1,ci]; mdds=np.array([mdd_of(rst['curves'][k,:,ci])[0] for k in range(30)])
    print(f"  cost{lab} med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
          f"mdd_med={np.median(mdds):.4f} mdd_p10={np.percentile(mdds,10):.4f}")
rst_med=np.median(rst['curves'][:,:,2],axis=0)
dd2,pi2,ti2=mdd_of(rst_med)
print(f"[B] median-curve(0.5%) terminal={rst_med[-1]:.4f} maxDD={dd2:.4f} peak={days[rst['s']+pi2]} trough={days[rst['s']+ti2]}")
# 单笔(重启口径, 窗口内平仓)
allr=np.array([r for ex in rst['exits'] for _,r in ex])
print(f"[B] exits_total_30seeds={len(allr)} gross_mean={allr.mean():+.4f} gross_med={np.median(allr):+.4f} "
      f"net_win_rate(>0.5%)={(allr>0.005).mean():.4f}")
# ---- 逐月表 (A口径中位曲线 + 对照) ----
print("month | days | stratA_medcurve% | cumA | stratA_seedratio_med | mainEQW% | eligEQW% | excess_vs_main_pp | cand_med | burst_days")
prev_i=0; cum=1.0; mrets=[]; rows=[]
for mo in months:
    idx=[i for i in range(ws,we+1) if days[i][:7]==mo]
    a,b=idx[0],idx[-1]
    # 中位曲线月收益: 月末/上月末(首月以基日计)
    r_m=med_curve[b-(ws-1)]/med_curve[prev_i]-1; prev_i=b-(ws-1); cum*=1+r_m; mrets.append(r_m)
    seed_ratio=np.median(norm[:,b-(ws-1),2]/norm[:,a-1-(ws-1),2])
    mr=np.prod(1+mret[a:b+1])-1; er=np.prod(1+eret[a:b+1])-1
    cn=np.array([int(mask[t-1].sum()) for t in idx])
    rows.append((mo,len(idx),r_m,cum,seed_ratio,mr,er))
    print(f"{mo} | {len(idx)} | {r_m*100:+.2f} | {cum:.4f} | {seed_ratio:.4f} | {mr*100:+.2f} | {er*100:+.2f} | "
          f"{(r_m-mr)*100:+.2f} | {np.median(cn):.1f} | {int((cn>20).sum())}")
mrets=np.array(mrets); wi=int(np.argmin(mrets)); bi=int(np.argmax(mrets))
print(f"worst_month={months[wi]} {mrets[wi]*100:+.2f}% best_month={months[bi]} {mrets[bi]*100:+.2f}% "
      f"neg_months={int((mrets<0).sum())}/12 month_mean={mrets.mean()*100:+.2f}% month_sd={mrets.std(ddof=1)*100:.2f}% "
      f"month_t={mrets.mean()/(mrets.std(ddof=1)/np.sqrt(12)):+.4f}")
main12=np.prod(1+mret[ws:we+1])-1; elig12=np.prod(1+eret[ws:we+1])-1
print(f"controls_12m mainEQW={1+main12:.4f} eligEQW={1+elig12:.4f} stratA_medcurve={med_curve[-1]:.4f} "
      f"excess_vs_main={med_curve[-1]-(1+main12):+.4f} excess_vs_elig={med_curve[-1]-(1+elig12):+.4f}")
# 与5193逐月对账(5193选中burst版月份的中位月收益, 引自其report)
ref5193={"2025-12":0.0200,"2026-01":0.0883,"2026-02":0.0369,"2026-03":-0.0910,"2026-04":-0.0082,
         "2026-05":-0.0284,"2026-06":-0.0960,"2026-07":0.0358,"2026-08":0.0507,"2026-09":0.0175,
         "2026-10":-0.0571,"2026-11":0.0071}
diffs=[abs(r-ref5193[mo]) for mo,r in zip(months,mrets)]
print(f"crosscheck_5193 monthly max_abs_diff={max(diffs)*100:.2f}pp (5193组合2023-01起跑且2023年选过基线版,持仓路径与RNG消耗与本项2021起跑分叉,逐月不逐字复现;方向大体同向,不可混读)")
# 周t (A中位曲线 vs 主板等权)
lr=np.diff(np.log(med_curve)); br=mret[ws:we+1]; wk={}
for i,x in enumerate(days[ws:we+1]):
    key=dt.date.fromisoformat(x).isocalendar()[:2]; wk.setdefault(key,[0.0,0.0])
    wk[key][0]+=lr[i]; wk[key][1]+=br[i]
a=np.array([wk[k][0] for k in sorted(wk)]); b=np.array([wk[k][1] for k in sorted(wk)]); ex=a-b
print(f"WEEKLY A-median vs mainEQW n={len(ex)} excess_mean={ex.mean():.6f} "
      f"t={ex.mean()/(ex.std(ddof=1)/np.sqrt(len(ex))):+.4f}")
print("formal_pass=0 (最近12月单独表审计;伪OOS非真样本外;未做五线+奇偶分半判定,不报过线;纸面HOLD 0/30不变)")
