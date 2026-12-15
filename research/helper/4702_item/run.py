import pandas as pd, numpy as np
# 4702 缩放310码对价格门污染量化(续4697): 只量化不改close不改结论. formal_pass=0 trial=0
# vwap=amount/volume 为实际价代理, 未核实; amount缺失/volume<=0 时 vwap=NaN, 价格门 fail-closed(不通过)
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
c310=pd.read_csv("/home/hatch/workspace/goals/goal-4/hidden_files/helper-0207-1216/4697_item/codes310.csv",dtype={"code":str})
codes310=set(c310.code.str.zfill(6))
df=pd.read_csv(p,usecols=["date","code","open","close","prev_close","volume","amount","isST"],dtype={"code":str})
df["code"]=df.code.str.zfill(6)
df["vwap"]=np.where(df.amount.notna()&(df.volume>0),df.amount/df.volume,np.nan)
df["in310"]=df.code.isin(codes310)
df["year"]=df.date.str[:4]
print(f"[funnel] rows={len(df)} codes={df.code.nunique()} dates={df.date.nunique()} {df.date.min()}..{df.date.max()} codes310={len(codes310)} amountNaN={int(df.amount.isna().sum())} vwapNaN={int(df.vwap.isna().sum())} isST1={int((df.isST==1).sum())} isST_NaN={int(df.isST.isna().sum())}")
nan_days=sorted(df[df.isST.isna()].date.unique())
print(f"[funnel] isST_NaN_days={len(nan_days)} {nan_days}")

# (1) 310码 close<3 且 vwap>=3 误剔行
d310=df[df.in310].copy()
mis=d310[(d310.close<3)&(d310.vwap>=3)]
print(f"[1_mis_all] rows310={len(d310)} codes310_present={d310.code.nunique()} close<3_rows={int((d310.close<3).sum())} mis_rows(close<3&vwap>=3)={len(mis)} mis_codes={mis.code.nunique()} mis_dates={mis.date.nunique()} mis_share_of_310rows={len(mis)/len(d310)*100:.4f}% mis_share_of_close<3={len(mis)/max(int((d310.close<3).sum()),1)*100:.4f}% date_range={mis.date.min() if len(mis) else 'NA'}..{mis.date.max() if len(mis) else 'NA'}")
for y,s in mis.groupby("year"):
    tot=int((d310.year==y).sum())
    print(f"[1_mis_year {y}] mis_rows={len(s)} mis_codes={s.code.nunique()} mis_dates={s.date.nunique()} rows310_year={tot} share={len(s)/tot*100:.4f}%")
m26=mis[mis.year=="2026"]; tot26=int((d310.year=="2026").sum())
print(f"[1_mis_2026] mis_rows={len(m26)} mis_codes={m26.code.nunique()} mis_dates={m26.date.nunique()} rows310_2026={tot26} share={len(m26)/tot26*100 if tot26 else 0:.4f}%")
for ym,s in m26.groupby(m26.date.str[:7]):
    print(f"[1_mis_2026month {ym}] mis_rows={len(s)} mis_codes={s.code.nunique()} mis_dates={s.date.nunique()}")
top=mis.groupby("code").size().sort_values(ascending=False).head(10)
print("[1_mis_top10_codes] "+" ".join(f"{c}:{n}" for c,n in top.items()))
# 对照: 全市场同定义(448码口径复核) 与反向 close>=3&vwap<3(310内)
mis_all=df[(df.close<3)&(df.vwap>=3)]
rev310=d310[(d310.close>=3)&(d310.vwap<3)]
print(f"[1_context] mis_allmarket_rows={len(mis_all)} mis_allmarket_codes={mis_all.code.nunique()} rev310_rows(close>=3&vwap<3)={len(rev310)} rev310_codes={rev310.code.nunique()}")

# (2) top20席位差: gain10=close 10行涨幅; 剔isST=1; isST缺失整日无席; 两池仅价格门不同
df=df.sort_values(["code","date"]).reset_index(drop=True)
df["gain10"]=df.groupby("code").close.pct_change(10)
base=df[df.gain10.notna()&(df.isST==0)&(~df.date.isin(nan_days))].copy()
def top20(pool):
    return pool.sort_values(["date","gain10","code"],ascending=[True,False,True]).groupby("date").head(20)
