#!/usr/bin/env python3
"""4032 回购价上限溢价分布 + 金额上限/成交额代理分布（只描述，不测收益不分档选优）

口径（写死）：
- 样本：4026 parsed_fields.csv 300篇中 cap_yuan 可解析 282 篇算溢价；
  其中 both（amt_high_wan 与 cap_yuan 双有）276 篇算金额代理。
- 前收 prev_close：bs_aligned_v2.npz 的 close_bs（名义未复权价，与 cache_full5_v2 的
  复权 C 在早期分叉，故不用 C），取公告日 announce_date 之前最后一个
  close_bs 有限的交易日收盘；记录与公告日的交易日间隔 gap_td（=1 为紧邻前一交易日，
  >1 表示停牌/缺数导致前收 stale）。假设：announce_date 为公告披露日，
  不区分盘前/盘后披露（未核实），统一用公告日前收，避免用公告日当日价。
- 溢价 premium = cap_yuan/prev_close - 1。
- 市值代理：本地 npz 无总股本/市值字段（bs: isST/amt/close_bs/days/syms；
  cache_full5: O/C/H/L/V/days/syms），不得编市值。代理 proxy_amt20 =
  amt_high_yuan / amt20，其中 amt20 = 前收日（含）往前20个交易日 amt（成交额，元）
  有限正值的均值，要求有效天数>=10；单位为「相当于多少个交易日的平均成交额」。
  非市值、代理未核实。另报 amt_high_wan 本身分布。
- 异常值不删样本；极端值计数并列清单（premium>1 或 premium<-0.3）。
"""
import csv, math, os
import numpy as np
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.expanduser("~/workspace/4026_task/parsed_fields.csv")
BS = os.path.expanduser("~/workspace/18w-work/bs_aligned_v2.npz")

def qstats(x):
    x = np.asarray([v for v in x if v is not None and math.isfinite(v)], dtype=float)
    if len(x) == 0:
        return None
    p = np.percentile(x, [10, 25, 50, 75, 90])  # 线性插值
    return dict(n=len(x), mean=float(x.mean()), p10=p[0], p25=p[1], med=p[2],
                p75=p[3], p90=p[4], mn=float(x.min()), mx=float(x.max()))

def fmt(tag, s, scale=1.0, unit=""):
    if s is None:
        print(f"{tag} n=0"); return
    f = lambda v: f"{v*scale:.4f}"
    print(f"{tag} n={s['n']} mean={f(s['mean'])}{unit} p10={f(s['p10'])} p25={f(s['p25'])} "
          f"med={f(s['med'])} p75={f(s['p75'])} p90={f(s['p90'])} min={f(s['mn'])} max={f(s['mx'])}")

