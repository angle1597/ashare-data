#!/usr/bin/env python3
"""2561 中证1000本体数据缺口: 本地盘点脚本 (盘点非回测).

扫描 workspace 文件名与小文本内容中的 中证1000/000852 相关痕迹,
检查面板/引擎 npz 的键名有无指数成分/权重/指数行情.
不联网, 不编指数收益. 输出 output.txt + results.json (同目录).
WORKSPACE 环境变量可覆盖扫描根 (默认 ~/workspace); 本目录自身排除以免自引用漂移.
"""
import collections
import gzip
import json
import os
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("WORKSPACE", Path.home() / "workspace")).resolve()
PATTERNS = ["中证1000", "中证 1000", "000852", "csi1000", "csi 1000", "zz1000"]
PAT_BYTES = [p.encode("utf-8") for p in PATTERNS]
PAT_LOWER = [p.lower() for p in PATTERNS]
TEXT_EXT = {".md", ".py", ".txt", ".json", ".csv", ".yaml", ".yml", ".toml"}
DATA_EXT = {".npz", ".csv", ".parquet", ".xlsx", ".xls", ".gz", ".pkl", ".feather"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv"}
MAX_TEXT = 2_000_000
PANEL_FILES = [
    "18w-work/data/cache_full5_v2.npz",
    "18w-work/bs_aligned_v2.npz",
    "18w-work/turn_aligned_v2.npz",
]
INDEX_KEY_HINTS = ["index", "constituent", "weight", "000852", "zz1000", "成分", "权重", "指数"]


def name_hit(name: str) -> bool:
    low = name.lower()
    return any(p in low for p in PAT_LOWER)


def main() -> int:
    lines = []
    def emit(s=""):
        lines.append(s)
        print(s)

    emit("2561 中证1000本体数据缺口 本地盘点 (盘点非回测, 不联网, 无指数收益数字)")
    emit(f"scan_root={ROOT} exists={ROOT.exists()}")

    total_files = 0
    text_scanned = 0
    text_skipped_big = 0
    fname_hits = []
    content_hits = []
    data_fname_hits = []
    generic_constituent_fname = []
    content_by_ext = collections.Counter()
    content_by_top = collections.Counter()
    fname_by_ext = collections.Counter()

    if ROOT.exists():
        for dirpath, dirnames, filenames in os.walk(ROOT):
            dp = Path(dirpath)
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            if dp == HERE or HERE in dp.parents:
                dirnames[:] = []
                continue
            for fn in filenames:
                p = dp / fn
                if p.parent == HERE:
                    continue
                total_files += 1
                rel = str(p.relative_to(ROOT))
                ext = p.suffix.lower()
                if name_hit(fn):
                    fname_hits.append(rel)
                    fname_by_ext[ext or "(none)"] += 1
                    if ext in DATA_EXT:
                        data_fname_hits.append(rel)
                if any(k in fn for k in ("成分", "constituent")) or "权重" in fn:
                    generic_constituent_fname.append(rel)
                if ext in TEXT_EXT:
                    try:
                        size = p.stat().st_size
                    except OSError:
                        continue
                    if size > MAX_TEXT:
                        text_skipped_big += 1
                        continue
                    text_scanned += 1
                    try:
                        blob = p.read_bytes().lower()
                    except OSError:
                        continue
                    if any(b in blob for b in PAT_BYTES) or b"csi1000" in blob or b"zz1000" in blob:
                        content_hits.append(rel)
                        content_by_ext[ext] += 1
                        content_by_top[rel.split("/")[0]] += 1

    fname_hits.sort(); content_hits.sort(); data_fname_hits.sort()
    generic_constituent_fname.sort()

    emit("")
    emit("== 漏斗 (文件检索计数) ==")
    emit(f"total_files_seen={total_files}")
    emit(f"text_files_scanned(<=2MB)={text_scanned} text_skipped_big={text_skipped_big}")
    emit(f"filename_hits(中证1000/000852/csi1000/zz1000)={len(fname_hits)} by_ext={dict(sorted(fname_by_ext.items()))}")
    emit(f"content_hits={len(content_hits)} by_ext={dict(sorted(content_by_ext.items()))}")
    emit(f"content_hits_by_topdir={dict(content_by_top.most_common(15))}")
    emit(f"data_file_filename_hits={len(data_fname_hits)}")
    emit(f"generic_constituent_or_weight_filename={len(generic_constituent_fname)}")
    emit("")
    emit("filename_hits_sample(<=30):")
    for r in fname_hits[:30]:
        emit(f"  {r}")
    emit("data_file_filename_hits_all:")
    for r in data_fname_hits:
        emit(f"  {r}")
    emit("generic_constituent_or_weight_filename_sample(<=30):")
    for r in generic_constituent_fname[:30]:
        emit(f"  {r}")
    emit("content_hits_sample(<=30):")
    for r in content_hits[:30]:
        emit(f"  {r}")

    emit("")
    emit("== 面板/引擎 npz 键名盘点 (2555 已核, 本轮复核键名) ==")
    panel = {}
    for rel in PANEL_FILES:
        p = ROOT / rel
        if not p.exists():
            panel[rel] = {"exists": False}
            emit(f"{rel}: MISSING")
            continue
        try:
            keys = zipfile.ZipFile(p).namelist()
        except Exception as e:  # noqa: BLE001
            panel[rel] = {"exists": True, "error": str(e)}
            emit(f"{rel}: ERROR {e}")
            continue
        idx_keys = [k for k in keys if any(h in k.lower() for h in INDEX_KEY_HINTS)]
        panel[rel] = {"exists": True, "keys": keys, "index_like_keys": idx_keys,
                      "size_bytes": p.stat().st_size}
        emit(f"{rel}: keys={keys} index_like_keys={idx_keys}")

    emit("")
    emit("== data-3y 主板日线表头 ==")
    csv_rel = "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
    csv_p = ROOT / csv_rel
    header = None
    if csv_p.exists():
        try:
            with gzip.open(csv_p, "rt", encoding="utf-8", errors="replace") as f:
                header = f.readline().strip()
        except OSError as e:
            header = f"ERROR {e}"
    emit(f"{csv_rel}: header={header}")

    emit("")
    emit("== 本地 akshare 指数接口盘点 (仅查本地包源码函数名, 不联网调用) ==")
    ak_funcs = []
    ak_dir = ROOT / ".venv-realtime/lib/python3.12/site-packages/akshare/index"
    wanted = ["index_stock_cons_csindex", "index_stock_cons_weight_csindex",
              "index_stock_cons", "index_stock_cons_sina", "index_hist_csindex",
              "index_zh_hist_em", "index_zh_daily_sina", "index_zh_daily_em",
              "index_zh_daily_tx"]
    if ak_dir.exists():
        import ast
        for py in sorted(ak_dir.glob("*.py")):
            try:
                tree = ast.parse(py.read_text(encoding="utf-8", errors="ignore"))
            except (OSError, SyntaxError):
                continue
            for node in tree.body:
                if isinstance(node, ast.FunctionDef) and node.name in wanted:
                    ak_funcs.append(f"{py.name}:{node.name}({','.join(a.arg for a in node.args.args)})")
    for f in sorted(set(ak_funcs)):
        emit(f"  {f}")
    emit(f"akshare_index_funcs_found={len(set(ak_funcs))} (接口存在性本地已核; 对000852可得性/字段/历史深度未联网核实)")

    has_panel_index = any(v.get("index_like_keys") for v in panel.values())
    emit("")
    emit("== 判定 ==")
    emit(f"panel_has_index_keys={has_panel_index}")
    emit(f"data_files_named_for_zz1000={len(data_fname_hits)}")
    emit("local_zz1000_constituents_pit=未核实到本地数据文件 (见上计数; 内容命中多为报告/TODO提及, 非成分数据本身, 逐文件性质未逐一核实)")
    emit("local_zz1000_weights=未核实到本地数据文件")
    emit("local_zz1000_index_daily_returns=未核实到本地数据文件; 本盘点不提供任何指数收益数字")
    emit("formal_pass=0 (盘点非回测)")

    results = {
        "topic": 2561,
        "kind": "inventory_not_backtest",
        "scan_root": str(ROOT),
        "patterns": PATTERNS,
        "total_files_seen": total_files,
        "text_files_scanned": text_scanned,
        "text_skipped_big": text_skipped_big,
        "filename_hits": len(fname_hits),
        "filename_hits_by_ext": dict(sorted(fname_by_ext.items())),
        "filename_hits_sample": fname_hits[:30],
        "content_hits": len(content_hits),
        "content_hits_by_ext": dict(sorted(content_by_ext.items())),
        "content_hits_by_topdir_top15": dict(content_by_top.most_common(15)),
        "content_hits_sample": content_hits[:30],
        "data_file_filename_hits": data_fname_hits,
        "generic_constituent_or_weight_filename_count": len(generic_constituent_fname),
        "generic_constituent_or_weight_filename_sample": generic_constituent_fname[:30],
        "panel_npz": panel,
        "panel_has_index_keys": has_panel_index,
        "data3y_header": header,
        "akshare_local_index_funcs": sorted(set(ak_funcs)),
        "local_constituents_pit": "not_found_in_inventory_unverified_per_file",
        "local_weights": "not_found_in_inventory_unverified_per_file",
        "local_index_daily": "not_found_in_inventory_unverified_per_file",
        "index_return_numbers": None,
        "formal_pass": 0,
    }
    (HERE / "output.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (HERE / "results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
