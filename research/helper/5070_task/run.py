#!/usr/bin/env python3
"""5070 月度最差5个月共同特征(62 seed0台账,仅描述,不立过滤)。

对象: ../5062_task/ledger_62_seed0.csv 已平仓913笔,按入场月净收益和(net_r_05,
0.5%成本)找最差5月,与其余月份对比笔数/cand拥挤/胜率/单笔净均。
cand拥挤=cand_prev_day(信号日前日候选数);同时给笔加权与入场日加权(同日多笔
cand相同,笔加权会放大拥挤日权重),及cand>=15占比(描述性分档,非过滤阈值;
注:爆发日cand>20不进槽,台账cand上限19,拥挤右尾被规则截断)。
同期主板等权月收益:5066缓存 ~/workspace/18w-work/data/cache_full5_9y.npz +
bs_aligned_9y.npz,口径同5066主口径(主板前缀、C有限&前日粗调收盘有限&
|R|<=0.25剔坏值&非ST(isST[t-1]),每日等权再平衡,毛收益未扣成本),
按日历月连乘;入场月即同期月(持仓10日跨月部分不在该月收益内,仅作市场月判读)。
另给每笔入场次日..出场日主板等权连乘的月内均值作敏感性(与持仓窗对齐)。
formal_pass=0,只描述不立过滤,不报过线。
"""
import csv, hashlib, os
from collections import defaultdict
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "..", "5062_task", "ledger_62_seed0.csv")
P1 = os.path.expanduser("~/workspace/18w-work/data/cache_full5_9y.npz")
P2 = os.path.expanduser("~/workspace/18w-work/bs_aligned_9y.npz")

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

rows = [r for r in csv.DictReader(open(LEDGER)) if r["status"] == "closed"]
for r in rows:
    r["net"] = float(r["net_r_05"]); r["cand"] = int(r["cand_prev_day"])
    r["month"] = r["entry_date"][:7]
print(f"台账已平仓 {len(rows)} 笔 入场 {min(r['entry_date'] for r in rows)}..{max(r['entry_date'] for r in rows)}")
print(f"全期净和={sum(r['net'] for r in rows):+.4f} 净均={np.mean([r['net'] for r in rows]):+.4%} 胜率={np.mean([r['net']>0 for r in rows]):.4f} cand范围{min(r['cand'] for r in rows)}..{max(r['cand'] for r in rows)}")

# --- 主板等权日收益(5066主口径) ---
print("SHA cache_full5_9y", sha(P1)); print("SHA bs_aligned_9y ", sha(P2))
d = np.load(P1); b = np.load(P2)
C = d["C"].astype(float); days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
ISST = b["isST"].astype(bool)
assert b["days"].tolist() == days and b["syms"].tolist() == syms
T, N = C.shape
main = np.array([x[-6:][:3] in ("600","601","603","605","000","001","002","003") for x in syms])
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1
R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
Rc = np.where(bad, 0.0, R)
prev_fin = np.zeros_like(C, bool); prev_fin[1:] = np.isfinite(Cf[:-1])
valid = np.isfinite(C) & prev_fin & ~bad
ISST_prev = np.zeros_like(ISST); ISST_prev[1:] = ISST[:-1]
sel = main[None, :] & valid & ~ISST_prev
daily = np.array([Rc[t, sel[t]].mean() if sel[t].any() else 0.0 for t in range(T)])
didx = {x: i for i, x in enumerate(days)}
print(f"缓存 shape=({T},{N}) days {days[0]}..{days[-1]} 日均合格={sel.sum(1).mean():.0f}")
mkt_month = {}
for t, day in enumerate(days):
    mkt_month.setdefault(day[:7], []).append(t)
mkt_month = {m: float(np.prod(1 + daily[idx]) - 1) for m, idx in mkt_month.items()}
cum = np.concatenate([[1.0], np.cumprod(1 + daily)])  # cum[i]=prod up to day i-1
def hold_mkt(entry, exit_):
    # 入场次日..出场日连乘(入场日收盘买,不含入场日收益)
    i, j = didx[entry], didx[exit_]
    return float(cum[j+1] / cum[i+1] - 1)
for r in rows:
    r["hold_mkt"] = hold_mkt(r["entry_date"], r["exit_date"])

# --- 按入场月聚合 ---
bymonth = defaultdict(list)
for r in rows:
    bymonth[r["month"]].append(r)
months = sorted(bymonth)
def agg(rs):
    nets = np.array([r["net"] for r in rs]); cands = np.array([r["cand"] for r in rs], float)
    day_cand = {}
    for r in rs:
        day_cand[r["entry_date"]] = r["cand"]
    dc = np.array(list(day_cand.values()), float)
    return dict(n=len(rs), net_sum=float(nets.sum()), net_mean=float(nets.mean()),
                net_med=float(np.median(nets)), win=float((nets > 0).mean()),
                cand_trade=float(cands.mean()), cand_day=float(dc.mean()),
                cand_med=float(np.median(cands)), cand_max=int(cands.max()),
                cand_ge15=float((cands >= 15).mean()), entry_days=len(day_cand),
                per_day=len(rs)/len(day_cand), hold_mkt=float(np.mean([r["hold_mkt"] for r in rs])))
M = {m: agg(bymonth[m]) for m in months}
for m in months:
    M[m]["mkt"] = mkt_month[m]
