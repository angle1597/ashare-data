#!/usr/bin/env python3
"""5640: 632新鲜事件源接通核查. 本地中标/增持公告最新日期 + 仓库pushed_at小查(只读).
632口径(预注册冻结): 前置 category=contract 标题含中标 排除终止/取消/候选人/预中标/拟中标;
触发 category=increase stage=plan 排除终止/取消. 不跑回测/五线/分半, formal_pass=0."""
import csv, glob, importlib.util, json, os, subprocess, sys
from collections import Counter
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
WS = os.path.expanduser("~/workspace")
ANN = f"{WS}/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified"
RAW = f"{WS}/.crawl-tmp/run/ann/data/ann_202612.parquet"
CLS = f"{WS}/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classify.py"
BID_EXCL = ("终止", "取消", "候选人", "预中标", "拟中标")
INC_EXCL = ("终止", "取消")

# 1) 632实际信号源: classified csv (signal_date)
files = sorted(glob.glob(f"{ANN}/ann_classified_20??.csv"))
print(f"classified_files={[os.path.basename(f) for f in files]}")
n = 0; dmin = dmax = None; after1201 = 0
bid = []; inc = []; monthly26 = Counter()
for f in files:
    with open(f, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            n += 1; d = (r.get("signal_date") or "")[:10]
            if d:
                dmin = d if dmin is None or d < dmin else dmin
                dmax = d if dmax is None or d > dmax else dmax
                if d > "2026-12-01": after1201 += 1
                if d.startswith("2026-"): monthly26[d[:7]] += 1
            t = r.get("title") or ""
            if r.get("category") == "contract" and "中标" in t and not any(x in t for x in BID_EXCL):
                bid.append(d)
            if r.get("category") == "increase" and r.get("stage") == "plan" and not any(x in t for x in INC_EXCL):
                inc.append(d)
print(f"classified_rows={n} signal_date {dmin}..{dmax} rows_after_2026-12-01={after1201}")
print("classified_2026_monthly=" + ",".join(f"{k}:{monthly26[k]}" for k in sorted(monthly26)))
print(f"bid_contract_zhongbiao n={len(bid)} max_signal_date={max(bid) if bid else None} after_2026-12-01={sum(1 for d in bid if d>'2026-12-01')}")
print(f"increase_plan n={len(inc)} max_signal_date={max(inc) if inc else None} after_2026-12-01={sum(1 for d in inc if d>'2026-12-01')}")

# 2) 12月raw公告 (notice_date, 未入classified/signal_date口径)
import pandas as pd
spec = importlib.util.spec_from_file_location("ann_classify", CLS)
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
df = pd.read_parquet(RAW)
nd = df["notice_date"].astype(str).str[:10]
print(f"dec_raw_file={RAW} size={os.path.getsize(RAW)} rows={len(df)} notice_date {nd.min()}..{nd.max()}")
print("dec_raw_daily=" + ",".join(f"{k}:{v}" for k, v in nd.value_counts().sort_index().items()))
print(f"dec_raw_gap_2026-12-01_to_06_rows={int(((nd>='2026-12-01')&(nd<='2026-12-06')).sum())} status=UNVERIFIED_GAP")
recs = []
for _, r in df.iterrows():
    t = str(r.get("title") or "")
    cat, _, _ = mod.match(t, str(r.get("type_name") or ""))
    if cat is None: continue
    recs.append(dict(code=str(r["code"]).zfill(6), category=cat, stage=mod.stage_of(t),
                     notice_date=str(r.get("notice_date") or "")[:10],
                     art_code=str(r.get("art_code")), title=t))
c = pd.DataFrame(recs).drop_duplicates(["art_code", "code"], keep="first")
rb = c[(c.category == "contract") & c.title.str.contains("中标") &
       ~c.title.str.contains("|".join(BID_EXCL))]
ri = c[(c.category == "increase") & (c.stage == "plan") &
       ~c.title.str.contains("|".join(INC_EXCL))]
print(f"dec_classify_hits_dedup={len(c)} cats=" + ",".join(f"{k}:{v}" for k, v in c.category.value_counts().items()))
print(f"dec_bid_contract_zhongbiao n={len(rb)} notice {rb.notice_date.min() if len(rb) else None}..{rb.notice_date.max() if len(rb) else None}")
print(f"dec_increase_plan n={len(ri)} notice {ri.notice_date.min() if len(ri) else None}..{ri.notice_date.max() if len(ri) else None}")
print("dec_raw_note=notice_date口径,未重算signal_date分桶;12-01..06缺口与12-17当日完整性未核实;点时isST缺失fail-closed")

# 3) 仓库小查: 只 get-repo 元数据
try:
    out = subprocess.run([sys.executable, f"{WS}/custom-connectors/custom.github-pat/bin/gh_pat.py",
                          "get-repo", "angle1597", "ashare-data"],
                         capture_output=True, text=True, timeout=60)
    d = json.loads(out.stdout); p = d.get("payload") or d.get("data") or d
    print(f"repo_status={d.get('status')} full_name={p.get('full_name')} pushed_at={p.get('pushed_at')} "
          f"default_branch={p.get('default_branch')}")
except Exception as e:
    print(f"repo_check_failed={type(e).__name__}: {e}")
print("repo_new_commit_content=未核实(只做get-repo小查,未拉提交/文件内容;pushed_at新不等于含12月公告分类更新)")
print("formal_pass=0 paper_632=HOLD_0/30 no_backtest=1")
