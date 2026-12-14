#!/usr/bin/env python3
"""2442: build research/helper/00_index.md from HELPER_TODO checkmarks + local helper*/results.json.
Terminal median: best-effort extraction, source JSON path recorded; missing -> 未核实.
No new backtest. Formal passing candidates = 0 (per TODO/report口径); item 62 noted as cold 8-slot candidate (downgraded).
"""
import glob, json, os, re, sys
from pathlib import Path

WS = Path.home() / "workspace"
TODO = Path(sys.argv[1]) if len(sys.argv) > 1 else WS / "helper2442" / "HELPER_TODO.md"
OUT_INDEX = WS / "helper2442" / "00_index.md"
OUT_JSON = WS / "helper2442" / "results.json"

def esc(s):
    return s.replace("|", "｜").replace("\n", " ").strip()

def parse_todo(text):
    rows = []
    for line in text.splitlines():
        m = re.match(r"^(\d+)\.\s*(.*)$", line)
        kind = "num"
        if not m:
            m = re.match(r"^([PK]\d+)\s+(.*)$", line)
            kind = "pref"
            # skip the P1-P3 work-spec patch lines (no checkmark anyway) - kept only if checked
        if not m or "✅" not in line:
            continue
        num, rest = m.group(1), m.group(2)
        topic, concl = rest.split("✅", 1)
        topic = re.sub(r"\s*交付\s*research/helper/\S+", "", topic).strip()
        topic = re.sub(r"\s*交\s*research/helper/\S+", "", topic).strip()
        # theme = first clause, cap length
        theme = re.split(r"[。；]", topic)[0].strip()
        if len(theme) > 80:
            theme = theme[:80] + "…"
        concl = re.sub(r"^\s*\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}\s*", "", concl).strip()
        rows.append({"num": num, "kind": kind, "theme": theme, "conclusion": concl})
    # prefix items first (P1..P5,K1,K2), then numeric in file order (duplicates kept)
    pref = [r for r in rows if r["kind"] == "pref"]
    numr = [r for r in rows if r["kind"] == "num"]
    return pref + numr

MED_KEYS = {"med", "median", "terminal_med", "med_terminal", "fin_med", "terminal_median"}
BAD = ("rand", "eqw", "bench", "seg", "year", "loyo", "odd", "even", "half", "p10", "p90", "mdd", "wk_t", "diff", "excess", "ratio", "share", "contrib", "trades", ".n.", "eff_", "roll", "price", "rows", "halves", "series", "holds", "entries", "cand", "icc", "corr", "rho", "_sd", "vol", "sharpe")
GOOD = ("baseline", "base", "main", "cold", "strat", "center", "中心")

def extract_terminal(obj):
    cands = []
    def walk(o, path):
        if isinstance(o, dict):
            for k, v in o.items():
                p = f"{path}.{k}" if path else str(k)
                if str(k) in MED_KEYS and isinstance(v, (int, float)) and not isinstance(v, bool) and 0.001 < v < 20:
                    low = p.lower()
                    score = 0
                    if "0.005" in low or "c0.005" in low or "cost0.005" in low: score += 10
                    if "0.0025" in low or "0.01" in low: score -= 6
                    for g in GOOD:
                        if g in low: score += 3
                    parent = low[: -len(str(k)) - 1] if "." in low else ""
                    if any(b in low for b in BAD) or not (
                        parent.endswith(("0.005", ".term", "net_term", "terminal", "baseline", "cold", "summary", "full", "baseline_full", "cold_full"))):
                        walk(v, p); continue
                    if not ("p10" in o and "p90" in o):
                        walk(v, p); continue
                    score += 2
                    cands.append((score, -len(p), p, v))
                walk(v, p)
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f"{path}[{i}]")
    walk(obj, "")
    if not cands:
        return None, None
    cands.sort(reverse=True)
    return cands[0][3], cands[0][2]

