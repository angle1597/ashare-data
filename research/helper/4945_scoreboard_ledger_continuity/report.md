# 4945 评分板台账连续性核对（续4938-4940）

## P2 固定表

| 项 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 42行/0周 |
| 区间 | 2026-12-16盘前版首采台账 |
| 宇宙与ST/退市口径 | 主板、含退市、剔真实ST（点时isST，缺失fail-closed） |
| 入场与离场时点 | HOLD（只计数，不交易） |
| 成本0.25%/0.5%/1% | HOLD/HOLD/HOLD（不测收益） |
| 终值中位p10p90 | HOLD（不测收益） |
| 最大回撤 | HOLD |
| 两段 | HOLD |
| 逐年 | HOLD |
| 按周等权t值 | HOLD |
| 对照组及差值t | HOLD |
| 滚动样本外 | HOLD |
| 结论一句 | 首采42行台账在仓（4938/4939/4940 run.py内嵌BOARD，三处200且完全一致，无独立台账文件）、5字段齐全、<60排除28行可复现，formal_pass=0 |

可复跑命令：python research/helper/4945_scoreboard_ledger_continuity/run.py

机制：连续性靠同窗续采+字段不漂移。台账目前只以BOARD形式嵌在4938/4939/4940三份run.py中（PAT get-file均200，BOARD哈希一致），无独立台账文件，明日续采须防三处分叉、宜落单一台账。只计数不测收益，评分只作排除（<60），不作买入信号。

明日同窗续采清单：①约09:00同窗采当日版，记日期+版本，禁拿旧版；②字段固定 rank/name/code/score/label 五字段，分数与标签双存（4939：排除取并集）；③主板39/非主板分开记，非主板不进主板台账；④<60只作排除计数；⑤点时isST缺失fail-closed；⑥行数/唯一码/排名连续性当场核，异常写明不造数。

## 脚本输出

```
ledger_in_repo=4938/4939/4940 run.py BOARD status=200/200/200 identical=1 separate_ledger_file=0
rows_total=42 fields_per_row=5 fields_ok=1 rank_1_42_contiguous=1
unique_codes=42 dup_codes=0 score_descending=1
labels=回避:25,观察:9,重点关注:8
lt60_total=28 lt60_mainboard=26 lt60_non_mainboard=2 mainboard=39 non_mainboard=3
tomorrow_checklist=same_window_~09:00,record_date+version,fields=rank/name/code/score/label,dual_field_score+label,non_mainboard_separate,lt60_exclusion_only,isST_fail_closed,no_stale_board
formal_pass=0
```
