#!/usr/bin/env python3
"""4006 W4信号失效早预警诊断: paper only, 只诊断.
W4 (3072/3057口径): t日涨停(ret>=9.8%)、t-1/t-2无涨停、rp60<=0.5
(rp60=(C[t]-min C[t-59:t+1])/(max-min), 收盘价口径)、PIT非ST、C[t]>=3、
t+1开盘/ C[t]-1 in [-4%,-3%] 开盘买、C[t+2]收盘卖、扣0.5%.
全期含2020-12-30入场1笔 (锚199笔); 2021-25子集按入场年切.
滚动指标按入场日排序 (同日按代码), 知识日期=窗口末笔退出日C[t+2]日期
(指标只能在该日收盘后观测). 预设线: 滚动净均值<0、胜率<50%、左尾(<-5%)占比>20%;
窗口30/60两档全报. 事前可观测信号: 月笔数、低开带命中率(=成交笔/低开过滤前
合格候选)、月合格候选数, 预设线月笔数>=5/>=8、命中率>=10%(分母>=10).
不新增过滤、不调参、不报过线, formal_pass=0.
"""
import pathlib, datetime
from collections import defaultdict
import numpy as np

base = pathlib.Path.home() / "workspace/18w-work"
d = np.load(base / "data/cache_full5_v2.npz", allow_pickle=True)
b = np.load(base / "bs_aligned_v2.npz", allow_pickle=True)
O, C, H, L, V = d["O"], d["C"], d["H"], d["L"], d["V"]
days, syms = d["days"].astype(str), d["syms"].astype(str)
isST = b["isST"]
assert (days == b["days"].astype(str)).all() and (syms == b["syms"].astype(str)).all()
print(f"DATA {days[0]}..{days[-1]} shape={C.shape} syms={len(syms)}")

ret = np.full_like(C, np.nan); ret[1:] = C[1:] / C[:-1] - 1
limit = ret >= 0.098
funnel = dict(limit_noprior=0, rp=0, pregap=0, gap_hit=0)
pregap_by_entry = []   # (entry_date, hit_bool) 低开过滤前合格候选
trades = []
for t in range(60, len(days) - 2):
    cand = np.where(limit[t] & ~limit[t - 1] & ~limit[t - 2])[0]
    funnel['limit_noprior'] += len(cand)
    if len(cand) == 0:
        continue
    w = C[t - 59:t + 1][:, cand]
    lo, hi = np.nanmin(w, axis=0), np.nanmax(w, axis=0)
    rp = (C[t, cand] - lo) / np.where(hi > lo, hi - lo, np.nan)
    keep = rp <= 0.5
    cand, rp = cand[keep], rp[keep]
    funnel['rp'] += len(cand)
    if len(cand) == 0:
        continue
    gap = O[t + 1, cand] / C[t, cand] - 1
    filt = (~isST[t, cand]) & (C[t, cand] >= 3) & np.isfinite(O[t + 1, cand]) \
        & np.isfinite(C[t + 2, cand]) & (O[t + 1, cand] > 0)
    cand, rp, gap = cand[filt], rp[filt], gap[filt]
    funnel['pregap'] += len(cand)
    hit = (gap >= -0.04) & (gap <= -0.03)
    for j in range(len(cand)):
        pregap_by_entry.append((days[t + 1], bool(hit[j])))
    funnel['gap_hit'] += int(hit.sum())
    for j in np.where(hit)[0]:
        jj = int(cand[j]); gross = C[t + 2, jj] / O[t + 1, jj] - 1
        trades.append(dict(seq=0, sig=days[t], entry=days[t + 1], exit=days[t + 2],
                           sym=syms[jj], gross=gross, net=gross - 0.005,
                           gap=float(gap[j]), rp=float(rp[j])))
trades.sort(key=lambda x: (x['entry'], x['sym']))
for i, x in enumerate(trades, 1):
    x['seq'] = i
print(f"FUNNEL limit&noprior={funnel['limit_noprior']} +rp60<=0.5={funnel['rp']} "
      f"+nonST/price>=3/finite(pregap)={funnel['pregap']} +gap[-4%,-3%]={funnel['gap_hit']} "
      f"hit_rate={funnel['gap_hit']/funnel['pregap']*100:.2f}%")

