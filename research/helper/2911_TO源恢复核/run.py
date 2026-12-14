#!/usr/bin/env python3
"""2911 TO逐日源恢复方案核: parse 2906 prior report/output, print checklist.
Checklist only: no external fetching, no paper start. Stdlib only.
"""
import re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CANDIDATES = [
    HERE.parent / "prior",
    HERE.parent.parent / "prior",
    Path.home() / "workspace/goals/goal-4/hidden_files/helper-20261215-0017/prior",
]

def find_prior():
    for d in CANDIDATES:
        r = d / "2906_MID纸面前置_report.md"
        o = d / "2906_MID纸面前置_output.txt"
        if r.exists() and o.exists():
            return r, o
    return None, None

def grab(pat, text, name, cast=float):
    m = re.search(pat, text)
    assert m, f"parse failed: {name}"
    return cast(m.group(1).replace(",", ""))

def main():
    rp, op = find_prior()
    assert rp, "prior 2906 files not found in any candidate dir"
    rep, out = rp.read_text(encoding="utf-8"), op.read_text(encoding="utf-8")
    print(f"PRIOR report={rp}")
    print(f"PRIOR output={op}")

    rows = grab(r"PANEL rows=([\d,]+)", out, "rows", int)
    finite = grab(r"TO finite=([\d,]+) blank=", out, "finite", int)
    blank = grab(r"blank=([\d,]+) finite_rate", out, "blank", int)
    rate = grab(r"finite_rate=([\d.]+)%", out, "rate")
    last_finite = re.search(r"TO finite date range [\d-]+..([\d-]+)", out).group(1)
    sina_rows = grab(r"sina_kline rows=([\d,]+) finite=0", out, "sina_rows", int)
    zero_days = grab(r"zero_finite_days=(\d+)", out, "zero_days", int)
    p50 = grab(r"p50=([\d.]+)", out, "p50")
    p99 = grab(r"p99=([\d.]+)", out, "p99")
    vmax = grab(r"p100=([\d.]+)", out, "max")
    jump_med = grab(r"median_abs_chg=([\d.]+)%", out, "jump_med")
    gt20 = grab(r"abs_chg>20%: \d+ \(([\d.]+)%\)", out, "gt20")
    gt1 = grab(r"abs_chg>1%: \d+ \(([\d.]+)%\)", out, "gt1")
    cache_rate = grab(r"local_v2_cache rows=[\d,]+ finite=[\d,]+ rate=([\d.]+)%", out, "cache_rate")
    q33 = grab(r"q33=([\d.]+)", rep, "q33")
    q67 = grab(r"q67=([\d.]+)", rep, "q67")
    missing_dates = re.findall(r"^  (2026-12-\d\d) rows=\d+ finite=0$", out, re.M)

    # consistency asserts (2906 numbers, verbatim)
    assert rows == 2316429 and finite == 2301535 and blank == 14894
    assert finite + blank == rows
    assert abs(finite / rows * 100 - rate) < 0.001
    assert last_finite == "2026-12-08" and sina_rows == 12766 and zero_days == 4
    assert missing_dates == ["2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14"], missing_dates
    assert abs(p50 - 1.6773) < 1e-9 and abs(vmax - 91.6783) < 1e-9
    print(f"\n断供段 rows={rows} finite={finite} rate={rate:.4f}% last_finite={last_finite}")
    print(f"断供段 sina_rows={sina_rows} finite=0 zero_days={zero_days} dates={','.join(missing_dates)}")
    print(f"历史口径 cache_rate={cache_rate:.4f}% p50={p50} p99={p99} max={vmax} q33={q33} q67={q67}")
    print(f"自洽代理 jump_median={jump_med}% gt1={gt1}% gt20={gt20}%")

    # Alternative-source checklist: availability/calibre/timing all UNVERIFIED
    # (this item does no fetching; nothing below asserts a source works).
    sources = [
        ("S0 现行新浪K线补数", "已证无turnover字段(12766行有限0)", "无字段", "不适用", "BLOCKED(已排除)"),
        ("S1 local_v2_cache原渠道续供", "未核实(止于2026-12-08,续供渠道未明)", "历史口径本身(基准)", "未核实", "未核实"),
        ("S2 Tushare daily_basic turnover_rate", "未核实(未接通/权限/积分未核)", "未核实(分母/百分数待对齐)", "未核实(更新时刻待实测)", "未核实"),
        ("S3 BaoStock turn", "未核实(未接通)", "未核实(分母/单位待对齐)", "未核实", "未核实"),
        ("S4 东财push2系换手字段", "未核实(沙箱曾阻断,本项未重试)", "未核实", "未核实", "未核实"),
        ("S5 交易所/行情商日线接口换手字段", "未核实(具体接口未定)", "未核实", "未核实", "未核实"),
        ("S6 自算 volume/流通股本", "未核实(逐日流通股本源未接通)", "未核实(股本变动日处理待定)", "未核实(依赖股本源时点)", "未核实"),
        ("S7 伴随字段 isST/amount 逐日源", "未核实(新浪段同为空)", "未核实", "未核实", "未核实(B4)"),
    ]
    print("\n替代源逐项核(只清单不抓取;无证据=未核实)")
    print(f"{'源':<38}{'可得性':<34}{'口径':<30}{'14:30前时点':<26}状态")
    for s in sources:
        print(f"{s[0]:<38}{s[1]:<34}{s[2]:<30}{s[3]:<26}{s[4]}")
    n_unverified = sum(1 for s in sources if s[4].startswith("未核实"))
    print(f"\nsources_total={len(sources)} blocked_excluded=1 unverified={n_unverified} verified_available=0")

    print("\n验收门(沿2906影子方案,数值待冻结): 连续5交易日影子;覆盖>=99%(volume>0股);"
          "到货<=t日14:30(内部目标s日21:00);中位∈[0.5,5];跳变>20%<=0.1%;"
          "重叠段相对差>1%占比<=1%;403/429停并记录")
    print("VERDICT checklist only; no fetching; paper NOT started; formal_pass=0")
    print("DONE")

if __name__ == "__main__":
    main()
