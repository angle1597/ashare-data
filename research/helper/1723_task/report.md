# 1723 缺口4作用域分类表：1718作用域问题下signal_price等字段按盘前已知/当日不可补造逐项分类与两裁法适用（2026-12-13）

## P2固定表（本项无回测，格内未核实/不适用）

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场离场时点 | 成本0.25/0.5/1%三列（终值中位） | 终值中位p10p90（0.5%） | 最大回撤（0.5%中位） | 两段2021-23/2024-26（0.5%） | 逐年（0.5%） | 按周等权t | 对照组（主板等权+同期随机）及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（作用域分类表，新增试次0；纸面样本0） | 记录日2026-12-13；对象为1718作用域问题（待12-14前冻结） | 主板3446 v2；isST止于2026-12-08，退市覆盖未核实 | 盘前/09:25竞价/09:31首分钟（09:32汇总截止）/收盘后；只记录不入场 | 不适用/未核实（本项未跑） | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 未核实（纸面样本0） | signal_price等23项字段已按盘前已知/当日不可补造/派生混合/当日收盘后/公共承接分类并逐项标两裁法适用，只记录待12-14前冻结，不替裁定、不判定就绪，校验见output.txt |

可复跑命令：`cd ~/workspace/1723_task && python3 run.py > output.txt 2>&1`（仓库内同目录 `python3 run.py` 亦可；本地有src/时额外校验字段在源报告中可找到）

只记录分类、待12-14前冻结，不替裁定、不判定就绪、不报过线、不改1718/1713/1703/1681原文、不动真钱、不下单。来源（PAT拉取核实，2026-12-13，4文件均200）：1718 `research/helper/1718_task/report.md`、1713 `research/helper/1713_task/report.md`、1703 `research/helper/1703_task/report.md`、1681 `research/helper/1681_task/report.md`。不编新字段来源；各源12-14可达性未核实就标未核实（见文末）。

## 逐字依据（分类判据）

- 1703恒false通则对象：1698当日不可补造4项，「均为2026-12-14当日窗口、错过不可事后补造（E8/E10收盘后只汇总，源头仍是当日上午快照/首分钟）」；通则逐字：「`substitute_used`恒记false：禁止插补、禁止以测试快照/迟到数据替代、禁止事后补造；迟到采集如实记`captured_at`，不改标为窗口内。」
- 1681 `signal_price`冻结定义逐字：「leg_date前一交易日收盘价（原始价不复权）」；「时点：盘前（信号日收盘后可填）」；`price_source`二选一`prev_close_raw`/`official_preclose`。
- 1718作用域问题逐字要点：1703恒false辖当日不可补造项（E5/E6/E8/E10），`signal_price`是盘前已知量，两来源是同一价格的两个来源标注、除权日差异未核实；两种裁法实质是对作用域的两种划法。
- 裁法A界限逐字：「例外必须限定字段（`signal_price`）、kind（`prev_close_raw`）、时点（官方preclose到源前）三界」；不限界则禁令被掏空。
- 裁法B逐字要点：恒false作用域扩至`signal_price`，官方未到源则留空记`missing`/`not_captured`（语义拉伸），派生量`dev_auction_signal_pct`连锁`upstream_missing`，`slippage_pct`不依赖`signal_price`不受传导。

分类判据（本项只按上述时点定义归类，不新增证据）：盘前已知=leg_date开盘前已由前一交易日数据确定；当日不可补造=须在12-14当日窗口采集、错过不可事后补造；派生混合=由两类上游算出，适用性随上游传导；当日收盘后=收盘后逐腿填、事后可否补录未核实；公共承接=状态/标记字段，作用域随所辖字段。

## 作用域分类表（逐项：类别 × 两裁法适用）

