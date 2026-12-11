#!/usr/bin/env python3
"""445 深市竞价量补齐静态核查（只读，不 dispatch、不推送、不下单）。

核查对象:
  1) crawl/auction.py + crawl/common.py 的深市代码段与竞价量字段（远程 PAT 优先，本地对照）；
  2) .github/workflows/crawl-auction.yml / backfill-auction-tdx.yml 存在性与参数；
  3) Actions 最近运行（list-runs 只回最近 5 条）中竞价相关运行状态；
  4) Release `auction` 资产分片完整性（bf_s<i>_auc_YYYYMM.parquet）；
  5) 第119项未覆盖 33 笔（signals_event.csv covered=0）的市场拆分与回填路径匹配。
403/429 即停并记录；拿不到的一律标「未核实」，不编验收状态。
用法: python3 run.py
"""
import collections
import csv
import json
import pathlib
import re
import subprocess
import sys

HOME = pathlib.Path.home()
PAT = HOME / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
LOCAL_REPO = HOME / "workspace/ashare-data"
SIGNALS = HOME / "workspace/goals/goal-4/hidden_files/helper-119/119_w4_slip/results/signals_event.csv"


def pat(*args):
    """调 PAT helper；返回 (status, payload_dict_or_None, raw_head)。403/429 停。"""
    if not PAT.exists():
        return None, None, "PAT helper 不存在（本地环境外）"
    r = subprocess.run([sys.executable, str(PAT), *args], capture_output=True, text=True, timeout=120)
    try:
        d = json.loads(r.stdout)
    except Exception:
        return None, None, (r.stdout + r.stderr)[:200]
    st = d.get("status")
    if st in (403, 429):
        print(f"STOP status={st} args={args}（403/429 停并记录，不重试）")
        raise SystemExit(2)
    return st, d, ""


def get_remote(path):
    st, d, err = pat("get-file", "angle1597", "ashare-data", path)
    if d and st == 200:
        return d.get("content", ""), d.get("sha", "")
    print(f"remote {path}: status={st} err={err} -> 未核实")
    return None, None


