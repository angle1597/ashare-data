#!/usr/bin/env python3
"""2847 台账v2生成命令升级: 2841 G1/G2修复, 临时副本干跑, DRYRUN不入正式台账.

G1: 2839 CMD_TOMORROW_2 的 writer F 由19字段升26字段 (2838 v2: 原19同序 + 尾追加7个
    strong_evidence_*), 双轨BLOCKED行尾补7空, 物理26列, 不再产生短行/None.
G2: flag-only STRONG 收紧校验 -- flag=STRONG 须有达线数值实证 (净均或胜场任一达2833线),
    flag=NOT_STRONG 须净均+胜场双数值齐备且均未达线, 且 strong_evidence_n in {30,50}
    并等于 settled_n; 只有flag、无净均/胜场数值 => 拒绝 (2838旧校验放行, 见对照).
自包含: 不读外部文件; 干跑只写 tempfile 临时副本, 不碰正式台账, 不出信号.
"""
import csv, os, subprocess, sys, tempfile

F19 = ["row_type", "track", "date", "signal_date", "entry_date", "exit_date", "code",
       "settled_n", "nav_025", "nav_05", "nav_10", "net_mean_05", "win_rate", "max_dd",
       "verdict", "blocked_reason", "acceptance_items_pass", "criteria_version", "note"]
NEW7 = ["strong_evidence_n", "strong_evidence_net_mean", "strong_evidence_net_mean_line",
        "strong_evidence_wins", "strong_evidence_wins_line",
        "strong_evidence_sd_assumption", "strong_evidence_flag"]
F26 = F19 + NEW7
TRACKS = {"COLD62": "2821-v1", "W4_MID": "2743-v1.1", "W4_ALL": "2743-v1.1对照"}
MILESTONES = {"COLD62": [10, 20, 30, 40, 50], "W4_MID": [10, 15, 20, 30, 50],
              "W4_ALL": [10, 20, 30, 50]}
STRONG = {30: {"net_mean_line": 0.0150, "wins_line": 20},
          50: {"net_mean_line": 0.0116, "wins_line": 32}}  # 2833线, sd=0.05假设
SD_ASSUMPTION = 0.05
DATE = "2026-12-15"  # 2839目标日; 干跑标注DRYRUN, 当日状态未核实

# --- 升级后命令原文 (G1修复版, DRYRUN干跑版; 正式用时改LEDGER为确认路径、note去DRYRUN换
#     formal标注、acceptance填当日实测值, 且仅验收0/6时写BLOCKED行, 沿2839纪律) ---
DRYRUN_ROWS = [
    "BLOCKED,COLD62,2026-12-15,,,,,0,,,,,,,BLOCKED,"
    "isST_missing_acceptance_0of6_fail_closed,0/6,2821-v1,"
    "DRYRUN_2847_not_in_formal_ledger_no_signal,,,,,,,",
    "BLOCKED,W4_MID,2026-12-15,,,,,0,,,,,,,BLOCKED,"
    "isST_missing_acceptance_0of6_fail_closed,0/6,2743-v1.1,"
    "DRYRUN_2847_not_in_formal_ledger_no_signal,,,,,,,",
]
CMD_V2_DRYRUN = (
    'LEDGER=<临时副本csv路径>  # DRYRUN干跑: 只写临时副本, 不入正式台账; 表头须先为26字段v2\n'
    'python3 - "$LEDGER" <<\'PY\'\n'
    'import csv,sys; F=' + repr(F26) + '\n'
    'rows=[dict(zip(F,r.split(\',\'))) for r in ' + repr(DRYRUN_ROWS) + ']\n'
    "assert all(len(r)==26 and r['code']=='' and r['verdict']=='BLOCKED' "
    "and 'DRYRUN' in r['note'] for r in rows)\n"
    "with open(sys.argv[1],'a',newline='',encoding='utf-8') as f: "
    'csv.DictWriter(f,fieldnames=F).writerows(rows)\n'
    'PY'
)


