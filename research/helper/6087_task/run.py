#!/usr/bin/env python3
"""HELPER 6087: top20 winner commonality, ex-ante audit.

Parses ~/workspace/top20-10day-daily.md, extracts per-period
ex-ante (baseline-known) signals vs ex-post (unusable) features,
and prints the P2 fixed table. No backtest is run: the source has
no control group / denominator, so formal_pass=0 by construction.
"""
import hashlib
import re
from collections import Counter
from pathlib import Path

SRC = Path.home() / "workspace" / "top20-10day-daily.md"


def grab(pattern, text, fmt):
    m = re.search(pattern, text)
    return fmt.format(*m.groups()) if m else None


def main():
    raw = SRC.read_bytes()
    text = raw.decode("utf-8")
    sha = hashlib.sha256(raw).hexdigest()

    heads = list(re.finditer(r"^## (\d{4}-\d{2}-\d{2})（(第.+?期)）", text, re.M))
    periods = []
    for i, h in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        sec = text[h.start():end]
        date, label = h.group(1), h.group(2)

        codes = re.findall(r"^\|\d+\|(\d{6})\|", sec, re.M)
        bullet_m = re.search(r"^- 启动前信号（([^）]+)）[：:](.*)$", sec, re.M)
        baseline = bullet_m.group(1) if bullet_m else "未报告"
        bullet = bullet_m.group(2) if bullet_m else ""

        # --- ex-ante fields actually reported (missing = not reported) ---
        ex_ante = []
        v = grab(r"(\d+)只60日相对位置≤([\d.]+)", bullet,
                 "60日位置≤{1}: {0}/20")
        ex_ante.append(v or "60日位置计数:未报告")
        v = grab(r"(\d+)只启动前20日涨幅≤0%", bullet,
                 "启动前20日涨幅≤0%: {0}/20")
        if v is None:
            v = grab(r"(\d+)只≤\+5%", bullet, "启动前20日涨幅≤+5%: {0}/20")
        ex_ante.append(v or "启动前20日涨幅计数:未报告")
        v = grab(r"启动前20日涨幅中位(-?[\d.]+%)", bullet,
                 "启动前20日涨幅中位{0}")
        if v is None:
            v = grab(r"[、，]中位(-?[\d.]+%)", bullet,
                     "启动前20日涨幅中位{0}")
        if v:
            ex_ante.append(v)
        v = grab(r"启动前5日成交额中位约([\d.]+亿)", bullet,
                 "启动前5日成交额中位约{0}")
        if v:
            ex_ante.append(v)
        if "量比启动前并不放大" in bullet:
            v = grab(r"多数([\d.]+-[\d.]+)", bullet, "量比启动前多数{0}(未放大)")
            if v:
                ex_ante.append(v)

        # --- ex-post features: known only after the 10-day rise ---
        concl = re.search(r"前20中位涨幅\+([\d.]+)%、平均([\d.]+)个涨停日", sec)
        ex_post = []
        if concl:
            ex_post.append(f"10日中位涨幅+{concl.group(1)}%")
            ex_post.append(f"平均{concl.group(2)}个涨停日")
        ex_post += ["题材/龙头-跟风标签", "当日涨跌与成交额(派发量)",
                    "涨后异动/澄清公告", "反包/退潮标签", "还能不能涨判定"]

        periods.append(dict(date=date, label=label, baseline=baseline,
                            codes=codes, ex_ante="; ".join(ex_ante),
                            ex_post="; ".join(ex_post)))

    print("HELPER 6087 top20赢家共性事前化")
    print(f"source={SRC} sha256={sha}")
    print(f"periods={len(periods)} latest={periods[-1]['date']}"
          f"({periods[-1]['label']}) rows_per_period="
          f"{[len(p['codes']) for p in periods]}")
    print()
    print("|期次|事前信号|事后不可用|formal_pass|")
    print("|---|---|---|---|")
    for p in periods:
        print(f"|{p['label']} {p['date']}(基准{p['baseline']})"
              f"|{p['ex_ante']}|{p['ex_post']}|0|")
    print()
    # Overlap: consecutive top-20 windows share most names -> not independent.
    for a, b in zip(periods, periods[1:]):
        keep = len(set(a["codes"]) & set(b["codes"]))
        print(f"overlap {a['date']}->{b['date']}: 留榜{keep}/20")
    cnt = Counter(c for p in periods for c in p["codes"])
    print(f"unique_codes={len(cnt)} total_slots={sum(cnt.values())} "
          f"codes_in_>=3_periods={sum(1 for v in cnt.values() if v >= 3)}")
    # Field coverage across periods (inconsistent reporting check).
    print("field_coverage: 60日位置计数 "
          f"{sum('未报告' not in p['ex_ante'].split(';')[0] for p in periods)}/5期; "
          "启动前成交额中位 "
          f"{sum('成交额中位' in p['ex_ante'] for p in periods)}/5期; "
          "量比 "
          f"{sum('量比' in p['ex_ante'] for p in periods)}/5期")
    print("denominator/control_group: 无(源文件只列赢家,未统计同条件未涨者)")
    print("backtest_run: 无(无入场/出场规则,无T+1可执行检验,无五线判定)")
    print("formal_pass=0")


if __name__ == "__main__":
    main()
