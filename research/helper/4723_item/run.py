import pandas as pd, numpy as np
# 4723 top20 2026H1周差集中度(续4718): 周t=3.5355的周差分布/占优周贡献/去最大周敏感
# 只记录不追涨不作买信号 formal_pass=0 trial=0
# 口径复用4718/4713: gain10=close pct_change(10)按code行序; isST==0(点时,fail-closed缺失日无席);
# close>=3; 每日top20(gain10降序,code升序); 310清单4697 codes310.csv回溯套用(未核实);
# T+1行open买,T+10行close卖,净=exit/entry-1-成本; 封板未建模,停牌行序跳过,退市未核实;
# 310 close缩放污染未核实. 周=席位日ISO周(%G-W%V),周差=当周310席均值-非310席均值(扣0.5%,成本平移两组差不变).
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
c310=pd.read_csv("/home/hatch/workspace/goals/goal-4/hidden_files/helper-0207-1216/4697_item/codes310.csv",dtype={"code":str})
codes310=set(c310.code.str.zfill(6))
df=pd.read_csv(p,usecols=["date","code","open","close","isST"],dtype={"code":str})
df["code"]=df.code.str.zfill(6); df["in310"]=df.code.isin(codes310)
print(f"[funnel] rows={len(df)} codes={df.code.nunique()} dates={df.date.nunique()} {df.date.min()}..{df.date.max()} codes310={len(codes310)} isST1={int((df.isST==1).sum())} isST_NaN={int(df.isST.isna().sum())}")
nan_days=sorted(df[df.isST.isna()].date.unique()); print(f"[funnel] isST_NaN_days={len(nan_days)} {nan_days}")
df=df.sort_values(["code","date"]).reset_index(drop=True); g=df.groupby("code")
df["gain10"]=g.close.pct_change(10); df["entry_open"]=g.open.shift(-1)
df["exit_close"]=g.close.shift(-10); df["future_rows"]=g.cumcount(ascending=False)
base=df[df.gain10.notna()&(df.isST==0)&(~df.date.isin(nan_days))&(df.close>=3)].copy()
print(f"[funnel] pool={len(base)} pool_days={base.date.nunique()}")
top=base.sort_values(["date","gain10","code"],ascending=[True,False,True]).groupby("date").head(20).copy()
t=top[(top.date>="2026-01-01")&(top.date<"2026-07-01")].copy()
t["incomplete"]=t.future_rows<10
t["bad_price"]=(~t.incomplete)&(t.entry_open.isna()|t.exit_close.isna()|(t.entry_open<=0)|(t.exit_close<=0))
print(f"[seats_2026H1] seats={len(t)} days={t.date.nunique()} {t.date.min()}..{t.date.max()} seats310={int(t.in310.sum())} seats_non310={int((~t.in310).sum())} incomplete={int(t.incomplete.sum())} bad_price={int(t.bad_price.sum())}")
s=t[~t.incomplete&~t.bad_price].copy(); s["gross"]=s.exit_close/s.entry_open-1
for c in (0.0025,0.005,0.01): s[f"net_{c}"]=s.gross-c
s["week"]=pd.to_datetime(s.date).dt.strftime("%G-W%V")
for lab,sub in [("310",s[s.in310]),("non310",s[~s.in310]),("all",s)]:
    net=sub["net_0.005"]
    print(f"[dist_{lab}] n={len(sub)} codes={sub.code.nunique()} days={sub.date.nunique()} mean0.5={net.mean()*100:.4f}% median={net.median()*100:.4f}% p10={net.quantile(.10)*100:.4f}% p90={net.quantile(.90)*100:.4f}% win={(net>0).mean()*100:.4f}% hit50={(net>=.5).mean()*100:.4f}% hit_n={int((net>=.5).sum())} mean_cost0.25={sub['net_0.0025'].mean()*100:.4f}% mean_cost1={sub['net_0.01'].mean()*100:.4f}% term_median={1+net.median():.4f} term_p10={1+net.quantile(.10):.4f} term_p90={1+net.quantile(.90):.4f} gain10_mean={sub.gain10.mean()*100:.4f}%")
