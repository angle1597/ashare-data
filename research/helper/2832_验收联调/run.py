#!/usr/bin/env python3
"""2832 补数验收器(2824)与2827模板联调.

A) 2824验收器 --supp-dir 直接指向2827空模板目录(模板文件名带_template后缀,
   验收器期望 ext_fields.csv/provenance.json) -> 应0/6 exit1.
B) 2827空模板复制到临时目录并改名为验收器期望文件名后实跑 -> 应0/6 exit1
   (测模板内容本身fail-closed, 不是只测缺文件).
C) 合成全覆盖夹具(临时目录生成, 测后删除, 绝不入交付目录) -> 应6/6 exit0.
   合成非真实补数: isST抄2026-12-08锚点值(无锚点填0), cf=close_bs=合并csv延段close,
   amount=close*volume(仅为有限非负占位), turnover=0.01常数占位; 逐行source与
   provenance均标注 SYNTHETIC_FIXTURE_NOT_REAL. 只验2824 PASS路径与2827字段/键一致性,
   不代表真实补数到位, 不解除BLOCKED, formal_pass恒0.
只读本地、不联网. 任一预期不符 -> 联调FAIL exit1 (fail-closed).
"""
import csv, gzip, json, os, re, shutil, subprocess, sys, tempfile

W = os.path.expanduser("~/workspace")
VALIDATOR = os.environ.get("VALIDATOR_2824", f"{W}/helper2821_2825/2824_isST验收器/run.py")
TPL_DIR = os.environ.get("TPL_2827_DIR",
    f"{W}/goals/goal-4/hidden_files/helper-2157-1214/work/out/2827_补数落盘规范")
MERGED = f"{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
ANCHOR = "2026-12-08"
HERE = os.path.dirname(os.path.abspath(__file__))
EXP_COLS = ["date", "symbol", "isST", "isST_source", "amount", "amount_source",
            "turnover", "turnover_source", "cf", "cf_source",
            "close_bs", "close_bs_source"]
EXP_KEYS = ["funnel", "sources", "fetched_at", "http_403_429_record",
            "no_new_data_no_commit", "blocked_rows_not_formal"]
SYN = "SYNTHETIC_FIXTURE_NOT_REAL_2832"


def run_validator(supp_dir, label):
    p = subprocess.run([sys.executable, VALIDATOR, "--supp-dir", supp_dir],
                       capture_output=True, text=True)
    out = p.stdout + p.stderr
    items = re.findall(r"^ITEM(\d) \S+ (PASS|FAIL) evidence: (.*)$", out, re.M)
    m = re.search(r"items_pass=(\d+)/6", out)
    passed = int(m.group(1)) if m else -1
    print(f"--- {label} supp_dir={supp_dir} exit={p.returncode} items_pass={passed}/6")
    for line in out.strip().splitlines():
        print(f"    {line}")
    return p.returncode, passed, items, out


