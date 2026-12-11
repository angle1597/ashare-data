# 133_index_linkcheck — 00_index.md 引用条目存在性核对

核对时间：2026-12-11 23:09 CST。仓库 angle1597/ashare-data，main 分支。
本地产出，未推 GitHub。脚本 check.py，原始输出 output.txt。

## 方法与口径

- 用 PAT helper `gh_pat.py get-file` 拉 `research/helper/00_index.md`
  （status 200，sha f6e8e97b349006859ce3e9e73b1588bb4958d741，2188 字符）。
- 目录存在性不是抽查：`get-file` 对目录路径走 Contents API 并返回条目
  列表，本次直接列举 `research/`（43 条）与 `research/helper/`（142 条）。
  Contents API 目录列举上限 1000 条，两处均远低于上限，列举视为完整；
  未用「逐个 get-file report.md 看 404」口径，也未把任何 404 当不存在。
- 索引实际引用形态分两层，必须分开计数、不可相加：
  1. 明名引用层：表格逐行列名的 37 个 research/ 根目录文件，加上正文以
     工单号引用的 helper 目录 115、K1（索引未给目录名，按编号前缀匹配：
     115→`115_honest`，与「115诚实总结」对应；K1→`K1_10d50_hit_rate`，
     与 K1 的 10 日 50% 命中率主题对应；匹配依据即此前缀与主题，索引
     本身未写目录名）。
  2. 总量声称层：索引只称「research/helper/ 下共 131 个条目，各编号目录
     即对应工单交付，不在此重复列」，未逐条列名。

## 三类计数

| 层 | 核对对象 | 确认存在 | 未核实 | 确认缺失 |
|---|---|---|---|---|
| 明名引用层 | 39（37 根文件 + 115、K1 两目录） | 39 | 0 | 0 |
| 总量声称层 | 131（索引时点 helper 条目） | 逐条不可确认 | 131 | 0 |

- 明名引用层 39/39 全在：37 个根文件与当前 research/ 根目录文件集合
  完全一致（无缺失、无索引外新增文件；根目录另有 6 个子目录
  18w/all/crawl_draft/data/helper/scripts，索引明言目录不列）。
  `115_honest/`、`K1_10d50_hit_rate/` 均在 helper 列举中，且各自目录
  列举含 report.md（115：calc.py/output.txt/report.md；
  K1：output.txt/report.md/run.py）。
- 唯一漂移：`HELPER_TODO.md` 字节数索引记 45827、现 49305（工单持续
  更新所致的方向合理，原因未核实）；其余 36 个根文件字节数与索引一致。
  存在性不受影响。
- 总量声称层：helper 现 142 条（目录 132 + 文件 10），比索引声称
  131 多 11。索引未列名，当前列举无法反推历史 131 条的逐条身份
  （删除与新增可互相掩盖），故 131 条逐条标未核实；没有任何一条有
  缺失证据，确认缺失为 0。净增 11 的构成未核实；其中编号大于 121 的
  目录有 8 个（122、123、125、126、127、128、129、130），与索引后
  继续交付的方向一致，但各自新增时点未核实。

## 编号结构观察（索引未引用，不计确认缺失）

- 编号目录 128 个，编号范围 01_v2数据 至 130_dead_ends_check；
  非编号条目 13 个（ASSESSMENT.md、DAILY_2026-12-11.md、
  DAILY_20261211.md、DEAD_ENDS.md、GUIDE_FROM_HARK.md、
  HONEST_SUMMARY.md、SUMMARY_1.md、SUMMARY_2.md、WEEKLY_1.md、
  K1_10d50_hit_rate、K2_benchmark、dynamic_adjust_20261211、paper），
  加 00_index.md 本身，合计 142。
- 编号空缺 7 个：21、96、99、100、104、112、124。索引未引用这些
  编号，是否本应有目录未核实，不计确认缺失。
- 重复编号 5 组，各 2 个目录：62（62_cold_final/62_deep）、
  95（95_unlock_avoid/95_unlock_ban）、97（97_data_cleanup/
  97_data_deadline）、98（98_benchmark_recal/98_benchmark_recalib）、
  116（116_deep/116_w4_exec）。目录本身均确认存在，哪一个为准未核实。

## 结论

索引明名引用的 39 个对象（37 根文件 + 115、K1 两 helper 目录）全部
确认存在、0 缺失；helper 总量已由索引时点声称的 131 增至现 142，
但索引未逐条列名，历史 131 条逐条身份未核实、无缺失证据。
