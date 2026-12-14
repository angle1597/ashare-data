#!/usr/bin/env python3
"""2902 2896校验器接入纸面流程：对现存纸面行全量跑一遍，只清单不改历史行。

唯一口径与校验器逐字复用2896 (~/workspace/helper2896_2900/2896_纸面口径修复/run.py
的 validate())，本脚本只做字段映射与补充检查，不改2896规则。
现存纸面行来源（只读转录）：
 - 2886 PAPER表17行 (~/workspace/helper2886_2890/2886_纸面跟踪日志与回/run.py):
   63/340信号2026-12-08共3行 + 2685对账13行 + 2685正式强制票1行。
 - 2685本地results.json交叉核对13行 entry_open (含3行null)。
 - 947对账csv 13个SIGNAL与2685同批信号（重复来源，不重复计数，仅核对）。
 - 63日志页: cold_2026-12-09.json池=0 (helper861本地缓存副本)；
   cold_2026-12-08/10/11/14.json仓库404 (2886记录；12-08另有helper861缓存404佐证)。
范围外（不以冷门62口径误判）：helper763/paper_log.csv为W4策略日志1191行，
正式强制票sz002197为09:32强制规则，均单列不入冷门校验计数。
映射原则：原行没有的v2字段(pool_snapshot_id/data_asof/caliber_version/seed等)
一律留None不补造，校验器V5据此报MISSING_FIELD（旧行遗留缺口，非数值错误）。
池快照仅录入来源明示者；未明示日期V1不可判，记UNVERIFIED不记错误。
"""
import csv, importlib.util, json, pathlib, collections
HERE = pathlib.Path(__file__).parent
WS = HERE.parents[1]

spec = importlib.util.spec_from_file_location(
    "v2896", WS / "helper2896_2900/2896_纸面口径修复/run.py")
v2896 = importlib.util.module_from_spec(spec); spec.loader.exec_module(v2896)
validate = v2896.validate

# (source, signal, code, entry_date, entry_price, price_kind, planned_exit, note)
# 逐字转录自2886 run.py PAPER表
PAPER = [
 ("63/340","2026-12-08","sz001234","2026-12-09",19.72,"T+1close","2026-12-23","eps0.4494 selected"),
 ("63/340","2026-12-08","sz002999","2026-12-09",5.11,"T+1close","2026-12-23","eps0.1744 selected"),
 ("340","2026-12-08","sh603900",None,None,"excluded_eps",None,"eps-0.0393 excluded no-backfill"),
 ("2685","2026-12-03","sz001234","2026-12-04",20.23,"next_open",None,"recon pool-all-take"),
 ("2685","2026-12-03","sz002942","2026-12-04",14.15,"next_open",None,"recon"),
 ("2685","2026-12-08","sz001234","2026-12-09",20.00,"next_open",None,"recon; same signal as 63 row1"),
 ("2685","2026-12-09","sh603900","2026-12-10",4.86,"next_open",None,"recon; eps-excluded name on 12-08"),
 ("2685","2026-12-09","sz001234","2026-12-10",19.75,"next_open",None,"recon"),
 ("2685","2026-12-09","sz002999","2026-12-10",5.13,"next_open",None,"recon"),
 ("2685","2026-12-10","sh603378","2026-12-11",3.60,"next_open",None,"recon"),
 ("2685","2026-12-10","sz002743","2026-12-11",3.53,"next_open",None,"recon"),
 ("2685","2026-12-10","sz002816","2026-12-11",14.65,"next_open",None,"recon"),
 ("2685","2026-12-11","sh603378","2026-12-14",3.58,"next_open",None,"recon; entry_open null in results.json"),
 ("2685","2026-12-11","sz001234","2026-12-14",20.53,"next_open",None,"recon"),
 ("2685","2026-12-11","sz002743","2026-12-14",3.60,"next_open",None,"recon; entry_open null in results.json"),
 ("2685","2026-12-11","sz002816","2026-12-14",14.82,"next_open",None,"recon; entry_open null in results.json"),
 ("2685formal","2026-12-11","sz002197","2026-12-11",10.60,"same_day_open_forced",None,"forced top10d pick, NOT cold pool"),
]
NEXT_TD = {"2026-12-03":"2026-12-04","2026-12-08":"2026-12-09","2026-12-09":"2026-12-10",
           "2026-12-10":"2026-12-11","2026-12-11":"2026-12-14"}  # 由纸面行入场日反推，交易日历本身未核实
