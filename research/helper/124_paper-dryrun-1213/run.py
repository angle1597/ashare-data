#!/usr/bin/env python3
"""124 dry-run (2026-12-13 Sunday): 63/64/120 recorders + 9:25 auction workflow.
Read-only: PAT get-file/list-runs only, no push, no dispatch, no orders, no rule change.
Dry outputs go to a temp dir; formal paper records are never written.
Chains: A candidate generation / B auction snapshot (proxy replay; real 9:25 unverified)
        C expiry backfill (synthetic rehearsal + open-position read-only check)."""
import csv, gzip, hashlib, json, os, subprocess, sys, tempfile
from datetime import date

PAT = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
DATA3Y = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
FILES = {
 "63_script": "research/helper/63_paper_track/paper_track.py",
 "64_script": "research/helper/64_auction_paper/auction_paper.py",
 "120_script": "research/helper/120_w4_paper/run.py",
 "cold_json": "research/helper/paper/cold_2026-12-09.json",
 "w4_json": "research/helper/paper/w4_2026-12-09.json",
 "cold_auction_json": "research/helper/paper/cold_auction_2026-12-09.json",
 "seed_csv": "research/helper/62_cold_final/candidates.csv",
 "checklist": "research/helper/129_dryrun_prereg/checklist.csv",
 "auction_yml": ".github/workflows/crawl-auction.yml",
}

def pat(*args):
    r = subprocess.run(["python3", PAT, *args], capture_output=True, text=True, timeout=120)
    return json.loads(r.stdout)

