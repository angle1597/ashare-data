#!/usr/bin/env python3
"""1783 每日09:32信号流程核对：近10交易日信号 vs 回测复现(1770冷门池v2)一致性。
只读本地文件，不推送、不改TODO、不下单。缺失标未核实，不编。
窗口：最新交易日2026-12-11往前10个交易日 2026-11-30..2026-12-11。
"""
import json, re
from pathlib import Path

H = Path.home()
BASE = H / "workspace/goals/goal-4/hidden_files/helper-1707-1213"
LOG = H / "workspace/goals/goal-4/hidden_files/daily-pick-log.md"
WATCH = H / "workspace/goals/goal-4/hidden_files/watchdog-log.md"
CRON = H / "workspace/goals/goal-4/crons/daily/daily-pick-0932-email__daily@09:32:00.md"
OUT1770 = BASE / "1770_task/output.txt"
FORCED_MD = H / "workspace/daily-pick-2026-12-11-forced.md"
FORCED_JSON = H / "workspace/18w-work/forced_top30_20261211.json"

DAYS = ["2026-11-30","2026-12-01","2026-12-02","2026-12-03","2026-12-04",
        "2026-12-07","2026-12-08","2026-12-09","2026-12-10","2026-12-11"]

for p in [LOG, WATCH, CRON, OUT1770, FORCED_MD, FORCED_JSON]:
    print(f"SRC {p} exists={p.exists()} bytes={p.stat().st_size if p.exists() else 0}")

log = LOG.read_text(encoding="utf-8")
heads = re.findall(r"^## (\d{4}-\d{2}-\d{2})", log, re.M)
print(f"LOG_HEADINGS {heads}")
cron = CRON.read_text(encoding="utf-8")
print("CRON_RULE r3_record_only=", "R3 暂停买入" in cron,
      "forced_top30=", "前 10 个交易日涨幅排前 30" in cron,
      "w4_record=", "W4 信号" in cron,
      "cold_v2_in_cron=", ("冷门" in cron or "mask" in cron))
watch = WATCH.read_text(encoding="utf-8")
print("WATCHDOG_0932_1211=", "09:32 每日选股成功（强制票证通电子，R3 未触发）" in watch)

# 1770 回测复现逐日
day1770 = {}
for line in OUT1770.read_text(encoding="utf-8").splitlines():
    m = re.match(r"DAY (\S+) gate=(\d).*?cand=(\d+) cand_syms=(\S+) signal=(\d+).*?feasible=(\d+)", line)
    if m:
        day1770[m.group(1)] = dict(gate=int(m.group(2)), cand=int(m.group(3)),
                                   syms=m.group(4), signal=int(m.group(5)),
                                   feasible=int(m.group(6)))
ext = [d for d in DAYS if d > "2026-12-08"]  # 1770: 12-09..11 amount/isST缺,信号未核实
print(f"1770_DAY_rows={len(day1770)} range={min(day1770)}..{max(day1770)} ext_unverified={ext}")

fj = json.loads(FORCED_JSON.read_text(encoding="utf-8"))
top1 = fj["top30"][0]
print(f"FORCED_JSON T={fj['T']} T10={fj['T10']} buyable={fj['buyable']} "
      f"top1={top1['code']} {top1['name']} close={top1['close']} ret10={top1['ret10']:.4f} isST={top1['isST']}")
fmd = FORCED_MD.read_text(encoding="utf-8")
checks = {
    "log_has_1211": "2026-12-11" in heads,
    "log_forced_name": "证通电子（sz002197）" in log,
    "log_r3_no_trigger_dt1": "dt=1" in log,
    "log_w4_unverified": "W4 信号**：未核实" in log,
    "log_data_stale_1208": "排名按 12-08 收盘算" in log,
    "forced_md_name": "证通电子" in fmd,
    "forced_json_top1": top1["code"] == "sz002197" and fj["T"] == "2026-12-08",
    "nontrading_1212_1213_logged": all(d in heads for d in ["2026-12-12", "2026-12-13"]),
}
print("CHECKS1783 " + " ".join(f"{k}={v}" for k, v in checks.items())
      + f" pass={sum(checks.values())}/{len(checks)}")

print("FUNNEL window10 -> log0932_present -> bt1770_reproducible -> both_present_comparable")
n_log = n_bt = n_both = n_sig = 0
for d in DAYS:
    has_log = d in heads
    bt = day1770.get(d)  # None for 12-09..11 (EXTNAV only, signal unverified)
    comparable = has_log and bt is not None
    n_log += has_log; n_bt += bt is not None; n_both += comparable
    if bt: n_sig += bt["signal"] > 0
    bt_s = (f"gate={bt['gate']} cand={bt['cand']}({bt['syms']}) signal={bt['signal']} feasible={bt['feasible']}"
            if bt else "signal=未核实(amount/isST缺,1770延伸段不新开)")
    log_s = ("R3无触发(dt=1)+强制票sz002197(排名截至12-08)+W4未核实" if d == "2026-12-11"
             else "无09:32记录(未核实)")
    verdict = "可比" if comparable else "不可比"
    print(f"DAY {d} log0932={'有' if has_log else '缺'} [{log_s}] | bt1770 [{bt_s}] | {verdict}")
print(f"SUMMARY window=10 log0932_present={n_log} log_missing={10-n_log} "
      f"bt1770_reproducible={n_bt} bt_signal_days={n_sig} bt_unverified={10-n_bt} "
      f"both_present={n_both} consistency_rate=N/A(分母0)")
print("RULE_MISMATCH 0932=R3记录-only+强制前10日涨幅前30第1名+W4记录(09:32开盘价带) "
      "vs 1770=冷门池v2 mask[t-1]+gate+K=1随机抽1+t收盘买持10日; 非同一信号,不可直接判一致/不一致")
print("NOTE1783 paper only; missing=未核实 not fabricated; no passing-candidate claim (292 split-half N/A here); P2=N/A per task")
