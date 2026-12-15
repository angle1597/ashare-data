import pandas as pd, numpy as np, gc
# 4781 top20 (reuse 4776 seats) left-tail repeat-code concentration; orig: 4776 top20赢家席后最差分位与回撤逐年只记录(续4771): 簇外赢家席后10日p10/最差5%均值/≤-20%占比逐年与对照
# 只加最差分位统计(净@0.5%: p10,p5,最差5%均值=升序前ceil(5%*n)席均值,≤-20%/≤-30%占比与席数),其余严格复用4771
# 追涨已证伪,只描述不作买信号不扫参 formal_pass=0 trial=0
# 严格复用4766赢家定义/簇外口径/席后10日净收益/对照组,只把分档维度换成逐年(按席位年=席位日年份).
# 样本口径完全复用4766/4761/4755: gain10=close pct_change(10)按code行序; 每日top20(gain10降序,code升序);
#   池: gain10非空,isST==0(点时isST),isST缺失日整日剔除(fail-closed),close>=3; 簇外=ISO周不在2026-W13..W16;
#   完整窗=12项特征complete-case(与4755/4761/4766逐数一致,含turnover_mean20完整性,本项不按turnover分档).
# 对照=同日池内非top20完整窗(4766口径),逐年同法拆分.
# 席后10日可成交口径(4766): T+1行开盘买(该code下一交易行open), T+10行收盘卖(close);
#   封涨停买不进剔除并计数: 近似判据 open_{T+1}/prev_close_{T+1}-1>=9.5% 且 high==low(一字板近似,封板状态未核实);
#   未来行缺失/open或close非正剔除并计数; 出口封跌停近似(close/prev_close-1<=-9.5%且high==low)只计数不递延;
#   行序口径: 停牌跳行未修正,T+1/T+10为该code第1/10个后续行,非日历对齐; 入场日isST/价格未再筛(持仓期).
# 净收益=毛收益-总成本(0.25/0.5/1%三档); +50%命中=净@0.5%>=50%; 胜率=净@0.5%>0占比;
#   周t: 日均净@0.5%按ISO周取均值后t(naive,4766口径,重叠席位未修正); 逐年周t在该年席位日内同法计算.
# 两段: A=<2026-01-01, B=2026簇外(4766口径). 310 close缩放污染/退市/封板未核实,未剔310.
CLUSTER={"2026-W13","2026-W14","2026-W15","2026-W16"}
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(p,usecols=["date","code","open","close","high","low","volume","amount","prev_close","isST","turnover"],
               dtype={"code":str,"open":"float32","close":"float32","high":"float32","low":"float32",
                      "volume":"float64","amount":"float64","prev_close":"float32","turnover":"float32"})
df["code"]=df.code.str.zfill(6)
print(f"[funnel] rows={len(df)} codes={df.code.nunique()} dates={df.date.nunique()} {df.date.min()}..{df.date.max()} isST1={int((df.isST==1).sum())} isST_NaN={int(df.isST.isna().sum())}",flush=True)
nan_days=sorted(df[df.isST.isna()].date.unique())
print(f"[funnel] isST_NaN_days={len(nan_days)} {nan_days} (整日剔除,fail-closed)",flush=True)
df=df.sort_values(["code","date"]).reset_index(drop=True)
code=df["code"]; g=df.groupby("code",sort=False)
df["gain10"]=g.close.pct_change(10).astype("float32")
dret=g.close.pct_change(1)
def roll_mean(s,w): return s.groupby(code,sort=False).rolling(w).mean().reset_index(level=0,drop=True)
vol5=roll_mean(df.volume,5); vol20=roll_mean(df.volume,20)
vol20_prior=vol20.groupby(code,sort=False).shift(5)
amt20=roll_mean(df.amount,20); turn20=roll_mean(df.turnover.astype("float64"),20)
vola20=dret.groupby(code,sort=False).rolling(20).std().reset_index(level=0,drop=True)
up20=roll_mean((dret>0).astype("float32"),20)
lu20=roll_mean((dret>=0.095).astype("float32"),20)
hi60=df.high.groupby(code,sort=False).rolling(60).max().reset_index(level=0,drop=True)
lo60=df.low.groupby(code,sort=False).rolling(60).min().reset_index(level=0,drop=True)
ret20=g.close.pct_change(20)
sh=lambda s: s.groupby(code,sort=False).shift(1)
c1=sh(df.close); hi=sh(hi60); lo=sh(lo60)
df["turnover_mean20"]=sh(turn20).astype("float32")
amt_mean20=(sh(amt20)/1e8)
complete=(sh(ret20).notna() & sh(vol5).notna() & sh(vol20_prior).notna() & (sh(vol20_prior)!=0)
          & amt_mean20.notna() & df.turnover_mean20.notna()
          & c1.notna() & hi.notna() & lo.notna() & (hi!=lo) & (hi!=0)
          & sh(vola20).notna() & sh(up20).notna() & sh(lu20).notna()
          & np.isfinite(amt_mean20) & np.isfinite(df.turnover_mean20) & np.isfinite(c1))
