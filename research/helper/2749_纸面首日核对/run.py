#!/usr/bin/env python3
"""2749 纸面首日核对: 2026-12-14 数据可得性与冻结中盘规则(2743-v1)可判性.
只核对/诊断漏斗, 无新回测(试验数=0), 不下单不动真钱, formal_pass=0.
诊断漏斗用不复权价代理(新浪gap+面板qfq H/L混杂), 非冻结口径, 不产生正式信号.
正式判定 fail-closed: 任一冻结字段缺失 -> BLOCKED, 不猜不补填.
"""
import os, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd

W = '/home/hatch/workspace'
MAIN = ('600','601','603','605','000','001','002','003')

# ---- 1. 面板 cache_full5_v2 / bs_aligned_v2 ----
d = np.load(f'{W}/18w-work/data/cache_full5_v2.npz')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
C, H, L = d['C'], d['H'], d['L']
b = np.load(f'{W}/18w-work/bs_aligned_v2.npz')
isST, close_bs = b['isST'], b['close_bs']
print(f"PANEL cache_full5_v2 shape={C.shape} days {days[0]}..{days[-1]} syms={len(syms)}")
print(f"PANEL last_day={days[-1]} C_finite={np.isfinite(C[-1]).sum()} "
      f"close_bs_finite={np.isfinite(close_bs[-1]).sum()} isST_true={int(isST[-1].sum())}")
print(f"PANEL has_2026-12-09..14={[x in days for x in ['2026-12-09','2026-12-10','2026-12-11','2026-12-14']]}")

# ---- 2. gap 文件字段/行数/覆盖 ----
gap = pd.concat([pd.read_csv(f'{W}/data-3y/gap_sina.csv'),
                 pd.read_csv(f'{W}/data-3y/gap_20261214.csv')], ignore_index=True)
print(f"GAP cols={list(gap.columns)} rows={len(gap)} dup={gap.duplicated(['date','symbol']).sum()} "
      f"nulls={int(gap.isna().sum().sum())}")
for dt, x in gap.groupby('date'):
    print(f"GAP {dt} rows={len(x)}/{len(syms)} missing_syms={len(syms)-x.symbol.nunique()} "
          f"main_prefix_ok={x.symbol.str[2:5].isin(MAIN).all()}")
done = open(f'{W}/data-3y/gap_20261214_done.txt').read().split()
fail = [ln.split('\t')[0] for ln in open(f'{W}/data-3y/gap_20261214_failures.txt') if ln.strip()]
g14 = set(gap[gap.date=='2026-12-14'].symbol)
print(f"GAP done_lines={len(done)} failures={fail} failures_recovered_in_gap14={[s in g14 for s in fail]}")
# prev_close 与前一日 close 一致性(新浪段内部)
piv_c = gap.pivot(index='symbol', columns='date', values='close')
piv_p = gap.pivot(index='symbol', columns='date', values='prev_close')
for dt, prev in [('2026-12-10','2026-12-09'),('2026-12-11','2026-12-10'),('2026-12-14','2026-12-11')]:
    m = piv_c[prev].notna() & piv_p[dt].notna()
    print(f"GAP prev_close_check {dt} vs close {prev}: n={int(m.sum())} "
          f"mismatch={int((abs(piv_p.loc[m,dt]-piv_c.loc[m,prev])>1e-9).sum())}")
ohlc_bad = int(((gap.high<gap[['open','close']].max(axis=1)) |
                (gap.low>gap[['open','close']].min(axis=1)) | (gap.close<=0)).sum())
print(f"GAP ohlc_sanity_bad={ohlc_bad} fields_absent=isST,amount,turnover,liqaShare,CAP,valid,Cf(qfq),isST_source")

# ---- 3. liqaShare PIT 可得性 ----
fin = pd.read_csv(f'{W}/18w-work/data/fin_bs.csv.gz',
                  usecols=['code','pubDate','statDate','liqaShare'])
fin = fin[fin.liqaShare>0].copy(); fin['sym']=fin.code.str.replace('.','',regex=False)
print(f"FIN rows={len(fin)} pubDate {fin.pubDate.min()}..{fin.pubDate.max()} statDate_max={fin.statDate.max()}")
def liqa_pit(s):
    f = fin[fin.pubDate < s].sort_values(['pubDate','statDate'])
    last = f.groupby('sym').tail(1).set_index('sym')
    age = (pd.Timestamp(s) - pd.to_datetime(last.pubDate)).dt.days
    return last.liqaShare, age
