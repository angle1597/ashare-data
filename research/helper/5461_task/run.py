#!/usr/bin/env python3
"""5461 62弱年右尾缺失构成审计(续5456): 弱年胜率0.3772与右尾缺失的逐年/分位构成.
只审计不立过滤不扫阈值不改冻结, formal_pass=0. 口径复用5456/5451/5200: 62 T信号T+1收盘买,
8槽持10日, 候选>20爆发日不进槽, 30种子池化. 满复制=同一唯一(入场日,股票)事件被30/30种子
池化持有(已平仓). 净@0.5%=毛-0.005. 年份按入场日. 弱年=2022/2023/2026(事后按满复制净均值
符号分组,仅描述), 正年=2021/2024/2025. 本项新增: 逐年/弱正年分位数表、固定净收益分箱对
均值的贡献分解(贡献=箱内净和/事件数, 弱-正差逐箱相加=均值差)、秩十分位贡献、右尾阈值
计数/贡献、胜率x正均值/负均值Oaxaca式分解与单项替换反事实(纯描述恒等式, 不可作入场读数).
依赖 ~/workspace/5200_task/run.py + ~/workspace/18w-work/turn_aligned_v2.npz (同5456)."""
import numpy as np
from collections import Counter, defaultdict

src = open('/home/hatch/workspace/5200_task/run.py').read()
g = {}; exec(src[:src.index('# --- stratification')], g)
o, days, syms = g['o'], g['days'], g['syms']
traded, mask, elig = g['traded'], g['mask'], g['elig']
P, luS, dnS = g['P'], g['luS'], g['dnS']

tz = np.load('/home/hatch/workspace/18w-work/turn_aligned_v2.npz', allow_pickle=True)
assert list(tz['days']) == days and list(tz['syms']) == syms

s, e = o['s'], o['e']
cands = [None] * len(days)
for t in range(s, e):
    if int(mask[t-1].sum()) > 20: continue
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx): cands[t] = idx