df["complete12"]=complete
# --- 席后行(T+1开盘/T+10收盘,按code行序) ---
fwd=lambda s,k: s.groupby(code,sort=False).shift(-k)
df["entry_open"]=fwd(df.open,1); df["entry_prev_close"]=fwd(df.prev_close,1)
df["entry_high"]=fwd(df.high,1); df["entry_low"]=fwd(df.low,1); df["entry_date"]=fwd(df.date,1)
df["exit_close"]=fwd(df.close,10); df["exit_prev_close"]=fwd(df.prev_close,10)
df["exit_high"]=fwd(df.high,10); df["exit_low"]=fwd(df.low,10); df["exit_date"]=fwd(df.date,10)
del vol5,vol20,vol20_prior,amt20,turn20,vola20,up20,lu20,hi60,lo60,ret20,dret,c1,hi,lo,complete,amt_mean20,g
df=df.drop(columns=["open","high","low","volume","amount","prev_close","turnover"]); gc.collect()
pool=df[df.gain10.notna()&(df.isST==0)&(~df.date.isin(nan_days))&(df.close>=3)].copy()
del df; gc.collect()
print(f"[funnel] pool={len(pool)} pool_days={pool.date.nunique()} {pool.date.min()}..{pool.date.max()}",flush=True)
pool["week"]=pd.to_datetime(pool.date).dt.strftime("%G-W%V")
top_idx=pool.sort_values(["date","gain10","code"],ascending=[True,False,True]).groupby("date").head(20).index
pool["is_top20"]=pool.index.isin(top_idx)
print(f"[funnel] top20_seats_all={int(pool.is_top20.sum())} cluster_seats={int((pool.is_top20&pool.week.isin(CLUSTER)).sum())} cluster_days={pool[pool.week.isin(CLUSTER)].date.nunique()}",flush=True)
out=pool[~pool.week.isin(CLUSTER)].copy(); del pool; gc.collect()
print(f"[funnel] out_cluster_pool={len(out)} out_days={out.date.nunique()} {out.date.min()}..{out.date.max()} winners_raw={int(out.is_top20.sum())} control_raw={int((~out.is_top20).sum())}",flush=True)
comp=out[out.complete12].copy(); del out; gc.collect()
print(f"[funnel] complete_case12={len(comp)} winners={int(comp.is_top20.sum())} control={int((~comp.is_top20).sum())} winner_codes={comp[comp.is_top20].code.nunique()} days={comp.date.nunique()} {comp.date.min()}..{comp.date.max()}",flush=True)
print(f"[check_4771] complete_case12={len(comp)} expect=1853624 match={len(comp)==1853624} winners={int(comp.is_top20.sum())} expect=12810 match={int(comp.is_top20.sum())==12810} control={int((~comp.is_top20).sum())} expect=1840814 match={int((~comp.is_top20).sum())==1840814}")
# --- 逐年维度: 席位年 ---
comp["year"]=pd.to_datetime(comp.date).dt.year
years=sorted(comp.year.unique())
print(f"[years] seat_years={years}",flush=True)
# --- 可成交与收益 ---
comp["sealed_entry"]=(comp.entry_open/comp.entry_prev_close-1>=0.095)&(comp.entry_high==comp.entry_low)
comp["sealed_exit_dn"]=(comp.exit_close/comp.exit_prev_close-1<=-0.095)&(comp.exit_high==comp.exit_low)
comp["fwd_ok"]=comp.entry_open.notna()&comp.exit_close.notna()&(comp.entry_open>0)&(comp.exit_close>0)
comp["tradable"]=comp.fwd_ok&(~comp.sealed_entry.fillna(False))
comp["ret_gross"]=np.where(comp.tradable,comp.exit_close/comp.entry_open-1,np.nan)
for nm,isw in [("winners",True),("control",False)]:
    s=comp[comp.is_top20==isw]
    print(f"[fwd_{nm}] n={len(s)} fwd_missing_or_invalid={int((~s.fwd_ok).sum())} sealed_entry_excluded={int((s.fwd_ok&s.sealed_entry.fillna(False)).sum())} "
          f"tradable={int(s.tradable.sum())} sealed_exit_dn_in_tradable={int((s.tradable&s.sealed_exit_dn.fillna(False)).sum())} "
          f"entry_date_max={s.loc[s.tradable,'entry_date'].max()} exit_date_max={s.loc[s.tradable,'exit_date'].max()}")
    for y in years:
        sb=s[s.year==y]
        print(f"[fwd_{nm}_{y}] n={len(sb)} share={len(sb)/len(s)*100:.4f}% seat_days={sb.date.nunique()} {sb.date.min()}..{sb.date.max()} "
              f"fwd_missing={int((~sb.fwd_ok).sum())} sealed_entry={int((sb.fwd_ok&sb.sealed_entry.fillna(False)).sum())} tradable={int(sb.tradable.sum())} "
              f"sealed_exit_dn_in_tradable={int((sb.tradable&sb.sealed_exit_dn.fillna(False)).sum())}")

