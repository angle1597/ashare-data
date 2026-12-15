# 4149 股权激励草案公告41项数据源核查：行权价溢价字段可得性

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组及差值 t 值 | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 核心分档0笔／0周（字段缺失）；草案行4025 | 公告2021-01-01..2026-11-30；增量202612 | N/A（数据源核查） | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | 本地公告表与41项事件表均无行权价/授予价/考核/溢价字段，标题含「元/股」0行，行权价溢价分档仍n=0未核实，formal_pass=0 |

可复跑命令：`python3 ~/workspace/goals/goal-4/hidden_files/helper-20261215-1117/4149_topic/run.py`（只读本地04原始公告分片、.crawl-tmp增量与41项events_draft.csv；数字见同目录output.txt，下文原样复制）

- 04原始公告：71分片、2235859行、10列（art_code/code/name/title/type_name/type_code/notice_date/display_time/ei_time/source），notice 2021-01-01..2026-11-30；草案行4025（剔员工持股788），与41项历史漏斗一致。
- 字段审计：exercise_premium_target_columns=[]，draft_title_with_yuan_per_share=0，draft_title_with_digit=3770（年份/期数类数字，非价格，未核实逐行语义）。
- 增量：.crawl-tmp/run/ann/data/ann_202612.parquet 11362行、同10列、hit_cols=[]，激励草案标题2行、含「元/股」0行——新增月份同样无结构化行权价。
- 41项events_draft.csv 1874行、hit_cols=[]；本地incentive命名文件5个均为既有报告/输出目录，无结构化行权价表（文件名级核查，正文解析表是否存在未核实）。
- 补数路径（未做）：按art_code抓草案正文解析行权价/授予价+考核目标+激励占比，再算相对现价溢价；在此之前不以代理字段冒充分档。

formal_pass=0
