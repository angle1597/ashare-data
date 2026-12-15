import pandas as pd, numpy as np, os
OUT=os.path.dirname(os.path.abspath(__file__))
SRC=os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
lines=[]
def p(s=""): lines.append(str(s)); print(s)
p("HELPER 4803 成交额分位流动性分层与资金容量")
p("机制先行: 低成交额票筹码轻、同样资金冲击更大, 理论上更易被拉出10日+50%, 但也更易无承接阴跌/涨停买不进/跌停卖不出; 流动性本身不是方向信号, 故预期分层收益差至多是风险补偿而非可选股alpha, 本题定位容量审计非选股策略。")
p("冻结口径: 主板含退市(文件口径), 信号日isST=0且close>=3且amount>0; T+1次行开盘入场, 第5个交易行(含入场日, 即信号+5行)收盘退出; 入场开盘>=prev_close*1.099近似涨停不可买跳过计数; 退出日close<=prev_close*0.901近似跌停顺延至多5行计数; 成本0.25/0.5/1%往返从收益扣除; fail-closed: 信号/入场/退出行日期均<=2026-12-08(isST自2026-12-09缺失)。trial计数=1个冻结口径(5层为同一口径分层, 非扫参)。")
df=pd.read_csv(SRC,usecols=["date","code","open","close","amount","prev_close","isST"],dtype={"code":str})
p(f"原始行数={len(df)} 日期={df.date.min()}..{df.date.max()} 股票数={df.code.nunique()}")
df=df.sort_values(["code","date"]).reset_index(drop=True)
g=df.groupby("code",sort=False)
for k in [1,5,6,7,8,9,10]:
    df[f"open_{k}"]=g["open"].shift(-k); df[f"close_{k}"]=g["close"].shift(-k)
    df[f"date_{k}"]=g["date"].shift(-k); df[f"pc_{k}"]=g["prev_close"].shift(-k); df[f"openpc_1"]=g["prev_close"].shift(-1)
# exit deferral: check close_5..close_10 limit down sequentially
exit_close=df["close_5"].copy(); exit_date=df["date_5"].copy(); deferred=pd.Series(0,index=df.index)
cur_limit=(df["close_5"]<=df["pc_5"]*0.901)
for k in range(6,11):
    m=cur_limit & df[f"close_{k}"].notna()
    exit_close[m]=df.loc[m,f"close_{k}"]; exit_date[m]=df.loc[m,f"date_{k}"]; deferred[m]=k-5
    cur_limit=m & (df[f"close_{k}"]<=df[f"pc_{k}"]*0.901)
df["exit_close"]=exit_close; df["exit_date"]=exit_date; df["deferred"]=deferred
df["ret5"]=df["exit_close"]/df["open_1"]-1
df["ret10"]=df["close_10"]/df["open_1"]-1  # 入场后至信号+10行收盘, 仅命中率诊断
n0=len(df)
df=df[df.date<="2026-12-08"]; p(f"漏斗 信号日<=2026-12-08: {len(df)} (剔{n0-len(df)})")
n=len(df); df=df[df.isST==0]; p(f"漏斗 isST=0: {len(df)} (剔{n-len(df)})")
n=len(df); df=df[(df.close>=3)&(df.amount>0)]; p(f"漏斗 close>=3且amount>0: {len(df)} (剔{n-len(df)})")
n=len(df); df=df[df.open_1.notna()&df.exit_close.notna()&(df.exit_date<="2026-12-08")]; p(f"漏斗 入场/退出齐且退出<=2026-12-08: {len(df)} (剔{n-len(df)})")
n=len(df); sealed=df.open_1>=df.openpc_1*1.099; p(f"漏斗 入场涨停近似不可买: {int(sealed.sum())} ({sealed.mean()*100:.3f}%)")
df=df[~sealed]; p(f"漏斗 可执行样本: {len(df)} 日期={df.date.min()}..{df.date.max()}")
p(f"退出跌停顺延>0行: {int((df.deferred>0).sum())} ({(df.deferred>0).mean()*100:.3f}%) 最大顺延={int(df.deferred.max())}")
bins=[0,5e7,1e8,3e8,1e9,np.inf]; labels=["<0.5亿","0.5-1亿","1-3亿","3-10亿",">=10亿"]
df["layer"]=pd.cut(df.amount,bins=bins,labels=labels,right=False)
df["year"]=df.date.str[:4]; df["week"]=pd.to_datetime(df.date).dt.strftime("%G-%V")
def weekly_t(d,col="ret5"):
    w=d.groupby("week")[col].mean()
    if len(w)<3 or w.std(ddof=1)==0: return len(w),np.nan,np.nan
    return len(w),w.mean(),w.mean()/(w.std(ddof=1)/np.sqrt(len(w)))
