#!/usr/bin/env python3
"""5081: 2024-09行情前后62策略稳定性。
界定: 以入场日(entry_date, T+1收盘买入日)分段, 界=2024-09-24:
  前段 entry_date <  2024-09-24; 后段 entry_date >= 2024-09-24 (界日入场计后段)。
  跨界笔(入场<界<=出场)单独计数, 并给出出场日分段敏感性。
台账: ../5062_task/ledger_62_seed0.csv (5017导出), 已平仓913笔, net_r_05=gross_r-0.005(断言)。
周t: 入场ISO周内净均 -> 周序列单样本t (5062口径, 重叠持仓非独立, 仅描述)。
利润因子PF=sum(正净)/|sum(负净)|; 胜率=净>0占比。
同期主板等权(5066口径): 9y缓存 cache_full5_9y+bs_aligned_9y, 主板前缀, 含退市,
  非ST(isST[t-1]), 无价>=3过滤, |R|>0.25坏值剔除, 每日等权再平衡, 粗调收盘前填。
  对比两法: (a)日历段累计: 前段=首入场日2021-03-31..2024-09-23的日收益连乘
  (净值1在段前一收盘), 后段=2024-09-24..末出场日2026-11-30; 含0.5%单向换手成本版
  (5066换手定义)。(b)逐笔同窗: 每笔入场收盘->出场收盘的等权连乘收益
  prod_{t=entry+1..exit}(1+ew[t])-1, 与该笔gross/net逐笔配对算超额。
formal_pass=0 (稳定性审计, 非过线判定)。
"""
import csv, hashlib, math, os, statistics as st
from collections import defaultdict
from datetime import date, datetime
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "..", "5062_task", "ledger_62_seed0.csv")
BOUND = "2024-09-24"
rows = list(csv.DictReader(open(LEDGER)))
closed = [r for r in rows if r["status"] == "closed"]
assert max(abs(float(r["net_r_05"]) - (float(r["gross_r"]) - 0.005)) for r in closed) < 1e-9
print(f"ledger rows={len(rows)} closed={len(closed)} open_excluded={len(rows)-len(closed)} bound={BOUND} (entry_date<bound=pre, >=bound=post)")

# ---------- 5066口径等权日收益 ----------
P1 = os.path.expanduser("~/workspace/18w-work/data/cache_full5_9y.npz")
P2 = os.path.expanduser("~/workspace/18w-work/bs_aligned_9y.npz")
for p in (P1, P2):
    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
    print("SHA", os.path.basename(p), h)
d = np.load(P1); b = np.load(P2)
C = d["C"].astype(float); days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
ISST = b["isST"].astype(bool)
assert b["days"].tolist() == days and b["syms"].tolist() == syms
T, N = C.shape
didx = {x: i for i, x in enumerate(days)}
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
ew = np.array([Rc[t, sel[t]].mean() if sel[t].any() else 0.0 for t in range(T)])
print(f"cache {days[0]}..{days[-1]} shape=({T},{N}) mainboard={int(main.sum())} elig@bound={int(sel[didx[BOUND]].sum())}")
# 5066换手(逐日, 向次日目标)
turn = np.zeros(T)
for t in range(T - 1):
    nt = sel[t].sum()
    if nt == 0: continue
    w = np.zeros(N); w[sel[t]] = (1.0/nt) * (1 + Rc[t, sel[t]]) / (1 + ew[t])
    tgt = np.zeros(N); tgt[sel[t+1]] = 1.0 / max(sel[t+1].sum(), 1)
    turn[t] = 0.5 * np.abs(w - tgt).sum()

def ew_matched(r):
    i, j = didx[r["entry_date"]], didx[r["exit_date"]]
    return float(np.prod(1 + ew[i+1:j+1]) - 1)

for r in closed:
    r["_ew"] = ew_matched(r)

def week_t(pairs):
    """pairs: [(entry_date, value)] -> (n_weeks, week_mean, t)"""
    wk = defaultdict(list)
    for dt, v in pairs:
        iso = date.fromisoformat(dt).isocalendar(); wk[(iso[0], iso[1])].append(v)
    wm = [st.mean(v) for v in wk.values()]
    t = st.mean(wm) / (st.stdev(wm) / math.sqrt(len(wm))) if len(wm) > 1 and st.stdev(wm) > 0 else float("nan")
    return len(wm), st.mean(wm), t

def stats(rs, label):
    net = [float(r["net_r_05"]) for r in rs]; gross = [float(r["gross_r"]) for r in rs]
    ewm = [r["_ew"] for r in rs]
    exc_g = [g - e for g, e in zip(gross, ewm)]; exc_n = [x - e for x, e in zip(net, ewm)]
    hits = [x for x in net if x > 0]; losses = [x for x in net if x < 0]
    nw, wmean, wt = week_t([(r["entry_date"], x) for r, x in zip(rs, net)])
    _, _, wt_exc = week_t([(r["entry_date"], x) for r, x in zip(rs, exc_n)])
    pf = sum(hits) / abs(sum(losses)) if losses else float("nan")
    print(f"{label}: n={len(net)} entry {min(r['entry_date'] for r in rs)}..{max(r['entry_date'] for r in rs)} "
          f"exit_max={max(r['exit_date'] for r in rs)} uniq_codes={len({r['code'] for r in rs})}")
    print(f"  net_mean={st.mean(net):+.6f} net_med={st.median(net):+.6f} gross_mean={st.mean(gross):+.6f} "
          f"winrate={len(hits)/len(net):.4f} hit={len(hits)} loss={len(losses)} zero={len(net)-len(hits)-len(losses)}")
    print(f"  avg_hit={st.mean(hits):+.6f} avg_loss={st.mean(losses):+.6f} payoff={abs(st.mean(hits)/st.mean(losses)):.4f} "
          f"profit_factor={pf:.4f} net_sum={sum(net):+.4f} ge10={sum(1 for x in net if x>=0.10)} le-10={sum(1 for x in net if x<=-0.10)}")
    print(f"  weeks={nw} week_mean={wmean:+.6f} week_t={wt:+.4f}  cost_net_mean 0.25%={st.mean(gross)-0.0025:+.6f} 0.5%={st.mean(net):+.6f} 1%={st.mean(gross)-0.01:+.6f}")
    print(f"  EWmatched_mean={st.mean(ewm):+.6f} EWmatched_med={st.median(ewm):+.6f} EWwinrate={sum(1 for x in ewm if x>0)/len(ewm):.4f} "
          f"excess_gross_mean={st.mean(exc_g):+.6f} excess_net_mean={st.mean(exc_n):+.6f} excess_net_med={st.median(exc_n):+.6f} "
          f"beat_EW_rate(net>EW)={sum(1 for x in exc_n if x>0)/len(exc_n):.4f} excess_week_t={wt_exc:+.4f}")
    return dict(n=len(net), net_mean=st.mean(net), win=len(hits)/len(net), wt=wt, pf=pf)

