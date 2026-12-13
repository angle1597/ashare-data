#!/usr/bin/env python3
"""2085 纸面跟踪汇总: 对账本地已有09:32/纸面记录, 不编造信号, 不调参.
trials=1 (纯对账汇总, 零参数扫描). 成本口径: 净收益=毛收益-往返成本(近似).
"""
import os, numpy as np, pandas as pd
W=os.path.expanduser('~/workspace')
def p(*a): return os.path.join(W,*a)
print('TRIALS2085 trials=1 纯对账零调参零扫描')
# --- 记录盘点 ---
inv=['goals/goal-4/hidden_files/daily-pick-log.md','daily-pick-2026-12-11-forced.md',
 'daily-pick-2026-12-11-preliminary.md','paper-track-round10.md',
 'helper947/paper_log_recon_20261201_1211.csv','helper763/paper_log.csv',
 'proactivity/monday-forced-pick-preview-20261214.md']
for f in inv:
    fp=p(f); print(f'INV2085 {f} exists={os.path.exists(fp)} bytes={os.path.getsize(fp) if os.path.exists(fp) else -1}')
print(f'INV2085 bs_aligned_v2.npz exists={os.path.exists(p("18w-work/data/bs_aligned_v2.npz"))} (题面路径缺失; 实际用18w-work/bs_aligned.npz+data-3y csv延至12-11)')
d=np.load(p('18w-work/data/cache_full5_v2.npz'),allow_pickle=True)
print(f'PANEL2085 cache_full5_v2 C{d["C"].shape} days {d["days"][0]}..{d["days"][-1]} syms={len(d["syms"])}')
b=np.load(p('18w-work/bs_aligned.npz'),allow_pickle=True)
print(f'PANEL2085 bs_aligned isST{b["isST"].shape} days {b["days"][0]}..{b["days"][-1]}')
df=pd.read_csv(p('data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'),
               usecols=['date','symbol','open','high','low','close','prev_close','isST','source'],dtype={'symbol':str})
print(f'DATA3Y2085 rows={len(df)} {df.date.min()}..{df.date.max()} syms={df.symbol.nunique()} sina段isST缺失行={int(df[df.source=="sina_kline"].isST.isna().sum())}')
meta=pd.read_csv(p('18w-work/data/meta.csv')); name={r.code.replace('.',''):r.name for r in meta.itertuples()}
def row(sym,date):
    r=df[(df.symbol==sym)&(df.date==date)]
    return None if r.empty else r.iloc[0]
def stats(tag,rets):
    r=np.array(rets,float)
    for c in (0.0025,0.005,0.01):
        net=r-c
        print(f'{tag} cost={c:.4f} n={len(r)} mean_net={net.mean():.6f} median_net={np.median(net):.6f} hit_net={np.mean(net>0):.4f} min_net={net.min():.6f} max_net={net.max():.6f}')
    print(f'{tag} gross mean={r.mean():.6f} median={np.median(r):.6f} hit_gross={np.mean(r>0):.4f}')

