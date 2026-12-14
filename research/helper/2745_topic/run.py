#!/usr/bin/env python3
"""2745 DAILY_2026-12-14夜间定版: parse HELPER_TODO4.md, emit report/output/DAILY. No new backtest."""
import re, json, pathlib
HERE = pathlib.Path(__file__).resolve().parent
TODO = HERE.parent / "HELPER_TODO4.md"
lines = TODO.read_text(encoding="utf-8").splitlines()
items = []
for l in lines:
    m = re.match(r"(\d+)\.\s", l)
    if m: items.append((int(m.group(1)), l))
checked = [(n,l) for n,l in items if "✅" in l]
today = [(n,l) for n,l in checked if "✅ 2026-12-14" in l and n <= 2740]
unchecked_le = [n for n,l in items if n <= 2740 and "✅" not in l]
def concl(n):
    for num,l in items:
        if num==n and "✅" in l: return l[l.find("✅")+1:].strip()
    return "未核实"
res = dict(numbered_lines=len(items), checked_lines=len(checked),
           today_20261214_to2740=len(today),
           today_range=[min(n for n,_ in today), max(n for n,_ in today)],
           unchecked_le2740=unchecked_le,
           unchecked_2741_2745=[n for n,l in items if 2741<=n<=2745 and "✅" not in l],
           formal_pass=0)
print(json.dumps(res, ensure_ascii=False, indent=1))
for n in (2734,2736,2738,2739,2740): print(n, concl(n))

section = f"""## 夜间定版（2745，截至2740）

- 今日打勾 **{len(today)} 项**（口径：HELPER_TODO4.md 中含「✅ 2026-12-14」且编号≤2740 的行，编号 {res['today_range'][0]}-{res['today_range'][1]}；累计✅行 {len(checked)}、编号行 {len(items)}，≤2740 未打勾 {unchecked_le} 共 {len(unchecked_le)} 项；2741-2745 未打勾 {res['unchecked_2741_2745']}），正式过线 **0**。
- 2734 中盘候选（当时报）：W4 中盘档中位 2.7071@0.5%、五线 5/5、奇半 5/5（候选33、中位1.6948）、偶半 5/5（候选50、中位1.9282），非小盘驱动（小0.9544/大0.9667均0/5）；但系三档事后胜出、未多重比较校正、分半样本薄，W4 合并奇4/5偶3/5仍不过。
- 2736 降级（定版口径）：索引级时点全过（20例160断言），但 CAP=前复权价×原始 liqaShare 水平失真（量级未核实）+事后选层，审计不背书，中盘候选**降级观察、formal_pass=0**；须原始价市值重算分档（2742）+多重校正（2741）+冻结预注册（2743）后才可再议，不换分半、不扫阈值救活。
- 2726-2740 十五项：除 2734 当时候选外其余全正式过线0；2737组合0/5、2740冷门×R1结构性不交0/5、2739证伪清单17方向（关闭10/观察4/口径陷阱3，中盘单列未证伪待纸面）。
- 明日纸面优先：①09:32 双轨台账（2738，W4_MID+W4_ALL、fail-closed、isST未知不出正式信号，首周2026-12-15..21全空0信号起步，不接cron不下单）；②2741多重校正/2742 CAP修正/2743预注册/2744容量滑点按序，只做冻结稳健性；③fail-closed维持（isST/amount/turnover补齐前正式名单空、观察严格分离，沿晚间二更）。
- 纪律：纸面 only、不动真钱不下单；五线全过须奇偶两半都5/5且审计背书才报过线候选，任一半/审计不过只写文件降级观察。

"""
prev_path = HERE / "DAILY_prev.md"
prev = prev_path.read_text(encoding="utf-8") if prev_path.exists() else "# DAILY 2026-12-14 helper汇总\n"
# replace title line, insert section after it; drop any prior定版 section (idempotent-ish)
prev = re.sub(r"## 夜间定版（2745.*?(?=\n## |\Z)", "", prev, flags=re.S)
parts = prev.split("\n", 1)
daily = "# DAILY 2026-12-14 helper汇总（夜间定版，截至2740；2745更新）\n\n" + section + (parts[1].lstrip("\n") if len(parts)>1 else "")
(HERE/"DAILY_2026-12-14.md").write_text(daily, encoding="utf-8")