trades = []; fin62 = np.zeros(30); terminal_open = 0; terminal_forced = 0
entry_state = {}
for k in range(30):
    rng = np.random.default_rng(k); cap = np.full(8, 1/8); hold = [-1]*8; ent = [0]*8; exd = [0]*8; slot_forced = [False]*8
    for t in range(s, e+1):
        for j in range(8):
            i = hold[j]
            if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                r = P[t, i]/P[ent[j], i] - 1; cap[j] *= (1 + r - 0.005); hold[j] = -1
                trades.append((k, j, ent[j], t, i, r))
        if t < e and cands[t] is not None:
            free = [j for j in range(8) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            forced = bool(free) and 0 < len(cl) <= len(free)
            entry_state[(k, t)] = dict(free=len(free), cl=len(cl), pool=len(cands[t]),
                                       forced=forced, picks=[])
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10; slot_forced[j] = forced
                    entry_state[(k, t)]['picks'].append((j, int(i)))
    for j in range(8):
        if hold[j] >= 0:
            terminal_open += 1; terminal_forced += int(slot_forced[j])
            cap[j] *= (1 + P[e, hold[j]]/P[ent[j], hold[j]] - 1)
    fin62[k] = cap.sum()

seed = np.array([x[0] for x in trades]); ent = np.array([x[2] for x in trades])
idx = np.array([x[4] for x in trades]); gross = np.array([x[5] for x in trades])
net = gross - 0.005
is_forced = np.zeros(len(trades), bool)
cl_of = np.zeros(len(trades), int); free_of = np.zeros(len(trades), int); pool_of = np.zeros(len(trades), int)
for n in range(len(trades)):
    st = entry_state[(int(seed[n]), int(ent[n]))]
    assert any(ii == int(idx[n]) for _, ii in st['picks'])
    is_forced[n] = st['forced']; cl_of[n] = st['cl']; free_of[n] = st['free']; pool_of[n] = st['pool']
ev = defaultdict(list)
for n in range(len(trades)): ev[(int(ent[n]), int(idx[n]))].append(n)

EV = []
for (t, i), ns in ev.items():
    ns = np.array(ns)
    assert np.allclose(net[ns], net[ns[0]])
    EV.append(dict(t=t, i=i, mult=len(ns), forced_n=int(is_forced[ns].sum()),
                   forced_share=float(is_forced[ns].mean()), net=float(net[ns[0]]),
                   gross=float(gross[ns[0]]), pool=int(pool_of[ns[0]]),
                   year=int(days[t][:4]), month=int(days[t][5:7]),
                   cl_mean=float(cl_of[ns].mean()), free_mean=float(free_of[ns].mean())))
mult = np.array([x['mult'] for x in EV], float)
fsh = np.array([x['forced_share'] for x in EV])
pool_e = np.array([x['pool'] for x in EV], float)
net_e = np.array([x['net'] for x in EV]); gross_e = np.array([x['gross'] for x in EV])
year_e = np.array([x['year'] for x in EV]); month_e = np.array([x['month'] for x in EV])
full = mult == 30; nonfull = ~full

# --- 复现5451已知数断言 ---
pooled_full = int(mult[full].sum())
print(f"REPLICA pooled={len(trades)} basket_med={np.median(fin62):.4f} uniq_events={len(EV)} "
      f"terminal_open={terminal_open} terminal_forced={terminal_forced}")
print(f"REPLICA5451 full30_events={int(full.sum())} full30_pooled={pooled_full} "
      f"full30_pooled_share={pooled_full/len(trades):.4f} full30_event_net_mean={net_e[full].mean():+.6f} "
      f"full30_event_net_med={np.median(net_e[full]):+.6f} full30_win={(net_e[full]>0).mean():.4f} "
      f"nonfull_net_mean={net_e[nonfull].mean():+.6f}")
assert len(trades) == 27342 and len(EV) == 3123 and int(full.sum()) == 270 and pooled_full == 8100
assert abs(np.median(fin62) - 2.7307) < 1.5e-4
assert abs(net_e[full].mean() - 0.007669) < 1e-5
assert terminal_open == 90 and terminal_forced == 90
known_year = {2021:(67,0.025388),2022:(41,-0.011838),2023:(37,-0.010024),
              2024:(64,0.020677),2025:(25,0.044127),2026:(36,-0.033350)}
for y,(n,mu) in known_year.items():
    m = full & (year_e==y)
    print(f"REPLICA-YEAR {y} full30_events={int(m.sum())} full30_net_mean={net_e[m].mean():+.6f} "
          f"full30_net_med={np.median(net_e[m]):+.6f} full30_win={(net_e[m]>0).mean():.4f} "
          f"pos={int((net_e[m]>0).sum())} neg={int((net_e[m]<0).sum())}")
    assert int(m.sum())==n and abs(net_e[m].mean()-mu)<1e-5, y

weak_years = [y for y in range(2021,2027) if net_e[full&(year_e==y)].mean() < 0]
pos_years = [y for y in range(2021,2027) if net_e[full&(year_e==y)].mean() >= 0]
print(f"GROUPS weak_years={weak_years} pos_years={pos_years} (事后按满复制净均值符号分组,仅描述)")
assert weak_years == [2022,2023,2026] and pos_years == [2021,2024,2025]


# --- 5461 新增: 分位/右尾/胜率构成 ---
mw = full & np.isin(year_e, weak_years); mp = full & np.isin(year_e, pos_years)
assert int(mw.sum())==114 and int(mp.sum())==156
assert abs((net_e[mw]>0).mean()-0.3772)<5e-5, (net_e[mw]>0).mean()
print(f"REPLICA5456 weak_events={int(mw.sum())} weak_win={(net_e[mw]>0).mean():.4f} "
      f"weak_net_mean={net_e[mw].mean():+.6f} pos_events={int(mp.sum())} "
      f"pos_win={(net_e[mp]>0).mean():.4f} pos_net_mean={net_e[mp].mean():+.6f} "
      f"gap={net_e[mw].mean()-net_e[mp].mean():+.6f}")

def quant(tag, m):
    ne=np.sort(net_e[m]); n=len(ne); pos=ne[ne>0]; neg=ne[ne<0]
    qs=[5,10,25,50,62.28,75,90,95]
    print(f"{tag} n={n} win={(ne>0).mean():.4f} pos={len(pos)} neg={len(neg)} "
          f"net_mean={ne.mean():+.6f} " +
          " ".join(f"p{q:g}={np.percentile(ne,q):+.6f}" for q in qs) +
          f" min={ne.min():+.6f} max={ne.max():+.6f}")
    if len(pos):
        print(f"{tag}-POSONLY n={len(pos)} pos_mean={pos.mean():+.6f} pos_med={np.median(pos):+.6f} "
              f"pos_p75={np.percentile(pos,75):+.6f} pos_p90={np.percentile(pos,90):+.6f} pos_max={pos.max():+.6f}")
    if len(neg):
        print(f"{tag}-NEGONLY n={len(neg)} neg_mean={neg.mean():+.6f} neg_med={np.median(neg):+.6f} "
              f"neg_p10={np.percentile(neg,10):+.6f} neg_min={neg.min():+.6f}")
    # 胜率分解恒等式
    w=len(pos)/n; P=pos.mean() if len(pos) else 0.0; Ng=neg.mean() if len(neg) else 0.0
    assert abs(w*P+(1-w)*Ng-ne.mean())<1e-12
    print(f"{tag}-WINDECOMP win={w:.4f} pos_mean={P:+.6f} neg_mean={Ng:+.6f} "
          f"pos_contrib={w*P:+.6f} neg_contrib={(1-w)*Ng:+.6f} net_mean={ne.mean():+.6f}")
    # 右尾阈值
    for th in (0.0,0.05,0.10,0.15,0.20):
        b=ne>th
        print(f"{tag}-TAIL gt{th:.2f} events={int(b.sum())} share={b.mean():.4f} "
              f"net_sum={ne[b].sum():+.4f} contrib_to_mean={ne[b].sum()/n:+.6f} "
              f"share_of_pos_sum={(ne[b].sum()/pos.sum() if len(pos) and pos.sum()!=0 else float('nan')):.4f}")
    for k in (1,3,5,10):
        if n>=k:
            print(f"{tag}-TOP{k} sum={ne[::-1][:k].sum():+.4f} contrib_to_mean={ne[::-1][:k].sum()/n:+.6f} "
                  f"mean_ex_top{k}={ne[::-1][k:].mean():+.6f}")
    return ne

for y in range(2021,2027):
    quant(f"YEAR{y}", full & (year_e==y))
quant("WEAK2022-23-26", mw); quant("POS2021-24-25", mp)
quant("WEAK-EX2026", full & np.isin(year_e,[2022,2023])); quant("Y2026", full & (year_e==2026))

# 固定分箱贡献分解: 弱-正逐箱贡献差之和 = 均值差 (断言)
edges=[(-np.inf,-0.10),(-0.10,-0.05),(-0.05,0.0),(0.0,0.05),(0.05,0.10),(0.10,0.15),(0.15,0.20),(0.20,np.inf)]
tot_gap=0.0
for lo,hi_ in edges:
    row=[]
    for m in (mw,mp):
        ne=net_e[m]
        b=(ne<=hi_) if not np.isfinite(lo) else (ne>lo)&(ne<=hi_)
        row.append((int(b.sum()), float(b.mean()), float(ne[b].sum()/len(ne))))
    gap=row[0][2]-row[1][2]; tot_gap+=gap
    print(f"BINCONTRIB ({lo:+.2f},{hi_:+.2f}] weak_events={row[0][0]} weak_share={row[0][1]:.4f} "
          f"weak_contrib={row[0][2]:+.6f} pos_events={row[1][0]} pos_share={row[1][1]:.4f} "
          f"pos_contrib={row[1][2]:+.6f} gap_weak_minus_pos={gap:+.6f}")
print(f"BINCONTRIB-SUM gap_sum={tot_gap:+.6f} mean_gap={net_e[mw].mean()-net_e[mp].mean():+.6f}")
assert abs(tot_gap-(net_e[mw].mean()-net_e[mp].mean()))<1e-12
# 右尾(>0.10)与左尾(<=-0.05)等聚合贡献差
for tag,cond in [("gt0.10",lambda x:x>0.10),("gt0.05",lambda x:x>0.05),("pos_all",lambda x:x>0),
                 ("neg_all",lambda x:x<0),("le-0.05",lambda x:x<=-0.05),("mid(-0.05,0.05]",lambda x:(x>-0.05)&(x<=0.05))]:
    cw=net_e[mw][cond(net_e[mw])].sum()/mw.sum(); cp=net_e[mp][cond(net_e[mp])].sum()/mp.sum()
    print(f"AGGCONTRIB {tag} weak_contrib={cw:+.6f} pos_contrib={cp:+.6f} gap={cw-cp:+.6f} "
          f"gap_share_of_mean_gap={(cw-cp)/(net_e[mw].mean()-net_e[mp].mean()):.4f}")

# 秩十分位贡献 (各组内部按净收益排序分10等份, 描述分布形状)
def deciles(m):
    ne=np.sort(net_e[m]); parts=np.array_split(ne,10)
    return [float(p.mean()) for p in parts]
dw,dp=deciles(mw),deciles(mp)
for i in range(10):
    print(f"DECILE d{i+1} weak_mean={dw[i]:+.6f} pos_mean={dp[i]:+.6f} gap={dw[i]-dp[i]:+.6f} "
          f"contrib_gap={(dw[i]-dp[i])/10:+.6f}")
print(f"DECILE-SUM contrib_gap_sum={sum(dw[i]-dp[i] for i in range(10))/10:+.6f} "
      f"(近似=均值差, 114/156不能被10整除故为近似) mean_gap={net_e[mw].mean()-net_e[mp].mean():+.6f}")

# Oaxaca式单项替换反事实 (纯描述): 弱年参数逐个换成正年参数
def params(m):
    ne=net_e[m]; pos=ne[ne>0]; neg=ne[ne<0]
    return len(pos)/len(ne), pos.mean(), neg.mean()
ww,Pw,Nw=params(mw); wp,Pp,Np=params(mp)
base=ww*Pw+(1-ww)*Nw; target=wp*Pp+(1-wp)*Np
print(f"OAXACA weak win={ww:.4f} pos_mean={Pw:+.6f} neg_mean={Nw:+.6f} mean={base:+.6f}")
print(f"OAXACA pos win={wp:.4f} pos_mean={Pp:+.6f} neg_mean={Np:+.6f} mean={target:+.6f}")
for tag,val in [("swap_win_only",wp*Pw+(1-wp)*Nw),("swap_pos_mean_only",ww*Pp+(1-ww)*Nw),
                ("swap_neg_mean_only",ww*Pw+(1-ww)*Np),("swap_win+pos_mean",wp*Pp+(1-wp)*Nw),
                ("swap_win+neg_mean",wp*Pw+(1-wp)*Np),("swap_pos+neg_mean",ww*Pp+(1-ww)*Np)]:
    print(f"OAXACA {tag} counterfactual_mean={val:+.6f} delta_vs_weak={val-base:+.6f} "
          f"share_of_gap_closed={(val-base)/(target-base):.4f}")
# 逐年胜率分解贡献 (与正年均值对照仅描述)
for y in range(2021,2027):
    m=full&(year_e==y); w,P,Ng=params(m)
    print(f"YEAR{y}-WINDECOMP-SUMMARY win={w:.4f} pos_contrib={w*P:+.6f} neg_contrib={(1-w)*Ng:+.6f} "
          f"net_mean={net_e[m].mean():+.6f} tail_gt010_share={(net_e[m]>0.10).mean():.4f} "
          f"tail_gt010_contrib={net_e[m][net_e[m]>0.10].sum()/m.sum():+.6f}")
# 成本下弱年胜率/右尾 (净=毛-成本)
for c in (0.0025,0.005,0.01):
    for tag,m in [("WEAK",mw),("POS",mp),("Y2026",full&(year_e==2026))]:
        ne=gross_e[m]-c
        print(f"COST {tag} cost={c:.4f} net_mean={ne.mean():+.6f} win={(ne>0).mean():.4f} "
              f"gt010_share={(ne>0.10).mean():.4f} gt020_events={int((ne>0.20).sum())}")
print("TRIALS: 0 new parameter sets (descriptive right-tail/quantile composition audit, bins/thresholds descriptive only, no selection/filter/threshold scan); cumulative historical trials unverified")
print("formal_pass=0 (weak-year right-tail composition audit only, no filter, freeze unchanged, no pass report)")
