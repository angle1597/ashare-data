#!/usr/bin/env python3
"""5735 腾讯端点出处本地证据搜寻实证（只读，不联网、不真抓、不编 URL）。

背景：5730 段A A1 blocker=端点出处 unverified（本地 5720/5725 无真实端点记录，
禁凭记忆拼 URL）。本脚本只搜本地既有记录，回答：更早的腾讯探活记录/脚本里，
端点出处（函数名/库名/真实 URL）是否可核实。

搜寻范围（白名单，防误扫密钥）：
  1) ~/workspace/*_task/{report.md,run.py,output.txt}（排除本项 5735_task 自身）
  2) 本地已装 akshare 两个源码文件 + dist-info METADATA 的 Name/Version 行
明确不扫：custom-connectors/、.env*、credentials*、*secret*、*.pem/*.key、
  data-3y/、custom-skills/、goals/ 及其余目录。命中只报文件名与计数；
  证据行只摘白名单模式（URL/host/版本/模块行），不摘任意行内容。
"""
import hashlib
import os
import re
import socket
import sys
from collections import Counter
from pathlib import Path

# 本项不联网：封 socket，任何误联网直接抛错（与 5730 清单口径一致）
socket.socket = lambda *a, **k: (_ for _ in ()).throw(
    RuntimeError("5735 socket banned: local-only search"))

WS = Path.home() / "workspace"
SELF = "5735_task"
KEYWORDS = ["stock_zh_a_hist_tx", "proxy.finance.qq.com", "ifzqgtimg",
            "gtimg", "newfqkline", "腾讯"]
FILES = ["report.md", "run.py", "output.txt"]
ABSENT_CHECK = ["5680_task", "5685_task", "5720_task", "5725_task", "5730_task"]
MOCK_CHECK = ["5695_task", "5700_task", "5705_task", "5707_task"]
URL_RE = re.compile(r"https://[^\s\"'`)，。；]+")

checks = []


def check(name, ok, detail=""):
    checks.append((name, bool(ok)))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f" :: {detail}" if detail else ""))


