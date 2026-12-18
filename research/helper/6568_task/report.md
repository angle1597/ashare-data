# 6568. 548四月窗备账模板落盘

机制：季报epsTTM负转正披露后重定价、主窗2027年4月。按6563清单落披露清单模板（表头/去重键/信号日规则）并合成校验，只备模板不接源不跑收益、不下单；548非十日翻倍选股器、只纸面。

## 依据（6563已核实，不编造）

- 548=季报epsTTM负转正披露×低位冷票，五线+分半5/5（1.9259x）纸面0/30，10日+50%命中0.65%，fin_bs最新pubDate=2026-11-02，58.48%披露在4月、主窗2027年4月、2027-03备账、2027-04-01窗开启。
- 冻结字段code/报告期/epsTTM前后值/披露日pubDate/披露时点口径；去重键code+报告期、同键冲突无修订序整键剔除；信号日=实际披露日pubDate不用报告期冒充、盘后次日可记、时点不可区分保守次日；修订版保留原披露日与修订披露日、信号只认首次；PREP-1模板定版字段顺序/类型/空值规则/修订版标识位、版本号入账本表头。

## 模板表（PREP-1定版，版本号入账本表头）

模板版本号：`548-disclosure-template-v1`（首列template_version，入账本表头，须与定版一致）

| 顺序 | 字段 | 类型 | 空值规则 | 说明 |
|---|---|---|---|---|
| 1 | template_version | str | 必填非空且等于定版版本号 | 版本号入账本表头 |
| 2 | code | str | 必填非空 | 股票代码；去重键之一 |
| 3 | report_period | date(YYYY-MM-DD) | 必填非空 | 报告期；去重键之一，不得冒充信号日 |
| 4 | eps_ttm_prev | float | 必填非空 | epsTTM前值；负转正判定须前后齐全 |
| 5 | eps_ttm_curr | float | 必填非空 | epsTTM后值；负转正判定须前后齐全 |
| 6 | pub_date | date(YYYY-MM-DD) | 必填非空 | 实际披露日pubDate；信号日口径 |
| 7 | disclosure_timing | enum(pre/intraday/post/unknown) | 必填非空 | 披露时点口径；post或unknown次日可记 |
| 8 | signal_date | date(YYYY-MM-DD) | 必填非空且须等于pub_date | 信号日=实际披露日pubDate，不用报告期冒充 |
| 9 | is_revision | bool | 必填非空 | 修订版标识位 |
| 10 | original_pub_date | date(YYYY-MM-DD)\|null | is_revision=true时必填；false时须为空 | 原披露日；信号只认首次 |
| 11 | revision_pub_date | date(YYYY-MM-DD)\|null | is_revision=true时必填；false时须为空 | 修订披露日；修订不重触发 |
| 12 | revision_seq | int\|null | 可空；同键多行无修订序则整键剔除 | 修订先后序 |

去重键：`code+report_period`；同键冲突且无修订序整键剔除并记录、不计数。
信号日规则：信号日=实际披露日pubDate；报告期冒充信号日拒绝；盘后(post)次日可记；时点不可区分(unknown)保守次日可记；修订版保留原/修订披露日、信号只认首次。
epsTTM规则：计数须eps_ttm_prev<0且eps_ttm_curr>0（负转正）；非负转正不计数。

## 合成校验表（只打印合成，SYN为合成代码）

| # | 校验项 | 期望 | 实跑结果 |
|---|---|---|---|
| 1 | 合格行通过 | PASS，signal/recordable=2027-04-15 | PASS |
| 2 | 缺字段拒绝（删eps_ttm_curr） | REJECT缺字段 | PASS |
| 3 | 报告期冒充信号日拒绝（signal=2026-12-31≠pub） | REJECT冒充 | PASS |
| 4 | 同键冲突剔除（同code+报告期、eps/pub冲突、无修订序） | kept=0整键剔除 | PASS |
| 5 | 盘后次日可记（post，pub=2027-04-15） | recordable=2027-04-16（合成自然日+1） | PASS |
| 6 | epsTTM非负转正不计数（0.10→0.20） | NOT_COUNT | PASS |
| 7 | 时点不可区分保守次日（unknown，附加） | recordable=2027-04-16 | PASS |
| 8 | 修订版信号只认首次（附加） | signal=原披露日2027-04-15 | PASS |

合成校验汇总8/8通过，SELF-CHECK PASS。

未核实（明说）：修订版标识与披露时点字段源端有无未核实；低位冷票衔接未核实（模板未含低位冷票判定字段、不得据模板单独计数）；可记日真实交易日历衔接未核实（合成用自然日+1，真实须接交易日历核次一交易日）；548样本笔数/独立周数等回测明细本项未核实、不重跑。本项不接源、不跑收益、纸面0/30不变、fail-closed HOLD。