for s in ['2026-12-11','2026-12-14']:
    liq, age = liqa_pit(s)
    cov = len(set(liq.index) & set(syms))
    print(f"FIN liqaShare PIT pub<{s}: coverage={cov}/{len(syms)} stale>400d={int((age>400).sum())} "
          f"age_median={int(age.median())}d")

# ---- 4. 诊断漏斗(不复权代理, 非冻结口径, 不出正式信号) ----
gap['R'] = gap.close/gap.prev_close - 1
def day(dt): return gap[gap.date==dt].set_index('symbol')
# rp60 诊断: 面板 qfq H/L(至12-08) + gap 不复权 H/L, 口径混杂明示
sym_idx = {s:i for i,s in enumerate(syms)}
def rp60_diag(s, gap_days):
    n_panel = 60 - len(gap_days)
    Hp, Lp = H[-n_panel:], L[-n_panel:]
    mx = pd.Series(np.nanmax(Hp,axis=0), index=syms)
    mn = pd.Series(np.nanmin(Lp,axis=0), index=syms)
    for dt in gap_days:
        x = day(dt)
        mx = pd.concat([mx, x.high], axis=1).max(axis=1)
        mn = pd.concat([mn, x.low], axis=1).min(axis=1)
    close_s = day(s).close
    return (close_s - mn.reindex(close_s.index)) / (mx.reindex(close_s.index) - mn.reindex(close_s.index))

def funnel(s, s_prev, en=None):
    xs, xp = day(s), day(s_prev)
    lu = xs[(xs.R>=0.095)]
    first = lu[~lu.index.isin(xp[xp.R>=0.095].index)]
    first = first[first.close>=3]
    gap_days = [x for x in ['2026-12-09','2026-12-10','2026-12-11','2026-12-14'] if x<=s]
    rp = rp60_diag(s, gap_days)
    cand = first[rp.reindex(first.index)<=0.5]
    # CAP 诊断(2742不复权口径): close[s-1]*liqaShare; 合格宇宙省 isST/valid/Cf>=3(缺失明示)
    liq, _ = liqa_pit(s)
    cap = xp.close * liq.reindex(xp.index)
    elig = cap[(xs.close.reindex(cap.index)>=3) & np.isfinite(cap) & (cap>0)].dropna()
    q1, q2 = elig.quantile([1/3,2/3])
    mid = cand[(cap.reindex(cand.index)>q1) & (cap.reindex(cand.index)<=q2)]
    print(f"DIAG s={s} rows={len(xs)} R>=9.5%={len(lu)} first_board&close>=3={len(first)} "
          f"rp60_diag<=0.5={len(cand)} CAP_diag_elig={len(elig)} q1={q1/1e8:.2f}yi q2={q2/1e8:.2f}yi mid={len(mid)}")
    if en:
        xe = day(en)
        band = mid[(xe.open.reindex(mid.index)/mid.close>=0.96) &
                   (xe.open.reindex(mid.index)/mid.close<=0.97)]
        print(f"DIAG s={s} en={en} open_band[0.96,0.97]_diag={len(band)} "
              f"(mid候选开盘比={[round(float(xe.open[i]/mid.close[i]),4) if i in xe.index else None for i in mid.index]})")
    return len(mid)

print("DIAG note: unadjusted proxy, isST/valid/Cf omitted, NOT formal signal")
funnel('2026-12-11','2026-12-10',en='2026-12-14')   # 队列外: s<12-14
funnel('2026-12-14','2026-12-11')                    # 首个合格信号日, en=12-15未开盘

# ---- 5. 正式判定(fail-closed, 2743-v1) ----
print("FORMAL queue: s>=2026-12-14 en>=2026-12-15; s=2026-12-11/en=2026-12-14 OUT_OF_QUEUE + BLOCKED_LATE(19:52核对,09:25-35窗已过,无台账行)")
print("FORMAL s=2026-12-14 blockers: BLOCKED_ISST_UNKNOWN(isST/isST_source缺,12-09起新浪段全空) "
      "Cf_qfq缺(价>=3/R/rp60/CAP_old/开盘带分母) valid字段缺 CAP合格宇宙不可按冻结口径构建 "
      "en=2026-12-15开盘未发生")
print("FORMAL formal_candidates=0 settled=0/30 unchanged formal_pass=0 trials_new_backtest=0 paper_only=1")