def read(p):
    try:
        return p.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def sha256(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    print("== 5735 腾讯端点出处本地证据搜寻（只读/不联网）==")

    # ---- 1) 全量 task 目录关键词搜寻 ----
    task_dirs = sorted(d for d in WS.glob("*_task") if d.is_dir() and d.name != SELF)
    scanned = []
    hits = {kw: [] for kw in KEYWORDS}
    for d in task_dirs:
        for fn in FILES:
            p = d / fn
            if p.is_file():
                scanned.append(p)
                t = read(p)
                for kw in KEYWORDS:
                    if kw in t:
                        hits[kw].append(f"{d.name}/{fn}")
    print(f"\n[1] 搜寻范围: *_task 目录 {len(task_dirs)} 个（排除 {SELF}），"
          f"文件 {len(scanned)} 个（每目录至多 report.md/run.py/output.txt）")
    for kw in KEYWORDS:
        print(f"  关键词 {kw!r}: 命中文件 {len(hits[kw])} 个 -> {hits[kw]}")
    tx_dirs = sorted({h.split('/')[0] for h in hits["stock_zh_a_hist_tx"]})
    print(f"  含函数名 stock_zh_a_hist_tx 的 task 目录: {tx_dirs}")

    # ---- 2) 缺失目录核查（任务点名的 5680/5685 与 5730 链 5720/5725/5730）----
    print("\n[2] 本地缺失目录核查（不存在=本地无记录，不等于仓库无）:")
    for name in ABSENT_CHECK:
        print(f"  {name}: 本地存在={ (WS / name).is_dir() }")
    print("  注: 5730 report 本轮经 PAT 拉自仓库 research/helper/5730_task/report.md"
          "（/tmp 临时件），不计入本地搜寻；其 A1 原文称本地 5720/5725 无真实端点记录。")

    # ---- 3) 一手证据摘录（白名单行）----
    print("\n[3] 一手探活记录证据（5660/5665/5670，原文摘录）:")
    r5660 = read(WS / "5660_task/report.md")
    urls_5660 = sorted(set(URL_RE.findall(r5660)))
    print(f"  5660 report.md 中完整 https URL: {urls_5660}")
    for task in ["5660_task", "5665_task", "5670_task"]:
        out = read(WS / task / "output.txt")
        ver = re.search(r"^akshare (\S+)$", out, re.M)
        mod = re.search(r"chosen source: (\S+) module=(\S+)", out)
        src = re.search(r"source contains 'proxy\.finance\.qq\.com': (\w+)", out)
        print(f"  {task}/output.txt: akshare版本={ver.group(1) if ver else '未找到'} "
              f"函数={mod.group(1) if mod else '未找到'} "
              f"模块={mod.group(2) if mod else '未找到'} "
              f"源码含proxy.finance.qq.com={src.group(1) if src else '未找到'}")
    out5670 = read(WS / "5670_task/output.txt")
    http_pairs = Counter(re.findall(r"host=(\S+) status=(\d+)", out5670))
    print(f"  5670 output.txt 实测 HTTP 记录: {dict(sorted(http_pairs.items()))} "
          f"合计={sum(http_pairs.values())} 次")
    for task in ["5660_task", "5665_task", "5670_task"]:
        rep = read(WS / task / "report.md")
        m = re.search(r"探活 (2026-[0-9.\-–/]+)", rep)
        print(f"  {task}/report.md 探活区间标注: {m.group(1) if m else '未找到'}")

    # ---- 4) 本地已装 akshare 源码出处（只读文件，不 import、不调用）----
    print("\n[4] 本地已装 akshare 源码出处（只读，不 import/不调用/不联网）:")
    site = sorted(WS.glob(".venv-realtime/lib/python*/site-packages"))
    src_tx = src_idx = meta = None
    if site:
        base = site[0]
        src_tx = base / "akshare/stock/quote/stock_hist_tx.py"
        src_idx = base / "akshare/index/index_stock_zh.py"
        metas = sorted(base.glob("akshare-*.dist-info/METADATA"))
        meta = metas[0] if metas else None
    lib_urls = {}
    if meta and meta.is_file():
        mt = read(meta)
        name = re.search(r"^Name: (.+)$", mt, re.M)
        ver = re.search(r"^Version: (.+)$", mt, re.M)
        print(f"  dist-info: Name={name.group(1) if name else '?'} "
              f"Version={ver.group(1) if ver else '?'} ({meta.parent.name})")
    for label, p in [("stock_hist_tx.py", src_tx), ("index_stock_zh.py", src_idx)]:
        if p and p.is_file():
            t = read(p)
            # 只摘 url = "..." 赋值行中的腾讯系端点（qq.com/gtimg.cn），
            # 不摘 docstring 页面链接、不打印同文件其它源 URL（只计数）
            all_assigns = re.findall(r'^\s*url = "(https://[^"]+)"', t, re.M)
            assigns = [u for u in all_assigns if "qq.com" in u or "gtimg" in u]
            lib_urls[label] = assigns
            print(f"  akshare/.../{label}: 腾讯系url赋值={assigns} "
                  f"（同文件其它源url赋值 {len(all_assigns) - len(assigns)} 个，不摘录）"
                  f" sha256={sha256(p)}")
        else:
            lib_urls[label] = []
            print(f"  akshare/.../{label}: 本地未找到（未核实）")
    if src_tx and src_tx.is_file():
        t = read(src_tx)
        fn = re.search(r"^def (stock_zh_a_hist_tx)\(", t, re.M)
        params = re.findall(r'^\s+"(_var|param|r)":', t, re.M)
        print(f"  stock_hist_tx.py 函数定义: {fn.group(1) if fn else '未找到'}; "
              f"kline 请求 params 键（源码字面）: {params}; "
              f"调用 get_tx_start_year={'get_tx_start_year(' in t}")

    # ---- 5) mock/守卫链 URL 核查（5695/5700/5705/5707 应无真实 URL）----
    print("\n[5] mock/守卫链真实 URL 核查:")
    for task in MOCK_CHECK:
        found = []
        for fn in FILES:
            p = WS / task / fn
            if p.is_file():
                found += [u for u in URL_RE.findall(read(p))
                          if "qq.com" in u or "gtimg" in u]
        print(f"  {task}: 腾讯系真实 URL {len(found)} 个 {sorted(set(found))}")

    # ---- 6) 证据分级判定 ----
    print("\n[6] 证据分级（A=完整URL+库版本+函数模块+实测HTTP; B=host/函数+实测; "
          "C=仅转述提及; D=无记录/mock占位）:")
    kline_url = "https://proxy.finance.qq.com/ifzqgtimg/appstock/app/newfqkline/get"
    week_url = "https://web.ifzq.gtimg.cn/other/klineweb/klineWeb/weekTrends"
    grade_rows = [
        ("5660_task", "A", "report 记完整 kline URL + output 版本/模块/源码含 host + 5/5 探活"),
        ("5665_task", "B", "output 版本/模块/源码含 host + 5/5 探活；report 无完整 URL"),
        ("5670_task", "A-", "双 host 实测 HTTP 20/20 status=200 + 版本/模块；report 无完整 path"),
        ("本地 akshare 1.20.76 源码", "A", "两端点 url 赋值字面 + 函数定义 + sha256 可复算"),
        ("5662/5667/5672_task", "C", "仅转述 5660/5665/5670 结论，无新出处"),
        ("5695/5700/5705/5707_task", "D", "mock/守卫链，无腾讯系真实 URL（见 [5]）"),
        ("5680/5685/5720/5725/5730_task", "D", "本地目录不存在（见 [2]），本地无记录"),
        ("腾讯官方文档", "D", "本地搜寻范围内无官方文档出处记录（未核实其存在与否）"),
    ]
    for who, g, why in grade_rows:
        print(f"  [{g}] {who}: {why}")

    # ---- 7) 机检 ----
    print("\n[7] 机检:")
    check("5660 report 完整 URL 与 akshare 源码 kline url 赋值逐字一致",
          urls_5660 == [kline_url] and lib_urls.get("stock_hist_tx.py") == [kline_url],
          f"5660={urls_5660} lib={lib_urls.get('stock_hist_tx.py')}")
    check("akshare 源码含第二端点 weekTrends url 赋值",
          week_url in lib_urls.get("index_stock_zh.py", []),
          f"lib={lib_urls.get('index_stock_zh.py')}")
    check("5670 实测 HTTP 双 host 各 10 次全 200",
          http_pairs.get(("proxy.finance.qq.com", "200")) == 10
          and http_pairs.get(("web.ifzq.gtimg.cn", "200")) == 10
          and sum(http_pairs.values()) == 20)
    check("5660/5665/5670 三处 output 版本均为 1.20.76 且模块一致",
          all("akshare 1.20.76" in read(WS / t / "output.txt")
              and "module=akshare.stock.quote.stock_hist_tx" in read(WS / t / "output.txt")
              for t in ["5660_task", "5665_task", "5670_task"]))
    check("函数名命中目录恰为 5660/5662/5665/5670",
          tx_dirs == ["5660_task", "5662_task", "5665_task", "5670_task"], str(tx_dirs))
    check("5680/5685/5720/5725/5730 本地均不存在",
          all(not (WS / n).is_dir() for n in ABSENT_CHECK))
    check("mock 链 5695/5700/5705/5707 无腾讯系真实 URL",
          all("qq.com" not in read(WS / t / fn) and "gtimg" not in read(WS / t / fn)
              for t in MOCK_CHECK for fn in FILES if (WS / t / fn).is_file()))
    n_pass = sum(1 for _, ok in checks if ok)
    print(f"\n机检合计: {n_pass}/{len(checks)} PASS")
    print("结论: A1 端点出处在本地可核实（akshare 1.20.76 源码双端点 + 5660 完整 URL "
          "+ 5670 双 host 实测 20/20 200）；但无腾讯官方文档出处、endpoint_id 未定版、"
          "且单只调用实为 2 次 HTTP（与 5730 探活 max_requests=1 形状冲突须先裁决），"
          "探活仍 NO-GO，formal_pass=0。")
    return 0 if n_pass == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
