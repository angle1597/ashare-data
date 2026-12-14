#!/usr/bin/env python3
"""2843 验收器负例扩展二: 2824验收器对四类篡改逐一应FAIL, 未拦截如实报漏洞.

在2836合成全覆盖夹具(应6/6)基础上, 每类单独临时目录做最小篡改后跑2824验收器:
  0 control               未篡改对照                       -> 应6/6 exit0
  1 duplicate_exact       末尾追加首行精确副本(+1行)        -> 应FAIL
  1b duplicate_conflict   末尾追加首行副本但amount改10倍    -> 应FAIL(同键冲突重复)
  2 date_disorder         全部行逆序(日期乱序, 值不变)      -> 应FAIL
  3 amount_negative       1行 amount=-1                    -> 应FAIL (ITEM2)
  4 turnover_out_of_range 1行 turnover=10000(合并csv为百分数口径,
                          实测中位~1.35; 10000即10000%换手) -> 应FAIL (ITEM2)
合成夹具构造法同2832/2836: isST抄2026-12-08锚点值(无锚点填0),
cf=close_bs=合并csv延段close, amount=close*volume(有限非负占位),
turnover=0.01常数占位; 逐行source与provenance均标注
SYNTHETIC_FIXTURE_NOT_REAL_2843. 合成非真实补数, 临时目录测后删除、
绝不入交付目录, 不解除BLOCKED, formal_pass恒0. 只读本地、不联网.
判定: 篡改例 exit!=0 且 items_pass<6 记 intercepted=1, 否则记 leak=1(漏洞);
任一 leak 或对照不符 -> 本测试整体 FAIL exit1, 不掩盖.
"""
import copy, csv, gzip, json, os, re, subprocess, sys, tempfile

W = os.path.expanduser("~/workspace")
VALIDATOR = os.environ.get("VALIDATOR_2824", f"{W}/helper2821_2825/2824_isST验收器/run.py")
MERGED = f"{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
ANCHOR = "2026-12-08"
HERE = os.path.dirname(os.path.abspath(__file__))
COLS = ["date", "symbol", "isST", "isST_source", "amount", "amount_source",
        "turnover", "turnover_source", "cf", "cf_source",
        "close_bs", "close_bs_source"]
SYN = "SYNTHETIC_FIXTURE_NOT_REAL_2843"


def build_base():
    anchor_isst, ext = {}, []
    with gzip.open(MERGED, "rt", encoding="utf-8") as f:
        for x in csv.DictReader(f):
            if x["date"] == ANCHOR:
                anchor_isst[x["symbol"]] = x.get("isST", "")
            elif x["date"] > ANCHOR:
                ext.append(x)
    ext.sort(key=lambda x: (x["date"], x["symbol"]))
    rows = []
    for x in ext:
        close = float(x["close"])
        vol = float(x["volume"]) if x.get("volume") else 0.0
        rows.append({
            "date": x["date"], "symbol": x["symbol"],
            "isST": anchor_isst.get(x["symbol"], "0")
                    if anchor_isst.get(x["symbol"]) in ("0", "1") else "0",
            "isST_source": SYN,
            "amount": close * vol if vol > 0 else 1.0,
            "amount_source": SYN,
            "turnover": 0.01, "turnover_source": SYN,
            "cf": close, "cf_source": SYN,
            "close_bs": close, "close_bs_source": SYN})
    prov = {"funnel": {"synthetic_rows": len(rows), "note": SYN},
            "sources": [SYN], "fetched_at": SYN,
            "http_403_429_record": "none_synthetic_fixture_no_network",
            "no_new_data_no_commit": True,
            "blocked_rows_not_formal": True}
    return rows, prov


def run_case(label, rows, prov):
    with tempfile.TemporaryDirectory(prefix=f"2843_{label}_") as td:
        with open(os.path.join(td, "ext_fields.csv"), "w", newline="",
                  encoding="utf-8") as f:
            wr = csv.DictWriter(f, fieldnames=COLS)
            wr.writeheader()
            wr.writerows(rows)
        with open(os.path.join(td, "provenance.json"), "w", encoding="utf-8") as f:
            json.dump(prov, f, ensure_ascii=False)
        p = subprocess.run([sys.executable, VALIDATOR, "--supp-dir", td],
                           capture_output=True, text=True)
        out = p.stdout + p.stderr
        td_path = td
    deleted = not os.path.exists(td_path)
    items = {int(n): s for n, s in
             re.findall(r"^ITEM(\d) \S+ (PASS|FAIL) evidence:", out, re.M)}
    m = re.search(r"items_pass=(\d+)/6", out)
    passed = int(m.group(1)) if m else -1
    m2 = re.search(r"supp_rows=(\d+)", out)
    supp_rows = int(m2.group(1)) if m2 else -1
    fail_items = sorted(n for n, s in items.items() if s == "FAIL")
    print(f"--- CASE {label} rows_written={len(rows)} supp_rows_seen={supp_rows} "
          f"exit={p.returncode} items_pass={passed}/6 fail_items={fail_items} "
          f"temp_deleted={int(deleted)}")
    for line in out.strip().splitlines():
        if line.startswith(("ITEM", "OVERALL", "VERDICT", "EXT ")):
            print(f"    {line}")
    return {"exit": p.returncode, "items_pass": passed, "supp_rows_seen": supp_rows,
            "rows_written": len(rows), "fail_items": fail_items, "deleted": deleted}


