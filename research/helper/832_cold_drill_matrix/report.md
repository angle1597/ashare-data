# 832 冷门标注示例单列改错演练（覆盖矩阵）

| 样本数 | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1%三列 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（校验演练，无回测） | 不适用（演练日2026-12-12，假设误用日2026-12-14） | 不适用（校验演练，无回测） | 不适用（校验演练，无回测） | 不适用（校验演练，无回测） | 不适用（校验演练，无回测） | 不适用（校验演练，无回测） | 不适用（校验演练，无回测） | 不适用（校验演练，无回测） | 不适用（校验演练，无回测） | 不适用（校验演练，无回测） | 不适用（校验演练，无回测） | 36例单列改错矩阵预期与实跑36/36对上：应FAIL的20/20全拦截，不拦截盲区15/15如实标出（其中真盲区12例），无过线 |

可复跑命令：

```bash
python3 research/helper/832_cold_drill_matrix/run.py
```

输出原样存同目录 `output.txt`（退出码0）。`verdict=PASS` 只表示矩阵预期与实跑全对上，不表示校验拦截全部改错。

## 方法（数字来自 output.txt）

- 基线：822 自测正例（812 的21列表头 + CONVENTION 行 + 首数据行，`formal_nav_1pct=1.0`，BASE 对照退出码0）。每例只改一处。
- 校验：822 `check_first_row.py`（git sha bff6b889…，经827 upstream 原件复用）的 `EXPECTED`+`check()` 内嵌原文实跑，已核与原件逐字一致。822 实际只查：表头列数（20列专报、须恰21）、列名顺序全等、`formal_nav_1pct` 在 index16（与列名全等冗余）、CONVENTION 行存在且21字段、首数据行21字段、首数据行 `formal_nav_1pct` 可 float 解析。不查其他列数值/日期/门控取值、不查第2数据行起、不查数值范围——不查项一律标「不拦截」，不假装 FAIL。
- 827 标注示例 9/9 过为前提，本项只扩单列改错拦截面；不改 792/812/822/827 原文件。

## 覆盖矩阵

| 类别 | 例 | 单列改错 | 预期 | 实际退出码 | 结果 |
|---|---|---|---|---|---|
| 对照 | BASE | 无改错 | PASS | 0 | MATCH |
| 列数 | A1 | 删 notes 列（20列，formal 仍在） | FAIL | 1 | 拦截（注：消息仍称「缺 formal_nav_1pct」，与事实不符，属误导性提示） |
| 列数 | A2 | 删 formal_nav_1pct 列（20列，827同款） | FAIL | 1 | 拦截 |
| 列数 | A3 | 加 extra_col 列（22列） | FAIL | 1 | 拦截 |
| 列数 | A4/A5 | 首数据行删/加1字段（20/22字段） | FAIL | 1/1 | 拦截 |
| 列数 | A6 | CONVENTION 行删1字段（20字段） | FAIL | 1 | 拦截 |
| 列名 | B1 | notes→note | FAIL | 1 | 拦截 |
| 列名 | B2 | formal_nav_1pct→formal_nav_1_pct 拼写 | FAIL | 1 | 拦截 |
| 列名 | B3 | formal_nav_1pct 大小写改 | FAIL | 1 | 拦截 |
| 列名 | B4 | formal_nav_1pct 首尾加空格 | PASS（不拦截，校验 strip，良性） | 0 | 如实标不拦截 |
| 列名 | B5 | notes 列名改空 | FAIL | 1 | 拦截 |
| 列名 | B6 | signal/entry_index_level 列名互换 | FAIL | 1 | 拦截 |
| formal位置 | C1 | 与 formal_nav_0.5pct 互换（index15） | FAIL | 1 | 拦截 |
| formal位置 | C2 | 移到表尾 index20 | FAIL | 1 | 拦截 |
| formal位置 | C3 | 缺失但以 extra_col 凑满21列 | FAIL | 1 | 拦截 |
| formal位置 | C4/C5 | 重名顶替 shadow_and_nav_1pct / formal_nav_0.5pct | FAIL | 1/1 | 拦截 |
| 数值格式 | D1 | formal_nav_1pct=NA | FAIL | 1 | 拦截 |
| 数值格式 | D2 | formal_nav_1pct=空 | FAIL | 1 | 拦截 |
| 数值格式 | D3 | formal_nav_1pct=1.0% | FAIL | 1 | 拦截 |
| 数值格式 | D4 | formal_nav_1pct=1,000.0 千分位（引号内单字段） | FAIL | 1 | 拦截 |
| 数值格式 | D5/D6 | formal_nav_1pct=nan / inf | PASS（不拦截，float 可解析） | 0/0 | 真盲区 |
| 数值格式 | D7/D8 | formal_nav_1pct=-1.0 / 0 | PASS（不拦截，无范围查） | 0/0 | 真盲区 |
| 数值格式 | D9 | formal_nav_1pct=1_0（float=10.0） | PASS（不拦截） | 0 | 真盲区 |
| 数值格式 | D10 | formal_nav_1pct=全角１.０ | PASS（不拦截，float 可解析） | 0 | 真盲区 |
| 数值格式 | D11/D12 | 空格包 1.0 / 1e0 科学计数 | PASS（不拦截，良性合法 float） | 0/0 | 如实标不拦截 |
| 其他列 | E1 | formal_nav_0.5pct=NA | PASS（不拦截，不查） | 0 | 真盲区 |
| 其他列 | E2 | shadow_and_nav_1pct=空 | PASS（不拦截，不查） | 0 | 真盲区 |
| 其他列 | E3 | signal_index_level=abc | PASS（不拦截，不查） | 0 | 真盲区 |
| 其他列 | E4 | entry_date=not-a-date | PASS（不拦截，不查） | 0 | 真盲区 |
| 其他列 | E5 | signal_gate_open=9 | PASS（不拦截，不查门控取值） | 0 | 真盲区 |
| 其他列 | E6 | 第2数据行 formal_nav_1pct=NA | PASS（不拦截，只查首数据行） | 0 | 真盲区 |

计数（output.txt）：`cases_total=36 prediction_match=36/36`；`should_fail_intercepted=20/20`；`blind_not_intercepted=15/15`（B4,D5,D6,D7,D8,D9,D10,D11,D12,E1,E2,E3,E4,E5,E6），其中良性放行3例（B4/D11/D12）、真盲区12例（D5–D10、E1–E6）。

## 12-14 误用拦截面结论与边界

- 拦截面内可靠：列数增删、列名拼写/大小写/互换、formal_nav_1pct 移位/缺失凑数/重名、首行 formal 值非数字/空/百分号/千分位，20/20 当场 FAIL。
- 盲区须靠人工/后续校验补：formal 值 nan/inf/负数/零/下划线/全角数字、0.5%与影子净值列坏值、指数/日期/门控坏值、第2数据行起一切坏值，822 全放行；12-14 首记若只跑822，这些误填不会被拦（是否另有校验未核实）。
- A1 提示误导：任意删一列到20列都报「疑似误用792旧模板，缺 formal_nav_1pct」，删的不是 formal 时消息与事实不符，处置标注时须写明实际缺列。
- 演练非真实首记，无回测、无过线候选；首记执行方是否采用21列模板仍未核实。