def derive_flag(n, net_mean, wins):
    if n not in STRONG:
        return "NA"
    s = STRONG[n]
    hit = (net_mean is not None and net_mean >= s["net_mean_line"]) or \
          (wins is not None and wins >= s["wins_line"])
    return "STRONG" if hit else "NOT_STRONG"


def validate(rows, tightened=True):
    """2838校验器 + G2收紧 (tightened=False 复现2838旧行为作对照)."""
    errs = []
    for i, r in enumerate(rows):
        if r.get("row_type") not in ("BLOCKED", "MILESTONE", "SETTLED"):
            errs.append(f"row{i} bad row_type")
        if r.get("track") not in TRACKS:
            errs.append(f"row{i} bad track")
        if r.get("row_type") == "BLOCKED" and not r.get("blocked_reason"):
            errs.append(f"row{i} BLOCKED needs reason")
        if r.get("row_type") == "BLOCKED" and r.get("verdict") not in ("BLOCKED", ""):
            errs.append(f"row{i} BLOCKED verdict must be BLOCKED")
        if r.get("row_type") == "MILESTONE":
            try:
                n_ms = int(r["settled_n"])
            except Exception:
                errs.append(f"row{i} milestone settled_n not int")
                continue
            if n_ms not in MILESTONES.get(r["track"], []):
                errs.append(f"row{i} non-milestone n (no peeking)")
            if r.get("verdict") not in ("CONTINUE", "EXTEND", "RETAIN", "RETIRE"):
                errs.append(f"row{i} bad milestone verdict")
        vals = {k: (r.get(k, "") or "") for k in NEW7}
        if all(v == "" for v in vals.values()):
            continue
        if r.get("row_type") != "MILESTONE":
            errs.append(f"row{i} strong fields only on MILESTONE")
            continue
        try:
            n = int(vals["strong_evidence_n"]) if vals["strong_evidence_n"] != "" else None
            nm = float(vals["strong_evidence_net_mean"]) \
                if vals["strong_evidence_net_mean"] != "" else None
            nml = float(vals["strong_evidence_net_mean_line"]) \
                if vals["strong_evidence_net_mean_line"] != "" else None
            w = int(vals["strong_evidence_wins"]) if vals["strong_evidence_wins"] != "" else None
            wl = int(vals["strong_evidence_wins_line"]) \
                if vals["strong_evidence_wins_line"] != "" else None
            sd = float(vals["strong_evidence_sd_assumption"]) \
                if vals["strong_evidence_sd_assumption"] != "" else None
        except ValueError:
            errs.append(f"row{i} strong field not numeric")
            continue
        flag = vals["strong_evidence_flag"]
        if flag not in ("", "STRONG", "NOT_STRONG", "NA"):
            errs.append(f"row{i} bad strong_evidence_flag")
        if n is not None and str(n) != str(r.get("settled_n")):
            errs.append(f"row{i} strong_evidence_n != settled_n")
        if tightened and flag in ("STRONG", "NOT_STRONG"):
            # G2收紧: 无数值实证的flag一律拒绝 (flag-only STRONG/NOT_STRONG)
            if n not in STRONG:
                errs.append(f"row{i} flag={flag} requires strong_evidence_n in 30/50 (G2)")
            elif flag == "STRONG" and derive_flag(n, nm, w) != "STRONG":
                errs.append(f"row{i} flag=STRONG without hitting net_mean/wins value (G2)")
            elif flag == "NOT_STRONG" and (nm is None or w is None):
                errs.append(f"row{i} flag=NOT_STRONG requires both net_mean and wins (G2)")
            elif flag == "NOT_STRONG" and derive_flag(n, nm, w) != "NOT_STRONG":
                errs.append(f"row{i} flag inconsistent with net_mean/wins vs 2833 lines")
        if n in STRONG:
            if nml is not None and abs(nml - STRONG[n]["net_mean_line"]) > 1e-12:
                errs.append(f"row{i} net_mean_line mismatch 2833")
            if wl is not None and wl != STRONG[n]["wins_line"]:
                errs.append(f"row{i} wins_line mismatch 2833")
            if sd is not None and abs(sd - SD_ASSUMPTION) > 1e-12:
                errs.append(f"row{i} sd_assumption != 0.05")
            if w is not None and not (0 <= w <= n):
                errs.append(f"row{i} wins out of range")
            if not tightened and flag in ("STRONG", "NOT_STRONG") and \
                    (nm is not None or w is not None):
                # 2838旧行为: 净均/胜场全空时跳过一致性检查 => flag-only放行 (G2漏洞)
                if flag != derive_flag(n, nm, w):
                    errs.append(f"row{i} flag inconsistent with net_mean/wins vs 2833 lines")
        elif n is not None and flag not in ("", "NA"):
            errs.append(f"row{i} n not in 30/50 flag must be NA/empty")
    return errs


