#!/usr/bin/env python3
"""4043 名称快照逐日积累值班规格干跑校验 (paper only, 不下单, formal_pass=0).

只规格不启用信号、不实际抓取: 读 4033 现有快照做内容校验门实测,
用其统计量模拟正常日/缺失日/mismatch日三场景跑连续计数状态机
(对齐 4037: 连续20交易日 mismatch=0 + isST变更累计>=3且两方向各>=1
才解锁; 缺失/mismatch/覆盖不达标清零; 非交易日不计数不打断),
断言清零与解锁逻辑。输出打印并写入同目录 output.txt。
"""
import csv
import datetime as dt
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
SNAP = pathlib.Path.home() / "workspace/4033_task/snapshot_2026-12-15.csv"
OUT = HERE / "output.txt"

# ---- 值班规格冻结参数 (与 report.md 一致) ----
SPEC = dict(
    primary_run="08:45", retry_checkpoints="09:00,09:12",
    last_start="09:20", no_new_request_after="09:25",
    counted_fetch_ts="date==D and time<09:30 Asia/Shanghai",
    max_attempts_per_day=3, min_retry_interval_min=5,
    batch_max=80, sleep_min_s=0.5,
    coverage_min=0.999, only_baostock_max_ratio=0.001,
    n_consecutive=20, change_quota_total=3, change_quota_each_dir=1,
    archive_dir="research/helper/name_snapshots/",
    snapshot_name="snapshot_YYYY-MM-DD.csv",
)
FIELDS = ["date", "symbol", "name", "name_has_ST", "fetch_ts", "source"]

lines, asserts = [], 0
def p(s=""):
    print(s, flush=True); lines.append(s)
def check(cond, label):
    global asserts
    asserts += 1
    assert cond, f"ASSERT_FAIL {label}"
    p(f"ASSERT_OK {label}")

p("4043 名称快照逐日积累值班规格干跑 (只规格不启用信号 不实际抓取 formal_pass=0)")
p("SPEC " + " ".join(f"{k}={v}" for k, v in SPEC.items()))

# ---- 1. 4033 现有快照内容校验门实测 ----
with SNAP.open(newline="", encoding="utf-8") as f:
    rdr = csv.DictReader(f)
    header, rows = rdr.fieldnames, list(rdr)
uni = len(rows)
covered = [r for r in rows if (r["name"] or "").strip()]
st1 = sum(1 for r in covered if str(r["name_has_ST"]) == "1")
st0 = sum(1 for r in covered if str(r["name_has_ST"]) == "0")
dup = uni - len({r["symbol"] for r in rows})
internal_mismatch = sum(
    1 for r in covered
    if int("ST" in r["name"].upper()) != int(r["name_has_ST"]))
bad_symbol = sum(1 for r in rows
                 if not re.fullmatch(r"(sh|sz)\d{6}", r["symbol"]))
fetch_times = sorted(r["fetch_ts"] for r in rows)
preopen = sum(1 for r in rows
              if r["fetch_ts"][:10] == "2026-12-15"
              and r["fetch_ts"][11:16] < "09:30")
date_ok = sum(1 for r in rows if r["date"] == "2026-12-15")
source_ok = sum(1 for r in rows if r["source"] == "sina_hq_name_snapshot")
import math  # ceil(3191*0.999)=ceil(3187.809)=3188
min_covered = math.ceil(uni * SPEC["coverage_min"])
p(f"SNAPSHOT_GATE file={SNAP.name} header_exact={int(header == FIELDS)} "
  f"rows={uni} covered_name_nonempty={len(covered)} "
  f"coverage={len(covered)}/{uni}={len(covered)/uni:.4f} "
  f"name_empty={uni-len(covered)} duplicate_symbol={dup} "
  f"name_has_ST1={st1} name_has_ST0={st0} "
  f"internal_recompute_mismatch={internal_mismatch} bad_symbol={bad_symbol} "
  f"date_ok={date_ok} source_ok={source_ok}")
p(f"SNAPSHOT_TS fetch_ts_min={fetch_times[0]} fetch_ts_max={fetch_times[-1]} "
  f"counted_preopen_rows={preopen}/{uni} "
  f"min_covered_for_99.9pct={min_covered} max_missing_allowed={uni-min_covered}")
check(header == FIELDS, "header_exact_fields_order")
check(len(covered) == uni == 3191 and st1 == 139 and st0 == 3052,
      "snapshot_3191_rows_ST139")
check(dup == 0 and internal_mismatch == 0 and bad_symbol == 0,
      "no_dup_internal_mismatch_bad_symbol")
check(preopen == uni and date_ok == uni and source_ok == uni,
      "all_rows_same_day_preopen_source_ok")
check(min_covered == 3188 and uni - min_covered == 3,
      "coverage_gate_3191_min3188_max_missing3")

