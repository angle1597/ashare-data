#!/usr/bin/env python3
"""4218 W4加市场状态过滤: 预注册唯一过滤(等权指数MA60)后的两段与2026折表现, formal_pass=0。

唯一过滤规则: 全主板等权指数 EW_t=prod_{s<=t}(1+mean_i(C[i,s]/C[i,s-1]-1))
(本地data-3y主板宇宙, 每日对当日与前日收盘均有限且>0的股票等权平均日收益, 累计成指数水平);
MA60_t=mean(EW_{t-59..t})(含t日共60个指数水平); 信号日t收盘时 EW_t>MA60_t 才入场, 否则过滤。
只用t日及以前数据, point-in-time。不测波动分位版、不扫MA窗口、不换过滤重跑(波动分位留待另行预注册)。
机制一句: 首板低开反弹依赖大盘风险偏好, MA60下行期隔夜跳空系统性走弱(4217/4184背景)。
事后启发: 本过滤源于2026H2衰减观察(in-sample inspired), 即使好看也不报过线候选, formal_pass=0,
不跑五线救活。试验计数=1(本项), 累计背景未核实。
W4口径全复用4209: t涨停>=9.8%近似且t-1,t-2无涨停, rp60<=0.5, PIT非ST, C[t]>=3, 主板;
t+1开盘gap[-4%,-3%]买, t+2收盘卖(T+1可执行), 扣0.5%, net=C[t+2]/O[t+1]-1-0.005。
统计: ALL(过滤前)/KEEP/DROP x 分段(全样本/两段/2024/2025/2026H1/2026H2): n、保留率、净均值、
周t(入场日ISO周分组周内等权平均net, t=mean/(sd(ddof=1)/sqrt(W)))、终值(逐笔等权复利prod(1+net),
每笔全仓顺序连乘, 不建模资金占用/重叠)。两段: 入场日<2025-07-01前段, >=2025-07-01后段。
数据源仅本地~/workspace/data-3y日线(无本地指数数据, 故等权指数代理)。"""
import pathlib, datetime
import numpy as np, pandas as pd
from collections import defaultdict
print("PREREG 唯一过滤: EW_index(t)>MA60(t)才入场; EW=全主板日等权收益累计指数, MA60=含t日60个EW水平均值")
print("PREREG 不测波动分位版/不扫MA窗口/不换过滤; 事后启发(in-sample inspired, 源于2026H2衰减观察); formal_pass=0; trial_count=1(本项, 累计背景未核实)")
print("MECHANISM 首板低开反弹依赖大盘风险偏好, MA60下行期隔夜跳空系统性走弱(4217/4184背景)")
SRC = pathlib.Path.home() / "workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df = pd.read_csv(SRC, usecols=["date", "code", "open", "close", "isST"], dtype={"code": str})
df["code"] = df["code"].str.zfill(6)
days = sorted(df["date"].unique())
print(f"DATA rows={len(df)} days={len(days)} {days[0]}..{days[-1]} codes={df['code'].nunique()} src=data-3y csv.gz")
print("CENTER 同4209 limit>=9.8% & t-1,t-2无涨停 & rp60<=0.5 & 非ST & C>=3 & gap[-4%,-3%] 买t+1开盘卖t+2收盘 cost=0.5%")
print("SEGMENTS 两段: 入场日<2025-07-01前段 / >=2025-07-01后段; 年折2024/2025/2026H1(入场<2026-07-01)/2026H2(入场>=2026-07-01)")
print("WEEKT 入场日ISO年-周分组周内等权平均net m_i, t=mean(m)/(sd(m,ddof=1)/sqrt(W)); TERM 逐笔等权复利prod(1+net_i)每笔全仓顺序连乘(不建模重叠/资金占用)")
print("NOTE 涨停>=9.8%近似; prev_close/除权口径未核实(4184样本pc_mismatch=0经4209转引); 竞价以开盘代理滑点未核实; 等权指数为本地宇宙代理非官方指数")
def piv(c):
    return df.pivot(index="date", columns="code", values=c).reindex(days)
