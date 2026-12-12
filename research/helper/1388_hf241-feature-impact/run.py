#!/usr/bin/env python3
"""1388: HF 241根口径对03项特征定义的偏移核算。只读1385 retained(10只/116股日),不下载。
03旧定义(经PAT拉 report.md 核实): 每股日241根(09:30-11:30共121 + 13:01-15:00共120);
 open5_ret=close(09:34)/open(09:30)-1, 量=09:30-09:34五根和;
 tail30_ret=close(15:00)/open(14:30)-1, 量=14:30-15:00和(31根);
 day_ret=close(15:00)/open(09:30)-1; high_time=当日high首次最大值分钟。
本项对比: 开盘5分 B=09:31-09:35; 尾盘 B=14:31-15:00(严格30根) C=按240假设序号切[210:240]=14:30-14:59(漏收盘竞价);
 去掉09:30根后 high/low 时点与值变化。试次=1组定义对比,0参数搜索,无策略/无收益结论。
"""
import sys, os, glob, collections, statistics, math
sys.path.insert(0, "/tmp/pylibs")
import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
RET = os.environ.get("RETAINED_DIR", os.path.join(HERE, "..", "..",
      "helper-0657-1213", "1385_hf-stream-execute", "retained"))

def q(xs, p):
    xs = sorted(xs); n = len(xs)
    if n == 0: return float("nan")
    if n == 1: return xs[0]
    k = (n - 1) * p; f = int(k); c = min(f + 1, n - 1)
    return xs[f] + (xs[c] - xs[f]) * (k - f)

def desc(name, xs, unit=""):
    xs = [x for x in xs if x == x]
    print(f"{name} n={len(xs)} mean={statistics.mean(xs):.6f} median={q(xs,.5):.6f} "
          f"p10={q(xs,.1):.6f} p90={q(xs,.9):.6f} min={min(xs):.6f} max={max(xs):.6f}{unit}")

def corr(a, b):
    pairs = [(x, y) for x, y in zip(a, b) if x == x and y == y]
    ma = statistics.mean(x for x, _ in pairs); mb = statistics.mean(y for _, y in pairs)
    num = sum((x-ma)*(y-mb) for x, y in pairs)
    den = math.sqrt(sum((x-ma)**2 for x, _ in pairs) * sum((y-mb)**2 for _, y in pairs))
    return num/den if den else float("nan")

files = sorted(glob.glob(os.path.join(RET, "*.parquet")))
print(f"FUNNEL retained_files={len(files)} dir={RET}")
days = []  # (code, date, {hhmm: (o,h,l,c,v)}, ordered list)
for f in files:
    code = os.path.basename(f)[:-8]
    t = pq.read_table(f).to_pylist()
    by = collections.defaultdict(list)
    for r in t: by[r["datetime"].date()].append(r)
    for d, rows in sorted(by.items()):
        rows.sort(key=lambda r: r["datetime"])
        days.append((code, d, rows))
print(f"FUNNEL stock_days={len(days)} codes={len(set(c for c,_,_ in days))} "
      f"date_range={min(d for _,d,_ in days)}..{max(d for _,d,_ in days)}")
print("BARS_PER_DAY", dict(collections.Counter(len(r) for _,_,r in days)))
print("FIRST_BAR", dict(collections.Counter(r[0]["datetime"].strftime("%H:%M") for _,_,r in days)),
      "LAST_BAR", dict(collections.Counter(r[-1]["datetime"].strftime("%H:%M") for _,_,r in days)),
      "BAR121_idx120", dict(collections.Counter(r[120]["datetime"].strftime("%H:%M") for _,_,r in days)),
      "BAR122_idx121", dict(collections.Counter(r[121]["datetime"].strftime("%H:%M") for _,_,r in days)))
print("YEAR_N", dict(sorted(collections.Counter(d.year for _,d,_ in days).items())))
print(f"SEG_2021_23 n={sum(1 for _,d,_ in days if d.year<=2023)} SEG_2024_26 n={sum(1 for _,d,_ in days if d.year>=2024)}")
print("TRIALS definition_sets=1 param_search=0")

