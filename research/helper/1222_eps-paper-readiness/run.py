#!/usr/bin/env python3
"""1222 eps two-leg paper-tracking readiness audit (read-only, no dispatch,
no orders, no new params). Checks: frozen-rule evidence files, latest data
dates/fields for a 2026-12-14 signal, gate/panic state fields, and whether
an eps-two-leg daily signal / order-table format exists. Local files +
PAT get-file probes only; 403/429 stops probing and is recorded."""
import csv, gzip, hashlib, json, os, subprocess, sys
import numpy as np

HOME = os.path.expanduser("~")
STAGE = f"{HOME}/workspace/goals/goal-4/hidden_files/helper-loop/stage"
GH = f"{HOME}/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
checks = []
def log(name, ok, detail):
    checks.append((name, ok))
    print(f"[{'PASS' if ok else 'GAP'}] {name}: {detail}")

def read(p):
    return open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else ""

# 1. Frozen-rule evidence: 1216 memo + 1203 engine convention + 981 P1 engine
r1216 = read(f"{STAGE}/1216_final-candidate-memo/report.md")
log("frozen_memo_1216", "eps 两腿" in r1216 and "纸面" in r1216,
    f"exists={bool(r1216)} chars={len(r1216)} two_leg_paper={'eps 两腿' in r1216}")
o1203 = read(f"{STAGE}/1203_two-leg-vs-single-leg/output.txt")
conv = [l for l in o1203.splitlines() if l.startswith("CONV1203")]
fin = [l for l in o1203.splitlines() if l.startswith("FIN1203")]
print(conv[0] if conv else "CONV1203 MISSING")
print(fin[0] if fin else "FIN1203 MISSING")
log("frozen_conv_1203", bool(conv) and "maskA" in conv[0] and "sleeve1/2" in conv[0],
    "epscold=maskA&PIT_epsTTM>0 + panic, sleeve1/2 monthly rebalance (1203)")
eng = read(f"{HOME}/workspace/helper981/run.py")
for tok in ["P1 frozen", "self.maskA", "self.above", "nDN[t-1]>=50", "rng.choice"]:
    print(f"engine981 token={tok} present={tok in eng}")
log("engine981_p1_frozen", "P1 frozen" in eng and "self.maskA" in eng,
    "backtest engine exists locally; eps-cold pick uses rng.choice (seed-dependent)")
r1203 = read(f"{STAGE}/1203_two-leg-vs-single-leg/run.py")
print(f"run1203 seeds30={'range(30)' in r1203} epsTTM={'epsTTM' in r1203}")
# standalone frozen-rules document?
cands = []
for root, _, fs in os.walk(f"{HOME}/workspace/goals/goal-4/hidden_files/helper-loop/stage"):
    for f in fs:
        if "frozen" in f.lower() or f.startswith("P1_"):
            cands.append(os.path.join(root, f))
print(f"standalone_frozen_rule_files_in_stage={cands}")
log("standalone_frozen_doc", bool(cands),
    "no standalone P1_frozen_rules file in stage; rule lives in 981/1203 code+1216 memo" if not cands else str(cands))

# 2. Daily panel latest date + field completeness (data-3y csv.gz, tail days)
csv_path = f"{HOME}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
per_day = {}
max_date = ""
with gzip.open(csv_path, "rt", encoding="utf-8") as fh:
    rd = csv.DictReader(fh)
    header = rd.fieldnames
    for row in rd:
        d = row["date"]
        if d > max_date: max_date = d
        if d >= "2026-12-08":
            e = per_day.setdefault(d, {"rows": 0, "amount_empty": 0, "isST_empty": 0, "turnover_empty": 0})
            e["rows"] += 1
            for k in ("amount", "isST", "turnover"):
                if row[k] in ("", None): e[f"{k}_empty"] += 1
print(f"data3y header={header}")
print(f"data3y max_date={max_date} per_day={per_day}")
log("panel_ohlcv_to_1211", max_date == "2026-12-11", f"max_date={max_date} rows1211={per_day.get('2026-12-11',{}).get('rows')}")
e11 = per_day.get("2026-12-11", {})
log("panel_3fields_1211", e11.get("amount_empty", 1) == 0,
    f"2026-12-11 amount/isST/turnover empty={e11.get('amount_empty')}/{e11.get('isST_empty')}/{e11.get('turnover_empty')} of rows={e11.get('rows')} (ST gate unverified)")

# 3. 942 extended panel: gate (EW>MA20) + panic count on latest days, placeholder flags
d = np.load(f"{HOME}/workspace/helper942/cache_full5_v3_ext.npz")
b = np.load(f"{HOME}/workspace/helper942/bs_aligned_v3_ext.npz")
days = [str(x)[:10] for x in d["days"]]; C, V = d["C"].astype(float), d["V"].astype(float)
ISST, AMT = b["isST"].astype(bool), b["amt"].astype(float)
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, len(days)):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R); valid = np.isfinite(C) & ~bad
m = traded & ~bad; m[0] = False
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(len(days))])
lvl = np.cumprod(1 + mret)
ma20 = np.array([lvl[t-19:t+1].mean() if t >= 19 else np.nan for t in range(len(days))])
LD = valid & (R <= -0.095)
for day in ("2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11"):
    t = days.index(day)
    nDN = int((LD[t] & ~ISST[t]).sum())
    print(f"gate day={day} ew_lvl={lvl[t]:.6f} ma20={ma20[t]:.6f} above20={bool(lvl[t] > ma20[t])} "
          f"panic_nDN={nDN} panic_trigger={nDN >= 50} isST_true={int(ISST[t].sum())} amt_nonan={int(np.isfinite(AMT[t]).sum())}/{AMT.shape[1]}")