def tstat(x):
    x=pd.Series(x).dropna()
    return x.mean()/(x.std(ddof=1)/np.sqrt(len(x))) if len(x)>1 and x.std(ddof=1)>0 else np.nan

def stats(s,label):
    r=s.ret_gross.dropna()
    if len(r)==0:
        print(f"[{label}] n_tradable=0"); return
    net05=r-0.005
    k=int(np.ceil(0.05*len(net05))); worst5=net05.nsmallest(k)
    print(f"[tail_{label}] n_tradable={len(net05)} net05_p10={net05.quantile(.10)*100:.4f}% net05_p5={net05.quantile(.05)*100:.4f}% worst5_k={k} worst5_mean={worst5.mean()*100:.4f}% worst5_max={worst5.max()*100:.4f}% min={net05.min()*100:.4f}% le_m20_share={(net05<=-0.20).mean()*100:.4f}% le_m20_n={int((net05<=-0.20).sum())} le_m30_share={(net05<=-0.30).mean()*100:.4f}% le_m30_n={int((net05<=-0.30).sum())}")
    daily=s[s.tradable].assign(net05=lambda d:d.ret_gross-0.005).groupby("date").net05.mean()
    wk=daily.groupby(pd.to_datetime(daily.index).strftime("%G-W%V")).mean()
    print(f"[{label}] n_tradable={len(r)} codes={s.loc[s.tradable,'code'].nunique()} days={s.loc[s.tradable,'date'].nunique()} "
          f"gross_mean={r.mean()*100:.4f}% net025_mean={(r-0.0025).mean()*100:.4f}% net05_mean={net05.mean()*100:.4f}% net1_mean={(r-0.01).mean()*100:.4f}% "
          f"net05_median={net05.median()*100:.4f}% net05_p10={net05.quantile(.10)*100:.4f}% net05_p90={net05.quantile(.90)*100:.4f}% "
          f"hit50_net05={(net05>=0.50).mean()*100:.4f}% hit50_n={int((net05>=0.50).sum())} win_net05={(net05>0).mean()*100:.4f}% "
          f"weekly_t_naive={tstat(wk):.4f} weeks={len(wk)} weekly_pos={int((wk>0).sum())}/{len(wk)}")
    return r