# ---- 2. 重试决策函数 (403/429零重试; 非403/429限次限时) ----
def retry_allowed(stop_reason, attempt_no, now_hhmm):
    """attempt_no=已完成尝试数; 返回是否允许再启一次断点续跑。"""
    if stop_reason.startswith("403_429"):
        return False  # 立刻停, 当日零重试, 不换源不绕验证
    if attempt_no >= SPEC["max_attempts_per_day"]:
        return False
    if now_hhmm > SPEC["last_start"]:
        return False
    return True

p("RETRY_RULE 403_429_retry=0 network_or_http_other_max_attempts=3 "
  "min_interval_min=5 last_start=09:20 no_new_request_after=09:25 "
  "resume_only_missing_symbols=1")
check(not retry_allowed("403_429_stop", 1, "08:50"), "retry_403_429_forbidden")
check(retry_allowed("network_error_stop", 1, "09:00"), "retry_network_attempt2_ok")
check(retry_allowed("network_error_stop", 2, "09:12"), "retry_network_attempt3_ok")
check(not retry_allowed("network_error_stop", 3, "09:15"), "retry_attempt_cap3")
check(not retry_allowed("network_error_stop", 1, "09:21"), "retry_after_last_start_forbidden")

# ---- 3. 连续计数状态机 (对齐4037) ----
class Counter:
    def __init__(self):
        self.consecutive = 0
        self.up = self.down = 0
        self.unlocked = False
        self.unlock_effective = None
        self.clears = 0
    def _clear(self, reason):
        self.consecutive = self.up = self.down = 0
        self.unlocked = False
        self.unlock_effective = None
        self.clears += 1
        return f"CLEAR reason={reason}"
    def day(self, date, kind, mismatch=0, covered_n=None, universe=3191,
            unexplained=0, only_baostock=0, up=0, down=0,
            next_trading_day=None):
        """kind: pass_candidate/missing/non_trading/pending_compare"""
        if kind == "non_trading":
            return (f"DAY {date} verdict=non_trading_no_count_no_break "
                    f"consecutive={self.consecutive} unlocked={int(self.unlocked)}")
        if kind == "pending_compare":
            return (f"DAY {date} verdict=pending_baostock_no_increment_no_unlock "
                    f"consecutive={self.consecutive} unlocked={int(self.unlocked)}")
        if kind == "missing":
            return (f"DAY {date} verdict=fail_missing "
                    + self._clear("missing_day")
                    + f" consecutive=0 unlocked=0")
        # pass_candidate: 逐门判定, 任一不过清零
        cov = (covered_n if covered_n is not None else universe) / universe
        fails = []
        if cov < SPEC["coverage_min"]:
            fails.append(f"coverage_{cov:.4f}_lt_0.999")
        if mismatch > 0:
            fails.append(f"mismatch_{mismatch}")
        if unexplained > 0:
            fails.append(f"unexplained_{unexplained}")
        if only_baostock > SPEC["only_baostock_max_ratio"] * universe:
            fails.append(f"only_baostock_{only_baostock}")
        if fails:
            return (f"DAY {date} verdict=fail_{'+'.join(fails)} "
                    + self._clear("+".join(fails))
                    + " consecutive=0 unlocked=0")
        self.consecutive += 1
        self.up += up; self.down += down
        quota = (self.up + self.down >= SPEC["change_quota_total"]
                 and self.up >= 1 and self.down >= 1)
        if not self.unlocked and self.consecutive >= SPEC["n_consecutive"] and quota:
            self.unlocked = True
            self.unlock_effective = next_trading_day
        return (f"DAY {date} verdict=pass consecutive={self.consecutive} "
                f"quota_up={self.up} quota_down={self.down} "
                f"quota_met={int(quota)} unlocked={int(self.unlocked)}"
                + (f" unlock_effective={self.unlock_effective}"
                   if self.unlocked else ""))

def synth_trading_days(start, n):
    """合成交易日序列: 跳周末, 节假日未建模 (干跑标注 synthetic)。"""
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out

# 场景A 正常日: 20连续pass + 变更配额 (D03 up1, D07 down1, D12 up1)
p("SCENARIO_A normal_20pass_quota_met synthetic_trading_days=weekdays_only")
days = synth_trading_days(dt.date(2026, 12, 16), 22)
c = Counter()
changes = {2: (1, 0), 6: (0, 1), 11: (1, 0)}  # 0-based day idx
for i in range(20):
    up, down = changes.get(i, (0, 0))
    p(c.day(days[i], "pass_candidate", mismatch=0, covered_n=3191,
            up=up, down=down, next_trading_day=days[i + 1]))
    if i == 18:
        check(c.consecutive == 19 and not c.unlocked,
              "A_day19_locked_consecutive19")
check(c.consecutive == 20 and c.up == 2 and c.down == 1 and c.unlocked,
      "A_day20_unlock_quota_up2_down1")
check(c.unlock_effective == days[20], "A_unlock_effective_next_trading_day")
p(f"SCENARIO_A_RESULT consecutive={c.consecutive} quota_total={c.up+c.down} "
  f"unlocked=1 unlock_effective={c.unlock_effective} clears={c.clears}")
