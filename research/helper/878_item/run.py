#!/usr/bin/env python3
"""878 872未覆盖3段市场量补齐(纸面,只描述不立规则不扫参).

对象:872最差10关门段中data-3y窗外3段:段16 2022-07-15长1贡献-0.0409、
段23 2022-12-16..2023-01-03长12贡献-0.0397、段14 2022-04-08..2022-05-12
长22贡献-0.0382,合计-0.1188占最差10段21.82%(872 COVER872).
数据源:本地2021-面板 cache_full5_v2.npz(OCHLV,1500x3446主板,
2020-09-28..2026-12-08,869同面板)+bs_aligned_v2.npz(isST,本项仅校验对齐,
市场量口径与872一致不剔ST).价格为复权价(小数位证据,复权方式未核实),
与872 data-3y不复权口径不同,如实并列不混算.
口径(对齐872/869):Cf停牌前向填充,R=Cf/Cf前日-1;成交行traded=
C有限且V>0;|R|>25%剔除(bad);主板等权日收益=当日traded&~bad个股R均值;
涨停=traded&R>=9.5%&Cf>=Hf*0.999,跌停=traded&R<=-9.5%&Cf<=Lf*1.001
(Hf/Lf缺失填Cf,869逐字);成交额面板无amount列,V单位为手(与data-3y
volume股数差100倍,872段交叉校验见XCHK878),估算额=sum(C*V*100)/1e8亿元
(收盘价估算,非真实amount,偏差以覆盖7段同口径重算对872原值量化).
对照:同年基线(段起始年全部面板交易日,872 YEAR872同法)+2022-2023池化
非3段日;另以面板口径重算覆盖7段与872原值交叉校验,并给面板口径10段
统一汇总(只描述).试次=0,零新参,不立规则,不重跑策略引擎.
"""
import os, hashlib, warnings
warnings.filterwarnings('ignore')
import numpy as np

BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for f in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz'):
    h = hashlib.sha256(open(f'{BASE}/{f}', 'rb').read()).hexdigest()
    print(f'MANIFEST878 {f} sha256={h}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz')
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'PANEL878 {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())} isST对齐=OK')
didx = {x: i for i, x in enumerate(days)}

# 869 WORST869/872 WORST原样: rank,spell,start,end,len,contrib,c_f3,c_rest
WORST = [
    (1, 43, '2024-04-10', '2024-04-26', 13, -0.1105, -0.0270, -0.0862),
    (2, 58, '2025-03-27', '2025-04-21', 17, -0.0699, -0.0468, -0.0265),
    (3, 77, '2026-09-24', '2026-11-09', 27, -0.0570, -0.0195, -0.0370),
    (4, 75, '2026-05-20', '2026-07-30', 51, -0.0547, -0.0180, -0.0363),
    (5, 50, '2024-09-06', '2024-09-18', 7, -0.0482, -0.0028, -0.0449),
    (6, 44, '2024-05-23', '2024-07-30', 48, -0.0465, -0.0249, -0.0231),
    (7, 16, '2022-07-15', '2022-07-15', 1, -0.0409, -0.0409, 0.0000),
    (8, 23, '2022-12-16', '2023-01-03', 12, -0.0397, -0.0457, 0.0050),
    (9, 72, '2026-03-13', '2026-04-07', 17, -0.0388, -0.0107, -0.0279),
    (10, 14, '2022-04-08', '2022-05-12', 22, -0.0382, -0.0089, -0.0293),
]
TARGET = [w for w in WORST if w[1] in (16, 23, 14)]   # rank7,8,10
COVERED = [w for w in WORST if w[1] not in (16, 23, 14)]
print(f'TARGET878 n_segs={len(TARGET)} contrib_sum={sum(w[5] for w in TARGET):.4f} '
      f'share_of_worst10={sum(w[5] for w in TARGET)/sum(w[5] for w in WORST):.4f} '
      f'(872 COVER872 -0.1188/0.2182)')

# ---- 日市场量(869特征逐字口径) ----
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
elig_mkt = traded & ~bad & (np.arange(T)[:, None] > 0)
n_day = elig_mkt.sum(1)
mret = np.array([R[t, elig_mkt[t]].mean() if elig_mkt[t].any() else np.nan for t in range(T)])
lu = luS.sum(1).astype(float); dn = dnS.sum(1).astype(float)
amt_yi = np.where(traded, np.nan_to_num(C)*np.nan_to_num(V)*100.0, 0.).sum(1)/1e8
print(f'DAILY878 days={T} n_per_day_med_all={np.median(n_day[1:]):.0f} '
      f'amt_est=sum(C*V*100)/1e8亿元(收盘价估算非真实amount)')