def main():
    print(f"fields19={len(F19)} new7={NEW7} fields26={len(F26)} prefix19_ok={F26[:19] == F19}")
    print("CMD_V2_DRYRUN_BEGIN")
    print(CMD_V2_DRYRUN)
    print("CMD_V2_DRYRUN_END")

    with tempfile.TemporaryDirectory(prefix="helper2847_dryrun_") as td:
        # --- G1干跑: 临时副本先写26字段v2表头, 再原样执行升级后命令追加双轨行 ---
        ledger = os.path.join(td, "ledger_v2_dryrun_copy.csv")
        with open(ledger, "w", newline="", encoding="utf-8") as f:
            csv.DictWriter(f, fieldnames=F26).writeheader()
        # 命令原文除 LEDGER 占位行外原样执行 (占位行换成临时副本路径)
        cmd_lines = CMD_V2_DRYRUN.splitlines()
        shell_cmd = f'LEDGER="{ledger}"\n' + "\n".join(cmd_lines[1:])
        p = subprocess.run(["bash", "-c", shell_cmd], capture_output=True, text=True)
        print(f"dryrun_cmd_exit={p.returncode} stderr={p.stderr.strip()!r}")
        with open(ledger, newline="", encoding="utf-8") as f:
            raw = list(csv.reader(f))
        header, data = raw[0], raw[1:]
        print(f"dryrun_header_cols={len(header)} header_eq_F26={header == F26}")
        print(f"dryrun_rows={len(data)} cols_per_row={[len(r) for r in data]} "
              f"tracks={[r[1] for r in data]}")
        for r in data:
            print("DRYRUN_ROW " + ",".join(r))
        dicts = [dict(zip(F26, r)) for r in data]
        print(f"dryrun_new7_all_empty={all(all(d[k] == '' for k in NEW7) for d in dicts)} "
              f"dryrun_labelled={all('DRYRUN' in d['note'] for d in dicts)} "
              f"validate_v2_dryrun={validate(dicts)}")

        # --- 旧19字段行兼容: 2839旧行(19列)追加到v2表头下 -> 新7读出None, 补空后校验过 ---
        old19 = ("BLOCKED,COLD62,2026-12-15,,,,,0,,,,,,,BLOCKED,"
                 "isST_missing_acceptance_0of6_fail_closed,0/6,2821-v1,"
                 "formal_blocked_20261215_no_signal")
        legacy = os.path.join(td, "ledger_v2_with_old19_row.csv")
        with open(legacy, "w", newline="", encoding="utf-8") as f:
            f.write(",".join(F26) + "\n" + old19 + "\n")
        with open(legacy, newline="", encoding="utf-8") as f:
            lrows = list(csv.DictReader(f))
        print(f"old19_under_v2header: physical_cols={len(old19.split(','))} "
              f"new7_values={[lrows[0][k] for k in NEW7]}")
        padded = {k: (lrows[0].get(k) or "") for k in F26}
        print(f"old19_padded_to26: cols={len(padded)} first19_unchanged="
              f"{[padded[k] for k in F19] == old19.split(',')} "
              f"new7_all_empty={all(padded[k] == '' for k in NEW7)} "
              f"validate_v2={validate([padded])}")
        old_dict_no_new_keys = dict(zip(F19, old19.split(",")))
        print(f"old19_dict_new_keys_absent_validate_v2={validate([old_dict_no_new_keys])}")

    # --- G2校验夹具 (SAMPLE格式夹具, 非纸面记录) ---
    base = {k: "" for k in F26}
    fx = {
        "flag_only_STRONG": dict(base, row_type="MILESTONE", track="W4_MID",
                                 settled_n="30", verdict="RETAIN",
                                 strong_evidence_flag="STRONG", note="SAMPLE"),
        "flag_n30_no_values_STRONG": dict(base, row_type="MILESTONE", track="W4_MID",
                                          settled_n="30", verdict="RETAIN",
                                          strong_evidence_n="30",
                                          strong_evidence_flag="STRONG", note="SAMPLE"),
        "complete_STRONG": dict(base, row_type="MILESTONE", track="W4_MID",
                                settled_n="30", verdict="RETAIN",
                                strong_evidence_n="30", strong_evidence_net_mean="0.0160",
                                strong_evidence_net_mean_line="0.0150",
                                strong_evidence_wins="19", strong_evidence_wins_line="20",
                                strong_evidence_sd_assumption="0.05",
                                strong_evidence_flag="STRONG", note="SAMPLE"),
        "complete_NOT_STRONG": dict(base, row_type="MILESTONE", track="W4_MID",
                                    settled_n="30", verdict="RETAIN",
                                    strong_evidence_n="30", strong_evidence_net_mean="0.0060",
                                    strong_evidence_net_mean_line="0.0150",
                                    strong_evidence_wins="17", strong_evidence_wins_line="20",
                                    strong_evidence_sd_assumption="0.05",
                                    strong_evidence_flag="NOT_STRONG", note="SAMPLE"),
        "inconsistent_STRONG": dict(base, row_type="MILESTONE", track="W4_MID",
                                    settled_n="30", verdict="RETAIN",
                                    strong_evidence_n="30", strong_evidence_net_mean="0.0060",
                                    strong_evidence_net_mean_line="0.0150",
                                    strong_evidence_wins="17", strong_evidence_wins_line="20",
                                    strong_evidence_sd_assumption="0.05",
                                    strong_evidence_flag="STRONG", note="SAMPLE"),
        "blocked_strong_filled": dict(base, row_type="BLOCKED", track="COLD62",
                                      verdict="BLOCKED", blocked_reason="SAMPLE",
                                      strong_evidence_flag="STRONG"),
        "milestone30_all_new_empty": dict(base, row_type="MILESTONE", track="W4_MID",
                                          settled_n="30", verdict="RETAIN", note="SAMPLE"),
    }
    for name, row in fx.items():
        print(f"g2_check {name}: errors_v2={validate([row])}")
    print(f"g2_old2838_flag_only_STRONG_errors="
          f"{validate([fx['flag_only_STRONG']], tightened=False)} (旧校验放行=G2漏洞)")

    assert F26[:19] == F19 and len(F26) == 26 and len(NEW7) == 7
    assert p.returncode == 0 and header == F26 and len(data) == 2
    assert all(len(r) == 26 for r in data) and validate(dicts) == []
    assert validate([padded]) == [] and validate([old_dict_no_new_keys]) == []
    assert validate([fx["flag_only_STRONG"]]) != []
    assert validate([fx["flag_n30_no_values_STRONG"]]) != []
    assert validate([fx["complete_STRONG"]]) == []
    assert validate([fx["complete_NOT_STRONG"]]) == []
    assert validate([fx["inconsistent_STRONG"]]) != []
    assert validate([fx["blocked_strong_filled"]]) != []
    assert validate([fx["flag_only_STRONG"]], tightened=False) == []
    print("ALL_CHECKS_PASS formal_pass=0 paper=0/30 dryrun_only_not_in_formal_ledger "
          "signals_emitted=0 executed_formal_append=0")


if __name__ == "__main__":
    main()
