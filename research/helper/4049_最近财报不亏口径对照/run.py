#!/usr/bin/env python3
"""4049 最近财报不亏口径对照: 净利润/扣非净利润/营收三口径对候选数与终值的影响. paper only.
冻结引擎=3071变体 (4010信号层+引擎逐字: 8槽等权+T+1收盘买+Hd=10+30种子
+信号日候选>20爆发日不进槽); 先复现全期0.5%终值中位2.7307 assert.
现行口径核查: cache_full5_v2 keys=O/C/H/L/V/days/syms, bs_aligned_v2 keys=
isST/amt/close_bs/days/syms, elig无任何财报字段 -> 基线无财报门.
本地财报=18w-work/data/fin_bs.parquet (BaoStock query_profit_data, 385审计):
11列 code/pubDate/statDate/roeAvg/npMargin/gpMargin/netProfit/epsTTM/
MBRevenue/totalShare/liqaShare. 无扣非净利润字段 -> 扣非口径不可构造,
不以netProfit/npMargin/epsTTM冒充, 不拿当前值回填历史.
可构造两口径 (入场候选层过滤, 信号层/elig分位/爆发日判定冻结):
 NP : 信号日t-1时最新已公告(pubDate<=t-1, 同日多行取statDate最新)报告的
      netProfit(报告期累计净利润)>=0; 无已知值剔除(计数单报).
 MBR: 信号日t-1时最新已公告且MBRevenue非缺失报告的MBRevenue(主营业务收入,
      报告期累计)>=0; 无已知值剔除. MBRevenue在Q1/Q3报告约99.5%缺失,
      故取最近一期有值报告(多为半年/年报), 口径与NP的最近一期不同, 写明.
三口径全报不挑优; 试验计数=2个可构造门+1个不可构造(扣非).
窗: FULL/2021-23/2024-26/逐年独立重置; FULL成本0.25/0.5/1%三档,
其余0.5%; 代码末位奇偶两半FULL 0.5% (候选限半, 门同口径).
周t=30种子交易净收益按入场ISO周均值t(描述性, 同4050). 对照=elig日等权.
formal_pass=0, 不报过线.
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

# ---------- 财报PIT网格 ----------
fin=pd.read_parquet(W/"18w-work/data/fin_bs.parquet")
print(f"FIN shape={fin.shape} cols={list(fin.columns)}")
print("FIN deducted_nonrecurring_field=absent (no 扣非 column) -> 扣非口径不可构造")
fin['pub']=pd.to_datetime(fin.pubDate); fin['stat']=pd.to_datetime(fin.statDate)
for c in ("netProfit","MBRevenue"): fin[c]=pd.to_numeric(fin[c],errors='coerce')
for c in ("netProfit","MBRevenue"):
    s=fin[c]; print(f"FIN_FIELD {c} nan={int(s.isna().sum())} neg={int((s<0).sum())} zero={int((s==0).sum())} pos={int((s>0).sum())}")
for m in (3,6,9,12):
    g=fin[fin.stat.dt.month==m]
    print(f"FIN_STAT_MONTH {m} n={len(g)} MBRevenue_nan={int(g.MBRevenue.isna().sum())} netProfit_nan={int(g.netProfit.isna().sum())}")
print(f"FIN codes={fin.code.nunique()} pub {fin.pub.min().date()}..{fin.pub.max().date()} stat {fin.stat.min().date()}..{fin.stat.max().date()}")
fin['code2']=fin.code.str.replace('.','',regex=False)
cidx={s:i for i,s in enumerate(syms)}
fin=fin[fin.code2.isin(cidx)].sort_values(['pubDate','statDate'])
print(f"FIN in_panel_rows={len(fin)} panel_codes_with_fin={fin.code2.nunique()}/{N}")
day_ord=np.array([datetime.date.fromisoformat(x).toordinal() for x in days])
def pit_grid(field):
    """G[t,i]=信号日t时最新已公告(pubDate<=days[t])且field非缺失报告的值; 未知=nan."""
    G=np.full((T,N),np.nan)
    for code2,g in fin.groupby('code2'):
        gg=g[g[field].notna()]
        if not len(gg): continue
        pubs=np.array([x.toordinal() for x in gg.pub.dt.date])
        idx=np.searchsorted(pubs,day_ord,side='right')-1
        vals=gg[field].to_numpy(float)
        ok=idx>=0
        G[ok,cidx[code2]]=vals[idx[ok]]
    return G
G_NP=pit_grid('netProfit'); G_MBR=pit_grid('MBRevenue')
GATES={'BASE':None,'NP':G_NP>=0,'MBR':G_MBR>=0}
# cand_lists with time-varying gate (gate judged on signal day t-1)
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
print(f"REPLICA FULL med={rep['med']:.4f} p10={rep['p10']:.4f} p90={rep['p90']:.4f} dd_med={rep['dd']:.4f} trades_med={rep['ntr']:.0f} target=2.7307")
assert abs(rep['med']-2.7307)<0.00005,"replica failed, stop"
print("REPLICA_OK")

# 候选数对照 (入场候选股日, FULL)
cand_sets={}
for name,gate in GATES.items():
    cl=cand_lists_g(ss,ee,gate); cand_sets[name]=cl
    tot=sum(len(v) for v in cl.values()); uniq=len({int(i) for v in cl.values() for i in v})
    by_year=defaultdict(int)
    for t,ii in cl.items(): by_year[days[t][:4]]+=len(ii)
    print(f"CAND {name} stockdays={tot} uniq={uniq} days_with_cand={len(cl)} by_year={dict(sorted(by_year.items()))}")
# 基线候选的财报状态分解
for name,G in [('NP',G_NP),('MBR',G_MBR)]:
    pos=neg=unk=0
    for t,ii in base_cands.items():
        v=G[t-1,ii]; pos+=int((v>=0).sum()); neg+=int((v<0).sum()); unk+=int(np.isnan(v).sum())
    print(f"CAND_STATE {name} base_cand_pos={pos} neg={neg} unknown={unk}")
both=sum(len(set(cand_sets['NP'].get(t,[]))&set(cand_sets['MBR'].get(t,[]))) for t in base_cands)
print(f"CAND_OVERLAP NP_and_MBR={both} NP_only={sum(len(v) for v in cand_sets['NP'].values())-both} MBR_only={sum(len(v) for v in cand_sets['MBR'].values())-both}")

WINDOWS=[('FULL','2021-01-04','2026-11-30'),('2021-23','2021-01-04','2023-12-31'),('2024-26','2024-01-01','2026-11-30')]
WINDOWS+=[(y,f'{y}-01-01',f'{y}-12-31') for y in ['2021','2022','2023','2024','2025','2026']]
for lab,a,b in WINDOWS:
    s2,e2=win(a,b); ew,ewdd=ew_control(s2,e2)
    print(f"WINDOW {lab} {days[s2]}..{days[e2]} days={e2-s2+1} ew_term={ew:.4f} ew_dd={ewdd:.4f}")
    for name,gate in GATES.items():
        cl=cand_lists_g(s2,e2,gate)
        costs=(0.0025,0.005,0.01) if lab=='FULL' else (0.005,)
        for cost in costs:
            st=stats(seeds,cost,s2,e2,cl,P_coarse)
            nw,wm,wt=weekly_t(st['trades'])
            print(f"GATE {lab} {name} cost={cost:.4f} cand_stockdays={sum(len(v) for v in cl.values())} med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} dd_med={st['dd']:.4f} trades_med={st['ntr']:.0f} weeks={nw} wk_mean={wm:.5f} wk_t={wt:.3f} ratio_vs_ew={st['med']/ew:.4f}")
code6=[s[-6:] for s in syms]; last_digit=np.array([int(c[-1]) for c in code6])
for half,hm in [('ODD',last_digit%2==1),('EVEN',last_digit%2==0)]:
    for name,gate in GATES.items():
        cl=cand_lists_g(ss,ee,gate,hm)
        st=stats(seeds,0.005,ss,ee,cl,P_coarse)
        nw,wm,wt=weekly_t(st['trades'])
        print(f"HALF {half} {name} cand_stockdays={sum(len(v) for v in cl.values())} med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} dd_med={st['dd']:.4f} trades_med={st['ntr']:.0f} wk_t={wt:.3f}")
print("TRIALS configs=2 constructible gates (NP,MBR) + 1 non-constructible (扣非, no field); frozen signal layer; all reported, no selection")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