p("\n[分层: 占比/5日持有收益/贡献] 贡献=该层样本占比×该层均值(pp), 合计=全样本等权均值")
tot_amt=df.amount.sum(); overall=df.ret5.mean()
rows={}
for lab in labels:
    d=df[df.layer==lab]; rows[lab]=d
    nw,wm,t=weekly_t(d)
    p(f"{lab}: n={len(d)} 样本占比={len(d)/len(df)*100:.2f}% 成交额占比={d.amount.sum()/tot_amt*100:.2f}% "
      f"amount中位={d.amount.median()/1e8:.3f}亿 均值5d毛={d.ret5.mean()*100:.3f}% 中位={d.ret5.median()*100:.3f}% 胜率={(d.ret5>0).mean()*100:.1f}% "
      f"扣0.25/0.5/1%均值={(d.ret5.mean()-0.0025)*100:.3f}/{(d.ret5.mean()-0.005)*100:.3f}/{(d.ret5.mean()-0.01)*100:.3f}% "
      f"贡献={len(d)/len(df)*d.ret5.mean()*100:.4f}pp 周等权均值={wm*100:.3f}% 周t={t:.2f}(周数{nw}) 10行+50%命中={(d.ret10>=0.5).mean()*100:.3f}%")
p(f"全样本等权: n={len(df)} 均值5d毛={overall*100:.3f}% 中位={df.ret5.median()*100:.3f}% 扣0.5%={(overall-0.005)*100:.3f}%")
low=rows["<0.5亿"]
p(f"低额层(<5000万)占比={len(low)/len(df)*100:.2f}% 对等权贡献={len(low)/len(df)*low.ret5.mean()*100:.4f}pp 占全样本均值比例={(len(low)/len(df)*low.ret5.mean()/overall*100 if overall!=0 else np.nan):.1f}%(均值接近零时该比例不稳定, 以pp为准)")
p("\n[逐年 低额层占比与5d均值毛/扣0.5%]")
for y,d in df.groupby("year"):
    dl=d[d.layer=="<0.5亿"]
    p(f"{y}: n={len(d)} 低额占比={len(dl)/len(d)*100:.2f}% 低额均值={dl.ret5.mean()*100:.3f}%/{(dl.ret5.mean()-0.005)*100:.3f}% 全样本均值={d.ret5.mean()*100:.3f}%/{(d.ret5.mean()-0.005)*100:.3f}%")
ud=sorted(df.date.unique()); mid=ud[len(ud)//2]
p(f"\n[两段 以信号日中位{mid}分]")
for name,d in [("前半",df[df.date<=mid]),("后半",df[df.date>mid])]:
    dl=d[d.layer=="<0.5亿"]; nw,wm,t=weekly_t(dl)
    p(f"{name}: {d.date.min()}..{d.date.max()} n={len(d)} 低额占比={len(dl)/len(d)*100:.2f}% 低额均值毛={dl.ret5.mean()*100:.3f}% 扣0.5%={(dl.ret5.mean()-0.005)*100:.3f}% 周t={t:.2f} 全样本扣0.5%={(d.ret5.mean()-0.005)*100:.3f}%")
p("\n[容量上限 假设未核实: 单票仓位<=信号日成交额的1%/5%/10%, 无冲击函数实测, 仅占比换算]")
for cap in [1e4,1e5,1e6]:
    s=[]
    for pct in [0.01,0.05,0.10]:
        need=cap/pct; s.append(f"≤{pct*100:.0f}%需amount>={need/1e8:.2f}亿 可投样本占比={(df.amount>=need).mean()*100:.2f}% 低额层内占比={(low.amount>=need).mean()*100:.2f}%")
    p(f"资金{cap/1e4:.0f}万单票: "+" | ".join(s))
for name,d in [("全样本",df),("低额层",low)]:
    qs=d.amount.quantile([0.1,0.25,0.5,0.75,0.9])/1e8
    p(f"{name} amount分位(亿) p10={qs.iloc[0]:.3f} p25={qs.iloc[1]:.3f} p50={qs.iloc[2]:.3f} p75={qs.iloc[3]:.3f} p90={qs.iloc[4]:.3f}; "
      f"中位票1%/5%/10%容量={d.amount.median()*0.01/1e4:.1f}/{d.amount.median()*0.05/1e4:.1f}/{d.amount.median()*0.10/1e4:.1f}万")
p("\nformal_pass=0 (容量审计, 非五线候选, 不报过线; 未做奇偶分半因无过线嫌疑)")
p("未核实: 冲击成本/盘口深度/竞价可成交量无本地数据, 容量%为假设; 涨跌停为日线近似; amount为信号日全天额, 入场日额可能骤变。")
open(os.path.join(OUT,"output.txt"),"w").write("\n".join(lines)+"\n")
# report.md generated from same computed lines to avoid transcription
rep=["# HELPER 4803 成交额分位流动性分层与资金容量上限","","结论见 output.txt 全文（脚本生成，数字同源）。要点摘录：",""]
rep+=["```"]+lines+["```","","## 判定","formal_pass=0：本题为容量审计而非选股策略，不报过线。容量百分比为明示假设、未核实（无盘口/冲击实测）。"]
open(os.path.join(OUT,"report.md"),"w").write("\n".join(rep)+"\n")
