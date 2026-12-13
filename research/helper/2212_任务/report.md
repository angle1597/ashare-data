# 2212 任务

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实样本0；覆盖审计见正文，trials=0 |
| 区间 | 不适用/未核实：目录清单审计，不取行情 |
| 宇宙与ST/退市口径 | 不适用/未核实：不选股 |
| 入场离场时点 | 不适用：不下单 |
| 成本0.25/0.5/1%三列 | 不适用/不适用/不适用 |
| 终值中位p10p90 | 不适用/未核实 |
| 最大回撤 | 不适用/未核实 |
| 两段2021-23/2024-26 | 不适用/未核实；292分半门槛不变 |
| 逐年 | 不适用/未核实 |
| 按周等权t | 不适用/未核实 |
| 对照组及差值t | 2204扫描面为对照（文件名83/内容37/命中0），差t不适用 |
| 滚动样本外 | 不适用/未核实 |
| 结论一句 | 2204覆盖审计：已列目录416文件中内容仅扫37（8.9%），`backtest_gate.py`在research/scripts与research/all各一份未扫，2204结论降级为「已扫生产子集命中0」，生产路径仍未核实维持fail-closed，只审计不改代码，正式过线0。 |

可复跑命令：`python research/helper/2212_任务/run.py`（纯本地复算已核实清单漏斗并生成output.txt，不联网不下单）

## 逐目录逐扩展名核漏扫（2026-12-14 PAT目录清单，11目录全200，无403/429）
| 目录 | 条目/文件/子目录 | 扩展名 | 2204文件名扫 | 2204内容扫 | 漏扫 |
|---|---|---|---|---|---|
| root | 9/6/3 | .md4 .py2 | 9 | 3（README+2py） | 3md只扫名 |
| crawl/ | 5/5/0 | .py5 | 5 | 5 | 无 |
| .github/workflows/ | 11/11/0 | .yml11 | 11 | 11 | 无（.github下仅workflows已核实） |
| research/crawl_draft/ | 15/15/0 | .py15 | 15 | 15 | 无 |
| research/顶层 | 43/37/6 | .md37 | 43 | 3md | 34md只扫名 |
| research/scripts/ | 131/131/0 | .py131 | 0 | 0 | 全漏，含backtest_gate.py/screener.py |
| research/all/ | 181/167/14 | .py146 .md12 .txt9 | 0 | 0 | 全漏，含backtest_gate.py/screener.py/screen_err.txt；14子目录未递归 |
| research/18w/ | 24/14/10 | .py6 .md3 .json1 .jsonl1 .csv2 .log1 | 0 | 0 | 全漏；10子目录未递归 |
| research/data/+v2/ | 18+13/17+13/1+0 | .md2 .json1 二进制27（.pkl6/.npz2/.parquet1/.part*18） | 0 | 0 | 文本3未扫；二进制不可文本扫，字段层未核实 |
| research/helper/ | 未列/未核实 | 未核实 | 0 | 0 | 2204按演练区排除，但「无生产引用」边界未核实 |

合计：已列文件416（.py305/.md58/.yml11/.txt9/.json2/.jsonl1/.csv2/.log1/二进制27）；文件名扫文件74、未扫342；内容扫37（.py22/.md4/.yml11）=8.9%；只扫名未扫内容37md。416非全仓：helper与all/18w共24个递归子目录未列，全仓总数未核实。
关键词面漏：2204的14词不含对帐/核对/校验/门禁/放行/拦截/denom/verify/valid/gate/check；大小写敏感性、>1MB文件截断、非main分支/历史提交均未核实。命中0只对「37文件×14词」成立。

## 补扫清单（只列清单，本项不执行补扫）
- P0：research/scripts/backtest_gate.py、research/all/backtest_gate.py、两处screener.py、research/all/screen_err.txt（门禁命名，先判生产/回测属性）。
- P1：scripts131py+all146py（先按清单sha去重再扫）、research顶层34md+root3md、all12md+9txt。
- P2：18w14文件；all14+18w10子目录先递归列清单再定扫面；helper只核「workflows/生产代码是否引用helper」边界，不全扫演练区。
- P3：data文本3（README×2/MANIFEST.json）；二进制27只核清单与字段说明，不做文本关键词扫。
- 词表补：对帐/核对/校验/门禁/放行/拦截/denom/verify/valid/gate/check，大小写不敏感，并记录每文件status与截断。

## 漏扫降级判据（干跑）
- A级：漏扫含可执行.py且（门禁命名或目录生产属性未核实）→原结论降级为「已扫子集命中0」，不得称全仓/生产面无此代码；fail-closed不变，不反向升级为已定位。
- B级：仅.md/.txt文档漏扫→维持fail-closed，标注文档面未核实，不降级代码结论。
- C级：仅二进制/数据漏扫→代码结论不降级，字段层标注未核实。
- D级：关键词同义/大小写/分支缺口→命中0限定为已用词表与已扫分支，超出部分未核实。
- 干跑结果：实况命中A级（backtest_gate.py×2未扫+scripts/all生产属性未核实）兼B/C/D级，故2204「生产面37文件命中0」降级为已扫子集结论；生产路径/函数/字段仍未核实，维持fail-closed，不得宣称门已修复或全仓无对账代码。正式过线0。
