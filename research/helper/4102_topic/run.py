#!/usr/bin/env python3
"""4102 最近财报不亏口径泄露检查: 公告日对齐 vs 报告期对齐. paper only.
冻结引擎=4049逐字 (3071变体: 8槽+T+1收盘买+Hd=10+30种子+爆发日>20不进槽);
先复现基线全期0.5%终值中位2.7307, 再复现4049净利润门4158候选/2.6516.
本地财报=18w-work/data/fin_bs.parquet (BaoStock query_profit_data):
code/pubDate/statDate/.../netProfit/... 无扣非字段(4049已核, 本项复核).
两版净利润不亏门 (只过滤入场候选, 信号层/elig/爆发日冻结):
 PUB (正确PIT): 信号日t-1时 pubDate<=t-1 的最新报告 netProfit>=0.
 STAT(泄露版) : 信号日t-1时 statDate<=t-1 的最新报告 netProfit>=0
                (报告期已结束即用, 不管是否已公告).
同对齐日多行取另一日期最新一行; 无已知值剔除. 泄露分解在基线候选股日上:
 leak_in =STAT过/PUB不过(未公告盈利提前放行), leak_out=PUB过/STAT不过
 (未公告亏损提前剔除), 并核STAT所用报告pubDate是否>信号日及提前天数.
窗FULL成本三档/两段/逐年/奇偶两半0.5%; 周t同4049; 对照elig等权.
试验计数=1个泄露对照(两版同门不同对齐), 不挑优. formal_pass=0.
"""
import sys, os, time, pathlib, datetime
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np, pandas as pd
from collections import defaultdict
t0=time.time()
W=pathlib.Path.home()/"workspace"
d=np.load(W/"18w-work/data/cache_full5_v2.npz",allow_pickle=True)
bs=np.load(W/"18w-work/bs_aligned_v2.npz",allow_pickle=True)
print(f"DATA_KEYS cache={list(d.files)} bs={list(bs.files)} fin_field_in_engine=absent")
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float).copy()
T,N=C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 冷门引擎信号层 (4005/3071 verbatim) ----------
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P_coarse = np.cumprod(1+Rc, axis=0)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f} cand_total={int(cn.sum())} cand_max={int(cn.max())}")
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
print(f"BURST_DAYS n={len(burst_sig)}/{len(sig)} share={len(burst_sig)/len(sig):.4f}")

# ---------- 组合引擎 (4005 verbatim, Hd=10) ----------
def cand_lists(s_, e_, keep=None):
    out = {}
    for t in range(s_, e_):
        if int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t] & ~luS[t]
        if keep is not None: mm = mm & keep
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Pmat, Hd=10):
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    cap_ent = np.zeros(K)
    eq = np.zeros(e_-s_+1); trades = []
    for t in range(s_, e_+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                r = Pmat[t, i]/Pmat[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
                trades.append((ent[j], t, int(i), r, r-cost, cap_ent[j]))
        if t < e_ and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; cap_ent[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Pmat[t, hold[j]]/Pmat[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    return eq, trades

def stats(seeds, cost, s_, e_, cands, Pmat):
    terms, dds, ntr, all_tr = [], [], [], []
    for sd in seeds:
        eq, tr = run(sd, cost, s_, e_, cands, Pmat)
        terms.append(eq[-1]); ntr.append(len(tr)); all_tr += tr
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms = np.array(terms)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd=float(np.median(dds)),
                ntr=float(np.median(ntr)), trades=all_tr)


seeds=list(range(30))
def win(a,b):
    return (days.index(next(x for x in days if x>=a)), max(i for i,x in enumerate(days) if x<=b))
def weekly_t(trades):
    g=defaultdict(list)
    for ent,_x,_i,_r,rn,_c in trades:
        dt=datetime.date.fromisoformat(days[ent]); g[dt.isocalendar()[:2]].append(rn)
    wm=np.array([np.mean(v) for v in g.values()])
    return len(wm), float(wm.mean()), float(wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm)))) if len(wm)>1 else float('nan')
def ew_control(ss,ee):
    eq=[1.0]
    for t in range(ss+1,ee+1):
        m=elig[t-1]&traded[t]
        eq.append(eq[-1]*(1+(float(Rc[t,m].mean()) if m.sum() else 0.0)))
    eq=np.array(eq); return float(eq[-1]), float(np.min(eq/np.maximum.accumulate(eq)-1))


