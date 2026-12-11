#!/usr/bin/env python3
"""HELPER 339: 已完成项终值一致性复核.
Population: ~/workspace/goals/goal-4/hidden_files/helper-* dirs containing
report.md + run.py + output.txt (sorted by name), excluding helper-339.
Sample: random.Random(339).sample(population, 10).
Each sampled run.py is re-run in its own directory (stdout+stderr captured,
NOT redirected over its output.txt), timeout 240s/item, 3 parallel workers.
Before/after: top-level files of the sampled dir are snapshotted to a temp
dir and restored, so the audit does not mutate the evidence.
Comparisons per item:
  A) rerun text vs stored output.txt: exact / normalized / numeric-sequence
  B) report.md P2-section numbers vs stored output.txt numbers
     (a report number counts as matched if some output number equals it,
      or it/100, or -it/100, within rounding tolerance of its decimals;
      unmatched are listed -- dates/thresholds/derived values can be
      legitimately unmatched, they are flagged for eyeballing, not auto-fail)
Normalized text: drop warning lines (RuntimeWarning/UserWarning/FutureWarning
and their source-echo lines), strip absolute paths, rstrip lines, drop blanks.
"""
import concurrent.futures as cf
import difflib
import hashlib
import pathlib
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time

BASE = pathlib.Path.home() / "workspace/goals/goal-4/hidden_files"
SEED = 339
K = 10
TIMEOUT = 240
WORKERS = 3
NUM = re.compile(r"-?\d+\.\d+(?:[eE][-+]?\d+)?|-?\d+(?:[eE][-+]?\d+)?")


# Sampling frame frozen at first run 2026-12-12 04:31 CST (n=123): parallel
# helper items kept landing during the audit (eligible n=128 by 04:36, new
# 335/336/337/338/340), so the frame is embedded verbatim to keep the
# seed=339 sample reproducible.
FROZEN_POPULATION = ['helper-07', 'helper-08', 'helper-08-earn-up', 'helper-13b', 'helper-14', 'helper-15', 'helper-150', 'helper-156', 'helper-158', 'helper-159', 'helper-16', 'helper-18', 'helper-19', 'helper-20', 'helper-22', 'helper-23', 'helper-236', 'helper-237', 'helper-238', 'helper-239', 'helper-24', 'helper-240', 'helper-241', 'helper-242', 'helper-243', 'helper-244', 'helper-245', 'helper-246', 'helper-247', 'helper-248', 'helper-249', 'helper-250', 'helper-251', 'helper-252', 'helper-253', 'helper-254', 'helper-255', 'helper-256', 'helper-257', 'helper-258', 'helper-259', 'helper-260', 'helper-261', 'helper-262', 'helper-263', 'helper-264', 'helper-265', 'helper-266', 'helper-267', 'helper-268', 'helper-269', 'helper-270', 'helper-271', 'helper-272', 'helper-273', 'helper-274', 'helper-275', 'helper-276', 'helper-277', 'helper-278', 'helper-279', 'helper-280', 'helper-281', 'helper-282', 'helper-283', 'helper-284', 'helper-285', 'helper-286', 'helper-287', 'helper-288', 'helper-289', 'helper-290', 'helper-291', 'helper-292', 'helper-293', 'helper-294', 'helper-295', 'helper-296', 'helper-297', 'helper-298', 'helper-299', 'helper-300', 'helper-301', 'helper-302', 'helper-303', 'helper-304', 'helper-305', 'helper-306', 'helper-307', 'helper-308', 'helper-309', 'helper-310', 'helper-311', 'helper-312', 'helper-313', 'helper-314', 'helper-316', 'helper-317', 'helper-318', 'helper-319', 'helper-320', 'helper-321', 'helper-322', 'helper-323', 'helper-324', 'helper-325', 'helper-326', 'helper-327', 'helper-328', 'helper-329', 'helper-330', 'helper-331', 'helper-332', 'helper-333', 'helper-334', 'helper-44', 'helper-45', 'helper-46', 'helper-52', 'helper-53', 'helper-55', 'helper-56', 'helper-58']

def population():
    return list(FROZEN_POPULATION)


def normalize(text):
    lines = []
    for ln in text.splitlines():
        if re.search(r"(RuntimeWarning|UserWarning|FutureWarning|DeprecationWarning)", ln):
            continue
        if re.match(r"\s{2,}\S.*[=(\[]", ln) and ("np." in ln or "warnings" in ln):
            continue  # warning source-echo line
        ln = re.sub(r"/home/hatch[^\s:'\"]*", "<PATH>", ln).rstrip()
        if ln.strip():
            lines.append(ln)
    return lines


def numbers(text):
    return NUM.findall(text)


def snapshot(d, tmp):
    snap = {}
    for f in d.iterdir():
        if f.is_file():
            dst = tmp / f.name
            shutil.copy2(f, dst)
            snap[f.name] = hashlib.sha256(f.read_bytes()).hexdigest()
    return snap


