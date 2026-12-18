# 6540_task aucseries资产追加vs覆盖判定

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 资产1个（aucseries_202612.parquet，1,190,430B）/源码3文件 | 资产created/updated 2026-12-17T15:24:10Z/15:24:11Z，内容仅2026-12-17单日（6535实查） | Release tag `auction`；无isST字段，ST/退市口径未核实 | 不适用（采集链路诊断） | 未跑收益/不适用 | 未核实 | 未核实 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 设计为追加（upsert先下载旧资产concat去重再clobber上传），非逐日覆盖；但下载失败被静默吞掉，一次失败即抹历史，须修 |

可复跑命令: `python3 run.py`（同目录产出 output.txt；经 gh_pat.py 拉 Release 元数据与源码，403/429立停）

## 判定：追加（upsert），不是逐日覆盖；但有一个能把追加变覆盖的静默失败点

机制：96项积累靠 aucseries 按月资产逐日变厚；若逐日覆盖只留最新日，积累永远停在1/20（6535）。本项实查资产元数据＋采集源码定性，只诊断不改工作流。

证据：

- 资产元数据（2026-12-18实查）：Release tag `auction` 内 `aucseries_202612.parquet` 唯一一份，size=1,190,430B（与6535本地副本一致），created_at=2026-12-17T15:24:10Z、updated_at=2026-12-17T15:24:11Z、download_count=1。get-release 返回资产列表1000条（999条 bf_ 回填分片＋本资产），总数是否截断未核实。注意 publish 用 `--clobber` 上传会删旧资产重传，created_at 每次发布都会重置，故 created≈updated 不能证明12-17是首次发布；15:24Z=北京时间23:24，与工作流两个 cron（09:30/16:30）均不吻合，触发方式未核实。
- 源码上传逻辑（追加三件套齐全）：`crawl/auction.py:95` 按月 `upsert(TAG, f"{pref}aucseries_{ym}.parquet", g, ["date","code","time"])`；`crawl/common.py:57-62` fetch_asset 先 `gh release download` 拉已有资产；`common.py:83-89` upsert 把旧表与新数据 `pd.concat([old, df])` 后按 date+code+time 去重 keep="last"；`common.py:75` publish 以 `gh release upload --clobber` 替换资产文件——clobber 只是文件层替换，内容层是累积的。工作流 `.github/workflows/crawl-auction.yml` 周一至周五09:30主跑＋16:30补跑，concurrency组防并发互踩。
- 与实测的落差：资产内容仅2026-12-17单日（6535：222,333行、末快照3179只）。追加设计下若12-14/15/16日跑成功发布，内容应含多日；现单日说明此前或未成功发布、或历史被抹，单凭元数据＋源码不能区分，未核实。积累仍1/20、差19日；只要后续日跑 fetch 成功，资产将逐日变厚，96项可排期（约再19个交易日）。
- 静默覆盖风险点（实锤）：`common.py:57-62` fetch_asset 不检查 `gh release download` 的返回码——资产不存在与下载失败（限流/网络/资产列表分页等）不区分，失败时本地无文件即返回 None，upsert 便只用当日数据拼表，随后 publish --clobber 把多日历史一并抹掉且不报错。这是追加设计唯一能退化为逐日覆盖的路径。

最小修复清单（只列不改，待后续项执行）：

1. fetch_asset 检查下载返回码：先查资产是否存在（如 `gh release view` 资产列表），存在但下载失败→抛错终止、禁止 publish（fail-closed）；不存在才允许从零开始。
2. upsert 发布前断言：合并后日期集合 ⊇ 旧资产日期集合、行数不减；断言失败中止上传并留日志。
3. upsert 打印漏斗：旧行数/旧日期、新行数/新日期、合并后行数/日期，进工作流日志可查。
4. （可选）发布后回读资产元数据核对 size/updated_at 变化，或按日另存 dated 备份资产防单点抹除。

formal_pass=0（链路诊断，不跑收益、不改成本假设）。

## output.txt

```
release_tag=auction created_at=2026-12-10T19:04:40Z assets_returned=1000
target_asset_count=1
asset name=aucseries_202612.parquet size=1190430 created_at=2026-12-17T15:24:10Z updated_at=2026-12-17T15:24:11Z download_count=1
non_bf_assets_in_returned_list=['aucseries_202612.parquet']
note_assets_list_may_truncate_at_1000=unverified_total_count
src .github/workflows/crawl-auction.yml:9: - cron: "30 1 * * 1-5"   # 北京 9:30 周一至周五（主跑：9:25 撮合刚结束即采）
src .github/workflows/crawl-auction.yml:10: - cron: "30 8 * * 1-5"   # 北京 16:30 周一至周五（补跑/校验：upsert 按 date+code 去重，重复跑安全）
src .github/workflows/crawl-auction.yml:13: concurrency: {group: crawl-auction, cancel-in-progress: false}
src .github/workflows/crawl-auction.yml:24: - run: cd crawl && python auction.py
src crawl/auction.py:92: out.append(upsert(TAG, f"{pref}auc_{ym}.parquet", g, ["date", "code"]))
src crawl/auction.py:95: out.append(upsert(TAG, f"{pref}aucseries_{ym}.parquet", g, ["date", "code", "time"]))
src crawl/auction.py:96: publish(TAG, out, "主板 09:25 正式撮合 + 竞价过程快照（含未匹配量）")
src crawl/common.py:57: def fetch_asset(tag, name):
src crawl/common.py:61: gh("release", "download", tag, "-p", name, "-D", DATA, "--clobber")
src crawl/common.py:65: def publish(tag, files, note="auto data"):
src crawl/common.py:75: r = gh("release", "upload", tag, *files[i:i + 20], "--clobber")
src crawl/common.py:83: def upsert(tag, name, df, keys):
src crawl/common.py:88: df = pd.concat([old, df], ignore_index=True)
src crawl/common.py:89: df = df.drop_duplicates(keys, keep="last").reset_index(drop=True)
logic fetch_existing=True concat_old_new=True dedup_keep_last=True publish_clobber=True fetch_checks_returncode=False
verdict=append_upsert_by_design
risk=fetch_asset_ignores_download_returncode_silent_fresh_start_then_clobber_wipes_history
asset_content_days=1 (6535实查2026-12-17单日3179只末快照; 本项未重下parquet)
formal_pass=0
```