# ---------- 财报字段与披露日核查 ----------
fin=pd.read_parquet(W/"18w-work/data/fin_bs.parquet")
print(f"FIN shape={fin.shape} cols={list(fin.columns)}")
print("FIN deducted_nonrecurring_field=absent (no 扣非 column) -> 扣非口径不可构造 (同4049)")
fin['pub']=pd.to_datetime(fin.pubDate,errors='coerce'); fin['stat']=pd.to_datetime(fin.statDate,errors='coerce')
fin['netProfit']=pd.to_numeric(fin.netProfit,errors='coerce')
print(f"FIN_DATE pub_nan={int(fin.pub.isna().sum())} stat_nan={int(fin.stat.isna().sum())} pub_range={fin.pub.min().date()}..{fin.pub.max().date()} stat_range={fin.stat.min().date()}..{fin.stat.max().date()}")
lag=(fin.pub-fin.stat).dt.days
print(f"FIN_LAG pub_minus_stat_days n={int(lag.notna().sum())} min={int(lag.min())} p10={lag.quantile(.1):.1f} median={lag.median():.1f} p90={lag.quantile(.9):.1f} max={int(lag.max())} le0={int((lag<=0).sum())}")
for m in (3,6,9,12):
    g=lag[fin.stat.dt.month==m]
    print(f"FIN_LAG_STAT_MONTH {m} n={len(g)} median={g.median():.1f} p10={g.quantile(.1):.1f} p90={g.quantile(.9):.1f} max={int(g.max())}")
print(f"FIN_DUP code_stat_dup_rows={int(fin.duplicated(['code','statDate'],keep=False).sum())} code_pub_dup_rows={int(fin.duplicated(['code','pubDate'],keep=False).sum())} exact_dup_rows={int(fin.duplicated(keep=False).sum())}")
s=fin.netProfit
print(f"FIN_FIELD netProfit nan={int(s.isna().sum())} neg={int((s<0).sum())} zero={int((s==0).sum())} pos={int((s>0).sum())}")
print(f"FIN codes={fin.code.nunique()}")
fin['code2']=fin.code.str.replace('.','',regex=False)
cidx={s:i for i,s in enumerate(syms)}
fin=fin[fin.code2.isin(cidx) & fin.netProfit.notna() & fin.pub.notna() & fin.stat.notna()].copy()
print(f"FIN usable_netProfit_rows={len(fin)} panel_codes_with_fin={fin.code2.nunique()}/{N}")
day_ord=np.array([datetime.date.fromisoformat(x).toordinal() for x in days])

def align_grid(align):
    """G[t,i]=信号日t时 align<=days[t] 最新报告 netProfit; PS[t,i]=该报告pubDate序数; SS=statDate序数."""
    other='stat' if align=='pub' else 'pub'
    G=np.full((T,N),np.nan); PS=np.full((T,N),np.nan); SS=np.full((T,N),np.nan)
    f=fin.sort_values([align,other])
    for code2,g in f.groupby('code2',sort=False):
        keys=np.array([x.toordinal() for x in g[align].dt.date])
        idx=np.searchsorted(keys,day_ord,side='right')-1
        ok=idx>=0; j=cidx[code2]
        G[ok,j]=g.netProfit.to_numpy(float)[idx[ok]]
        PS[ok,j]=np.array([x.toordinal() for x in g.pub.dt.date])[idx[ok]]
        SS[ok,j]=np.array([x.toordinal() for x in g.stat.dt.date])[idx[ok]]
    return G,PS,SS
G_PUB,PS_PUB,SS_PUB=align_grid('pub')
G_STAT,PS_STAT,SS_STAT=align_grid('stat')
GATES={'BASE':None,'PUB':G_PUB>=0,'STAT':G_STAT>=0}
def cand_lists_g(s_,e_,gate=None,keep=None):
    out={}
    for t in range(s_,e_):
        if int(mask[t-1].sum())>20: continue
        mm=mask[t-1]&traded[t]&elig[t]&~luS[t]
        if gate is not None: mm=mm&gate[t-1]
        if keep is not None: mm=mm&keep
        ii=np.where(mm)[0]
        if len(ii): out[t]=ii
    return out

