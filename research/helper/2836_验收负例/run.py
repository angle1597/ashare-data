#!/usr/bin/env python3
"""2836 验收器负例测试: 2824验收器对篡改夹具逐一应FAIL.

在2832合成全覆盖夹具(应6/6)基础上, 每类单独临时目录做最小篡改后跑2824验收器:
  0 control            未篡改对照                    -> 应6/6 exit0
  1 source_empty       1行 isST_source 清空          -> 应FAIL exit!=0 items_pass<6 (ITEM1)
  2 isst_out_of_range  1行 isST=2 (越界)             -> 应FAIL exit!=0 items_pass<6 (ITEM1)
  3 provenance_false   provenance.no_new_data_no_commit=false
                                                     -> 应FAIL exit!=0 items_pass<6 (ITEM6)
  4 coverage_missing_day 删去一个延段日的全部补数行  -> 应FAIL exit!=0 items_pass<6 (ITEM1-5)
合成夹具构造法同2832: isST抄2026-12-08锚点值(无锚点填0), cf=close_bs=合并csv延段close,
amount=close*volume(有限非负占位), turnover=0.01常数占位; 逐行source与provenance均标注
SYNTHETIC_FIXTURE_NOT_REAL_2836. 合成非真实补数, 临时目录测后删除、绝不入交付目录,
不解除BLOCKED, formal_pass恒0. 只读本地、不联网. 任一预期不符 -> 本测试FAIL exit1.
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
SYN = "SYNTHETIC_FIXTURE_NOT_REAL_2836"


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
    with tempfile.TemporaryDirectory(prefix=f"2836_{label}_") as td:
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
    fail_items = sorted(n for n, s in items.items() if s == "FAIL")
    print(f"--- CASE {label} rows_written={len(rows)} exit={p.returncode} "
          f"items_pass={passed}/6 fail_items={fail_items} temp_deleted={int(deleted)}")
    for line in out.strip().splitlines():
        if line.startswith(("ITEM", "OVERALL", "VERDICT", "EXT ")):
            print(f"    {line}")
    return {"exit": p.returncode, "items_pass": passed,
            "fail_items": fail_items, "deleted": deleted}


def main():
    base_rows, base_prov = build_base()
    dates = sorted({r["date"] for r in base_rows})
    first = base_rows[0]
    drop_date = dates[0]
    n_drop = sum(1 for r in base_rows if r["date"] == drop_date)
    print(f"BASE synthetic_rows={len(base_rows)} ext_dates={dates} "
          f"rows_per_date={ {d: sum(1 for r in base_rows if r['date'] == d) for d in dates} } "
          f"tamper_target_row=({first['date']},{first['symbol']}) "
          f"coverage_drop_date={drop_date} coverage_drop_rows={n_drop} "
          f"synthetic_not_real_supplement=1")

    cases = []

    def add(label, rows, prov, expect_pass, primary_fail):
        r = run_case(label, rows, prov)
        if expect_pass:  # 对照: 必须6/6 exit0
            ok = r["exit"] == 0 and r["items_pass"] == 6 and not r["fail_items"]
        else:            # 负例: 必须FAIL exit!=0 items_pass<6 且主项FAIL
            ok = (r["exit"] != 0 and 0 <= r["items_pass"] < 6
                  and primary_fail in r["fail_items"])
        r.update(label=label, expect=("6/6_exit0" if expect_pass else "FAIL_exit_nonzero"),
                 primary_fail_item=primary_fail, expectation_met=int(ok))
        print(f"    EXPECT {label}: {r['expect']} primary_fail_item={primary_fail} "
              f"met={int(ok)}")
        cases.append(r)

    # 0 未篡改对照
    add("0_control", copy.deepcopy(base_rows), copy.deepcopy(base_prov),
        expect_pass=True, primary_fail=None)
    # 1 源标注空: 仅1行 isST_source 清空 (最小篡改, 测灵敏度)
    rows = copy.deepcopy(base_rows); rows[0]["isST_source"] = ""
    add("1_source_empty", rows, copy.deepcopy(base_prov),
        expect_pass=False, primary_fail=1)
    # 2 isST越界: 仅1行 isST=2
    rows = copy.deepcopy(base_rows); rows[0]["isST"] = "2"
    add("2_isst_out_of_range", rows, copy.deepcopy(base_prov),
        expect_pass=False, primary_fail=1)
    # 3 provenance承诺false: 仅 no_new_data_no_commit 改false
    prov = copy.deepcopy(base_prov); prov["no_new_data_no_commit"] = False
    add("3_provenance_false", copy.deepcopy(base_rows), prov,
        expect_pass=False, primary_fail=6)
    # 4 覆盖缺日: 删去首个延段日的全部补数行
    rows = [r for r in copy.deepcopy(base_rows) if r["date"] != drop_date]
    add("4_coverage_missing_day", rows, copy.deepcopy(base_prov),
        expect_pass=False, primary_fail=1)

    no_fixture = not any(os.path.exists(os.path.join(HERE, n))
                         for n in ("ext_fields.csv", "provenance.json"))
    all_deleted = all(c["deleted"] for c in cases)
    print(f"CLEANUP temp_dirs_deleted={int(all_deleted)} "
          f"no_fixture_in_delivery_dir={int(no_fixture)}")
    funnel = {"synthetic_rows": len(base_rows), "ext_dates": dates,
              "coverage_drop_date": drop_date, "coverage_drop_rows": n_drop,
              "cases": [{k: c[k] for k in ("label", "exit", "items_pass",
                                           "fail_items", "expectation_met")}
                        for c in cases]}
    print(f"FUNNEL {json.dumps(funnel, ensure_ascii=False)}")

    ok = all(c["expectation_met"] for c in cases) and all_deleted and no_fixture
    summary = " ".join(f"{c['label']}={c['items_pass']}/6(exit{c['exit']})"
                       for c in cases)
    print(f"OVERALL negative_test={'PASS' if ok else 'FAIL'} {summary} "
          f"expected=control_6/6,four_tampered_FAIL "
          f"synthetic_not_real_supplement=1 blocked_maintained=1 "
          f"formal_pass=0 fail_closed={0 if ok else 1} trials=0_new "
          f"paper_only=1 no_network=1")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