TYPE_MAP = {"T+1close":"close","next_open":"open","excluded_eps":"excluded_eps",
            "same_day_open_forced":"open"}

def adapt(p):
    src, sig, code, ent, px, kind, exit_, note = p
    return dict(strategy_id="forced0932" if src == "2685formal" else "cold62",
                source=src, signal_date=sig, code=code, entry_date=ent,
                entry_price=px, entry_price_type=TYPE_MAP[kind], price_kind_raw=kind,
                next_trading_day=NEXT_TD.get(sig), planned_exit_date=exit_, note=note,
                pool_snapshot_id=None, data_asof=None, caliber_version=None, seed=None,
                eps_filter_version=None,
                status="filtered_eps" if kind == "excluded_eps" else "open")

rows_all = [adapt(p) for p in PAPER]
cold = [r for r in rows_all if r["strategy_id"] == "cold62"]
formal = [r for r in rows_all if r["strategy_id"] != "cold62"]

# 来源明示的池快照（2886池构成对照/63日志/2685同日行）；未明示不录
POOLS = {
 ("engine","2026-12-02"): dict(codes=["sz001234","sz002942"], elig_n=None, gate="closed"),
 ("engine","2026-12-03"): dict(codes=["sz001223","sz001234","sz002999"], elig_n=None, gate="open"),
 ("engine","2026-12-08"): dict(codes=["sh603900","sz001234","sz002999"], elig_n=2822, gate="open"),
 ("63","2026-12-09"):     dict(codes=[], elig_n=2814, gate="open"),
 ("2685","2026-12-09"):   dict(codes=["sh603900","sz001234","sz002999"], elig_n=None, gate=None),
}

raw_errs = validate(cold, POOLS)   # 2896校验器原样全量跑冷门16行

# ---- 裁定层：区分真错误 / 旧行遗留缺口 / 预期拒绝 / 不可判 ----
# excluded_eps行是候选层过滤行、无入场，ENTRY_PRICE_TYPE对其不适用 -> 剔除并说明
adjudicated, expected = [], []
for c, d in raw_errs:
    if c == "ENTRY_PRICE_TYPE" and "sh603900" in d and "excluded_eps" in d:
        expected.append((c, d + "  [裁定:候选层eps过滤行无入场,不适用入场价类型,非错误]"))
    elif c == "DUPLICATE_ROW":
        expected.append((c, d + "  [裁定:63与2685同笔双来源合并喂入的预期拒绝,应入对账表]"))
    else:
        adjudicated.append((c, d))

# ---- 补充检查（2896口径表有、validate()未覆盖项，逐项标注） ----
supp = []
for r in cold:
    rid = f"{r['source']} {r['signal_date']} {r['code']}"
    if r["seed"] is None:
        supp.append(("SLOT_SEED_MISSING", rid, "期望 K=1且seed入账", "实际 无seed(63为8槽/2685池全取,槽位不可对账)"))
    if r["caliber_version"] is None:
        supp.append(("CALIBER_VERSION_MISSING", rid, "期望 caliber_version=v2-2896或旧口径标", "实际 无版本字段"))
    if r["eps_filter_version"] is None:
        supp.append(("EPS_VERSION_MISSING", rid, "期望 eps_filter_version+eps_value/asof或明示无eps层", "实际 无eps版本字段"))
    if r["planned_exit_date"] is None and r["status"] != "filtered_eps":
        supp.append(("PLANNED_EXIT_MISSING", rid, "期望 planned_exit_date=入场+10交易日", "实际 未记录"))
    # V1不可判：信号日无明示池快照（12-10/12-11面板外）
    if (r["source"], r["signal_date"]) not in POOLS and ("engine", r["signal_date"]) not in POOLS:
        supp.append(("UNVERIFIED_POOL", rid, "期望 信号日池快照可核V1", "实际 无明示池快照/冻结面板外,未核实"))