ss,ee=win('2021-01-04','2026-11-30')
base_cands=cand_lists_g(ss,ee)
rep=stats(seeds,0.005,ss,ee,base_cands,P_coarse)
print(f"REPLICA BASE FULL med={rep['med']:.4f} p10={rep['p10']:.4f} p90={rep['p90']:.4f} dd_med={rep['dd']:.4f} trades_med={rep['ntr']:.0f} target=2.7307")
assert abs(rep['med']-2.7307)<0.00005,"replica failed, stop"
print("REPLICA_OK")

# ---------- 候选与泄露分解 (FULL基线候选股日) ----------
cand_sets={}
for name,gate in GATES.items():
    cl=cand_lists_g(ss,ee,gate); cand_sets[name]=cl
    tot=sum(len(v) for v in cl.values()); uniq=len({int(i) for v in cl.values() for i in v})
    by_year=defaultdict(int)
    for t,ii in cl.items(): by_year[days[t][:4]]+=len(ii)
    print(f"CAND {name} stockdays={tot} uniq={uniq} days_with_cand={len(cl)} by_year={dict(sorted(by_year.items()))}")
assert sum(len(v) for v in cand_sets['PUB'].values())==4158,"PUB != 4049 NP cand"
print("PUB_MATCH_4049 cand=4158")

rows=[]
for t,ii in sorted(base_cands.items()):
    sig_ord=day_ord[t-1]
    for i in ii:
        vp,vs=G_PUB[t-1,i],G_STAT[t-1,i]
        rows.append(dict(entry=days[t],signal=days[t-1],code=syms[i][-6:],
            pub_val=vp,stat_val=vs,pub_pass=bool(vp>=0),stat_pass=bool(vs>=0),
            stat_src_pub_ord=PS_STAT[t-1,i],stat_src_stat_ord=SS_STAT[t-1,i],
            pub_src_stat_ord=SS_PUB[t-1,i],sig_ord=sig_ord))
df=pd.DataFrame(rows)
df['cls']=np.select([df.pub_pass&df.stat_pass,~df.pub_pass&df.stat_pass,df.pub_pass&~df.stat_pass],
                    ['both_pass','leak_in','leak_out'],'both_fail')
df['stat_src_unpublished']=df.stat_src_pub_ord>df.sig_ord
df['lead_days']=df.stat_src_pub_ord-df.sig_ord
df['same_report']=df.stat_src_stat_ord==df.pub_src_stat_ord
n=len(df)
for c in ['both_pass','leak_in','leak_out','both_fail']:
    k=int((df.cls==c).sum()); print(f"LEAK {c} n={k} share_of_base={k/n:.4f}")
print(f"LEAK disagree_total={int((df.cls.isin(['leak_in','leak_out'])).sum())} share={df.cls.isin(['leak_in','leak_out']).mean():.4f} agree={int((~df.cls.isin(['leak_in','leak_out'])).sum())}")
print(f"LEAK pub_unknown={int(df.pub_val.isna().sum())} stat_unknown={int(df.stat_val.isna().sum())} pub_neg={int((df.pub_val<0).sum())} stat_neg={int((df.stat_val<0).sum())}")
for c in ['leak_in','leak_out','both_pass','both_fail']:
    g=df[df.cls==c]
    if len(g):
        print(f"LEAK_SRC {c} stat_src_unpublished={int(g.stat_src_unpublished.sum())}/{len(g)} same_report={int(g.same_report.sum())} lead_days_median={g.lead_days.median():.1f} lead_p90={g.lead_days.quantile(.9):.1f} lead_max={g.lead_days.max():.0f}")
g=df[df.stat_src_unpublished]
print(f"LEAK_SRC_ALL stat_src_unpublished={len(g)}/{n} share={len(g)/n:.4f} of_which_disagree={int(g.cls.isin(['leak_in','leak_out']).sum())} lead_median={g.lead_days.median():.1f} lead_p90={g.lead_days.quantile(.9):.1f}")
df['year']=df.entry.str[:4]
for y,g in df.groupby('year'):
    print(f"LEAK_YEAR {y} base={len(g)} pub_pass={int(g.pub_pass.sum())} stat_pass={int(g.stat_pass.sum())} leak_in={int((g.cls=='leak_in').sum())} leak_out={int((g.cls=='leak_out').sum())} disagree_share={g.cls.isin(['leak_in','leak_out']).mean():.4f}")
