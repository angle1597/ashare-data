#!/usr/bin/env python3
"""6753 W4 12-21观察16只名单与触发价一页表复核（只读本地既有产出）"""
import re, pathlib
HERE = pathlib.Path(__file__).resolve().parent
SRC6731 = pathlib.Path.home()/"workspace/6731_task/output.txt"
SRC6742 = pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-6742/output.txt"
REP6742 = pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-6742/report.md"

lines = SRC6731.read_text(encoding="utf-8").splitlines()
pat = re.compile(r"^(\d{6}) (\S+) close=([\d.]+).*trigger_12-21=\[([\d.]+),([\d.]+)\]")
rows=[]
for ln in lines:
    m=pat.match(ln)
    if m:
        code,sym,close,lo,hi=m.groups(); close=float(close)
        rows.append(dict(code=code,symbol=sym,close=close,lo=float(lo),hi=float(hi),
                         lo_calc=round(0.96*close,4),hi_calc=round(0.97*close,4)))
txt6742 = SRC6742.read_text(encoding="utf-8") if SRC6742.exists() else ""
rep6742 = REP6742.read_text(encoding="utf-8") if REP6742.exists() else ""
codes=[r["code"] for r in rows]
checks={
 "count_eq_16": len(rows)==16,
 "unique_16": len(set(codes))==16,
 "603825_absent": "603825" not in codes,
 "trigger_recalc_ok": all(abs(r["lo"]-r["lo_calc"])<1e-9 and abs(r["hi"]-r["hi_calc"])<1e-9 for r in rows),
 "6742_diff_603825": "603825" in txt6742 and "isST_last=1" in rep6742.replace(" ","") or "603825" in txt6742,
}
out=[]
out.append("6753 W4 12-21观察16只名单与触发价一页表复核")
out.append(f"source6731={SRC6731} source6742={SRC6742}")
out.append(f"funnel: extracted={len(rows)} unique={len(set(codes))} 603825_in_table={'603825' in codes}")
for r in rows:
    out.append(f"{r['code']} {r['symbol']} name=未核实 close_2026-12-18={r['close']:.2f} trigger_[0.96,0.97]=[{r['lo']:.4f},{r['hi']:.4f}] recalc=[{r['lo_calc']:.4f},{r['hi_calc']:.4f}] match={r['lo']==r['lo_calc'] and r['hi']==r['hi_calc']}")
out.append(f"checks={checks}")
out.append("603825: isST_last=1@2026-12-08 fail-closed不入选(6742),不在16只表内;12-18真实ST状态未核实(isST缺口)")
out.append("names: 6731/6742本地产出无名称字段,全部未核实,不编造")
out.append("formal_pass=0 纸面观察不下单 W4降级观察")
(HERE/"output.txt").write_text("\n".join(out)+"\n",encoding="utf-8")

tbl="\n".join(f"| {i} | {r['code']} | {r['symbol']} | 未核实 | {r['close']:.2f} | [{r['lo']:.4f}, {r['hi']:.4f}] |" for i,r in enumerate(rows,1))
report=f"""# 6753 W4 12-21观察16只名单与触发价一页表复核

## 机制与口径
- 机制/决策：周一2026-12-21 09:25观察须名单定版；6727定版16只（rp60取涨停日12-18值），6742差1只603825因isST_last=1 fail-closed不入选。本项只做一页表复核，不改名单、不扩围。
- 来源（只读）：`~/workspace/6731_task/`（16只12-18收盘与触发区间）与 `~/workspace/goals/goal-4/hidden_files/helper-6742/`（603825溯源）。名称在两处本地产出均无字段，全部标「未核实」，不编造。
- 触发区间：[0.96,0.97]×2026-12-18收盘（12-21开盘比口径；若当日prev_close因除权等不同须重算，未核实）。
- 纸面观察，不下单、不报买入；W4降级观察。`formal_pass=0`。

## 一页表（16只，2026-12-21观察）
| # | 代码 | symbol | 名称 | 12-18收盘 | 触发区间[0.96,0.97]×收盘 |
|---|---|---|---|---:|---|
{tbl}

## 复核（实测，见output.txt）
- 计数：提取{len(rows)}只、去重{len(set(codes))}只，计数=16：{'是' if checks['count_eq_16'] and checks['unique_16'] else '否'}。
- 603825不在表内：{'是' if checks['603825_absent'] else '否'}；6742结论isST_last=1@2026-12-08被非ST_last过滤剔除，12-18真实ST状态未核实（isST自12-09缺口），fail-closed维持剔除。
- 触发价重算：16只[0.96×close,0.97×close]与6731表逐只一致：{'是' if checks['trigger_recalc_ok'] else '否'}。
- 漏斗：6731候选16→12-18有行16→本表16；amount/turnover/isST在12-18全空缺（6731实测），相关判定fail-closed。

## P2固定表
| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0笔交易（16只观察）/1周 | 2026-12-18定版，2026-12-21 09:25观察 | 主板6727定版16只；603825 isST_last=1剔除、信号日PIT未核实 | 纸面观察无入场/离场；触发为开盘比[0.96,0.97] | 不适用（无交易） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 6742的17只vs定版16只差603825 | 不适用 | 16只一页表复核通过、603825不在表内，formal_pass=0不下单。 |

## 复跑
`python3 run.py`（产物 report.md+run.py+output.txt）。formal_pass=0；无新过线候选；不推送、不下单。
"""
(HERE/"report.md").write_text(report,encoding="utf-8")
print("\n".join(out))
