# 2448 纸面数据源增量包装验收（baostock 方案本地试跑 12-09~12-11，2026-12-14）

## P2 固定表（验收版，非回测：终值中位/p10/p90/回撤/两段/逐年/周t/滚动OOS 均不适用=未核实；数字从 output.txt 原样复制）

| 项目 | 结果 | 说明 |
|---|---|---|
| 样本数 | 探针 1 只（sh.600000，未登录成功）；离线对齐样本 9 只×2 日=18 行 | 参数搜索=0、回测=0、阈值扫描=0 |
| 区间 | 试跑窗 2026-12-09..2026-12-11；已有原始 daily_bs 到 2026-12-09；面板 bs_aligned 到 2026-12-08 | 12-10/11 amount/isST/preclose 仍无产出 |
| 宇宙与 ST 口径 | fetch_bs 前缀宇宙 3397 只 ≠ v2 面板 3446 只；daily_bs 12-09 ST=141、面板 12-08 isST_lastday=140 | 增量接通须映射报漏斗（未跑） |
| 入场/离场/成本三列 | 不适用（非回测）=未核实 | 纸面 only，不动真钱 |
| 联网探针 | login error_code=10002007 error_msg='网络接收错误。' sec=0.00；[Errno 104] Connection reset by peer | 沙箱阻断 baostock 登录，停、不重试风暴 |
| 漏斗 | probe_ok=False stocks_queried=0 rows_total=0 | 小样本 10 只未执行（探针未过） |
| amount 单位（离线） | amount/(volume*close) median=0.9994 min=0.9746 max=1.0142（n=18） | amount=元、volume=股 |
| 面板对齐（离线） | 2026-12-08 sample=9 amt_match=9/9 isST_match=9/9（float32 相对容差 1e-5） | 面板 amt=baostock amount 元、isST bool；面板无 preclose/turn 列 |
| 新浪对账（离线） | matched=9，open/high/low/close exact=9/9、volume_vs_volume_shares exact=9/9、preclose_vs_prev_close exact=9/9 | adjustflag="3" 不复权口径与新浪一致（样本内无除权股） |
| daily_bs 12-09 基准 | rows=3194 amount_nonnull=3192 isST_nonnull=3194 ST=141 preclose_nonnull=3194 turn_nonnull=3192 | 与 2419 一致 |
| 全主板增量耗时 | 未核实 | 探针被阻、无 per-stock 秒数；串行公式=per_stock_sec×3397，并发会话未测 |
| 结论一句 | 增量包装联网验收未通过（baostock 登录沙箱连接重置 10002007，12-10/11 未产出=未核实）；离线口径对齐通过（amount 元/isST/preclose/不复权与面板、新浪一致），须沙箱外或网络放通后重跑探针才算接通 | 不全量爬、未改已有数据文件 |

## 试跑过程与阻塞证据

1. 读 2419 report 与 `ashare-data/fetch_bs.py`：FIELDS=`date,code,open,high,low,close,preclose,volume,amount,turn,tradestatus,isST,pctChg`，`adjustflag="3"`（不复权），逐股 query、无增量入口；baostock 00.9.40 已装 `~/.local`（run.py 内置 PYTHONPATH 插入）。
2. 1 只股探针：`bs.login()` 即失败——`[Errno 104] Connection reset by peer`，`error_code=10002007`，`error_msg='网络接收错误。'`，sec=0.00。按规矩停：未查 sh.600000、未扩小样本、未重试风暴（脚本每跑只 login 一次；本项共跑 3 次含离线段开发，3 次均同错）。
3. 故 12-09~12-11 新产出=0 行，12-10/11 amount/isST/preclose=未核实；12-09 已有原始产出（daily_bs）不算本次增量成果。

## 离线口径对齐（已有产出 vs 面板 cache / 新浪，替代不了联网验收）

- amount 单位：9 只×12-08/09 共 18 行，amount/(volume×close) median=0.9994 → amount 为元、volume 为股；面板 `bs_aligned.amt` 同口径（元，float32），12-08 样本 amt_match=9/9、isST_match=9/9。注：面板 cache_full5_v2 的 V 为手口径量级（sh600000 末日 676755.81 ≈ volume 股/100），与 amount 不同列、勿混。
- isST：daily_bs int8 0/1 → 面板 bool，样本一致；12-09 ST=141 vs 面板 12-08 的 140（翻转明细未核实，增量跑通后须打印）。
- preclose：面板无此列（03_align_bs 只取 close/amount/isST，2419 已指明）；样本 12-09 preclose 与新浪 prev_close exact=9/9，样本内无除权股，官方除权 preclose 证据沿用 2419（2026 年 ≠昨收 2895 处），本次未新增核实。
- 复权：adjustflag="3" 不复权，OHLC 与新浪 gap_sina exact=9/9/9/9；复权因子由 preclose 链推导仍未对账=未核实。
- turn：daily_bs 12-09 turn_nonnull=3192，面板无此列，增量对齐须保留（2419 方案第 2 条，未执行）。

## 2419 验收清单逐项（本次状态）

- [ ] 信号日 amount/isST/preclose/turn 同日齐全：**未核实**（联网被阻，12-10/11 无产出；12-09 基准 rows=3194/amount=3192/isST=3194/preclose=3194/turn=3192 已复核）
- [ ] amt_raw 20 日窗口连续无洞：**未核实**（12-10 起缺口未补，窗口随缺口日推移将断）
- [x] 重叠对账口径（离线部分）：daily_bs 12-09 vs 新浪 OHLCV exact=9/9（样本）；isST 翻转数打印=未核实（待增量跑通）
- [ ] 官方 preclose 入台账：**未核实**（面板无 preclose 列，对齐脚本未改——不在本项授权内）
- [ ] 竞价快照 09:25：**未核实**（2419：TDX 7709 沙箱 reset，本项未重测）
- [ ] 费用四项填表 / 复权因子对账：**未核实**（同 2419）
- [ ] 输入快照存档：**未核实**（无新抓取；本项留 run.py+output.txt+results.json 为阻塞证据）

## 全主板增量耗时估计

未核实。探针在 login 阶段被阻，per-stock query 秒数无实测；串行总耗时=per_stock_sec×3397（fetch_bs 宇宙）或 ×3446（v2 面板，含映射缺失），baostock 多会话并发是否允许未测。网络放通后先跑 run.py 探针+10 只小样本，脚本自动打印 median per-stock 秒数与串行估计，再定分片数。

## 下一步（不执行，仅指明）

沙箱外/GitHub Actions 或网络放通环境重跑 `python3 run.py`（探针→10 只→对齐全自动）；通过后再写增量包装（START=缺口首日、append 新文件不覆盖历史、映射 3397→3446 打印漏斗、对齐保留 preclose/turn）。403/429/连接重置继续停并记录。

可复跑命令：`cd ~/workspace/helper2448 && python3 run.py`（写 output.txt+results.json；联网探针 1 次 login，失败即停并转离线对齐；不改已有数据文件）