def summ(rows):
    r = np.array([x['net'] for x in rows]) * 100
    g = np.array([x['gross'] for x in rows]) * 100
    return (f"n={len(r)} gross_mean%={g.mean():.3f} net_mean%={r.mean():.3f} "
            f"net_med%={np.median(r):.3f} win%={(r>0).mean()*100:.1f} "
            f"left<-5 n={(r<-5).sum()} left%={(r<-5).mean()*100:.1f}")

print("\n== 复现锚 (目标: 全期199笔毛均值+1.424%; 2026年77笔净-0.440%; 2021-25净+1.780%) ==")
print("ALL      " + summ(trades) + f" entry {trades[0]['entry']}..{trades[-1]['entry']}")
print("2021-25  " + summ([x for x in trades if '2021' <= x['entry'][:4] <= '2025']))
print("2026     " + summ([x for x in trades if x['entry'][:4] == '2026']))
print("pre-2026 " + summ([x for x in trades if x['entry'][:4] < '2026'])
      + " (含2020-12-30入场1笔, 故与2021-25子集差1笔)")
print("2026H1   " + summ([x for x in trades if '2026-01' <= x['entry'][:7] <= '2026-06']))
print("2026-07+ " + summ([x for x in trades if x['entry'][:7] >= '2026-07']))

# ---------- 滚动窗口 ----------
net = np.array([x['net'] for x in trades]) * 100
def rolling(W):
    out = []  # (seq_end, entry, know_date=exit, mean, win, left)
    for k in range(W, len(trades) + 1):
        r = net[k - W:k]; x = trades[k - 1]
        out.append((k, x['entry'], x['exit'], r.mean(), (r > 0).mean() * 100,
                    (r < -5).mean() * 100))
    return out

LINES = [('net_mean<0', lambda m, w, l: m < 0),
         ('win<50%', lambda m, w, l: w < 50),
         ('left>20%', lambda m, w, l: l > 20)]
first26 = next(x for x in trades if x['entry'][:4] == '2026')
print(f"\nfirst 2026 trade seq={first26['seq']} entry={first26['entry']} sym={first26['sym']}")
for W in (60, 30):
    roll = rolling(W)
    print(f"\n== ROLL{W} readings={len(roll)} (seq {roll[0][0]}..{roll[-1][0]}) ==")
    for name, pred in LINES:
        br = [r for r in roll if pred(r[3], r[4], r[5])]
        pre = [r for r in roll if r[1][:4] < '2026']
        pre_br = [r for r in pre if pred(r[3], r[4], r[5])]
        def fmt(r):
            if r is None:
                return "never"
            lead = (datetime.date(2026, 1, 1) - datetime.date.fromisoformat(r[2])).days
            return (f"seq={r[0]} entry={r[1]} know(exit)={r[2]} mean%={r[3]:.3f} "
                    f"win%={r[4]:.1f} left%={r[5]:.1f} lead_vs_2026-01-01={lead:+d}d")
        first = br[0] if br else None
        first25 = next((r for r in br if r[2] >= '2025-01-01'), None)
        # 持续破线: 自该读数起至样本末全部破线 (回望定义, 当时不可知, 仅标注)
        sust = None
        for i, r in enumerate(roll):
            if all(pred(q[3], q[4], q[5]) for q in roll[i:]):
                sust = r; break
        print(f"ROLL{W} {name}: first_ever[{fmt(first)}]")
        print(f"ROLL{W} {name}: first_know>=2025[{fmt(first25)}] "
              f"pre2026_breach_readings={len(pre_br)}/{len(pre)} "
              f"sustained_to_end_from[{fmt(sust)}]")
    last_pre = [r for r in roll if r[1][:4] < '2026'][-1]
    print(f"ROLL{W} last_pre2026_reading seq={last_pre[0]} entry={last_pre[1]} know={last_pre[2]} "
          f"mean%={last_pre[3]:.3f} win%={last_pre[4]:.1f} left%={last_pre[5]:.1f}")
    fin = roll[-1]
    print(f"ROLL{W} final seq={fin[0]} entry={fin[1]} know={fin[2]} mean%={fin[3]:.3f} "
          f"win%={fin[4]:.1f} left%={fin[5]:.1f} "
          f"min_mean%={min(r[3] for r in roll):.3f} max_mean%={max(r[3] for r in roll):.3f} "
          f"min_win%={min(r[4] for r in roll):.1f} max_left%={max(r[5] for r in roll):.1f}")
    print(f"ROLL{W} snapshots every20seq: " + " | ".join(
        f"seq{r[0]} {r[1]} m{r[3]:+.2f} w{r[4]:.0f} l{r[5]:.0f}"
        for r in roll if r[0] % 20 == 0 or r[0] == len(trades)))

