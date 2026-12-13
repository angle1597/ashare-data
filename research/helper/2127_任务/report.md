# 2127 记录器HF口径固化补丁：bar_label=end默认+start禁用硬闸（2026-12-14）

## P2固定表（口径：按2122结论给2115 recorder写补丁版新脚本+构造干跑验收；只交付新目录、不改已推文件、不真抓取、不装工作流、不联网、不下单；核对不了标未核实）

| 格 | 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场离场时点 | 成本0.25/0.5/1%三列 | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周t | 对照组差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 本项补丁干跑（记录器口径固化） | 真实纸面样本0笔；构造干跑腿（引用2122样本值作形状：竞价/09:30bar收1999.98、09:31收1988.00） | 构造leg_date=2026-12-14 | 不适用（无回测、无选股）；记录器不做ST/退市过滤，沿2115 | 核对对象：09:31首分钟抽取（end取09:31 bar、start取09:30 bar） | 不适用（无回测、无成交） | 不适用（无回测） | 不适用（无回测） | 不适用（无回测） | 不适用（无回测） | 不适用（无回测） | 不适用（无对照组） | 不适用（构造干跑非样本外） | 补丁版默认end、HF源start硬抛ValueError拒绝（CLI exit2零落盘）、非HF start须bar_label_verified、未知源end警告留痕，干跑机检23/23；实时可达性等仍未核实 |

可复跑命令：`cd research/helper/2127_任务 && python3 run.py > output.txt 2>&1`（纯标准库，构造干跑实际执行补丁版抽取/build_leg/CLI子进程；不联网、不抓取）

机检结果（output.txt原样）：`SUMMARY checks=23 pass=23 fail=0`；`VERDICT recorder_patched_default_end hf_start_hard_refused nonhf_start_requires_verified unknown_end_warns live_reachability_unverified no_fetch no_workflow`。

## 交付物

| 文件 | 内容 |
|---|---|
| `recorder_patched.py` | 2115 `recorder.py` 补丁版（新文件，已推2115文件未改）：20字段/滑点公式/缺失处理/summarize/CSV防重原样，只加口径硬闸（见下） |
| `run.py` | 干跑验收：实际执行补丁版（抽取/别名/腿级源/绕闸/CLI子进程），23项checks、期望手算写死 |
| `output.txt` | run.py真实输出原样 |

## 补丁内容（按2122结论固化）

- **默认end不变**：`bar_label`不声明即`end`，取09:31 bar（机检`default_end_picks_0931`：构造HF形状bars下抽1988.00，不误取09:30竞价bar的1999.98）。
- **HF源start硬禁用并报错**：源标识（spec或腿级`source/data_source/source_id`，别名`hf/hf_1min/vessel888/china-a-share-1min-ohlcv`等）指向HF且`bar_label=start`时，`extract_first_min/build_leg`抛`ValueError`拒绝记录——不降级为`missing_first_min`、不静默改end；CLI捕获后打印`REFUSED: ...`、exit 2、全腿先建后写故零落盘（机检`hf_start_refused`、三别名、腿级源、`cli_hf_start_exit2_no_file`）。理由沿2122实测：HF为end标记连续bar+09:30特殊竞价bar，start误取竞价价把滑点压到约0（干跑对照：正确end滑点手算-0.5990%，start误取则≈0）。
- **HF即使声明`bar_label_verified=true`，start仍拒**（机检`hf_start_verified_still_refused`）：已有实测证据为end，声明与证据冲突以证据为准。
- **非HF源start禁用条件**：须显式`bar_label_verified=true`（须先用该源真实样本按2122方法核对标记方式）才取09:30 bar；未声明一律抛错（机检`nonhf_start_unverified_refused`/`nonhf_start_verified_picks_0930`/`unknown_source_start_refused`）。2122未核实新浪/东财/baostock/Tushare标记方式，本补丁不替它们背书，`verified`声明的真实性由声明方负责（未核实）。
- **未知/非HF源默认end**：允许但发`UserWarning`并在`first_min_source`留痕`source_label_unverified`（机检`unknown_source_end_warns_and_traces`），不冒充已核实；HF源end不警告（2122已核实）。
- **防绕闸**：直给`first_min_price`且`first_min_source`自述HF+start同样拒绝（机检`direct_price_hf_start_bypass_refused`）；坏`bar_label`由2115的返回missing改为抛错，配置错误不伪装数据缺失（机检`bad_bar_label_raises`）。
- **其余不变**：20字段同序、滑点手算吻合、`last_trade`定义、缺失不拿相邻bar冒充（HF end无09:31 bar记not_found、不取09:30）、summarize只记录不判定、无网络import，均有机检。

## 缺口（未核实，不编）

- 实时可达性、2026-08-07后HF覆盖、TDX秒级`last_trade`、其他源bar标记方式：沿2122全部未核实，本项不真抓取、不装工作流，未新增核实。
- 源标识靠调用方如实填写：调用方把HF数据谎报为其他源且声明verified，本脚本无法识别（未核实/不在脚本能力内）；`first_min_source`留痕供事后审计。
- 补丁版尚未替换已推2115文件（按任务只交付新目录）；是否合入正式记录器由后续编号决定，未核实。

## 结论

2122的「HF须end、start禁用」已固化为补丁版硬闸并干跑验收通过（23/23）：默认end、HF start报错拒绝且CLI零落盘、非HF start须核实声明、未知源end警告留痕；只交付新目录未改已推文件，实时可达性与覆盖尾部仍未核实，不宣称数据源就绪。