w=comp[comp.is_top20]; c=comp[~comp.is_top20]
print(f"[check_4771_tradable] winners_tradable={int(w.tradable.sum())} expect=12183 match={int(w.tradable.sum())==12183} control_tradable={int(c.tradable.sum())} expect=1824625 match={int(c.tradable.sum())==1824625} win_by_year={[int(w[w.year==y].tradable.sum()) for y in years]} expect=[3672,4636,3875] ctl_by_year={[int(c[c.year==y].tradable.sum()) for y in years]} expect=[546024,700271,578330]")
stats(w,"all_winners"); stats(c,"all_control")
for y in years:
    stats(w[w.year==y],f"win_{y}")
    stats(c[c.year==y],f"ctl_{y}")
    # 同年日差周t(4766同档日差口径,维度换逐年)
    dw=w[(w.year==y)&w.tradable].groupby("date").ret_gross.mean()
    dc=c[(c.year==y)&c.tradable].groupby("date").ret_gross.mean()
    dd=(dw-dc).dropna(); wk=dd.groupby(pd.to_datetime(dd.index).strftime("%G-W%V")).mean()
    print(f"[diff_{y}] win_minus_ctl_sameyear_mean_pp={(w[w.year==y].ret_gross.mean()-c[c.year==y].ret_gross.mean())*100:.4f} "
          f"daily_diff_mean_pp={dd.mean()*100:.4f} daily_diff_pos_share={(dd>0).mean()*100:.4f}% days={len(dd)} weekly_t_naive={tstat(wk):.4f} weeks={len(wk)} weekly_pos={int((wk>0).sum())}/{len(wk)}")
    # 逐年赢家水平(描述)
    s=w[w.year==y]
    print(f"[yearlevel_{y}] winners={len(s)} gain10_median={s.gain10.median()*100:.4f}% gain10_p10={s.gain10.quantile(.10)*100:.4f}% gain10_p90={s.gain10.quantile(.90)*100:.4f}% turnover_mean20_median={s.turnover_mean20.median():.4f}")
# 两段(4766口径: 赢家+对照)
comp["seg"]=np.where(comp.date<"2026-01-01","A_pre2026","B_2026_outcluster")
for seg in ["A_pre2026","B_2026_outcluster"]:
    stats(comp[(comp.is_top20)&(comp.seg==seg)],f"seg_{seg}_winners")
    stats(comp[(~comp.is_top20)&(comp.seg==seg)],f"seg_{seg}_control")
    dw=comp[(comp.is_top20)&(comp.seg==seg)&comp.tradable].groupby("date").ret_gross.mean()
    dc=comp[(~comp.is_top20)&(comp.seg==seg)&comp.tradable].groupby("date").ret_gross.mean()
    dd=(dw-dc).dropna(); wk=dd.groupby(pd.to_datetime(dd.index).strftime("%G-W%V")).mean()
    print(f"[diff_seg_{seg}] win_minus_ctl_mean_pp={(comp[(comp.is_top20)&(comp.seg==seg)].ret_gross.mean()-comp[(~comp.is_top20)&(comp.seg==seg)].ret_gross.mean())*100:.4f} "
          f"daily_diff_mean_pp={dd.mean()*100:.4f} daily_diff_pos_share={(dd>0).mean()*100:.4f}% days={len(dd)} weekly_t_naive={tstat(wk):.4f} weeks={len(wk)} weekly_pos={int((wk>0).sum())}/{len(wk)}")
vc=w.code.value_counts()
print(f"[repeat] winner_codes={len(vc)} seats_per_code={len(w)/len(vc):.4f} max_seats_one_code={int(vc.max())} codes_ge10seats={int((vc>=10).sum())} share_seats_ge10={vc[vc>=10].sum()/len(w)*100:.4f}%")
print("[note] 最差分位均为净@0.5%(毛-0.5%),p10/p5为线性插值分位,最差5%均值=升序前ceil(5%*n)席均值,≤-20%/≤-30%按净@0.5%计; 逐年为席位年描述不扫参; 2024年席位始于2024-03-14(完整窗起点)非整年,2026年为簇外且席位至2026-12-08; 封板为一字板近似未核实; 出口封跌停只计数未递延; 行序T+1/T+10停牌跳行未修正; 同码重复/席位重叠未修正周t为naive; 310污染/退市未核实")

