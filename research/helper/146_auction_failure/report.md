# 第146项：crawl-auction 12-11 手动跑 failure 原因核实（144 遗留）

固定表不适用：本项为工作流失败原因核实（非回测），无样本/区间/成本/终值/对照组可报；数字全部从 `check.py` 输出原样复制，输出存同目录 `output.txt`。
可复跑命令：`python3 research/helper/146_auction_failure/check.py`（只读 PAT helper 查询，不 dispatch、不重跑、不改工作流；403/429 停并记录，本轮全程 status 200）

核对日 2026-12-11。144 已查到：`crawl-auction` 最近一条为 workflow_dispatch，2026-12-11T05:35:21Z（北京13:35）创建，completed/failure，run id 48721798911，失败原因未查。本项在此基础上拉 get-run/run-jobs、失败时点与当前两版 `crawl/auction.py`、工作流 yml、Release `auction` 当月资产。

## 失败定位（已核实）

- list-runs：total_count 17，返回 5 条；第一条即 48721798911 crawl-auction workflow_dispatch completed failure，2026-12-11T05:35:21Z 创建、2026-12-11T05:40:55Z 更新，run_number 2、attempt 1。截至本轮查询，其后无更新的 crawl-auction 运行记录出现在返回列表中。
- get-run：head_branch main，head_sha `b8e436d6ef8968cc093b3e0d53af53dc597d67ef`，全程 duration_s 334。
- run-jobs：jobs_total_count 1，job 149769737392 `run` completed failure，duration_s 329。步骤：1 Set up job success、2 checkout success（59s）、3 setup-python success、4 pip install（pandas pyarrow eltdx baostock）success（9s）、**5 `Run cd crawl && python auction.py` completed failure，2026-12-11T05:36:35Z–05:40:51Z，duration_s 256**；其后仅 post 步骤。即失败不在环境/依赖/检出，而在采集脚本本身，跑了约 4 分 16 秒才失败（与全市场逐只采集后才退出的形态一致，不像启动即崩）。
- Release `auction`：assets_total 1001；`auc_202612.parquet` size 56710、`aucseries_202612.parquet` size 1195438，两者 updated_at 均为 2026-12-10T19:08:30Z，未被 12-11 这次运行更新——失败发生在发布之前，未产出 12-11 当日文件。

## 原因证据（强指向，未拿到日志原文）

- 失败时点版 `crawl/auction.py`（sha `3a01c400b7b6ccd727399bc93f818a689e46fa01`）在采集后有硬退出：`if a.empty: raise SystemExit("no auction rows")`，即当日 09:25 正式撮合表 `a` 为空就整跑失败、连竞价过程快照也不发布。
- 当前版（sha `bae85087ccc7dccc6057d9e3e1595472f4720fd1`，与失败版 same_content False）已改：`if a.empty and s.empty: raise SystemExit("no auction rows")`，且 `a` 为空时打印 `WARN no auction rows, series only`、只存 series，注释明写「9:30 主跑时 TDX opening_match_history 的当日正式撮合可能尚未入库（2026-12-11 午间实测 recs=0）；先存竞价过程快照，正式撮合由 16:30 补跑补齐」。失败运行正是 12-11 北京 13:35 午间手动跑，与注释的「午间实测 recs=0」时点吻合。
- 工作流 yml 失败时点与当前 same_content True（sha `79f58e6e6cdad8a2d73d44ee1f47d0f2ae35c80f`），即事后只改了脚本空表处理、未改触发口径。
- 据此判定：**本次 failure 最可能就是正式撮合 recs=0 触发旧版 `SystemExit("no auction rows")`**，且该问题事后已在代码层修复（空正式撮合不再整跑失败）。但 PAT helper 无 logs 子命令，Actions 日志 stderr 原文未核实，故不写成日志实证；dispatch 时填的 date/force/limit 输入值 API 未返回，亦未核实。run_number 2 之前的第 1 次 crawl-auction 运行不在返回 5 条内，其结果未核实。

## 风险与 12-14 前处置建议

1. **修复尚未经 Actions 实跑验证**：最新 crawl-auction 记录仍是这次 failure；12-11 北京 16:30 补跑时点已过，返回列表中未见当日 schedule 运行（原因未核实：工作流是否启用、GitHub 定时延迟/跳过均有可能，yml 存在≠已启用）。12-14（周一）09:30 首跑前须确认 Actions 已启用；09:30 后先查有无 schedule 运行，若约 09:45 仍无，手动 dispatch（date=20261214、不填 force）兜底，不得把非交易日强跑产物标真实快照。
2. 09:30 跑后验收：看日志是否出现 `WARN no auction rows, series only`（出现=正式撮合未入库、只拿到过程快照，属预期内）；16:30 补跑后再验 Release `auc_202612.parquet` updated_at 是否更新且含 12-14 行、auc_price 非空，再喂第64项记录器。
3. 若 12-14 仍 failure：新版只剩 `a` 与 `s` 双空才硬退出，届时须看 Actions 日志原文区分双空（TDX 7709 无数据）与其他异常，不要再凭步名猜；备查源 auction-0930 产物字段不同、不可互换（144 结论），只能作 open 价交叉核对。

## 结论一句

crawl-auction 12-11 13:35 手动跑 failure 已定位到第5步 `cd crawl && python auction.py`（256s 后失败、Release 未更新），强证据指向当日正式撮合 recs=0 触发旧版 `SystemExit("no auction rows")`，事后代码已改为空正式撮合时只存 series、16:30 补齐，但日志原文未核实且修复未经 Actions 实跑、12-11 16:30 定时未见运行，12-14 09:30 前须确认启用并按上文验收——无过线候选（本项为故障核实，不产生候选）。
