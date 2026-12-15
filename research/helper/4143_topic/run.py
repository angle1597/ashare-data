#!/usr/bin/env python3
"""4143 buyback 排除2024后按年度/行业分层稳健性.
复用4121 events.csv完整事件口径(H20 n=1641,H60 n=1583): 公告后首交易日收盘入场,
持20/60日, excess_net05=gross-0.5%-同期主板elig等权对照. 不扫阈值,formal_pass=0.
行业: 本地已查文本源(4117 merged_fields,18w-work/data/meta.csv)无行业字段,
无PIT行业映射,行业分层标未核实不编造;只做年度可得部分.
"""
import pandas as pd, numpy as np
from pathlib import Path
ev=pd.read_csv(Path.home()/"workspace/4121_task/events.csv",dtype={'code':str},parse_dates=['announce_date','entry_date','exit_date'])
ev['year']=ev.announce_date.dt.year
ev['net05']=ev.gross_ret-0.005
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>1 and x.std(ddof=1)>0 else float('nan')
def show(tag,df):
    if len(df)==0: print(f"{tag} n=0"); return
    wk=df.groupby(df.entry_date.dt.to_period('W').astype(str)).excess_net05.mean()
    print(f"{tag} n={len(df)} weeks={len(wk)} net05_mean={df.net05.mean():.4f} net05_med={df.net05.median():.4f} "
          f"ctrl_mean={df.control_ew_ret.mean():.4f} excess_mean={df.excess_net05.mean():.4f} excess_med={df.excess_net05.median():.4f} "
          f"excess_p10={df.excess_net05.quantile(.1):.4f} excess_p90={df.excess_net05.quantile(.9):.4f} "
          f"win_excess={(df.excess_net05>0).mean():.4f} hit50_net={(df.net05>=0.5).mean():.4f} "
          f"weekly_t={tstat(wk):.4f} event_t={tstat(df.excess_net05):.4f} "
          f"excess025_mean={df.excess_net05.mean()+0.0025:.4f} excess100_mean={df.excess_net05.mean()-0.005:.4f}")
print(f"DATA events={len(ev)} announce {ev.announce_date.min().date()}..{ev.announce_date.max().date()} trials_new=0_descriptive_no_threshold_scan")
for h in (20,60):
    d=ev[ev.horizon==h]
    show(f"H{h} ALL",d); show(f"H{h} EX2024",d[d.year!=2024]); show(f"H{h} ONLY2024",d[d.year==2024])
    for y in sorted(d.year.unique()):
        if y!=2024: show(f"H{h} EX2024_year{y}",d[d.year==y])
    show(f"H{h} EX2024_seg2021-23",d[d.year<=2023]); show(f"H{h} EX2024_seg2025-26",d[d.year>=2025])
    ex=d[d.year!=2024]
    print(f"H{h} share2024_n={len(d[d.year==2024])/len(d):.4f} excess_sum_all={d.excess_net05.sum():.4f} excess_sum_ex2024={ex.excess_net05.sum():.4f} excess_sum_2024={d[d.year==2024].excess_net05.sum():.4f}")
print("INDUSTRY status=未核实 no PIT industry mapping in checked local text sources (merged_fields/meta.csv have no industry field); industry stratification not fabricated")
print("formal_pass=0 (descriptive robustness only, no threshold scan, not a buy signal)")
