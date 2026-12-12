# 第1223项：crawl-auction 绿灯退出修复方案（1219 同病路径最小修复设计＋本地模拟验证）

| P2 固定表 | 值 |
|---|---|
| 类型 | 爬虫修复设计＋本地模拟（非回测；不改 workflow、不 dispatch、不推送、不改 HELPER_TODO、不下单） |
| 样本数（笔数／独立周数） | 不适用（模拟项）；10 个确定性场景 S1–S10（每场景旧/新各跑一遍，共 27+27 次模拟运行）＋延迟扫描 40 个交易日 × 5 档延迟（+0..+4 自然日）× 旧/新 |
| 区间 | 证据核对时点 2026-12-13；模拟合成日历 2026-12-07 起（工作日=交易日，合成长假 2026-12-24..31 共 8 日），延迟扫描至 2027-02-28 内前 40 个交易日 |
| 宇宙与 ST/退市口径 | 不适用（模拟项；真实脚本宇宙为主板 `is_main`，本项未改未测） |
| 入场与离场时点 | 不适用（模拟项） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（无回测终值） |
| 终值中位 p10 p90 | 不适用（无回测） |
| 最大回撤 | 不适用（无回测） |
| 两段（2021–23／2024–26） | 不适用（模拟项） |
| 逐年 | 不适用（模拟项） |
| 按周等权 t 值 | 不适用（模拟项） |
| 对照组（主板等权＋同期随机）及差值的 t 值 | 对照组=旧逻辑状态机（同场景同事件流）；差值见下（静默丢日 8→0），t 值不适用（确定性模拟非抽样） |
| 滚动样本外（前3年定参测下一年） | 不适用（模拟项；唯一参数 MAX_GAP=15 交易日为设计上限，未调参） |
| 试了多少组参数 | 0 组回测参数；设计参数 1 个（MAX_GAP=15，未做敏感性扫描，写明未核实） |
| 结论一句 | 最小修复=只改 auction.py 单日分支为「资产 max_date 缺口回补＋无缺口才合法绿灯＋缺口源站无数/手动填错日期响亮失败」，模拟中旧逻辑 10 场景静默丢 8 日、双档迟到 ≥1 日时 40/40 全静默丢，新逻辑静默丢 0（仅源站无数 1 日仍丢但响亮报警）、正常日请求量零增加。 |

可复跑命令：`python3 run.py > output.txt`（本目录；纯本地模拟不联网；证据文件经 PAT 只读 get-file 拉取，403/429 即停、本轮未触发；绝未 dispatch、未改 workflow）

## 1. 病灶证据（本轮只读拉取，sha 前 12 位）

- `research/helper/1219_crawl-zt-green-exit-audit/report.md`（sha=44038f5b7bd7）：crawl-auction 与 crawl-zt 同构，`exit_if_not_trading→SystemExit(0)`＋单日 `days=[d]` 无自愈，仅靠同日 16:30 补跑档兜底，双档同迟跨日即静默丢日；11 个 workflow 无 verify/alert。
- `.github/workflows/crawl-auction.yml`（sha=79f58e6e6cda）：schedule 双档 `30 1 * * 1-5`＋`30 8 * * 1-5`（北京 09:30/16:30），`DATE/FORCE/LIMIT` 由 inputs 注入（schedule 时为空），`concurrency: crawl-auction` 串行不并发，timeout 120 分钟，末步 `cd crawl && python auction.py`。
- `crawl/auction.py`（sha=bae85087ccc7）：:75-77 START/END 分支按 `c.workdays.is_workday` 枚举多日（回填通道已支持多日）；:79 单日分支 `d=target_date(); exit_if_not_trading(d); days=[d]`；:44-45 `run(days,codes)` 本就支持多日队列；:82 当日 a/s 全空 `raise SystemExit("no auction rows")`（非 0，响亮）；:91-95 upsert 按月分组、键 date+code 去重（多日回补天然幂等）；:86-89 09:30 正式撮合未入库时只存 series、16:30 补齐。
- `crawl/common.py`（sha=567d2bd600fd，与 1219 一致）：:20-22 `target_date()` 空 DATE 取执行日；:45-50 非交易日 `raise SystemExit(0)`；:57-62 `fetch_asset` 下载 Release 资产（失败与不存在都返回 None，未区分）；:83-100 `upsert` 合并去重。

根因一句：目标日=执行日＋只抓单日＋非交易日成功退出，三者叠加使「迟到跨日」与「正常非交易日」在退出码上不可区分，且无人回看资产缺了哪天。

## 2. 最小修复设计（只改 auction.py 单日分支，不动 workflow、不动 common.py）

参照 crawl-ann 六日窗口自愈范式（1219），但 auction 每日请求量大（全主板×1 日），固定窗口每跑翻倍不划算；改为**按资产实际缺口回补**，正常日零额外请求：

```python
# auction.py:78-79 else 分支替换（示意，未落地）
else:
    d = target_date()
    if os.environ.get("DATE"):            # 手动路径严格化
        if os.environ.get("FORCE") != "1" and not is_trading(d):
            raise SystemExit(f"DATE={d} 非交易日（填错参数？FORCE=1 才跑）")  # exit 非0
        days = [d]
    else:                                  # schedule 路径：缺口回补，永不因非交易日绿灯丢日
        have = asset_dates(TAG)            # 读 auc_当月+上月 parquet 的 date 列集合（fetch_asset）
        if not have:
            raise SystemExit("auction 资产为空/读不到，拒绝猜缺口，走 backfill-auction-tdx")
        gap = [x for x in bdate_range(max(have)+1day, d) if c.workdays.is_workday(x)]
        if len(gap) > 15:
            raise SystemExit(f"缺口 {len(gap)} 交易日 >15，需手动 backfill 核对")
        days = sorted(set(gap) | ({d} if is_trading(d) else set()))
        if not days:
            print(f"SKIP_NO_GAP {d} 非交易日且无缺口"); raise SystemExit(0)  # 合法绿灯
# run(days,...) 后校验：每个请求日 a 中行数>0（09:30 当日正式撮合未入库除外，
#   该日靠 series 落盘+16:30 补；历史缺口日无此借口），缺行日 -> SystemExit(非0) 响亮失败
```