pool_close=base[base.close>=3]; pool_vwap=base[base.vwap>=3]  # vwap NaN 自动不通过=fail-closed
t_close=top20(pool_close); t_vwap=top20(pool_vwap)
key=lambda t:set(zip(t.date,t.code))
kc,kv=key(t_close),key(t_vwap)
only_close=kc-kv; only_vwap=kv-kc
days=sorted(set(t_close.date)|set(t_vwap.date))
diff_days=sorted(set(d for d,_ in only_close|only_vwap))
code_of=lambda s:[c for _,c in s]
print(f"[2_top20] eligible_days={base.date.nunique()} pool_close_rows={len(pool_close)} pool_vwap_rows={len(pool_vwap)} seats_close={len(t_close)} seats_vwap={len(t_vwap)}")
print(f"[2_top20_diff] diff_days={len(diff_days)}/{len(days)} ({len(diff_days)/len(days)*100:.4f}%) only_close_seats={len(only_close)} only_vwap_seats={len(only_vwap)} symmetric_diff={len(only_close)+len(only_vwap)} one_side_share_of_seats={len(only_close)/len(t_close)*100:.4f}%")
print(f"[2_top20_310] seats310_close_gate={int(t_close.in310.sum())} ({t_close.in310.mean()*100:.4f}%) seats310_vwap_gate={int(t_vwap.in310.sum())} ({t_vwap.in310.mean()*100:.4f}%) only_close_310={sum(c in codes310 for c in code_of(only_close))} only_vwap_310={sum(c in codes310 for c in code_of(only_vwap))} codes310_close={t_close[t_close.in310].code.nunique()} codes310_vwap={t_vwap[t_vwap.in310].code.nunique()}")
for y in sorted(set(d[:4] for d in days)):
    oc=[x for x in only_close if x[0][:4]==y]; ov=[x for x in only_vwap if x[0][:4]==y]
    tc=t_close[t_close.year==y]; tv=t_vwap[t_vwap.year==y]
    print(f"[2_top20_year {y}] seats_close={len(tc)} seats_vwap={len(tv)} only_close={len(oc)} only_vwap={len(ov)} seats310_close={int(tc.in310.sum())} seats310_vwap={int(tv.in310.sum())} only_vwap_310={sum(c in codes310 for c in code_of(ov))}")

# (3) W4代理(4696口径): 前日ret>=9.8%, 其前2日ret<9.8%, 次日低开3-4%, 剔前日ST(isST1==0)
g=df.groupby("code")
df["ret"]=df.close/df.prev_close-1
for k in (1,2,3):
    df[f"ret{k}"]=g.ret.shift(k)
df["isST1"]=g.isST.shift(1); df["close1"]=g.close.shift(1); df["vwap1"]=g.vwap.shift(1)
df["gap"]=df.open/df.prev_close-1
w_pre=df[(df.ret1>=0.098)&(df.ret2<0.098)&(df.ret3<0.098)&(df.gap>=-0.04)&(df.gap<=-0.03)].copy()
w=w_pre[w_pre.isST1==0].copy()
w310=w[w.in310]
print(f"[3_W4] preST_signals={len(w_pre)} prevST1={int((w_pre.isST1==1).sum())} prevST_NaN={int(w_pre.isST1.isna().sum())} base_signals(isST1==0)={len(w)} dates={w.date.nunique()} {w.date.min() if len(w) else 'NA'}..{w.date.max() if len(w) else 'NA'}")
print(f"[3_W4_310] signals310={len(w310)} share={len(w310)/len(w)*100 if len(w) else 0:.4f}% codes310={w310.code.nunique()}")
for y,s in w.groupby("year"):
    print(f"[3_W4_year {y}] signals={len(s)} signals310={int(s.in310.sum())} share310={s.in310.mean()*100:.4f}%")
# 价格门: 主口径=信号日 close/vwap; 附=前日 close1/vwap1. vwap缺失fail-closed单列
for label,cc,vv in [("signal_day","close","vwap"),("prev_day","close1","vwap1")]:
    drop_close310=int((w310[cc]<3).sum()); drop_vwap310=int((~(w310[vv]>=3)).sum()); nan310=int(w310[vv].isna().sum())
    drop_close_all=int((w[cc]<3).sum()); drop_vwap_all=int((~(w[vv]>=3)).sum())
    print(f"[3_W4_gate_{label}] drop310_by_close<3={drop_close310}/{len(w310)} ({drop_close310/len(w310)*100 if len(w310) else 0:.4f}%) drop310_by_vwap_gate={drop_vwap310}/{len(w310)} ({drop_vwap310/len(w310)*100 if len(w310) else 0:.4f}%) vwapNaN310={nan310} drop_all_close={drop_close_all}/{len(w)} drop_all_vwap={drop_vwap_all}/{len(w)} kept310_close={len(w310)-drop_close310} kept310_vwap={len(w310)-drop_vwap310}")
print("[verdict] quantification only; close/conclusions unchanged; vwap=actual-price proxy unverified. formal_pass=0 trial=0")
