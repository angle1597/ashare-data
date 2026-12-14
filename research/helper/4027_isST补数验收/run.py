#!/usr/bin/env python3
"""4027 isST补数验收实跑 (paper only, 不下单, formal_pass=0).

核 2026-12-09..15 isST 可得源与字段完整性:
1) 本地源: data-3y 主面板 csv.gz 逐日 isST 非空率 + gap 文件列 +
   bs_aligned_v2/cache_full5_v2 npz 末日 + supplement/ 补数目录;
2) 与 12-08 口径一致性抽查: 锚点分布 + 确定性样本 (isST=1/0 各前5只);
3) 公开源小探针 (仅1次请求, 10只样本): 新浪 hq 名称快照是否含 ST,
   与 12-08 锚点对照。名称快照是探针当日口径, 不是 12-09..14 的 PIT
   历史 isST, 不得回填; 403/429 立即停、不绕验证。
验收: 09/10/11/14 每交易日 isST 非空率=100% (有行股) 且有源标注,
才算补齐并按 4021 口径重跑首行; 否则写明卡点、不造数、fail-closed 维持。
输出写入同目录 output.txt 并打印; report.md 数字复制自此。
"""
import datetime as dt
import importlib.util
import pathlib
import re
import urllib.error
import urllib.request

import numpy as np
import pandas as pd

W = pathlib.Path.home() / "workspace"
SRC = W / "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
GAPS = [W / "data-3y/gap_sina.csv", W / "data-3y/gap_20261214.csv"]
SUPP = W / "data-3y/supplement"
BS = W / "18w-work/bs_aligned_v2.npz"
CACHE = W / "18w-work/data/cache_full5_v2.npz"
OUT = pathlib.Path(__file__).resolve().parent / "output.txt"
ANCHOR = "2026-12-08"
WINDOW = [dt.date(2026, 12, d) for d in range(9, 16)]  # 12-09..12-15
TRADING = ["2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14"]  # 面板已有行日

lines = []
def p(s=""):
    print(s); lines.append(s)

p("4027 isST补数验收实跑 (paper only, 不下单)")

# --- 本地主面板: 分块只留 >=2026-12-04 ---
parts, total = [], 0
for ch in pd.read_csv(SRC, usecols=["date", "symbol", "close", "amount",
                                    "isST", "turnover", "source"],
                      dtype={"symbol": str}, chunksize=400_000):
    total += len(ch)
    parts.append(ch[ch["date"] >= "2026-12-04"])
df = pd.concat(parts, ignore_index=True)
p(f"DATA total_rows={total} window_rows={len(df)} "
  f"window_days={sorted(df['date'].unique())} src={SRC.name}")
dup = int(df.duplicated(["date", "symbol"]).sum())
p(f"DUP window_date_symbol_dup={dup}")

daily = {}
for d in [ANCHOR] + TRADING:
    g = df[df["date"] == d]
    nn = int(g["isST"].notna().sum())
    daily[d] = (len(g), nn)
    p(f"DAILY date={d} rows={len(g)} isST_nonnull={nn} "
      f"isST_rate={nn/len(g) if len(g) else 0:.4f} "
      f"isST1={int((g['isST'] == 1).sum())} "
      f"amount_nonnull={int(g['amount'].notna().sum())} "
      f"turnover_nonnull={int(g['turnover'].notna().sum())} "
      f"sources={sorted(g['source'].dropna().unique())}")
for d in WINDOW:
    ds = d.isoformat()
    if ds not in TRADING:
        p(f"DAILY date={ds} weekday={d.strftime('%a')} rows=0 "
          f"note={'weekend' if d.weekday() >= 5 else 'no_rows_yet_preopen_unverified'}")

# --- gap 原始文件与补数目录 ---
for gpath in GAPS:
    g = pd.read_csv(gpath, dtype={"symbol": str})
    p(f"GAP file={gpath.name} rows={len(g)} cols={list(g.columns)} "
      f"dates={sorted(g['date'].unique())} has_isST_col={'isST' in g.columns}")
p(f"SUPPLEMENT dir={SUPP} exists={SUPP.exists()} "
  f"files={sorted(x.name for x in SUPP.glob('*')) if SUPP.exists() else []}")

# --- npz 本地缓存末日 (2816 同源: bs isST / cache days) ---
for name, path in [("bs_aligned_v2", BS), ("cache_full5_v2", CACHE)]:
    if not path.exists():
        p(f"NPZ {name} exists=False"); continue
    z = np.load(path, allow_pickle=True)
    info = {k: list(z[k].shape) for k in z.files}
    extra = ""
    if "days" in z.files:
        days = [str(x)[:10] for x in z["days"]]
        extra = f" days={days[0]}..{days[-1]} T={len(days)}"
    if "isST" in z.files:
        a = z["isST"]
        extra += (f" isST_shape={list(a.shape)} "
                  f"isST_lastrow_finite={int(np.isfinite(a[-1]).sum())} "
                  f"isST_lastrow_true={int(np.nansum(a[-1] > 0.5))}")
    p(f"NPZ {name} exists=True keys_shapes={info}{extra}")