| 字段 | 来源 | 时点 | 类别 | 裁法A适用（替代源允许+标记，例外三界） | 裁法B适用（恒false优先，替代源禁用） |
|---|---|---|---|---|---|
| `signal_price` | 1681冻结定义/1713缺口4 | 盘前（信号日收盘后可填） | 盘前已知 | 例外核心：prev_close_raw可用，substitute_used=true+kind标记（三界内） | 禁用prev_close_raw，官方preclose未到源则留空+missing/not_captured（语义拉伸） |
| `price_source` | 1681/1713缺口4 | 盘前随signal_price | 盘前已知 | 二选一保留，prev_close_raw⇔kind⇔true三方联动 | 不得填prev_close_raw；官方未到源时随signal_price留空（填法待冻结明示） |
| `substitute_used` | 1713公共表/1703通则 | 随所辖字段 | 公共承接（作用域待裁） | 仅白名单情形true，其余恒false | 恒false，无例外 |
| `substitute_kind` | 1713缺口4 | 盘前随signal_price | 盘前已知（标记字段） | prev_close_raw|null，与price_source联动 | 恒空或删字段（1713缺口4 true分支作废） |
| `prev_close（W4分列）` | 1681同步改法/1718裁法B | 盘前（执行日前收） | 盘前已知 | 是否纳入例外白名单待冻结明示；未明示则不自动适用A | 是否同禁待冻结明示；不明示则与signal_price口径不一致 |
| `limit_price（W4分列）` | 1681同步改法/1718裁法B | 盘前（由前收派生，公式未在本项核实） | 盘前已知（派生） | A下是否纳入例外白名单待冻结明示 | B下同prev_close同禁与否待冻结明示 |
| `recorder_signal_price` | 1681同步改法 | 盘前新增分列 | 盘前已知 | 与signal_price同源，例外适用与否随signal_price口径待冻结明示 | 同左随B口径待冻结明示 |
| `dev_auction_signal_pct` | 1681残余/1718两裁法 | 09:25竞价后可算 | 派生混合（盘前signal+当日竞价） | 按冻结定义算；是否继承substitute标记待冻结明示 | signal_price缺失则不可算，记upstream_missing+upstream_ref指signal_price行 |
| `auction竞价价（slippage_pct公式中的auction）` | 1681 slippage_pct公式 | 09:25当日 | 当日不可补造 | 不在例外白名单，恒false通则不变，缺失记missing不替代 | 同A（本已恒false，B不改变） |
| `E5-0925 snapshot（snapshot_status/route_id/row_count/universe_covered）` | 1703 E5行 | 2026-12-14 09:25当日采集 | 当日不可补造 | 不在白名单，测试快照不替代，恒false | 同A |
| `first_min_price` | 1681/1713缺口1 | 09:31首分钟（09:32汇总截止） | 当日不可补造 | 不在白名单，不用日线价冒充，恒false | 同A |
| `first_min_source` | 1681/1713缺口1 | 09:31随首分钟 | 当日不可补造（来源标记） | 为空时missing_reason必填；不适用替代例外 | 同A |
| `script_ready_at` | 1703 E6/1713缺口1 | 脚本须盘前就绪 | 盘前已知（就绪时刻）/迟到如实记 | 不适用替代例外；未就绪记script_not_ready，不塌缩 | 同A |
| `E6-0932（first_min_status/extracted_at/row_count）` | 1703 E6行 | 09:31后、09:32汇总截止前 | 当日不可补造 | 不在白名单，不以09:32后数据冒充首分钟，恒false | 同A |
| `slippage_pct` | 1681/1713缺口2 | 09:31后（竞价+首分钟齐） | 派生混合（两上游均当日不可补造） | 不依赖signal_price，不受缺口4例外影响；上游缺失记upstream_missing | 同A（1718明示不受signal_price传导） |
| `print_slippage_pct` | 1681 slippage_pct残余 | W4轨B print相对竞价（时点细节未核实） | 当日不可补造（派生） | 限定W4轨B专用、禁填62腿；不适用替代例外 | 同A |
| `close_price` | 1681/1713缺口5 | 收盘后逐腿（leg_date当日） | 当日收盘后（事后可否补录未核实） | 不在白名单；缺失close_status=missing+not_captured/upstream_missing，空≠0 | 同A |
| `dev_close_first_pct` | 1681/1713缺口7 | 收盘后（close+first_min齐） | 派生混合（收盘后+当日不可补造） | 任一上游缺失留空+upstream_missing+upstream_ref；不适用替代例外 | 同A |
| `E8-close-daily count_value` | 1703 E8行 | 快照09:25当日，计数汇总收盘后 | 派生混合（源头当日不可补造） | 无09:25快照则留空+missing，不编计数，恒false | 同A |
| `E10-close-W4 fill_summary_status` | 1703 E10行 | 快照/首分钟当日上午，成交汇总收盘后 | 派生混合（源头当日不可补造） | 竞价/首分钟任一缺失只记缺失因+missing，不编成交价，恒false | 同A |
| `status/missing_reason/upstream_ref` | 1713公共表/1703四码 | 随所辖字段 | 公共承接 | 四码不变不新增；替代已用非缺失，missing_reason留空 | 四码不变；not_captured被迫承接来源被禁（语义拉伸待明示） |
| `captured_at/source_route/raw_ref` | 1703公共字段 | 采集时如实记 | 公共承接（当日记录） | 迟到如实记captured_at，不改标窗口内；例外不覆盖 | 同A |
| `notes标签（entry_close/exit_close/morning_proxy）` | 1681/1713缺口6 | 随逐腿行 | 公共承接（口径标注） | 正常无码不记missing；标签缺失才记not_captured（字段级） | 同A |

