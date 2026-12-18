# 6520_task

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 源码1文件 | crawl/auction.py@bae8508 | 主板（is_main） | 09:25正式撮合/过程快照 | 未跑收益/不适用 | 未核实 | 未核实 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | auc_vol为手已确认,matched_vol单位未核实须与正式撮合对照销账 |
可复跑命令: python research/helper/6520_task/run.py

## 判定
- 正式撮合 `auc_vol_lots` 单位=手：字段名明示 lots，且 `auc_amt_est=price*volume*100` 与手→股换算一致，已销账。
- 过程快照 `matched_vol/unmatched_vol` 单位未核实：源码把 eltdx 的 `p.matched_volume/p.unmatched_volume` 原样落盘，无换算、无单位注释；不能由正式撮合的「手」类推。销账须同日同票末快照 matched_vol 与 auc_vol_lots 对照（比值≈1 为手、≈100 为股），列入下一批 6525。
- 节奏：约3秒一条为服务端历史序列（收盘后回取），非本地采样；`time` 为 `p.time_label` 原样，无 ≤09:25 过滤，time>09:25 行若服务端返回即原样入库，来源未核实——使用代理口径时必须显式截断 ≤09:25 并记录截断行数。
- 序列自 2025-07-22 起；序列异常被吞（except: pass），缺票与真无快照不可区分，使用时须报覆盖率。
- 6515 预注册代理口径（09:25 前末快照）维持，但填充量数值在单位销账前只报原始值、不换算金额。


## output.txt
```
auc_YYYYMM.parquet：每只主板股当日 09:25 正式撮合（price 元, vol 手, order_count 笔）
aucseries_YYYYMM.parquet：集合竞价过程快照（约 3 秒一条，含虚拟匹配价、匹配量、未匹配量及方向；2025-07-22 起服务器才有）
auc_vol_lots=t.volume, auc_amt_est=round(t.price * t.volume * 100, 2)
pts.append((day.isoformat(), code, p.time_label, round(p.price, 3), p.matched_volume, p.unmatched_volume, p.unmatched_direction_raw))
columns=[date, code, time, price, matched_vol, unmatched_vol, unmatched_dir]
if want_series and day >= dt.date(2025, 7, 22):
auc_vol_unit=lots(手) confirmed_by_field_name_and_amt_x100
matched_vol_unit=UNVERIFIED raw p.matched_volume passthrough, no conversion, no unit comment
unmatched_vol_unit=UNVERIFIED same passthrough
rhythm=server-side series history, docstring approx 3s/point, not local sampling
time=p.time_label verbatim, no <=09:25 filter in source; rows >09:25 if server returns them pass through, origin UNVERIFIED from source
series_start=2025-07-22; series exceptions swallowed (except: pass)
price_rounded_3dp=yes
formal_pass=0
```
