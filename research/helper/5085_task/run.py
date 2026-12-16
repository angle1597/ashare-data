#!/usr/bin/env python3
"""5085: 全部已✅项关键数字自洽性抽查(run.py复跑对比output.txt)。

口径(先写明): 抽查前批 helper-20261216-1317 中10项(5062/5064/5066/5070/5073/
5076/5079/5080/5082/5084, 覆盖台账分组/滑点重算/等权基准/月度描述/行业中性/
价格门槛/随机对照/拥挤度/回撤复盘/K1K2复算不同类型)。
每项整目录复制到临时目录(含依赖的5062_task台账副本)后在副本内复跑 run.py,
原目录只读、不覆盖原output.txt/results.json; 子脚本超时300秒。
对比三层: (1)复跑stdout与原output.txt逐字/逐行; (2)数字token序列
(正则抽取, 顺序逐位比); (3)副本内被脚本改写的文件(output.txt/results.json等)
与原文件是否逐字一致。另扫描run.py的随机种子设定(5079重点)。
注: 个别脚本以绝对路径只读引用原台账/缓存(5064/5073等), 复跑仍读同一数据,
本项不验证数据本身真伪, 只验证"脚本+当前数据 -> output.txt"自洽。
formal_pass=0(自洽性审计, 非策略过线判定)。
"""
import difflib, hashlib, os, re, shutil, subprocess, sys, tempfile, time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
CANDS = [os.path.join(HERE, "..", "..", "helper-20261216-1317"),
         os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-20261216-1317")]
SRC = next((os.path.abspath(c) for c in CANDS if os.path.isdir(c)), None)
assert SRC, f"HOLD: source batch dir not found in {CANDS}"
TASKS = [5062, 5064, 5066, 5070, 5073, 5076, 5079, 5080, 5082, 5084]
TIMEOUT = 300  # seconds per sub-script
NUM = re.compile(r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?%?")
SEEDPAT = re.compile(r"(^.*\bSEED\b.*=.*$|default_rng\([^)]*\)|random\.seed\([^)]*\)|"
                     r"np\.random\.seed\([^)]*\)|seed\s*=\s*SEED|rng\.random)", re.M)
WRITEPAT = re.compile(r"['\"]w['\"]\s*\)|to_csv|np\.save")

def sha_text(s):
    return hashlib.sha256(s.encode("utf-8", "replace")).hexdigest()[:12]

def snapshot(d):
    out = {}
    for root, _, files in os.walk(d):
        for f in files:
            p = os.path.join(root, f)
            out[os.path.relpath(p, d)] = hashlib.sha256(open(p, "rb").read()).hexdigest()
    return out

NORM = []  # (literal path, placeholder) filled in main loop
def normalize(s):
    for lit, ph in NORM:
        s = s.replace(lit, ph)
    return s

def compare(label, orig, new):
    """orig/new: str. Print exact/line/numeric-token comparison.
    Return (exact, exact_after_path_normalization)."""
    exact = orig == new
    exact_norm = normalize(orig) == normalize(new)
    ol, nl = orig.splitlines(), new.splitlines()
    diff = [l for l in difflib.unified_diff(ol, nl, lineterm="", n=0)
            if l[:1] in "+-" and not l.startswith(("+++", "---"))]
    ot, nt = NUM.findall(normalize(orig)), NUM.findall(normalize(new))  # path digits excluded
    ndiff_pos = sum(1 for a, b in zip(ot, nt) if a != b) + abs(len(ot) - len(nt))
    print(f"  {label}: exact={exact} exact_after_path_norm={exact_norm} "
          f"orig_lines={len(ol)} new_lines={len(nl)} "
          f"diff_lines={len(diff)} num_tokens orig={len(ot)} new={len(nt)} "
          f"num_diff_positions={ndiff_pos} sha orig={sha_text(orig)} new={sha_text(new)}")
    for l in diff[:6]:
        print(f"    DIFF {normalize(l)[:220]}")
    if ndiff_pos and ot != nt:
        pairs = [(a, b) for a, b in zip(ot, nt) if a != b][:6]
        print(f"    NUMDIFF first_pairs(orig,new)={pairs}")
    return exact, exact_norm

print(f"5085 self-consistency spot-check src={SRC}")
print(f"python={sys.version.split()[0]} tasks={TASKS} timeout_per_task={TIMEOUT}s")
try:
    import numpy
    print(f"numpy={numpy.__version__}")
except Exception as e:
    print(f"numpy import failed: {e} (未核实)")
print("method: copy each task dir (+5062_task ledger dependency) to tempdir, "
      "rerun run.py there, originals untouched")

results = []
tmp = tempfile.mkdtemp(prefix="helper5085_")
try:
    # dependency copy for relative ../5062_task/ledger references
    shutil.copytree(os.path.join(SRC, "5062_task"), os.path.join(tmp, "5062_task"))
    for tid in TASKS:
        name = f"{tid}_task"
        orig_dir = os.path.join(SRC, name)
        orig_out = open(os.path.join(orig_dir, "output.txt"), encoding="utf-8").read()
        run_src = open(os.path.join(orig_dir, "run.py"), encoding="utf-8").read()
        seeds = sorted(set(m.group(0).strip() for m in SEEDPAT.finditer(run_src)))
        writes = sorted(set(m.group(0).strip() for m in WRITEPAT.finditer(run_src)))
        work = os.path.join(tmp, name)
        if tid != 5062:
            shutil.copytree(orig_dir, work)
        else:
            work = os.path.join(tmp, "5062_task")
        before = snapshot(work)
        print(f"\n== {tid} orig_output_lines={len(orig_out.splitlines())} "
              f"seed_patterns={seeds if seeds else 'none'} write_patterns={writes if writes else 'none'}")
        t0 = time.time()
        status, stdout, stderr, rc = "ok", "", "", None
        try:
            p = subprocess.run([sys.executable, "run.py"], cwd=work,
                               capture_output=True, text=True, timeout=TIMEOUT)
            rc, stdout, stderr = p.returncode, p.stdout, p.stderr
            if rc != 0:
                status = f"exit{rc}"
        except subprocess.TimeoutExpired as e:
            status = "TIMEOUT"
            stdout = (e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            stderr = (e.stderr or b"").decode("utf-8", "replace") if isinstance(e.stderr, bytes) else (e.stderr or "")
        elapsed = time.time() - t0
        print(f"  rerun status={status} rc={rc} elapsed={elapsed:.1f}s "
              f"stdout_lines={len(stdout.splitlines())} stderr_chars={len(stderr)}")
        if stderr.strip():
            print("  STDERR tail: " + " | ".join(stderr.strip().splitlines()[-3:])[:400])
        # both the original batch dir and the temp copy map to <BASE>:
        # a ledger-path line pointing at either is not a numeric difference
        NORM[:] = [(SRC, "<BASE>"), (tmp, "<BASE>"),
                   (os.path.expanduser("~"), "<HOME>")]
        exact_stdout, exact_norm = (compare("stdout_vs_orig_output", orig_out, stdout)
                                    if status == "ok" else (False, False))
        # files the script itself rewrote inside the copy
        after = snapshot(work)
        changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
        print(f"  files_changed_in_copy={changed if changed else 'none'}")
        file_exact = {}
        for rel in changed:
            orig_p = os.path.join(orig_dir, rel)
            new_p = os.path.join(work, rel)
            if os.path.isfile(orig_p) and os.path.isfile(new_p):
                o = open(orig_p, encoding="utf-8", errors="replace").read()
                n = open(new_p, encoding="utf-8", errors="replace").read()
                file_exact[rel] = compare(f"rewritten_{rel}_vs_orig", o, n)[0]
            else:
                print(f"  rewritten_{rel}: no original counterpart (new file) 未核实")
                file_exact[rel] = False
        verdict = ("EXACT" if status == "ok" and exact_stdout else
                   "PATH_ONLY_DIFF" if status == "ok" and exact_norm else
                   "DIFF" if status == "ok" else status.upper())
        results.append(dict(tid=tid, status=status, elapsed=elapsed, verdict=verdict,
                            exact_stdout=exact_stdout, exact_norm=exact_norm, changed=changed,
                            file_exact=file_exact, seeds=seeds))
        print(f"  verdict={verdict}")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("\n== SUMMARY ==")
for r in results:
    print(f"{r['tid']}: verdict={r['verdict']} status={r['status']} "
          f"elapsed={r['elapsed']:.1f}s rewritten={r['changed']} "
          f"rewritten_exact={r['file_exact']}")
c = Counter(r["verdict"] for r in results)
print(f"checked={len(results)} exact_stdout={sum(r['exact_stdout'] for r in results)} "
      f"exact_after_path_norm={sum(r['exact_norm'] for r in results)} "
      f"verdict_counts={dict(c)}")
print("formal_pass=0")