## 分类读法（只记录，不替裁定）

- 真正受两裁法分歧影响的只有盘前已知组中的`signal_price`一系（`price_source`/`substitute_kind`/`recorder_signal_price`，及待明示的W4 `prev_close`/`limit_price`）与派生混合中的`dev_auction_signal_pct`（继承标记 vs 连锁missing）；其余当日不可补造/派生/收盘后字段在两裁法下处理相同（恒false、缺失留空、空≠0、四码承接），A的例外若越出三界才会波及它们——这正是1718要求例外限界的原因。
- `script_ready_at`是盘前已知但不涉及替代源：它记就绪时刻本身，两裁法均不适用例外，`script_not_ready`与`not_captured`不塌缩（1713缺口1）。
- `close_price`单列当日收盘后：不在1703当日不可补造4项内，1713缺口5以`not_captured`/`upstream_missing`承接；事后补录是否允许源报告未明示，标未核实，冻结时明示。
- 无论哪种裁法：四码不变不新增、`route_unverified`不表已用替代源、冻结留痕、改定义=新编号（沿1718/1681）。

## 冻结时待定（沿1718，只记录，执行人/时点未核实）

1. 二选一裁定本身（A或B），12-14前冻结留痕；本表只供对照，不替裁定。
2. 若A：例外三界原文是否含W4 `prev_close`/`limit_price`与`recorder_signal_price`、`dev_auction_signal_pct`标记继承、官方到源后已记录行回写与否。
3. 若B：`not_captured`拉伸承接明示、W4两字段同禁与否、`substitute_kind`删或恒空、`price_source`留空填法。
4. 共同：`close_price`事后补录允许与否、1672记录器20字段是否已含公共字段（未核实，沿1713）。

## 未核实（原样保留，不新增证据）

官方preclose到源时点与除权日差异、09:25三路线与首分钟源12-14可达性、1672记录器20字段全表、`close_price`事后补录口径、冻结执行人与最终裁法——均未核实。本项只做作用域分类与两裁法适用对照，不判定就绪、不改1665预注册。

## 结论

缺口4作用域分类表完成：23项字段按盘前已知/当日不可补造/派生混合/当日收盘后/公共承接逐项分类并标明裁法A（例外三界）与裁法B（恒false扩辖）各自适用范围，分歧实际只落在`signal_price`一系与`dev_auction_signal_pct`传导，其余字段两裁法处理相同；checks见output.txt，只记录待12-14前冻结，不替裁定、不判定就绪。