def main():
    print("== 445 sz_auction static audit ==")

    # 1) auction.py / common.py
    auc_remote, auc_sha = get_remote("crawl/auction.py")
    common_remote, common_sha = get_remote("crawl/common.py")
    local_auc = LOCAL_REPO / "crawl/auction.py"
    local_txt = local_auc.read_text() if local_auc.exists() else None
    auc = auc_remote if auc_remote is not None else (local_txt or "")
    common = common_remote or ""
    print(f"auction.py remote_status={'200' if auc_remote is not None else '未核实'} remote_sha={auc_sha} "
          f"remote_len={len(auc_remote) if auc_remote is not None else '未核实'} "
          f"local_len={len(local_txt) if local_txt is not None else '未核实'} "
          f"remote_eq_local={auc_remote == local_txt if (auc_remote is not None and local_txt is not None) else '未核实'}")
    print(f"common.py remote_sha={common_sha}")
    m = re.search(r'MAIN\s*=\s*\(([^)]*)\)', common)
    prefixes = re.findall(r'"(\d{3})"', m.group(1)) if m else []
    print(f"MAIN prefixes={prefixes}")
    for seg in ("000", "001", "002", "003", "600", "601", "603", "605"):
        print(f"segment {seg}: {'covered' if seg in prefixes else 'MISSING'}")
    print(f"market_env_sz_sh={'MARKET' in auc} default_both_markets={'(\"sh\", \"sz\")' in auc} "
          f"is_main_filter={'is_main(s.code)' in auc} category_a_share={'a_share' in auc} "
          f"st_filter={'isST' in auc or 'is_st' in auc.lower()}")
    for field in ("auc_price", "auc_vol_lots", "auc_orders", "auc_amt_est",
                  "matched_vol", "unmatched_vol", "unmatched_dir"):
        print(f"field {field}: {'present' if field in auc else 'MISSING'}")
    print(f"opening_match_history={'opening_match_history' in auc} "
          f"series_from_2025_07_22={'2025, 7, 22' in auc} "
          f"start_end_env={'START' in auc and 'END' in auc} shard_env={'CODES_SHARD' in auc} "
          f"series_only_fallback={'series only' in auc} "
          f"minute_vwap_fields={'vwap' in auc.lower()}")

    # 2) workflows
    for wf in (".github/workflows/crawl-auction.yml", ".github/workflows/backfill-auction-tdx.yml"):
        txt, sha = get_remote(wf)
        local = LOCAL_REPO / wf
        ltxt = local.read_text() if local.exists() else None
        t = txt if txt is not None else (ltxt or "")
        crons = re.findall(r'cron:\s*"([^"]+)"', t)
        print(f"workflow {wf}: remote={'200' if txt is not None else '未核实'} sha={sha} "
              f"local_exists={ltxt is not None} remote_eq_local={txt == ltxt if (txt is not None and ltxt is not None) else '未核实'} "
              f"crons={crons} runs_auction_py={'python auction.py' in t} "
              f"market_default_sz={'default: \"sz\"' in t} max_parallel={re.findall(r'max-parallel: (\d+)', t)}")

    # 3) recent runs (list-runs returns latest 5 only)
    st, d, err = pat("list-runs", "angle1597", "ashare-data")
    if d and st == 200:
        runs = d["payload"]["workflow_runs"]
        print(f"list-runs status=200 total_count={d['payload']['total_count']} returned={len(runs)}")
        for r in runs:
            print(f"run {r['created_at']} {r['name']} #{r['run_number']} {r['event']} "
                  f"{r['status']}/{r['conclusion']} id={r['id']} head={r['head_sha'][:8]}")
        auc_runs = [r for r in runs if "auction" in r["name"]]
        print(f"auction_runs_in_latest5={len(auc_runs)}")
        for r in auc_runs:
            st2, dj, _ = pat("run-jobs", "angle1597", "ashare-data", str(r["id"]))
            if dj and st2 == 200:
                for j in dj["payload"]["jobs"]:
                    steps = [(s["name"], s["conclusion"]) for s in j.get("steps", [])]
                    print(f"job {j['name']} {j['status']}/{j['conclusion']} steps={steps}")
            else:
                print(f"run-jobs id={r['id']} status={st2} -> 未核实")
    else:
        print(f"list-runs status={st} err={err} -> Actions 状态未核实")

    # 4) release auction shard completeness
    st, d, err = pat("get-release", "angle1597", "ashare-data", "auction")
    if d and st == 200:
        assets = d["payload"].get("assets", [])
        shards = collections.defaultdict(list)
        daily = []
        for a in assets:
            mm = re.match(r"bf_s(\d+)_(aucseries|auc)_(\d{6})\.parquet", a["name"])
            if mm:
                shards[int(mm.group(1))].append((mm.group(2), mm.group(3)))
            else:
                daily.append(a["name"])
        print(f"release auction status=200 assets={len(assets)} daily_assets={sorted(daily)} "
              f"latest_updated={max(a['updated_at'] for a in assets) if assets else '未核实'}")
        complete, partial = [], []
        for i in range(20):
            auc_months = sorted(mo for k, mo in shards.get(i, []) if k == "auc")
            ser_months = sorted(mo for k, mo in shards.get(i, []) if k == "aucseries")
            print(f"shard {i}: auc_months={len(auc_months)} "
                  f"{auc_months[0] if auc_months else '-'}..{auc_months[-1] if auc_months else '-'} "
                  f"series_months={len(ser_months)}")
            (complete if len(auc_months) == 72 else partial).append(i)
        print(f"shards_complete_72m={complete} shards_partial_or_missing={partial}")
    else:
        print(f"get-release auction status={st} err={err} -> 未核实")

    # 5) 33 uncovered from item 119
    if SIGNALS.exists():
        rows = list(csv.DictReader(open(SIGNALS)))
        unc = [r for r in rows if r["covered"] == "0"]
        print(f"signals_total={len(rows)} covered={len(rows) - len(unc)} uncovered={len(unc)} "
              f"coverage={(len(rows) - len(unc)) / len(rows):.4f}")
        print(f"uncovered_by_market={dict(collections.Counter(r['sym'][:2] for r in unc))} "
              f"by_segment={dict(sorted(collections.Counter(r['sym'][2:5] for r in unc).items()))}")
        print(f"uncovered_entry_range={min(r['entry_date'] for r in unc)}..{max(r['entry_date'] for r in unc)}")
        sz_n = sum(1 for r in unc if r["sym"].startswith("sz"))
        print(f"backfill_default_market_sz_covers={sz_n}/{len(unc)} "
              f"needs_market_all_or_sh_for={len(unc) - sz_n}")
    else:
        print("signals_event.csv 不存在 -> 33笔拆分未核实")

    print("verdict_inputs: auction.py 覆盖深市000/001/002/003段与auc_vol_lots字段=见上；"
          "Actions验收=以最近auction运行conclusion为准；33笔为HF分钟覆盖缺口，"
          "竞价撮合量不能替代1分钟VWAP滑点（minute_vwap_fields=False即无此字段）")


if __name__ == "__main__":
    main()
