#!/usr/bin/env python3
"""1353 paper pre-open freeze checklist: verify 1350's 8 pending items
against 1345/1348/1350 reports, templates, dry-run ledgers, data-3y header
+ isST blanks, and helper981 engine definitions. Writes
freeze_checklist.csv. Paper only, no orders, no network, 0 new params."""
import os, csv, gzip, datetime, hashlib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-0557-1213")
D1345 = f"{BASE}/1345_paper-ledger-spec"
D1348 = f"{BASE}/1348_eps-paper-prereg"
D1350 = f"{BASE}/1350_paper-day1-dryrun"
ENG = os.path.expanduser("~/workspace/helper981/run.py")
D3Y = os.path.expanduser(
    "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
checks = []
def chk(name, cond, detail=""):
    checks.append((name, bool(cond)))
    print(f"CHECK1353 {name} {'PASS' if cond else 'FAIL'} {detail}")
    return cond

def read(p): return open(p, encoding="utf-8").read()
r1345, r1348, r1350 = (read(f"{D1345}/report.md"), read(f"{D1348}/report.md"),
                       read(f"{D1350}/report.md"))
o1350 = read(f"{D1350}/output.txt")
eng = read(ENG)
for tag, p in [("1345", f"{D1345}/report.md"), ("1348", f"{D1348}/report.md"),
               ("1350", f"{D1350}/report.md"), ("engine981", ENG)]:
    b = open(p, "rb").read()
    print(f"MANIFEST1353 {tag} {p} sha256={hashlib.sha256(b).hexdigest()} bytes={len(b)}")

# 1350 section 4 lists exactly 8 pending items
sec4 = r1350.split("## 4.")[1].split("## 未核实")[0]
items = [l for l in sec4.splitlines() if l[:2] in
         ("1.", "2.", "3.", "4.", "5.", "6.", "7.", "8.")]
chk("1350_pending_items_8", len(items) == 8, f"n={len(items)}")

# 1 rng_seed: 1345 suggests 0; engine uses default_rng(seed), panic seed=0
chk("seed_suggest0_1345", "rng_seed（建议0）" in r1345 or "建议0，待父级确认" in r1345)
chk("engine_default_rng", "rng=np.random.default_rng(seed)" in eng
    and "def run_panic(p,a,b,cost,seed=0" in eng)
a = int(np.random.default_rng(0).choice(20))
b = int(np.random.default_rng(0).choice(20))
chk("seed0_reproducible", a == b, f"choice20_first_draw={a} (demo only, not a pick)")
chk("w4_draw_even_single", "lst[int(rng.choice(len(lst)))]" in eng)
chk("cold_draw_only_if_overfull",
    "rng.choice(cl,len(free),replace=False)) if len(cl)>len(free)" in eng)

# 2 NAV base + EW: 1345/1348 suggest 2026-12-11 close = 1.0; engine mret def
chk("nav_base_suggest", "2026-12-11收盘=1.0" in r1345 and "2026-12-11收盘=1.0" in r1348)
chk("ew_engine_mret", "m_ = self.main & self.traded & ~self.bad" in eng
    and "mret = np.array([Rc[t,m_[t]].mean()" in eng
    and "Rc = np.where(self.bad,0.0,R)" in eng)

# 3 eps notional: engine fractional slots 1/K, no lots; W4 10000 lot formula
chk("eps_fractional_slots", "cap=np.full(K,1.0/K)" in eng and "K=8" in eng and "K=3" in eng)
chk("w4_notional_10000", "sh=int(10000//(px*100))*100" in eng
    and "f=sh*px/10000" in eng)
chk("sleeves_half", "两袖套各1/2" in r1345 and "袖套各半" in r1348)
chk("cost_at_exit_engine", "cap[j]*=(1+r-cost)" in eng
    and "cap*=(1+f*(r-cost))" in eng)

# engine definitions抄录 (1345 sec7 item2)
for nm, s in [("maskA", "self.maskA = elig & (pr>0.6) & (po<=0.2) & (pa<=0.2)"),
              ("above", "self.above = lvl>ma20"),
              ("rp60", "self.rp60 = (Cf-L60)/np.maximum(H60-L60,1e-12)"),
              ("panic_pool", "score=np.where(U,qr(p.r20[t])+qr(p.vr[t]),np.inf)")]:
    chk(f"engine_def_{nm}", s in eng, s)

# 4 isST placeholder: data-3y 2026-12-09..11 isST blank; 1350 placeholder flag
cnt = {}
with gzip.open(D3Y, "rt", encoding="utf-8") as f:
    rd = csv.DictReader(f)
    hdr3y = rd.fieldnames
    for row in rd:
        if row["date"] >= "2026-12-09":
            d = cnt.setdefault(row["date"], [0, 0])
            d[0] += 1; d[1] += (row["isST"] == "")
for d in sorted(cnt):
    print(f"ISST1353 date={d} rows={cnt[d][0]} isST_blank={cnt[d][1]}")
chk("isst_blank_1209_1211", len(cnt) == 3
    and all(v[0] == v[1] > 0 for v in cnt.values()))
daily_dry = read(f"{D1350}/ledger_daily_dryrun.csv")
chk("1350_placeholder_flag", "placeholder_st" in daily_dry
    and "isst_pit_status=placeholder" in r1350)
chk("1348_valid_day_rule", "data_status=ok且isst_pit_status=pit" in r1348)

# 5 name source: no name column in data-3y; dry-run signals name 0/21
chk("data3y_no_name_col", "name" not in hdr3y, f"cols={','.join(hdr3y)}")
with open(f"{D1350}/ledger_signals_dryrun.csv", encoding="utf-8") as f:
    sig = list(csv.DictReader(f))
chk("signals_name_blank", len(sig) == 21 and all(r["name"] == "" for r in sig),
    f"rows={len(sig)} name_filled={sum(r['name']!='' for r in sig)}")
chk("signals_date_is_signal_day", all(r["date"] == "2026-12-11" for r in sig))

# templates carry the fields the freeze values land in
for fn, need in [("template_daily.csv", ["combo_nav_close_cost050", "ew_nav_close",
                                         "w4_cum_events_since_20261214",
                                         "w4_cum_combo_trades_since_20261214"]),
                 ("template_trades.csv", ["rng_seed", "notional_capital", "lots",
                                          "shares", "fill_fraction_f",
                                          "discrimination_layer", "exit_due_date"]),
                 ("template_signals.csv", ["name", "pass_pit_nonst", "open_ratio"])]:
    with open(f"{D1345}/{fn}", encoding="utf-8") as f:
        hdr = next(csv.reader(f))
    chk(f"template_{fn}", all(c in hdr for c in need), f"fields={len(hdr)}")

# 6 data capture: Sina source documented in data-3y manifest, no isST/name there
man = read(os.path.expanduser("~/workspace/data-3y/manifest.md"))
chk("sina_source_documented", "getKLineData" in man and "isST / turnover" in man)
chk("1350_w4_candidates_20", "w4_candidates=20" in o1350 and "eps_candidates=1" in o1350
    and "panic_ndn=12" in o1350)

# 7 calendar: weekday arithmetic only; trading-day status unverified
wd = {d: datetime.date.fromisoformat(d).strftime("%a")
      for d in ("2026-12-11", "2026-12-14")}
print(f"CAL1353 {wd} trading_day_status=unverified")
chk("1214_is_monday", wd["2026-12-14"] == "Mon" and wd["2026-12-11"] == "Fri")

# 8 discrimination: eps preregistered in 1348; W4 dual layer, primary unset
chk("eps_prereg_1348", "240" in r1348 and "NAV050<0.90" in r1348 and "360" in r1348)
chk("w4_dual_layer_1345", "双记" in r1345 and "未写明按哪层计数" in r1345)
chk("w4_50_line", "满50笔" in r1345 and "净均值<0.005退役" in r1345)

ROWS = [
 # no, item, status, frozen_value_or_disposition, basis, unverified_residual
 (1, "rng_seed单值", "冻结", "rng_seed=0; eps冷门与W4各一条独立np.random.default_rng(0)流,按时间顺序消费;冷门仅候选>空槽时choice(cl,n_free,replace=False),W4每个有落带事件的入场日choice(len(lst))(含1只照引擎),恐慌确定性不抽签;写入每笔trades.rng_seed",
  "1345§4建议0;helper981 default_rng(seed)/run_panic seed=0/抽签条件原样", "无(选笔池=1350的eps过滤后候选,引擎run_cold本体只吃maskA,过滤在池外,照1350)"),
 (2, "净值基日与等权口径", "冻结", "基日2026-12-11收盘=1.0(eps/恐慌袖套、组合三档、W4三档、等权同基日);等权日收益=主板&traded&~bad(|R|>0.25记0)的Rc均值,不剔ST(照引擎mret),逐日连乘",
  "1345 P2/§3.1与1348 P2建议值;helper981 mret/Rc定义原样", "基日为占位isST日,等权成分含占位风险;官方preclose缺失未核实"),
 (3, "eps本金/整手/槽位权重", "冻结(分数口径)", "无名义本金:袖套各1/2,冷门8槽各1/8、恐慌3槽各1/3的袖套分数(cap初值1/K,入场记entcap);trades.notional_capital记入场槽位cap分数,sleeve_weight_at_entry记当日袖套权重,lots/shares留空注fractional_no_lot,fill_fraction_f=1,contribution=袖套权重*槽位分数*net;W4名义10000元整手f=sh*px/10000照引擎;成本离场时一次性扣,入场日MTM不含成本(三档首日相等属预期,notes标注);月度再平衡首个交易日前收盘调回各半,tau*c扣成本",
  "helper981 cap/entcap/W4整手/成本时点原样;1345§1.1袖套各半+combine_k再平衡", "分数口径不含整手/最小单位摩擦,真实可成交性未核实"),
 (4, "真实isST补数与占位处置", "处置冻结/真值未核实", "2026-12-09..11及补数前信号照记,data_status=placeholder_st/isst_pit_status=placeholder,pass_pit_nonst为占位产物逐行notes标;占位日不计1348的120/240/360有效日;真值补齐后追加correction行不改原行,候选若为ST则该笔counts_toward_discrimination改0并在更正行重述NAV口径",
  "1345§5占位/更正规则;1348§4有效日规则;data-3y三日isST全空实测", "真实isST值、补数渠道与时点未核实(403/429停手)"),
 (5, "name数据源", "冻结(正式留空)", "三模板name字段正式留空,code为唯一键,禁止按记忆填名;日后有可核数据源只以correction/notes回填,不改原行",
  "1350 signals name 0/21;data-3y无name列实测;面板无名称列(1350)", "名称本身未核实,留空不影响信号/判别"),
 (6, "12-14数据抓取安排", "流程冻结/源与执行人未核实", "须抓:09:25竞价后20只W4候选开盘价(落带判定)+收盘全主板OHLCV(eps入场/净值MTM/等权/nDN);快照命名source_snapshot=<源>_<YYYYMMDD>_<auction|close>_<HHMM>写入signals/trades/daily.data_source;开盘价缺失记no_open_price不判落带(不冒充带外),收盘缺失当日data_status=missing净值留空不前填;403/429停手记录不绕过",
  "1345§2逐日流程/§5缺失规则;data-3y manifest新浪日线源与限速先例", "竞价开盘价数据源、收盘抓取执行人与时点未核实,开盘前须父级落实"),
 (7, "交易日历", "计数口径冻结/日历未核实", "2026-12-14为周一(历法实测);是否交易日以当日实际行情数据为准:is_trading_day与daily行只在有数据日记,eps持10日/W4次日均按台账实际交易日计数,exit_due_date在日历确认前留空+notes写entry+10trading_days,确认后以correction补,不预填猜测日期",
  "1350周一假设标注;1345非交易日不记行/漏记补记规则", "2026-12-14及后续假期表未核实"),
 (8, "W4计数层与eps判别线", "eps冻结/W4主层未核实", "eps照1348:240有效日主判定,退役NAV050<0.90或vsEW<0.95或回撤<-0.30或NAV100<0.85,维持四线+活动量,灰区延长一次至360;W4事件层与组合层双累计双报,满50笔净均值<0.005退役/>=0.01且周t>2维持,灰区默认继续观察;主判定层未定前不宣称退役/维持",
  "1348预注册全文;1345§6.1双层+灰区默认", "W4主判定层(事件/组合)与灰区终局未核实,待父级在满50笔前定"),
]
with open(f"{HERE}/freeze_checklist.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["no", "item", "status", "frozen_value_or_disposition",
                "basis", "unverified_residual", "effective"])
    for r in ROWS:
        w.writerow([*r, "2026-12-14开盘前"])
        print(f"FREEZE1353 no={r[0]} item={r[1]} status={r[2]}")
n_frozen = sum(r[2].startswith("冻结") for r in ROWS)
print(f"SUMMARY1353 items=8 fully_frozen={n_frozen} partial_or_unverified={8-n_frozen} "
      f"checks={sum(c for _, c in checks)}/{len(checks)} "
      f"eps_cand=1(sz001234) panic_ndn=12 w4_cand=20 name_filled=0/21")
assert all(c for _, c in checks), [n for n, c in checks if not c]
print("DONE1353")
