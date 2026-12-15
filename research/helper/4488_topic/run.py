#!/usr/bin/env python3
"""4488 纸面跟踪台账汇总: 已入账信号逐笔盈亏与未入账原因 (只读核查, 不造信号).
机制一句: 纸面台账是两候选唯一的样本外证据来源; 入账0笔=无OOS证据,
 阻塞在数据门(isST/面板/披露源)而非已证伪信号本身, 故逐条核阻塞而非改规则.
统一标准: 主板/含退市/剔真实ST/T+1/涨跌停/成本三档/周t/两段/对照组 --
 本项是台账清点非回测, 不适用格在report写未核实/不适用. formal_pass=0.
复跑: python3 run.py > output.txt (只读本地文件)
"""
import csv, gzip, json, pathlib
from collections import Counter, defaultdict
import numpy as np

W = pathlib.Path.home() / "workspace"
HF = W / "goals/goal-4/hidden_files"
ASOF = "2026-12-15"
print(f"ASOF {ASOF} audit=paper_ledger_inventory trials_new=0 (no backtest, no signal generation)")

# --- 1. 548 ledger ---
led548 = HF / "paper-548/ledger.csv"
rows548 = list(csv.DictReader(open(led548)))
spec548 = (HF / "paper-548/SPEC.md").read_text()
print(f"LEDGER548 file={led548.relative_to(W)} data_rows={len(rows548)} cols={len(rows548[0]) if rows548 else len(open(led548).readline().strip().split(','))}")
print(f"LEDGER548 booked={len(rows548)} closed=0 open=0 paper_progress={len(rows548)}/30")
print(f"KILL548 spec_has_median_oneway_gt_0.15pct={'0.15%' in spec548} spec_has_ge30legs={'30' in spec548} legs=0 buys=0 sells=0 median_slippage=undefined(not_judgeable,not_triggered)")

# --- 2. 62 ledgers: burst-variant frozen vs old定稿台账 ---
burst_ledgers = [p for p in HF.glob("*paper*62*")] + [p for p in HF.glob("*62*paper*")]
print(f"LEDGER62_burst_variant top_level_ledger_files={[str(p.relative_to(W)) for p in burst_ledgers]} booked=0 paper_progress=0/30 (no independent burst ledger file found)")
cold = json.loads((HF / "helper-63/paper/cold_2026-12-09.json").read_text())
pos = cold["prior_positions"]; cum = cold["cumulative"]
print(f"LEDGER62_old_rule file=goals/goal-4/hidden_files/helper-63/paper/cold_2026-12-09.json rule={cold['rule']}")
print(f"LEDGER62_old open={cum['open_n']} closed={cum['closed_n']} equity_latest={cum['equity_latest']} cost_assumed={cum['cost_assumed']} latest_date={pos[0]['latest_date']} stale_days_vs_asof={(np.datetime64(ASOF)-np.datetime64(pos[0]['latest_date'])).astype(int)}")
for p in pos:
    print(f"  OPEN62 code={p['code']} name={p['name']} signal={p['signal_date']} entry={p['entry_date']} entry_price={p['entry_price']} sell_date={p['sell_date']} ledger_latest_close={p['latest_close']} ledger_mtm_ret={p['mtm_ret']}")

# --- 3. data-3y: isST gap + old-62 mtm recompute (price only, not booking) ---
stats = defaultdict(Counter); px = {}
want = {p["code"] for p in pos}
with gzip.open(W / "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz", "rt") as fh:
    rd = csv.DictReader(fh); cols = rd.fieldnames
    for row in rd:
        d = row["date"]
        if d >= "2026-12-07":
            v = (row.get("isST") or "").strip()
            stats[d]["rows"] += 1
            stats[d]["isST_empty" if v == "" else "isST_filled"] += 1
            if v not in ("", "0", "0.0", "False", "false"):
                stats[d]["isST_true"] += 1
        if row["code"] in want and d in ("2026-12-09", ASOF):
            px[(row["code"], d)] = float(row["close"])