na,nb=s[s.in310]["net_0.005"],s[~s.in310]["net_0.005"]
welch=(na.mean()-nb.mean())/np.sqrt(na.var(ddof=1)/len(na)+nb.var(ddof=1)/len(nb))
print(f"[diff_seat] mean_pp={(na.mean()-nb.mean())*100:.4f} median_pp={(na.median()-nb.median())*100:.4f} welch_t={welch:.4f} (naive重叠未修正) expected4718_mean_pp=8.3000 match4dp={round((na.mean()-nb.mean())*100,4)==8.3000}")

# 逐周表: 仅两组均有席的周(同4718)
rows=[]
for wk,sub in s.groupby("week"):
    a,b=sub[sub.in310],sub[~sub.in310]
    if len(a)==0 or len(b)==0:
        print(f"[week_excluded] {wk} n310={len(a)} n_non310={len(b)}")
        continue
    rows.append(dict(week=wk,dmin=sub.date.min(),dmax=sub.date.max(),days=sub.date.nunique(),
        n310=len(a),n_non=len(b),m310=a["net_0.005"].mean()*100,m_non=b["net_0.005"].mean()*100,
        diff=(a["net_0.005"].mean()-b["net_0.005"].mean())*100))
w=pd.DataFrame(rows).sort_values("week").reset_index(drop=True)
d=w["diff"]; total=d.sum(); pos=d[d>0]; neg=d[d<0]
w["share_net_sum_pct"]=d/total*100
w["share_pos_sum_pct"]=np.where(d>0,d/pos.sum()*100,np.nan)
def tstat(x):
    x=pd.Series(x).dropna()
    return x.mean()/(x.std(ddof=1)/np.sqrt(len(x))) if len(x)>1 and x.std(ddof=1)>0 else np.nan
print(f"[weekly] weeks_both={len(w)} weekly_mean310={w.m310.mean():.4f}% weekly_mean_non310={w.m_non.mean():.4f}% weekly_diff_pp={d.mean():.4f} weekly_t={tstat(d):.4f} weeks310_better={int((d>0).sum())}/{len(d)} expected4718_diff=7.4249 t=3.5355 match={round(d.mean(),4)==7.4249 and round(tstat(d),4)==3.5355}")
for _,r in w.iterrows():
    print(f"[week] {r.week} {r.dmin}..{r.dmax} days={int(r.days)} n310={int(r.n310)} n_non310={int(r.n_non)} mean310={r.m310:.4f}% mean_non310={r.m_non:.4f}% diff_pp={r['diff']:.4f} share_net_sum={r.share_net_sum_pct:.4f}% share_pos_sum={r.share_pos_sum_pct:.4f}%" if r['diff']>0 else
          f"[week] {r.week} {r.dmin}..{r.dmax} days={int(r.days)} n310={int(r.n310)} n_non310={int(r.n_non)} mean310={r.m310:.4f}% mean_non310={r.m_non:.4f}% diff_pp={r['diff']:.4f} share_net_sum={r.share_net_sum_pct:.4f}% share_pos_sum=NA")
