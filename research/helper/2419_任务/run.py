#!/usr/bin/env python3
"""2419 纸面日更源最小接通方案核查: 2415五缺口逐项找本地已有爬虫/脚本可产字段.
只核查本地文件/脚本/已落盘数据, 不联网(无单探针), 不改规则/不扫阈值/回测=0.
缺口(2409/2415): 1 amount/isST日更 2 官方preclose 3 盘口/竞价快照 4 费用费率 5 复权因子.
"""
import json, os, re, sys, glob
# 本机 pip --user 包(baostock/eltdx/pyarrow)在 ~/.local, root 身份默认不启用 user site
sys.path.insert(0, os.path.expanduser("~/.local/lib/python3.12/site-packages"))
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.expanduser("~/workspace")
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)
res = {"task": "2419 paper daily-source minimal wiring audit", "param_search": 0, "network": 0}

def stat(p):
    p = os.path.expanduser(p)
    if not os.path.exists(p):
        log(f"FILE {p} MISSING"); return None
    import datetime
    mt = datetime.datetime.fromtimestamp(os.path.getmtime(p)).strftime("%Y-%m-%d %H:%M")
    log(f"FILE {p} bytes={os.path.getsize(p)} mtime={mt}")
    return p

def grep(p, pats):
    p = os.path.expanduser(p)
    if not os.path.exists(p):
        log(f"GREP {p} MISSING"); return {}
    txt = open(p, errors="ignore").read(); out = {}
    for pat in pats:
        hits = [ln.strip()[:160] for ln in txt.splitlines() if re.search(pat, ln)]
        out[pat] = len(hits)
        log(f"GREP {os.path.basename(p)} /{pat}/ hits={len(hits)}" + (f" e.g. {hits[0]}" if hits else ""))
    return out

# ---------- 0. 本地包可用性(不联网) ----------
for pkg in ("baostock", "eltdx", "pyarrow", "akshare", "tushare"):
    dist = glob.glob(os.path.expanduser(f"~/.local/lib/python3.12/site-packages/{pkg}-*.dist-info"))
    log(f"PKG {pkg} dist_info={[os.path.basename(d) for d in dist] if dist else 'NONE'}")
    res.setdefault("pkg", {})[pkg] = [os.path.basename(d) for d in dist]

# ---------- 1+2+5. baostock fetch_bs.py: amount/isST/preclose/turn 一源齐 ----------
log("== GAP1/2/5 baostock ==")
stat(f"{W}/ashare-data/fetch_bs.py")
grep(f"{W}/ashare-data/fetch_bs.py",
     [r'FIELDS =', r'adjustflag', r'START =', r'query_history_k_data_plus', r'preclose.*自算|自算后复权'])
log("NOTE fetch_bs.py 是全历史分片脚本(START默认2018-01-01, 逐股query, shard_*.parquet+merge), "
    "无增量日更入口; 最小接通=设START为缺口首日跑分片或写增量包装(未写, 本项只核查)")
stat(f"{W}/18w-work/03_align_bs.py")
grep(f"{W}/18w-work/03_align_bs.py", [r"columns=\[.*\]"])
log("NOTE 03_align_bs.py 只取 date/code/close/amount/isST 对齐面板, preclose/turn 被丢弃 -> 面板无官方preclose的直接原因")

# daily_bs.parquet 已落盘实测(2415未查此原始文件, 只查了对齐后面板/csv)
p = stat(f"{W}/18w-work/data/daily_bs.parquet")
try:
    import pandas as pd, pyarrow.parquet as pq
    f = pq.ParquetFile(p)
    log(f"DAILY_BS cols={f.schema_arrow.names} rows={f.metadata.num_rows}")
    df = pd.read_parquet(p, columns=["date", "code", "close", "preclose", "amount", "isST", "turn"]).reset_index(drop=True)
    df["date"] = df.date.astype(str)
    log(f"DAILY_BS range={df.date.min()}..{df.date.max()} rows={len(df)} codes={df.code.nunique()}")
    g = df[df.date >= "2026-12-01"].groupby("date").agg(
        rows=("date", "size"), preclose=("preclose", "count"), amount=("amount", "count"),
        isST=("isST", "count"), ST=("isST", "sum"), turn=("turn", "count"))
    for dt, r in g.iterrows():
        log(f"DAILY_BS {dt} rows={int(r.rows)} preclose_nonnull={int(r.preclose)} amount_nonnull={int(r.amount)} "
            f"isST_nonnull={int(r.isST)} ST={int(r.ST)} turn_nonnull={int(r.turn)}")
    res["daily_bs"] = {"max_date": df.date.max(), "rows": int(len(df)), "codes": int(df.code.nunique()),
                       "dec": {dt: {k: int(v) for k, v in r.items()} for dt, r in g.iterrows()}}
    df = df.sort_values(["code", "date"]); df["pc"] = df.groupby("code").close.shift(1)
    s = df[(df.date >= "2026-01-01") & df.pc.notna() & df.preclose.notna()]
    d = (s.preclose - s.pc).abs()
    log(f"PREClose_OFFICIAL_EVIDENCE 2026 n={len(s)} preclose_ne_priorclose_gt0.005={int((d>0.005).sum())} "
        f"max_abs_diff={float(d.max()):.4f} (官方preclose在除权日!=昨收, 非推导值)")
    res["preclose_2026"] = {"n": int(len(s)), "ne": int((d > 0.005).sum()), "max_abs_diff": round(float(d.max()), 4)}
    log("ADJ_FACTOR_DERIVABLE preclose链可自算后复权因子(fetch_bs.py docstring明示); 本地无现成因子文件, "
        "因子=逐股cumprod(昨收/preclose)类推导未在本项实算验证 -> 接通验收须抽除权股对账, 未核实前不算已产")
