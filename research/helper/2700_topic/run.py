#!/usr/bin/env python3
"""2700 明日(2026-12-15)09:32选池 fail-closed 预检:只预检,不出信号。
核:数据止日 / isST覆盖门(mask日=12-14, elig日=12-15盘前) /
正式信号出具条件 / 观察名单分离清单。承2682整日门、2687解除判据、2693公告重构。
"""
import csv, gzip, collections, pathlib
import numpy as np

HOME = pathlib.Path.home()
PANEL_CSV = HOME / "workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
PANEL_NPZ = HOME / "workspace/helper2679/cache_full5_v2_plus_20261209_20261214.npz"
TOMORROW, MASK_DAY = "2026-12-15", "2026-12-14"

# --- 1. 本地面板逐日覆盖(12-01起)与各字段止日 ---
per = collections.defaultdict(lambda: dict(rows=0, isst=0, isst1=0, amt=0, turn=0, close=0))
max_date = ""
with gzip.open(PANEL_CSV, "rt", newline="") as f:
    for r in csv.DictReader(f):
        d = r["date"]
        max_date = max(max_date, d)
        if d < "2026-12-01":
            continue
        s = per[d]; s["rows"] += 1
        if r["isST"].strip() != "":
            s["isst"] += 1; s["isst1"] += int(float(r["isST"]))
        if r["amount"].strip() != "": s["amt"] += 1
        if r["turnover"].strip() != "": s["turn"] += 1
        if r["close"].strip() != "": s["close"] += 1

print("== 数据止日(本地面板) ==")
print(f"panel_csv={PANEL_CSV.name} max_date={max_date}")
for d in sorted(per):
    s = per[d]
    print(f"{d} rows={s['rows']} close_nonnull={s['close']} isST_nonnull={s['isst']} "
          f"isST1={s['isst1']} amount_nonnull={s['amt']} turnover_nonnull={s['turn']} "
          f"isST_coverage={s['isst']/s['rows']:.4f}")
isst_known_max = max(d for d in per if per[d]["isst"] == per[d]["rows"])
amt_known_max = max(d for d in per if per[d]["amt"] > 0)
print(f"isST_full_coverage_last_day={isst_known_max} amount_nonzero_last_day={amt_known_max} "
      f"(amount从未100%:12-08为{per['2026-12-08']['amt']}/{per['2026-12-08']['rows']},个别行空)")

z = np.load(PANEL_NPZ, allow_pickle=True)
days = [str(x) for x in z["days"]]
print(f"panel_npz={PANEL_NPZ.name} shape={z['C'].shape} days {days[0]}..{days[-1]} "
      f"last4={days[-4:]} close_nonnull_last={int(np.isfinite(z['C'][-1]).sum())}")

# --- 2. isST覆盖门(2682: mask日或elig日覆盖<100% -> 正式池=[]+UNVERIFIED) ---
m = per[MASK_DAY]
mask_cov = m["isst"] / m["rows"]
print("\n== 明日09:32覆盖门 ==")
print(f"tomorrow={TOMORROW} mask_day={MASK_DAY} mask_isST_coverage={m['isst']}/{m['rows']}={mask_cov:.4f}")
print(f"elig_day={TOMORROW} 盘前当日isST未得(结构性,承2682两层时点) coverage=未核实/0(盘前)")
premarket = "PASS" if mask_cov == 1.0 else "HALT"
print(f"premarket_layer={premarket} (mask日覆盖{'=100%' if mask_cov==1 else '<100%即HALT'})")

# --- 3. 正式信号出具条件清单(逐项判) ---
conds = [
    ("C1 OHLCV止日>=mask日(12-14)", max_date >= MASK_DAY and days[-1] == MASK_DAY,
     f"csv止{max_date}/npz止{days[-1]}"),
    ("C2 mask日isST覆盖=100%(面板内known掩码)", mask_cov == 1.0,
     f"{m['isst']}/{m['rows']}={mask_cov:.4f};2693公告重构集141只可重构但未落盘入面板、未经主控裁定解除(2687路线2)"),
    ("C3 elig日(12-15)isST盘前可核", False,
     "盘前未得;002305自12-15撤销退市警示但继续其他警示,isST仍1(2693 PDF明示),名称*ST->ST不改变集成员"),
    ("C4 amount/turnover止日>=mask日(依赖amt/turn的规则)", amt_known_max >= MASK_DAY,
     f"amount有值止{amt_known_max}(且从未100%),12-09..14 amount/turnover_nonnull=0;公告路线补不了(2693)"),
    ("C5 整日门+漏斗打印已移植正式管线", False,
     "未核实:2682仅本地副本dry-run,正式管线移植状态本项未核(承2682边界)"),
    ("C6 观察名单与正式名单分离标注在位", True,
     "2682已写死OBSERVATION_ONLY_UNVERIFIED_NOT_A_SIGNAL;明日沿用,观察不得升级"),
]
print("\n== 正式信号出具条件 ==")
for name, ok, note in conds:
    print(f"{'PASS' if ok else 'FAIL'} {name} :: {note}")
formal_ok = all(ok for _, ok, _ in conds)
print(f"formal_signal_conditions_all_pass={formal_ok}")
print(f"formal_signal_issued=0 status={'READY' if formal_ok else 'UNVERIFIED_NO_FORMAL_SIGNAL'}")

# --- 4. 观察名单分离清单(承2682 12-14行,明日只对账) ---
print("\n== 观察名单分离清单(OBSERVATION_ONLY_UNVERIFIED_NOT_A_SIGNAL) ==")
print("formal_list_tomorrow=[] (预检判定,非信号)")
print("obs_placeholder_2026-12-14=[sh603378,sz001234,sz002743,sz002816] (未知当非ST,含漏检3只)")
print("obs_carry_2026-12-14=[sz001234] (沿用12-08 isST)")
print("leak3_never_formal=[sh603378,sz002743,sz002816]")
print("rules: 观察名单不计纸面收益/命中、不作信号、不升级;明日09:32应输出HALT/未核实对账行而非名单;")
print("       解除须2687路线1(baostock补拉过验收门)或路线2(公告重构落盘+差集闭环+主控裁定),且amount/turnover另行补齐后依赖amt/turn规则才开。")

# --- 断言 ---
assert max_date == "2026-12-14" and days[-1] == "2026-12-14"
assert per["2026-12-08"]["isst"] == per["2026-12-08"]["rows"] == 3192
assert all(per[d]["isst"] == 0 for d in ["2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14"])
assert mask_cov == 0.0 and premarket == "HALT" and not formal_ok
print("\nassertions=6/6 PASS trials=1 formal_pass=0")