pre = [r for r in closed if r["entry_date"] < BOUND]
post = [r for r in closed if r["entry_date"] >= BOUND]
cross = [r for r in closed if r["entry_date"] < BOUND <= r["exit_date"]]
print(f"\n== entry-date split @ {BOUND}: pre={len(pre)} post={len(post)} cross(entry<pre<=exit)={len(cross)} ==")
stats(pre, "PRE "); stats(post, "POST"); stats(closed, "ALL ")
if cross:
    stats(cross, "CROSS(subset of PRE)")
    print("  cross detail:", [(r["entry_date"], r["exit_date"], r["code"], r["net_r_05"]) for r in cross])
# 界附近小窗: 界前最后入场批 / 界后首批
for lab, rs in [("entry 2024-09-01..2024-09-23", [r for r in closed if "2024-09-01" <= r["entry_date"] < BOUND]),
                ("entry 2024-09-24..2024-10-31", [r for r in closed if BOUND <= r["entry_date"] <= "2024-10-31"]),
                ("post ex-2025(entry 2024-09-24..2024-12-31 + 2026)", [r for r in post if not r["entry_date"].startswith("2025")]),
                ("post 2025 only", [r for r in post if r["entry_date"].startswith("2025")]),
                ("post 2026 only", [r for r in post if r["entry_date"].startswith("2026")])]:
    if rs: stats(rs, lab)
print("\n== sensitivity: exit-date split ==")
stats([r for r in closed if r["exit_date"] < BOUND], "EXIT-PRE ")
stats([r for r in closed if r["exit_date"] >= BOUND], "EXIT-POST")

# ---------- 日历段等权累计 ----------
def ew_segment(s_date, e_date, label):
    s, e = didx[s_date], didx[e_date]
    daily = ew[s:e+1]; eq = np.cumprod(1 + daily)
    eqc = eq * np.cumprod(1 - 0.005 * turn[s:e+1])
    years = (date.fromisoformat(e_date) - date.fromisoformat(days[s-1])).days / 365.25
    fri = [i for i in range(len(daily)) if datetime.strptime(days[s+i], "%Y-%m-%d").weekday() == 4]
    feq = eq[fri]; wk = feq[1:] / feq[:-1] - 1
    wt = wk.mean() / (wk.std(ddof=1) / math.sqrt(len(wk))) if len(wk) > 1 else float("nan")
    wk_mean = wk.mean() if len(wk) else float("nan")
    dd = float((eq / np.maximum.accumulate(eq) - 1).min())
    print(f"{label}: {s_date}..{e_date} days={e-s+1} years={years:.4f} elig_mean={sel[s:e+1].sum(1).mean():.0f} "
          f"gross_terminal={eq[-1]:.4f} ann={eq[-1]**(1/years)-1:+.4f} net0.5%turn_terminal={eqc[-1]:.4f} "
          f"max_dd={dd:.4f} daily_mean={daily.mean():+.6f} weekly_mean={wk_mean:+.6f} weekly_t={wt:+.4f} n_weeks={len(wk)} "
          f"total_turnover={turn[s:e+1].sum():.4f}")
    # 段内逐年
    yrs = sorted({days[s+i][:4] for i in range(len(daily))})
    print("   by_year:", " ".join(f"{y}:{np.prod(1+daily[[i for i in range(len(daily)) if days[s+i].startswith(y)]]):.4f}" for y in yrs))
    return eq[-1]

print("\n== EW calendar segments (5066 caliber) ==")
first_entry = min(r["entry_date"] for r in closed); last_exit = max(r["exit_date"] for r in closed)
prev_day = days[didx[BOUND] - 1]
ew_segment(first_entry, prev_day, "EW-PRE ")
ew_segment(BOUND, last_exit, "EW-POST")
ew_segment(first_entry, last_exit, "EW-ALL ")
# 界后行情窗本身(短窗, 描述用)
for e_ in ("2024-10-08", "2024-10-31", "2024-12-31"):
    ew_segment(BOUND, e_, f"EW {BOUND}..{e_}")
ns = lambda rs: sum(float(r["net_r_05"]) for r in rs)
print(f"\nshares: post_net_sum={ns(post):+.4f} 2025_share_of_post={ns([r for r in post if r['entry_date'].startswith('2025')])/ns(post):.4f} "
      f"cross_share_of_pre={ns(cross)/ns(pre):.4f} pre_ex_cross_net_mean={(ns(pre)-ns(cross))/(len(pre)-len(cross)):+.6f} n_pre_ex_cross={len(pre)-len(cross)}")
print("formal_pass=0 DONE")
