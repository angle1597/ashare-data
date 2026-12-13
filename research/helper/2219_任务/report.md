# 2219 任务

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实样本0；补扫文件2份（唯一内容1份），trials=0 |
| 区间 | 不适用/未核实：代码定位审计，不取行情 |
| 宇宙与ST/退市口径 | 不适用（本项不选股）；被扫代码 universe 为当前新浪快照、按当前名称滤 ST/退、无 point-in-time、含创业板/科创板涨跌幅分支，非主板口径，详见下 |
| 入场离场时点 | 不适用：不下单（被扫代码 outcome 为 T+1 开盘买、持有5日，见下） |
| 成本0.25/0.5/1%三列 | 不适用/不适用/不适用（被扫 rotation 默认 fee=0.0015，非三列口径） |
| 终值中位p10p90 | 不适用/未核实 |
| 最大回撤 | 不适用/未核实 |
| 两段2021-23/2024-26 | 不适用/未核实；292分半门槛不变 |
| 逐年 | 不适用/未核实 |
| 按周等权t | 不适用/未核实 |
| 对照组及差值t | 2214 的星号导入未扫项为对照，差t不适用 |
| 滚动样本外 | 不适用/未核实 |
| 结论一句 | 两份 backtest.py 定位完成且同内容，7个星号导入函数均有定义，无对账/分母判定命名与拦截路径，仅 mv、hi-lo、stats 空集有分母守卫而价格分母多无守卫，运行时实际解析路径未核实维持 fail-closed，只定位不改代码，正式过线0。 |

可复跑命令：`python research/helper/2219_任务/run.py`（纯本地复扫内嵌原文并在脚本目录生成 output.txt，不联网不下单）

## 范围与定位（明示）
- 先拉 `research/helper/2214_任务/report.md`（sha `3d4536ab40ee29856753c7d91497a9611d51cf97`）：两份 backtest_gate.py 均 L3 `from backtest import *`、无 sys.path 插入，调用 universe/kline_cached/limit_pct/features/outcome/stats/rotation。
- 对应同目录候选逐份 PAT get-file 验证（非猜测落定）：`research/scripts/backtest.py` 与 `research/all/backtest.py` 均 status 200，sha 同为 `a8c021c1234382c4cbcae37057a89767a5ff60a0`，各 10085 字符、174 行，逐字相同，唯一内容1份，以下行号两份通用。
- 未核实：运行时 cwd/PYTHONPATH 是否使 `backtest` 解析到同目录这份（或被同名模块遮蔽）未核实；两份同目录候选内容相同，故二选一不影响本审计结论，但不得宣称生产实际加载的就是此文件，维持 fail-closed。
- 星号导入无 `__all__`：公开名（含 json/os/sys/random/statistics 等导入名）都会进入 gate 命名空间，未逐一核对遮蔽影响，未核实。

## 关键词扫描（19词，大小写不敏感，同2214词表）
- 0命中18词：对账/对帐/核对/校验/门禁/放行/拦截/分母/denom/denominator/verify/valid/gate/check/reconcile/assert/raise/sys.exit。
- 唯一命中 exit 2处：L118、L165 均为字段名 `exit_d`，非退出/拦截逻辑。AST：raise/assert 0处；except 2处（L21 get 重试吞异常、L30 kline 解析失败 return []），为容错非对账拦截。

## 函数/字段/判定路径定位
- 函数9个：get@L18、kline_cached@L23、universe@L33、limit_pct@L51、features@L54、outcome@L88、stats@L102、rotation@L110、main@L152。gate 星号导入所用7个全部有定义（universe/kline_cached/limit_pct/features/outcome/stats/rotation）。
- universe(n) L33-49：缓存 universe.json（7天）或新浪 hs_a 分页快照；滤 bj 前缀、名称含 ST/退、流通市值 nmc/1e4 在30-500亿；固定种子42洗牌、OFFSET 环境变量切片。当前快照+当前名称滤 ST，有幸存者偏差（文件头 L4 自述），非 point-in-time isST；文档 L4 称滤新股但代码无新股判定字段，未核实/不一致，只定位不改。
- kline_cached(sym,n=250) L23-31：cache/{sym}_{n}.json（6小时）或新浪日K；字段 d/o/h/l/c/v；解析失败 return []；缓存内容不做字段/行数校验，未核实。
- limit_pct(code) L51-52：300/301/688/689 开头20.0、其余10.0（无北交所30%/ST 5%分支，与 universe 滤除口径耦合，未核实完整性）。
- features(k,i,code) L54-86：len<61 return None；输出 mom5/atrp/vol10/amt20/pos/pct/vr/ret20/upper/score/smart/night/intra/ma10/c_ma/base_ok/lim；base_ok L77（pct<lim-0.5、h≠l、2≤pct≤lim*0.7、amt≥2）。score 含 L76 换手/市值无历史数据给中性15分。
- outcome(k,i,lim,hold=5,stop=-0.07) L88-100：i+hold 越界或 T+1 一字涨停 return None；b=k[i+1].o，输出 ret/mdd/max/stop_ret/hit20；止损 j>0 才触发（T+1）。无成本扣减（ret 为毛收益）。
- stats(ev) L102-108：空集 return {"n":0}；输出 n/avg5/median5/win/avg_mdd/hit20/avg5_stop7。
- rotation(events,key,fee=0.0015) L110-121：按 d 分组、单票全仓、exit_d 后才可再买、nav*=1+stop_ret-fee；输出 trades/nav/max_dd。fee 0.15% 为唯一成本，非0.25/0.5/1%三列。
- 判定路径：比较101处（AST Compare），均为选股/分组/窗口门槛，无对账放行/拦截判定。

## 分母路径（除法22处）
- 有守卫：L62 `v[-1]/mv if mv else 0`；L79 `(c[-1]-lo_)/(hi_-lo_) if hi_>lo_ else 0.5`；L106-107 len(r)/len(ev) 由 L103 空集提前返回保护；L45/66/84/91 常数分母（1e4/1e8/100）。
- 无零值守卫的价格分母：L59 c[-2]、L64 c[-21]、L65 x.c、L68 k[j-1].c、L69 k[j].o、L80 c[-6]、L82-83 c[-1]/c[j-1]、L93-95/98-99 b（T+1开盘价）；L120 peak（初值1、nav 连乘，stop_ret-fee≤-1 时可为零/负，未核实是否可能）。
- 数据层无价格>0/字段完整性校验（kline_cached 解析成功即用）；分母为零时将抛 ZeroDivisionError 而非被对账拦截，实际数据是否出现未核实。
- 无显式分母判定/对账校验代码；上述为定位结果，只定位不改代码。

## 结论
2214 遗留的「星号导入 backtest.py 未扫」一项已补扫：两份同目录 backtest.py 同内容、7个被用函数均有定义、无对账/分母判定/拦截代码，分母守卫仅3类、价格分母多无守卫。运行时实际解析路径、缓存数据完整性、scripts/all 其余文件仍未核实，生产属性维持 fail-closed，不得宣称门已修复或全仓无对账代码。正式过线0（未做292代码末位奇偶分半两半五线验证，不报过线）。
