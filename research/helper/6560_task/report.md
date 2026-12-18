# 6560 aucseries fetch 静默抹历史修复提案落盘

## 机制与依据（6540 已核实，直接引用，不编新数字）

- 机制：96 项积累依赖逐日追加；fetch 下载失败静默可抹多日历史。
- 设计为追加 upsert 非逐日覆盖；`crawl/auction.py:95` upsert `aucseries_{ym}.parquet`，keys=[date,code,time]。
- `crawl/common.py:57-62` `fetch_asset` 不查 `gh release download` 返回码，资产不存在与下载失败不区分，失败返回 None，upsert 只用当日数据，publish `--clobber`（`common.py:75`）抹多日历史不报错。
- `common.py:83-89` concat + drop_duplicates keep=last。
- 资产 `aucseries_202612.parquet` 1,190,430B，仅 2026-12-17 单日、积累 1/20。

本项只提案，不改工作流/源码；`run.py` 只做合成逻辑验证，不联网、不改真源码。

## 代码级最小修复提案（拟改伪代码/diff 片段，fail-closed）

### 1) `fetch_asset`：先查存在性，查返回码，区分不存在 vs 下载失败

```diff
# crawl/common.py fetch_asset（拟改，示意）
- def fetch_asset(name):
-     subprocess.run(["gh", "release", "download", ..., "--pattern", name])  # 不查返回码
-     if not os.path.exists(path):
-         return None          # 不存在与下载失败混同，静默
-     return read(path)
+ def fetch_asset(name):
+     # 先查资产存在性（gh release view / api 列资产名）
+     exists = asset_exists(name)          # 查询本身失败（403/429/网络）→ 抛错停手，不重试
+     if not exists:
+         print(f"[funnel] asset {name} 不存在，允许从零积累（首日）")
+         return None                      # 仅此情形允许从零
+     r = subprocess.run(["gh", "release", "download", ..., "--pattern", name],
+                        capture_output=True, text=True)
+     if r.returncode != 0:                # 资产存在但下载失败
+         raise RuntimeError(              # fail-closed：抛错，禁 publish，历史不变
+             f"asset {name} 存在但下载失败 rc={r.returncode}: {r.stderr.strip()}")
+     if not os.path.exists(path) or os.path.getsize(path) == 0:
+         raise RuntimeError(f"asset {name} 下载后文件缺失/为空，禁 publish")
+     return read(path)
```

要点：403/429 在存在性查询或下载任一步出现均停手记录、不重试、不 publish（沿用既有纪律）；只有「确认不存在」才返回 None 走从零路径。

### 2) `upsert`：发布前历史日期集与行数守卫 + 漏斗打印，断言失败中止且不 publish

```diff
# crawl/common.py upsert（拟改，示意；concat+drop_duplicates keep=last 不变）
  def upsert(name, new_df, keys):
      old_df = fetch_asset(name)           # 失败已在上面抛错，不会静默降级为当日数据
      old_dates = set(old_df["date"]) if old_df is not None else set()
      old_rows = len(old_df) if old_df is not None else 0
      merged = concat([old_df, new_df]).drop_duplicates(keys, keep="last")  # 83-89 现逻辑
      merged_dates, merged_rows = set(merged["date"]), len(merged)
+     # 漏斗打印（每轮必打，薄池/丢史可见为数字）
+     print(f"[funnel] {name} old_rows={old_rows} old_dates={sorted(old_dates)} "
+           f"new_rows={len(new_df)} new_dates={sorted(set(new_df['date']))} "
+           f"merged_rows={merged_rows} merged_dates={sorted(merged_dates)}")
+     # 历史守卫：断言失败 → 抛错中止，绝不走到 publish --clobber
+     assert old_dates <= merged_dates, \
+         f"合并丢失历史日期 {sorted(old_dates - merged_dates)}，中止不 publish"
+     assert merged_rows >= old_rows, \
+         f"合并行数倒退 old={old_rows} merged={merged_rows}，中止不 publish"
      publish(merged, name)                # --clobber 仅在守卫通过后执行
```

### 3) 可选（6540 清单第 4 条）

