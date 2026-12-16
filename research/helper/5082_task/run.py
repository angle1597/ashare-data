#!/usr/bin/env python3
"""5082: 62最大回撤区间复盘与触发条件。
口径(先写明): 台账 ../5062_task/ledger_62_seed0.csv 已平仓913笔。
周等权净值(主口径, 入场周): 按 entry_date 的 ISO 周分组, 周收益=该周入场笔
net_r_05(0.5%成本)等权均值, 净值自1按有入场周连乘(无入场周不计, 另报日历周数)。
注意: 周收益是"每笔10日持有收益的周均", 非8槽组合真实周收益(持仓重叠、未按槽位
缩放), 故净值/回撤深度是描述性指数, 不可与5017真实组合最大回撤(-32.66% seed0)
直接比; 本项只用它定位区间。敏感性: 出场周口径、成本0.25%/1%周净值。
最大回撤区间=净值峰值周(不含)至谷底周(含)的入场笔; 修复周=谷后净值首次>=峰值周。
同期主板等权: 5066口径9y缓存(主板/含退市/非ST isST[t-1]/|R|>0.25剔除/日等权再平衡/
粗调收盘前填), 日历段连乘 + 逐笔同窗配对。拥挤特征: cand_prev_day(信号前日候选数)、
burst_signal_day、周入场笔数、同日批次、代码重复、cap_ent、defer_days。
formal_pass=0(复盘审计, 非过线判定)。
"""
import csv, hashlib, math, os, statistics as st
from collections import defaultdict, Counter
from datetime import date
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "..", "5062_task", "ledger_62_seed0.csv")
rows = list(csv.DictReader(open(LEDGER)))
closed = [r for r in rows if r["status"] == "closed"]
assert max(abs(float(r["net_r_05"]) - (float(r["gross_r"]) - 0.005)) for r in closed) < 1e-9
print(f"ledger rows={len(rows)} closed={len(closed)} open_excluded={len(rows)-len(closed)}")
for r in closed:
    r["_net"] = float(r["net_r_05"]); r["_gross"] = float(r["gross_r"])
    r["_cand"] = int(r["cand_prev_day"]); r["_cap"] = float(r["cap_ent"])
    iso = date.fromisoformat(r["entry_date"]).isocalendar(); r["_wk"] = (iso[0], iso[1])
    iso2 = date.fromisoformat(r["exit_date"]).isocalendar(); r["_xwk"] = (iso2[0], iso2[1])

# ---- 5066口径等权日收益 ----
P1 = os.path.expanduser("~/workspace/18w-work/data/cache_full5_9y.npz")
P2 = os.path.expanduser("~/workspace/18w-work/bs_aligned_9y.npz")
for p in (P1, P2):
    print("SHA", os.path.basename(p), hashlib.sha256(open(p, "rb").read()).hexdigest())
d = np.load(P1); b = np.load(P2)
C = d["C"].astype(float); days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
ISST = b["isST"].astype(bool)
assert b["days"].tolist() == days and b["syms"].tolist() == syms
T, N = C.shape; didx = {x: i for i, x in enumerate(days)}
main = np.array([x[-6:][:3] in ("600","601","603","605","000","001","002","003") for x in syms])
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1
R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
prev_fin = np.zeros_like(C, bool); prev_fin[1:] = np.isfinite(Cf[:-1])
valid = np.isfinite(C) & prev_fin & ~bad
ISST_prev = np.zeros_like(ISST); ISST_prev[1:] = ISST[:-1]
sel = main[None, :] & valid & ~ISST_prev
ew = np.array([Rc[t, sel[t]].mean() if sel[t].any() else 0.0 for t in range(T)])
print(f"cache {days[0]}..{days[-1]} shape=({T},{N}) mainboard={int(main.sum())}")
for r in closed:
    i, j = didx[r["entry_date"]], didx[r["exit_date"]]
    r["_ew"] = float(np.prod(1 + ew[i+1:j+1]) - 1)
def ew_cal(a, b_):  # a收盘->b收盘
    return float(np.prod(1 + ew[didx[a]+1:didx[b_]+1]) - 1)

# ---- 周净值与回撤 ----
def weekly(key, cost=0.005):
    wk = defaultdict(list)
    for r in closed: wk[r[key]].append(r["_gross"] - cost)
    out = []
    nav = 1.0
    for w in sorted(wk):
        wr = st.mean(wk[w]); nav *= 1 + wr
        out.append(dict(wk=w, ret=wr, nav=nav, n=len(wk[w])))
    return out