## P2固定表（13列，本项不跑收益）

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 548：笔数/独立周数未核实（纸面0/30） | 未核实（本项不跑收益） | 低位冷票衔接未核实；point-in-time isST本项未核实、fail-closed；退市口径未核实 | 信号日=实际披露日pubDate、盘后/unknown次日可记；入场/离场时点本项未核实 | 未核实（不跑收益） | 引用终值1.9259x（五线+分半5/5）；p10/p90未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实（无新鲜源、纸面0/30） | 548四月窗备账模板已落盘合成8/8，formal_pass=0，只纸面HOLD待2027-04-01窗与新鲜源 |

结论：6568模板落盘完成，formal_pass=0；未接源、未跑收益，548维持纸面0/30，不报过线。

## output.txt（实跑，exit=0）

```text
6568 548四月窗备账模板落盘（PREP-1，只备模板不接源不跑收益）
机制：季报epsTTM负转正披露后重定价、主窗2027年4月；2027-03备账、2027-04-01窗开启
依据（6563）：548五线+分半5/5（1.9259x）纸面0/30，10日+50%命中0.65%，fin_bs最新pubDate=2026-11-02，58.48%披露在4月
模板版本号（入账本表头）: 548-disclosure-template-v1
表头字段顺序: template_version,code,report_period,eps_ttm_prev,eps_ttm_curr,pub_date,disclosure_timing,signal_date,is_revision,original_pub_date,revision_pub_date,revision_seq
模板定义（字段|类型|空值规则|说明）:
  template_version | str | 必填非空且等于定版版本号 | 版本号入账本表头
  code | str | 必填非空 | 股票代码；去重键之一
  report_period | date(YYYY-MM-DD) | 必填非空 | 报告期；去重键之一，不得冒充信号日
  eps_ttm_prev | float | 必填非空 | epsTTM前值；负转正判定须前后齐全
  eps_ttm_curr | float | 必填非空 | epsTTM后值；负转正判定须前后齐全
  pub_date | date(YYYY-MM-DD) | 必填非空 | 实际披露日pubDate；信号日口径
  disclosure_timing | enum(pre/intraday/post/unknown) | 必填非空 | 披露时点口径；post或unknown次日可记
  signal_date | date(YYYY-MM-DD) | 必填非空且须等于pub_date | 信号日=实际披露日pubDate，不用报告期冒充
  is_revision | bool | 必填非空 | 修订版标识位
  original_pub_date | date(YYYY-MM-DD)|null | is_revision=true时必填；false时须为空 | 原披露日；信号只认首次
  revision_pub_date | date(YYYY-MM-DD)|null | is_revision=true时必填；false时须为空 | 修订披露日；修订不重触发
  revision_seq | int|null | 可空；同键多行无修订序则整键剔除 | 修订先后序
去重键: code+report_period；同键冲突且无修订序整键剔除
信号日规则: 信号日=实际披露日pubDate；报告期冒充信号日拒绝；盘后(post)次日可记；时点不可区分(unknown)保守次日可记；修订版保留原/修订披露日、信号只认首次
epsTTM规则: 计数须eps_ttm_prev<0且eps_ttm_curr>0（负转正）；非负转正不计数

合成校验（只打印合成，SYN为合成代码）:
  [PASS] 合格行通过: status=PASS reasons=['合格'] derived={'signal_date': '2027-04-15', 'recordable_date': '2027-04-15'}
  [PASS] 缺字段拒绝: status=REJECT reasons=['缺字段:eps_ttm_curr']
  [PASS] 报告期冒充信号日拒绝: status=REJECT reasons=['报告期冒充信号日']
  [PASS] 同键冲突剔除: kept=0 excluded_keys=[('SYN001', '2026-12-31')]
  [PASS] 盘后次日可记: status=PASS derived={'signal_date': '2027-04-15', 'recordable_date': '2027-04-16'}（合成自然日+1）
  [PASS] epsTTM非负转正不计数: status=NOT_COUNT reasons=['epsTTM非负转正(prev=0.1,curr=0.2)不计数']
  [PASS] 时点不可区分保守次日: status=PASS derived={'signal_date': '2027-04-15', 'recordable_date': '2027-04-16'}
  [PASS] 修订版信号只认首次: status=PASS derived={'signal_date': '2027-04-15', 'recordable_date': '2027-04-15'} reasons=['合格']

合成校验汇总: 8/8 通过
未核实：修订版标识与披露时点字段源端有无未核实；低位冷票衔接未核实；可记日真实交易日历衔接未核实（合成自然日+1）；本项不接源、不跑收益、纸面0/30不变
SELF-CHECK PASS
formal_pass=0
```
