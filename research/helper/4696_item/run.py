import pandas as pd, numpy as np
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(p,usecols=["date","code","open","high","close","prev_close","isST"],dtype={"code":str})
df["ret"]=df.close/df.prev_close-1
print(f"[funnel] rows={len(df)} codes={df.code.nunique()} date {df.date.min()}..{df.date.max()} isST1={int((df.isST==1).sum())} isST_NaN={int(df.isST.isna().sum())}")
st=df[df.isST==1]
for name,m in [("2025",st.date.str.startswith("2025")),("2026H1_to_0703",(st.date>="2026-01-01")&(st.date<"2026-07-06")),("2026_from_0706",st.date>="2026-07-06")]:
    s=st[m]; print(f"[ST {name}] rows={len(s)} codes={s.code.nunique()} |ret|>=4.8%={int((s.ret.abs()>=0.048).sum())} ({(s.ret.abs()>=0.048).mean()*100:.4f}%) >=5.5%={int((s.ret.abs()>=0.055).sum())} ({(s.ret.abs()>=0.055).mean()*100:.4f}%) >=9.8%={int((s.ret.abs()>=0.098).sum())} ({(s.ret.abs()>=0.098).mean()*100:.4f}%) ret_q99={s.ret.abs().quantile(0.99)*100:.4f}% max={s.ret.abs().max()*100:.4f}%")
    for th in (0.048,0.098):
        seal=s[(s.ret>=th)&(s.high<=s.close*1.001)]
        print(f"  sealed-proxy ret>={th*100:.1f}%&high~close: {len(seal)} rows/{seal.code.nunique()} codes")
# top20 counterfactual
df=df.sort_values(["code","date"]); df["gain10"]=df.groupby("code").close.pct_change(10)
for name,m in [("2026H1",(df.date>="2026-01-01")&(df.date<"2026-07-06")),("2026_from_0706",df.date>="2026-07-06")]:
    d=df[m&(df.close>=3)&df.gain10.notna()]
    incl=d.sort_values("gain10",ascending=False).groupby("date").head(20)
    excl=d[d.isST==0].sort_values("gain10",ascending=False).groupby("date").head(20)
    print(f"[top20 {name}] days={d.date.nunique()} inclST seats={len(incl)} ST_seats={int((incl.isST==1).sum())} ({(incl.isST==1).mean()*100:.4f}%) exclST seats={len(excl)} gain20th_incl_med={incl.groupby('date').gain10.min().median()*100:.4f}% excl_med={excl.groupby('date').gain10.min().median()*100:.4f}%")
# W4 proxy (no rp60): prev ret>=9.8%, no limit in 2 days before that, gap -4..-3%
g=df.groupby("code"); df["ret1"]=g.ret.shift(1); df["ret2"]=g.ret.shift(2); df["ret3"]=g.ret.shift(3); df["isST1"]=g.isST.shift(1); df["gap"]=df.open/df.prev_close-1
w=df[(df.ret1>=0.098)&(df.ret2<0.098)&(df.ret3<0.098)&(df.gap>=-0.04)&(df.gap<=-0.03)]
for name,m in [("2026H1",(w.date>="2026-01-01")&(w.date<"2026-07-06")),("2026_from_0706",w.date>="2026-07-06"),("all",w.date>="2023-01-01")]:
    s=w[m]; print(f"[W4proxy {name}] signals={len(s)} prevST={int((s.isST1==1).sum())} isSTknown={int(s.isST1.notna().sum())} exclST_signals={int((s.isST1==0).sum())}")
print("[verdict] isST filter unchanged => actual W4/top20 ST-excluded pools unaffected by limit change; counterfactual ST seats/signals above. formal_pass=0")