# --- A: 正式09:32信号 (daily-pick-log唯一一条已发邮件信号) ---
# 2026-12-11 证通电子 sz002197 强制票, 开盘买入价带10.31-12.44, 回撤3%/最长10日, 1万纸面
r=row('sz002197','2026-12-11'); prev=row('sz002197','2026-12-10')
op,cl,hi=float(r.open),float(r.close),float(r.high)
shares=int(10000/op//100)*100; invested=shares*op; cash=10000-invested
gross=cl/op-1
print(f'A0932 signal=2026-12-11 sym=sz002197 name={name.get("sz002197")} type=强制票(非主线) prev_close={float(prev.close):.2f} open={op:.2f} in_band_10.31_12.44={10.31<=op<=12.44} open_chg_vs_prev={op/float(prev.close)-1:.6f} sealed_lu_open={op/float(prev.close)-1>=0.095}')
print(f'A0932 shares={shares} invested={invested:.2f} cash={cash:.2f} close_1211={cl:.2f} high_1211={hi:.2f} gross_mark={gross:.6f} close_vs_high={cl/hi-1:.6f} note=T+1最早2026-12-14才可卖,入场日回撤规则不可执行;实际成交价未核实(按开盘价模拟)')
for c in (0.0025,0.005,0.01):
    nav=(cash+invested*(1+gross-c))/10000
    print(f'A0932 cost={c:.4f} net_mark={gross-c:.6f} nav_mark={nav:.6f} hit_net={gross-c>0}')
print('A0932 closed=0 open=1 hit_closed=未核实(无已平仓) 12-12/12-13非交易日无信号; 12-14电科网安仅预演未发,不计入')

# --- B: 冷门62/63首批纸面 (信号12-08, 入场12-09收盘, 计划卖12-23, 8槽) ---
rets=[]
for sym,entry in [('sz001234',19.72),('sz002999',5.11)]:
    e=row(sym,'2026-12-09'); m10=row(sym,'2026-12-10'); m11=row(sym,'2026-12-11')
    g=float(m11.close)/entry-1; rets.append(g)
    print(f'BCOLD sym={sym} name={name.get(sym)} entry_1209_close_record={entry:.2f} verify_close={float(e.close):.2f} mark_1210={float(m10.close):.2f} ret_1210={float(m10.close)/entry-1:.6f} mark_1211={float(m11.close):.2f} gross_mark={g:.6f} planned_sell=2026-12-23 status=open')
stats('BCOLD',rets)
for c in (0.0025,0.005,0.01):
    nav=1+(sum(rets)-2*c)/8
    print(f'BCOLD cost={c:.4f} nav8slot_mark={nav:.6f} (2槽持仓6槽现金,成本按 eventual往返预扣)')
print('BCOLD closed=0 open=2 hit_mark_gross=2/2')

# --- C: 947对账行 (明确非正式纸面信号, DRAFT) ---
rec=pd.read_csv(p('helper947/paper_log_recon_20261201_1211.csv'),dtype=str)
sig=rec[rec.row_type=='SIGNAL']; nosig=rec[rec.row_type=='NO_SIGNAL_DAY']
print(f'CRECON rows={len(rec)} signal={len(sig)} no_signal_day={len(nosig)} signal_days={sorted(sig.signal_date.unique())}')
rets=[]; pending=0; mismatch=0
for _,x in sig.iterrows():
    try: eo=float(x.assumed_exec_open)
    except Exception: eo=np.nan
    if not np.isfinite(eo):
        pending+=1; print(f'CRECON {x.signal_date} {x.sym} {name.get(x.sym,"?")} exec=pending(次日面板外/未到)'); continue
    v=row(x.sym,x.assumed_exec_date); m=row(x.sym,'2026-12-11')
    ok = v is not None and abs(float(v.open)-eo)<1e-9
    mismatch += (not ok)
    g=float(m.close)/eo-1; rets.append(g)
    print(f'CRECON {x.signal_date} {x.sym} {name.get(x.sym,"?")} exec={x.assumed_exec_date}@{eo:.2f} verify_open_match={ok} mark_1211={float(m.close):.2f} gross_mark={g:.6f}')
for sym in ['sh603378','sz002743','sz002816']:
    r8=row(sym,'2026-12-08')
    print(f'CRECON_ST sym={sym} name={name.get(sym)} isST_2026-12-08={float(r8.isST):.0f} note=延段12-09~11isST占位False误纳,12-10/11信号资格无效')
print(f'CRECON exec_filled={len(rets)} pending={pending} open_mismatch={mismatch} note=含同股重复信号/槽位未核实,非组合净值')
stats('CRECON',rets)

# --- D: 763 W4纸面日志 (非09:32选股, 单独账) ---
w=pd.read_csv(p('helper763/paper_log.csv'))
print(f'DW4 rows={len(w)} signal_days={w.signal_date.nunique()} {w.signal_date.min()}..{w.signal_date.max()} status={dict(w.status.value_counts())}')
comp=w[w.status=='completed_sim']; g=comp.gross_ret_pct.values/100
stats('DW4',g)
print(f'DW4 in_band={int(w.in_band_3_4pct.sum())} band_rate={w.in_band_3_4pct.mean():.6f} actual_prices=未核实(全列)')

# --- 对照预期 (引已有文件, 本项不复算回测) ---
print('EXPECT2085 强制票历史: 上周前30本周-2.08%/周(daily-pick-log/forced稿引); 本笔浮盈为1笔未平仓,不可比')
print('EXPECT2085 冷门62定稿: 0.5%成本终值中位2.535x/回撤-21.6%/两段1.175,2.247/周t=1.11不显著(helper63引62); 纸面2笔未平仓,样本不足')
print('EXPECT2085 947锚回测: 0.5%终值中位2.5678(helper947); 对账信号非正式/DRAFT,不可当样本外净值')
print('EXPECT2085 R3已作废(重建中位1.230x五线全不过,daily-pick-log); W4近窗见DW4,历史口径未在本项复算=未核实')
print('SUM2085 formal_0932_closed=0 formal_0932_open=1 cold_open=2 recon_marked=9 w4_completed_sim=23 conclusion=样本严重不足,无已平仓正式09:32样本,命中率/累计净值不可判定,不宣称过线')