def maxdd(series):
    peak, pk, best = 1.0, None, (0.0, None, None, 1.0, 1.0)
    for i, s in enumerate(series):
        if s["nav"] > peak: peak, pk = s["nav"], i
        dd = s["nav"] / peak - 1
        if dd < best[0]: best = (dd, pk, i, peak, s["nav"])
    return best
def episodes(series):
    eps, peak, pk, trough, tnav = [], 1.0, None, None, None
    for i, s in enumerate(series):
        if s["nav"] >= peak:
            if pk is not None and trough is not None and trough > pk:
                eps.append((tnav/peak-1, pk, trough, i))
            peak, pk, trough, tnav = s["nav"], i, i, s["nav"]
        elif s["nav"] < tnav:
            trough, tnav = i, s["nav"]
    if pk is not None and trough is not None and trough > pk:
        eps.append((tnav/peak-1, pk, trough, None))
    return sorted(eps)

S = weekly("_wk")
dd, pki, tri, peaknav, troughnav = maxdd(S)
peak_wk, trough_wk = S[pki]["wk"], S[tri]["wk"]
rec = next((i for i in range(tri, len(S)) if S[i]["nav"] >= peaknav), None)
def wk_monday(w): return date.fromisocalendar(w[0], w[1], 1).isoformat()
def wk_sunday(w): return date.fromisocalendar(w[0], w[1], 7).isoformat()
print(f"\n== weekly NAV (entry-week, net 0.5%): weeks={len(S)} final={S[-1]['nav']:.4f} "
      f"week_ret_mean={st.mean([s['ret'] for s in S]):+.6f} neg_weeks={sum(s['ret']<0 for s in S)}")
wt = st.mean([s['ret'] for s in S]) / (st.stdev([s['ret'] for s in S]) / math.sqrt(len(S)))
print(f"week_t={wt:+.4f}")
print(f"MAXDD depth={dd:.6f} peak_wk={peak_wk} ({wk_monday(peak_wk)}..{wk_sunday(peak_wk)}) peak_nav={peaknav:.4f} "
      f"trough_wk={trough_wk} ({wk_monday(trough_wk)}..{wk_sunday(trough_wk)}) trough_nav={troughnav:.4f}")
print(f"duration entry_weeks peak->trough={tri-pki} calendar_weeks={(date.fromisocalendar(*trough_wk,1)-date.fromisocalendar(*peak_wk,1)).days//7} "
      f"recovery_wk={S[rec]['wk'] if rec else None} ({wk_monday(S[rec]['wk']) if rec else '-'}) nav={S[rec]['nav']:.4f} "
      f"trough->recovery entry_weeks={rec-tri if rec else None} peak->recovery={rec-pki if rec else None}")
print("top5 episodes (depth, peak_wk, trough_wk, recovery_wk, entry_wks peak->trough):")
for e in episodes(S)[:5]:
    print(f"  {e[0]:+.4f} {S[e[1]]['wk']} -> {S[e[2]]['wk']} rec={S[e[3]]['wk'] if e[3] is not None else 'none'} dur={e[2]-e[1]}")
for lab, key, cost in [("exit-week net0.5%", "_xwk", 0.005), ("entry-week cost0.25%", "_wk", 0.0025),
                       ("entry-week cost1%", "_wk", 0.01), ("entry-week gross", "_wk", 0.0)]:
    s2 = weekly(key, cost); d2 = maxdd(s2)
    print(f"sens {lab}: final={s2[-1]['nav']:.4f} maxdd={d2[0]:.4f} peak={s2[d2[1]]['wk']} trough={s2[d2[2]]['wk']} dur={d2[2]-d2[1]}")

interval = [r for r in closed if peak_wk < r["_wk"] <= trough_wk]
peaktr = [r for r in closed if r["_wk"] == peak_wk]
rectr = [r for r in closed if trough_wk < r["_wk"] <= S[rec]["wk"]] if rec else []
rest = [r for r in closed if r not in interval]