def seg_stats(w):
    rank, spell, s, e, ln, contrib, cf3, crest = w
    a, bb = didx[s], didx[e]; idx = np.arange(a, bb+1)
    f3 = idx[:3]
    return dict(rank=rank, spell=spell, s=s, e=e, ln=ln, contrib=contrib,
                days_in_panel=len(idx), idx=idx,
                cum=float(np.prod(1+mret[idx])-1), cum_f3=float(np.prod(1+mret[f3])-1),
                mret_mean=float(mret[idx].mean()), frac_neg=float((mret[idx] < 0).mean()),
                lu_mean=float(lu[idx].mean()), lu_med=float(np.median(lu[idx])),
                dn_mean=float(dn[idx].mean()),
                amt_mean=float(amt_yi[idx].mean()), amt_med=float(np.median(amt_yi[idx])),
                n_med=float(np.median(n_day[idx])))

def fmt(tag, st):
    print(f'{tag} rank={st["rank"]} spell={st["spell"]} {st["s"]}..{st["e"]} len869={st["ln"]} '
          f'days_in_panel={st["days_in_panel"]} contrib={st["contrib"]:.4f} '
          f'mkt_cum_ew={st["cum"]:.4f} mkt_cum_f3={st["cum_f3"]:.4f} '
          f'mret_mean={st["mret_mean"]:.4f} frac_neg_day={st["frac_neg"]:.4f} '
          f'lu_mean={st["lu_mean"]:.2f} lu_med={st["lu_med"]:.1f} dn_mean={st["dn_mean"]:.2f} '
          f'amt_yi_est_mean={st["amt_mean"]:.1f} amt_yi_est_med={st["amt_med"]:.1f} n_med={st["n_med"]:.0f}')

tgt = [seg_stats(w) for w in TARGET]
for st in tgt:
    fmt('SEG878', st)
assert all(st['days_in_panel'] == st['ln'] for st in tgt), '段长与面板日数不等'

# ---- 同年基线(段起始年,872 YEAR872同法)+逐段比值 ----
for st in tgt:
    y = st['s'][:4]
    yi = np.array([t for t in range(1, T) if days[t][:4] == y])
    print(f'YEAR878 rank={st["rank"]} year={y} base_days={len(yi)} '
          f'base_mret_mean={mret[yi].mean():.4f} base_frac_neg={(mret[yi]<0).mean():.4f} '
          f'base_lu_mean={lu[yi].mean():.2f} base_dn_mean={dn[yi].mean():.2f} '
          f'base_amt_yi_est_mean={amt_yi[yi].mean():.1f} '
          f'lu_ratio_vs_year={st["lu_mean"]/lu[yi].mean():.4f} '
          f'amt_ratio_vs_year={st["amt_mean"]/amt_yi[yi].mean():.4f} '
          f'dn_ratio_vs_year={st["dn_mean"]/dn[yi].mean():.4f}')
# 段23跨年补2023基线(只描述)
yi23 = np.array([t for t in range(1, T) if days[t][:4] == '2023'])
st23 = [st for st in tgt if st['spell'] == 23][0]
print(f'YEAR878 rank=8 year=2023(段跨年补) base_days={len(yi23)} '
      f'base_mret_mean={mret[yi23].mean():.4f} base_lu_mean={lu[yi23].mean():.2f} '
      f'base_dn_mean={dn[yi23].mean():.2f} base_amt_yi_est_mean={amt_yi[yi23].mean():.1f} '
      f'lu_ratio_vs_2023={st23["lu_mean"]/lu[yi23].mean():.4f} '
      f'amt_ratio_vs_2023={st23["amt_mean"]/amt_yi[yi23].mean():.4f} '
      f'dn_ratio_vs_2023={st23["dn_mean"]/dn[yi23].mean():.4f}')

# ---- 池化:3段35日 vs 2022-2023非3段日 ----
pool_idx = np.concatenate([st['idx'] for st in tgt])
win = np.array([t for t in range(1, T) if days[t][:4] in ('2022', '2023')])
non_idx = np.setdiff1d(win, pool_idx)
for lab, idx in (('pool_target3', pool_idx), ('non_target_2022_2023', non_idx),
                 ('all_2022_2023', win)):
    print(f'POOL878 {lab} days={len(idx)} mret_mean={mret[idx].mean():.4f} '
          f'mret_med={np.median(mret[idx]):.4f} cum_ew={np.prod(1+mret[idx])-1:.4f} '
          f'frac_neg_day={(mret[idx]<0).mean():.4f} lu_mean={lu[idx].mean():.2f} '
          f'lu_med={np.median(lu[idx]):.1f} dn_mean={dn[idx].mean():.2f} '
          f'dn_med={np.median(dn[idx]):.1f} amt_yi_est_mean={amt_yi[idx].mean():.1f} '
          f'amt_yi_est_med={np.median(amt_yi[idx]):.1f} n_med={np.median(n_day[idx]):.0f}')
print(f'RATIO878 pool_vs_non lu_mean={lu[pool_idx].mean()/lu[non_idx].mean():.4f} '
      f'dn_mean={dn[pool_idx].mean()/dn[non_idx].mean():.4f} '
      f'amt_yi_est_mean={amt_yi[pool_idx].mean()/amt_yi[non_idx].mean():.4f} '
      f'mret_mean_diff={mret[pool_idx].mean()-mret[non_idx].mean():.4f} '
      f'frac_neg_diff={(mret[pool_idx]<0).mean()-(mret[non_idx]<0).mean():.4f}')

