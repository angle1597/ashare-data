import pandas as pd, numpy as np
# 4728 top20 2026H1 W13-W16簇席位构成(续4723): 簇内310/非310席数、重复码与单码贡献
# 只记录不追涨不作买信号 formal_pass=0 trial=0
# 口径复用4723/4718: gain10=close pct_change(10)按code行序; isST==0(点时,fail-closed缺失日无席);
# close>=3; 每日top20(gain10降序,code升序); 310清单4697 codes310.csv回溯套用(未核实);
# T+1行open买,T+10行close卖,净=exit/entry-1-成本(主0.5%); 封板未建模,停牌行序跳过,退市未核实;
# 310 close缩放污染未核实. 周=席位日ISO周(%G-W%V),周差=当周310席均值-非310席均值.
# 单码贡献(主口径,加性): contrib_pp = sum_该码席位 sign*net*100/n_所在组当周席数
#   sign: 310为+1,非310为-1; 全部码contrib之和 = W13-W16周差和(4723: +104.9739pp).
# 310码另给excess_pp = sum (net-当周非310均值)*100/n310当周, 310码excess之和亦=周差和.
CLUSTER=["2026-W13","2026-W14","2026-W15","2026-W16"]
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
top["week"]=pd.to_datetime(top.date).dt.strftime("%G-W%V")
t=top[top.week.isin(CLUSTER)].copy()
t["incomplete"]=t.future_rows<10
t["bad_price"]=(~t.incomplete)&(t.entry_open.isna()|t.exit_close.isna()|(t.entry_open<=0)|(t.exit_close<=0))
print(f"[cluster_seats] seats={len(t)} days={t.date.nunique()} {t.date.min()}..{t.date.max()} seats310={int(t.in310.sum())} seats_non310={int((~t.in310).sum())} incomplete={int(t.incomplete.sum())} bad_price={int(t.bad_price.sum())}")
s=t[~t.incomplete&~t.bad_price].copy(); s["gross"]=s.exit_close/s.entry_open-1
for c in (0.0025,0.005,0.01): s[f"net_{c}"]=s.gross-c
s["net"]=s["net_0.005"]
print(f"[cluster] retained={len(s)} days={s.date.nunique()} {s.date.min()}..{s.date.max()} n310={int(s.in310.sum())} n_non310={int((~s.in310).sum())} codes310_distinct={s[s.in310].code.nunique()} codes_non310_distinct={s[~s.in310].code.nunique()} codes_all_distinct={s.code.nunique()} share310_seats={s.in310.mean()*100:.4f}%")
for lab,sub in [("310",s[s.in310]),("non310",s[~s.in310]),("all",s)]:
    net=sub["net"]
    print(f"[dist_{lab}] n={len(sub)} codes={sub.code.nunique()} days={sub.date.nunique()} mean0.5={net.mean()*100:.4f}% median={net.median()*100:.4f}% p10={net.quantile(.10)*100:.4f}% p90={net.quantile(.90)*100:.4f}% win={(net>0).mean()*100:.4f}% hit50={(net>=.5).mean()*100:.4f}% hit_n={int((net>=.5).sum())} mean_cost0.25={sub['net_0.0025'].mean()*100:.4f}% mean_cost1={sub['net_0.01'].mean()*100:.4f}% term_median={1+net.median():.4f} term_p10={1+net.quantile(.10):.4f} term_p90={1+net.quantile(.90):.4f} gain10_mean={sub.gain10.mean()*100:.4f}%")
na,nb=s[s.in310]["net"],s[~s.in310]["net"]
welch=(na.mean()-nb.mean())/np.sqrt(na.var(ddof=1)/len(na)+nb.var(ddof=1)/len(nb))
print(f"[diff_seat_cluster] mean_pp={(na.mean()-nb.mean())*100:.4f} median_pp={(na.median()-nb.median())*100:.4f} welch_t={welch:.4f} (naive重叠/同码重复未修正)")

# 逐周表
def weekly(sub):
    rows=[]
    for wk in CLUSTER:
        u=sub[sub.week==wk]; a,b=u[u.in310],u[~u.in310]
        if len(a)==0 or len(b)==0: continue
        rows.append(dict(week=wk,dmin=u.date.min(),dmax=u.date.max(),days=u.date.nunique(),
            n310=len(a),n_non=len(b),codes310=a.code.nunique(),codes_non=b.code.nunique(),
            m310=a.net.mean()*100,m_non=b.net.mean()*100,diff=(a.net.mean()-b.net.mean())*100))
    return pd.DataFrame(rows)
