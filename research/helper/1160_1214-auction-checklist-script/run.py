#!/usr/bin/env python3
"""1160: 2026-12-14 first real 09:25 auction verification checklist + checker.

Based on 1152 (venv-paper fix: 63/64 recorders exit=0, real_0925=0, proxy only).
Does NOT change any rule, place orders, or write to the repo. Read-only PAT.

Modes:
  dry  (default, before 12-14): validate this checker against existing evidence --
       1152 output.txt (recorder exit codes) + formal cold_auction_2026-12-09.json
       (fields / real_0925 count / proxy gap recomputation). Real auction = unverified.
  live (2026-12-14 after 09:25 snapshot lands): run 64 recorder with venv-paper,
       then check exit code, output files/fields, real_0925 count, real-vs-proxy diff.
       Example:
         python3 run.py --mode live --signal 2026-12-11 \
             --cold-json <cold_2026-12-11.json> \
             --auction-parquet <auc_202612.parquet> --paper-dir <out_dir>
       (--signal is the cold json signal_date; target/entry date is inside the json.
        Omit --auction-parquet only to reproduce proxy mode; verdict then UNVERIFIED.)

Verdict: PASS only if recorder exit=0 AND outputs exist with required fields
AND n_real_0925 == n_rows > 0 AND every row has real-vs-proxy diff computed.
Anything else: FAIL/UNVERIFIED with the failing checklist item named. Never
presents proxy_open as a 09:25 auction price.
"""
import argparse, csv, io, json, os, re, subprocess, sys, tempfile

PAT = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
VENV = os.path.expanduser("~/workspace/venv-paper/bin/python")
P1152_OUT = "research/helper/1152_recorder-venv-rerun/output.txt"
P64_SCRIPT = "research/helper/64_auction_paper/auction_paper.py"
P64_FORMAL = "research/helper/paper/cold_auction_2026-12-09.json"

TOP_FIELDS = ["item", "signal_date", "cold_source", "auction_snapshot",
              "data_gaps", "gap_stats", "rows", "disclaimer"]
STAT_FIELDS = ["n_rows", "n_candidate", "n_position", "n_real_0925",
               "n_proxy_gap", "n_missing_gap", "gap_pct_median", "gap_pct_mean"]
ROW_FIELDS = ["role", "code", "name", "signal_date", "target_date",
              "auction_source", "auction_price_0925", "auction_vol_lots",
              "auction_orders", "auction_unmatched_vol", "proxy_open",
              "preclose", "gap_pct_proxy", "status"]

checks = []  # (name, ok_or_None, detail)  None = unverified/not applicable yet

def check(name, ok, detail):
    checks.append((name, ok, detail))
    mark = "PASS" if ok is True else ("FAIL" if ok is False else "UNVERIFIED")
    print(f"[{mark}] {name}: {detail}")
    return ok

def pat_get(path):
    r = subprocess.run(["python3", PAT, "get-file", "angle1597", "ashare-data", path],
                       capture_output=True, text=True, timeout=120)
    d = json.loads(r.stdout)
    return d.get("status"), d.get("content", "")

