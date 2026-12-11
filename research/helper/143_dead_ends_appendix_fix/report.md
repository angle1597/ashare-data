# 143 DEAD_ENDS appendix 三处修正预览（按132）

非回测，无新数字；不改 `research/helper/DEAD_ENDS.md`、130 appendix、HELPER_TODO 原文件，不新增证伪结论。
来源（PAT get-file，2026-12-11 拉取）：`research/HELPER_TODO.md` 第143/132/97/83/85行、
`research/helper/132_dead_ends_merge_preview/report.md`、`research/helper/130_dead_ends_check/report.md`+`appendix.md`（413字）、
`research/helper/97_data_deadline/report.md`、`research/helper/DEAD_ENDS.md`（6044字，48条）。
产出：`appendix_fixed_preview.md`（6858字，横幅+修正引言的DEAD_ENDS原文+修正附注）、`check.py`、`output.txt`（27/27 PASS）。
可复跑：`python3 check.py`（同目录读预览）。

## 结论一句
132 指出的三处已在预览中全部修正、原 appendix 全部数字逐字保留、48条未动，正式合并时按预览替换引言一处并追加附注即可。

## 三处修正
1. 83/85 措辞强化：附注「不再列卡点未测、不重试」→「不再列卡点未测；全期面板补齐前不重试（补齐后按 DEAD_ENDS 使用规则、预注册1格才可重开，面板可得性未核实）」，与 DEAD_ENDS 例外条款相容。注：本轮拉取的 HELPER_TODO 83/85 行（23:00 销账）现含「不再重试」，与 97 原结论的严格程度差异仍在，预览按132建议取软化版，正式合并时以哪版为准未核实、待定。
2. 97 截止注记遗漏：附注新增一条，逐字引 97 结论「北向/回购/激励/HF全量统一截止 2026-12-31，到期拿不到即关闭进 DEAD_ENDS，数据到位也只测预注册首版1格、不扫阈值」，并保留 97 表中 HF 到期「维持试点口径、分钟结论标覆盖范围」的限定，避免把 HF 强化为关闭。
3. 与引言矛盾：预览中 DEAD_ENDS 引言卡点未测名单删「83互动易、85新闻情绪、」一处（横幅标明），其余引言与48条逐字未动；附注不计入 D 编号（校验最大 D48）。

## 未做
132 另建议的 98 条补「校正下限」四字不在本项三处范围内，未改，留正式合并时决定；93/95/98/125 附注逐字未动。