# A2 配额未满顺延: 20pass但变更仅2 -> 不解锁; 第21日补1变更解锁
c2 = Counter()
for i in range(20):
    up, down = (1, 0) if i == 2 else ((0, 1) if i == 6 else (0, 0))
    c2.day(days[i], "pass_candidate", up=up, down=down,
           next_trading_day=days[i + 1])
p(f"SCENARIO_A2 quota_short day20 consecutive={c2.consecutive} "
  f"quota_total={c2.up+c2.down} unlocked={int(c2.unlocked)}")
check(c2.consecutive == 20 and not c2.unlocked, "A2_day20_quota2_still_locked")
p(c2.day(days[20], "pass_candidate", up=1, next_trading_day=days[21]))
check(c2.consecutive == 21 and c2.unlocked
      and c2.unlock_effective == days[21], "A2_day21_quota_met_unlock_extend")

# 场景B 缺失日: 5pass -> 非交易日不打断 -> 缺失清零 -> 再pass从1计
p("SCENARIO_B missing_day_clears synthetic_trading_days=weekdays_only")
c3 = Counter()
for i in range(3):
    p(c3.day(days[i], "pass_candidate", up=1 if i == 1 else 0))
p(c3.day("2026-12-19", "non_trading"))  # 周六合成非交易日, 不打断
for i in range(3, 5):
    p(c3.day(days[i], "pass_candidate"))
check(c3.consecutive == 5, "B_non_trading_no_break_consecutive5")
p(c3.day(days[5], "missing"))
check(c3.consecutive == 0 and c3.up == 0 and c3.down == 0 and not c3.unlocked,
      "B_missing_clears_counter_and_quota")
p(c3.day(days[6], "pass_candidate"))
check(c3.consecutive == 1, "B_after_missing_restart_from1_not6")
# B2 覆盖不达标等同缺失清零 (3100/3191=0.9715 <0.999)
for i in range(3):
    c3.day(days[7 + i], "pass_candidate")
p(c3.day(days[10], "pass_candidate", covered_n=3100))
check(c3.consecutive == 0, "B2_coverage_3100of3191_clears")
# B3 对照pending不增计数不解锁
c3.day(days[11], "pass_candidate")
p(c3.day(days[12], "pending_compare"))
check(c3.consecutive == 1 and not c3.unlocked,
      "B3_pending_compare_no_increment")
p(f"SCENARIO_B_RESULT clears={c3.clears} consecutive={c3.consecutive} unlocked=0")

# 场景C mismatch日: 19pass后mismatch=1清零; 解锁后复核mismatch撤销
p("SCENARIO_C mismatch_day_clears_and_revokes synthetic_trading_days=weekdays_only")
c4 = Counter()
for i in range(19):
    up, down = changes.get(i, (0, 0))
    c4.day(days[i], "pass_candidate", up=up, down=down)
p(f"SCENARIO_C_PRE consecutive={c4.consecutive} quota_up={c4.up} "
  f"quota_down={c4.down} unlocked={int(c4.unlocked)}")
p(c4.day(days[19], "pass_candidate", mismatch=1))
check(c4.consecutive == 0 and c4.up == 0 and not c4.unlocked,
      "C_mismatch1_at_day20_clears_no_unlock")
c5 = Counter()
for i in range(20):
    up, down = changes.get(i, (0, 0))
    c5.day(days[i], "pass_candidate", up=up, down=down,
           next_trading_day=days[i + 1])
check(c5.unlocked, "C_pre_unlock_for_revoke_test")
p(c5.day(days[20], "pass_candidate", mismatch=2))
check(c5.consecutive == 0 and not c5.unlocked,
      "C_post_unlock_mismatch_revokes_and_clears")
# C2 unexplained / only_baostock超限同样清零
c6 = Counter()
c6.day(days[0], "pass_candidate")
p(c6.day(days[1], "pass_candidate", unexplained=1))
check(c6.consecutive == 0, "C2_unexplained1_clears")
c6.day(days[2], "pass_candidate")
p(c6.day(days[3], "pass_candidate", only_baostock=4))  # 4>0.1%*3191=3.191
check(c6.consecutive == 0, "C2_only_baostock4_clears")
p(f"SCENARIO_C_RESULT clears_C={c4.clears} clears_revoke={c5.clears} "
  f"clears_C2={c6.clears} unlocked=0")

p("NOTE 干跑合成交易日仅跳周末未建模节假日; 变更配额为模拟注入非实测; "
  "baostock未装同日对照未开始; 值班任务未实际启用/未调度; 不抓取不下单")
p(f"SUMMARY snapshot_rows={uni} name_has_ST1={st1} scenarios=3 "
  f"asserts_passed={asserts} fetch_performed=0 signal_enabled=0 "
  f"duty_job_enabled=0 consecutive_pass_real=0 formal_pass=0")
p("formal_pass=0")
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"WROTE {OUT}")