def stats(rs, label):
    if not rs: print(label, "n=0"); return
    net = [r["_net"] for r in rs]; hits = [x for x in net if x > 0]; losses = [x for x in net if x < 0]
    wk = defaultdict(list)
    for r in rs: wk[r["_wk"]].append(r["_net"])
    wm = [st.mean(v) for v in wk.values()]
    t = st.mean(wm)/(st.stdev(wm)/math.sqrt(len(wm))) if len(wm) > 1 else float("nan")
    pf = sum(hits)/abs(sum(losses)) if losses else float("nan")
    exc = [r["_net"]-r["_ew"] for r in rs]
    batches = Counter(r["entry_date"] for r in rs)
    codes = Counter(r["code"] for r in rs)
    print(f"{label}: n={len(rs)} entry {min(r['entry_date'] for r in rs)}..{max(r['entry_date'] for r in rs)} "
          f"exit {min(r['exit_date'] for r in rs)}..{max(r['exit_date'] for r in rs)} weeks={len(wk)} uniq_codes={len(codes)}")
    print(f"  net_mean={st.mean(net):+.6f} net_med={st.median(net):+.6f} gross_mean={st.mean([r['_gross'] for r in rs]):+.6f} "
          f"cost_mean 0.25%={st.mean([r['_gross'] for r in rs])-0.0025:+.6f} 0.5%={st.mean(net):+.6f} 1%={st.mean([r['_gross'] for r in rs])-0.01:+.6f}")
    print(f"  winrate={len(hits)/len(rs):.4f} hit={len(hits)} loss={len(losses)} avg_hit={st.mean(hits) if hits else float('nan'):+.6f} "
          f"avg_loss={st.mean(losses) if losses else float('nan'):+.6f} PF={pf:.4f} net_sum={sum(net):+.4f} "
          f"ge10={sum(x>=0.10 for x in net)} le-10={sum(x<=-0.10 for x in net)} week_t={t:+.4f} neg_weeks={sum(x<0 for x in wm)}/{len(wm)}")
    print(f"  EWmatched_mean={st.mean([r['_ew'] for r in rs]):+.6f} EWmatched_med={st.median([r['_ew'] for r in rs]):+.6f} "
          f"excess_net_mean={st.mean(exc):+.6f} excess_med={st.median(exc):+.6f} beat_EW={sum(x>0 for x in exc)/len(exc):.4f}")
    print(f"  crowd: cand_mean={st.mean([r['_cand'] for r in rs]):.4f} cand_med={st.median([r['_cand'] for r in rs]):.1f} "
          f"cand_max={max(r['_cand'] for r in rs)} cand_ge10={sum(r['_cand']>=10 for r in rs)/len(rs):.4f} cand_ge20={sum(r['_cand']>=20 for r in rs)} "
          f"burst_share={st.mean([int(r['burst_signal_day']) for r in rs]):.4f} entries_per_week={len(rs)/len(wk):.4f} "
          f"max_batch_day={max(batches.values())} batch_mean={st.mean(list(batches.values())):.4f} entry_days={len(batches)} "
          f"repeat_code_share={sum(v-1 for v in codes.values())/len(rs):.4f} max_code_repeat={max(codes.values())} "
          f"cap_ent_mean={st.mean([r['_cap'] for r in rs]):.6f} cap_ent_med={st.median([r['_cap'] for r in rs]):.6f} "
          f"defer_gt0={sum(int(r['defer_days'])>0 for r in rs)} hold_mean={st.mean([int(r['hold_days']) for r in rs]):.4f}")

print("\n== segments ==")
stats(closed, "ALL"); stats(interval, "DD-INTERVAL(peak excl..trough incl)")
stats(rest, "REST"); stats(peaktr, "PEAK-WEEK"); stats(rectr, "RECOVERY(trough excl..rec incl)")
# interval by year / halves
for y in sorted({r["entry_date"][:4] for r in interval}):
    stats([r for r in interval if r["entry_date"].startswith(y)], f"DD-{y}")