# ---- 交叉校验:面板口径重算872覆盖7段 vs 872原值(data-3y不复权/真实amount) ----
# 872 SEG872原值: rank:(cum,cum_f3,lu_mean,dn_mean,amt_mean)
REF872 = {1: (-0.0419, -0.0210, 53.46, 84.23, 6238.4),
          2: (-0.0498, -0.0302, 62.82, 155.94, 8167.5),
          3: (-0.0882, -0.0212, 51.74, 22.33, 9629.6),
          4: (-0.1723, -0.0214, 73.18, 35.22, 17087.9),
          5: (-0.0349, -0.0143, 32.86, 10.00, 3562.3),
          6: (-0.1533, -0.0246, 29.02, 8.12, 4613.9),
          9: (-0.0735, -0.0219, 48.65, 13.18, 13220.4)}
cov = [seg_stats(w) for w in COVERED]
for st in cov:
    fmt('SEG878_COV', st)
    r = REF872[st['rank']]
    print(f'XCHK878 rank={st["rank"]} cum_panel={st["cum"]:.4f} cum_872={r[0]:.4f} diff={st["cum"]-r[0]:+.4f} '
          f'cum_f3_panel={st["cum_f3"]:.4f} cum_f3_872={r[1]:.4f} diff_f3={st["cum_f3"]-r[1]:+.4f} '
          f'lu_panel={st["lu_mean"]:.2f} lu_872={r[2]:.2f} lu_ratio={st["lu_mean"]/r[2]:.4f} '
          f'dn_panel={st["dn_mean"]:.2f} dn_872={r[3]:.2f} dn_ratio={st["dn_mean"]/r[3]:.4f} '
          f'amt_est_panel={st["amt_mean"]:.1f} amt_872={r[4]:.1f} amt_ratio={st["amt_mean"]/r[4]:.4f}')
xr = np.array([[st['cum']-REF872[st['rank']][0], st['lu_mean']/REF872[st['rank']][2],
                st['dn_mean']/REF872[st['rank']][3], st['amt_mean']/REF872[st['rank']][4]]
               for st in cov])
print(f'XCHK878_SUM n=7 cum_diff_mean={xr[:,0].mean():+.4f} cum_diff_min={xr[:,0].min():+.4f} '
      f'cum_diff_max={xr[:,0].max():+.4f} lu_ratio_mean={xr[:,1].mean():.4f} '
      f'lu_ratio_range={xr[:,1].min():.4f}..{xr[:,1].max():.4f} '
      f'dn_ratio_mean={xr[:,2].mean():.4f} dn_ratio_range={xr[:,2].min():.4f}..{xr[:,2].max():.4f} '
      f'amt_ratio_mean={xr[:,3].mean():.4f} amt_ratio_range={xr[:,3].min():.4f}..{xr[:,3].max():.4f}')

# ---- 面板口径10段统一汇总(逐段等权,每段一观测;与872 7段SEGMED872并列) ----
allst = sorted(tgt + cov, key=lambda x: x['rank'])
for key, lab in (('cum', 'cum'), ('cum_f3', 'cum3'), ('mret_mean', 'mret_mean'),
                 ('frac_neg', 'frac_neg'), ('lu_mean', 'lu_mean'),
                 ('dn_mean', 'dn_mean'), ('amt_mean', 'amt_mean')):
    v10 = np.array([st[key] for st in allst]); v3 = np.array([st[key] for st in tgt])
    v7 = np.array([st[key] for st in cov])
    print(f'SEGMED878 {lab} all10 seg_mean={v10.mean():.4f} seg_med={np.median(v10):.4f} '
          f'min={v10.min():.4f} max={v10.max():.4f} n_neg={int((v10<0).sum())}/10 '
          f'| target3 seg_med={np.median(v3):.4f} n_neg={int((v3<0).sum())}/3 '
          f'| covered7_panel seg_med={np.median(v7):.4f} n_neg={int((v7<0).sum())}/7')
print(f'COVER878 filled_segs={len(tgt)}/3 filled_days={len(pool_idx)} '
      f'filled_contrib_sum={sum(st["contrib"] for st in tgt):.4f} '
      f'unfilled_segs=0 (面板2020-09-28起,3段全在窗内,days_in_panel与869段长逐段相等)')
print('TRIALS878 零新参零参数搜索;纯描述统计,不立规则;段清单与贡献抄869/872,本项未重跑策略引擎')
print('NOTE878 paper only;面板复权价(复权方式未核实)与872不复权口径差见XCHK878;'
      '成交额为C*V*100收盘价估算非真实amount,V单位手由XCHK878量纲校验;'
      '停牌前向填充使复牌日收益含停牌期涨跌,与872 prev_close口径差未核实;'
      '退市最后崩跌段完整性未核实;池化累计为非连续日连乘只作量级描述')
print('DONE878')