# --- 4781 左尾席位重复码集中度(只记录) ---
for y in years+[None]:
    s=w[w.tradable] if y is None else w[(w.year==y)&w.tradable]
    tail=s[(s.ret_gross-0.005)<=-0.20]
    vc=tail.code.value_counts()
    rep=vc[vc>=2]; single=vc[vc==1]
    top5=vc.head(5)
    print(f"[lefttail_{y or 'all'}] tail_seats={len(tail)} tail_codes={len(vc)} repeat_codes={len(rep)} repeat_seats={int(rep.sum())} repeat_seat_share={rep.sum()/len(tail)*100 if len(tail) else 0:.4f}% single_codes={len(single)} single_seat_share={len(single)/len(tail)*100 if len(tail) else 0:.4f}% max_seats_one_code={int(vc.max()) if len(vc) else 0} top5_seat_share={top5.sum()/len(tail)*100 if len(tail) else 0:.4f}% codes_ge3={int((vc>=3).sum())} seats_ge3_share={vc[vc>=3].sum()/len(tail)*100 if len(tail) else 0:.4f}%")
    # 对照: 同年全部赢家席重复度
    vcw=s.code.value_counts(); repw=vcw[vcw>=2]
    print(f"[allwin_repeat_{y or 'all'}] seats={len(s)} codes={len(vcw)} repeat_seat_share={repw.sum()/len(s)*100:.4f}% single_seat_share={(vcw==1).sum()/len(s)*100:.4f}%")
print("[verdict] record only, chasing falsified, not a buy signal, not a passing candidate, no split-half run. formal_pass=0 trial=0")

# --- 4786 左尾单码席vs重复码席后分布(续4781,只记录) ---
# 定义域: 逐年行按该年左尾内该码席数计数(=1单码席,>=2重复码席); 全期行按全期左尾内该码席数计数.
# 故同一席在逐年行与全期行的分组可不同(定义域不同),不可跨行相加. 左尾=净@0.5%<=-20%,席后净@0.5%=ret_gross-0.005.
print("[4786_note] single/repeat domain: yearly rows count code seats within that year's left tail; all row counts within full-period left tail; same seat may switch group between yearly and all rows")
for y in years+[None]:
    s=w[w.tradable] if y is None else w[(w.year==y)&w.tradable]
    tail=s[(s.ret_gross-0.005)<=-0.20].copy()
    vc=tail.code.value_counts()
    tail["tail_code_seats"]=tail.code.map(vc)
    for grp,mask in [("single",tail.tail_code_seats==1),("repeat",tail.tail_code_seats>=2)]:
        net=tail.loc[mask,"ret_gross"]-0.005
        print(f"[4786_{y or 'all'}_{grp}] seats={len(net)} share_of_tail={len(net)/len(tail)*100 if len(tail) else 0:.4f}% codes={tail.loc[mask,'code'].nunique()} net05_mean={net.mean()*100:.4f}% net05_median={net.median()*100:.4f}% net05_p10={net.quantile(.10)*100:.4f}% net05_p90={net.quantile(.90)*100:.4f}% le_m30_share={(net<=-0.30).mean()*100:.4f}% le_m30_n={int((net<=-0.30).sum())}")
    # 组间差(描述,repeat-single,pp)
    ns=tail.loc[tail.tail_code_seats==1,"ret_gross"]-0.005
    nr=tail.loc[tail.tail_code_seats>=2,"ret_gross"]-0.005
    print(f"[4786_{y or 'all'}_diff_repeat_minus_single] mean_pp={(nr.mean()-ns.mean())*100:.4f} median_pp={(nr.median()-ns.median())*100:.4f} le_m30_share_pp={((nr<=-0.30).mean()-(ns<=-0.30).mean())*100:.4f}")
print("[4786_verdict] record only, chasing falsified, not a buy signal, not a passing candidate, no split-half run, no parameter scan. formal_pass=0 trial=0")