def main():
    text = TODO.read_text(encoding="utf-8", errors="replace")
    rows = parse_todo(text)
    # map local results.json -> item number
    res_map = {}
    files = sorted(f for f in glob.glob(str(WS / "helper*" / "results.json")) if "helper2442" not in f)
    for f in files:
        d = os.path.basename(os.path.dirname(f))
        m = re.match(r"^helper-?(\d+)", d)
        if m:
            res_map.setdefault(str(int(m.group(1))), f)
    n_res = n_term = 0
    for r in rows:
        r["terminal"] = None; r["terminal_src"] = None; r["results_file"] = None
        f = res_map.get(r["num"]) if r["kind"] == "num" else None
        if f:
            r["results_file"] = os.path.basename(os.path.dirname(f)) + "/results.json"
            n_res += 1
            try:
                val, src = extract_terminal(json.load(open(f, encoding="utf-8")))
            except Exception as e:
                val, src = None, f"parse_error:{e}"
            if val is not None:
                r["terminal"] = val; r["terminal_src"] = src; n_term += 1
        if r["num"] == "62":
            r["pass"] = "否（冷门八槽候选，降级注记；正式过线0）"
        else:
            r["pass"] = "否（正式过线0）"
    stats = {
        "todo_bytes": len(text.encode()), "completed_rows": len(rows),
        "prefix_rows": sum(1 for r in rows if r["kind"] == "pref"),
        "numbered_rows": sum(1 for r in rows if r["kind"] == "num"),
        "local_results_json_files": len(files),
        "completed_with_results_json": n_res,
        "completed_with_terminal_median": n_term,
        "formal_passing": 0,
    }
    lines = []
    lines.append("# HELPER 已完成项索引（00_index）")
    lines.append("")
    lines.append(f"生成：第2442项。数据源：research/HELPER_TODO.md 打勾行（✅）＋本地 ~/workspace/helper*/results.json（{len(files)} 个文件）。")
    lines.append(f"覆盖：已完成项 {len(rows)} 行（编号项 {stats['numbered_rows']}＋P/K 前缀项 {stats['prefix_rows']}，重复编号保留两行）；"
                 f"有本地 results.json {n_res} 项；提取到终值中位 {n_term} 项；其余终值中位写「未核实」（本地无 results.json 或字段不含终值中位，不编造）。")
    lines.append("终值中位为 results.json 内尽力提取（优先 0.5% 成本/baseline 路径的 med 字段），括号内为 JSON 来源路径；多变体文件取该路径一格，不代表全表最优。")
    lines.append("是否过线按 TODO/报告口径：正式过线 0；第62项冷门八槽为候选带降级注记，不算正式过线。")
    lines.append("")
    lines.append("| 编号 | 主题 | 一句结论（✅原文） | 终值中位 | 是否过线 |")
    lines.append("|---|---|---|---|---|")
    for r in rows:
        term = f"{r['terminal']:.4f}（{esc(r['terminal_src'])}）" if r["terminal"] is not None else "未核实"
        lines.append(f"| {r['num']} | {esc(r['theme'])} | {esc(r['conclusion'])} | {term} | {r['pass']} |")
    OUT_INDEX.write_text("\n".join(lines) + "\n", encoding="utf-8")
    OUT_JSON.write_text(json.dumps({"stats": stats, "rows_with_terminal": [
        {"num": r["num"], "terminal": r["terminal"], "src": r["terminal_src"], "file": r["results_file"]}
        for r in rows if r["terminal"] is not None]}, ensure_ascii=False, indent=1), encoding="utf-8")
    for k, v in stats.items():
        print(f"{k}={v}")
    print(f"index_lines={len(lines)} index_bytes={OUT_INDEX.stat().st_size}")
    print("sample_terminal_rows:")
    for r in rows:
        if r["terminal"] is not None:
            print(f"  {r['num']}: {r['terminal']:.4f} <- {r['results_file']}:{r['terminal_src']}")

if __name__ == "__main__":
    main()
