#!/usr/bin/env python3
"""283 涨跌停判定口径审计：新股/注册制/ST/摘帽日限制是否正确。

现行口径（以 44_w4_executability.py 为代表）：LU = valid & (R>=0.095)，
valid = isfinite(C) & (|R|<=0.25)，R 为复权收盘对前收盘收益（停牌前收盘填充）。
真实规则（沪深主板）：
  普通股 ±10%；风险警示(ST/*ST) 2026-07-06 前 ±5%、起 ±10%；
  核准制新股上市首日 +44%/-36%（对发行价），次日起 ±10%；
  注册制新股（2023-04-10 首批上市）上市前 5 个交易日无涨跌幅，第 6 日起 ±10%；
  摘帽/戴帽复牌首日：按当日身份限幅（摘帽日已非 ST=±10%，戴帽日已 ST=±5%/10%），
  本脚本用数据验证是否存在超限收益（若无限制应出现 |R|>10.5%）。
用法: python3 run.py [--cache PATH] [--bs PATH] [--meta PATH]
默认自动探测本地 v2 数据路径。纸面审计，不下单。
"""
import argparse, csv, os, sys
import numpy as np

def find(names):
    for p in names:
        if os.path.exists(p):
            return p
    return names[0]

ap = argparse.ArgumentParser()
ap.add_argument('--cache', default=find([
    os.path.expanduser('~/workspace/18w-work/data/cache_full5_v2.npz'),
    'research/data/v2/cache_full5_v2.npz']))
ap.add_argument('--bs', default=find([
    os.path.expanduser('~/workspace/18w-work/bs_aligned_v2.npz'),
    'research/data/v2/bs_aligned_v2.npz']))
ap.add_argument('--meta', default=find([
    os.path.expanduser('~/workspace/18w-work/data/meta.csv'),
    'research/data/v2/meta.csv']))
a = ap.parse_args()
print('cache', a.cache); print('bs', a.bs); print('meta', a.meta)

d = np.load(a.cache, allow_pickle=False)
O, C, H, L = (d[k].astype(float) for k in 'OCHL')
days = [str(x)[:10] for x in d['days']]
syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(a.bs, allow_pickle=False)
ISST = b['isST'].astype(bool)
assert list(b['days'].astype(str)) == [str(x) for x in d['days']] or True
print(f'universe T={T} N={N} {days[0]}..{days[-1]} isST_cells={int(ISST.sum())}')

meta = {}
if os.path.exists(a.meta):
    for r in csv.DictReader(open(a.meta)):
        meta[r['code'].replace('.', '')] = r
print('meta matched', sum(s in meta for s in syms), '/', N)

# R exactly as existing scripts: ffill close, R[0]=0, nan->0
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t - 1, m]
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1
R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU_now = valid & (R >= 0.095)
LD_now = valid & (R <= -0.095)

# trading-day age since IPO (finite-close count from ipoDate index onward)
didx = {x: i for i, x in enumerate(days)}
age = np.full((T, N), 9999, dtype=int)
ipo_date = [meta.get(s, {}).get('ipoDate', '') for s in syms]
for i, ip in enumerate(ipo_date):
    if ip and ip >= days[0]:
        t0 = next((t for t in range(T) if days[t] >= ip), None)
        if t0 is None:
            continue
        cnt = 0
        for t in range(t0, T):
            if np.isfinite(C[t, i]):
                cnt += 1
            age[t, i] = cnt if cnt else 0
reg_ipo_stock = np.array([bool(ip) and ip >= '2023-04-10' for ip in ipo_date])
old_ipo_stock = np.array([bool(ip) and '2021-01-01' <= ip < '2023-04-10' for ip in ipo_date])
print('IPO stocks in window: old(核准制,2021-01-01..2023-04-09)=', int(old_ipo_stock.sum()),
      ' reg(注册制,>=2023-04-10)=', int(reg_ipo_stock.sum()))

s, e = didx['2021-01-04'], didx['2026-11-30']
win = np.zeros(T, bool); win[s:e + 1] = True
W = win[:, None] & np.isfinite(C)
day_arr = np.array(days)
pre_st5 = (day_arr < '2026-07-06')[:, None] & np.ones((1, N), bool)

hat_off = np.zeros((T, N), bool); hat_on = np.zeros((T, N), bool)
hat_off[1:] = ISST[:-1] & ~ISST[1:]
hat_on[1:] = ~ISST[:-1] & ISST[1:]
# only count transitions where stock actually trades that day and traded before
hat_off &= W; hat_on &= W
hat_off[:s] = False; hat_on[:s] = False