mid = S[(pki+tri)//2]["wk"]
stats([r for r in interval if r["_wk"] <= mid], f"DD-first-half(<={mid})")
stats([r for r in interval if r["_wk"] > mid], f"DD-second-half(>{mid})")

# calendar EW over interval
a = max(r["entry_date"] for r in peaktr); b_ = max(r["entry_date"] for r in interval if r["_wk"] == trough_wk)
c = min(r["entry_date"] for r in interval); e = max(r["exit_date"] for r in interval)
print(f"\nEW calendar: peak_last_entry {a} -> trough_last_entry {b_}: {ew_cal(a,b_):+.6f} (days={didx[b_]-didx[a]})")
print(f"EW calendar: first_interval_entry {c} -> last_interval_exit {e}: {ew_cal(c,e):+.6f} (days={didx[e]-didx[c]})")
print(f"EW calendar: peak_last_entry {a} -> last_interval_exit {e}: {ew_cal(a,e):+.6f}")
if rec:
    rb = max(r["entry_date"] for r in closed if r["_wk"] == S[rec]["wk"])
    print(f"EW calendar: trough_last_entry {b_} -> recovery_last_entry {rb}: {ew_cal(b_,rb):+.6f}")
# EW own maxdd in interval calendar window
seg = ew[didx[a]+1:didx[e]+1]; navs = np.cumprod(1+seg); runmax = np.maximum.accumulate(navs)
print(f"EW in-window maxdd={float((navs/runmax-1).min()):.6f} final={float(navs[-1]):.4f}")

# ---- 触发/拥挤: 周层面 ----
wkrows = defaultdict(list)
for r in closed: wkrows[r["_wk"]].append(r)
W = []
for s in S:
    rs = wkrows[s["wk"]]
    W.append(dict(**s, cand=st.mean([r["_cand"] for r in rs]), cap=st.mean([r["_cap"] for r in rs]),
                  ew_mean=st.mean([r["_ew"] for r in rs])))
def corr(xs, ys):
    return float(np.corrcoef(xs, ys)[0, 1])
print("\n== weekly correlations (descriptive, overlapping holds) ==")
for k in ("cand", "n", "cap", "ew_mean"):
    print(f"corr(week_ret,{k})={corr([w['ret'] for w in W],[w[k] for w in W]):+.4f}")
print(f"corr(week_ret, cand_prev_week)={corr([w['ret'] for w in W[1:]],[w['cand'] for w in W[:-1]]):+.4f}")
print(f"corr(week_ret, ret_prev_week)={corr([w['ret'] for w in W[1:]],[w['ret'] for w in W[:-1]]):+.4f}")
for lab, idxs in [("pre-peak 12w", range(max(0,pki-11), pki+1)), ("pre-peak 4w", range(pki-3, pki+1)),
                  ("DD first 4w", range(pki+1, pki+5)), ("DD last 4w", range(tri-3, tri+1)),
                  ("post-trough 4w", range(tri+1, min(len(W), tri+5)))]:
    sub = [W[i] for i in idxs]
    print(f"{lab}: weeks={[w['wk'] for w in sub]} cum={float(np.prod([1+w['ret'] for w in sub])-1):+.4f} "
          f"cand_mean={st.mean([w['cand'] for w in sub]):.3f} n_mean={st.mean([w['n'] for w in sub]):.3f} "
          f"ew_mean={st.mean([w['ew_mean'] for w in sub]):+.4f} neg={sum(w['ret']<0 for w in sub)}/{len(sub)}")
print("worst 10 weeks in DD interval:")
for w in sorted(W[pki+1:tri+1], key=lambda x: x["ret"])[:10]:
    print(f"  {w['wk']} ret={w['ret']:+.4f} n={w['n']} cand={w['cand']:.2f} ew_mean={w['ew_mean']:+.4f} nav={w['nav']:.4f}")
print("best 5 weeks in DD interval:")
for w in sorted(W[pki+1:tri+1], key=lambda x: -x["ret"])[:5]:
    print(f"  {w['wk']} ret={w['ret']:+.4f} n={w['n']} cand={w['cand']:.2f} ew_mean={w['ew_mean']:+.4f}")
# streaks
streak = mx = 0
for w in W[pki+1:tri+1]:
    streak = streak+1 if w["ret"] < 0 else 0; mx = max(mx, streak)
print(f"DD interval longest neg-week streak={mx} neg_weeks={sum(w['ret']<0 for w in W[pki+1:tri+1])}/{tri-pki}")
streak = mx = 0
for w in W:
    streak = streak+1 if w["ret"] < 0 else 0; mx = max(mx, streak)
print(f"ALL longest neg-week streak={mx}")
# cand quartile conditional week ret
qs = np.quantile([w["cand"] for w in W], [0.25, 0.5, 0.75])
print(f"cand week-mean quartiles={qs}")
for lab, sub in [("cand<=Q1", [w for w in W if w["cand"] <= qs[0]]), ("Q1<cand<=Q3", [w for w in W if qs[0] < w["cand"] <= qs[2]]),
                 ("cand>Q3", [w for w in W if w["cand"] > qs[2]])]:
    print(f"  {lab}: weeks={len(sub)} ret_mean={st.mean([w['ret'] for w in sub]):+.6f} neg_share={sum(w['ret']<0 for w in sub)/len(sub):.4f}")
# loss concentration in interval
net_sorted = sorted((r["_net"] for r in interval))
tot_loss = sum(x for x in net_sorted if x < 0)
for k in (5, 10, 20):
    print(f"DD worst{k} sum={sum(net_sorted[:k]):+.4f} share_of_gross_loss={sum(net_sorted[:k])/tot_loss:.4f}")
print("DD worst 10 trades:", [(r["entry_date"], r["code"], round(r["_net"],4), r["_cand"]) for r in sorted(interval, key=lambda r: r["_net"])[:10]])
# yearly all (P2)
print("\n== yearly (entry year, all) ==")
for y in sorted({r["entry_date"][:4] for r in closed}):
    stats([r for r in closed if r["entry_date"].startswith(y)], f"Y{y}")
print("\nformal_pass=0")
