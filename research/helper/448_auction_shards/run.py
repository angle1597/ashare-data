#!/usr/bin/env python3
"""448 竞价回填缺片路径核查（只读，不 dispatch、不推送、不下单）。

核查: Release auction 缺/残分片明细、backfill 工作流参数与命名碰撞、
auction.py/common.py 的 market=all 分片与 upsert 去重语义、33 笔清单与月份、
由此推导的回填顺序与验收基线数字。403/429 即停；拿不到标「未核实」。
用法: python3 run.py
"""
import collections
import csv
import datetime as dt
import json
import math
import pathlib
import re
import subprocess
import sys

HOME = pathlib.Path.home()
PAT = HOME / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
SIGNALS = HOME / "workspace/goals/goal-4/hidden_files/helper-119/119_w4_slip/results/signals_event.csv"
MONTHS = [f"{y}{m:02d}" for y in range(2021, 2027) for m in range(1, 13)]  # 202101..202612 = 72


def pat(*args):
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


def ranges(months):
    """连续月份压缩成 a..b 段列表。"""
    if not months:
        return []
    out, s, prev = [], months[0], months[0]
    def nxt(m):
        y, mo = int(m[:4]), int(m[4:])
        return f"{y + mo // 12}{mo % 12 + 1:02d}"
    for m in months[1:]:
        if m == nxt(prev):
            prev = m
        else:
            out.append(s if s == prev else f"{s}..{prev}")
            s = prev = m
    out.append(s if s == prev else f"{s}..{prev}")
    return out