C, O, ISST = piv("close"), piv("open"), piv("isST")
codes = list(C.columns)
ret = C / C.shift(1) - 1
limit = (ret >= 0.098).fillna(False)
lo60 = C.rolling(60, min_periods=60).min()
hi60 = C.rolling(60, min_periods=60).max()
rp60 = (C - lo60) / (hi60 - lo60).replace(0, np.nan)
Cv, Ov = C.values, O.values
valid = np.isfinite(Cv) & (Cv > 0)
prev_ok = np.vstack([np.zeros((1, Cv.shape[1]), bool), valid[:-1]])
both = valid & prev_ok
prev_C = np.vstack([np.full((1, Cv.shape[1]), np.nan), Cv[:-1]])
r = np.where(both, Cv / prev_C - 1, np.nan)
ew_ret = np.nanmean(r, axis=1)
ew_ret[0] = 0.0
ew_n = both.sum(axis=1)
EW = np.cumprod(1 + ew_ret)
MA60 = pd.Series(EW).rolling(60, min_periods=60).mean().values
above = EW > MA60
print(f"EWIDX ew_n_min={ew_n[1:].min()} ew_n_max={ew_n.max()} EW_first={EW[0]:.4f} EW_last={EW[-1]:.4f} MA60_first_valid={days[int(np.argmax(np.isfinite(MA60)))]} above_share_all_days%={np.nanmean(above[np.isfinite(MA60)])*100:.1f}")
trades = []
funnel = defaultdict(int)
for ti in range(2, len(days) - 2):
    entry = days[ti + 1]
    lim = limit.iloc[ti].values & ~limit.iloc[ti - 1].values & ~limit.iloc[ti - 2].values
    funnel["limit_first"] += int(lim.sum())
    ok = lim & (ISST.iloc[ti].values == 0) & (Cv[ti] >= 3)
    funnel["nonST_price3"] += int(ok.sum())
    rp = rp60.iloc[ti].values
    ok2 = ok & np.isfinite(rp) & (rp <= 0.5)
    funnel["rp60_le_0.5"] += int(ok2.sum())
    gap = Ov[ti + 1] / Cv[ti] - 1
    ok3 = ok2 & np.isfinite(gap)
    funnel["gap_finite_cand"] += int(ok3.sum())
    band = ok3 & (gap >= -0.04) & (gap <= -0.03)
    funnel["band"] += int(band.sum())
    for j in np.where(band)[0]:
        c1, c2 = Ov[ti + 1, j], Cv[ti + 2, j]
        if not all(np.isfinite(x) and x > 0 for x in (c1, c2)):
            continue
        gross = float(c2 / c1 - 1)
        trades.append(dict(entry=entry, signal=days[ti], code=codes[j], net=gross - 0.005, keep=bool(above[ti]), ew_dist=float(EW[ti] / MA60[ti] - 1) if np.isfinite(MA60[ti]) else np.nan))
trades.sort(key=lambda x: (x["entry"], x["code"]))
print(f"FUNNEL limit_first={funnel['limit_first']} nonST_price3={funnel['nonST_price3']} rp60_le_0.5={funnel['rp60_le_0.5']} gap_finite_cand={funnel['gap_finite_cand']} band={funnel['band']} trades={len(trades)}")
print(f"RECON n_all={len(trades)} vs4209_band110 diff={len(trades)-110} entry_range={trades[0]['entry']}..{trades[-1]['entry']} signal_ma60_nan={sum(1 for x in trades if not np.isfinite(x['ew_dist']))}")
def stats(sub):
    n = len(sub)
    if n == 0:
        return dict(n=0, mean=np.nan, med=np.nan, win=np.nan, W=0, wt=np.nan, term=np.nan)
    net = np.array([x["net"] for x in sub])
    byw = defaultdict(list)
    for x in sub:
        byw[datetime.date.fromisoformat(x["entry"]).isocalendar()[:2]].append(x["net"])
    m = np.array([np.mean(v) for v in byw.values()])
    W = len(m)
    wt = float(m.mean() / (m.std(ddof=1) / np.sqrt(W))) if W >= 2 and m.std(ddof=1) > 0 else np.nan
    return dict(n=n, mean=float(net.mean()), med=float(np.median(net)), win=float((net > 0).mean()), W=W, wt=wt, term=float(np.prod(1 + net)))
def seg_of(e):
    if e < "2025-01-01":
        return "2024"
    if e < "2026-01-01":
        return "2025"
    if e < "2026-07-01":
        return "2026H1"
    return "2026H2"
SEGMENTS = [("ALL", lambda e: True), ("PRE(<2025-07-01)", lambda e: e < "2025-07-01"), ("POST(>=2025-07-01)", lambda e: e >= "2025-07-01"), ("2024", lambda e: seg_of(e) == "2024"), ("2025", lambda e: seg_of(e) == "2025"), ("2026H1", lambda e: seg_of(e) == "2026H1"), ("2026H2", lambda e: seg_of(e) == "2026H2")]
print("TABLE seg group n keep_rate%(KEEP/ALL同段) net_mean% net_median% win% weeks week_t term_x")
for seg, f in SEGMENTS:
    allsub = [x for x in trades if f(x["entry"])]
    keep = [x for x in allsub if x["keep"]]
    drop = [x for x in allsub if not x["keep"]]
    for gname, sub in [("ALL(过滤前)", allsub), ("KEEP(EW>MA60)", keep), ("DROP(EW<=MA60)", drop)]:
        s = stats(sub)
        kr = f"{len(keep)/len(allsub)*100:.1f}" if gname.startswith("KEEP") and allsub else "-"
        print(f"ROW {seg} {gname} n={s['n']} keep_rate%={kr} net_mean%={s['mean']*100:+.3f} net_median%={s['med']*100:+.3f} win%={s['win']*100:.1f} weeks={s['W']} week_t={s['wt']:+.3f} term_x={s['term']:.4f}")
for seg, f in SEGMENTS:
    sub = [x for x in trades if f(x["entry"])]
    if not sub:
        continue
    d = np.array([x["ew_dist"] for x in sub])
    print(f"STATE {seg} n={len(sub)} keep={sum(x['keep'] for x in sub)} keep_rate%={np.mean([x['keep'] for x in sub])*100:.1f} ew_dist_median%={np.median(d)*100:+.2f} ew_dist_min%={d.min()*100:+.2f} ew_dist_max%={d.max()*100:+.2f}")
print("NOTE 事后启发(in-sample inspired): 过滤源于2026H2衰减观察, 本样本内表现不构成样本外证据; 即使好看也不报过线候选, 不跑五线/奇偶分半救活, 不换过滤重跑")
print("NOTE 波动分位过滤未测, 留待另行预注册; MA窗口未扫(只测预注册MA60)")
print("formal_pass=0")