ranked = sorted(months, key=lambda m: M[m]["net_sum"])
worst5 = ranked[:5]; rest = ranked[5:]
all_mkt = np.array([M[m]["mkt"] for m in months])
print(f"\n入场月数={len(months)} ({months[0]}..{months[-1]},无入场月不计) 最差5月={worst5}")
print("\n== 最差5月逐月(按净和升序) ==")
print("月 笔数 入场日 笔/日 净和 单笔净均 净中位 胜率 cand笔加权 cand日加权 cand中位 cand最大 cand>=15占比 主板等权月收益(毛) 市场月分位 持仓窗市场均值")
for m in worst5:
    a = M[m]; pct = float((all_mkt < a["mkt"]).mean())
    print(f"{m} {a['n']} {a['entry_days']} {a['per_day']:.2f} {a['net_sum']:+.4f} {a['net_mean']:+.4%} {a['net_med']:+.4%} {a['win']:.2%} {a['cand_trade']:.2f} {a['cand_day']:.2f} {a['cand_med']:.0f} {a['cand_max']} {a['cand_ge15']:.2%} {a['mkt']:+.4%} {pct:.2%} {a['hold_mkt']:+.4%}")
print("\n== 对照:最好5月(按净和降序,仅参照) ==")
for m in ranked[-5:][::-1]:
    a = M[m]; pct = float((all_mkt < a["mkt"]).mean())
    print(f"{m} {a['n']} {a['entry_days']} {a['per_day']:.2f} {a['net_sum']:+.4f} {a['net_mean']:+.4%} {a['net_med']:+.4%} {a['win']:.2%} {a['cand_trade']:.2f} {a['cand_day']:.2f} {a['cand_med']:.0f} {a['cand_max']} {a['cand_ge15']:.2%} {a['mkt']:+.4%} {pct:.2%} {a['hold_mkt']:+.4%}")

def group(ms, label):
    rs = [r for m in ms for r in bymonth[m]]
    a = agg(rs)
    mkts = np.array([M[m]["mkt"] for m in ms])
    a.update(months=len(ms), mkt_mean=float(mkts.mean()), mkt_med=float(np.median(mkts)),
             mkt_neg=float((mkts < 0).mean()), mkt_comp=float(np.prod(1 + mkts) - 1),
             month_n_mean=float(np.mean([M[m]["n"] for m in ms])),
             month_n_med=float(np.median([M[m]["n"] for m in ms])),
             month_netmean_mean=float(np.mean([M[m]["net_mean"] for m in ms])),
             month_win_mean=float(np.mean([M[m]["win"] for m in ms])),
             month_candday_mean=float(np.mean([M[m]["cand_day"] for m in ms])))
    print(f"{label}: 月数={a['months']} 笔数={a['n']} 月均笔数={a['month_n_mean']:.2f}(中位{a['month_n_med']:.0f}) 入场日={a['entry_days']} 笔/日={a['per_day']:.2f} "
          f"净和={a['net_sum']:+.4f} 单笔净均={a['net_mean']:+.4%} 净中位={a['net_med']:+.4%} 胜率={a['win']:.2%} "
          f"cand笔加权={a['cand_trade']:.2f} cand日加权={a['cand_day']:.2f} cand中位={a['cand_med']:.0f} cand>=15占比={a['cand_ge15']:.2%} "
          f"主板等权月收益均值={a['mkt_mean']:+.4%} 中位={a['mkt_med']:+.4%} 负月占比={a['mkt_neg']:.2%} 五月连乘={a['mkt_comp']:+.4%} 持仓窗市场均值={a['hold_mkt']:+.4%}")
    print(f"   月等权口径: 月单笔净均之均值={a['month_netmean_mean']:+.4%} 月胜率之均值={a['month_win_mean']:.2%} 月cand日加权之均值={a['month_candday_mean']:.2f}")
    return a
print("\n== 最差5月 vs 其余月份(笔加权汇总+月等权) ==")
W = group(worst5, "最差5月"); S = group(rest, "其余月份"); A = group(months, "全部月份")
print(f"\n差值(最差5-其余): 月均笔数{W['month_n_mean']-S['month_n_mean']:+.2f} 单笔净均{W['net_mean']-S['net_mean']:+.4%} 胜率{W['win']-S['win']:+.2%} "
      f"cand笔加权{W['cand_trade']-S['cand_trade']:+.2f} cand日加权{W['cand_day']-S['cand_day']:+.2f} cand>=15占比{W['cand_ge15']-S['cand_ge15']:+.2%} "
      f"市场月收益均值{W['mkt_mean']-S['mkt_mean']:+.4%} 持仓窗市场{W['hold_mkt']-S['hold_mkt']:+.4%}")
# 全月相关性(描述)
for name, xs in [("净和 vs 市场月收益", [M[m]["mkt"] for m in months]),
                 ("单笔净均 vs 市场月收益", [M[m]["mkt"] for m in months]),
                 ("单笔净均 vs cand日加权", [M[m]["cand_day"] for m in months]),
                 ("净和 vs 笔数", [M[m]["n"] for m in months])]:
    ys = [M[m]["net_sum"] if name.startswith("净和") else M[m]["net_mean"] for m in months]
    print(f"全{len(months)}月Pearson {name}: r={np.corrcoef(xs, ys)[0,1]:+.3f}")
neg = [m for m in months if M[m]["net_sum"] < 0]
print(f"净和为负月份 {len(neg)}/{len(months)}: {neg}")
print(f"单笔净均-持仓窗市场均值(粗超额,成本口径不同仅描述): 最差5月{W['net_mean']-W['hold_mkt']:+.4%} 其余{S['net_mean']-S['hold_mkt']:+.4%} 全部{A['net_mean']-A['hold_mkt']:+.4%}")
print(f"最差5月净和占全期净和比例 {W['net_sum']/A['net_sum']:+.2%} (全期净和{A['net_sum']:+.4f})")
print("formal_pass=0 DONE")
