# 2831 明日BLOCKED台账首行预演（2026-12-14）

## 结论先行
**按2826模板（19字段）生成2026-12-15双轨BLOCKED SAMPLE行2行（COLD62/2821-v1＋W4_MID/2743-v1.1），验收字段0/6、verdict=BLOCKED、信号/代码/NAV全空，校验与CSV往返0错，formal_eligible=[False,False]不入正式台账，signals=0、formal_pass=0、纸面0/30。**

## 样例行（SAMPLE，非正式记录）
`sample_blocked_20261215.csv`（run.py生成）：
- `BLOCKED,COLD62,2026-12-15,,,,,0,,,,,,,BLOCKED,isST_missing_acceptance_0of6_fail_closed,0/6,2821-v1,SAMPLE_2831_not_in_formal_ledger_no_signal`
- `BLOCKED,W4_MID,2026-12-15,,,,,0,,,,,,,BLOCKED,isST_missing_acceptance_0of6_fail_closed,0/6,2743-v1.1,SAMPLE_2831_not_in_formal_ledger_no_signal`

字段口径：date=2026-12-15（预演日）；signal/entry/exit/code留空（fail-closed不出信号）；settled_n=0（纸面0/30）；nav_025/05/10、net_mean_05、win_rate、max_dd留空（无结算不编NAV）；blocked_reason=isST缺失+验收0/6；acceptance_items_pass=0/6（2824）；note含SAMPLE标注。

## 自检（output.txt）
- validate_errors=[]、roundtrip_rows=2/roundtrip_errors=[]（写CSV后读回再验）。
- 守卫测试：去SAMPLE标签行、填code行均被拦截（2错如预期）。
- formal_eligible两行皆False：SAMPLE/BLOCKED永不转正式（沿2826）。

## 未核实/纪律
仅格式预演：2026-12-15当日实际数据/验收状态未核实，须当日按2824验收器实测后才决定正式台账记BLOCKED还是出具；本SAMPLE行绝不冒充正式记录、不预填。纸面only、不动真钱不下单。累计试验精确数未核实。
可复跑：`python3 run.py > output.txt 2>&1`（同时重生成sample_blocked_20261215.csv）