设计要点与边界：

1. **迟到自愈**：双档迟到到周末/假期/次一交易日，首个真正执行的 run 按 max_date 缺口把丢的日一并抓回（`run()` 多日队列＋upsert 去重现成支持）；09:30 只存 series 时 auc 的 max_date 滞后一日，恰好使 16:30 档/次晨档把昨日正式撮合列入缺口重抓，是想要的行为。
2. **绿灯语义分离**：exit 0 只剩两种——正常抓完、或 `SKIP_NO_GAP`（非交易日且确认无缺口）；日志可 grep 区分。丢日路径要么被回补，要么 exit 非0（源站无数、缺口超限、资产读不到、手动填错日期），workflow 红灯即报警（1219 查明无 alert 机制，红灯是现有唯一信号）。
3. **正常日成本**：只多读当月＋上月两个 parquet 的 date 列（fetch_asset 本就是 upsert 前的现成动作），请求 stock-days 与旧逻辑相同（模拟 NORMAL-DAY COST 双档均为 2）。
4. **不改 common.py**：`exit_if_not_trading` 仍被 zt/ann/fflow/board 共用（1219），本修复只在 auction.py 内绕开它，不波及其他 workflow；zt 可照此模板另行修复（不在本项）。
5. **已知坑（落地时须处理，本项未核实）**：`fetch_asset` 下载失败与资产不存在都返回 None，`asset_dates` 须先 `gh release view` 区分，下载失败应响亮失败而非当空资产；首次建仓（资产真不存在）会被响亮失败挡住，须先手动 backfill 建仓或加 BOOTSTRAP 分支；缺口 15 日 × 全主板的单跑时长是否超 120 分钟 timeout 未核实（无单日耗时数据），落地前应以 1 日实测耗时定 MAX_GAP；TDX 历史竞价可回补期限未核实（承 1219），超期缺口将每跑响亮失败直至人工处置——这是有意设计（宁红勿静默），但需配套人工处置约定。

备选方案（未选）：固定 trailing 窗口（如 ann 的 d-4..d）——实现更简但每跑请求量 ×5 且长假后仍可能够不着；workflow 层传计划日期——GitHub schedule 不提供计划执行时刻，`github.event.schedule` 只有 cron 串，无法还原 intended date。缺口回补是唯一同时满足「零正常成本＋长假可愈＋不改 workflow」的方案。

## 3. 本地模拟结果（数字源于 output.txt）

10 场景（S1 正常双档／S2 周六无缺口／S3 单档迟到同日兜底／S4 双档迟到次日／S5 周五迟到周六／S6 周五迟到周一／S7 长假前日迟到假期中／S8 缺口日源站无数／S9 手动填错周六／S10 连丢 3 日）：

| 指标（S1–S10 合计） | 旧逻辑 | 新逻辑 |
|---|---|---|
| 模拟运行次数 | 27 | 27 |
| 请求 stock-days（日数计） | 21 | 29（多出的 8 全部是回补缺口日本身） |
| 丢日 | 8 | 1（S8 源站无数，不可回补） |
| **静默丢日** | **8** | **0** |
| 绿灯退出（丢日/假成功型） | 6 | 0 |
| 合法 SKIP_NO_GAP | 0 | 3 |
| 响亮失败 | 0 | 2（S8 源站无数、S9 填错日期） |

延迟扫描（40 个交易日逐日孤立注入双档同迟 k 自然日，次一交易日档正常）：k=0 时旧/新均丢 0/40；k=1/2/3/4 时旧逻辑均 **40/40 全丢且全静默**（迟到只要跨北京午夜，单日逻辑必然丢 intended 日，与迟到多久无关），新逻辑均 **0/40**（回补请求日数随 k 增：142/157/180/203 vs 旧 102/86/86/86，含次日正常档的重复请求计数）。正常日双档请求日数旧/新同为 2，零增加。

模拟假设（写明）：源站对历史日有数（S8 除外）；资产 max_date 可读且准确；交易日历判断正确；迟到 run 最终会执行（若 GitHub 直接丢弃 schedule 不执行，则靠再下一档/下一交易日的缺口回补，S6/S10 已覆盖该形态）。模拟未覆盖：资产读不到/首次建仓、缺口 >15 日、series 与正式撮合分别缺失的细分、真实单日耗时。

## 未核实

- crawl-auction 历史是否已发生绿灯丢日：未核实（承 1219，未拉运行历史比对资产 max_date）。
- TDX 历史竞价（opening_match_history/series）可回补期限、单日全主板抓取耗时、缺口 15 日是否超 120 分钟 timeout：未核实。
- MAX_GAP=15 为设计值，未做敏感性/耗时标定；落地前须实测单日耗时再定。
- 本设计未落地：未改 workflow、未改 auction.py、未 dispatch，模拟结论不等于生产已修复。

无过线候选（修复设计项不产生候选）；未推送、未改 HELPER_TODO，不下单不动真钱。