def main():
    rows = list(csv.DictReader(open(SRC, encoding="utf-8")))
    d = np.load(BS, allow_pickle=True)
    days = [str(x) for x in d["days"]]; syms = [str(x) for x in d["syms"]]
    close = d["close_bs"].astype(float); amt = d["amt"].astype(float)
    print(f"SRC rows={len(rows)} bs_days={days[0]}..{days[-1]} ndays={len(days)} nsyms={len(syms)} fields={list(d.files)}")
    code2j = {s[2:]: j for j, s in enumerate(syms)}
    day_idx = {day: i for i, day in enumerate(days)}

    cap_rows = [r for r in rows if r["cap_yuan"].strip()]
    both_rows = [r for r in cap_rows if r["amt_high_wan"].strip()]
    print(f"FUNNEL total={len(rows)} cap_parsed={len(cap_rows)} both={len(both_rows)}")

    out = []; fails = Counter()
    for r in cap_rows:
        code = r["code"].strip().zfill(6); ad = r["announce_date"].strip()
        rec = dict(announce_date=ad, code=code, name=r["name"], art_code=r["art_code"],
                   cap_yuan=float(r["cap_yuan"]),
                   amt_high_wan=float(r["amt_high_wan"]) if r["amt_high_wan"].strip() else None,
                   prev_date="", prev_close=None, gap_td=None, premium=None,
                   amt20_yuan=None, amt20_days=0, proxy_amt20=None, fail="")
        j = code2j.get(code)
        if j is None:
            rec["fail"] = "code_not_in_universe"; fails[rec["fail"]] += 1; out.append(rec); continue
        # 公告日前最后一个交易日下标（days 为交易日历，二分）
        import bisect
        i_end = bisect.bisect_left(days, ad) - 1
        if i_end < 0:
            rec["fail"] = "announce_before_calendar"; fails[rec["fail"]] += 1; out.append(rec); continue
        i = i_end
        while i >= 0 and not (math.isfinite(close[i, j]) and close[i, j] > 0):
            i -= 1
        if i < 0:
            rec["fail"] = "no_finite_prev_close"; fails[rec["fail"]] += 1; out.append(rec); continue
        rec["prev_date"] = days[i]; rec["prev_close"] = float(close[i, j])
        rec["gap_td"] = i_end - i + 1  # 1=紧邻公告日前一交易日
        rec["premium"] = rec["cap_yuan"] / rec["prev_close"] - 1.0
        # amt20：前收日含往前20个交易日
        seg = amt[max(0, i - 19):i + 1, j]
        seg = seg[np.isfinite(seg) & (seg > 0)]
        rec["amt20_days"] = int(len(seg))
        if len(seg) >= 10:
            rec["amt20_yuan"] = float(seg.mean())
            if rec["amt_high_wan"] is not None:
                rec["proxy_amt20"] = rec["amt_high_wan"] * 1e4 / rec["amt20_yuan"]
        out.append(rec)

    matched = [r for r in out if r["premium"] is not None]
    print(f"MATCH cap_cohort={len(cap_rows)} matched={len(matched)} failed={len(cap_rows)-len(matched)} fails={dict(fails)}")
    gaps = Counter(r["gap_td"] for r in matched)
    print(f"GAP_TD dist={dict(sorted(gaps.items()))} gap_gt1={sum(v for k,v in gaps.items() if k>1)}")
    ad_is_td = sum(1 for r in matched if r["announce_date"] in day_idx)
    print(f"ANNOUNCE_DATE is_trading_day={ad_is_td}/{len(matched)} non_trading_day={len(matched)-ad_is_td}")

    prem = [r["premium"] for r in matched]
    print("== PREMIUM cap/prev_close-1 (fraction) ==")
    fmt("PREMIUM_ALL", qstats(prem))
    fmt("PREMIUM_GAP1_ONLY", qstats([r["premium"] for r in matched if r["gap_td"] == 1]))
    for lo, hi, lab in [(-9, 0, "<=0"), (0, 0.10, "(0,10%]"), (0.10, 0.30, "(10%,30%]"),
                        (0.30, 0.50, "(30%,50%]"), (0.50, 1.0, "(50%,100%]"), (1.0, 9, ">100%")]:
        c = sum(1 for v in prem if (v <= hi if lo == -9 else lo < v <= hi) if not (lab == ">100%" and v <= 1.0))
        if lab == ">100%":
            c = sum(1 for v in prem if v > 1.0)
        print(f"TAIL premium {lab} count={c} share={c/len(prem):.4f}")
    print(f"TAIL premium>50% count={sum(1 for v in prem if v>0.5)} share={sum(1 for v in prem if v>0.5)/len(prem):.4f}")

    print("== PREMIUM BY YEAR ==")
    by = defaultdict(list)
    for r in matched: by[r["announce_date"][:4]].append(r["premium"])
    for y in sorted(by):
        s = qstats(by[y]); print(f"YEAR {y} n={s['n']} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} mean={s['mean']:.4f} le0={sum(1 for v in by[y] if v<=0)}")

    both = [r for r in matched if r["amt_high_wan"] is not None]
    print(f"== AMOUNT PROXY (both cohort matched n={len(both)}; 非市值、代理未核实) ==")
    fmt("AMT_HIGH_WAN", qstats([r["amt_high_wan"] for r in both]))
    fmt("AMT_HIGH_YI", qstats([r["amt_high_wan"] / 1e4 for r in both]))
    prox = [r for r in both if r["proxy_amt20"] is not None]
    print(f"PROXY matched={len(prox)}/{len(both)} amt20_days_min={min((r['amt20_days'] for r in both), default=0)}")
    fmt("PROXY_AMT20_X", qstats([r["proxy_amt20"] for r in prox]))
    for thr in [1, 3, 5, 10, 20]:
        c = sum(1 for r in prox if r["proxy_amt20"] > thr)
        print(f"TAIL proxy>{thr}x count={c} share={c/len(prox):.4f}" if prox else f"TAIL proxy>{thr}x n=0")
    print("== PROXY BY YEAR ==")
    byp = defaultdict(list); bya = defaultdict(list)
    for r in prox: byp[r["announce_date"][:4]].append(r["proxy_amt20"])
    for r in both: bya[r["announce_date"][:4]].append(r["amt_high_wan"] / 1e4)
    for y in sorted(set(list(byp) + list(bya))):
        sp, sa = qstats(byp.get(y, [])), qstats(bya.get(y, []))
        print(f"YEAR {y} proxy_n={sp['n'] if sp else 0} proxy_med={sp['med']:.4f}" if sp else f"YEAR {y} proxy_n=0",
              f"amt_high_yi_n={sa['n']} amt_high_yi_med={sa['med']:.4f}" if sa else "")

    print("== EXTREMES (not deleted) premium>1 or premium<-0.3 ==")
    ext = sorted([r for r in matched if r["premium"] > 1.0 or r["premium"] < -0.3],
                 key=lambda r: r["premium"])
    print(f"EXTREME count={len(ext)}")
    for r in ext:
        print(f"EXTREME {r['announce_date']} {r['code']} {r['name']} cap={r['cap_yuan']} prev={r['prev_close']} "
              f"prev_date={r['prev_date']} gap_td={r['gap_td']} premium={r['premium']:.4f} art={r['art_code']}")
    top = sorted(matched, key=lambda r: -r["premium"])[:5]
    bot = sorted(matched, key=lambda r: r["premium"])[:5]
    for lab, lst in [("TOP5", top), ("BOT5", bot)]:
        for r in lst:
            print(f"{lab} {r['announce_date']} {r['code']} {r['name']} cap={r['cap_yuan']} prev={r['prev_close']} gap_td={r['gap_td']} premium={r['premium']:.4f}")

    for r in sorted(prox, key=lambda r: -r["proxy_amt20"])[:5]:
        print(f"PROXY_TOP5 {r['announce_date']} {r['code']} {r['name']} amt_high_wan={r['amt_high_wan']} "
              f"amt20_yuan={r['amt20_yuan']:.0f} proxy={r['proxy_amt20']:.4f} amt20_days={r['amt20_days']}")

    with open(os.path.join(BASE, "premium_detail.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
    print(f"WROTE premium_detail.csv rows={len(out)}")
    print("formal_pass=0 descriptive_only no_return_test no_bucket_selection")

if __name__ == "__main__":
    main()
