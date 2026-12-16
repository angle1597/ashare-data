#!/usr/bin/env python3
"""5621 新方向二:池内分流(R1)与62冻结规则组合相关性与50/50合并净值。
R1既有定义(43号预注册/报告,不新扫):S9池(周五定池,前40日涨停>=6且20日收益>=0,主板/PIT非ST/价>=3/入场日不涨停)
+t+1涨停组,t+2开盘买(封板开盘/无开盘/买不满100股跳过),入场后第5日收盘卖(跌停/缺收盘顺延<=60日),
单只1万100股整手,空仓抽1只,成本0.5%主判定。原结果中位0.0037x 0/5已关闭,本项只测与62的分散/合并,不复活R1。
62引擎逐字复用5601_task/run.py前段(冻结规则/8槽/爆发日>20不进槽/信号次日收盘买持10日/顺延),assert复现2.7307。
合并:期初50/50不调仓 eq_mix=0.5*eq62+0.5*eqR1(主口径);周调仓50/50只作诊断。
周收益:逐日eq按ISO周末交易日采样log差;活跃窗=周末日>2021-10-15(R1面板首周五)起,全窗另报。
种子配对:两腿同种子号配对(抽样独立,配对任意,报30对分布+中位种子对)。
五线(@0.5%合并):中位>1.44/两段(净值比口径)均>1/p10>1/随机增量>0.2/重抽p10>1;
随机对照合并=0.5*62+0.5*R1同池无t+1过滤随机对照(43号对照,种子1000+);
重抽=合并周log收益(全窗)有放回重抽500/种子x30=15000终端。
分半:两腿候选与R1对照均按代码末位奇偶过滤(62爆发日判定仍按全池mask,余不变),每半单独五线。
formal_pass=1仅当全样本+两半各5/5,否则0。"""
import datetime as dt, hashlib, math, pathlib, time
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw

t0 = time.time()
W = pathlib.Path.home() / "workspace"
WORK = W / "18w-work"; DATA = WORK / "data"
COSTS = (0.0025, 0.005, 0.01)
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
assert sha(DATA/'cache_full5_v2.npz') == 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(WORK/'bs_aligned_v2.npz') == '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('SHA GATE PASSED v2', flush=True)
d = np.load(DATA/'cache_full5_v2.npz', allow_pickle=False)
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape; assert (T, N) == (1500, 3446)
bs = np.load(WORK/'bs_aligned_v2.npz', allow_pickle=False)
isST = bs['isST'].astype(bool); ISST = bs['isST'].astype(float)
assert list(bs['days']) == days and list(bs['syms']) == syms
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
yrs = np.array([int(x[:4]) for x in days])
s = days.index('2021-01-04'); e = days.index('2026-11-30')
print(f'v2 T={T} N={N} window {days[s]}..{days[e]}', flush=True)

# ================= 62 (verbatim 5540) =================
main = np.array([x[2:5] in ('600','601','603','605','000','001','002','003') for x in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig_base = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
elig_np = main & traded & (nhist >= 120) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, elig):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
def make_mask(elig):
    return elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
mask_base, mask_np = make_mask(elig_base), make_mask(elig_np)
P_coarse = np.cumprod(1+Rc, axis=0)
def cand_lists62(mask, elig, sealed_excl=True):
    out = {}
    for t in range(s, e):
        if int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t]
        if sealed_excl: mm = mm & ~luS[t]
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out
def pool_count(c): return sum(len(v) for v in c.values())
def exit62(t, i):
    for u in range(t+10, e+1):
        if traded[u, i] and not dnS[u, i]: return u
    return e
def run62(seed, cands, cost, force_lt3_10d=False):
    """verbatim 5540 run62; force_lt3_10d=True is diagnostic C only (non-executable)."""
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); trades = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e
                                           or (force_lt3_10d and Cf[ent[j], i] < 3)):
                r = P_coarse[t, i]/P_coarse[ent[j], i]-1; fac = 1 + r - cost
                cap[j] *= fac; trades.append((int(ent[j]), int(i), float(fac), int(t))); hold[j] = -1
        if t < e and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * P_coarse[t, hold[j]] / P_coarse[ent[j], hold[j]]
        eq[t-s] = v.sum()
    return eq, trades

cands_base = cand_lists62(mask_base, elig_base)

# ================= R1 (43号 S9主格A, 既有定义) =================
from datetime import datetime as _dt
print(f'62 pool baseline={pool_count(cands_base)}', flush=True)
fri=[t for t,x in enumerate(days) if _dt.strptime(x,'%Y-%m-%d').weekday()==4]
entries=[t for t in fri if t>=250 and t+20<T]
W=len(entries); ent=np.array(entries)
ret10=Cf[ent+10,:]/Cf[ent,:]-1
lu40=np.zeros((W,N),dtype=np.int32); ret20p=np.full((W,N),np.nan)
for w in range(W):
    f=entries[w]
    thr=np.where(isST[f-40:f,:],0.048,0.095)
    lu40[w]=(R[f-40:f,:]>=thr).sum(axis=0); ret20p[w]=Cf[f]/Cf[f-20]-1
