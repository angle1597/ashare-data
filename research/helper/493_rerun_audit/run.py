#!/usr/bin/env python3
"""493 报告数字复跑抽检。

总体: 本地 hidden_files 下同时有 report.md+run.py+output.txt、目录名以
<编号>_ 开头、且 HELPER_TODO.md 该编号行标 ✅ 的报告 (同编号取首个目录)。
固定种子 20261212 随机抽 10 份; 每份复制到本目录 rerun_copies/ 后在副本里
重跑 run.py (不污染原目录), 对比:
  (a) 重跑 stdout+stderr vs 存档 output.txt (路径/行号归一化后逐行 diff);
  (b) report.md 表头 (P2 固定表段, 无 P2 取前25行) 关键数字
      (小数>=2位 或 整数>=100, 去日期/sha) 是否能在存档/重跑 output 中找到
      (按 token 小数位四舍五入匹配, 容忍 % 与小数互换及回撤无符号写法)。
跑不通 (超时/报错) 如实记录, 不算不一致。数字不编: 本脚本只打印实测。
用法: python3 run.py [HELPER_TODO.md路径]  (默认 helper-0807b 副本)
"""
import difflib, hashlib, os, random, re, shutil, subprocess, sys, time

SEED = 20261212
BASE = os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
HERE = os.path.dirname(os.path.abspath(__file__))
TODO = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    BASE, "helper-0807b/HELPER_TODO.md")
PY = sys.executable  # 各报告可复跑命令多为 python3; 60/479 按其报告用 venv
PY_BY_ITEM = {60: os.path.join(BASE, "helper-63/.venv/bin/python"),
              479: os.path.expanduser("~/workspace/expert-lane-B/venv/bin/python")}
TIMEOUT = 900

done = set()
for line in open(TODO, encoding="utf-8"):
    m = re.match(r"\s*(\d+)\.", line)
    if m and "✅" in line:
        done.add(int(m.group(1)))
seen = {}
for root, dirs, files in os.walk(BASE):
    if "rerun_copies" in root:
        continue
    if {"report.md", "run.py", "output.txt"} <= set(files):
        m = re.match(r"(\d+)_", os.path.basename(root))
        if m:
            n = int(m.group(1))
            if n in done and n not in seen:
                seen[n] = root
pop = sorted(seen)
sample = sorted(random.Random(SEED).sample(pop, 10))
print(f"POPULATION n={len(pop)} (本地三件套且TODO标✅, 同编号取首个) "
      f"seed={SEED} sample={sample}", flush=True)
print(f"PYTHON default={PY} by_item={PY_BY_ITEM} timeout_per_item={TIMEOUT}s",
      flush=True)

NUM = re.compile(r"-?\d+\.\d+|-?\d+")

def header_tokens(report):
    lines = report.splitlines()
    start = next((i for i, l in enumerate(lines) if "P2" in l), None)
    if start is None:
        seg = lines[:25]
    else:
        seg = []
        for l in lines[start:start + 60]:
            if seg and ("可复跑" in l or l.startswith("## ")):
                break
            seg.append(l)
    text = "\n".join(seg)
    text = re.sub(r"(?<![\d.])20\d\d[-/]\d\d[-/]\d\d", " ", text)  # 日期
    text = re.sub(r"(?<![\d.])20\d\d[-–—/]?\d{0,2}(?![\d.])", " ", text)  # 年份
    text = re.sub(r"[0-9a-f]{8,}", " ", text)                # sha/hex片段
    text = text.replace("angle1597", " ")
    text = text.replace("−", "-").replace(",", "")
    toks = []
    for t in NUM.findall(text):
        if "." in t:
            if len(t.split(".")[1]) >= 2:
                toks.append(t)
        elif abs(int(t)) >= 100:
            toks.append(t)
    return toks

def values(text):
    return [float(x) for x in NUM.findall(text.replace("−", "-").replace(",", ""))]

def token_in(tok, vals):
    dec = len(tok.split(".")[1]) if "." in tok else 0
    target = float(tok)
    for v in vals:
        for cand in (v, v * 100, v / 100):
            if round(cand, dec) == target or round(abs(cand), dec) == abs(target):
                return True
    return False

def normalize(text, paths):
    for p in paths:
        text = text.replace(p, "<DIR>")
    text = re.sub(r"<DIR>/run\.py:\d+", "<DIR>/run.py:L", text)
    text = re.sub(r"/[^\s:]*/run\.py:\d+", "<RUNPY>:L", text)
    return [l.rstrip() for l in text.splitlines() if l.strip()]