def restore(d, tmp, snap):
    changed = []
    for f in list(d.iterdir()):
        if f.is_file() and f.name not in snap:
            changed.append(f.name + "(new,removed)")
            f.unlink()
    for name, h in snap.items():
        f = d / name
        if not f.exists() or hashlib.sha256(f.read_bytes()).hexdigest() != h:
            changed.append(name + "(restored)")
            shutil.copy2(tmp / name, f)
    return changed


def p2_section(report):
    m = re.search(r"P2[^\n]*\n(.*?)(?=\n## |\n可复跑命令|\Z)", report, re.S)
    return m.group(1) if m else ""


def report_check(report, output):
    sec = p2_section(report)
    if not sec:
        return None
    out_vals = [float(x) for x in numbers(output)]
    toks = []
    for ln in sec.splitlines():
        for tok in NUM.findall(ln):
            toks.append((tok, ln.strip()[:90]))
    unmatched = []
    for tok, ctx in toks:
        v = float(tok)
        dec = len(tok.split(".")[1]) if "." in tok else 0
        tol = 0.51 * 10 ** (-dec)
        cands = (v, v / 100.0, -v / 100.0, -v)
        if not any(abs(o - c) <= max(tol, tol / 100.0) for o in out_vals for c in cands):
            unmatched.append((tok, ctx))
    return len(toks), unmatched


# Alt interpreters tried (in order) when system python3 does not reproduce:
#  1) expert-lane-B venv: pyarrow 26.0.1 / numpy 2.5.5 / pandas 3.1.2, no scipy
#  2) /tmp/venv339: recreate with
#     python3 -m venv --system-site-packages /tmp/venv339
#     /tmp/venv339/bin/pip install pyarrow==14.0.2
#     (system scipy 1.11.4 / numpy 1.26.4 / pandas 2.1.4 + pyarrow 14.0.2)
ALT_PYTHONS = [pathlib.Path.home() / "workspace/expert-lane-B/venv/bin/python",
               pathlib.Path("/tmp/venv339/bin/python")]


def run_once(d, python):
    with tempfile.TemporaryDirectory() as td:
        tmp = pathlib.Path(td)
        snap = snapshot(d, tmp)
        t0 = time.time()
        status, rerun = "ok", ""
        try:
            r = subprocess.run([str(python), "run.py"], cwd=d,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True, timeout=TIMEOUT)
            rerun = r.stdout or ""
            if r.returncode != 0:
                status = f"exit={r.returncode}"
        except subprocess.TimeoutExpired as e:
            status = f"TIMEOUT>{TIMEOUT}s"
            rerun = (e.stdout.decode(errors="ignore") if isinstance(e.stdout, bytes)
                     else (e.stdout or ""))
        elapsed = time.time() - t0
        changed = restore(d, tmp, snap)
    return status, rerun, elapsed, changed


def audit(name):
    d = BASE / name
    stored = (d / "output.txt").read_text(errors="ignore")
    report = (d / "report.md").read_text(errors="ignore")
    status, rerun, elapsed, changed = run_once(d, sys.executable)
    exact = rerun == stored
    n_stored, n_rerun = normalize(stored), normalize(rerun)
    norm_eq = n_stored == n_rerun
    first_diff = ""
    if not norm_eq:
        for i in range(max(len(n_stored), len(n_rerun))):
            a = n_stored[i] if i < len(n_stored) else "<EOF>"
            b = n_rerun[i] if i < len(n_rerun) else "<EOF>"
            if a != b:
                first_diff = f"line{i+1} stored={a[:160]!r} rerun={b[:160]!r}"
                break
    nums_s, nums_r = numbers(stored), numbers(rerun)
    num_eq = nums_s == nums_r
    num_diff = sum(1 for a, b in zip(nums_s, nums_r) if a != b) + abs(len(nums_s) - len(nums_r))
    first_num_diff = ""
    if not num_eq:
        for i in range(max(len(nums_s), len(nums_r))):
            a = nums_s[i] if i < len(nums_s) else "<EOF>"
            b = nums_r[i] if i < len(nums_r) else "<EOF>"
            if a != b:
                first_num_diff = f"#{i} stored={a} rerun={b}"
                break
    rc = report_check(report, stored)
    ops = difflib.SequenceMatcher(None, n_stored, n_rerun).get_opcodes()
    line_diff = sum(max(i2 - i1, j2 - j1) for tag, i1, i2, j1, j2 in ops if tag != "equal")
    tail = [ln for ln in rerun.splitlines() if ln.strip()][-3:]
    alt = []
    if not norm_eq:
        # Extra passes with pyarrow-bearing venvs: separates "documented
        # python3 cannot run it" (environment) from terminal-value drift.
        for py in ALT_PYTHONS:
            if not py.exists():
                alt.append(dict(python=str(py), status="missing"))
                continue
            a_status, a_rerun, a_elapsed, a_changed = run_once(d, py)
            alt.append(dict(python=str(py), status=a_status, elapsed=a_elapsed,
                            exact=a_rerun == stored,
                            norm_eq=normalize(a_rerun) == n_stored,
                            num_eq=numbers(a_rerun) == nums_s,
                            nums=len(numbers(a_rerun)), changed=a_changed,
                            tail=[ln for ln in a_rerun.splitlines() if ln.strip()][-2:]))
            if alt[-1]["norm_eq"]:
                break
    return dict(name=name, status=status, elapsed=elapsed, exact=exact, alt=alt,
                line_diff=line_diff, tail=tail,
                norm_eq=norm_eq, lines=(len(n_stored), len(n_rerun)),
                first_diff=first_diff, num_eq=num_eq,
                nums=(len(nums_s), len(nums_r)), num_diff=num_diff,
                first_num_diff=first_num_diff, changed=changed, rc=rc,
                stored_bytes=len(stored.encode()), rerun_bytes=len(rerun.encode()))