buyable=np.zeros((W,N),dtype=bool)
for w in range(W):
    f=entries[w]
    buyable[w]=np.isfinite(C[f])&np.isfinite(C[f+10])&(C[f]>=3)&(~isST[f])
BASE=buyable&(R[ent,:]<0.095); S9=BASE&(lu40>=6)&np.isfinite(ret20p)&(ret20p>=0)
en1=ent+1; thr1=np.where(isST[en1,:],0.048,0.095)
t1_lu=R[en1,:]>=thr1; t1_fin=np.isfinite(C[en1,:])
def _hit(sel): return int(sel.sum()),int((ret10[sel]>=0.5).sum())
for nm,pool,exp in (('BASE',BASE,(687993,1519)),('S9',S9,(7923,97)),('S9-LU',S9&t1_fin&t1_lu,(717,40))):
    got=_hit(pool); print(f'REPRO {nm} n={got[0]} hit={got[1]} exp={exp}',flush=True); assert got==exp
jdx=np.arange(N); CAPITAL=10000.0
def defer_close(ex,limit=60):
    ex=ex.copy()
    for _ in range(limit):
        bad=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
        if not bad.any(): break
        ex=np.where(bad,np.minimum(ex+1,T-1),ex)
    ok=np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095)
    return ex,ok
