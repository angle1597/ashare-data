#!/usr/bin/env python3
"""5074 市值分组(小/中/大)分段结果 —— 62 seed0台账。

字段审计结论(脚本内打印证据):
- 台账列无流通市值/总市值/总股本/流通股本;cap_ent为槽位资金单位(5063/5064口径),非市值。
- 5066的9年缓存 cache_full5_9y.npz 键=O/C/H/L/V/days/syms;
  bs_aligned_9y.npz 键=isST/amt/close_bs/days/syms。均无市值/股本字段。
故真市值分组 HOLD 不做;按任务口径改用代理并明说代理非市值:
- 主代理(流动性代理,非市值):入场日前20个交易日(不含入场日)成交额 amt 中位数,
  amt来自 bs_aligned_9y(元)。入场前窗口避免用入场日及以后信息。
- 敏感性代理(价格代理,非市值):入场前一交易日收盘价 C[entry-1](粗复权口径沿缓存)。
分组:已平仓笔按代理三分位(样本内分位,描述性)分小/中/大。
指标:笔数/净均(net_r_05,0.5%成本)/胜率/周t(组内入场ISO周等权周均单样本t,
重叠持仓非独立,仅描述)。formal_pass=0,审计项,不改候选状态。
"""
import csv, os
from collections import defaultdict
from datetime import date
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LED = os.path.join(HERE, "..", "5062_task", "ledger_62_seed0.csv")
P1 = os.path.expanduser("~/workspace/18w-work/data/cache_full5_9y.npz")
P2 = os.path.expanduser("~/workspace/18w-work/bs_aligned_9y.npz")

rows = list(csv.DictReader(open(LED)))
print("ledger_rows", len(rows), "cols", list(rows[0].keys()))
d = np.load(P1); b = np.load(P2)
print("cache_full5_9y keys", list(d.files), "shapes", {k: d[k].shape for k in d.files})
print("bs_aligned_9y keys", list(b.files), "shapes", {k: b[k].shape for k in b.files})
mcap_like = [k for k in list(rows[0].keys()) + list(d.files) + list(b.files)
             if any(s in k.lower() for s in ("mcap", "market_cap", "shares", "share_capital", "float"))]
print("mcap/shares-like fields found:", mcap_like, "-> 真市值分组HOLD,改代理(非市值)")

days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
assert [str(x)[:10] for x in b["days"]] == days and [str(s) for s in b["syms"]] == syms
didx = {x: i for i, x in enumerate(days)}; sidx = {x: i for i, x in enumerate(syms)}
amt = b["amt"].astype(float); C = d["C"].astype(float)
print(f"cache days {days[0]}..{days[-1]} syms {len(syms)}")

closed = [r for r in rows if r["status"] == "closed"]
print("closed", len(closed), "open_excluded", len(rows) - len(closed))
for r in closed:
    r["net"] = float(r["net_r_05"]); r["gross"] = float(r["gross_r"])
    ti, si = didx[r["entry_date"]], sidx[r["code"]]
    pre = amt[max(0, ti - 20):ti, si]
    pre = pre[np.isfinite(pre) & (pre > 0)]
    r["amt20med"] = float(np.median(pre)) if len(pre) else np.nan
    r["npre"] = int(len(pre))
    r["price_pre"] = float(C[ti - 1, si]) if ti > 0 else np.nan
    iso = date.fromisoformat(r["entry_date"]).isocalendar()
    r["week"] = f"{iso[0]}W{iso[1]:02d}"; r["year"] = int(r["entry_date"][:4])

for k in ("amt20med", "price_pre"):
    v = np.array([r[k] for r in closed])
    print(k, "missing", int(np.isnan(v).sum()),
          "pct10/33/50/67/90", [round(float(x), 2) for x in np.nanpercentile(v, [10, 100/3, 50, 200/3, 90])])
print("npre<20", sum(1 for r in closed if r["npre"] < 20), "npre_min", min(r["npre"] for r in closed))
la = np.log([r["amt20med"] for r in closed]); lp = np.log([r["price_pre"] for r in closed])
print("corr(log amt20med, log price_pre) =", round(float(np.corrcoef(la, lp)[0, 1]), 4))

