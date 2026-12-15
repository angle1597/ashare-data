#!/usr/bin/env python3
"""4099 W4资金容量: 5万/20万/100万按入场日成交额5%上限的可成交比例.
W4冻结中心格 (4057/4074同口径): t日涨停>=9.8%且前2日无涨停, 主板, PIT非ST,
价>=3, rp60<=0.5, t+1开盘gap[-4%,-3%]买, t+2收盘卖(hold=1, T+1可执行).
容量口径同4054/4073: 成交额=bs amt(元, 入场/离场日实际全天成交额, 缺失回退
C*V*100); 冲击单边=k*sqrt(单票金额/当日成交额), 往返=入场+离场,
k=0.05/0.10/0.20全报不挑, k假设未核实, 纸面滑点未核实.
5%上限截断: 每笔可成交金额=min(目标单票金额, 0.05*入场日成交额),
可成交比例=可成交/目标; 报等权均值/中位/p10/全额成交笔占比/汇总口径.
注意: 入场日全天成交额为事后量(开盘竞价时未知), 截断比例是事后上限估算, 未核实;
同日多票篮子等权拆分未计(按单票金额独立测), 真实竞价可成交量未核实.
主口径=中心格全部信号笔; 附单槽实际执行子集(同4057篮子跳过重叠)对照.
只测容量, 不改规则不调参. formal_pass=0.
"""
import sys, os, time, pathlib, math, csv, datetime
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
from collections import defaultdict
t0 = time.time(); W = pathlib.Path.home() / "workspace"
d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, V = d['O'].astype(float), d['C'].astype(float), d['V'].astype(float)
isST = bs['isST']; BS_AMT = bs['amt'].astype(float)
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"DATA T={len(days)} N={len(syms)} {days[0]}..{days[-1]}")
print("TARGET W4_center gap[-0.04,-0.03] rp60<=0.5 hold=1 amounts_wan=5/20/100 cap=5pct_entry_amt")

# ---- 候选池与中心格: 与4057/4074完全同口径 ----
ret = np.full_like(C, np.nan); ret[1:] = C[1:] / C[:-1] - 1
limit = ret >= 0.098
pool = []
funnel = 0
for t in range(60, len(days) - 2):
    if days[t][:4] < "2021": continue
    cand = np.where(limit[t] & ~limit[t-1] & ~limit[t-2] & main)[0]
    funnel += len(cand)
    if len(cand) == 0: continue
    w = C[t-59:t+1][:, cand]; lo = np.nanmin(w, axis=0); hi = np.nanmax(w, axis=0)
    rp = (C[t, cand] - lo) / np.where(hi > lo, hi - lo, np.nan)
    gap = O[t+1, cand] / C[t, cand] - 1
    ok = (~isST[t, cand]) & (C[t, cand] >= 3) & np.isfinite(O[t+1, cand]) & (O[t+1, cand] > 0) \
        & np.isfinite(rp) & np.isfinite(gap)
    for j in np.where(ok)[0]:
        jj = int(cand[j])
        if rp[j] <= 0.5 and -0.04 <= gap[j] <= -0.03 and np.isfinite(C[t+2, jj]):
            pool.append((t, t+1, t+2, jj, float(rp[j]), float(gap[j]),
                         float(C[t+2, jj] / O[t+1, jj] - 1)))
pool.sort(key=lambda x: (x[1], x[3]))
print(f"FUNNEL limit_cand={funnel} center_signals={len(pool)}")

def amt_at(t, i):
    a = BS_AMT[t, i]
    if np.isfinite(a) and a > 0: return float(a), 0
    return float(C[t, i] * np.nan_to_num(V[t, i]) * 100.0), 1

