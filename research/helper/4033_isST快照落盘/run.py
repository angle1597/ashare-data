#!/usr/bin/env python3
"""4033 isST当日截面快照落盘脚本 (paper only, 不下单, formal_pass=0).

新浪 hq 名称快照逐日存档: 只存当日截面, 明确非 PIT 历史、不回填
2026-12-09..14; 名称口径与 baostock isST 等价性未核实。
- 宇宙: 本地面板最新日 symbol 清单 (或 --universe-date 指定);
- 分批 <=80 只/请求, 限速 >=0.5 秒/请求, 403/429 立刻停并记录已完成
  批次 (不绕验证、不重试风暴; 其它 HTTP/网络错误同样停并记录);
- 存档: snapshot_YYYY-MM-DD.csv, 字段写死
  date,symbol,name,name_has_ST,fetch_ts,source;
- 断点续跑: 同日 snapshot 已存且 name 非空的 symbol 跳过, 只补缺口;
  落盘后按 symbol 去重压实 (优先保留 name 非空行);
- 校验: 行数/覆盖率、name 为空数、重复 symbol、name_has_ST 计数、
  与 2026-12-08 锚点 isST 对照 (一致/不一致计数, 不一致逐只列;
  期间戴帽/摘帽可能真实变化, 标注未核实、不判对错)。
输出打印并写入同目录 output.txt; report.md 数字复制自此。
用法: python3 run.py [--date YYYY-MM-DD] [--universe-date YYYY-MM-DD]
                     [--batch 80] [--sleep 0.6] [--limit N]
"""
import argparse
import csv
import datetime as dt
import pathlib
import re
import time
import urllib.error
import urllib.request

import pandas as pd

W = pathlib.Path.home() / "workspace"
SRC = W / "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "output.txt"
ANCHOR = "2026-12-08"
FIELDS = ["date", "symbol", "name", "name_has_ST", "fetch_ts", "source"]
SOURCE = "sina_hq_name_snapshot"
TZ = dt.timezone(dt.timedelta(hours=8), "Asia/Shanghai")

ap = argparse.ArgumentParser()
ap.add_argument("--date", default=dt.datetime.now(TZ).date().isoformat(),
                help="快照日期 (当日截面), 默认今日 Asia/Shanghai")
ap.add_argument("--universe-date", default=None,
                help="宇宙取面板该日 symbol; 默认面板最新日")
ap.add_argument("--batch", type=int, default=80)
ap.add_argument("--sleep", type=float, default=0.6)
ap.add_argument("--limit", type=int, default=0, help=">0 时只取前 N 只 (干跑)")
args = ap.parse_args()
assert 1 <= args.batch <= 80, "batch must be <=80"
assert args.sleep >= 0.5, "sleep must be >=0.5s/request"

lines = []
def p(s=""):
    print(s, flush=True); lines.append(s)

p("4033 isST当日截面快照落盘 (paper only, 不下单, formal_pass=0)")
p(f"CONFIG snapshot_date={args.date} batch={args.batch} sleep={args.sleep} "
  f"limit={args.limit} source={SOURCE} "
  f"scope=same_day_cross_section_only_not_PIT_history_no_backfill_2026-12-09..14")

# --- 本地面板: 最新日宇宙 + 2026-12-08 锚点 isST ---
latest = None
for ch in pd.read_csv(SRC, usecols=["date"], chunksize=500_000):
    m = ch["date"].max()
    latest = m if latest is None or m > latest else latest
universe_date = args.universe_date or latest
parts = []
for ch in pd.read_csv(SRC, usecols=["date", "symbol", "isST"],
                      dtype={"symbol": str}, chunksize=500_000):
    parts.append(ch[ch["date"].isin([ANCHOR, universe_date])])
df = pd.concat(parts, ignore_index=True)
uni = sorted(df[df["date"] == universe_date]["symbol"].dropna().unique())
if args.limit > 0:
    uni = uni[:args.limit]
anc = df[df["date"] == ANCHOR].dropna(subset=["isST"])
anchor_map = dict(zip(anc["symbol"], anc["isST"].astype(int)))
p(f"UNIVERSE panel_latest_date={latest} universe_date={universe_date} "
  f"symbols={len(uni)} anchor_date={ANCHOR} anchor_rows={len(anc)} "
  f"anchor_isST1={int((anc['isST'] == 1).sum())} "
  f"anchor_isST0={int((anc['isST'] == 0).sum())}")

# --- 断点续跑: 读已有同日快照, name 非空视为已完成 ---
snap = HERE / f"snapshot_{args.date}.csv"
done = {}
if snap.exists():
    with snap.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("symbol") and (row.get("name") or "").strip():
                done[row["symbol"]] = row
todo = [s for s in uni if s not in done]
p(f"RESUME snapshot_file={snap.name} exists={snap.exists()} "
  f"already_done_nonempty={len([s for s in uni if s in done])} todo={len(todo)} "
  f"resume_supported=1 skip_stored_symbols=1")