results = []
for n in sample:
    src = seen[n]
    name = os.path.basename(src)
    dst = os.path.join(HERE, "rerun_copies", name)
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    stored = open(os.path.join(src, "output.txt"), encoding="utf-8",
                  errors="replace").read()
    report = open(os.path.join(src, "report.md"), encoding="utf-8",
                  errors="replace").read()
    py = PY_BY_ITEM.get(n, PY)
    if not os.path.exists(py):
        py = PY
    cmds = [[py, "run.py"]]
    if n == 60:  # 存档=--self-test 与主跑拼接; paper/种子/63脚本在原位置
        paper = os.path.join(HERE, "rerun_copies", "60_paper")
        if os.path.exists(paper):
            shutil.rmtree(paper)
        shutil.copytree(os.path.join(BASE, "helper-60/paper"), paper)
        cmds = [[py, "run.py", "--self-test"],
                [py, "run.py", "--paper-dir", paper,
                 "--seed-candidates", os.path.join(
                     BASE, "helper-run-20261211-1427/10-62/62_cold_final/candidates.csv"),
                 "--paper-track", os.path.join(
                     BASE, "helper-63/63_paper_track/paper_track.py")]]
    elif n == 171:  # run.py 需 TODO 路径参数
        cmds = [[py, "run.py", TODO]]
    t0 = time.time()
    out, rc, status = "", None, "ok"
    try:
        for c in cmds:
            r = subprocess.run(c, cwd=dst, capture_output=True, text=True,
                               timeout=TIMEOUT)
            out += r.stdout + r.stderr
            rc = r.returncode
            if rc != 0:
                status = f"exit{rc}"
    except subprocess.TimeoutExpired as e:
        status = "timeout"
        out += (e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
    except Exception as e:  # noqa
        status = f"error:{type(e).__name__}:{e}"
    elapsed = round(time.time() - t0, 1)
    paths = [src, dst, os.path.join(BASE, "helper-60/paper"),
             os.path.join(HERE, "rerun_copies", "60_paper")]
    a, b = normalize(stored, paths), normalize(out, paths)
    diff = [l for l in difflib.unified_diff(a, b, lineterm="", n=0)
            if l[:1] in "+-" and l[:3] not in ("+++", "---")]
    toks = header_tokens(report)
    sv, rv = values(stored), values(out)
    in_s = [t for t in toks if token_in(t, sv)]
    in_r = [t for t in toks if token_in(t, rv)]
    miss_both = sorted(set(t for t in toks if t not in in_s and t not in in_r),
                       key=lambda x: float(x))
    miss_rerun = sorted(set(t for t in toks if t in in_s and t not in in_r),
                        key=lambda x: float(x))
    nonwarn = [l for l in diff if "RuntimeWarning" not in l
               and "All-NaN" not in l and "np.nanmax" not in l
               and "fn(sw(" not in l]
    print(f"ITEM {n} dir={os.path.relpath(src, BASE)} rerun={status} "
          f"elapsed={elapsed}s stored_lines={len(a)} rerun_lines={len(b)} "
          f"identical={a == b} diff_lines={len(diff)} "
          f"diff_nonwarn_lines={len(nonwarn)} "
          f"stored_sha12={hashlib.sha256(stored.encode()).hexdigest()[:12]} "
          f"rerun_sha12={hashlib.sha256(out.encode()).hexdigest()[:12]}", flush=True)
    print(f"  HEADER tokens={len(toks)} in_stored={len(in_s)} in_rerun={len(in_r)} "
          f"missing_from_both={miss_both} in_stored_not_rerun={miss_rerun}", flush=True)
    for l in nonwarn[:6]:
        print(f"  DIFF {l[:220]}", flush=True)
    if status != "ok":
        print(f"  RERUN_TAIL {out.strip().splitlines()[-3:] if out.strip() else []}",
              flush=True)
    results.append((n, status, a == b, len(diff), len(toks), len(in_s),
                    len(in_r), miss_both, miss_rerun))

ok = [r for r in results if r[1] == "ok"]
ident = [r for r in ok if r[2]]
print(f"SUMMARY sampled={len(results)} rerun_ok={len(ok)} "
      f"rerun_failed={len(results) - len(ok)} identical_output={len(ident)} "
      f"diff_output={len(ok) - len(ident)} "
      f"items_with_header_token_missing_from_both="
      f"{sum(1 for r in results if r[7])} "
      f"items_with_header_token_in_stored_not_rerun="
      f"{sum(1 for r in results if r[8])}")
