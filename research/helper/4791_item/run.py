# 4791 top20左尾重复码事前可知性核对(续4786):入场前同码历史赢家席数与左尾深度事前分布只记录,追涨已证伪不作买信号不扫参 formal_pass=0 trial=0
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


# --- 4791 top20左尾重复码事前可知性(续4786,只记录) ---
# 事前量: 该席入场前(席位日之前,严格<)同码已出现的可成交赢家席数 prior_seats(事前可知,区别于4786事后左尾内计数)。
# 分档固定: 0 / 1 / 2-4 / >=5(预先固定,不扫参)。左尾=净@0.5%<=-20%。
w=comp[comp.is_top20 & comp.tradable].copy().sort_values(["code","date"])
w["prior_seats"]=w.groupby("code").cumcount()  # 同码此前可成交赢家席数,席位日序
# 注: 同日同码至多一席(top20每日每码一行),cumcount即严格事前计数
w["net05"]=w.ret_gross-0.005
w["lefttail"]=w.net05<=-0.20
print(f"[4791_check] tradable_winners={len(w)} expect=12183 match={len(w)==12183} lefttail={int(w.lefttail.sum())} expect=2180 match={int(w.lefttail.sum())==2180}")
bins=[("prior0",w.prior_seats==0),("prior1",w.prior_seats==1),("prior2_4",(w.prior_seats>=2)&(w.prior_seats<=4)),("prior5plus",w.prior_seats>=5)]
for name,mask in bins:
    s=w[mask]
    print(f"[4791_all_{name}] seats={len(s)} share={len(s)/len(w)*100:.4f}% lefttail_n={int(s.lefttail.sum())} lefttail_share={s.lefttail.mean()*100:.4f}% net05_mean={s.net05.mean()*100:.4f}% net05_median={s.net05.median()*100:.4f}% net05_p10={s.net05.quantile(.10)*100:.4f}% hit50={(s.net05>=0.50).mean()*100:.4f}%")
for y in years:
    wy=w[w.year==y]
    for name,mask in [("prior0",wy.prior_seats==0),("prior1",wy.prior_seats==1),("prior2_4",(wy.prior_seats>=2)&(wy.prior_seats<=4)),("prior5plus",wy.prior_seats>=5)]:
        s=wy[mask]
        if len(s): print(f"[4791_{y}_{name}] seats={len(s)} lefttail_share={s.lefttail.mean()*100:.4f}% net05_mean={s.net05.mean()*100:.4f}% net05_median={s.net05.median()*100:.4f}%")
# 左尾席的事前分布 vs 全部席
for name,s in [("lefttail",w[w.lefttail]),("non_lefttail",w[~w.lefttail])]:
    print(f"[4791_dist_{name}] n={len(s)} prior_seats_median={s.prior_seats.median():.4f} prior_seats_mean={s.prior_seats.mean():.4f} prior0_share={(s.prior_seats==0).mean()*100:.4f}% prior5plus_share={(s.prior_seats>=5).mean()*100:.4f}%")
print("[4791_note] prior_seats is ex-ante knowable (strictly before seat date, tradable winners only); bins fixed, no scan; chasing falsified, record only")
print("[verdict] record only, not a buy signal, not a passing candidate, no split-half run. formal_pass=0 trial=0")
