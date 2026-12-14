#!/usr/bin/env python3
"""2846 验收器漏洞修复版草案 + 负例复测 (自包含, 合成夹具临时测后删).

基于 2824 六项 fail-closed 验收逻辑, 不改六项判据数值
(|R|>0.25 剔除、锚点 |r-1|<0.001 占比=1.0、合格宇宙>=30/日、
provenance 六键等原样保留), 只新增三道守卫修 2843 三漏洞:
  G1 重复行: 原始行数 != 唯一 (date,symbol) 键数 -> FAIL
     (2824 用 dict 静默覆盖, 精确/冲突重复均 6/6 放行).
     挂 ITEM6 (过程/漏斗完整性), 证据打印 duplicate_keys.
  G2 turnover 上限: 百分数口径 turnover > TURNOVER_MAX_PCT -> ITEM2 FAIL
     (2824 只查有限且 >=0, turnover=10000 放行). 上限为新增守卫草案值,
     非改六项数值; 定稿前须核全量历史最大值 (本脚本未核, 见 report).
  G3 日期乱序: ext_fields.csv 行序日期非单调不减 -> FAIL, 挂 ITEM6
     (2824 按键取值+显式 sorted, 对行序不敏感).
合成夹具 (SYNTHETIC, 非真实补数) 写临时目录、测后删除, 不入交付目录;
不解除 BLOCKED, formal_pass 恒 0, 不联网, trials=0_new.
用法: python3 run.py   (任意 cwd; 输出打印并写同目录 output.txt)
退出码: 0=对照6/6且全部负例被拦截; 1=任一期望不符 (fail-closed 报漏洞).
"""
import copy, csv, json, math, os, sys, tempfile
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
SYN = "SYNTHETIC_FIXTURE_NOT_REAL_2846"
TURNOVER_MAX_PCT = 100.0  # 新增守卫草案值: 百分数口径名义上限, 非六项原判据
COLS = ["date", "symbol", "isST", "isST_source", "amount", "amount_source",
        "turnover", "turnover_source", "cf", "cf_source",
        "close_bs", "close_bs_source"]
EXT_DATES = ["2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14"]
N_SYM = 40


