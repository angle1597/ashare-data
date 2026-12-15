import pandas as pd, numpy as np
# 4718 top20席后310 vs非310分半年稳健(续4713): 2024/2025/2026各H1/H2同口径完整对照
# 只记录不追涨不作买信号 formal_pass=0 trial=0
# 口径复用4713/4708: gain10=close pct_change(10)按code行序; isST==0(点时,fail-closed缺失日无席);
# close>=3; 每日top20(gain10降序,code升序); 310清单4697 codes310.csv回溯套用(未核实);
# T+1行open买,T+10行close卖,净=exit/entry-1-成本; 封板未建模,停牌行序跳过,退市未核实;
# 310 close缩放污染未核实.
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
c310=pd.read_csv("/home/hatch/workspace/goals/goal-4/hidden_files/helper-0207-1216/4697_item/codes310.csv",dtype={"code":str})
codes310=set(c310.code.str.zfill(6))
df=pd.read_csv(p,usecols=["date","code","open","close","isST"],dtype={"code":str})
df["code"]=df.code.str.zfill(6); df["in310"]=df.code.isin(codes310); df["year"]=df.date.str[:4]
print(f"[funnel] rows={len(df)} codes={df.code.nunique()} dates={df.date.nunique()} {df.date.min()}..{df.date.max()} codes310={len(codes310)} isST1={int((df.isST==1).sum())} isST_NaN={int(df.isST.isna().sum())}")
nan_days=sorted(df[df.isST.isna()].date.unique()); print(f"[funnel] isST_NaN_days={len(nan_days)} {nan_days}")
df=df.sort_values(["code","date"]).reset_index(drop=True); g=df.groupby("code")
df["gain10"]=g.close.pct_change(10); df["entry_open"]=g.open.shift(-1); df["entry_date"]=g.date.shift(-1)
df["exit_close"]=g.close.shift(-10); df["exit_date"]=g.date.shift(-10); df["future_rows"]=g.cumcount(ascending=False)
base=df[df.gain10.notna()&(df.isST==0)&(~df.date.isin(nan_days))&(df.close>=3)].copy()
print(f"[funnel] pool={len(base)} pool_days={base.date.nunique()}")
top=base.sort_values(["date","gain10","code"],ascending=[True,False,True]).groupby("date").head(20).copy()
def welch(x,y):
    return (x.mean()-y.mean())/np.sqrt(x.var(ddof=1)/len(x)+y.var(ddof=1)/len(y))
def desc(label,s):
    net=s["net_0.005"]
    print(f"[dist_{label}] n={len(s)} codes={s.code.nunique()} days={s.date.nunique()} seat_range={s.date.min() if len(s) else 'NA'}..{s.date.max() if len(s) else 'NA'} "
      f"net0.5_mean={net.mean()*100:.4f}% net0.5_median={net.median()*100:.4f}% p10={net.quantile(.10)*100:.4f}% p90={net.quantile(.90)*100:.4f}% "
      f"win={(net>0).mean()*100:.4f}% hit50={(net>=.5).mean()*100:.4f}% hit_n={int((net>=.5).sum())} "
      f"mean_cost0.25={s['net_0.0025'].mean()*100:.4f}% mean_cost1={s['net_0.01'].mean()*100:.4f}% "
      f"term_median={1+net.median():.4f} term_p10={1+net.quantile(.10):.4f} term_p90={1+net.quantile(.90):.4f} gain10_mean={s.gain10.mean()*100:.4f}% gain10_median={s.gain10.median()*100:.4f}%")
    return net
# 4713已报均值差(pp,扣0.5%)
expected={"2024H1":-0.8970,"2024H2":-1.7922,"2025H1":3.4614,"2025H2":4.4662,"2026H1":8.3000,"2026H2":-1.1405}
for y in ("2024","2025","2026"):
    t=top[top.year==y].copy()
    print(f"[seats_{y}] seats={len(t)} days={t.date.nunique()} {t.date.min()}..{t.date.max()} seats310={int(t.in310.sum())} seats_non310={int((~t.in310).sum())}")
    t["incomplete"]=t.future_rows<10
    t["bad_price"]=(~t.incomplete)&(t.entry_open.isna()|t.exit_close.isna()|(t.entry_open<=0)|(t.exit_close<=0))
    print(f"[exclude_{y}] incomplete={int(t.incomplete.sum())} bad_price={int(t.bad_price.sum())} kept={int((~t.incomplete&~t.bad_price).sum())}")
    kept=t[~t.incomplete&~t.bad_price].copy(); kept["gross"]=kept.exit_close/kept.entry_open-1
    for c in (0.0025,0.005,0.01): kept[f"net_{c}"]=kept.gross-c
    kept["week"]=pd.to_datetime(kept.date).dt.strftime("%G-W%V")
    for seg,s in [(f"{y}H1",kept[kept.date<f"{y}-07-01"]),(f"{y}H2",kept[kept.date>=f"{y}-07-01"])]:
        print(f"[seg_{seg}] n={len(s)} days={s.date.nunique()} {s.date.min()}..{s.date.max()}")
        na=desc(f"{seg}_310",s[s.in310]); nb=desc(f"{seg}_non310",s[~s.in310]); desc(f"{seg}_all",s)
        diff=(na.mean()-nb.mean())*100
        print(f"[diff_{seg}] mean_pp={diff:.4f} median_pp={(na.median()-nb.median())*100:.4f} p10_pp={(na.quantile(.10)-nb.quantile(.10))*100:.4f} p90_pp={(na.quantile(.90)-nb.quantile(.90))*100:.4f} win_pp={((na>0).mean()-(nb>0).mean())*100:.4f} hit50_pp={((na>=.5).mean()-(nb>=.5).mean())*100:.4f} welch_t={welch(na,nb):.4f} (naive重叠未修正)")
        print(f"[check4713_{seg}] expected_mean_pp={expected[seg]:.4f} got={diff:.4f} absdiff={abs(diff-expected[seg]):.4f} match4dp={round(diff,4)==expected[seg]}")
        wk=s.groupby(["week","in310"])["net_0.005"].mean().unstack().dropna()
        if len(wk)>1:
            d=wk[True]-wk[False]; tw=d.mean()/(d.std(ddof=1)/np.sqrt(len(d)))
            print(f"[weekly_{seg}] weeks_both={len(wk)} weekly_mean310={wk[True].mean()*100:.4f}% weekly_mean_non310={wk[False].mean()*100:.4f}% weekly_diff_pp={d.mean()*100:.4f} weekly_t={tw:.4f} weeks310_better={int((d>0).sum())}/{len(d)}")
        else: print(f"[weekly_{seg}] weeks_both={len(wk)} t不适用")
print("[note] 310回溯清单+close缩放污染未核实; 只记录不追涨不作买信号")
print("[verdict] record only. formal_pass=0 trial=0")
