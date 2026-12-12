# 1368 竞价抓取脚本稿（新浪hq批量解析+重试/停源逻辑，本地合成样本校验，只交稿不实抓）

## P2 固定表（数字原样复制 output.txt；本项是脚本稿非回测，0联网、0真实抓取、0成交）

| 项 | 值 |
|---|---|
| 样本数 | 合成样本5只代码、7个用例、校验14/14 PASS（output.txt `SUMMARY1368 checks=14/14 PASS synthetic_codes=5 cases=7 network=0 backtest=0`）；真纸面样本仍0日/0笔 |
| 区间 | 无回测区间，不适用；脚本时点按1358：首抓09:25:10、重试09:25:40/09:26:10、判定截止09:29:30、硬停09:30:00（Asia/Shanghai） |
| 宇宙与 ST/退市口径 | 不适用（脚本稿，合成代码600000/000001/600001/000002/600002、合成价，非真实行情）；实抓时宇宙/ST口径照1358（主板3446、PIT isST剔除、价≥3，只抓候选批量1请求），本稿未核实 |
| 入场与离场时点 | 不适用（不下单、不判真实入场）；判定逻辑照1358：ratio=auction_price/模板prev_close∈[0.960,0.970]含端点，09:30后价只审计不回填 |
| 成本 0.25%/0.5%/1% 终值中位 | 不适用（脚本稿非回测），未核实 |
| 终值中位 p10 p90（0.5%） | 不适用，未核实 |
| 最大回撤中位（0.5%） | 不适用，未核实 |
| 两段 2021–23/2024–26（0.5%） | 不适用，未核实 |
| 逐年 2021–2026（0.5%） | 不适用，未核实 |
| 按周 t 中位（0.5%） | 不适用（0周），未核实 |
| 对照组及差值 t | 不适用，未核实 |
| 滚动样本外 | 不适用；真纸面竞价抓取尚未实跑，本稿为执行前置脚本 |
| 结论一句 | 按1358规格交稿：新浪hq批量解析（name[0]/open[1]/prev_close[2]/current[3]/volume_raw[8]/date[30]/time[31]）+腾讯qt备源1次+push2禁用+最多3次重试+403/429停源+缺失记no_open_price，本地合成样本14/14 PASS，未实抓、无过线候选。 |

可复跑命令：`python3 run.py > output.txt 2>&1`（在交付目录内；纯本地合成样本，不联网，输出原样见 output.txt）

交付文件：`report.md`、`run.py`、`output.txt`。未改 HELPER_TODO.md，未做真实竞价抓取。

## 1. 脚本结构（run.py，fetcher 注入式，稿内无网络代码路径被调用）

- `parse_sina_hq(text)`：正则拆 `var hq_str_sh600000="...";`，逗号字段序 name[0]/open[1]/prev_close[2]/current[3]/volume_raw[8]/date[30]/time[31]；空载荷记 `empty_payload`、字段<32记 `short_fields_<n>`、非数字记 `non_numeric_price`，坏行保留不静默丢弃。真实响应为 GBK，实抓接线时须以 GBK 解码后传入（本稿合成样本为 str，未核实真实编码细节）。
- `parse_tencent(text)`：备源 `v_sh600000="...~..."`，只取 current[3]/prev_close[4]/datetime[30]，判定价=current，source 标 `tencent_current_pre0930`（09:30前 current=竞价打印价为1358未核实假设）。
- `build_batch_url()`：代码前缀 6/9→sh、0/2/3→sz，逗号连成1次批量请求 URL；主源 `https://hq.sinajs.cn/list=<codes>`（实抓须带 `Referer: https://finance.sina.com.cn`，稿内 `HEADERS_SINA` 仅登记未发送），备源 `https://qt.gtimg.cn/q=<codes>`，push2 不出现于任何路径（禁用）。
- `fetch_auction(codes, template_prev, fetcher, expect_date, now)`：状态机，fetcher 由调用方注入 `(source,url,attempt_time)->(status,text)`，可抛 TimeoutError。实抓接线只需把 fetcher 换成带超时的 HTTP GET 并按 ATTEMPT_TIMES 睡眠到点；本稿测试 fetcher 全为合成返回值。

## 2. 重试/停源/缺失逻辑（逐条对1358）

| 情形 | 逻辑 | 校验用例 |
|---|---|---|
| 首抓/重试 | 09:25:10首抓，整批陈旧（date≠期望日或time<09:25:00）/空/超时/非200才重试09:25:40、09:26:10，主源最多3次 | case2 陈旧→第2次成功；case5 超时×3封顶 |
| 403/429 | 主源即停源不重试、不换代理/UA，转腾讯备源只试1次；备源再403/429全停全缺失 | case3 403→备源成功；case4 429+403→全缺失，调用序列[sina,tencent] |
| 备源 | 主源3次耗尽或403/429后只试1次，失败不再试任何源 | case5 3+1封顶 |
| 单只缺失 | 缺行/open≤0/坏行→`reject_reason=no_open_price`、`data_status=missing_auction`、`pass_open_band=None`（不判带外、不前填），其余照常判，notes标`partial_missing_<n>/<总数>` | case1 缺行+open=0两只，partial_missing_2/5；case7 短行 |
| 全缺失 | 全记no_open_price，notes=`auction_missing_all`（上游 w4_band_events_today 须留空非0，照1358，本稿只产行级记录） | case4/case5 |
| 判定 | ratio 以模板 prev_close 为分母，[0.960,0.970]含端点；open与current差>0.005标`open_current_mismatch`仍以open判带；源prev_close与模板不一致标`prev_close_mismatch_template_kept`不改模板 | case1 0.965落带/0.99带外/0.960边缘+mismatch落带；case3备源0.970边缘落带 |
| 截止 | now>09:29:30直接拒绝抓取（fetcher不被调用），全记no_open_price+`after_cutoff_not_fetched`；09:30后价审计-only由执行人纪律保证，脚本不回填 | case6 09:29:31零调用 |

## 3. 本地校验结果（output.txt 原样要点）

- `SUMMARY1368 checks=14/14 PASS synthetic_codes=5 cases=7 network=0 backtest=0`
- case1：600000 ratio=0.965落带、000001 ratio=0.99带外、600001缺行no_open_price、000002 open_le_zero、600002 ratio=0.96边缘落带且标open_current_mismatch，1次尝试零备源。
- case2：整批陈旧（date=2026-12-11）重试后成功，attempts=2。
- case3：主源403停源，备源腾讯1次成功，ratio=0.97边缘落带。
- case4：主源429+备源403，调用序列[sina,tencent]后全缺失。
- case5：主源超时3次（09:25:10/09:25:40/09:26:10）+备源1次超时，全缺失。
- case6：09:29:31拒绝抓取，fetcher零调用。
- case7：短字段行记short_fields_3缺失，不崩、不判带外。

## 未核实清单

新浪 open[1]/volume[8] 字段索引与量纲（volume 只记原值+`unit_unverified`）、腾讯 current=竞价打印价假设、09:25:10打印落定假设、真实 GBK 解码与响应格式、真实 HTTP 超时/限流行为、2026-12-14是否交易日、执行人/备份与触发方式——均未核实（承1358），本稿未联网验证任何一项。试次：0新参数搜索、0回测、0联网，仅脚本稿+合成样本校验14项。纸面only，不下单；只新增 research/helper/1368_auction-fetch-draft/，未改 HELPER_TODO.md 与 research/ 已有文件。
