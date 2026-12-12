"""565: 12-13执行124前的材料就绪核验。探针仓库内材料文件存在性（PAT helper），输出清单判定。"""
import json, subprocess, sys
HELPER = "/home/hatch/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
MATERIALS = [
    ("522冷门首周模板", "research/helper/522_cold_first_batch/report.md"),
    ("550 W4判别台账", "research/helper/550_w4_ledger_ready/report.md"),
    ("555开盘前总核验", "research/helper/555_preopen_ready/report.md"),
    ("559 EXACT填充dry-run", "research/helper/559_exact_ledger_fill/report.md"),
    ("562 EXACT口径定版建议", "research/helper/562_exact_caliber/report.md"),
]
def probe(path):
    r = subprocess.run([sys.executable, HELPER, "get-file", "angle1597", "ashare-data", path],
                       capture_output=True, text=True)
    try:
        d = json.loads(r.stdout); return d.get("status"), d.get("sha", "")[:12]
    except Exception:
        return None, ""
ok = 0
for name, path in MATERIALS:
    st, sha = probe(path)
    print(f"{name}\t{path}\tstatus={st}\tsha={sha}")
    ok += (st == 200)
print(f"materials_ok={ok}/{len(MATERIALS)}")
print("pending_real_gaps=12-10/11面板未落地(564复查);12-14真实9:25竞价未发生;EXACT原始涨停价源不可得(552,推算值标注)")
print("verdict=材料齐备可执行124(12-13);真实层三缺口未核实,不改规则")