def main():
    pop = population()
    sample = random.Random(SEED).sample(pop, K)
    print(f"POPULATION frozen n={len(pop)} (helper-* with report.md+run.py+output.txt at 2026-12-12 04:31 CST)")
    print(f"SEED={SEED} K={K} TIMEOUT={TIMEOUT}s/item WORKERS={WORKERS}")
    print("SAMPLE " + ",".join(sample))
    with cf.ThreadPoolExecutor(max_workers=WORKERS) as ex:
        results = list(ex.map(audit, sample))  # map keeps sample order
    print()
    print(f"{'item':<14}{'status':<14}{'sec':>7} {'exact':>6} {'normEq':>7} {'numEq':>6} "
          f"{'numDiff':>8} {'nums S/R':>14} {'lines S/R':>12} {'P2num unmatched/total':>22}")
    for r in results:
        rc = f"{len(r['rc'][1])}/{r['rc'][0]}" if r["rc"] else "no-P2"
        print(f"{r['name']:<14}{r['status']:<14}{r['elapsed']:>7.1f} {str(r['exact']):>6} "
              f"{str(r['norm_eq']):>7} {str(r['num_eq']):>6} {r['num_diff']:>8} "
              f"{r['nums'][0]}/{r['nums'][1]:<12} {r['lines'][0]}/{r['lines'][1]:<10} {rc:>22}")
    print()
    for r in results:
        print(f"[{r['name']}] status={r['status']} elapsed={r['elapsed']:.1f}s "
              f"stored_bytes={r['stored_bytes']} rerun_bytes={r['rerun_bytes']} "
              f"side_effect_files={r['changed'] or 'none'}")
        if r["first_diff"]:
            print(f"  first_norm_diff: {r['first_diff']}")
        print(f"  norm_line_diff_blocks_lines={r['line_diff']}")
        if r["first_num_diff"]:
            print(f"  first_num_diff: {r['first_num_diff']}")
        if r["status"] != "ok" or not r["norm_eq"]:
            for ln in r["tail"]:
                print(f"  rerun_tail: {ln[:200]}")
        for a in r["alt"]:
            if a["status"] == "missing":
                print(f"  ALT {a['python']} MISSING (see run.py header to recreate)")
                continue
            print(f"  ALT {a['python']} status={a['status']} elapsed={a['elapsed']:.1f}s exact={a['exact']} "
                  f"normEq={a['norm_eq']} numEq={a['num_eq']} nums_rerun={a['nums']} "
                  f"side_effect_files={a['changed'] or 'none'}")
            if not a["norm_eq"]:
                for ln in a["tail"]:
                    print(f"  alt_tail: {ln[:200]}")
        if r["rc"] and r["rc"][1]:
            seen = []
            for tok, ctx in r["rc"][1]:
                if tok not in seen:
                    seen.append(tok)
                    print(f"  P2-unmatched {tok}  ctx: {ctx}")
    ok = [r for r in results if r["status"] == "ok"]
    print()
    print(f"SUMMARY sampled={len(results)} rerun_ok={len(ok)} "
          f"timeout_or_error={len(results)-len(ok)} "
          f"exact={sum(r['exact'] for r in results)} "
          f"normEq={sum(r['norm_eq'] for r in results)} "
          f"numEq={sum(r['num_eq'] for r in results)} "
          f"total_num_diff_positions={sum(r['num_diff'] for r in results)}")
    tot_rc = sum(r["rc"][0] for r in results if r["rc"])
    tot_un = sum(len(r["rc"][1]) for r in results if r["rc"])
    if tot_rc:
        print(f"REPORT_P2 numbers_total={tot_rc} unmatched_in_output={tot_un} "
              f"matched={tot_rc-tot_un} ({(tot_rc-tot_un)/tot_rc:.1%})")
    else:
        print("REPORT_P2 none")


if __name__ == "__main__":
    main()