w=weekly(s); d=w["diff"]; dsum=d.sum()
def tstat(x):
    x=pd.Series(x).dropna()
    return x.mean()/(x.std(ddof=1)/np.sqrt(len(x))) if len(x)>1 and x.std(ddof=1)>0 else np.nan
print(f"[weekly_cluster] weeks={len(w)} diff_sum_pp={dsum:.4f} diff_mean_pp={d.mean():.4f} diff_median_pp={d.median():.4f} sd_pp={d.std(ddof=1):.4f} t_naive_n4={tstat(d):.4f} pos={int((d>0).sum())}/{len(d)} expected4723_sum_pp=104.9739 match4dp={round(dsum,4)==104.9739}")
for _,r in w.iterrows():
    u=s[s.week==r.week]
    rep310=u[u.in310].code.value_counts(); repnon=u[~u.in310].code.value_counts()
    print(f"[week] {r.week} {r.dmin}..{r.dmax} days={int(r.days)} n310={int(r.n310)} n_non310={int(r.n_non)} codes310={int(r.codes310)} codes_non310={int(r.codes_non)} share310={r.n310/(r.n310+r.n_non)*100:.4f}% mean310={r.m310:.4f}% mean_non310={r.m_non:.4f}% diff_pp={r['diff']:.4f} share_cluster_diff_sum={r['diff']/dsum*100:.4f}% repeat310_codes_ge2={int((rep310>=2).sum())} repeat_non310_codes_ge2={int((repnon>=2).sum())} max_seats_one_code310={int(rep310.max())} max_seats_one_code_non310={int(repnon.max())}")
    lst=",".join(f"{c}:{n}" for c,n in sorted(rep310.items(),key=lambda kv:(-kv[1],kv[0])))
    print(f"[week310codes] {r.week} {lst}")
    lstn=",".join(f"{c}:{n}" for c,n in sorted(repnon[repnon>=2].items(),key=lambda kv:(-kv[1],kv[0])))
    print(f"[week_non310_repeat_ge2] {r.week} {lstn if lstn else 'none'}")
for lab,subw in [("W13_W14",w[w.week.isin(CLUSTER[:2])]),("W15_W16",w[w.week.isin(CLUSTER[2:])])]:
    u=s[s.week.isin(subw.week)]
    print(f"[half_{lab}] weeks={len(subw)} seats={len(u)} n310={int(u.in310.sum())} n_non310={int((~u.in310).sum())} codes310={u[u.in310].code.nunique()} codes_non310={u[~u.in310].code.nunique()} diff_sum_pp={subw['diff'].sum():.4f} diff_mean_pp={subw['diff'].mean():.4f} share_cluster_diff_sum={subw['diff'].sum()/dsum*100:.4f}% seat_mean310={u[u.in310].net.mean()*100:.4f}% seat_mean_non310={u[~u.in310].net.mean()*100:.4f}% seat_diff_pp={(u[u.in310].net.mean()-u[~u.in310].net.mean())*100:.4f}")

# 单码贡献: 先给每席权重
wk_n=s.groupby(["week","in310"]).size().rename("n_group_week").reset_index()
wk_mean=s.groupby(["week","in310"]).net.mean().rename("mean_group_week").reset_index()
s=s.merge(wk_n,on=["week","in310"],how="left").merge(wk_mean,on=["week","in310"],how="left")
non_mean=s[~s.in310].groupby("week").net.mean().rename("mean_non_week").reset_index()
s=s.merge(non_mean,on="week",how="left")
s["contrib_pp"]=np.where(s.in310,1,-1)*s.net*100/s.n_group_week
s["excess310_pp"]=np.where(s.in310,(s.net-s.mean_non_week)*100/s.n_group_week,np.nan)
print(f"[contrib_check] sum_all_codes_pp={s.contrib_pp.sum():.4f} diff_sum_pp={dsum:.4f} diff_check={s.contrib_pp.sum()-dsum:.6f} sum310_contrib_pp={s[s.in310].contrib_pp.sum():.4f} sum_non310_contrib_pp={s[~s.in310].contrib_pp.sum():.4f} sum310_excess_pp={s[s.in310].excess310_pp.sum():.4f}")

def code_table(sub):
    rows=[]
    for code,u in sub.groupby("code"):
        rows.append(dict(code=code,in310=bool(u.in310.iloc[0]),seats=len(u),n_weeks=u.week.nunique(),
            weeks="+".join(sorted(u.week.unique())),dates="+".join(sorted(u.date)),
            mean_net=u.net.mean()*100,sum_net=u.net.sum()*100,median_net=u.net.median()*100,
            contrib=u.contrib_pp.sum(),excess=u.excess310_pp.sum() if u.in310.iloc[0] else np.nan,
            gain10_mean=u.gain10.mean()*100))
    return pd.DataFrame(rows)
