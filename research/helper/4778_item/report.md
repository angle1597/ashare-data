# 4778 62快照首个canonical落盘日验收演练（续4773）

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本0.25/0.5/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成3例/0周，无交易 | 合成日（虚构）；真实canonical文件0 | 主板、点时isST缺失fail-closed | 未测（只演练） | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 合格例只计1/3日不验收，迟到/覆盖不足FAIL_CLOSED，HOLD纸面0/30，formal_pass=0 |

## 为何可能10日涨50%（机制假设，未验证）
62冷门池：低位冷门非ST股关注度低，资金回流时10日累积+50%量级为待纸面验证假设；前提是09:25前点时剔ST且假阴性零容忍。首个canonical日若验收口径含糊，后续重叠日计数全失效，故先演练。

## 结果（抄output.txt）
- qualified：rows=3191/3200覆盖0.9972、fetch_max=08:52:00，判据1计日=1但重叠1/3未满，判据2-7合成通过、判据8待baostock刷新复核，verdict=COUNT_1_DAY_NOT_YET_ACCEPTED，usable_for_signal=0。
- late：fetch_max=09:25:00（恰等于截止即迟到），FAIL_CLOSED_HOLD。
- low_cover：3191/3300=0.9670<0.99，FAIL_CLOSED_HOLD，缺失不填False。
- 真实：canonical目录exists=0、files=0、真重叠日0。只演练不补数，纸面0/30。

可复跑：`python3 research/helper/4778_item/run.py`
未核实：name_has_ST与baostock isST等价性、真实覆盖分母、62机制。无过线候选，未跑分半，formal_pass=0。