except Exception as e:
    log(f"DAILY_BS READ_FAIL {type(e).__name__}: {e} (pyarrow在~/.local, 须PYTHONPATH或脚本内insert)")

# 新浪日更(已接通但字段不全) + 东财push2(amount有/isST/preclose无, 且沙箱502)
log("== GAP1 备选源 ==")
stat(f"{W}/data-3y/collect_3y.py"); stat(f"{W}/data-3y/gap_sina.csv")
grep(f"{W}/data-3y/collect_3y.py", [r"getKLineData", r'w\.writerow\(\["date"'])
log("NOTE 新浪getKLineData字段=open/high/low/close/volume, 无amount/isST/preclose/turnover(2415实测12-09~11非空=0); "
    "16:30日更cron第7条已接此源, 只能补OHLCV")
grep(f"{W}/ashare-data/research/crawl_draft/fflow.py", [r'^F =', r'f6="amount"', r'push2'])
grep(f"{W}/ashare-data/research/crawl_draft/board.py", [r'f6="amount"'])
log("NOTE 东财push2 clist有f6=amount但字段表无isST/preclose; 且crawler-lane-A.md记录push2沙箱502/push2his断连, 本地run/fflow/data为空 -> 不作最小接通主源")

# ---------- 3. 盘口/竞价 ----------
log("== GAP3 auction/盘口 ==")
stat(f"{W}/ashare-data/crawl/auction.py")
grep(f"{W}/ashare-data/crawl/auction.py", [r"opening_match_history", r"auctions\.series", r"auc_price|matched_volume|unmatched"])
bid = 0
for fn in glob.glob(f"{W}/ashare-data/crawl/*.py") + glob.glob(f"{W}/ashare-data/research/crawl_draft/*.py"):
    t = open(fn, errors="ignore").read()
    bid += len(re.findall(r"bid|ask|五档|盘口", t))
log(f"GREP crawl+crawl_draft bid/ask/五档/盘口 total_hits={bid} (无五档盘口脚本; 只有竞价撮合/过程快照)")
ad = f"{W}/.crawl-tmp/run/auction/data"
log(f"AUCTION_DATA_DIR {ad} files={os.listdir(ad) if os.path.isdir(ad) else 'MISSING'}")
alog = f"{W}/.crawl-tmp/run/auction.log"
if os.path.exists(alog):
    t = open(alog, errors="ignore").read()
    log(f"AUCTION_LOG bytes={len(t)} connection_reset={'Connection reset' in t} tdx7709={'7709' in t}")
log("NOTE auction.py可产09:25撮合价/量/笔数+竞价过程虚拟匹配/未匹配量(eltdx 3.3.8已装), "
    "但TDX 7709沙箱内connection reset(crawler-lane-A.md+auction.log), 本地零产出; 沙箱外/Actions是否通=未核实")

# ---------- 4. 费用费率 ----------
log("== GAP4 fees ==")
fee_hits = {}
for fn in [f"{W}/helper2409/report.md", f"{W}/helper2407/report.md"]:
    if os.path.exists(fn):
        t = open(fn, errors="ignore").read()
        fee_hits[os.path.basename(os.path.dirname(fn))] = len(re.findall(r"佣金|印花税|过户费", t))
log(f"FEE_MENTIONS {fee_hits} (只有2409待填表+2407最低佣金未建模, 无本地费率表/脚本可产; 费率须用户券商口径填表, 爬虫产不出)")
res["fee_mentions"] = fee_hits

log("VERDICT_MINIMAL_WIRING 主源=baostock(fetch_bs.py字段一源齐amount/isST/preclose/turn, 包已装, daily_bs已落盘到2026-12-09); "
    "缺增量日更包装+对齐脚本保留preclose/turn; 竞价源脚本在但沙箱TDX阻断零产出; 费用无源须填表; 复权因子可由preclose链推导待对账验证")
log("TRIALS audit_only=1 param_search=0 threshold_scan=0 backtest=0 network=0 paper_only=1")
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
json.dump(res, open(f"{HERE}/results.json", "w"), ensure_ascii=False, indent=1)
