#!/usr/bin/env python3
"""453 竞价 shard2 试点 dispatch 前检查（只读，不 dispatch、不推送、不下单）。

核查: backfill-auction-tdx.yml inputs/OUT_PREFIX/并发约束、crawl-auction 定时窗、
Release auction shard2 基线与试点后资产增量、list-runs 有无在跑、
auction.py/common.py 的 env/upsert 语义。403/429 即停；拿不到标「未核实」。
用法: python3 run.py
"""
import collections
import json
import pathlib
import re
import subprocess
import sys

HOME = pathlib.Path.home()
PAT = HOME / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
MONTHS = [f"{y}{m:02d}" for y in range(2021, 2027) for m in range(1, 13)]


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


def main():
    print("== 453 auction shard2 pilot dispatch pre-check (read-only, no dispatch) ==")

    # 1) Release 基线: shard2 明细 + 试点增量推算
    assets_now = None
    st, d, err = pat("get-release", "angle1597", "ashare-data", "auction")
    if d and st == 200:
        assets = d["payload"].get("assets", [])
        assets_now = len(assets)
        s2 = sorted([a for a in assets if a["name"].startswith("bf_s2_")], key=lambda a: a["name"])
        auc = sorted(re.search(r"_(\d{6})\.parquet", a["name"]).group(1) for a in s2 if "_auc_" in a["name"])
        ser = sorted(re.search(r"_(\d{6})\.parquet", a["name"]).group(1) for a in s2 if "_aucseries_" in a["name"])
        auc_miss = [m for m in MONTHS if m not in set(auc)]
        ser_expect = [m for m in MONTHS if m >= "202507"]
        ser_miss = [m for m in ser_expect if m not in set(ser)]
        daily = sorted(a["name"] for a in assets if not a["name"].startswith("bf_s"))
        print(f"release auction status=200 assets={assets_now} daily_assets={daily} "
              f"latest_updated={max(a['updated_at'] for a in assets) if assets else '未核实'}")
        print(f"shard2 auc={len(auc)}/72 months={auc[0] if auc else '-'}..{auc[-1] if auc else '-'} "
              f"auc_missing={len(auc_miss)} {auc_miss[0] if auc_miss else '-'}..{auc_miss[-1] if auc_miss else '-'} "
              f"series={len(ser)}/{len(ser_expect)} series_missing={len(ser_miss)}")
        for a in s2:
            print(f"shard2_asset {a['name']} size={a.get('size')} updated_at={a.get('updated_at')}")
        print(f"pilot_expected_new_assets auc={len(auc_miss)} series={len(ser_miss)} "
              f"total={len(auc_miss) + len(ser_miss)} assets_after_pilot={assets_now + len(auc_miss) + len(ser_miss)}"
              f"（前提: start=2021-10-01 恰补缺月且无其它并发写入；行级完整性未核实）")
        shards_missing = []
        by = collections.defaultdict(lambda: {"auc": set(), "aucseries": set()})
        for a in assets:
            mm = re.match(r"bf_s(\d+)_(aucseries|auc)_(\d{6})\.parquet", a["name"])
            if mm:
                by[int(mm.group(1))][mm.group(2)].add(mm.group(3))
        for i in range(20):
            if len(by[i]["auc"]) < 72 or len(by[i]["aucseries"]) < 18:
                shards_missing.append(i)
        print(f"shards_partial_or_missing={shards_missing}")
    else:
        print(f"get-release auction status={st} err={err} -> 基线未核实")

    # 2) Actions: 有无在跑（list-runs 只回最近 5 条, 更早未核实）
    st, d, err = pat("list-runs", "angle1597", "ashare-data")
    if d and st == 200:
        runs = d["payload"]["workflow_runs"]
        print(f"list-runs status=200 total_count={d['payload']['total_count']} returned={len(runs)}")
        for r in runs:
            print(f"run {r['created_at']} {r['name']} #{r['run_number']} {r['event']} "
                  f"{r['status']}/{r['conclusion']} id={r['id']} head={r['head_sha'][:8]}")
        active = [r for r in runs if r["status"] in ("in_progress", "queued", "waiting", "pending")]
        print(f"active_in_latest5={len(active)}（最近5条外有无在跑未核实, dispatch 前须再查）")
    else:
        print(f"list-runs status={st} err={err} -> Actions 状态未核实")

    # 3) backfill workflow: inputs / matrix / OUT_PREFIX / concurrency
    wf, wf_sha = get_remote(".github/workflows/backfill-auction-tdx.yml")
    t = wf or ""
    inputs = dict(re.findall(r'(\w+): \{description: "[^"]*", default: "([^"]*)"\}', t))
    print(f"backfill_workflow sha={wf_sha} inputs_defaults={inputs}")
    print(f"workflow_dispatch={'workflow_dispatch' in t} crons={re.findall(chr(39) + r'([0-9* /,-]+)' + chr(39), t) if 'cron' in t else []} "
          f"max_parallel={re.findall(r'max-parallel: (\d+)', t)} timeout_minutes={re.findall(r'timeout-minutes: (\d+)', t)} "
          f"fail_fast_false={'fail-fast: false' in t} ncli={re.findall(r'NCLI: \"(\d+)\"', t)}")
    print(f"concurrency_group={'concurrency:' in t}（False=工作流层无串行锁, 须人工串行） "
          f"out_prefix_fixed_bf_s={'OUT_PREFIX: \"bf_s' in t} out_prefix_input={'out_prefix' in inputs} "
          f"matrix_fromjson_shards={'fromJSON' in t and 'inputs.shards' in t}")
    print(f"wf_env_map START={'START:' in t} END={'END:' in t} SERIES={'SERIES:' in t} "
          f"MARKET={'MARKET:' in t} LIMIT={'LIMIT:' in t} CODES_SHARD={'CODES_SHARD' in t} "
          f"OUT_PREFIX={'OUT_PREFIX:' in t}")
    for line in t.splitlines():
        s = line.strip()
        if re.match(r"(OUT_PREFIX|START|END|MARKET|SERIES|LIMIT|CODES_SHARD|NCLI):", s) or "matrix:" in s or "shard:" in s:
            print(f"wf_line {s[:260]}")
    st, d, err = pat("get-repo", "angle1597", "ashare-data")
    if d and st == 200:
        print(f"repo default_branch={d['payload'].get('default_branch')} pushed_at={d['payload'].get('pushed_at')}")
    else:
        print(f"get-repo status={st} err={err} -> 默认分支未核实")

    # 4) crawl-auction 定时窗（串行避让参考, 不同前缀）
    cw, cw_sha = get_remote(".github/workflows/crawl-auction.yml")
    cwt = cw or ""
    print(f"crawl_auction_workflow sha={cw_sha} crons={re.findall(r'cron: .([0-9* /,-]+).', cwt)} "
          f"concurrency_group={'concurrency:' in cwt}")

    # 5) auction.py / common.py env 与 upsert 语义
    auc_py, auc_sha = get_remote("crawl/auction.py")
    common, common_sha = get_remote("crawl/common.py")
    a, c = auc_py or "", common or ""
    print(f"auction.py sha={auc_sha} common.py sha={common_sha}")
    print(f"env_start={'START' in a} env_end={'END' in a} env_market={'MARKET' in a} env_series={'SERIES' in a} "
          f"env_limit={'LIMIT' in a} env_shard={'CODES_SHARD' in a} env_out_prefix={'OUT_PREFIX' in a} "
          f"code_list_input={bool(re.search(r'CODES_LIST|CODE_LIST', a))}")
    print(f"market_sz_only={'\"sz\": (\"sz\",)' in a} shard_slice={'codes[i::n]' in a} "
          f"codes_from_current_tdx_list={'c.codes.stocks(mk)' in a} series_gate_2025_07_22={'2025, 7, 22' in a} "
          f"err_rows_kept={'err=str(e)' in a} minute_vwap_fields={'vwap' in a.lower()}")
    print(f"upsert_keys_auc={'[\"date\", \"code\"]' in a} upsert_keys_series={'[\"date\", \"code\", \"time\"]' in a} "
          f"upsert_fetch_merge={'fetch_asset(tag, name)' in c and 'pd.concat([old, df]' in c} "
          f"dedup_keep_last={'drop_duplicates(keys, keep=\"last\")' in c} "
          f"publish_clobber={'\"--clobber\"' in c} upload_retry3={'for k in range(3)' in c} "
          f"fetch_fail_silent_none={'return p if os.path.exists(p) else None' in c}")

    print("pilot_inputs_proposed: workflow=backfill-auction-tdx.yml ref=<repo default_branch见上> "
          "inputs={\"shards\":\"[2]\",\"market\":\"sz\",\"start\":\"2021-10-01\",\"end\":\"\",\"series\":\"1\",\"limit\":\"\"} "
          "（未经确认不dispatch; limit必须为空, 勿用limit试点污染正式文件）")
    print("serial_rule: 同写 bf_s<i>_ 文件的两轮 dispatch 必须串行; 试点单片无 matrix 并发; "
          "避开 crawl-auction 定时窗(不同前缀但同 Release/TDX 负载, 避让为保守建议未核实为硬约束)")


if __name__ == "__main__":
    main()