# --- 工具库可用性 (原源 baostock / parquet 读取) ---
for m in ["baostock", "akshare", "pyarrow", "fastparquet"]:
    p(f"LIB {m} installed={bool(importlib.util.find_spec(m))}")

# --- 12-08 锚点口径 + 确定性抽查样本 ---
anc = df[df["date"] == ANCHOR].sort_values("symbol")
vals = sorted(anc["isST"].dropna().unique().tolist())
p(f"ANCHOR date={ANCHOR} rows={len(anc)} isST_values={vals} "
  f"isST0={int((anc['isST'] == 0).sum())} isST1={int((anc['isST'] == 1).sum())}")
sample_st = anc[anc["isST"] == 1]["symbol"].head(5).tolist()
sample_ok = anc[anc["isST"] == 0]["symbol"].head(5).tolist()
p(f"SAMPLE anchor_isST1_first5={sample_st} anchor_isST0_first5={sample_ok}")
win_vals = sorted(df[df["date"].isin(TRADING)]["isST"].dropna().unique().tolist())
p(f"WINDOW_ISST_VALUES values={win_vals} "
  f"nonnull_total={int(df[df['date'].isin(TRADING)]['isST'].notna().sum())}")

# --- 公开源小探针: 新浪 hq 名称快照 (1次请求, 10只) ---
probe = sample_st + sample_ok
url = "https://hq.sinajs.cn/list=" + ",".join(probe)
req = urllib.request.Request(url, headers={
    "Referer": "https://finance.sina.com.cn",
    "User-Agent": "Mozilla/5.0"})
status, body = None, ""
try:
    with urllib.request.urlopen(req, timeout=10) as r:
        status = r.status
        body = r.read().decode("gbk", errors="replace")
except urllib.error.HTTPError as e:
    status = e.code
    p(f"PROBE source=sina_hq_name_snapshot status={status} "
      f"stop={'403_429_stop_no_bypass' if status in (403, 429) else 'http_error'}")
except Exception as e:  # 网络不可达等, 如实记录不重试
    p(f"PROBE source=sina_hq_name_snapshot status=ERR err={type(e).__name__}:{e}")
if status == 200:
    got = dict(re.findall(r'hq_str_(\w+)="([^"]*)"', body))
    match = mismatch = parsed = 0
    for s in probe:
        raw = got.get(s, "")
        name = raw.split(",")[0] if raw else ""
        if not name:
            p(f"PROBE_ROW {s} parsed=False"); continue
        parsed += 1
        name_st = int("ST" in name.upper())
        anchor_st = int(s in sample_st)
        ok = name_st == anchor_st
        match += ok; mismatch += (not ok)
        p(f"PROBE_ROW {s} name={name} name_has_ST={name_st} "
          f"anchor_isST={anchor_st} match={int(ok)}")
    p(f"PROBE source=sina_hq_name_snapshot status=200 requested={len(probe)} "
      f"parsed={parsed} match_anchor={match} mismatch={mismatch} "
      f"scope=snapshot_on_probe_day_only_not_PIT_2026-12-09..14")

# --- 验收判定 ---
filled = all(daily[d][1] == daily[d][0] and daily[d][0] > 0 for d in TRADING)
for d in TRADING:
    rows, nn = daily[d]
    p(f"ACCEPT date={d} isST_nonnull={nn}/{rows} "
      f"pass={int(rows > 0 and nn == rows)}")
p(f"VERDICT isST_filled={int(filled)} rerun_4021_first_row={int(filled)} "
  f"fail_closed_maintained={int(not filled)} formal_candidates=0 "
  f"nav=1.000000 paper_legs=0/30 formal_pass=0")
p("NOTE 未补齐不造数: 名称快照/沿用12-08值均非PIT历史isST, 不回填; "
  "4021首行维持isST缺失fail-closed(正式0/影子2不进槽); 不下单")
p(f"SUMMARY window=2026-12-09..15 trading_days_checked={len(TRADING)} "
  f"isST_nonnull_window={sum(daily[d][1] for d in TRADING)}/"
  f"{sum(daily[d][0] for d in TRADING)} anchor={ANCHOR} "
  f"anchor_isST1={int((anc['isST'] == 1).sum())} filled={int(filled)} "
  f"formal_pass=0")
p("formal_pass=0")
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"WROTE {OUT}")
