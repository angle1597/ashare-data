# 2286 2281归一清单版本判据：版本不一致维持fail-closed（只判据不下单）

| P2固定表 | 值 |
|---|---|
| 样本数 | N/A（非回测，合成用例12个，标注SYNTHETIC；checks 12/12 PASS，数字复制output.txt） |
| 区间 | N/A（非回测） |
| 宇宙/ST/退市 | N/A（非回测） |
| 入场离场 | N/A（只判据不下单） |
| 成本0.25/0.5/1% | N/A（非回测，不编数） |
| 终值中位p10p90 | N/A |
| 最大回撤 | N/A |
| 两段2021-23/2024-26 | N/A |
| 逐年 | N/A |
| 按周t | N/A |
| 对照组差值t | N/A |
| 滚动样本外 | N/A |
| 结论一句 | 归一清单版本与基准版本精确一致才ENABLE_GATE_PASS（判据层）；不一致/缺失/同缺/空白/仅大小写或前后缀差异一律fail-closed维持NO_GO+STOP并列原因；正式过线0，只判据不下单。 |

可复跑命令：`cd ~/workspace/2286_task && python3 run.py > output.txt 2>&1`

## 判据定义

- 比对两字段：`list_version`（2281归一清单版本）、`baseline_version`（基准版本）。不做任何归一化处理（不去空白、不折大小写、不剥前后缀），逐字符精确相等才算一致。
- 启用条件（判据层）：两字段均有记录且精确一致 → `ENABLE_GATE_PASS`，reason=`version_exact_match`。这只是版本一致性门通过，不等于策略过线、不授权下单；正式过线0。
- 维持NO_GO+STOP条件（fail-closed）：版本不一致（`mismatch:version`，并细分`case_only_difference`/`prefix_suffix_difference`/`whitespace_only_difference`）；或任一字段缺失/空字符串/纯空白/`None`（`missing:list_version`/`missing:baseline_version`），含双方同缺/同空白（同缺不算一致，两侧原因都列）。不做部分放行、不以「只差大小写/前后缀」放行。
- 处置：不一致/缺失时维持NO_GO+STOP，先对齐到同一版本（重新生成归一清单或更新基准并留痕）或补齐版本记录，再以精确一致重新判；不得改判据、不得手工改写版本号凑一致。

## 合成用例结果（数字复制output.txt，全部SYNTHETIC）

| check | 用例 | decision | reasons |
|---|---|---|---|
| CHECK1 | exact_match | ENABLE_GATE_PASS | version_exact_match |
| CHECK2 | version_mismatch | NO_GO+STOP | mismatch:version |
| CHECK3 | list_missing_none | NO_GO+STOP | missing:list_version |
| CHECK4 | baseline_missing_none | NO_GO+STOP | missing:baseline_version |
| CHECK5 | both_missing | NO_GO+STOP | missing:list_version,missing:baseline_version |
| CHECK6 | list_blank | NO_GO+STOP | missing:list_version |
| CHECK7 | baseline_empty | NO_GO+STOP | missing:baseline_version |
| CHECK8 | both_blank_same | NO_GO+STOP | missing:list_version,missing:baseline_version |
| CHECK9 | case_only_diff | NO_GO+STOP | mismatch:version,case_only_difference |
| CHECK10 | prefix_diff | NO_GO+STOP | mismatch:version,prefix_suffix_difference |
| CHECK11 | suffix_diff | NO_GO+STOP | mismatch:version,prefix_suffix_difference |
| CHECK12 | whitespace_padded_diff | NO_GO+STOP | mismatch:version,whitespace_only_difference |

汇总（output.txt原样）：`CHECKS 12/12 PASS`；`FORMAL_PASS_CANDIDATES 0`。

## 局限

- 本项只定判据并以合成用例验证判据逻辑，未对2281归一清单与基准的真实版本记录作核实（真实版本未核实）；真实启用须以双方实际版本记录套用本判据。
- 版本号的命名/递增规则不在本项范围，未核实；命名口径不一致本身即按不一致处置。
- 非回测，无收益数字；不报过线候选，正式过线0。