print(f"[wdist] n_weeks={len(d)} mean_pp={d.mean():.4f} median_pp={d.median():.4f} sd_pp={d.std(ddof=1):.4f} min_pp={d.min():.4f} p10_pp={d.quantile(.10):.4f} p25_pp={d.quantile(.25):.4f} p75_pp={d.quantile(.75):.4f} p90_pp={d.quantile(.90):.4f} max_pp={d.max():.4f}")
print(f"[wdist] pos_weeks={len(pos)}/{len(d)} pos_share={len(pos)/len(d)*100:.4f}% neg_weeks={len(neg)}/{len(d)} zero_weeks={int((d==0).sum())} sum_pp={total:.4f} sum_pos_pp={pos.sum():.4f} sum_neg_pp={neg.sum():.4f} pos_mean_pp={pos.mean():.4f} neg_mean_pp={neg.mean():.4f}")
print(f"[wdist] n310_per_week min={int(w.n310.min())} median={w.n310.median():.4f} max={int(w.n310.max())}; n_non310_per_week min={int(w.n_non.min())} median={w.n_non.median():.4f} max={int(w.n_non.max())}")
ws=w.sort_values("diff",ascending=False).reset_index(drop=True)
for k in (1,2,3,4,5,8,10):
    topk=ws.head(k)
    print(f"[conc_top{k}] weeks={','.join(topk.week)} sum_pp={topk['diff'].sum():.4f} share_net_sum={topk['diff'].sum()/total*100:.4f}% share_pos_sum={topk['diff'].sum()/pos.sum()*100:.4f}%")
for k in (1,2,3):
    botk=ws.tail(k)
    print(f"[conc_bottom{k}] weeks={','.join(botk.week)} sum_pp={botk['diff'].sum():.4f} share_net_sum={botk['diff'].sum()/total*100:.4f}%")
# 去周敏感: 去最大/前2/前3/最小/最大+最小, 及逐一留一(LOO)
def sens(label,keep):
    x=w.loc[keep,"diff"]
    print(f"[sens_{label}] weeks_kept={len(x)} dropped={','.join(w.loc[~keep,'week']) if (~keep).any() else 'none'} mean_pp={x.mean():.4f} median_pp={x.median():.4f} sd_pp={x.std(ddof=1):.4f} t={tstat(x):.4f} pos={int((x>0).sum())}/{len(x)}")
sens("all",pd.Series(True,index=w.index))
sens("drop_max1",~w.week.isin(ws.head(1).week))
sens("drop_top2",~w.week.isin(ws.head(2).week))
sens("drop_top3",~w.week.isin(ws.head(3).week))
sens("drop_top5",~w.week.isin(ws.head(5).week))
sens("drop_cluster_W13_W16",~w.week.isin(["2026-W13","2026-W14","2026-W15","2026-W16"]))
sens("drop_min1",~w.week.isin(ws.tail(1).week))
sens("drop_max_min",~w.week.isin(list(ws.head(1).week)+list(ws.tail(1).week)))
loo=[]
for i,r in w.iterrows():
    x=d.drop(index=i); loo.append((r.week,x.mean(),tstat(x)))
loo_df=pd.DataFrame(loo,columns=["dropped","mean_pp","t"])
print(f"[loo] t_min={loo_df.t.min():.4f} drop={loo_df.loc[loo_df.t.idxmin(),'dropped']} t_max={loo_df.t.max():.4f} drop={loo_df.loc[loo_df.t.idxmax(),'dropped']} mean_range={loo_df.mean_pp.min():.4f}..{loo_df.mean_pp.max():.4f}pp")
# 两段: H1内Q1(席位日<04-01)/Q2, 按周归属以周内首席位日计(跨季周整周归一侧, 见周表日期)
for lab,sub in [("2026Q1",w[w.dmin<"2026-04-01"]),("2026Q2",w[w.dmin>="2026-04-01"])]:
    x=sub["diff"]
    print(f"[half_{lab}] weeks={len(x)} {sub.week.min()}..{sub.week.max()} mean_pp={x.mean():.4f} median_pp={x.median():.4f} sd_pp={x.std(ddof=1):.4f} t={tstat(x):.4f} pos={int((x>0).sum())}/{len(x)} sum_pp={x.sum():.4f} share_net_sum={x.sum()/total*100:.4f}%")
print("[note] 10日持有跨周重叠/同码重复未修正,周t为naive; 310回溯清单+close缩放污染未核实; 只记录不追涨不作买信号")
print("[verdict] record only, not a passing candidate, no split-half run. formal_pass=0 trial=0")