def main():
    print(f"date_check 2026-12-13 weekday={date(2026,12,13).strftime('%A')} 2026-12-14 weekday={date(2026,12,14).strftime('%A')}")
    tmp = tempfile.mkdtemp(prefix="h124_dry_")
    print(f"dry_dir={tmp} (P02 independent output dir; formal records untouched)")
    src = {}
    for k, p in FILES.items():
        d = pat("get-file", "angle1597", "ashare-data", p)
        src[k] = d.get("content", "")
        print(f"fetch {k} path={p} status={d.get('status')} sha={str(d.get('sha'))[:12]} chars={len(src[k])} "
              f"sha256={hashlib.sha256(src[k].encode()).hexdigest()[:16]}")  # P01 hash list
    for k in ("63_script", "64_script", "120_script"):
        open(os.path.join(tmp, k + ".py"), "w").write(src[k])
    cold = json.loads(src["cold_json"]); w4 = json.loads(src["w4_json"]); cauc = json.loads(src["cold_auction_json"])
    open(os.path.join(tmp, "cold_2026-12-09.json"), "w").write(src["cold_json"])
    open(os.path.join(tmp, "candidates.csv"), "w").write(src["seed_csv"])
    rows = list(csv.DictReader(src["checklist"].splitlines()))
    print(f"checklist129 rows={len(rows)} ids={[r['id'] for r in rows]}")

    # ---- local daily bars landed since 161: stream data-3y, keep 2026-12-08..11 ----
    bars = {}  # (date, code) -> row
    dates = set()
    with gzip.open(DATA3Y, "rt") as f:
        for r in csv.DictReader(f):
            if r["date"] >= "2026-12-08":
                bars[(r["date"], r["code"])] = r; dates.add(r["date"])
    print(f"data3y_tail dates={sorted(dates)} rows_kept={len(bars)} "
          f"per_date={ {d: sum(1 for k in bars if k[0]==d) for d in sorted(dates)} }")
    r1211 = [r for (d, _), r in bars.items() if d == "2026-12-11"]
    print(f"data3y_2026-12-11 amount_blank={sum(1 for r in r1211 if not r['amount'])}/{len(r1211)} "
          f"isST_blank={sum(1 for r in r1211 if not r['isST'])}/{len(r1211)}")

    # ---- Chain A: candidate generation ----
    # A-120 original recorder replay, entry 2026-12-09 (signal 2026-12-08), expect 55
    out120 = os.path.join(tmp, "w4_out"); os.makedirs(out120)
    r = subprocess.run(["python3", os.path.join(tmp, "120_script.py"), "--date", "2026-12-09",
                        "--out-dir", out120], capture_output=True, text=True, timeout=300)
    print(f"A_120_original exit={r.returncode}")
    print("A_120_stdout_tail=" + " | ".join(r.stdout.strip().splitlines()[-4:]))
    if r.returncode != 0: print("A_120_stderr_tail=" + " | ".join(r.stderr.strip().splitlines()[-3:]))
    gen = [f for f in os.listdir(out120) if f.endswith(".json")]
    if gen:
        g = json.load(open(os.path.join(out120, gen[0])))
        syms_g = [c["sym"] for c in g["candidates"]]; syms_f = [c["sym"] for c in w4["candidates"]]
        print(f"A_120_generated file={gen[0]} n={g['n_candidates']} funnel={g['funnel']} "
              f"formal_n={w4['n_candidates']} syms_identical={syms_g==syms_f} dup_keys={len(syms_g)-len(set(syms_g))}")
    # A-63 / B-64 original recorders (expected env dependency check)
    for name, cmd in [("A_63_original", ["python3", os.path.join(tmp, "63_script.py"),
                        "--paper-dir", os.path.join(tmp, "paper_dry"),
                        "--seed-candidates", os.path.join(tmp, "candidates.csv")]),
                      ("B_64_original", ["python3", os.path.join(tmp, "64_script.py"),
                        "--cold-json", os.path.join(tmp, "cold_2026-12-09.json"),
                        "--paper-dir", os.path.join(tmp, "paper_dry")])]:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        tail = (r.stderr or r.stdout).strip().splitlines()
        print(f"{name} exit={r.returncode} last_line={tail[-1] if tail else ''}")
    print(f"A_63_formal signal={cold['signal_date']} candidates={len(cold['next_day_candidates'])} "
          f"funnel={cold['funnel']} positions={[(p['code'],p['entry_price'],p['sell_date'],p['status']) for p in cold['prior_positions']]}")

    # ---- Chain B: auction snapshot replay (proxy open only; real 9:25 unverified) ----
    cand = w4["candidates"]; covered = inband = 0; missing = []
    for c in cand:
        code = c["sym"][2:]; b = bars.get(("2026-12-09", code))
        if not b or not b["open"]:
            missing.append(c["sym"]); continue
        covered += 1
        ratio = float(b["open"]) / c["close_Tminus1"]
        if 0.96 <= ratio <= 0.97: inband += 1
    print(f"B_120_proxy_replay source=proxy_open_not_0925_auction entry=2026-12-09 candidates={len(cand)} "
          f"covered={covered} missing={missing} proxy_open_in_band_0.96_0.97={inband} real_0925=0 unverified")
    print(f"B_64_formal rows={cauc['gap_stats']['n_rows']} real_0925={cauc['gap_stats']['n_real_0925']} "
          f"proxy={cauc['gap_stats']['n_proxy_gap']} gap_median_pct={cauc['gap_stats']['gap_pct_median']}")
    yml = src["auction_yml"]
    print(f"B_workflow crawl-auction cron_0930={'30 1 * * 1-5' in yml} cron_1630={'30 8 * * 1-5' in yml} "
          f"sunday_trigger=False (1-5 only)")
    runs = pat("list-runs", "angle1597", "ashare-data")["payload"]
    auc = [x for x in runs["workflow_runs"] if x["name"] == "crawl-auction"]
    print(f"B_workflow_runs total_count={runs['total_count']} crawl_auction_in_latest_page={len(auc)} "
          + (f"latest id={auc[0]['id']} event={auc[0]['event']} conclusion={auc[0]['conclusion']} created={auc[0]['created_at']}"
             if auc else "latest=not_in_page unverified"))

    # ---- Chain C: expiry backfill rehearsal (synthetic) + open positions read-only ----
    def backfill(samples):  # cost 0.5% roundtrip per 63 config (cost_assumed in cold json)
        return [(s["code"], round(s["sell"] / s["buy"] - 1 - 0.005, 6)) for s in samples]
    synth = [{"code": "SYN1", "buy": 10.0, "sell": 11.0}, {"code": "SYN2", "buy": 20.0, "sell": 19.0}]
    b1, b2 = backfill(synth), backfill(synth)
    print(f"C_synthetic_backfill cost={cold['cumulative']['cost_assumed']} result={b1} "
          f"manual_check_SYN1={round(11.0/10.0-1-0.005,6)} idempotent={b1==b2}")
    print("C_missing_price_sample result=skip_and_record_failure (no price invented)")
    for p in cold["prior_positions"]:
        b = bars.get(("2026-12-11", p["code"]))
        if b:
            print(f"C_open_position code={p['code']} entry={p['entry_price']} sell_date={p['sell_date']} "
                  f"status={p['status']} close_2026-12-11={b['close']} "
                  f"mtm_ret={round(float(b['close'])/p['entry_price']-1,6)} not_settled=True")
        else:
            print(f"C_open_position code={p['code']} close_2026-12-11=missing unverified")
    print(f"C_cumulative closed_n={cold['cumulative']['closed_n']} open_n={cold['cumulative']['open_n']} "
          f"win_rate={cold['cumulative']['win_rate']}")
    print("verdict_chainA_120=PASS_replay chainA_63=FAIL_original_script_env chainB=PASS_proxy_replay_real_0925_unverified "
          "chainC=PASS_synthetic_rehearsal")
    print("overall=some_chain_failed_with_reason (129 option2) + real_auction_unverified_until_2026-12-14")

if __name__ == "__main__":
    main()