def main():
    funnel = {}
    # ---- 静态一致性: 2827模板列/键 vs 2824约定 ----
    with open(os.path.join(TPL_DIR, "ext_fields_template.csv"), encoding="utf-8") as f:
        rd = csv.DictReader(f)
        cols, tpl_rows = rd.fieldnames, list(rd)
    with open(os.path.join(TPL_DIR, "provenance_template.json"), encoding="utf-8") as f:
        prov = json.load(f)
    static_ok = (cols == EXP_COLS and tpl_rows == []
                 and sorted(prov) == sorted(EXP_KEYS)
                 and prov.get("funnel") == {} and prov.get("sources") == []
                 and prov.get("no_new_data_no_commit") is False
                 and prov.get("blocked_rows_not_formal") is False)
    funnel["static_template_cols_keys_match"] = int(static_ok)
    print(f"STATIC cols_match={cols == EXP_COLS} template_data_rows={len(tpl_rows)} "
          f"prov_keys_match={sorted(prov) == sorted(EXP_KEYS)} "
          f"prov_funnel={prov.get('funnel')} commitments_false="
          f"{prov.get('no_new_data_no_commit') is False and prov.get('blocked_rows_not_formal') is False} "
          f"static_ok={int(static_ok)}")
    print("NOTE template filenames carry _template suffix; landing must rename to "
          "ext_fields.csv / provenance.json (2824 supp-dir convention)")

    # ---- A 直接指向2827空模板目录 ----
    rc_a, pass_a, _, _ = run_validator(TPL_DIR, "A_empty_template_dir_as_is")
    funnel["A_items_pass"] = pass_a

    tmp_paths = []
    # ---- B 空模板改名后实跑 (临时目录, 测后删) ----
    with tempfile.TemporaryDirectory(prefix="2832_empty_tpl_") as td:
        tmp_paths.append(td)
        shutil.copy(os.path.join(TPL_DIR, "ext_fields_template.csv"),
                    os.path.join(td, "ext_fields.csv"))
        shutil.copy(os.path.join(TPL_DIR, "provenance_template.json"),
                    os.path.join(td, "provenance.json"))
        rc_b, pass_b, _, _ = run_validator(td, "B_empty_template_renamed")
    funnel["B_items_pass"] = pass_b

    # ---- C 合成全覆盖夹具 (临时目录, 测后删, 不入交付) ----
    anchor_isst, ext = {}, []
    with gzip.open(MERGED, "rt", encoding="utf-8") as f:
        for x in csv.DictReader(f):
            if x["date"] == ANCHOR:
                anchor_isst[x["symbol"]] = x.get("isST", "")
            elif x["date"] > ANCHOR:
                ext.append(x)
    funnel["synthetic_ext_rows"] = len(ext)
    funnel["synthetic_dates"] = sorted({x["date"] for x in ext})
    with tempfile.TemporaryDirectory(prefix="2832_synthetic_") as td:
        tmp_paths.append(td)
        with open(os.path.join(td, "ext_fields.csv"), "w", newline="",
                  encoding="utf-8") as f:
            wr = csv.DictWriter(f, fieldnames=EXP_COLS)
            wr.writeheader()
            for x in ext:
                close = float(x["close"])
                vol = float(x["volume"]) if x.get("volume") else 0.0
                wr.writerow({
                    "date": x["date"], "symbol": x["symbol"],
                    "isST": anchor_isst.get(x["symbol"], "0")
                            if anchor_isst.get(x["symbol"]) in ("0", "1") else "0",
                    "isST_source": SYN,
                    "amount": close * vol if vol > 0 else 1.0,
                    "amount_source": SYN,
                    "turnover": 0.01, "turnover_source": SYN,
                    "cf": close, "cf_source": SYN,
                    "close_bs": close, "close_bs_source": SYN})
        with open(os.path.join(td, "provenance.json"), "w", encoding="utf-8") as f:
            json.dump({"funnel": {"synthetic_rows": len(ext),
                                  "note": SYN},
                       "sources": [SYN], "fetched_at": SYN,
                       "http_403_429_record": "none_synthetic_fixture_no_network",
                       "no_new_data_no_commit": True,
                       "blocked_rows_not_formal": True}, f, ensure_ascii=False)
        rc_c, pass_c, _, _ = run_validator(td, "C_synthetic_full_coverage")
    funnel["C_items_pass"] = pass_c

    deleted = all(not os.path.exists(p) for p in tmp_paths)
    no_fixture_in_delivery = not any(
        os.path.exists(os.path.join(HERE, n))
        for n in ("ext_fields.csv", "provenance.json"))
    print(f"CLEANUP temp_dirs_deleted={int(deleted)} "
          f"no_fixture_in_delivery_dir={int(no_fixture_in_delivery)}")
    print(f"FUNNEL {json.dumps(funnel, ensure_ascii=False)}")

    ok = (static_ok and pass_a == 0 and rc_a == 1
          and pass_b == 0 and rc_b == 1
          and pass_c == 6 and rc_c == 0
          and deleted and no_fixture_in_delivery)
    print(f"OVERALL integration={'PASS' if ok else 'FAIL'} "
          f"A_empty_as_is={pass_a}/6(exit{rc_a}) B_empty_renamed={pass_b}/6(exit{rc_b}) "
          f"C_synthetic={pass_c}/6(exit{rc_c}) expected=0/6,0/6,6/6 "
          f"synthetic_not_real_supplement=1 blocked_maintained=1 "
          f"formal_pass=0 fail_closed={0 if ok else 1} trials=0_new paper_only=1 no_network=1")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