def validate_auction_json(doc, label):
    """Shared field/count/proxy-diff validation for dry formal json and live output."""
    missing = [f for f in TOP_FIELDS if f not in doc]
    check(f"{label}.top_fields", not missing,
          f"missing={missing}" if missing else f"all {len(TOP_FIELDS)} present signal_date={doc.get('signal_date')}")
    stats = doc.get("gap_stats", {})
    smiss = [f for f in STAT_FIELDS if f not in stats]
    check(f"{label}.gap_stats_fields", not smiss,
          f"missing={smiss}" if smiss else f"gap_stats={stats}")
    rows = doc.get("rows", [])
    rmiss = sorted({f for r in rows for f in ROW_FIELDS if f not in r})
    check(f"{label}.row_fields", bool(rows) and not rmiss,
          f"rows={len(rows)} missing={rmiss}")
    # real_0925 count: recount from rows, cross-check gap_stats
    n_real = sum(r.get("auction_source") == "real_0925" and r.get("auction_price_0925") for r in rows)
    check(f"{label}.real_0925_count", n_real == stats.get("n_real_0925"),
          f"recount={n_real} gap_stats.n_real_0925={stats.get('n_real_0925')} n_rows={len(rows)}")
    # proxy gap recomputation: gap_pct_proxy == (proxy_open/preclose-1)*100
    bad = []
    for r in rows:
        if r.get("proxy_open") and r.get("preclose") and r.get("gap_pct_proxy") is not None:
            exp = round((r["proxy_open"] / r["preclose"] - 1) * 100, 4)
            if abs(exp - r["gap_pct_proxy"]) > 1e-9:
                bad.append((r["code"], exp, r["gap_pct_proxy"]))
    check(f"{label}.proxy_gap_recompute", not bad,
          f"mismatches={bad}" if bad else "gap_pct_proxy matches (proxy_open/preclose-1)*100 for all rows with proxy")
    # real vs proxy diff per row
    diffs = []
    for r in rows:
        a, p = r.get("auction_price_0925"), r.get("proxy_open")
        if a and p:
            diffs.append((r["code"], round(a - p, 4), round((a / p - 1) * 100, 4)))
        else:
            diffs.append((r["code"], None, None))
    n_diff = sum(d[1] is not None for d in diffs)
    check(f"{label}.real_vs_proxy_diff", True if n_diff == len(rows) and rows else None,
          f"computed={n_diff}/{len(rows)} diffs(code,real-proxy,diff_pct)={diffs}"
          + ("" if n_diff else " -- no real 09:25 price yet, diff unverified"))
    for r in rows:
        print(f"  row {r.get('code')} {r.get('name')} role={r.get('role')} target={r.get('target_date')} "
              f"source={r.get('auction_source')} auction_0925={r.get('auction_price_0925')} "
              f"vol_lots={r.get('auction_vol_lots')} orders={r.get('auction_orders')} "
              f"unmatched={r.get('auction_unmatched_vol')} proxy_open={r.get('proxy_open')} "
              f"preclose={r.get('preclose')} gap_pct_proxy={r.get('gap_pct_proxy')} status={r.get('status')}")
    return n_real, len(rows), n_diff

def mode_dry():
    print("mode=dry (12-14 not yet reached; validating checker on existing 1152/formal evidence)")
    st, out = pat_get(P1152_OUT)
    check("dry.fetch_1152_output", st == 200, f"path={P1152_OUT} status={st} chars={len(out)}")
    exits = dict(re.findall(r"^(\d+_original_venv) exit=(\d+)$", out, re.M))
    check("dry.recorder_exit_codes", exits == {"63_original_venv": "0", "64_original_venv": "0"},
          f"parsed_from_1152_output={exits} (1152: venv-paper rerun, fastparquet fix)")
    m = re.search(r"real_0925=(\d+) proxy_gap=(\d+) missing_gap=(\d+)", out)
    check("dry.1152_real_0925_line", bool(m) and m.group(1) == "0",
          f"1152 stdout real_0925/proxy_gap/missing_gap={m.groups() if m else None} -> real auction unverified pre-12-14")
    st, formal = pat_get(P64_FORMAL)
    check("dry.fetch_formal_64_json", st == 200, f"path={P64_FORMAL} status={st} chars={len(formal)}")
    doc = json.loads(formal)
    n_real, n_rows, n_diff = validate_auction_json(doc, "dry.formal64")
    check("dry.real_auction_present", None,
          f"n_real_0925={n_real}/{n_rows}: expected 0 before 2026-12-14 first snapshot; "
          "live mode must show n_real_0925==n_rows>0 to PASS")
    ok = all(c[1] is not False for c in checks)
    print(f"verdict dry_checker={'PASS' if ok else 'FAIL'} real_0925_auction=unverified_until_2026-12-14 "
          f"no_rule_change=True repo_writes=none")
    return 0 if ok else 1

