# 4038 回购溢价与金额代理联合分布（只描述，不测收益不分档选优）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| both 276 篇（4032 的 282 篇中 premium 与 proxy 双有），无交易笔数/独立周数 | announce_date 2021–2026（4032 样本，逐年 n 见下） | 4032/4026 沪深主板回购公告等距抽样；ST/退市口径不适用（不构造信号） | 不适用（无入场/离场） | 不适用/不适用/不适用（不测收益） | 不适用（不测收益；both 溢价中位 0.4929、代理中位 0.9821） | 不适用（不测收益） | 不适用（不测收益；逐年见下） | 见下表（逐年相关与四象限） | 不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益） | 276 篇 both 上溢价 vs log 代理 Pearson=-0.0169、Spearman=0.0307，四象限 HH/LL 各 73、HL/LH 各 65，联合分布近独立，formal_pass=0。 |

可复跑命令：`python3 run.py > output.txt`（同目录；读 `~/workspace/4032_task/premium_detail.csv`，另落 joint_detail.csv；表内数字从 output.txt 复制）

## 口径（写死）

- 样本：4032 premium_detail.csv 共 282 行，both 子集 = premium 与 proxy_amt20 均有限且 proxy>0，共 276 篇。漏斗（output.txt 原样）：`FUNNEL total_rows=282 both=276`。
- 变量沿用 4032 定义：premium = cap_yuan/prev_close − 1（价上限相对公告日前收溢价）；proxy_amt20 = amt_high_yuan/amt20（金额上限相当于多少个交易日的 20 日平均成交额，**非市值、代理未核实**，不得当金额占市值比引用）。本项取 log(proxy) 做 Pearson（压缩右尾），Spearman 对 log 变换不变。
- **中位切分仅描述、非分档选优**：以 both 子集中位（溢价 0.4929、代理 0.9821）切四象限，只刻画联合分布形状；不测收益、不比较象限后续涨跌、不得据此选股或定阈值。逐年四象限用同一全样本中位切点（可比口径），逐年相关在年内样本上算。
- 极端代理值：主口径不删样本；另剔代理 top1%（ceil(0.01×276)=3 篇）作对照双报，仅看相关对极端值的敏感度。

## 全样本相关与四象限（output.txt 原样）

```
MEDIAN premium_both=0.4929 proxy_both=0.9821 log_proxy_med=-0.0181
CORR_ALL n=276 pearson_premium_vs_logproxy=-0.0169 spearman_premium_vs_logproxy=0.0307 pearson_premium_vs_proxy_raw=0.0630
QUADRANT HH count=73 share=0.2645
QUADRANT HL count=65 share=0.2355
QUADRANT LH count=65 share=0.2355
QUADRANT LL count=73 share=0.2645
QUADRANT_SUM count=276 diag_HH_LL=146 share=0.5290 offdiag_HL_LH=130 share=0.4710
```

注：both 溢价中位 0.4929 与 4032 全 282 篇中位 0.4904 略异（子集不同），代理中位 0.9821 与 4032 一致。HH=LL、HL=LH 是中位切分边际各 138 的算术必然，不是额外发现。实质信息只有对角占比 0.5290 略高于独立情形的 0.5000，与 Spearman=0.0307 的近零秩相关一致：价上限溢价定多高，与金额上限相对成交额定多大，基本互不关联——两个定价维度近独立。原始代理 Pearson=0.0630 同样近零。

## 极端代理值影响（剔 top1% 对照双报，主口径不删，output.txt 原样）

```
EXTREME_PROXY top1pct_k=3 threshold_min_top=18.1788 top_values=[109.4607, 27.0862, 18.1788]
CORR_EX_TOP1PCT n=273 pearson_premium_vs_logproxy=-0.0421 spearman_premium_vs_logproxy=0.0184 pearson_premium_vs_proxy_raw=-0.0215
CORR_DELTA pearson_log=-0.0252 spearman=-0.0123 pearson_raw=-0.0845
```

剔除代理最大的 3 篇（109.4607/27.0862/18.1788）后，log 口径 Pearson 由 -0.0169 变 -0.0421、Spearman 由 0.0307 变 0.0184，仍近零；原始代理 Pearson 由 0.0630 翻为 -0.0215（Δ=-0.0845），说明原始口径的正相关完全由极端代理值撑起、不可靠。结论「近独立」不依赖极端值，主口径保留全部 276 篇。

## 逐年相关与四象限（全样本中位切点，output.txt 原样）

```
YEAR 2021 n=32 premium_med=0.4339 proxy_med=2.1469 pearson_log=0.4356 spearman=0.3915 HH=10 HL=2 LH=10 LL=10
YEAR 2022 n=34 premium_med=0.4634 proxy_med=1.6785 pearson_log=0.1953 spearman=0.2510 HH=14 HL=1 LH=11 LL=8
YEAR 2023 n=37 premium_med=0.4785 proxy_med=1.1709 pearson_log=-0.1037 spearman=-0.1370 HH=8 HL=8 LH=14 LL=7
YEAR 2024 n=88 premium_med=0.5196 proxy_med=0.9544 pearson_log=0.0791 spearman=0.1228 HH=27 HL=22 LH=13 LL=26
YEAR 2025 n=34 premium_med=0.4680 proxy_med=0.8420 pearson_log=-0.0737 spearman=-0.1068 HH=6 HL=7 LH=10 LL=11
YEAR 2026 n=51 premium_med=0.5294 proxy_med=0.5817 pearson_log=-0.2152 spearman=-0.1113 HH=8 HL=25 LH=7 LL=11
```

逐年 Spearman 符号翻转：2021 年 0.3915、2022 年 0.2510 为正，2023 年 -0.1370、2025 年 -0.1068、2026 年 -0.1113 为负，2024 年 0.1228 弱正——无稳定方向，全样本近零是逐年正负相抵而非每年都近零。逐年 n 仅 32~88，未做显著性检验（本项只描述），逐年相关不得当规律引用。象限构成随年代漂移与 4032 已报的边际漂移一致（代理中位 2021 年 2.1469 → 2026 年 0.5817、溢价中位 0.4339 → 0.5294）：2021–22 年多落在代理高半区（LH+HH 占多）、2026 年 HL=25/51 为最大格。原因未核实（成交额分母变化/样本构成，沿用 4032 未核实声明），不作归因。

## 未核实与边界

- 继承 4032/4026 全部未核实声明：解析值未逐篇人工核对、announce_date 盘前/盘后未核实、close_bs 名义价未逐股核对、等距抽样非全市场、代理非市值。
- 中位切分仅描述性分格，非分档选优；本项不测收益，象限/相关与后续涨跌关系未测，不得据此选股。
- 逐年 n 小且未做显著性检验，逐年相关符号翻转只作描述记录。
- formal_pass=0（无策略过线候选，不触发分半验证门槛）。