ct=code_table(s); c310t=ct[ct.in310].sort_values(["contrib","code"],ascending=[False,True]).reset_index(drop=True)
cnont=ct[~ct.in310].sort_values(["contrib","code"],ascending=[False,True]).reset_index(drop=True)
call=ct.sort_values(["contrib","code"],ascending=[False,True]).reset_index(drop=True)

# 重复码构成
for lab,sub,tab in [("310",s[s.in310],c310t),("non310",s[~s.in310],cnont),("all",s,call)]:
    hist=tab.seats.value_counts().sort_index()
    hist_s=",".join(f"{int(k)}席:{int(v)}码" for k,v in hist.items())
    for k in (2,3,4,5):
        ge=tab[tab.seats>=k]
        print(f"[repeat_{lab}_ge{k}] codes={len(ge)}/{len(tab)} codes_share={len(ge)/len(tab)*100:.4f}% seats={int(ge.seats.sum())}/{len(sub)} seats_share={ge.seats.sum()/len(sub)*100:.4f}%")
    print(f"[repeat_{lab}] seats={len(sub)} codes={len(tab)} seats_per_code={len(sub)/len(tab):.4f} max_seats_one_code={int(tab.seats.max())} hist={hist_s} codes_ge2weeks={int((tab.n_weeks>=2).sum())} codes_ge3weeks={int((tab.n_weeks>=3).sum())} codes_4weeks={int((tab.n_weeks==4).sum())} max_weeks_one_code={int(tab.n_weeks.max())} singleton_codes={int((tab.seats==1).sum())} singleton_seats_share={(tab.seats==1).sum()/len(sub)*100:.4f}%")
    top_seats=tab.sort_values(["seats","code"],ascending=[False,True]).head(10)
    print(f"[repeat_{lab}_top_by_seats] "+",".join(f"{r.code}:{int(r.seats)}席/{int(r.n_weeks)}周" for _,r in top_seats.iterrows()))

print("[code310_all_by_contrib_desc]")
for _,r in c310t.iterrows():
    print(f"[code310] {r.code} seats={int(r.seats)} n_weeks={int(r.n_weeks)} weeks={r.weeks} dates={r.dates} mean_net={r.mean_net:.4f}% median_net={r.median_net:.4f}% sum_net_pp={r.sum_net:.4f} contrib_pp={r.contrib:.4f} share_diff_sum={r.contrib/dsum*100:.4f}% excess_pp={r.excess:.4f} excess_share_diff_sum={r.excess/dsum*100:.4f}% gain10_mean={r.gain10_mean:.4f}%")
print("[code_non310_top15_contrib] (正=非310席后跌/涨幅小,抬高周差)")
for _,r in cnont.head(15).iterrows():
    print(f"[code_non310_pos] {r.code} seats={int(r.seats)} n_weeks={int(r.n_weeks)} weeks={r.weeks} mean_net={r.mean_net:.4f}% contrib_pp={r.contrib:.4f} share_diff_sum={r.contrib/dsum*100:.4f}% gain10_mean={r.gain10_mean:.4f}%")
print("[code_non310_bottom15_contrib] (负=非310席后大涨,压低周差)")
for _,r in cnont.tail(15).iloc[::-1].iterrows():
    print(f"[code_non310_neg] {r.code} seats={int(r.seats)} n_weeks={int(r.n_weeks)} weeks={r.weeks} mean_net={r.mean_net:.4f}% contrib_pp={r.contrib:.4f} share_diff_sum={r.contrib/dsum*100:.4f}% gain10_mean={r.gain10_mean:.4f}%")
print("[code_all_top15_contrib]")
for _,r in call.head(15).iterrows():
    print(f"[code_all_pos] {r.code} in310={r.in310} seats={int(r.seats)} n_weeks={int(r.n_weeks)} mean_net={r.mean_net:.4f}% contrib_pp={r.contrib:.4f} share_diff_sum={r.contrib/dsum*100:.4f}%")
print("[code_all_bottom10_contrib]")
for _,r in call.tail(10).iloc[::-1].iterrows():
    print(f"[code_all_neg] {r.code} in310={r.in310} seats={int(r.seats)} n_weeks={int(r.n_weeks)} mean_net={r.mean_net:.4f}% contrib_pp={r.contrib:.4f} share_diff_sum={r.contrib/dsum*100:.4f}%")