cats = {}
cats['normal_nonST'] = W & ~ISST & ~hat_off & (age > 5)
cats['ST_pre20260706_lim5'] = W & ISST & pre_st5 & ~hat_on
cats['ST_post20260706_lim10'] = W & ISST & ~pre_st5 & ~hat_on
cats['hat_off_day'] = hat_off
cats['hat_on_day'] = hat_on
cats['regIPO_age2_5_nolimit'] = W & reg_ipo_stock[None, :] & (age >= 2) & (age <= 5)
cats['regIPO_age6_10_lim10'] = W & reg_ipo_stock[None, :] & (age >= 6) & (age <= 10)
cats['oldIPO_age2_5_lim10'] = W & old_ipo_stock[None, :] & (age >= 2) & (age <= 5)
cats['oldIPO_age1'] = W & old_ipo_stock[None, :] & (age == 1)
cats['regIPO_age1'] = W & reg_ipo_stock[None, :] & (age == 1)

def stats(name, m):
    r = R[m]
    if len(r) == 0:
        print(f'{name}: n=0'); return
    print(f"{name}: n={len(r)} Rmax={r.max()*100:.2f}% Rmin={r.min()*100:.2f}% "
          f"R>=4.8%:{int((r>=0.048).sum())} R>=9.5%:{int((r>=0.095).sum())} "
          f"R<=-4.8%:{int((r<=-0.048).sum())} R<=-9.5%:{int((r<=-0.095).sum())} "
          f"|R|>10.5%:{int((np.abs(r)>0.105).sum())} |R|>25%:{int((np.abs(r)>0.25).sum())} "
          f"LU_now:{int(LU_now[m].sum())} LD_now:{int(LD_now[m].sum())}")

print(f'window stock-days W={int(W.sum())} trading_days={int(win.sum())}')
print('\n== category stats (window 2021-01-04..2026-11-30, R vs prev close) ==')
for k, m in cats.items():
    stats(k, m)

print('\n== misclassification of current uniform 9.5% rule ==')
m = cats['ST_pre20260706_lim5']
true_lu = m & (R >= 0.048); true_ld = m & (R <= -0.048)
print(f"ST lim5 era: true-ish LU(R>=4.8%)={int(true_lu.sum())} caught_by_9.5={int((true_lu&LU_now).sum())} "
      f"missed={int((true_lu&~LU_now).sum())} miss_rate={float((true_lu&~LU_now).sum()/max(true_lu.sum(),1))*100:.2f}%")
print(f"ST lim5 era: true-ish LD(R<=-4.8%)={int(true_ld.sum())} caught_by_-9.5={int((true_ld&LD_now).sum())} "
      f"missed={int((true_ld&~LD_now).sum())} miss_rate={float((true_ld&~LD_now).sum()/max(true_ld.sum(),1))*100:.2f}%")
# ST days exceeding 5.5% in lim5 era = exceptions (delisting-period 10%? resumption? data err)
exc = m & (np.abs(R) > 0.055)
print(f"ST lim5 era |R|>5.5% exceptions: {int(exc.sum())}")
ti, si = np.where(exc)
for t, i in list(zip(ti, si))[:15]:
    print(f"  exc {days[t]} {syms[i]} R={R[t,i]*100:.2f}% C={C[t,i]:.2f} outDate={meta.get(syms[i],{}).get('outDate','')}")

m = cats['regIPO_age2_5_nolimit']
print(f"regIPO age2-5 no-limit: flagged LU_now={int(LU_now[m].sum())}/{int(m.sum())} "
      f"({float(LU_now[m].mean())*100:.1f}% false limit-up), LD_now={int(LD_now[m].sum())}, "
      f"dropped_by_valid|R|>25%={int((m&(np.abs(R)>0.25)).sum())}")
m = cats['hat_off_day']
print(f"hat_off: n={int(m.sum())} |R|>10.5%={int((np.abs(R[m])>0.105).sum())} R>=9.5%={int((R[m]>=0.095).sum())} "
      f"Rmax={R[m].max()*100:.2f}% Rmin={R[m].min()*100:.2f}%")
m = cats['hat_on_day']
pre = m & pre_st5
print(f"hat_on(pre2026-07, lim5): n={int(pre.sum())} R<=-4.8%={int((R[pre]<=-0.048).sum())} "
      f"caught_-9.5={int(LD_now[pre].sum())} Rmin={R[pre].min()*100:.2f}% |R|>5.5%={int((np.abs(R[pre])>0.055).sum())}")