def mode_live(args):
    print(f"mode=live signal={args.signal} cold_json={args.cold_json} "
          f"auction_parquet={args.auction_parquet} paper_dir={args.paper_dir}")
    print("checklist 12-14: [1]09:25 snapshot parquet landed [2]venv-paper recorder exit=0 "
          "[3]cold_auction_<signal>.json/.csv exist+fields [4]real_0925 count==rows>0 "
          "[5]real-vs-proxy diff per row [6]unmatched stays null if no source (never fabricated)")
    check("live.auction_parquet_supplied", bool(args.auction_parquet) and os.path.exists(os.path.expanduser(args.auction_parquet or "")),
          f"auction_parquet={args.auction_parquet} (omit/ missing => proxy only, verdict UNVERIFIED)")
    check("live.cold_json_exists", os.path.exists(os.path.expanduser(args.cold_json)), args.cold_json)
    check("live.venv_exists", os.path.exists(VENV), VENV)
    st, script = pat_get(P64_SCRIPT)
    check("live.fetch_64_script", st == 200, f"path={P64_SCRIPT} status={st} chars={len(script)}")
    if any(c[1] is False for c in checks if c[0] != "live.auction_parquet_supplied"):
        print("verdict live=FAIL_precondition real_0925_auction=unverified"); return 1
    tmp = tempfile.mkdtemp(prefix="h1160_live_")
    sp = os.path.join(tmp, "auction_paper.py"); open(sp, "w").write(script)
    paper = os.path.expanduser(args.paper_dir); os.makedirs(paper, exist_ok=True)
    cmd = [VENV, sp, "--cold-json", os.path.expanduser(args.cold_json), "--paper-dir", paper]
    if args.auction_parquet:
        cmd += ["--auction-parquet", os.path.expanduser(args.auction_parquet)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    for line in r.stdout.strip().splitlines():
        print(f"recorder_stdout: {line}")
    if r.returncode != 0:
        for line in (r.stderr or "").strip().splitlines()[-5:]:
            print(f"recorder_stderr_tail: {line}")
    check("live.recorder_exit_code", r.returncode == 0, f"exit={r.returncode} cmd={' '.join(cmd)}")
    jp = os.path.join(paper, f"cold_auction_{args.signal}.json")
    cp = os.path.join(paper, f"cold_auction_{args.signal}.csv")
    check("live.output_files_exist", os.path.exists(jp) and os.path.exists(cp),
          f"json={jp} exists={os.path.exists(jp)} csv={cp} exists={os.path.exists(cp)}")
    if not os.path.exists(jp):
        print("verdict live=FAIL_no_output real_0925_auction=unverified"); return 1
    doc = json.load(open(jp, encoding="utf-8"))
    n_real, n_rows, n_diff = validate_auction_json(doc, "live.output64")
    if os.path.exists(cp):
        hdr = next(csv.reader(io.StringIO(open(cp, encoding="utf-8").read())), [])
        check("live.csv_header", all(f in hdr for f in ROW_FIELDS), f"header={hdr}")
    passed = (r.returncode == 0 and n_rows > 0 and n_real == n_rows and n_diff == n_rows
              and all(c[1] is not False for c in checks))
    print(f"verdict live={'PASS_real_0925_verified' if passed else 'FAIL_or_UNVERIFIED_see_checks_above'} "
          f"n_real_0925={n_real}/{n_rows} no_rule_change=True")
    return 0 if passed else 1

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["dry", "live"], default="dry")
    ap.add_argument("--signal", default=None, help="live: cold json signal_date, e.g. 2026-12-11")
    ap.add_argument("--cold-json", default=None)
    ap.add_argument("--auction-parquet", default=None)
    ap.add_argument("--paper-dir", default="/tmp/h1160_paper")
    args = ap.parse_args()
    if args.mode == "live" and not (args.signal and args.cold_json):
        ap.error("live mode requires --signal and --cold-json")
    return mode_dry() if args.mode == "dry" else mode_live(args)

if __name__ == "__main__":
    sys.exit(main())
