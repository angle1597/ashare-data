# HELPER 6101 548入窗前置对账表

机制：季报epsTTM负转正披露后重定价买盘；三前置未齐不开纸面腿。

| P2 固定表 | 内容 |
|---|---|
| 实查-fin_bs | csv.gz 110761行、pubDate最大2026-11-02（本轮run.py实跑） |
| 前置1 新pubDate | 须>2026-11-02且落2027Q1合格窗；未满足 |
| 前置2 负转正 | 同code上一期epsTTM<0、本期>0，按pubDate PIT判定；无新披露可判 |
| 前置3 低位冷票PIT | 只用pubDate前一日及以前数据+isST PIT；isST缺口未解、阻断 |
| 结论一句 | 三前置0/3满足，548纸面HOLD 0/30不回填，formal_pass=0 |

可复跑：`python3 ~/workspace/6101_task/run.py`（exit=0，output.txt为实跑输出）。
formal_pass=0（只查/预注册，不立过滤、不报过线）。