def main():
    print("== 448 auction shards backfill path audit ==")

    # 1) Release auction 分片明细
    missing_shards, auc_missing_total, ser_missing_total = [], 0, 0
    st, d, err = pat("get-release", "angle1597", "ashare-data", "auction")
    if d and st == 200:
        assets = d["payload"].get("assets", [])
        shards = collections.defaultdict(lambda: {"auc": [], "aucseries": []})
        daily = []
        for a in assets:
            mm = re.match(r"bf_s(\d+)_(aucseries|auc)_(\d{6})\.parquet", a["name"])
            if mm:
                shards[int(mm.group(1))][mm.group(2)].append(mm.group(3))
            else:
                daily.append(a["name"])
        print(f"release auction status=200 assets={len(assets)} daily_assets={sorted(daily)} "
              f"latest_updated={max(a['updated_at'] for a in assets) if assets else '未核实'}")
        for i in range(20):
            auc = sorted(shards[i]["auc"]); ser = sorted(shards[i]["aucseries"])
            auc_miss = [m for m in MONTHS if m not in set(auc)]
            # series 完整片为 18 个月（202507..202612，2025-07-22 起）
            ser_expect = [m for m in MONTHS if m >= "202507"]
            ser_miss = [m for m in ser_expect if m not in set(ser)]
            auc_missing_total += len(auc_miss); ser_missing_total += len(ser_miss)
            if auc_miss or ser_miss:
                missing_shards.append(i)
            print(f"shard {i}: auc={len(auc)}/72 auc_missing={len(auc_miss)} {ranges(auc_miss)} "
                  f"series={len(ser)}/{len(ser_expect)} series_missing={len(ser_miss)} {ranges(ser_miss)}")
        print(f"shards_complete={[i for i in range(20) if i not in missing_shards]} "
              f"shards_partial_or_missing={missing_shards}")
        print(f"missing_assets auc={auc_missing_total} series={ser_missing_total} "
              f"total={auc_missing_total + ser_missing_total} "
              f"assets_now={len(assets)} assets_after_sz_complete={len(assets) + auc_missing_total + ser_missing_total} "
              f"(=20*72+20*18+{len(daily)} daily)")
    else:
        print(f"get-release auction status={st} err={err} -> 未核实")

    # 2) Actions 最近运行（list-runs 只回最近 5 条）
    st, d, err = pat("list-runs", "angle1597", "ashare-data")
    if d and st == 200:
        runs = d["payload"]["workflow_runs"]
        print(f"list-runs status=200 total_count={d['payload']['total_count']} returned={len(runs)}")
        for r in runs:
            print(f"run {r['created_at']} {r['name']} #{r['run_number']} {r['event']} "
                  f"{r['status']}/{r['conclusion']} id={r['id']} head={r['head_sha'][:8]}")
        auc_runs = [r for r in runs if "auction" in r["name"]]
        print(f"auction_runs_in_latest5={len(auc_runs)}")
    else:
        print(f"list-runs status={st} err={err} -> Actions 状态未核实")

    # 3) backfill 工作流参数与命名
    wf, wf_sha = get_remote(".github/workflows/backfill-auction-tdx.yml")
    t = wf or ""
    inputs = dict(re.findall(r'(\w+): \{description: "[^"]*", default: "([^"]*)"\}', t))
    print(f"backfill_workflow sha={wf_sha} inputs_defaults={inputs}")
    print(f"max_parallel={re.findall(r'max-parallel: (\d+)', t)} timeout_minutes={re.findall(r'timeout-minutes: (\d+)', t)} "
          f"fail_fast_false={'fail-fast: false' in t} out_prefix_fixed_bf_s={'OUT_PREFIX: \"bf_s' in t} "
          f"out_prefix_input={'out_prefix' in inputs} ncli={re.findall(r'NCLI: \"(\d+)\"', t)}")
    mp = int(re.findall(r'max-parallel: (\d+)', t)[0]) if re.findall(r'max-parallel: (\d+)', t) else None
    if mp and missing_shards:
        print(f"waves_missing_shards=ceil({len(missing_shards)}/{mp})={math.ceil(len(missing_shards) / mp)} "
              f"waves_33_all20=ceil(20/{mp})={math.ceil(20 / mp)}")

    # 4) auction.py / common.py 语义
    auc, auc_sha = get_remote("crawl/auction.py")
    common, common_sha = get_remote("crawl/common.py")
    a, c = auc or "", common or ""
    print(f"auction.py sha={auc_sha} common.py sha={common_sha}")
    print(f"market_all_is_both={'(\"sh\", \"sz\")' in a} market_sz_only={'\"sz\": (\"sz\",)' in a} "
          f"codes_sorted_set_bare_code={'sorted(set(out))' in a} shard_slice={'codes[i::n]' in a} "
          f"codes_from_current_tdx_list={'c.codes.stocks(mk)' in a} "
          f"code_list_input={bool(re.search(r'CODES_LIST|CODE_LIST', a))} limit_only={'LIMIT' in a}")
    print(f"fields auc_price={'auc_price' in a} auc_vol_lots={'auc_vol_lots' in a} auc_orders={'auc_orders' in a} "
          f"auc_amt_est={'auc_amt_est' in a} err_rows_kept={'err=str(e)' in a} "
          f"series_gate_2025_07_22={'2025, 7, 22' in a} minute_vwap_fields={'vwap' in a.lower()}")
    print(f"upsert_keys_auc={'[\"date\", \"code\"]' in a} upsert_keys_series={'[\"date\", \"code\", \"time\"]' in a} "
          f"upsert_fetch_merge={'fetch_asset(tag, name)' in c and 'pd.concat([old, df]' in c} "
          f"dedup_keep_last={'drop_duplicates(keys, keep=\"last\")' in c} "
          f"publish_clobber={'\"--clobber\"' in c} upload_retry3={'for k in range(3)' in c} "
          f"fetch_fail_silent_none={'return p if os.path.exists(p) else None' in c}")

    # 5) 33 笔清单
    if SIGNALS.exists():
        rows = list(csv.DictReader(open(SIGNALS)))
        unc = sorted([r for r in rows if r["covered"] == "0"], key=lambda r: (r["entry_date"], r["sym"]))
        print(f"signals_total={len(rows)} covered={len(rows) - len(unc)} uncovered={len(unc)} "
              f"coverage={(len(rows) - len(unc)) / len(rows):.4f}")
        print(f"uncovered_by_market={dict(collections.Counter(r['sym'][:2] for r in unc))} "
              f"by_segment={dict(sorted(collections.Counter(r['sym'][2:5] for r in unc).items()))} "
              f"by_month={dict(sorted(collections.Counter(r['entry_date'][:7].replace('-', '') for r in unc).items()))}")
        print(f"uncovered_entry_range={unc[0]['entry_date']}..{unc[-1]['entry_date']} "
              f"weekdays_in_range={sum(1 for i in range((dt.date(2026,11,26)-dt.date(2026,8,10)).days+1) if (dt.date(2026,8,10)+dt.timedelta(i)).weekday()<5)}"
              f"（实际交易日未核实）")
        for r in unc:
            print(f"uncovered {r['sym']} entry={r['entry_date']}")
    else:
        print("signals_event.csv 不存在 -> 33笔清单未核实")

    print("plan_inputs: 缺片先 sz 补齐（残片 shard2 可 START=2021-10-01），再 market=all 短窗补 33 笔；"
          "两轮同写 bf_s<i>_ 文件，必须串行不可并发；market=all 分片划分与 sz 不同但同名 upsert 合并（并集语义）；"
          "竞价量替代不了分钟 VWAP（minute_vwap_fields=False）")


if __name__ == "__main__":
    main()