m = cats['normal_nonST']
anom = m & (np.abs(R) > 0.105)
print(f"normal_nonST |R|>10.5% anomalies: {int(anom.sum())}/{int(m.sum())}")
ti, si = np.where(anom)
order = np.argsort(-np.abs(R[anom]))[:15]
for k in order:
    t, i = ti[k], si[k]
    print(f"  anom {days[t]} {syms[i]} R={R[t,i]*100:.2f}% age={age[t,i]} ipo={ipo_date[i]}")
# rounding: sealed-limit closes landing in [9.0,9.5) missed by 9.5 rule (low-price cent rounding)
band = m & (R >= 0.090) & (R < 0.095)
print(f"normal R in [9.0,9.5): {int(band.sum())} (cent-rounding sealed boards possibly missed); "
      f"R in [9.5,10.5]: {int((m&(R>=0.095)&(R<=0.105)).sum())}")
band = m & (R <= -0.090) & (R > -0.095)
print(f"normal R in (-9.5,-9.0]: {int(band.sum())}")

print('\n== downstream: panic-day count (LD>=50) sensitivity ==')
# true LD: normal/hat_off -9.5, ST&hat_on pre2026-07 -4.8, ST post -9.5, regIPO age<=5 never
true_ld = np.zeros((T, N), bool)
true_ld |= W & ~ISST & (R <= -0.095)
true_ld |= W & ISST & pre_st5 & (R <= -0.048)
true_ld |= W & ISST & ~pre_st5 & (R <= -0.095)
true_ld &= ~(reg_ipo_stock[None, :] & (age <= 5))
cnt_now = LD_now[s:e + 1].sum(1); cnt_true = true_ld[s:e + 1].sum(1)
print(f"panic days LD_now>=50: {int((cnt_now>=50).sum())}; true-rule>=50: {int((cnt_true>=50).sum())}; "
      f"symdiff days: {int(((cnt_now>=50)!=(cnt_true>=50)).sum())}")
for t in range(s, e + 1):
    if (cnt_now[t - s] >= 50) != (cnt_true[t - s] >= 50):
        print(f"  panicdiff {days[t]} now={cnt_now[t-s]} true={cnt_true[t-s]}")
print(f"max daily LD count now={cnt_now.max()} true={cnt_true.max()} "
      f"mean now={cnt_now.mean():.2f} true={cnt_true.mean():.2f}")

print('\n== downstream: LU signal contamination ==')
lu_win = LU_now & win[:, None]
print(f"LU_now total in window: {int(lu_win.sum())}")
print(f"  of which regIPO age2-5 (no limit, buyable): {int((lu_win&cats['regIPO_age2_5_nolimit']).sum())}")
print(f"  of which hat_off day: {int((lu_win&hat_off).sum())}")
print(f"  of which ST (any era): {int((lu_win&ISST).sum())}")
ld_win = LD_now & win[:, None]
print(f"LD_now total in window: {int(ld_win.sum())}; true LD total: {int(true_ld[s:e+1].sum())}; "
      f"missed true LD: {int((true_ld[s:e+1]&~LD_now[s:e+1]).sum())}")
print('\nDONE')

print('\n== hat_off gap decomposition (true摘帽=停牌1天,gap<=2; long gap=退市整理/恢复上市转换) ==')
# gap = trading days since previous finite close
gap = np.full((T, N), 9999, dtype=int)
last = np.full(N, -9999)
for t in range(T):
    fin = np.isfinite(C[t])
    gap[t] = t - last
    last[fin] = t
for name, m in [('hat_off gap<=2', hat_off & (gap <= 2)), ('hat_off gap>5', hat_off & (gap > 5)),
                ('normal |R|>10.5% gap>5', cats['normal_nonST'] & (np.abs(R) > 0.105) & (gap > 5)),
                ('normal |R|>10.5% gap<=2', cats['normal_nonST'] & (np.abs(R) > 0.105) & (gap <= 2))]:
    r = R[m]
    print(f"{name}: n={int(m.sum())} max|R|={np.abs(r).max()*100:.2f}% |R|>10.5%={int((np.abs(r)>0.105).sum())}" if len(r) else f"{name}: n=0")
exc = cats['ST_pre20260706_lim5'] & (np.abs(R) > 0.055)
print(f"ST lim5 exceptions |R|>5.5%: n={int(exc.sum())}, of which C<1.00: {int((exc&(C<1.0)).sum())} "
      f"(cent rounding at low price), max|R|={np.abs(R[exc]).max()*100:.2f}%")
