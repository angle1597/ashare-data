# 2826 纸面台账接线（2026-12-14）

## 结论先行
**2821-v1（冷门里程碑10/20/30/40/50、只里程碑查禁偷看）+2743-v1.1（W4中盘早退役连续查、主判30/延长50）+2824验收状态（0/6）已并入纸面台账模板 `ledger_template.csv`（19字段、0数据行、不填造记录）；空表自检0错、合成格式夹具0错、非里程碑偷看行被校验器拦截，formal_pass=0、纸面0/30。**

## 模板口径
- 行类型三类：`BLOCKED`（须填blocked_reason、verdict=BLOCKED、永不转正式，沿2814/2824）、`MILESTONE`（settled_n须在该轨里程碑集内、verdict∈CONTINUE/EXTEND/RETAIN/RETIRE）、`SETTLED`（逐笔结算行）。
- 轨与判据版本：COLD62=2821-v1（早退役NAV≤0.70@10/0.65@20/0.60@40、维持@30≥1.30、@50≥1.35）；W4_MID/W4_ALL=2743-v1.1（早退役≥10笔NAV≤0.80或≥15笔近15笔≤0.85连续查、维持@30 NAV≥1.10且净均>0.003且胜率≥0.50且回撤>-0.35且NAV@1%>1.00、@50 NAV≥1.20等）。
- 字段含三档成本NAV（0.25/0.5/1%）、净均/胜率/最大回撤（冷门只记录不设门，2821）、acceptance_items_pass（2824六项计数，当前0/6）、criteria_version防改判串版。
- 自检（output.txt）：template_data_rows=0、empty/fixture errors=[]、peek_guard拦截n=11里程碑行。合成夹具仅验格式、非纸面记录。

## 未核实/纪律
纸面only、不动真钱不下单；模板不产生信号，验收0/6期间只记BLOCKED行。累计试验精确数未核实。
可复跑：`python3 run.py > output.txt 2>&1`