def weekly_t(rs):
    by = defaultdict(list)
    for r in rs: by[r["week"]].append(r["net"])
    wk = np.array([np.mean(v) for v in by.values()])
    if len(wk) < 2 or wk.std(ddof=1) == 0: return len(wk), float("nan"), float("nan")
    return len(wk), float(wk.mean()), float(wk.mean() / (wk.std(ddof=1) / np.sqrt(len(wk))))

def stats(label, rs, proxy=None):
    net = np.array([r["net"] for r in rs]); nw, wm, wt = weekly_t(rs)
    extra = ""
    if proxy:
        pv = np.array([r[proxy] for r in rs])
        extra = f" proxy_med={np.median(pv):,.2f} proxy_range=[{pv.min():,.2f},{pv.max():,.2f}]"
    print(f"{label}: n={len(rs)} share={len(rs)/len(closed):.4f} net_mean={net.mean():+.6f} "
          f"net_med={np.median(net):+.6f} win={np.mean(net>0):.4f} net_sum={net.sum():+.4f} "
          f"gross_mean={np.mean([r['gross'] for r in rs]):+.6f} weeks={nw} week_mean={wm:+.6f} week_t={wt:+.4f}{extra}")
    return dict(n=len(rs), mean=float(net.mean()), win=float(np.mean(net > 0)), wt=wt, nw=nw)

print("\n== overall ==")
stats("ALL", closed)
print("entry_range", min(r["entry_date"] for r in closed), max(r["entry_date"] for r in closed),
      "exit_max", max(r["exit_date"] for r in closed), "unique_codes", len({r['code'] for r in closed}))

def tertile(proxy, title):
    v = np.array([r[proxy] for r in closed])
    q1, q2 = np.quantile(v, [1/3, 2/3])
    print(f"\n== {title} proxy={proxy} tertile_q1={q1:,.4f} q2={q2:,.4f} (样本内分位,描述性) ==")
    groups = [("小", [r for r in closed if r[proxy] <= q1]),
              ("中", [r for r in closed if q1 < r[proxy] <= q2]),
              ("大", [r for r in closed if r[proxy] > q2])]
    out = {lab: stats(lab, rs, proxy) for lab, rs in groups}
    # 大-小 差:笔级Welch t(重叠非独立,仅描述)+共同周周均差配对t
    a = np.array([r["net"] for r in groups[2][1]]); c = np.array([r["net"] for r in groups[0][1]])
    se = np.sqrt(a.var(ddof=1)/len(a) + c.var(ddof=1)/len(c))
    print(f"大-小 net_mean_diff={a.mean()-c.mean():+.6f} welch_t={(a.mean()-c.mean())/se:+.4f} (笔级,非独立)")
    def wkmap(rs):
        by = defaultdict(list)
        for r in rs: by[r["week"]].append(r["net"])
        return {k: np.mean(v) for k, v in by.items()}
    wa, wc = wkmap(groups[2][1]), wkmap(groups[0][1])
    common = sorted(set(wa) & set(wc)); diff = np.array([wa[k]-wc[k] for k in common])
    if len(diff) > 1:
        print(f"大-小 共同周={len(common)} 周均差={diff.mean():+.6f} paired_t={diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))):+.4f}")
    # 两段
    for lab, rs in groups:
        for seg, yrs in (("2021-23", (2021, 2023)), ("2024-26", (2024, 2026))):
            stats(f"{lab}/{seg}", [r for r in rs if yrs[0] <= r["year"] <= yrs[1]])
    return out

tertile("amt20med", "主代理:入场前20日成交额中位(流动性代理,非市值)")
tertile("price_pre", "敏感性代理:入场前一日收盘价(价格代理,非市值)")

print("\n== yearly overall ==")
for y in sorted({r["year"] for r in closed}):
    stats(str(y), [r for r in closed if r["year"] == y])
for seg, yrs in (("2021-23", (2021, 2023)), ("2024-26", (2024, 2026))):
    stats(seg, [r for r in closed if yrs[0] <= r["year"] <= yrs[1]])
print("\nformal_pass=0 DONE")