# 集中度
for lab,tab,sub in [("310",c310t,s[s.in310]),("non310_pos",cnont,s[~s.in310]),("all_pos",call,s)]:
    for k in (1,3,5,10):
        if k>len(tab): continue
        topk=tab.head(k)
        print(f"[conc_{lab}_top{k}] codes={','.join(topk.code)} seats={int(topk.seats.sum())} seats_share_group={topk.seats.sum()/len(sub)*100:.4f}% contrib_pp={topk.contrib.sum():.4f} share_diff_sum={topk.contrib.sum()/dsum*100:.4f}%")
for k in (1,3,5):
    topk=c310t.sort_values(["seats","code"],ascending=[False,True]).head(k)
    print(f"[conc_310_top{k}_by_seats] codes={','.join(topk.code)} seats={int(topk.seats.sum())} seats_share310={topk.seats.sum()/int(s.in310.sum())*100:.4f}% contrib_pp={topk.contrib.sum():.4f} share_diff_sum={topk.contrib.sum()/dsum*100:.4f}% excess_pp={topk.excess.sum():.4f} excess_share={topk.excess.sum()/dsum*100:.4f}%")
pos_codes=call[call.contrib>0]; neg_codes=call[call.contrib<0]
print(f"[contrib_sign] pos_codes={len(pos_codes)}/{len(call)} pos_contrib_pp={pos_codes.contrib.sum():.4f} neg_codes={len(neg_codes)}/{len(call)} neg_contrib_pp={neg_codes.contrib.sum():.4f} zero_codes={int((call.contrib==0).sum())} pos310_codes={int((c310t.contrib>0).sum())}/{len(c310t)} neg310_codes={int((c310t.contrib<0).sum())}/{len(c310t)}")

# 去单码敏感(整码席位全剔,周均值重算) + 去重口径
def diff_sum_of(sub):
    ww=weekly(sub); return ww["diff"].sum(),ww["diff"].mean(),len(ww)
for code in dict.fromkeys(list(call.head(5).code)+list(c310t.head(3).code)):
    code=str(code); u=s[s.code!=code]; ds,dm,nw=diff_sum_of(u)
    r=call[call.code==code].iloc[0]
    print(f"[loo_code_{code}] in310={bool(r.in310)} seats_removed={int(r.seats)} retained_seats={len(u)} retained_n310={int(u.in310.sum())} retained_n_non310={int((~u.in310).sum())} contrib_pp={r.contrib:.4f} diff_sum_pp={ds:.4f} diff_mean_pp={dm:.4f} weeks={nw} change_vs_full_pp={ds-dsum:.4f}")
for lab,sub in [("first_seat_per_code_cluster",s.sort_values(["code","date"]).groupby("code").head(1)),
                ("first_seat_per_code_week",s.sort_values(["code","week","date"]).groupby(["code","week"]).head(1)),
                ("only_repeat310_codes_ge2_vs_all_non310",s[((s.in310)&(s.code.isin(c310t[c310t.seats>=2].code)))|(~s.in310)]),
                ("only_singleton310_vs_all_non310",s[((s.in310)&(s.code.isin(c310t[c310t.seats==1].code)))|(~s.in310)])]:
    ds,dm,nw=diff_sum_of(sub)
    print(f"[dedup_{lab}] seats={len(sub)} n310={int(sub.in310.sum())} n_non310={int((~sub.in310).sum())} codes310={sub[sub.in310].code.nunique()} weeks_with_both={nw} diff_sum_pp={ds:.4f} diff_mean_pp={dm:.4f} seat_mean310={sub[sub.in310].net.mean()*100:.4f}% seat_mean_non310={sub[~sub.in310].net.mean()*100:.4f}% seat_diff_pp={(sub[sub.in310].net.mean()-sub[~sub.in310].net.mean())*100:.4f}")
# 跨周重复310码明细(>=2周)
mw=c310t[c310t.n_weeks>=2].sort_values(["n_weeks","seats","code"],ascending=[False,False,True])
print(f"[multiweek310] codes_ge2weeks={len(mw)} seats={int(mw.seats.sum())} seats_share310={mw.seats.sum()/int(s.in310.sum())*100:.4f}% contrib_pp={mw.contrib.sum():.4f} share_diff_sum={mw.contrib.sum()/dsum*100:.4f}% excess_pp={mw.excess.sum():.4f}")
for _,r in mw.iterrows():
    print(f"[multiweek310_code] {r.code} seats={int(r.seats)} n_weeks={int(r.n_weeks)} weeks={r.weeks} mean_net={r.mean_net:.4f}% contrib_pp={r.contrib:.4f} excess_pp={r.excess:.4f}")
print("[note] 10日持有跨周重叠/同码重复席位未修正,周差与贡献为naive记录; 310回溯清单+close缩放污染未核实; 只记录不追涨不作买信号")
print("[verdict] record only, not a passing candidate, no split-half run. formal_pass=0 trial=0")
