#!/usr/bin/env python3
"""第170项:12-13 dry-run前夜输入复核(只读PAT get-file)。
结合161/160/135/144/129原文,列124执行日(2026-12-13)三链路可验上限与硬缺口,
确认失败记录模板就绪。不重跑记录器/工作流,不改工作流/规则,不跑新回测。
用法: python3 research/helper/170_dryrun_eve_check/run.py
"""
import csv, datetime, io, json, os, re, subprocess, sys

HELPER = os.path.expanduser(
    "~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
SOURCES = [
    ("TODO", "research/HELPER_TODO.md"),
    ("161", "research/helper/161_daily_landing/report.md"),
    ("160", "research/helper/160_dryrun_schedule/report.md"),
    ("135", "research/helper/135_dryrun_inputs/report.md"),
    ("144", "research/helper/144_workflow_check/report.md"),
    ("129", "research/helper/129_dryrun_prereg/report.md"),
    ("129清单", "research/helper/129_dryrun_prereg/checklist.csv"),
]
# 129/160失败记录模板六行(原文关键前缀)
TEMPLATE = ["[失败记录]", "输入：", "期望：", "实际：", "影响：", "处置："]
# 各来源须命中的原文关键词(命中才支撑报告结论,未命中标未核实)
KEYS = {
    "161": ["latest=2026-12-08", "count[2026-12-10]=0", "count[2026-12-11]=0",
            "cold_2026-12-10.json status=404", "w4_2026-12-11.json status=404",
            "均不可更新"],
    "160": ["回放通过、真实竞价未核实", "B03", "不重跑工作流、不改工作流",
            "09:00", "17:00"],
    "135": ["22 OK", "本地依赖 5/5", "真实9:25竞价快照：缺",
            "12-10/12-11日线：缺", "到期回填演练样本：未核实",
            "P01/P02准备项未做"],
    "144": ["以 `crawl-auction` 为准", "不可互换", "30 1 * * 1-5",
            "12-13（周日）两条定时都不会触发", "48721798911"],
    "129": ["候选生成", "竞价快照", "到期回填", "失败记录格式",
            "结论上限为「回放通过、真实竞价未核实」"],
}

def fetch(path):
    r = subprocess.run([sys.executable, HELPER, "get-file",
                        "angle1597", "ashare-data", path],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0 and ("403" in r.stderr or "429" in r.stderr
                              or '"status": 403' in r.stdout
                              or '"status": 429' in r.stdout):
        print(f"STOP 403/429 at {path}: 停并记录,不绕过")
        sys.exit(3)
    try:
        d = json.loads(r.stdout)
        return d.get("status"), d.get("content", "")
    except Exception:
        return None, ""

def main():
    if not os.path.exists(HELPER):
        print(f"PAT helper不存在: {HELPER} -> 全部未核实")
        return 2
    texts = {}
    ok = 0
    for tag, path in SOURCES:
        status, content = fetch(path)
        texts[tag] = content
        if status == 200 and content:
            ok += 1
            print(f"OK   {tag:6s} {path} chars={len(content)}")
        else:
            print(f"MISS {tag:6s} {path} status={status} 未核实")
    print(f"sources ok={ok}/{len(SOURCES)}")

    for d in ("2026-12-13", "2026-12-14"):
        dt = datetime.date.fromisoformat(d)
        print(f"date {d} weekday={dt.strftime('%A')}")

    todo = texts["TODO"]
    nums = [int(m.group(1)) for m in re.finditer(r"^(\d+)\.", todo, re.M)]
    line124 = next((ln for ln in todo.splitlines() if ln.startswith("124.")), "")
    print(f"todo max_item={max(nums) if nums else '未核实'} "
          f"item170_in_todo={'170.' in todo} "
          f"item124_checked={'✅' in line124}")
    print(f"todo124={line124[:60]}")

    for tag, keys in KEYS.items():
        hit = [k for k in keys if k in texts[tag]]
        print(f"keys {tag} hit={len(hit)}/{len(keys)}"
              + (f" miss={[k for k in keys if k not in texts[tag]]}"
                 if len(hit) < len(keys) else ""))

    for tag in ("129", "160"):
        hit = [k for k in TEMPLATE if k in texts[tag]]
        print(f"failure_template {tag} fields={len(hit)}/{len(TEMPLATE)}")

    rows = list(csv.DictReader(io.StringIO(texts["129清单"])))
    chains = {}
    for r in rows:
        chains[r["chain"]] = chains.get(r["chain"], 0) + 1
    unverified = sum(1 for r in rows if r["result"] == "未核实")
    b03 = next((r for r in rows if r["id"] == "B03"), {})
    print(f"checklist rows={len(rows)} chains={chains} "
          f"result_unverified={unverified}/{len(rows)} "
          f"B03_result={b03.get('result', '未核实')}")

    print("chain_limits 2026-12-13 (Sunday):")
    print(" A 候选生成 上限=回放63信号日2026-12-09期望0/120信号日2026-12-08期望55"
          " 硬缺口=12-10/12-11全市场日线未落地(161),最新候选不可生成")
    print(" B 竞价快照 上限=历史回放演练(B01/B02/B04) 硬缺口=真实9:25竞价缺(135),"
          "周日两条9:30工作流不触发(144),B03固定未核实待12-14")
    print(" C 到期回填 上限=历史/合成样本演练+在持2只只读(到期2026-12-23)"
          " 硬缺口=演练样本未命名未核实(135),成本口径数值未核实(129),"
          "12-10/11收盘缺致在持表现回填不可更新(161)")
    print("workflow 主源=crawl-auction(eltdx->Release auc_YYYYMM.parquet)"
          " 备查=auction-0930不可互换(144); 12-11手动跑failure run=48721798911"
          " 原因/启用状态未核实,不重跑不改工作流")
    print("prep P01/P02(备份哈希/独立dry-run目录)135称未做,须12-13 09:00先做(160)")
    print("conclusion 上限=回放通过、真实竞价未核实;三链路真实层均不可在12-13判定")
    return 0

if __name__ == "__main__":
    sys.exit(main())