# 2685 results.json entry_open null核对（只读）
j2685 = json.loads((WS / "helper2685/results.json").read_text())
null_rows = [(x["signal"], x["sym"]) for x in j2685["recon_rows"] if x["entry_open"] is None]
for sig, sym in null_rows:
    supp.append(("ENTRY_PRICE_NULL_IN_JSON", f"2685 {sig} {sym}",
                 "期望 entry_open有值", "实际 results.json为null(报告给值,两处不一致)"))
# 心跳缺页（2886记录404；12-08有helper861缓存佐证，其余页本地无缓存未核实）
for d in ("2026-12-08", "2026-12-10", "2026-12-11", "2026-12-14"):
    supp.append(("HEARTBEAT_MISSING", f"63 cold_{d}.json",
                 "期望 每日心跳行(空池显式一行)", "实际 仓库404缺页(2886记录),缺页!=空池"))

# 947重复来源核对（只读，不重复计数）
with open(WS / "helper947/paper_log_recon_20261201_1211.csv") as f:
    r947 = [x for x in csv.DictReader(f) if x["row_type"] == "SIGNAL"]
keys947 = sorted((x["signal_date"], x["sym"]) for x in r947)
keys2685 = sorted((x["signal"], x["sym"]) for x in j2685["recon_rows"])
w4_lines = sum(1 for _ in open(WS / "helper763/paper_log.csv")) - 1

def counts(errs):
    return dict(sorted(collections.Counter(c for c, _ in errs).items()))

print(f"ROWS total={len(rows_all)} cold62={len(cold)} formal_forced={len(formal)} "
      f"(formal sz002197非冷门池,单列不入冷门计数)")
print(f"XCHECK 947_SIGNAL={len(r947)} keys_match_2685={keys947 == keys2685} (重复来源不重复计数)")
print(f"XCHECK 2685_recon={len(j2685['recon_rows'])} entry_open_null={null_rows} "
      f"realized_closed={j2685['realized_closed_trades']}")
print(f"OUT_OF_SCOPE helper763_W4_paper_log_rows={w4_lines} (W4口径,未以冷门62校验器误判)")
print(f"\nRAW_VALIDATOR_2896 errors={len(raw_errs)} counts={counts(raw_errs)}")
for c, d in raw_errs: print(" ", c, d)
print(f"\nADJUDICATED errors={len(adjudicated)} counts={counts(adjudicated)}")
for c, d in adjudicated: print(" ", c, d)
print(f"\nEXPECTED_REJECTIONS n={len(expected)}")
for c, d in expected: print(" ", c, d)
print(f"\nSUPPLEMENTARY n={len(supp)} counts={counts([(c, '') for c, *_ in supp])}")
for c, rid, exp, act in supp: print(f"  {c} {rid} | {exp} | {act}")

# 逐行汇总（裁定错误+补充，按行标识归集；池级错误单列）
per_row = collections.defaultdict(list)
import re
_rr = collections.Counter()
def _assign(c, cands):
    """同键多行时按出现次序轮转归属，避免全记到首行。"""
    if not cands:
        per_row["POOL_LEVEL"].append(c); return
    k = (c, tuple(id(x) for x in cands))
    r = cands[_rr[k] % len(cands)]; _rr[k] += 1
    per_row[f"{r['source']} {r['signal_date']} {r['code']}"].append(c)