R = []
for code, d, rows in days:
    m = {r["datetime"].strftime("%H:%M"): r for r in rows}
    assert len(m) == 241 and "09:30" in m and "15:00" in m
    day_vol = sum(r["volume"] for r in rows)
    def ret(t0, t1): return m[t1]["close"]/m[t0]["open"]-1
    def vol(t0, t1):
        return sum(r["volume"] for r in rows if t0 <= r["datetime"].strftime("%H:%M") <= t1)
    hi = max(r["high"] for r in rows); lo = min(r["low"] for r in rows)
    ht = next(r["datetime"].strftime("%H:%M") for r in rows if r["high"] == hi)
    lt = next(r["datetime"].strftime("%H:%M") for r in rows if r["low"] == lo)
    rows2 = rows[1:]  # drop 09:30
    hi2 = max(r["high"] for r in rows2); lo2 = min(r["low"] for r in rows2)
    ht2 = next(r["datetime"].strftime("%H:%M") for r in rows2 if r["high"] == hi2)
    lt2 = next(r["datetime"].strftime("%H:%M") for r in rows2 if r["low"] == lo2)
    def mins(s): return int(s[:2])*60+int(s[3:])
    R.append(dict(code=code, date=d, day_vol=day_vol,
        flat930=int(m["09:30"]["open"]==m["09:30"]["high"]==m["09:30"]["low"]==m["09:30"]["close"]),
        vol930_share=m["09:30"]["volume"]/day_vol if day_vol else float("nan"),
        vol931_share=m["09:31"]["volume"]/day_vol if day_vol else float("nan"),
        vol930_over_931=m["09:30"]["volume"]/m["09:31"]["volume"] if m["09:31"]["volume"] else float("nan"),
        close930_vs_open931=m["09:31"]["open"]/m["09:30"]["close"]-1,
        open930_vs_open931=m["09:31"]["open"]/m["09:30"]["open"]-1,
        open5A=ret("09:30","09:34"), open5B=ret("09:31","09:35"),
        open5A_volshare=vol("09:30","09:34")/day_vol if day_vol else float("nan"),
        open5B_volshare=vol("09:31","09:35")/day_vol if day_vol else float("nan"),
        tailA=ret("14:30","15:00"), tailB=ret("14:31","15:00"), tailC=ret("14:30","14:59"),
        tailA_volshare=vol("14:30","15:00")/day_vol if day_vol else float("nan"),
        tailB_volshare=vol("14:31","15:00")/day_vol if day_vol else float("nan"),
        tailC_volshare=vol("14:30","14:59")/day_vol if day_vol else float("nan"),
        vol1500_share=m["15:00"]["volume"]/day_vol if day_vol else float("nan"),
        vol1430_share=m["14:30"]["volume"]/day_vol if day_vol else float("nan"),
        dayA=ret("09:30","15:00"), dayB=ret("09:31","15:00"),
        ht=ht, lt=lt, ht_shift=mins(ht2)-mins(ht), lt_shift=mins(lt2)-mins(lt),
        hi_drop930=hi2/hi-1, lo_drop930=lo2/lo-1))
n = len(R)
print(f"ZERO_DAY_VOL n={sum(1 for r in R if r['day_vol']==0)}")
print("== 09:30竞价根 vs 09:31 ==")
print(f"flat930_OHLC_all_equal n={sum(r['flat930'] for r in R)}/{n} frac={sum(r['flat930'] for r in R)/n:.4f}")
for k in ["vol930_share","vol931_share","vol930_over_931","close930_vs_open931","open930_vs_open931"]:
    desc(k, [r[k] for r in R])
print("== 开盘5分钟 A=09:30-09:34(03旧) vs B=09:31-09:35(去竞价根) ==")
for k in ["open5A","open5B"]:
    desc(k, [r[k] for r in R])
desc("open5_diff_B_minus_A", [r["open5B"]-r["open5A"] for r in R])
desc("open5_absdiff", [abs(r["open5B"]-r["open5A"]) for r in R])
print(f"open5_sign_flip n={sum(1 for r in R if (r['open5A']>0)!=(r['open5B']>0) and r['open5A']!=0 and r['open5B']!=0)}/{n} "
      f"corr_A_B={corr([r['open5A'] for r in R],[r['open5B'] for r in R]):.4f}")
for k in ["open5A_volshare","open5B_volshare"]:
    desc(k, [r[k] for r in R])
desc("open5_volshare_diff_B_minus_A", [r["open5B_volshare"]-r["open5A_volshare"] for r in R])
print("== 尾盘 A=14:30-15:00共31根(03旧) B=14:31-15:00共30根 C=序号[210:240]=14:30-14:59(240假设误切) ==")
print("IDX_CHECK idx210/211/239/240 =", [days[0][2][i]["datetime"].strftime("%H:%M") for i in (210,211,239,240)],
      " last30_idx211_240=", days[0][2][211]["datetime"].strftime("%H:%M"), "-", days[0][2][240]["datetime"].strftime("%H:%M"))