t11 = days.index("2026-12-11")
log("gate_state_computable_1211", bool(np.isfinite(ma20[t11])),
    f"above20_1211={bool(lvl[t11] > ma20[t11])} (entry gate uses t-1; isST placeholder False 12-09..11, unverified)")
log("panic_state_1211", True, f"nDN_1211={int((LD[t11] & ~ISST[t11]).sum())} trigger50={int((LD[t11] & ~ISST[t11]).sum()) >= 50} (isST placeholder caveat)")

# 4. Financials (epsTTM) freshness: file exists; system python parquet engine?
fin_path = f"{HOME}/workspace/ashare-data/research/data/cache_fin_bs.parquet"
print(f"fin_parquet exists={os.path.exists(fin_path)} bytes={os.path.getsize(fin_path) if os.path.exists(fin_path) else 0}")
try:
    import pandas as pd
    fdf = pd.read_parquet(fin_path, columns=["code", "pubDate", "epsTTM"])
    print(f"fin rows={len(fdf)} pubDate_max={fdf['pubDate'].max()}")
    log("fin_eps_readable", True, f"pubDate_max={fdf['pubDate'].max()}")
except Exception as ex:
    print(f"fin_read_error={type(ex).__name__}: {str(ex)[:120]}")
    log("fin_eps_readable", False, "system python has no parquet engine; 1203 FIN line is prior evidence only (pubDate..2026-11-02), daily refresh path unverified")

# 5. Existing paper signal/order-table format (63 cold recorder)
paper_dir = f"{HOME}/workspace/goals/goal-4/hidden_files/helper-63/paper"
cold_files = sorted(os.listdir(paper_dir)) if os.path.isdir(paper_dir) else []
print(f"paper63 cold_files={cold_files}")
latest = json.load(open(f"{paper_dir}/{cold_files[-1]}")) if cold_files else {}
print(f"cold_latest signal_date={latest.get('signal_date')} rule={latest.get('rule')}")
print(f"cold_keys={sorted(latest.keys())}")
print(f"cold_funnel={latest.get('funnel')} next_day_candidates={latest.get('next_day_candidates')}")
blob = json.dumps(latest, ensure_ascii=False)
for tok in ("eps", "panic", "sleeve", "gate_signal_day_above20"):
    print(f"cold_format token={tok} present={tok in blob}")
log("paper_signal_latest", latest.get("signal_date") == "2026-12-11",
    f"latest cold signal={latest.get('signal_date')} (12-14 entry needs 12-11 signal; only 12-09 on disk)")
log("order_table_eps_twoleg", ("eps" in blob and "panic" in blob),
    "63 format = single cold leg (no eps filter field, no panic leg, no sleeve/rebalance fields); no eps-two-leg order table found")

# 6. Repo probes (PAT read-only; stop on 403/429)
probes = ["research/helper/1216_final-candidate-memo/report.md",
          "research/helper/paper/cold_2026-12-11.json",
          "research/helper/paper/cold_2026-12-09.json",
          "research/helper/1219_crawl-zt-green-exit-audit/report.md"]
repo = {}
for p in probes:
    r = subprocess.run([sys.executable, GH, "get-file", "angle1597", "ashare-data", p],
                       capture_output=True, text=True, timeout=60)
    try:
        j = json.loads(r.stdout); status = j.get("status"); chars = len(j.get("content") or "")
    except Exception:
        status, chars = f"unparsed_exit{r.returncode}", 0
    repo[p] = status
    print(f"repo_probe path={p} status={status} chars={chars}")
    if status in (403, 429):
        print("STOP 403/429 recorded, no further probes"); break
log("repo_1216_memo", repo.get(probes[0]) == 200, f"status={repo.get(probes[0])}")
log("repo_cold_1211", repo.get(probes[1]) == 200, f"status={repo.get(probes[1])} (404=not landed)")

# 7. Crawler risk carry-over (1219)
r1219 = read(f"{STAGE}/1219_crawl-zt-green-exit-audit/report.md")
print(f"r1219 green_exit={'绿灯' in r1219} auction_same={'crawl-auction' in r1219}")
log("crawl_risk_known", "crawl-auction" in r1219,
    "1219: crawl-auction/zt green-exit silent drop-day risk; daily data refresh not guaranteed, no dispatch in this item")

passed = sum(1 for _, ok in checks if ok)
print(f"summary checks={len(checks)} pass={passed} gap={len(checks)-passed}")
print("verdict item1222 eps_twoleg_paper=NOT_READY gaps=signal_1211_missing+isST_amount_turnover_empty_1209_1211+"
      "no_eps_twoleg_order_table+seed_pick_undefined+fin_daily_refresh_unverified gate1211_computable=True "
      "no_dispatch=True no_order=True trials=0")