def build_r1():
    SIG=S9&t1_fin&t1_lu; by={}; n_sig=n_no=n_ld=n_lu=n_lot=n_void=0
    for w,t in enumerate(entries):
        sig=np.where(SIG[w])[0]; n_sig+=len(sig); en=t+2; by[t]=[]
        if len(sig)==0: continue
        o=O[en]; rel=o/C[t+1]-1
        entry_ok=np.isfinite(o)&(rel>-0.095)&(rel<0.095)
        n_no+=int((~np.isfinite(o[sig])).sum()); n_ld+=int((np.isfinite(o[sig])&(rel[sig]<=-0.095)).sum())
        n_lu+=int((np.isfinite(o[sig])&(rel[sig]>=0.095)).sum())
        ex,ok=defer_close(np.full(N,en+5,dtype=np.int32)); ok&=entry_ok
        n_void+=int((entry_ok[sig]&~ok[sig]).sum())
        for i in sig:
            if not ok[i]: continue
            ep=O[en,i]; sh=int(CAPITAL//(ep*100))*100
            if sh<=0: n_lot+=1; continue
            by[t].append(dict(en=int(en),ex=int(ex[i]),i=int(i),f=float(sh*ep/CAPITAL),
                              r=float(C[ex[i],i]/ep-1),yr=int(yrs[t])))
    nev=sum(len(v) for v in by.values())
    print(f'R1 funnel signals={n_sig} buyable={nev} skip noopen={n_no} limdown={n_ld} limup={n_lu} lot0={n_lot} exitvoid={n_void}',flush=True)
    return by
def build_r1_ctrl():
    cand={}; n=0
    for w,t in enumerate(entries):
        en=t+2; sig=np.where(S9[w])[0]; cand[t]=[]
        if len(sig)==0: continue
        o=O[en]; rel=o/C[t+1]-1
        entry_ok=np.isfinite(o)&(rel>-0.095)&(rel<0.095)
        ex,ok=defer_close(np.full(N,en+5,dtype=np.int32)); ok&=entry_ok
        for i in sig:
            if not ok[i]: continue
            ep=O[en,i]; sh=int(CAPITAL//(ep*100))*100
            if sh<=0: continue
            cand[t].append(dict(en=int(en),ex=int(ex[i]),i=int(i),f=float(sh*ep/CAPITAL),
                                r=float(C[ex[i],i]/ep-1),yr=int(yrs[t])))
        n+=len(cand[t])
    print(f'R1CTRL candidates={n}',flush=True); return cand
def run_r1(by,seed,cost):
    rng=np.random.default_rng(seed); taken=[]; free=entries[0]
    for t in entries:
        if t+2<free or t+2>e: continue
        cands=by.get(t,[])
        if not cands: continue
        tr=dict(cands[int(rng.integers(len(cands)))]); assert tr['ex']>tr['en']
        taken.append(tr); free=tr['ex']+1
    eq=np.ones(e-s+1); cap=1.0; ti=0; cur=None
    for tt in range(s,e+1):
        while ti<len(taken) and taken[ti]['en']==tt: cur=(taken[ti],cap); ti+=1
        if cur is not None:
            z,base=cur
            if tt<=z['ex']:
                ep=O[z['en'],z['i']]
                eq[tt-s]=base*(1-z['f']+z['f']*Cf[tt,z['i']]/ep)
                if tt==z['ex']:
                    cap=base*(1+z['f']*(z['r']-cost)); eq[tt-s]=cap; cur=None
            else: cur=None; eq[tt-s]=cap
        else: eq[tt-s]=cap
    return eq,taken
r1_by=build_r1(); r1_ctrl=build_r1_ctrl()
assert sum(len(v) for v in r1_by.values())==647

# ================= 合并/相关/五线 =================
# ISO周末采样
wk_end=[]
for t in range(s,e+1):
    y,w,_=dt.date.fromisoformat(days[t]).isocalendar()
    if t==e or dt.date.fromisoformat(days[t+1]).isocalendar()[:2]!=(y,w): wk_end.append(t)
wk_end=np.array(wk_end); wk_dates=[days[t] for t in wk_end]
active=np.array([d>'2021-10-15' for d in wk_dates[1:]])  # 周收益(末日>面板首周五)
print(f'WEEKS total_returns={len(wk_end)-1} active={int(active.sum())} first_active_end={[d for d,a in zip(wk_dates[1:],active) if a][0]} last={wk_dates[-1]}',flush=True)
def wk_log(eq): return np.diff(np.log(np.maximum(eq[wk_end-s],1e-12)))
def dd(eq): return float(np.min(eq/np.maximum.accumulate(eq)-1))
def stats(terms): return float(np.median(terms)),float(np.percentile(terms,10)),float(np.percentile(terms,90))
def spearman(a,b):
    ra=np.argsort(np.argsort(a)); rb=np.argsort(np.argsort(b)); return float(np.corrcoef(ra,rb)[0,1])
year_end={y:max(t for t in range(s,e+1) if yrs[t]==y) for y in range(2021,2027)}
def evaluate(label,c62,by,ctrl,cost=0.005,full=False):
    eq62=[];eqr1=[];eqmix=[];eqctrl=[];n62=[];nr1=[]
    for sd in range(30):
        a,tr62=run62(sd,c62,cost); b,trr1=run_r1(by,sd,cost); c,_=run_r1(ctrl,1000+sd,cost)
        eq62.append(a);eqr1.append(b);eqmix.append(0.5*a+0.5*b);eqctrl.append(0.5*a+0.5*c)
        n62.append(len(tr62));nr1.append(len(trr1))
    eq62,eqr1,eqmix,eqctrl=map(np.array,(eq62,eqr1,eqmix,eqctrl))
    out={}
    for nm,eqs in (('62',eq62),('R1',eqr1),('MIX',eqmix),('MIXCTRL',eqctrl)):
        m,p10,p90=stats(eqs[:,-1]); dds=[dd(x) for x in eqs]
        seg1=eqs[:,year_end[2023]-s]; seg2=eqs[:,-1]/seg1
        out[nm]=dict(med=m,p10=p10,p90=p90,dd_med=float(np.median(dds)),
                     dd_p10=float(np.percentile(dds,10)),dd_p90=float(np.percentile(dds,90)),
                     seg1=float(np.median(seg1)),seg2=float(np.median(seg2)))
        print(f'{label} {nm} term_med={m:.4f} p10={p10:.4f} p90={p90:.4f} dd_med={out[nm]["dd_med"]:.4f} '
              f'dd_p10/p90={out[nm]["dd_p10"]:.4f}/{out[nm]["dd_p90"]:.4f} seg21-23={out[nm]["seg1"]:.4f} seg24-26={out[nm]["seg2"]:.4f}',flush=True)
    print(f'{label} trades_med 62={np.median(n62):.0f} R1={np.median(nr1):.0f}',flush=True)
    # 周相关(活跃窗+全窗)
    cors=[];cors_full=[];sps=[];cors_dn=[];r1_worst=[];vol62=[];volr1=[];volmix=[]
    for sd in range(30):
        a,b,m=wk_log(eq62[sd]),wk_log(eqr1[sd]),wk_log(eqmix[sd])
        cors.append(np.corrcoef(a[active],b[active])[0,1]); cors_full.append(np.corrcoef(a,b)[0,1])
        sps.append(spearman(a[active],b[active]))
        dn=a[active]<0; cors_dn.append(np.corrcoef(a[active][dn],b[active][dn])[0,1])
        thr=np.percentile(a[active],10); r1_worst.append(float(np.mean(b[active][a[active]<=thr])))
        vol62.append(a[active].std(ddof=1));volr1.append(b[active].std(ddof=1));volmix.append(m[active].std(ddof=1))
    for nm,v in (('corr_active',cors),('corr_full',cors_full),('spearman_active',sps),('corr_down62',cors_dn)):
        v=np.array(v); print(f'{label} {nm} med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}',flush=True)
    print(f'{label} R1_wklogmean_in_62worst_decile med={np.median(r1_worst):.4f} '
          f'wkvol_med 62={np.median(vol62):.4f} R1={np.median(volr1):.4f} MIX={np.median(volmix):.4f}',flush=True)
    # 中位种子对(按MIX终值中位种子)
    ms=int(np.argsort(eqmix[:,-1])[15])
    a,b=wk_log(eq62[ms]),wk_log(eqr1[ms])
    print(f'{label} median_seed={ms} corr_active={np.corrcoef(a[active],b[active])[0,1]:.4f} '
          f'corr_full={np.corrcoef(a,b)[0,1]:.4f} spearman={spearman(a[active],b[active]):.4f}',flush=True)
    # 周调仓50/50诊断(活跃窗周简单收益)
    reb=[]
    for sd in range(30):
        ra=np.exp(wk_log(eq62[sd])[active])-1; rb=np.exp(wk_log(eqr1[sd])[active])-1
        reb.append(float(np.prod(1+0.5*ra+0.5*rb)))
    print(f'{label} weekly_rebal50_active_term med={np.median(reb):.4f} p10={np.percentile(reb,10):.4f} p90={np.percentile(reb,90):.4f} '
          f'(vs no-rebal MIX full term above; reb starts 2021-10 panel)',flush=True)
    # 周t(MIX,中位种子,活跃窗)
    x=wk_log(eqmix[ms])[active]; wt=float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))
    print(f'{label} MIX weekly_t_active median_seed={ms} weeks={len(x)} t={wt:.3f}',flush=True)
    # bootstrap: MIX全窗周log重抽
    rng=np.random.default_rng(20261211); terms=[]
    for sd in range(30):
        x=wk_log(eqmix[sd]); idx=rng.integers(0,len(x),size=(500,len(x)))
        terms.extend(np.exp(x[idx].sum(axis=1)).tolist())
    boot_p10=float(np.percentile(terms,10))
    inc=out['MIX']['med']-out['MIXCTRL']['med']
    lines=dict(med_gt_144=bool(out['MIX']['med']>1.44),segs_gt_1=bool(out['MIX']['seg1']>1 and out['MIX']['seg2']>1),
               p10_gt_1=bool(out['MIX']['p10']>1),rand_inc_gt_02=bool(inc>0.2),boot_p10_gt_1=bool(boot_p10>1))
    print(f'{label} MIX rand_inc={inc:.4f} boot_p10={boot_p10:.4f} lines={lines} pass={sum(lines.values())}/5',flush=True)
    if full:
        for y in range(2021,2027):
            print(f'YEAR {y} end={days[year_end[y]]} 62_med={np.median(eq62[:,year_end[y]-s]):.4f} '
                  f'R1_med={np.median(eqr1[:,year_end[y]-s]):.4f} MIX_med={np.median(eqmix[:,year_end[y]-s]):.4f}',flush=True)
    return dict(out=out,lines=lines,pass_count=int(sum(lines.values())),inc=inc,boot_p10=boot_p10,
                corr_active_med=float(np.median(cors)))
