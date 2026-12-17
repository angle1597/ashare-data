# 5771 62 引擎哈希附件实证（5768 HOLD 项，只清单不改冻结）

| P2 固定表 | 内容 |
|---|---|
| 样本数笔数/独立周数 | 本项为哈希清单与可复现验收，无新样本；复跑候选池 pool=6258（脚本输出，与 5756/5765 assert 一致）；纸面仍 0/30，独立周数未核实（本项未算） |
| 区间 | 复跑窗 2021-01-04..2026-11-30（引擎 s/e 原文）；5768 冻结日 2026-12-17 不变 |
| 宇宙与 ST/退市口径 | 主板前缀 600/601/603/605/000/001/002/003、点时 isST（ISST<0.5）、nhist≥120、Cf≥3、bad60=0（公式原文见 §1）；isST 缺口期 HOLD 不变、不回填 |
| 入场与离场时点 | T-1 信号 mask、入场日 t（封死涨停 luS 剔除）、8 槽、持 10 日、跌停/停牌顺延至首个可卖日或窗末、窗末未平仓按 P_coarse 盯市计入终值 eq[-1]（§1） |
| 成本 0.25%/0.5%/1% | 本项只复跑主判 0.5% 一档验收；0.25%/1% 未重跑、未核实（5768 引 5756 三档 3.5975/2.7307/1.5725，本项不复述为新数） |
| 终值中位 p10 p90 | 复跑（种子 0..29，0.5%）中位 2.7307、p10 2.1614、p90 3.7849，与预期 2.7307 差 8.31e-06、容差 5e-05 内（脚本输出） |
| 最大回撤 | 本项未算，未核实 |
| 两段 2021–23/2024–26 | 本项未算，未核实 |
| 逐年 | 本项未算，未核实 |
| 按周等权 t 值 | 本项未算，未核实 |
| 对照组主板等权+同期随机及差值 t | 本项未算，未核实 |
| 滚动样本外 | 无真 OOS；本项只补 5768 要求的引擎哈希附件，OOS 样本仍为 0 |
| 结论一句 | 62 信号公式原文与引擎哈希清单已落盘、双跑确定性一致且终值复现 2.7307，5768 附件缺口补齐；纸面 0/30 与 isST 缺口 HOLD 不变，formal_pass=0，不报过线、不动真钱 |

可复跑：`cd research/helper/5771_task && python3 run.py > output.txt`（本地有 `~/workspace/18w-work` v2 缓存时双跑验收 exit=0；无缓存时打印 `live_rerun=unverified_local_cache_absent`，只验清单不编数）。

formal_pass=0（清单/验收项，非策略过线）。

## 1. 信号公式原文（5768 HOLD 项）

5768 §1 原文缺口：「三阈值对应的完整信号公式未在 5626/5748/5756 原文中逐字给出……62 首条 OOS 腿入账前，必须把冻结引擎代码哈希与信号公式原文作为本协议附件落盘并核对终值复现 2.7307；附件未齐前 62 OOS 状态 = HOLD（fail-closed）。」本项即该附件。公式逐字转录自引擎核心（5756/5765 run.py 核心段，源内标注 verbatim 5540），规范文本 13 行、SHA256 `0e1132247ca71d7d48d17fab50419d50703c50172f429308c203adde8be97f6f`（脚本输出），全文嵌在 run.py 的 `FORMULA` 常量：

- 资格：`elig_base = main & traded & (nhist>=120) & (Cf>=3) & (ISST<0.5) & (bad60==0) & finite(r20) & finite(off60) & (amt20>0)`；main 为代码段 600/601/603/605/000/001/002/003，traded=有限收盘且量>0，Cf 为前填收盘，bad=|日收益|>0.25、bad60 为其 61 日滚动和。
- 因子：`amt20`=20 日均成交额（Cf×V，未交易日记 0）；`r20[t]=Cf[t]/Cf[t-20]-1`；`hi60`=60 日最高价（Hf 前填），`off60=Cf/hi60-1`；`nhist`=累计交易日数。
- 分位：`pct(x,elig)` 逐日横截面秩 `(argsort(argsort)+0.5)/n`（仅 elig 内，n<300 记 NaN）。
- 信号：`mask = elig & (pct(r20)>0.6) & (pct(amt20)<=0.2) & (pct(off60)<=0.2)`。
- 爆发日：入场日 t 若 `mask[t-1].sum()>20` 整日不进槽；否则候选 = `mask[t-1] & traded[t] & elig[t] & ~luS[t]`，luS=涨幅≥9.5% 且收盘≥最高价×0.999（封死涨停剔除）。
- 执行：8 槽各 1/8 资本、持 10 日、fac=1+(P_exit/P_entry−1)−cost（P_coarse=cumprod(1+Rc)，Rc 把 bad 日收益置 0）、跌停封死/停牌顺延、随机抽取 `default_rng(seed).choice(...,replace=False)` 排除已持仓、终值=eq[-1]（含窗末盯市）、主报种子 0..29 中位。