# ---------- 事前可观测: 频率 / 命中率 ----------
mon_tr = defaultdict(list); mon_pre = defaultdict(lambda: [0, 0])
for x in trades:
    mon_tr[x['entry'][:7]].append(x)
for dt, h in pregap_by_entry:
    mon_pre[dt[:7]][0] += 1; mon_pre[dt[:7]][1] += int(h)
months = []
y, m = 2021, 1
while (y, m) <= (2026, 12):
    months.append(f"{y:04d}-{m:02d}"); m += 1
    if m == 13:
        y, m = y + 1, 1
print("\n== yearly (entry year; pregap/hit by would-be entry year) ==")
for yy in range(2020, 2027):
    rows = [x for x in trades if x['entry'][:4] == str(yy)]
    if not rows:
        continue
    pre = [h for dt, h in pregap_by_entry if dt[:4] == str(yy)]
    print(f"{yy} " + summ(rows) + f" pregap={len(pre)} hit%={np.mean(pre)*100:.2f} "
          f"gap_mean%={np.mean([x['gap'] for x in rows])*100:.3f} rp_mean={np.mean([x['rp'] for x in rows]):.3f}")
print("\n== monthly 2025-01..2026-12 (2026-12 partial, data to 2026-12-08) ==")
cum26 = []
for mo in months:
    if mo < '2025-01':
        continue
    rows = mon_tr.get(mo, []); pre, hit = mon_pre.get(mo, [0, 0])
    nm = np.mean([x['net'] for x in rows]) * 100 if rows else float('nan')
    if mo.startswith('2026'):
        cum26 += [x['net'] * 100 for x in rows]
    print(f"{mo} trades={len(rows)} net_mean%={nm:.3f} pregap={pre} "
          f"hit%={(hit/pre*100 if pre else float('nan')):.2f} "
          f"cum2026_n={len(cum26) if mo.startswith('2026') else '-'} "
          f"cum2026_net_mean%={(np.mean(cum26) if cum26 and mo.startswith('2026') else float('nan')):.3f}")
def period(lab, mos):
    ns = [len(mon_tr.get(mo, [])) for mo in mos]
    pre = sum(mon_pre.get(mo, [0, 0])[0] for mo in mos)
    hit = sum(mon_pre.get(mo, [0, 0])[1] for mo in mos)
    print(f"PERIOD {lab} months={len(mos)} trades={sum(ns)} trades/month={np.mean(ns):.2f} "
          f"max_month={max(ns)} pregap={pre} pregap/month={pre/len(mos):.1f} hit%={hit/pre*100:.2f}")
period('2021-25', [mo for mo in months if mo < '2026-01'])
period('2025H2', [mo for mo in months if '2025-07' <= mo <= '2025-12'])
period('2026-01..11', [mo for mo in months if '2026-01' <= mo <= '2026-11'])
for name, pred in [('month_trades>=5', lambda mo: len(mon_tr.get(mo, [])) >= 5),
                   ('month_trades>=8', lambda mo: len(mon_tr.get(mo, [])) >= 8),
                   ('hit>=10%(pregap>=10)',
                    lambda mo: mon_pre.get(mo, [0, 0])[0] >= 10
                    and mon_pre[mo][1] / mon_pre[mo][0] >= 0.10)]:
    hits = [mo for mo in months if pred(mo)]
    pre_hits = [mo for mo in hits if mo < '2026-01']
    print(f"EXANTE {name}: first={hits[0] if hits else 'never'} "
          f"first>=2025={next((mo for mo in hits if mo >= '2025-01'), 'never')} "
          f"months_pre2026={len(pre_hits)}/60 months_2026={len([mo for mo in hits if mo >= '2026-01'])}/12")

print("\nTRIALS diagnostic configs: rolling windows {30,60} x preset lines {mean<0,win<50,left>20} "
      "=6 breach checks + ex-ante lines {month>=5,month>=8,hit>=10%} =3; all reported, none selected as rule")
print("formal_pass=0 (diagnosis only, no new filter, no tuning, no pass claim)")