res=evaluate('FULL',cands_base,r1_by,r1_ctrl,full=True)
assert abs(res['out']['62']['med']-2.7307)<5e-5, res['out']['62']['med']
assert round(res['out']['R1']['med'],4)==0.0037, res['out']['R1']['med']
print('ASSERT reproduce 62=2.7307 R1=0.0037 OK',flush=True)
# 三档成本(全样本终值/DD)
for cost in COSTS:
    if cost==0.005: continue
    evaluate(f'COST{cost:.4f}',cands_base,r1_by,r1_ctrl,cost=cost)
# 分半
def parity_c62(par): return {t:np.array([i for i in v if int(syms[i][-1])%2==par]) for t,v in cands_base.items()
                             if any(int(syms[i][-1])%2==par for i in v)}
def parity_by(by,par): return {t:[tr for tr in v if int(syms[tr['i']][-1])%2==par] for t,v in by.items()}
halves={}
for nm,par in (('ODD',1),('EVEN',0)):
    halves[nm]=evaluate(nm,parity_c62(par),parity_by(r1_by,par),parity_by(r1_ctrl,par))
formal=int(res['pass_count']==5 and halves['ODD']['pass_count']==5 and halves['EVEN']['pass_count']==5)
print(f'ELAPSED_SEC {time.time()-t0:.1f}',flush=True)
print(f'formal_pass={formal}')
print('DONE 5621')