for k in ["tailA","tailB","tailC"]:
    desc(k, [r[k] for r in R])
desc("tail_diff_B_minus_A", [r["tailB"]-r["tailA"] for r in R])
desc("tail_absdiff_B_A", [abs(r["tailB"]-r["tailA"]) for r in R])
desc("tail_diff_C_minus_A", [r["tailC"]-r["tailA"] for r in R])
desc("tail_absdiff_C_A", [abs(r["tailC"]-r["tailA"]) for r in R])
print(f"tail_sign_flip_B n={sum(1 for r in R if (r['tailA']>0)!=(r['tailB']>0) and r['tailA']!=0 and r['tailB']!=0)}/{n} "
      f"tail_sign_flip_C n={sum(1 for r in R if (r['tailA']>0)!=(r['tailC']>0) and r['tailA']!=0 and r['tailC']!=0)}/{n} "
      f"corr_tailA_B={corr([r['tailA'] for r in R],[r['tailB'] for r in R]):.4f} corr_tailA_C={corr([r['tailA'] for r in R],[r['tailC'] for r in R]):.4f}")
for k in ["tailA_volshare","tailB_volshare","tailC_volshare","vol1500_share","vol1430_share"]:
    desc(k, [r[k] for r in R])
desc("tail_volshare_diff_B_minus_A", [r["tailB_volshare"]-r["tailA_volshare"] for r in R])
desc("tail_volshare_diff_C_minus_A", [r["tailC_volshare"]-r["tailA_volshare"] for r in R])
print("== 全日 day_ret A=open09:30(03旧) vs B=open09:31 ==")
desc("day_diff_B_minus_A", [r["dayB"]-r["dayA"] for r in R])
desc("day_absdiff", [abs(r["dayB"]-r["dayA"]) for r in R])
print("== 日内最高/最低时点 去掉09:30根的影响 ==")
print(f"high_time_at_0930 n={sum(1 for r in R if r['ht']=='09:30')}/{n} frac={sum(1 for r in R if r['ht']=='09:30')/n:.4f} "
      f"low_time_at_0930 n={sum(1 for r in R if r['lt']=='09:30')}/{n} frac={sum(1 for r in R if r['lt']=='09:30')/n:.4f}")
print(f"high_time_changed n={sum(1 for r in R if r['ht_shift']!=0)}/{n} low_time_changed n={sum(1 for r in R if r['lt_shift']!=0)}/{n}")
desc("high_time_shift_min_changed_only", [r["ht_shift"] for r in R if r["ht_shift"]!=0])
desc("low_time_shift_min_changed_only", [r["lt_shift"] for r in R if r["lt_shift"]!=0])
desc("day_high_change_drop930", [r["hi_drop930"] for r in R])
desc("day_low_change_drop930", [r["lo_drop930"] for r in R])
print(f"high_time_0930_1000 frac={sum(1 for r in R if '09:30'<=r['ht']<='10:00')/n:.4f} (03旧73只为0.550,样本不同仅对照)")
print("== 分年 open5_absdiff中位 / tail_absdiff_B_A中位 ==")
for y in sorted(set(r["date"].year for r in R)):
    sub = [r for r in R if r["date"].year == y]
    print(f"YEAR {y} n={len(sub)} open5_absdiff_med={q([abs(r['open5B']-r['open5A']) for r in sub],.5):.6f} "
          f"tailB_absdiff_med={q([abs(r['tailB']-r['tailA']) for r in sub],.5):.6f} "
          f"vol930_share_med={q([r['vol930_share'] for r in sub],.5):.6f}")
for lab, sub in [("SEG2021_23",[r for r in R if r["date"].year<=2023]),("SEG2024_26",[r for r in R if r["date"].year>=2024])]:
    print(f"{lab} n={len(sub)} open5_absdiff_med={q([abs(r['open5B']-r['open5A']) for r in sub],.5):.6f} "
          f"tailB_absdiff_med={q([abs(r['tailB']-r['tailA']) for r in sub],.5):.6f}")
print("VERDICT_INPUT old03_timestamp_based=YES bars241_already open5_0930_0934 tail_1430_1500_31bars")
print("DONE")