out_csv=pathlib.Path(__file__).resolve().parent/"leak_candidates.csv"
df.drop(columns=['stat_src_pub_ord','stat_src_stat_ord','pub_src_stat_ord','sig_ord']).to_csv(out_csv,index=False)
print(f"CSV {out_csv.name} rows={len(df)}")

# ---------- 终值对照 ----------
WINDOWS=[('FULL','2021-01-04','2026-11-30'),('2021-23','2021-01-04','2023-12-31'),('2024-26','2024-01-01','2026-11-30')]
WINDOWS+=[(y,f'{y}-01-01',f'{y}-12-31') for y in ['2021','2022','2023','2024','2025','2026']]
meds={}
for lab,a,b in WINDOWS:
    s2,e2=win(a,b); ew,ewdd=ew_control(s2,e2)
    print(f"WINDOW {lab} {days[s2]}..{days[e2]} days={e2-s2+1} ew_term={ew:.4f} ew_dd={ewdd:.4f}")
    for name,gate in GATES.items():
        cl=cand_lists_g(s2,e2,gate)
        costs=(0.0025,0.005,0.01) if lab=='FULL' else (0.005,)
        for cost in costs:
            st=stats(seeds,cost,s2,e2,cl,P_coarse)
            nw,wm,wt=weekly_t(st['trades']); meds[(lab,name,cost)]=st['med']
            print(f"GATE {lab} {name} cost={cost:.4f} cand_stockdays={sum(len(v) for v in cl.values())} med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} dd_med={st['dd']:.4f} trades_med={st['ntr']:.0f} weeks={nw} wk_mean={wm:.5f} wk_t={wt:.3f} ratio_vs_ew={st['med']/ew:.4f}")
            if lab=='FULL' and name in ('PUB','STAT'):
                # 实际成交中泄露类占比 (30种子全部交易, 按入场信号日分类)
                clsmap={(r.entry,r.code):r.cls for r in df.itertuples()}
                from collections import Counter
                cc=Counter(clsmap.get((days[ent],syms[i][-6:]),'not_in_base_cand') for ent,_x,i,_r,_rn,_c in st['trades'])
                print(f"TRADE_CLS FULL {name} cost={cost:.4f} total_trades_30seeds={len(st['trades'])} {dict(sorted(cc.items()))}")
    if lab=='FULL':
        for cost in (0.0025,0.005,0.01):
            print(f"DIFF FULL cost={cost:.4f} stat_minus_pub_med={meds[(lab,'STAT',cost)]-meds[(lab,'PUB',cost)]:.4f} ratio={meds[(lab,'STAT',cost)]/meds[(lab,'PUB',cost)]:.4f}")
    else:
        print(f"DIFF {lab} cost=0.0050 stat_minus_pub_med={meds[(lab,'STAT',0.005)]-meds[(lab,'PUB',0.005)]:.4f} ratio={meds[(lab,'STAT',0.005)]/meds[(lab,'PUB',0.005)]:.4f}")
assert abs(meds[('FULL','PUB',0.005)]-2.6516)<0.00005,"PUB med != 4049 NP 2.6516"
print("PUB_MED_MATCH_4049 med=2.6516")
code6=[s[-6:] for s in syms]; last_digit=np.array([int(c[-1]) for c in code6])
for half,hm in [('ODD',last_digit%2==1),('EVEN',last_digit%2==0)]:
    hm_med={}
    for name,gate in GATES.items():
        cl=cand_lists_g(ss,ee,gate,hm)
        st=stats(seeds,0.005,ss,ee,cl,P_coarse); hm_med[name]=st['med']
        nw,wm,wt=weekly_t(st['trades'])
        print(f"HALF {half} {name} cand_stockdays={sum(len(v) for v in cl.values())} med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} dd_med={st['dd']:.4f} trades_med={st['ntr']:.0f} wk_t={wt:.3f}")
    print(f"DIFF HALF_{half} stat_minus_pub_med={hm_med['STAT']-hm_med['PUB']:.4f} ratio={hm_med['STAT']/hm_med['PUB']:.4f}")
print("TRIALS configs=1 leakage contrast (PUB vs STAT, same NP>=0 gate); frozen signal layer; all reported, no selection")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