## 2. 哈希清单（PAT get-file status=200 拉取，2026-12-17；SHA256 为 UTF-8 字节）

引擎核心段（`main = np.array` 至 `cands_np = cand_lists62` 行，67 行）：5756 与 5765 逐字一致，SHA256 `5e2c48f6c76821bd54e43e928a045692747e87e1fb11217b57419e0a27434b60`（脚本输出 core_identical_5756_5765=1）。注：`62_cold_final` 是爆发日规则之前的早期定稿版（非 2.7307 引擎），仅列作版本对照，不得混用。

| 文件 | SHA256 | git blob sha |
|---|---|---|
| research/helper/5768_task/report.md | 815e3584bd8ba2310f4467f5e624989f23db79684ffaf5e3e89e7e6916b1f0a2 | 6849ae8374c838831eb7a7ac50b29282dc02fcf2 |
| research/helper/5768_task/run.py | 18e6fac891ca512d17916d3028818542091036ee84fe082856634b2fddc66d32 | 30bd68f35da6f144524fa89b73d2a20f89eca000 |
| research/helper/5768_task/output.txt | 152f010864906e6a668f2946fd3f5bf6499ef20e00a0f368bea90eae0bd1603c | cd0830c1968dee160ec2939b2a5c75c6c636d100 |
| research/helper/5756_task/report.md | d07177df03c52408894595d1eabc89d7685e5db75671604d7d5484b9d5578d0a | f5218f59c8bce84991ccb9628e8a6b859596bcd4 |
| research/helper/5756_task/run.py | fc135ddcb74ee937e4ec2278501bbd919e703c387f9a4c65500107836701e4ff | 44a26e951bcffdd391192430493e23cf06782c26 |
| research/helper/5756_task/output.txt | 45ad4fc1ff1ebca7e67ab7dc3a817bd3aef1a86dc53c0222db1069d0c8d97772 | 898bff2ae05adf5ca5610a7811af4fc0f6d718ef |
| research/helper/5765_task/report.md | 6f7f7f46b5087f7481d20804106666ceb438e0c723aabcaa7d40e58410d4c88e | 33e2db11a2f050a5cd44ecc20f1025b5fcf4d724 |
| research/helper/5765_task/run.py | 980dea66ece9d5e6e2d2f3d80737f62e0e025e14b61106c3987ce410c7fbc807 | 1268610785b5b871ea6f65b426bcdc6c7db357ac |
| research/helper/5765_task/output.txt | 65c03475b2632bcf05833205f7c63e72fb39983580483ed288b70d3f62b2c732 | 0af1813c94c72c6f369053a0d4cfaea7e5c3cd57 |
| research/helper/62_cold_final/report.md | ef92bbefc56f8b1c6e4ab083d4b3eb3821bff8a2b49002cb933d9db2df1a1895 | b78d4510c6463c875fe36e6ed91f28cb79d907dc |
| research/helper/62_cold_final/run.py | 40a75b78e8e6cfc9155f52c951c464fa071084f1f9156c2e1c84979a1cf1343a | 0069b20e3f1980096f2f8683491aa0da7a7f73f8 |
| research/helper/62_cold_final/output.txt | 4608b84d67f175e734c0aadec6684a51889d8eb7365a308e746a3cb790b12d93 | 0fe293241969f197a5989e9d221d59c0ade30cb8 |

数据门（引擎内 assert，复跑前实算一致）：`cache_full5_v2.npz` SHA256 `d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605`；`bs_aligned_v2.npz` SHA256 `9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf`。本项自身三文件不入清单（自引用），以仓库 blob sha 为准。

## 3. 可复现验收（脚本输出）

- 同输入双跑：30 种子终值串 SHA256 两跑同为 `866a483c13da578b041a34ef1f4bea06efe5ab60b8376c3833185ac52cd952bb`，identical=1。
- 关键输出：pool=6258 与预期一致；中位 2.7307（差 8.31e-06<5e-05）、p10 2.1614、p90 3.7849。
- 未核实：5540 原文件未单独拉取（核心段经 5756/5765 两处逐字一致互证，原文件本身未核实）；0.25%/1% 档、回撤、两段、逐年、周 t、对照组本项未重跑。

## 结论

5771 完成：5768 HOLD 附件补齐——信号公式原文（SHA256 0e113224…）、引擎核心哈希（5e2c48f6…，5756/5765 一致）、12 文件清单与数据门哈希落盘，双跑确定性一致且 2.7307 复现；不改冻结、纸面仍 0/30、isST 缺口 HOLD 不变，formal_pass=0，不动真钱。
