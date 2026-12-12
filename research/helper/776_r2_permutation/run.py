#!/usr/bin/env python3
"""776 公告窄口R2 事件前后窗口随机对照置换检验1000次.只描述/复核,不立新规则,纸面不下单.
R2定义(HELPER_TODO第4/7/8/103项):控股权变更(ctrl_change)与业绩预增/扭亏(earn_up)两格;
 公告表=04-ann classified(六类45598行,signal_date=公告后首个可买交易日,盘后公告次日);
 入场=signal_date开盘买,持5日(en+5收盘卖,停牌/跌停收盘顺延至可卖日,T+1可执行);
 剔除:前收<3或缺失、入场日PIT isST、开盘缺失、开盘涨跌幅>=9.5%(一字买不进)/<=-9.5%、
 1万整手lot0(同46_ann_narrow口径).同(code,signal_date)去重.
窗口:后窗post=C[exit]/O[en]-1(可交易,主检验);前窗pre=C[en-1]/C[en-6]-1(事件前5日,安慰剂/泄漏检查,不可交易).
置换(每格x每窗x每臂1000次,种子20261212,统计量=事件均值):
 A同日随机股:每事件在同入场日合格池(同上剔除口径,含整手)中均匀抽1只(排除事件股本身);
 B同股随机日期:每事件在同股、同日历年、合格、且与事件日距>10个交易日的入场日中均匀抽1日(无候选事件剔除并计数).
p_le=置换均值<=观测均值占比(+1平滑:(k+1)/1001),p_ge同理,双侧p=2*min(p_le,p_ge)封顶1;
 效应量=观测-置换均值(pp),z=(观测-置换均值)/置换sd.成本只平移观测与置换同额,不改p,净均值另报三档.
试次:2格x2窗x2臂=8个置换检验,无参数搜索;多重比较未校正,Bonferroni参考线0.05/8=0.00625.
面板 cache_full5_v2+bs_aligned_v2;环境变量 W4_DATA_DIR 覆盖面板目录,ANN_DIR 覆盖公告目录.
"""
import os, glob, warnings, datetime as dt
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
BASE=os.environ.get('W4_DATA_DIR',os.path.expanduser('~/workspace/18w-work'))
ANN=os.environ.get('ANN_DIR',os.path.expanduser('~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann'))
NPERM=1000; SEED=20261212; CAP=10000.0
d=np.load(f'{BASE}/data/cache_full5_v2.npz',allow_pickle=True)
O,C=d['O'].astype(float),d['C'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
bs=np.load(f'{BASE}/bs_aligned_v2.npz',allow_pickle=True); ISST=bs['isST'].astype(bool)
assert list(bs['days'])==days and list(bs['syms'])==syms
T,N=C.shape; yrs=np.array([int(x[:4]) for x in days]); didx={x:i for i,x in enumerate(days)}
code_idx={}
for i,s in enumerate(syms): code_idx.setdefault(s[-6:],i)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
print(f'PANEL776 {T}x{N} {days[0]}..{days[-1]} ann_dir={ANN}')

# ---- 合格掩膜与后/前窗收益矩阵(全股日,置换抽样池) ----
# elig[en,i]: en>=6(前窗需en-6)且en+5<T,前收>=3,非ST,开盘有效,|开盘涨幅|<9.5%,整手>=100股
elig=np.zeros((T,N),bool); post=np.full((T,N),np.nan); pre=np.full((T,N),np.nan)
prev=np.vstack([np.full((1,N),np.nan),C[:-1]])
rel=np.where(np.isfinite(prev)&(prev>0),O/np.where(prev>0,prev,np.nan)-1,np.nan)
base=np.isfinite(prev)&(prev>=3)&(~ISST)&np.isfinite(O)&(O>0)&(rel>-0.095)&(rel<0.095)&(O*100<=CAP)
base[:6]=False; base[T-5:]=False
# exit顺延:ex=en+5起,停牌或跌停收盘(R<=-9.5%)顺延,上限60日
for en in range(6,T-5):
    idx=np.where(base[en])[0]
    if len(idx)==0: continue
    ex=np.full(len(idx),en+5)
    for _ in range(60):
        exc=np.minimum(ex,T-1)
        bad=(ex<T)&(~np.isfinite(C[exc,idx])|(R[exc,idx]<=-0.095))
        if not bad.any(): break
        ex=np.where(bad,ex+1,ex)
    ok=(ex<T)&np.isfinite(C[np.minimum(ex,T-1),idx])
    ii=idx[ok]; elig[en,ii]=True
    post[en,ii]=C[ex[ok],ii]/O[en,ii]-1
    a,b=C[en-1,ii],C[en-6,ii]
    pre[en,ii]=np.where(np.isfinite(a)&np.isfinite(b)&(b>0),a/np.where(b>0,b,np.nan)-1,np.nan)
print(f'ELIG pool_stockdays={int(elig.sum())} pre_finite={int(np.isfinite(pre[elig]).sum())}')

# ---- 公告事件 ----
files=sorted(glob.glob(f'{ANN}/classified/ann_classified_20??.csv'))
assert files, 'ann csv not found'
cls=pd.concat([pd.read_csv(f,dtype={'code':str},usecols=['code','signal_date','category']) for f in files],ignore_index=True)
print(f'ANN rows={len(cls)} cats={cls.category.value_counts().to_dict()} files={len(files)}')

def weekly_t(en_arr,vals):
    wk={}
    for en,v in zip(en_arr,vals):
        y,w,_=dt.date.fromisoformat(days[en]).isocalendar(); wk.setdefault((y,w),[]).append(v)
    m=np.array([np.mean(v) for v in wk.values()])
    t=float(m.mean()/(m.std(ddof=1)/np.sqrt(len(m)))) if len(m)>1 and m.std(ddof=1)>0 else float('nan')
    return len(m),float(m.mean()),t

def perm_stats(obs,perm_means):
    pm=float(np.mean(perm_means)); psd=float(np.std(perm_means,ddof=1))
    kle=int(np.sum(perm_means<=obs)); kge=int(np.sum(perm_means>=obs))
    p_le=(kle+1)/(len(perm_means)+1); p_ge=(kge+1)/(len(perm_means)+1)
    return dict(perm_mean=pm,perm_sd=psd,perm_p5=float(np.percentile(perm_means,5)),
                perm_p95=float(np.percentile(perm_means,95)),effect=obs-pm,
                z=(obs-pm)/psd if psd>0 else float('nan'),p_le=p_le,p_ge=p_ge,
                p_two=min(1.0,2*min(p_le,p_ge)))

rng=np.random.default_rng(SEED)
# 同日合格池索引(按日)
pool_by_day=[np.where(elig[en])[0] for en in range(T)]
# 同股合格日索引(按股,含年份)
pool_by_stock=[np.where(elig[:,i])[0] for i in range(N)]

for cat in ('ctrl_change','earn_up'):
    sub=cls[cls.category==cat].dropna(subset=['signal_date']).copy()
    raw=len(sub); sub['code6']=sub.code.str.zfill(6)
    sub=sub.drop_duplicates(['code6','signal_date'],keep='first')
    ev=[]; skips={}
    for _,row in sub.iterrows():
        sd=str(row.signal_date)[:10]
        if sd not in didx: skips['signal_not_in_calendar']=skips.get('signal_not_in_calendar',0)+1; continue
        if row.code6 not in code_idx: skips['code_not_in_universe']=skips.get('code_not_in_universe',0)+1; continue
        en,i=didx[sd],code_idx[row.code6]
        if not elig[en,i]:
            # 细分原因(近似46漏斗)
            if en<6 or en+5>=T: why='window'
            elif not np.isfinite(prev[en,i]) or prev[en,i]<3: why='price_lt3_or_missing'
            elif ISST[en,i]: why='st'
            elif not np.isfinite(O[en,i]) or O[en,i]<=0: why='no_open'
            elif rel[en,i]>=0.095: why='limup_open'
            elif rel[en,i]<=-0.095: why='limdown_open'
            elif O[en,i]*100>CAP: why='lot0'
            else: why='exit_void'
            skips[why]=skips.get(why,0)+1; continue
        ev.append((en,i))
    en_arr=np.array([e[0] for e in ev]); i_arr=np.array([e[1] for e in ev])
    print(f'\n== {cat} raw={raw} dedup={len(sub)} buyable={len(ev)} signal_days={len(set(en_arr.tolist()))} skips={skips}')
    for wname,mat in (('post5',post),('pre5',pre)):
        vals=mat[en_arr,i_arr]; ok=np.isfinite(vals)
        en_o,i_o,v_o=en_arr[ok],i_arr[ok],vals[ok]
        obs=float(np.mean(v_o)); med=float(np.median(v_o)); hit=float(np.mean(v_o>0))
        nw,wm,wt=weekly_t(en_o,v_o-0.005) if wname=='post5' else weekly_t(en_o,v_o)
        seg={s:float(np.mean(v_o[(yrs[en_o]<=2023) if s=='21-23' else (yrs[en_o]>=2024)])) for s in ('21-23','24-26')}
        segn={s:int(np.sum((yrs[en_o]<=2023) if s=='21-23' else (yrs[en_o]>=2024))) for s in ('21-23','24-26')}
        print(f'{cat} {wname} n={len(v_o)} gross_mean={obs:.4f} median={med:.4f} hit={hit:.4f} '
              f'net_mean_025/05/10={obs-0.0025:.4f}/{obs-0.005:.4f}/{obs-0.01:.4f} '
              f'seg21-23={seg["21-23"]:.4f}(n={segn["21-23"]}) seg24-26={seg["24-26"]:.4f}(n={segn["24-26"]}) '
              f'weeks={nw} weekly_mean({"net05" if wname=="post5" else "gross"})={wm:.4f} weekly_t={wt:.2f}')
        # A 同日随机股
        # 按日分组:每复制每事件抽1只(排除自身:抽中自身则取池中下一只,池>=2恒成立)
        permA=np.empty(NPERM)
        groups={}
        for k,en in enumerate(en_o): groups.setdefault(int(en),[]).append(k)
        drawsA=np.empty((NPERM,len(v_o)))
        for en,ks in groups.items():
            pool=pool_by_day[en]; pv=mat[en,pool]
            finite=np.isfinite(pv); pool,pv=pool[finite],pv[finite]
            pos={int(s):j for j,s in enumerate(pool)}
            sel=rng.integers(0,len(pool),size=(NPERM,len(ks)))
            for jj,k in enumerate(ks):
                self_pos=pos.get(int(i_o[k]),-1)
                m=sel[:,jj]==self_pos
                sel[m,jj]=(sel[m,jj]+1)%len(pool)
            drawsA[:,ks]=pv[sel]
        permA=drawsA.mean(axis=1)
        sA=perm_stats(obs,permA)
        print(f'{cat} {wname} A_same_day_random_stock perm_mean={sA["perm_mean"]:.4f} perm_sd={sA["perm_sd"]:.4f} '
              f'perm_p5={sA["perm_p5"]:.4f} perm_p95={sA["perm_p95"]:.4f} effect={sA["effect"]:.4f} z={sA["z"]:.2f} '
              f'p_le={sA["p_le"]:.4f} p_ge={sA["p_ge"]:.4f} p_two={sA["p_two"]:.4f}')
        # B 同股随机日期(同年,距>10日)
        cand=[]
        for en,i in zip(en_o,i_o):
            days_i=pool_by_stock[i]
            c=days_i[(yrs[days_i]==yrs[en])&(np.abs(days_i-en)>10)]
            c=c[np.isfinite(mat[c,i])]
            cand.append(c)
        keep=np.array([len(c)>0 for c in cand])
        print(f'{cat} {wname} B_candidates: kept={int(keep.sum())}/{len(v_o)} dropped_no_candidate={int((~keep).sum())} '
              f'cand_median={float(np.median([len(c) for c in cand])):.0f}')
        en_b,i_b,v_b=en_o[keep],i_o[keep],v_o[keep]; cand_b=[c for c,k in zip(cand,keep) if k]
        obs_b=float(np.mean(v_b))
        drawsB=np.empty((NPERM,len(v_b)))
        for k,(i,c) in enumerate(zip(i_b,cand_b)):
            sel=rng.integers(0,len(c),size=NPERM)
            drawsB[:,k]=mat[c[sel],i]
        permB=drawsB.mean(axis=1)
        sB=perm_stats(obs_b,permB)
        print(f'{cat} {wname} B_same_stock_random_date obs_kept={obs_b:.4f} perm_mean={sB["perm_mean"]:.4f} perm_sd={sB["perm_sd"]:.4f} '
              f'perm_p5={sB["perm_p5"]:.4f} perm_p95={sB["perm_p95"]:.4f} effect={sB["effect"]:.4f} z={sB["z"]:.2f} '
              f'p_le={sB["p_le"]:.4f} p_ge={sB["p_ge"]:.4f} p_two={sB["p_two"]:.4f}')
print('\nDONE 776 perm=1000 seed=20261212 tests=8 bonferroni_ref=0.00625')
