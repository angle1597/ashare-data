#!/usr/bin/env python3
"""4144 premLT20排雷: 按市值三档分层看误杀率.
复用4121 events.csv口径, premLT20=premium<0.20(4066既有阈值,不扫).
市值=入场日收盘价(面板cache_full5_v2) x PIT totalShare(fin_bs中pubDate<=公告日的最新一期);
三档切点由premLT20唯一事件(announce_date,code)市值三分位定,同一事件H20/H60同档.
误杀率主定义=被排事件excess_net05>0占比(扣0.5%后仍跑赢同期elig等权对照);
另报net05>0占比与net05>=50%占比. formal_pass=0,只作排除描述.
"""
import pandas as pd, numpy as np
from pathlib import Path
W=Path.home()/"workspace"
ev=pd.read_csv(W/"4121_task/events.csv",dtype={'code':str},parse_dates=['announce_date','entry_date','exit_date'])
ev=ev[ev.premium<0.20].copy(); ev['net05']=ev.gross_ret-0.005
z=np.load(W/"18w-work/data/cache_full5_v2.npz",allow_pickle=False)
days=[str(x)[:10] for x in z['days']]; syms=[str(s) for s in z['syms']]; C=z['C']
didx={d:i for i,d in enumerate(days)}; sidx={s[2:]:j for j,s in enumerate(syms)}
fin=pd.read_csv(W/"18w-work/data/fin_bs.csv.gz",usecols=['code','pubDate','totalShare'],parse_dates=['pubDate'])
fin['code6']=fin.code.str[-6:]; fin=fin.dropna(subset=['totalShare']).sort_values('pubDate')
uniq=ev.drop_duplicates(['announce_date','code'])[['announce_date','entry_date','code']].copy()
m=pd.merge_asof(uniq.sort_values('announce_date'),fin[['pubDate','code6','totalShare']],
                left_on='announce_date',right_on='pubDate',left_by='code',right_by='code6',direction='backward')
m['close_entry']=[C[didx[str(d.date())],sidx[c]] if str(d.date()) in didx and c in sidx else np.nan
                  for d,c in zip(m.entry_date,m.code)]
m['mcap_yi']=m.close_entry*m.totalShare/1e8
ok=m.dropna(subset=['mcap_yi'])
q1,q2=ok.mcap_yi.quantile([1/3,2/3])
def tier(x): return 'T1_small' if x<=q1 else ('T2_mid' if x<=q2 else 'T3_large')
m['tier']=m.mcap_yi.apply(lambda x: tier(x) if np.isfinite(x) else 'NA')
print(f"DATA premLT20_rows={len(ev)} unique_events={len(uniq)} mcap_ok={len(ok)} mcap_missing={len(m)-len(ok)} "
      f"cut_yi q1={q1:.4f} q2={q2:.4f} mcap_yi_min={ok.mcap_yi.min():.4f} med={ok.mcap_yi.median():.4f} max={ok.mcap_yi.max():.4f}")
ev=ev.merge(m[['announce_date','code','mcap_yi','tier']],on=['announce_date','code'],how='left')
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>1 and x.std(ddof=1)>0 else float('nan')
def show(tag,df):
    if len(df)==0: print(f"{tag} n=0"); return
    wk=df.groupby(df.entry_date.dt.to_period('W').astype(str)).excess_net05.mean()
    print(f"{tag} n={len(df)} weeks={len(wk)} mcap_yi_med={df.mcap_yi.median():.4f} "
          f"miskill_excess_pos={(df.excess_net05>0).mean():.4f} miskill_net_pos={(df.net05>0).mean():.4f} "
          f"miskill_hit50={(df.net05>=0.5).mean():.4f} excess_mean={df.excess_net05.mean():.4f} excess_med={df.excess_net05.median():.4f} "
          f"net05_mean={df.net05.mean():.4f} ctrl_mean={df.control_ew_ret.mean():.4f} weekly_t={tstat(wk):.4f} event_t={tstat(df.excess_net05):.4f}")
for h in (20,60):
    d=ev[ev.horizon==h]
    show(f"H{h} premLT20_ALL",d)
    for t in ('T1_small','T2_mid','T3_large','NA'):
        if (d.tier==t).any(): show(f"H{h} {t}",d[d.tier==t])
print("NOTE tercile cuts from premLT20 unique events (descriptive, not threshold scan for selection); totalShare PIT by pubDate<=announce, price=entry close")
print("formal_pass=0 (exclusion descriptive only, complement premGE20 not a buy signal, no threshold scan)")