- 发布后回读：publish 后重新 `fetch_asset` 回读，断言回读日期集 ⊇ 合并日期集、行数不减；不符则报错告警（此时历史已覆盖，回读只作发现手段，故不能替代发布前守卫）。
- 按日 dated 备份：publish 前另存 `aucseries_{ym}_{yyyymmdd}.parquet` 备份资产，误抹可回滚到前一日版本；备份本身失败不阻断主流程，但须打印。

## 验收合成场景清单

`run.py` 已用合成逻辑验证守卫判定（不联网），6/6 PASS：

| 场景 | 期望行为 | 自检结果 |
|---|---|---|
| 资产不存在首日 | 允许从零积累，publish 当日数据 | PASS |
| 存在下载成功追加 | 合并追加，日期集/行数守卫通过后 publish，漏斗打印 | PASS |
| 存在下载失败中止历史不变 | 抛错中止，禁 publish，旧资产原样保留 | PASS |
| 合并行数倒退中止 | 断言失败中止，禁 publish（本自检同时触发丢历史日期） | PASS |
| 403 停手不重试 | 停手记录，禁 publish，不重试 | PASS |
| 429 停手不重试 | 停手记录，禁 publish，不重试 | PASS |

真实落地验收（须另行授权改源码后）：在测试 release/临时资产上逐场景注入（删资产、断网/错 pattern、截断旧文件）复跑上表，并核对漏斗日志与资产日期集；未授权前未核实。

## 回滚与授权说明

- 本项只提案落盘，未改任何工作流/源码，未推仓库（父级统一推送）。
- 改 `crawl/common.py` / 工作流须另行授权；授权后最小改动即上文两处（fetch_asset + upsert 守卫），可选回读/备份可后置。
- 回滚：改动为纯增守卫与抛错，无数据格式变化；回滚 = revert 该提交即可恢复旧行为。若已启用 dated 备份，误抹历史可由最近备份资产 `--clobber` 回滚覆盖，再重跑当日追加。
- 风险提示：守卫上线后，下载偶发失败将使当日积累整轮失败（fail-closed 的代价），需靠次日重跑补齐；这优于静默抹史后无从察觉。

## P2 固定表（13 列，非交易项）

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 未跑（非交易项） | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 代码级修复提案已落盘、合成自检6/6过，只提案未改工作流，formal_pass=0 |

数字口径：上文资产字节数/日期/积累进度均为 6540 已核实引用；合成场景行数为自检构造值，非真实数据；真实落地效果未核实。

## output.txt

```
6560 aucseries fetch 静默抹历史修复提案要点
机制: 96项积累依赖逐日追加 upsert; fetch 下载失败静默可抹多日历史 (6540)
现状: common.py:57-62 fetch_asset 不查返回码, 不存在/失败不区分, 失败返回 None;
      publish --clobber (common.py:75) 抹多日历史不报错; 资产仅 2026-12-17 单日 1/20
修复1: 查返回码/先查资产存在性, 存在但下载失败抛错禁 publish, 不存在才从零
修复2: 发布前断言合并日期集 ⊇ 旧日期集、行数不减, 断言失败中止且不 publish
修复3: 打印漏斗 旧/新/合并 行数与日期
修复4(可选): 发布后回读校验 / 按日 dated 备份
授权: 改工作流/源码须另行授权, 本项只提案不改真源码

验收合成场景自检:
  [PASS] 资产不存在首日: action=from_zero 资产不存在，允许从零积累（首日）
  [PASS] 存在下载成功追加: action=use_old guard=True 日期集与行数守卫通过，允许 publish; 漏斗 old_rows=100 old_dates=['2026-12-17'] new_rows=100 new_dates=['2026-12-18'] merged_rows=200 merged_dates=['2026-12-17', '2026-12-18']
  [PASS] 存在下载失败中止历史不变: action=abort 资产存在但下载失败 rc=1，抛错禁 publish
  [PASS] 合并行数倒退中止: action=use_old guard=False 合并丢失历史日期 ['2026-12-16']，中止且不 publish
  [PASS] 403停手不重试: action=abort HTTP 403 停手不重试，禁 publish
  [PASS] 429停手不重试: action=abort HTTP 429 停手不重试，禁 publish
场景齐全: required=6 present=6 missing=[]
SELF-CHECK PASS: 守卫判定逻辑合成验证通过 (未联网, 未改真源码)
formal_pass=0 (非交易项, 只提案)
```