# --- 分批请求新浪 hq 名称快照 (4027 探针同源写法) ---
batches = [todo[i:i + args.batch] for i in range(0, len(todo), args.batch)]
requests_made = batches_done = fetched_rows = 0
stop_reason = "none"
new_rows = []
for bi, batch in enumerate(batches):
    if bi > 0:
        time.sleep(args.sleep)
    url = "https://hq.sinajs.cn/list=" + ",".join(batch)
    req = urllib.request.Request(url, headers={
        "Referer": "https://finance.sina.com.cn",
        "User-Agent": "Mozilla/5.0"})
    fetch_ts = dt.datetime.now(TZ).isoformat(timespec="seconds")
    requests_made += 1
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            status = r.status
            body = r.read().decode("gbk", errors="replace")
    except urllib.error.HTTPError as e:
        status = e.code
        stop_reason = ("403_429_stop_no_bypass_no_retry" if status in (403, 429)
                       else f"http_error_{status}_stop")
        p(f"FETCH batch={bi + 1}/{len(batches)} status={status} "
          f"stop={stop_reason} completed_batches={batches_done}")
        break
    except Exception as e:  # 网络/超时等: 停并记录, 不重试风暴
        stop_reason = f"network_error_stop:{type(e).__name__}:{e}"
        p(f"FETCH batch={bi + 1}/{len(batches)} status=ERR stop={stop_reason} "
          f"completed_batches={batches_done}")
        break
    if status != 200:
        stop_reason = f"http_status_{status}_stop"
        p(f"FETCH batch={bi + 1}/{len(batches)} status={status} "
          f"stop={stop_reason} completed_batches={batches_done}")
        break
    got = dict(re.findall(r'hq_str_(\w+)="([^"]*)"', body))
    nonempty = 0
    for s in batch:
        raw = got.get(s, "")
        name = raw.split(",")[0].strip() if raw else ""
        nonempty += bool(name)
        new_rows.append({
            "date": args.date, "symbol": s, "name": name,
            "name_has_ST": (int("ST" in name.upper()) if name else ""),
            "fetch_ts": fetch_ts, "source": SOURCE})
    batches_done += 1
    fetched_rows += len(batch)
    p(f"FETCH batch={bi + 1}/{len(batches)} status=200 requested={len(batch)} "
      f"name_nonempty={nonempty} fetch_ts={fetch_ts}")
p(f"FETCH_SUMMARY requests_made={requests_made} batches_total={len(batches)} "
  f"batches_done={batches_done} fetched_rows={fetched_rows} "
  f"stop_reason={stop_reason} "
  f"triggered_403_429={int(stop_reason.startswith('403_429'))}")

# --- 落盘: 合并已有+新取, 按 symbol 去重压实 (优先 name 非空), 排序写死格式 ---
merged = {}
if snap.exists():
    with snap.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("symbol"):
                merged[row["symbol"]] = {k: row.get(k, "") for k in FIELDS}
for row in new_rows:
    old = merged.get(row["symbol"])
    if old is None or (row["name"] and not (old.get("name") or "").strip()):
        merged[row["symbol"]] = row
rows = [merged[s] for s in sorted(merged)]
with snap.open("w", newline="", encoding="utf-8") as f:
    wtr = csv.DictWriter(f, fieldnames=FIELDS)
    wtr.writeheader()
    wtr.writerows(rows)
p(f"SNAPSHOT file={snap.name} fields={','.join(FIELDS)} rows_written={len(rows)}")

# --- 校验 ---
in_uni = [r for r in rows if r["symbol"] in set(uni)]
covered = [r for r in in_uni if (r["name"] or "").strip()]
empty_name = len(in_uni) - len(covered)
dup = len(rows) - len({r["symbol"] for r in rows})
st1 = sum(1 for r in covered if str(r["name_has_ST"]) == "1")
st0 = sum(1 for r in covered if str(r["name_has_ST"]) == "0")
p(f"VALIDATE universe_total={len(uni)} snapshot_rows={len(rows)} "
  f"rows_in_universe={len(in_uni)} covered_name_nonempty={len(covered)} "
  f"coverage={len(covered)}/{len(uni)}="
  f"{len(covered) / len(uni) if uni else 0:.4f} "
  f"name_empty={empty_name} missing_symbols={len(uni) - len(in_uni)} "
  f"duplicate_symbol={dup} name_has_ST1={st1} name_has_ST0={st0}")
if empty_name or len(uni) - len(in_uni):
    bad = [r["symbol"] for r in in_uni if not (r["name"] or "").strip()]
    missing = [s for s in uni if s not in merged]
    p(f"VALIDATE_GAPS name_empty_symbols={bad} missing_symbols_list={missing}")

# --- 与 2026-12-08 锚点 isST 对照 (差 7 天含真实戴帽/摘帽, 未核实不判对错) ---
match = mismatch = no_anchor = 0
mismatches = []
for r in covered:
    s = r["symbol"]
    if s not in anchor_map:
        no_anchor += 1
        continue
    if int(r["name_has_ST"]) == anchor_map[s]:
        match += 1
    else:
        mismatch += 1
        mismatches.append((s, r["name"], int(r["name_has_ST"]), anchor_map[s]))
compared = match + mismatch
p(f"ANCHOR_COMPARE anchor_date={ANCHOR} snapshot_date={args.date} "
  f"compared={compared} match={match} mismatch={mismatch} "
  f"match_rate={match / compared if compared else 0:.4f} "
  f"covered_without_anchor={no_anchor} "
  f"anchor_not_in_universe={len([s for s in anchor_map if s not in set(uni)])} "
  f"note=7day_gap_may_include_real_ST_changes_unverified_not_judged")
for s, name, nst, ast in mismatches:
    p(f"MISMATCH symbol={s} name={name} name_has_ST={nst} anchor_isST={ast} "
      f"note=may_be_real_change_2026-12-09..{args.date}_unverified")

p("NOTE 当日截面快照非PIT历史: 不回填2026-12-09..14; "
  "名称口径与baostock isST等价性未核实(锚点差7天含真实变更, "
  "一致性计数不能据此判等价); 403/429停不绕验证; 不下单")
p(f"SUMMARY snapshot_date={args.date} covered={len(covered)}/{len(uni)} "
  f"name_has_ST1={st1} anchor_mismatch={mismatch} requests={requests_made} "
  f"triggered_403_429={int(stop_reason.startswith('403_429'))} "
  f"stop_reason={stop_reason} formal_pass=0")
p("formal_pass=0")
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"WROTE {OUT} and {snap}")