def main():
    base_rows, base_prov = build_base()
    dates = sorted({r["date"] for r in base_rows})
    first = base_rows[0]
    print(f"BASE synthetic_rows={len(base_rows)} ext_dates={dates} "
          f"rows_per_date={ {d: sum(1 for r in base_rows if r['date'] == d) for d in dates} } "
          f"tamper_target_row=({first['date']},{first['symbol']}) "
          f"synthetic_not_real_supplement=1 validator={VALIDATOR}")

    cases = []

    def add(label, rows, prov, expect_pass, primary_fail=None):
        r = run_case(label, rows, prov)
        if expect_pass:
            ok = r["exit"] == 0 and r["items_pass"] == 6 and not r["fail_items"]
            intercepted = None
        else:  # 篡改应FAIL: exit!=0 且 items_pass<6 (主项FAIL为加分证据, 不作硬门)
            intercepted = int(r["exit"] != 0 and 0 <= r["items_pass"] < 6)
            ok = bool(intercepted)
            if primary_fail is not None:
                ok = ok and primary_fail in r["fail_items"]
        r.update(label=label, expect=("6/6_exit0" if expect_pass else "FAIL_exit_nonzero"),
                 primary_fail_item=primary_fail, expectation_met=int(ok),
                 intercepted=intercepted, leak=(None if expect_pass else 1 - intercepted))
        print(f"    EXPECT {label}: {r['expect']} primary_fail_item={primary_fail} "
              f"intercepted={intercepted} leak={r['leak']} met={int(ok)}")
        cases.append(r)

    add("0_control", copy.deepcopy(base_rows), copy.deepcopy(base_prov),
        expect_pass=True)
    # 1 重复行(精确副本): 末尾追加首行, rows_written=base+1
    rows = copy.deepcopy(base_rows); rows.append(copy.deepcopy(base_rows[0]))
    add("1_duplicate_exact", rows, copy.deepcopy(base_prov), expect_pass=False)
    # 1b 重复行(同键冲突): 追加首行副本但 amount 改为10倍, 测静默覆盖
    rows = copy.deepcopy(base_rows)
    dup = copy.deepcopy(base_rows[0]); dup["amount"] = float(dup["amount"]) * 10
    rows.append(dup)
    add("1b_duplicate_conflict", rows, copy.deepcopy(base_prov), expect_pass=False)
    # 2 日期乱序: 全部行逆序, 值不变
    rows = list(reversed(copy.deepcopy(base_rows)))
    add("2_date_disorder", rows, copy.deepcopy(base_prov), expect_pass=False)
    # 3 amount负值: 仅1行 amount=-1
    rows = copy.deepcopy(base_rows); rows[0]["amount"] = -1
    add("3_amount_negative", rows, copy.deepcopy(base_prov),
        expect_pass=False, primary_fail=2)
    # 4 turnover越界: 仅1行 turnover=10000 (百分数口径10000%)
    rows = copy.deepcopy(base_rows); rows[0]["turnover"] = 10000
    add("4_turnover_out_of_range", rows, copy.deepcopy(base_prov),
        expect_pass=False, primary_fail=2)

    no_fixture = not any(os.path.exists(os.path.join(HERE, n))
                         for n in ("ext_fields.csv", "provenance.json"))
    all_deleted = all(c["deleted"] for c in cases)
    tampered = [c for c in cases if c["label"] != "0_control"]
    leaks = [c["label"] for c in tampered if c["leak"]]
    intercepted = [c["label"] for c in tampered if c["intercepted"]]
    print(f"CLEANUP temp_dirs_deleted={int(all_deleted)} "
          f"no_fixture_in_delivery_dir={int(no_fixture)}")
    funnel = {"synthetic_rows": len(base_rows), "ext_dates": dates,
              "tamper_cases": len(tampered), "intercepted": intercepted,
              "leaks": leaks,
              "cases": [{k: c[k] for k in ("label", "rows_written", "supp_rows_seen",
                                           "exit", "items_pass", "fail_items",
                                           "intercepted", "leak", "expectation_met")}
                        for c in cases]}
    print(f"FUNNEL {json.dumps(funnel, ensure_ascii=False)}")

    ok = all(c["expectation_met"] for c in cases) and all_deleted and no_fixture
    summary = " ".join(f"{c['label']}={c['items_pass']}/6(exit{c['exit']})"
                       for c in cases)
    print(f"OVERALL negative_test={'PASS' if ok else 'FAIL'} {summary} "
          f"intercepted={len(intercepted)}/{len(tampered)} leaks={leaks} "
          f"expected=control_6/6,all_tampered_FAIL "
          f"synthetic_not_real_supplement=1 blocked_maintained=1 "
          f"formal_pass=0 fail_closed={0 if ok else 1} trials=0_new "
          f"paper_only=1 no_network=1")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