for c, d in adjudicated:
    if c == "MISSING_FIELD":
        m = re.search(r"\('cold62', '([\d-]+)', '(\w+)'\) (\w+)", d)
        _assign(c, [r for r in cold if r["signal_date"] == m.group(1) and r["code"] == m.group(2)])
    elif c == "ENTRY_PRICE_TYPE":
        m = re.match(r"(\S+) (\w+) entry ([\d-]+)", d)
        _assign(c, [r for r in cold if r["source"] == m.group(1) and r["code"] == m.group(2)
                    and r["entry_date"] == m.group(3)])
    elif c == "SIGNAL_DATE_MISMATCH":
        m = re.match(r"(\S+) ([\d-]+) (\w+)", d)
        _assign(c, [r for r in cold if r["source"] == m.group(1) and r["signal_date"] == m.group(2)
                    and r["code"] == m.group(3)])
    elif c == "ENTRY_PRICE_CONFLICT":
        m = re.search(r"\('([\d-]+)', '(\w+)', '([\d-]+)'\)", d)
        for r in cold:  # 同笔双来源共享一条
            if (r["signal_date"], r["code"], r["entry_date"]) == m.groups():
                per_row[f"{r['source']} {r['signal_date']} {r['code']}"].append(c + "(共享)")
    else:
        per_row["POOL_LEVEL"].append(c)
for c, rid, *_ in supp:
    if "cold_" not in rid: per_row[rid].append(c)
print("\nPER_ROW_SUMMARY")
for r in cold:
    rid = f"{r['source']} {r['signal_date']} {r['code']}"
    print(f"  {rid} entry={r['entry_date']}/{r['entry_price']}/{r['price_kind_raw']} "
          f"issues={per_row.get(rid, [])}")
print(f"  POOL_LEVEL issues={per_row.get('POOL_LEVEL', [])}")

checks = {
 "rows_17_cold16_formal1": len(rows_all) == 17 and len(cold) == 16 and len(formal) == 1,
 "signal_mismatch_sz002942": any(c == "SIGNAL_DATE_MISMATCH" and "sz002942" in d for c, d in adjudicated),
 "pool_conflict_1209": any(c == "POOL_CONFLICT" and "2026-12-09" in d for c, d in adjudicated),
 "entry_price_conflict_140": any(c == "ENTRY_PRICE_CONFLICT" and "-1.40%" in d for c, d in adjudicated),
 "entry_open_type_13": counts(adjudicated).get("ENTRY_PRICE_TYPE") == 13,
 "xcheck_947_2685": keys947 == keys2685,
}
print("\nCHECKS", json.dumps(checks))
assert all(checks.values()), "2902 checks failed"
res = dict(item=2902, formal_pass=0,
           rows=dict(total=len(rows_all), cold62=len(cold), formal_forced=len(formal)),
           raw_errors=[{"code": c, "detail": d} for c, d in raw_errs],
           raw_counts=counts(raw_errs),
           adjudicated_errors=[{"code": c, "detail": d} for c, d in adjudicated],
           adjudicated_counts=counts(adjudicated),
           expected_rejections=[{"code": c, "detail": d} for c, d in expected],
           supplementary=[{"code": c, "row": rid, "expected": e, "actual": a} for c, rid, e, a in supp],
           supplementary_counts=counts([(c, "") for c, *_ in supp]),
           per_row={k: v for k, v in per_row.items()},
           xcheck=dict(recon947=len(r947), keys_match_2685=keys947 == keys2685,
                       entry_open_null=null_rows, realized_closed=j2685["realized_closed_trades"],
                       w4_out_of_scope_rows=w4_lines),
           checks=checks,
           unverified=["12-10/12-11信号日池/mask/elig/门(冻结面板外)",
                       "2685信号日错位真因", "12-09两日志孰对", "出场/实现收益(已平仓0笔)",
                       "cold_2026-12-10/11/14.json本地无缓存,404沿2886记录未独立核实",
                       "真实滑点与成交回填", "累计试验精确数"])
(HERE / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
print("formal_pass=0")
