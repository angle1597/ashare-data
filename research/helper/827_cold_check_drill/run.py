#!/usr/bin/env python3
"""827 冷门校验件20列实跑演练。
用 822 check_first_row.py 的校验逻辑（sha bff6b889...，20列分支原文）
对 792 的20列模板（792 output.txt 表头原文，sha d9e8c15b...）实跑，
应 FAIL；再核标注示例文件字段齐全。演练，非真实首记。不改792/812。
"""
import csv, io, pathlib, sys
HERE=pathlib.Path(__file__).resolve().parent
# 792 output.txt 中 daily record template 表头原文（20列，缺 formal_nav_1pct）
HEADER792="entry_date,signal_date,signal_gate_open,entry_gate_open,and_gate_open,signal_index_level,signal_ma20,entry_index_level,entry_ma20,formal_candidates,formal_buys,shadow_and_buys,shadow_entry_buys_descriptive,blocked_by_and,exits_due_today,formal_nav_0.5pct,shadow_and_nav_0.5pct,shadow_and_nav_1pct,data_source_and_timestamp,notes"
EXAMPLE792="EXAMPLE_NOT_DATA,EXAMPLE,,,,,,,,,,,,,,,,,,,example row only - delete before use"
EXPECTED21=["entry_date","signal_date","signal_gate_open","entry_gate_open","and_gate_open","signal_index_level","signal_ma20","entry_index_level","entry_ma20","formal_candidates","formal_buys","shadow_and_buys","shadow_entry_buys_descriptive","blocked_by_and","exits_due_today","formal_nav_0.5pct","formal_nav_1pct","shadow_and_nav_0.5pct","shadow_and_nav_1pct","data_source_and_timestamp","notes"]

def check822(rows):
    """822 check_first_row.py check() 的表头判定逻辑（20列分支消息原文）。"""
    if not rows: return False,["FAIL 文件为空，无表头"]
    header=[c.strip() for c in rows[0]]
    if len(header)==20:
        return False,["FAIL 表头只有20列（疑似误用792旧模板，缺 formal_nav_1pct）。处置：当日用 mislabel_20col_template.md 标注（写明误用事实与日期），不得事后补造 formal_nav_1pct、不得事后改表头冒充21列首记；次日起改用812的21列模板 cold_shadow_template21.csv。"]
    if len(header)!=21: return False,[f"FAIL 表头 {len(header)} 列，须恰21列"]
    if header!=EXPECTED21: return False,["FAIL 列名顺序与812模板不一致"]
    return True,["OK 表头恰21列且列名顺序与812模板一致"]

def main():
    print("item=827_cold_check_drill drill=true real_first_record=false")
    print("source792=research/helper/792_cold_and_shadow_prereg/output.txt sha=d9e8c15bac2cf08926b945a5e85e330fa16cfc18")
    print("source822_check=research/helper/822_cold_first_readback/check_first_row.py sha=bff6b889c5bca3cd2b364b8326c5f053c537885a")
    print("source822_template=research/helper/822_cold_first_readback/mislabel_20col_template.md sha=f1376c6afd0203cbeac631d64fcfca069ba878fd")
    rows=list(csv.reader(io.StringIO(HEADER792+"\n"+EXAMPLE792+"\n")))
    header=rows[0]
    print(f"header792_cols={len(header)} formal_nav_1pct_present={'formal_nav_1pct' in header}")
    print("header792="+HEADER792)
    ok,msgs=check822(rows)
    exit_code=0 if ok else 1
    for m in msgs: print("  "+m)
    print("FAIL" if not ok else "PASS")
    print(f"case drill_792_20col: expect=FAIL got_exit={exit_code} -> {'PASS' if exit_code==1 else 'FAIL'}")
    ann=(HERE/"mislabel_drill_example.md").read_text(encoding="utf-8")
    checks=[
        ("标注为演练", "演练" in ann and "非真实首记" in ann),
        ("标注日期为演练日2026-12-12", "2026-12-12" in ann),
        ("假设误用日2026-12-14写明", "2026-12-14" in ann),
        ("缺列事实formal_nav_1pct", "formal_nav_1pct" in ann and "20 列" in ann),
        ("禁止事后补造", "不得事后补造" in ann),
        ("c2缺失处置", "c2" in ann and "缺失" in ann),
        ("次日纠正812模板", "cold_shadow_template21.csv" in ann),
        ("校验FAIL输出粘贴", "FAIL 表头只有20列" in ann),
        ("无未填占位符", "____" not in ann and "____________" not in ann),
    ]
    for name,passed in checks:
        print(f"annotation_check[{name}]: {'PASS' if passed else 'FAIL'}")
    ann_ok=all(p for _,p in checks)
    print(f"annotation_checks={sum(p for _,p in checks)}/{len(checks)}")
    verdict = (exit_code==1) and ann_ok
    print("misuse_path_12_14_walkable="+("true" if verdict else "false"))
    print("verdict="+("PASS" if verdict else "FAIL"))
    return 0 if verdict else 1
if __name__=="__main__":
    sys.exit(main())