def num(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def validate(rows, prov, anchor_isst, anchor_cf, anchor_cbs, liqa):
    """修复版六项校验. rows=ext_fields 原始行序 list[dict] (不预折叠).
    返回 (results{1..6:bool}, evidence_lines, guard dict)."""
    ev = []
    # ---- 新增守卫 G1/G3: 结构完整性 (挂 ITEM6) ----
    keys = [(r.get("date", ""), r.get("symbol", "")) for r in rows]
    uniq = {}
    dup_keys = 0
    for k, r in zip(keys, rows):
        if k in uniq:
            dup_keys += 1  # 不静默覆盖: 计数并保留首行, 守卫直接 FAIL
        else:
            uniq[k] = r
    dates_seq = [d for d, _ in keys]
    order_violations = sum(1 for a, b in zip(dates_seq, dates_seq[1:]) if b < a)
    guard = {"raw_rows": len(rows), "unique_keys": len(uniq),
             "duplicate_keys": dup_keys, "date_order_violations": order_violations,
             "turnover_max_pct": TURNOVER_MAX_PCT}
    struct_ok = dup_keys == 0 and order_violations == 0

    ext_keys = sorted(uniq)
    ext_dates = sorted({d for d, _ in ext_keys})
    n_ext = len(ext_keys)
    results = {}

    def get(d, s, field, src_field):
        r = uniq.get((d, s), {})
        if r.get(field, "") not in ("", None):
            return r[field], bool(str(r.get(src_field, "")).strip())
        return None, False

    # ---- ITEM1 isST (2824 原判据) ----
    ok = src_ok = isst1 = changed = changed_src = 0
    for d, s in ext_keys:
        v, has_src = get(d, s, "isST", "isST_source")
        if v is not None and str(v).strip().lower() in ("0", "1", "0.0", "1.0", "true", "false"):
            ok += 1
            is1 = str(v).strip().lower() in ("1", "1.0", "true")
            isst1 += is1
            src_ok += bool(has_src)
            a = anchor_isst.get(s, "")
            if a in ("0", "1") and is1 != (a == "1"):
                changed += 1
                changed_src += bool(has_src)
    results[1] = n_ext > 0 and ok == n_ext and src_ok == n_ext and changed == changed_src
    ev.append(f"ITEM1 isST {'PASS' if results[1] else 'FAIL'} evidence: ext_rows={n_ext} "
              f"isST_valid={ok} isST_with_source={src_ok} isST1={isst1} "
              f"changed_vs_anchor={changed} changed_with_source={changed_src}")

    # ---- ITEM2 amount/turnover (2824 原判据 + G2 turnover 上限守卫) ----
    amt_ok = amt_src = turn_ok = turn_src = turn_over_cap = 0
    for d, s in ext_keys:
        v, has_src = get(d, s, "amount", "amount_source")
        nv = num(v)
        if nv is not None and nv >= 0:
            amt_ok += 1
            amt_src += bool(has_src)
        v, has_src = get(d, s, "turnover", "turnover_source")
        nv = num(v)
        if nv is not None and nv > TURNOVER_MAX_PCT:
            turn_over_cap += 1
        if nv is not None and 0 <= nv <= TURNOVER_MAX_PCT:
            turn_ok += 1
            turn_src += bool(has_src)
    results[2] = (n_ext > 0 and amt_ok == amt_src == n_ext
                  and turn_ok == turn_src == n_ext)
    ev.append(f"ITEM2 amount_turnover {'PASS' if results[2] else 'FAIL'} evidence: "
              f"ext_rows={n_ext} amount_valid={amt_ok} amount_missing={n_ext - amt_ok} "
              f"turnover_valid={turn_ok} turnover_missing_or_over_cap={n_ext - turn_ok} "
              f"turnover_over_cap={turn_over_cap} turnover_max_pct={TURNOVER_MAX_PCT}")

    # ---- ITEM3 Cf (2824 原判据) ----
    cf, cf_ok, cf_src = {}, 0, 0
    for d, s in ext_keys:
        v, has_src = get(d, s, "cf", "cf_source")
        nv = num(v)
        if nv is not None and nv > 0:
            cf[(d, s)] = nv
            cf_ok += 1
            cf_src += bool(has_src)
    ratios = [anchor_cf[s] / anchor_cbs[s] for s in anchor_cf
              if s in anchor_cbs and anchor_cbs[s] > 0]
    anchor_share = (sum(1 for r in ratios if abs(r - 1) < 0.001) / len(ratios)
                    if ratios else None)
    anchor_ok = bool(ratios) and anchor_share == 1.0
    results[3] = n_ext > 0 and cf_ok == cf_src == n_ext and anchor_ok
    ev.append(f"ITEM3 Cf {'PASS' if results[3] else 'FAIL'} evidence: ext_rows={n_ext} "
              f"cf_valid={cf_ok} cf_with_source={cf_src} "
              f"anchor_C_over_close_bs_n={len(ratios)} anchor_share_|r-1|<0.001={anchor_share}")

    # ---- ITEM4 valid (2824 原判据: finite(C) & |R|<=0.25) ----
    computable = bad = valid_n = no_prev = 0
    if cf_ok == n_ext and n_ext > 0:
        by_sym = defaultdict(list)
        for (d, s), v in cf.items():
            by_sym[s].append((d, v))
        for s, lst in by_sym.items():
            prev = anchor_cf.get(s)
            for d, v in sorted(lst):
                if prev is not None and prev > 0:
                    computable += 1
                    if abs(v / prev - 1) > 0.25:
                        bad += 1
                    else:
                        valid_n += 1
                else:
                    no_prev += 1
                    valid_n += 1
                prev = v
    results[4] = n_ext > 0 and cf_ok == n_ext and valid_n + bad == n_ext
    ev.append(f"ITEM4 valid {'PASS' if results[4] else 'FAIL'} evidence: ext_rows={n_ext} "
              f"cf_chain_computable={computable} no_prev_cf={no_prev} "
              f"bad_|R|>0.25={bad} valid={valid_n}")

    # ---- ITEM5 close_bs + 合格宇宙>=30/日 (2824 原判据) ----
    cbs, cbs_ok, cbs_src = {}, 0, 0
    for d, s in ext_keys:
        v, has_src = get(d, s, "close_bs", "close_bs_source")
        nv = num(v)
        if nv is not None and nv > 0:
            cbs[(d, s)] = nv
            cbs_ok += 1
            cbs_src += bool(has_src)
    universe = {}
    if results[1] and results[3] and results[4] and cbs_ok == cbs_src == n_ext > 0:
        prev_cbs, prev_cf = dict(anchor_cbs), dict(anchor_cf)
        for d in ext_dates:
            cnt = 0
            syms_d = [s for dd, s in ext_keys if dd == d]
            for s in syms_d:
                v, _ = get(d, s, "isST", "isST_source")
                is1 = str(v).strip().lower() in ("1", "1.0", "true")
                cfv, pcbs, pcf = cf.get((d, s)), prev_cbs.get(s), prev_cf.get(s)
                lv = liqa.get(s)
                cap = pcbs * lv if (pcbs and lv) else None
                r_ok = pcf is None or pcf <= 0 or abs(cfv / pcf - 1) <= 0.25
                if (not is1) and cfv is not None and cfv >= 3 and r_ok \
                        and cap is not None and math.isfinite(cap) and cap > 0:
                    cnt += 1
            universe[d] = cnt
            for s in syms_d:
                if (d, s) in cbs:
                    prev_cbs[s] = cbs[(d, s)]
                if (d, s) in cf:
                    prev_cf[s] = cf[(d, s)]
    results[5] = (n_ext > 0 and cbs_ok == cbs_src == n_ext and bool(universe)
                  and all(v >= 30 for v in universe.values()))
    ev.append(f"ITEM5 close_bs_universe {'PASS' if results[5] else 'FAIL'} evidence: "
              f"ext_rows={n_ext} close_bs_valid={cbs_ok} close_bs_with_source={cbs_src} "
              f"eligible_universe_per_date={universe if universe else '不可构建'}")

    # ---- ITEM6 过程 (2824 原判据 provenance 六键 + G1/G3 结构守卫) ----
    p = prov or {}
    checks = {
        "funnel_nonempty_dict": isinstance(p.get("funnel"), dict) and bool(p["funnel"]),
        "sources": bool(p.get("sources")),
        "fetched_at": bool(p.get("fetched_at")),
        "http_403_429_record": bool(p.get("http_403_429_record")),
        "no_new_data_no_commit": p.get("no_new_data_no_commit") is True,
        "blocked_rows_not_formal": p.get("blocked_rows_not_formal") is True,
    }
    results[6] = all(checks.values()) and struct_ok
    ev.append(f"ITEM6 process {'PASS' if results[6] else 'FAIL'} evidence: "
              f"provenance_checks={checks} raw_rows={guard['raw_rows']} "
              f"unique_keys={guard['unique_keys']} duplicate_keys={dup_keys} "
              f"date_order_violations={order_violations}")
    return results, ev, guard


def build_base():
    """合成全覆盖夹具: N_SYM 股 x 4 延段日, 应 6/6. 非真实补数."""
    syms = [f"SYN{i:06d}" for i in range(1, N_SYM + 1)]
    anchor_isst = {s: ("1" if i < 2 else "0") for i, s in enumerate(syms)}
    anchor_cf = {s: 10.0 for s in syms}
    anchor_cbs = {s: 10.0 for s in syms}
    liqa = {s: 1e8 for s in syms}
    rows = []
    for di, d in enumerate(EXT_DATES):
        for s in syms:
            close = 10.0 + 0.01 * di
            rows.append({"date": d, "symbol": s, "isST": anchor_isst[s],
                         "isST_source": SYN, "amount": 1e7, "amount_source": SYN,
                         "turnover": 1.35, "turnover_source": SYN,
                         "cf": close, "cf_source": SYN,
                         "close_bs": close, "close_bs_source": SYN})
    prov = {"funnel": {"synthetic_rows": len(rows), "note": SYN},
            "sources": [SYN], "fetched_at": SYN,
            "http_403_429_record": "none_synthetic_fixture_no_network",
            "no_new_data_no_commit": True, "blocked_rows_not_formal": True}
    return rows, prov, anchor_isst, anchor_cf, anchor_cbs, liqa


def run_case(label, rows, prov, ctx):
    """夹具写临时目录 -> 按原始行序读回 -> 校验 -> 删临时目录."""
    with tempfile.TemporaryDirectory(prefix=f"2846_{label}_") as td:
        with open(os.path.join(td, "ext_fields.csv"), "w", newline="",
                  encoding="utf-8") as f:
            wr = csv.DictWriter(f, fieldnames=COLS)
            wr.writeheader()
            wr.writerows(rows)
        with open(os.path.join(td, "provenance.json"), "w", encoding="utf-8") as f:
            json.dump(prov, f, ensure_ascii=False)
        with open(os.path.join(td, "ext_fields.csv"), encoding="utf-8") as f:
            read_rows = list(csv.DictReader(f))
        with open(os.path.join(td, "provenance.json"), encoding="utf-8") as f:
            read_prov = json.load(f)
        td_path = td
    deleted = not os.path.exists(td_path)
    results, ev, guard = validate(read_rows, read_prov, *ctx)
    passed = sum(results.values())
    fail_items = sorted(n for n, v in results.items() if not v)
    lines = [f"--- CASE {label} rows_written={len(rows)} raw_rows={guard['raw_rows']} "
             f"unique_keys={guard['unique_keys']} duplicate_keys={guard['duplicate_keys']} "
             f"date_order_violations={guard['date_order_violations']} "
             f"items_pass={passed}/6 fail_items={fail_items} temp_deleted={int(deleted)}"]
    lines += [f"    {x}" for x in ev]
    return {"label": label, "passed": passed, "fail_items": fail_items,
            "guard": guard, "deleted": deleted, "lines": lines}


def main():
    out = []
    base_rows, base_prov, *ctx = build_base()
    out.append(f"BASE synthetic_rows={len(base_rows)} n_sym={N_SYM} ext_dates={EXT_DATES} "
               f"turnover_max_pct={TURNOVER_MAX_PCT} synthetic_not_real_supplement=1 "
               f"validator=2846_fixed_draft_based_on_2824")
    cases = []

    def add(label, rows, expect_pass, primary_fail=None):
        r = run_case(label, rows, copy.deepcopy(base_prov), ctx)
        out.extend(r["lines"])
        if expect_pass:
            ok = r["passed"] == 6 and not r["fail_items"]
            intercepted = None
        else:
            intercepted = int(r["passed"] < 6 and primary_fail in r["fail_items"])
            ok = bool(intercepted)
        r.update(expectation_met=int(ok), intercepted=intercepted,
                 primary_fail_item=primary_fail)
        out.append(f"    EXPECT {label}: "
                   f"{'6/6' if expect_pass else 'FAIL'} primary_fail_item={primary_fail} "
                   f"intercepted={intercepted} met={int(ok)}")
        cases.append(r)

    add("0_control", copy.deepcopy(base_rows), expect_pass=True)
    # G1a 精确重复: 首行副本紧邻插入 (隔离变量: 不引入乱序)
    rows = copy.deepcopy(base_rows)
    rows.insert(1, copy.deepcopy(base_rows[0]))
    add("1_duplicate_exact", rows, expect_pass=False, primary_fail=6)
    # G1b 冲突重复: 首行副本 amount 改 10 倍紧邻插入 (2843 静默覆盖例)
    rows = copy.deepcopy(base_rows)
    dup = copy.deepcopy(base_rows[0])
    dup["amount"] = float(dup["amount"]) * 10
    rows.insert(1, dup)
    add("1b_duplicate_conflict", rows, expect_pass=False, primary_fail=6)
    # G3 日期乱序: 全表逆序, 值不变 (同 2843)
    add("2_date_disorder", list(reversed(copy.deepcopy(base_rows))),
        expect_pass=False, primary_fail=6)
    # G2 turnover 越界: 1 行 turnover=10000 (同 2843)
    rows = copy.deepcopy(base_rows)
    rows[0]["turnover"] = 10000
    add("3_turnover_out_of_range", rows, expect_pass=False, primary_fail=2)

    no_fixture = not any(os.path.exists(os.path.join(HERE, n))
                         for n in ("ext_fields.csv", "provenance.json"))
    all_deleted = all(c["deleted"] for c in cases)
    tampered = [c for c in cases if c["label"] != "0_control"]
    intercepted = [c["label"] for c in tampered if c["intercepted"]]
    leaks = [c["label"] for c in tampered if not c["intercepted"]]
    out.append(f"CLEANUP temp_dirs_deleted={int(all_deleted)} "
               f"no_fixture_in_delivery_dir={int(no_fixture)}")
    funnel = {"synthetic_rows": len(base_rows), "tamper_cases": len(tampered),
              "vuln_categories": 3, "intercepted": intercepted, "leaks": leaks,
              "cases": [{"label": c["label"], "items_pass": c["passed"],
                         "fail_items": c["fail_items"],
                         "duplicate_keys": c["guard"]["duplicate_keys"],
                         "date_order_violations": c["guard"]["date_order_violations"],
                         "expectation_met": c["expectation_met"]} for c in cases]}
    out.append(f"FUNNEL {json.dumps(funnel, ensure_ascii=False)}")
    ok = all(c["expectation_met"] for c in cases) and all_deleted and no_fixture
    summary = " ".join(f"{c['label']}={c['passed']}/6" for c in cases)
    out.append(f"OVERALL negative_retest={'PASS' if ok else 'FAIL'} {summary} "
               f"intercepted={len(intercepted)}/{len(tampered)} leaks={leaks} "
               f"expected=control_6/6,all_tampered_FAIL "
               f"synthetic_not_real_supplement=1 blocked_maintained=1 "
               f"formal_pass=0 fail_closed={0 if ok else 1} trials=0_new "
               f"paper_only=1 no_network=1")
    text = "\n".join(out) + "\n"
    with open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    sys.stdout.write(text)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