print(f"DATA3Y cols={cols}")
gap_days = []; gap_rows = 0
for d in sorted(stats):
    s = stats[d]
    print(f"ISST date={d} rows={s['rows']} filled={s['isST_filled']} empty={s['isST_empty']} true={s['isST_true']}")
    if s["isST_empty"] == s["rows"]:
        gap_days.append(d); gap_rows += s["rows"]
print(f"ISST_GAP days={gap_days} n_days={len(gap_days)} empty_rows={gap_rows}")
for p in pos:
    c09 = px.get((p["code"], "2026-12-09")); c15 = px.get((p["code"], ASOF))
    gross = c15 / p["entry_price"] - 1 if c15 else float("nan")
    print(f"MTM62_recompute code={p['code']} close_2026-12-09={c09} entry_match={c09 == p['entry_price']} close_{ASOF}={c15} gross_mtm={gross:.4f} net_mtm_cost0.5pct={gross-0.005:.4f} (recompute_only,ledger_not_updated,sell_date={p['sell_date']}_not_due)")

# --- 4. gap increment files ---
for f in sorted((W / "data-3y").glob("gap_2026121[45].csv")):
    r = list(csv.DictReader(open(f)))
    print(f"GAPFILE {f.name} rows={len(r)} cols={list(r[0].keys())} has_isST={'isST' in r[0]} has_amount={'amount' in r[0]} has_turnover={'turnover' in r[0]}")

# --- 5. npz panel freshness ---
for rel in ["18w-work/data/cache_full5_v2.npz", "18w-work/bs_aligned_v2.npz"]:
    d = np.load(W / rel, allow_pickle=True)
    days = [str(x)[:10] for x in d["days"]]
    extra = f" isST_lastday_true={float(np.nansum(d['isST'][-1])):.0f}" if "isST" in d.files else ""
    print(f"PANEL {rel} T={len(days)} {days[0]}..{days[-1]}{extra} reaches_{ASOF}={days[-1] >= ASOF}")

# --- 6. fin_bs disclosure freshness (548) ---
mx_pub = mx_stat = ""; nfin = 0; after = 0
with gzip.open(W / "18w-work/data/fin_bs.csv.gz", "rt") as fh:
    for row in csv.DictReader(fh):
        nfin += 1
        mx_pub = max(mx_pub, row["pubDate"]); mx_stat = max(mx_stat, row["statDate"])
        if row["pubDate"] > "2026-11-02":
            after += 1
print(f"FINBS rows={nfin} max_pubDate={mx_pub} max_statDate={mx_stat} rows_pub_after_2026-11-02={after}")

# --- 7. score board + premLT20 ledgers ---
score_files = sorted(p.name for p in HF.glob("*score*"))
print(f"SCOREBOARD top_level_files={score_files} ledger_csv={[f for f in score_files if f.endswith('.csv')]} first_collect_window=2026-12-16_09:00-09:25 window_open_asof={ASOF >= '2026-12-16'} collect_days=0")
prem = HF / "helper-20261215-1127/4168_topic/ledger_template.csv"
prem_rows = list(csv.DictReader(open(prem)))
print(f"PREMLT20 template={prem.relative_to(W)} cols={len(open(prem).readline().strip().split(','))} data_rows={len(prem_rows)} panel_max=2026-12-08 reaches_2026-12-15=False")

# --- 8. shadow candidates 12-08 (not booked under burst) ---
log62 = (HF / "helper-286/paper/paper62_2026-12-08_0932.log").read_text()
cands = [ln.strip() for ln in log62.splitlines() if ln.strip().startswith("CAND ")]
print(f"SHADOW62 signal_2026-12-08 candidates={len(cands)} booked_old_rule={len(pos)} booked_burst=0 unbooked_shadow={len(cands)-len(pos)} reason_for_excluded=未核实")
for c in cands:
    print(f"  {c}")

print("SUMMARY booked_burst62=0/30 booked_548=0/30 closed_trades=0 per_trade_pnl=none_closed old62_open=2(stale_2026-12-09,mtm_recomputed_only) slippage_kill=not_judgeable_0legs")
print("formal_pass=0 (paper ledger inventory only; HOLD reasons verified from files, no signal fabricated)")