rows = []
for t, ent, ex, i, rp, gap, gross in pool:
    ea, efb = amt_at(ent, i); xa, xfb = amt_at(ex, i)
    rows.append(dict(sig=days[t], entry=days[ent], exit=days[ex], sym=syms[i],
                     rp=rp, gap=gap, gross=gross, entry_amt=ea, exit_amt=xa,
                     entry_fb=efb, exit_fb=xfb, year=int(days[ent][:4])))
# 单槽实际执行子集: 同入场日篮子, 下一入场日须>卖出日(hold=1)
by_day = defaultdict(list)
for r in rows: by_day[r['entry']].append(r)
exec_rows = []; last_exit = ""
baskets = 0
for et in sorted(by_day):
    if et <= last_exit: continue
    baskets += 1; exec_rows.extend(by_day[et]); last_exit = by_day[et][0]['exit']
weeks = len({datetime.date.fromisoformat(r['entry']).isocalendar()[:2] for r in rows})
print(f"SAMPLE signals={len(rows)} exec_trades={len(exec_rows)} baskets={baskets} indep_weeks={weeks} "
      f"entry_range={rows[0]['entry']}..{rows[-1]['entry']}")
print(f"AMT_OK entry_bs_missing_fallback={sum(r['entry_fb'] for r in rows)} "
      f"exit_bs_missing_fallback={sum(r['exit_fb'] for r in rows)} "
      f"entry_amt_le0={sum(1 for r in rows if r['entry_amt']<=0)}")

# ---- 中心格终值复现(单槽篮子复利, 同4057) ----
def term(cost):
    eq = peak = 1.0; dd = 0.0; last = ""; brets = []
    for et in sorted(by_day):
        if et <= last: continue
        r = float(np.mean([x['gross'] - cost for x in by_day[et]])); brets.append(r)
        eq *= 1 + r; last = by_day[et][0]['exit']
        peak = max(peak, eq); dd = min(dd, eq / peak - 1)
    b = np.array(brets)
    bt = float(b.mean() / (b.std(ddof=1) / math.sqrt(len(b))))
    return eq, dd, bt, float(b.mean())
for cost in (0.0025, 0.005, 0.01):
    eq, dd, bt, bm = term(cost)
    print(f"CENTER cost={cost*100:.2f}% term={eq:.4f} dd={dd:.4f} basket_mean%={bm*100:+.3f} basket_t={bt:+.3f}")
nets = np.array([r['gross'] - 0.005 for r in rows])
print(f"CENTER_ALLSIGNALS n={len(rows)} net_mean%={nets.mean()*100:+.3f} win%={(nets>0).mean()*100:.1f}")

def q(a):  # 万元
    return (f"p10={np.percentile(a,10)/1e4:.1f} p25={np.percentile(a,25)/1e4:.1f} "
            f"med={np.median(a)/1e4:.1f} p75={np.percentile(a,75)/1e4:.1f} "
            f"p90={np.percentile(a,90)/1e4:.1f} p99={np.percentile(a,99)/1e4:.1f} "
            f"min={a.min()/1e4:.1f} max={a.max()/1e4:.1f} (wan_yuan)")