report = f"""# 2745 DAILY_2026-12-14 夜间定版（截至2740）

## 结论一句
今日打勾 {len(today)} 项（2045-2740）、正式过线 0：2734 W4中盘曾报候选（中位2.7071、五线及奇偶两半均5/5），经2736审计因CAP前复权水平失真+事后选层降级观察，明日以2738双轨纸面台账与2741-2744冻结稳健性为先，不动真钱。

## P2 固定表（汇总项，无新回测；策略数字为2734/2736原值）

| 项目 | 数值 |
|---|---|
| 样本数 | 今日✅ {len(today)} 项（编号2045-2740）；累计✅行 {len(checked)}/{len(items)} 编号行；≤2740未打勾 {unchecked_le}；2741-2745未打勾 {res['unchecked_2741_2745']}；本项0新策略、0新回测 |
| 区间 | 2026-12-14 当日打勾；被汇总回测区间2021-01..2026-11（2734/2736原口径） |
| 宇宙与 ST/退市口径 | 主板3446、point-in-time isST（戳义未核实）、含退市为前项口径（覆盖未核实） |
| 入场与离场时点 | W4：首板次日开盘落前收[0.96,0.97]买、再下一日收盘卖顺延，T+1可执行 |
| 成本 0.25%/0.5%/1% 三列 | W4中盘终值中位 3.1146/2.7071/2.0432（2734原值）；W4合并 5.3617/3.7996/1.9034 |
| 终值中位 p10 p90（0.5%） | 中盘 2.7071（2.3685/3.0878）；奇半1.6948、偶半1.9282（候选33/50） |
| 最大回撤（0.5%） | 中盘中位 -0.2801（2734原值） |
| 两段 2021-23/2024-26（0.5%） | 中盘 1.8031/1.6203 |
| 逐年（0.5%） | 中盘 1.3267/1.147/1.1849/1.1067/1.3794/1.0614（2021..2026，六年全>1） |
| 按周等权 t | 中盘 vs等权1.03、vs0 2.084（2734原值） |
| 对照组及差值 t | 中盘同档随机对照0.8948、增量+1.8123 |
| 滚动样本外 | 逐年伪滚动非真OOS；真OOS=2738纸面台账自2026-12-15积累，未核实 |
| 结论一句 | 见文首：2736降级后正式过线0，中盘只观察待纸面/原始价重算 |

可复跑命令：`cd research/helper/2745_topic && python3 run.py > output.txt 2>&1`（读同目录上级 HELPER_TODO4.md 副本与 DAILY_prev.md，写 report.md/output.txt/DAILY_2026-12-14.md；仓库内复跑时 TODO 路径未核实，数字以 output.txt 为准）

## 明日纸面优先
1. 09:32 双轨台账（2738）：W4_MID+W4_ALL、fail-closed（isST未知不出正式信号）、首周全空起步，不接cron不下单。
2. 2741 多重比较校正 → 2742 原始价CAP修正 → 2743 冻结预注册 → 2744 容量滑点，按序做，不扫阈值不换分半。
3. fail-closed维持：isST/amount/turnover补齐前正式名单空（沿DAILY晚间二更）。

## 未核实清单
- CAP水平失真量级、isST戳义、退市覆盖、竞价全额成交、真OOS：均未核实（沿2736）。
- 本项只更新 research/helper/DAILY_2026-12-14.md 并新增 research/helper/2745_topic/，不改TODO及其他文件；纸面only。
"""
(HERE/"report.md").write_text(report, encoding="utf-8")
print("WROTE report.md DAILY_2026-12-14.md formal_pass=0")