def cap_block(lab, rs):
    ent = np.array([r['entry_amt'] for r in rs], float)
    ex = np.array([r['exit_amt'] for r in rs], float)
    ok = (ent > 0) & (ex > 0); ent, ex = ent[ok], ex[ok]
    print(f"ENTRY_AMT {lab} n={len(ent)} " + q(ent))
    print(f"EXIT_AMT {lab} n={len(ex)} " + q(ex))
    for amt_wan in (5, 20, 100):
        amt = amt_wan * 1e4; part = amt / ent
        fill = np.minimum(amt, 0.05 * ent); fr = fill / amt
        xfill = np.minimum(amt, 0.05 * ex); xfr = xfill / amt
        print(f"PART {lab} amt_wan={amt_wan} med_pct={np.median(part)*100:.4f} "
              f"p90_pct={np.percentile(part,90)*100:.4f} p99_pct={np.percentile(part,99)*100:.4f} "
              f"max_pct={part.max()*100:.4f} gt1pct_share={(part>0.01).mean():.4f} "
              f"gt5pct_share={(part>0.05).mean():.4f} gt5pct_n={int((part>0.05).sum())}/{len(part)}")
        print(f"FILL5 {lab} amt_wan={amt_wan} fill_ratio_mean={fr.mean():.4f} "
              f"fill_ratio_med={np.median(fr):.4f} fill_ratio_p10={np.percentile(fr,10):.4f} "
              f"full_fill_share={(fr>=1-1e-12).mean():.4f} agg_fill_ratio={fill.sum()/(len(fill)*amt):.4f} "
              f"mean_fill_wan={fill.mean()/1e4:.2f} exit_fill_ratio_mean={xfr.mean():.4f} "
              f"exit_gt5pct_share={(amt/ex>0.05).mean():.4f}")
        for k in (0.05, 0.10, 0.20):
            imp = k * (np.sqrt(part) + np.sqrt(amt / ex))
            print(f"IMPACT {lab} amt_wan={amt_wan} k={k:.2f} rt_med_pct={np.median(imp)*100:.4f} "
                  f"rt_p90_pct={np.percentile(imp,90)*100:.4f} rt_gt0.5pct_share={(imp>0.005).mean():.4f} (k未核实)")

cap_block("all_signals", rows)
cap_block("exec_subset", exec_rows)

# ---- 两段与逐年(主口径全部信号) ----
def seg_block(lab, rs):
    ent = np.array([r['entry_amt'] for r in rs], float)
    if len(ent) == 0:
        print(f"SEG {lab} n=0"); return
    s = f"SEG {lab} n={len(ent)} entry_amt_med_wan={np.median(ent)/1e4:.1f}"
    for amt_wan in (5, 20, 100):
        amt = amt_wan * 1e4; part = amt / ent
        fr = np.minimum(amt, 0.05 * ent) / amt
        s += f" | {amt_wan}wan gt5={(part>0.05).mean():.4f} fill_mean={fr.mean():.4f} part_med_pct={np.median(part)*100:.4f}"
    print(s)

seg_block("2021-23", [r for r in rows if r['year'] <= 2023])
seg_block("2024-26", [r for r in rows if r['year'] >= 2024])
for y in range(2021, 2027):
    seg_block(str(y), [r for r in rows if r['year'] == y])

# ---- 明细csv ----
out = pathlib.Path(__file__).parent / "trades_capacity.csv"
with open(out, "w", newline="") as f:
    wtr = csv.writer(f)
    wtr.writerow(["signal_date","entry_date","exit_date","sym","rp60","gap",
                  "entry_amt_wan","exit_amt_wan","part_5wan_pct","part_20wan_pct","part_100wan_pct",
                  "fill5_5wan","fill5_20wan","fill5_100wan","gross_pct","exec_subset"])
    exec_set = {id(r) for r in exec_rows}
    for r in rows:
        ea = r['entry_amt']
        wtr.writerow([r['sig'], r['entry'], r['exit'], r['sym'], f"{r['rp']:.4f}", f"{r['gap']:.4f}",
                      f"{ea/1e4:.1f}", f"{r['exit_amt']/1e4:.1f}"] +
                     [f"{a*1e4/ea*100:.4f}" for a in (5,20,100)] +
                     [f"{min(a*1e4,0.05*ea)/(a*1e4):.4f}" for a in (5,20,100)] +
                     [f"{r['gross']*100:+.3f}", int(id(r) in exec_set)])
print(f"CSV {out.name} rows={len(rows)}")
print("NOTE entry-day full-day amount is ex-post (unknown at open auction); 5pct truncation is an "
      "ex-post upper-bound estimate, unverified; basket equal-weight split not counted; "
      "impact k assumed unverified; paper slippage unverified")
print("TRIALS configs=1 frozen center cell x 3 amounts x 3 k, descriptive capacity only")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
