#!/usr/bin/env python3
"""1859 number-check: fixed-seed sample of 10 delivered helper reports (1700-1854),
re-run each run.py in a /tmp copy (originals untouched, hash-checked), diff key
numeric lines (lines containing a digit) against original output.txt.
Seed=1859, pool=local dirs with run.py+output.txt+report.md, basename number in
[1700,1854], dedupe by number preferring hidden_files then shortest path.
Draw order at sampling time: [1795,1841,1820,1766,1847,1757,1738,1749,1700,1833];
SAMPLE below is that draw sorted, hardcoded so re-runs check the same 10 even if
the pool later changes (pool re-derivation is printed for transparency)."""
import difflib, hashlib, os, random, re, shutil, subprocess, tempfile, time

SEED = 1859
SAMPLE = {
    1700: "/home/hatch/workspace/goals/goal-4/hidden_files/helper-1527-1213/1700_task",
    1738: "/home/hatch/workspace/1738_task",
    1749: "/home/hatch/workspace/1749_task",
    1757: "/home/hatch/workspace/1757_task",
    1766: "/home/hatch/workspace/goals/goal-4/hidden_files/helper-1707-1213/1766_task",
    1795: "/home/hatch/workspace/goals/goal-4/hidden_files/helper-1807-1213/1795_task",
    1820: "/home/hatch/workspace/helper1820",
    1833: "/home/hatch/workspace/goals/goal-4/hidden_files/helper-1907/1833",
    1841: "/home/hatch/workspace/goals/goal-4/hidden_files/helper-1917-1213/1841_task",
    1847: "/home/hatch/workspace/goals/goal-4/hidden_files/helper-1927/1847_task",
}
TIMEOUT = 60

def discover():
    cand = {}
    for root in ("/home/hatch/workspace/goals/goal-4/hidden_files", "/home/hatch/workspace"):
        for dirpath, dirs, files in os.walk(root):
            if "/.git" in dirpath:
                continue
            m = re.match(r"^(?:helper)?(1[7-8]\d\d)(?:_task|_任务|_.*)?$", os.path.basename(dirpath))
            if not m:
                continue
            n = int(m.group(1))
            if 1700 <= n <= 1854 and {"run.py", "output.txt", "report.md"} <= set(files):
                score = (0 if "hidden_files" in dirpath else 1, len(dirpath))
                if n not in cand or score < cand[n][0]:
                    cand[n] = (score, dirpath)
    return cand

def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]

def key_lines(text):
    return [l.rstrip() for l in text.splitlines() if any(c.isdigit() for c in l)]

def main():
    cand = discover()
    nums = sorted(cand)
    draw = random.Random(SEED).sample(nums, 10) if len(nums) >= 10 else []
    print(f"POOL n={len(nums)} range=1700-1854 missing={[n for n in range(1700,1855) if n not in cand]}")
    print(f"SEED {SEED} draw_order={draw} sorted={sorted(draw)} matches_hardcoded={sorted(draw)==sorted(SAMPLE)}")
    n_exact = n_dev = n_fail = total_diff = 0
    for n in sorted(SAMPLE):
        d = SAMPLE[n]
        orig_path = os.path.join(d, "output.txt")
        orig = open(orig_path, encoding="utf-8", errors="ignore").read()
        before = {f: sha(os.path.join(d, f)) for f in ("run.py", "output.txt", "report.md")}
        title = open(os.path.join(d, "report.md"), encoding="utf-8", errors="ignore").readline().strip()
        tmp = tempfile.mkdtemp(prefix=f"nc{n}_")
        work = os.path.join(tmp, "task")
        shutil.copytree(d, work)
        t0 = time.time()
        try:
            r = subprocess.run(["python3", "run.py"], cwd=work, capture_output=True,
                               text=True, timeout=TIMEOUT)
            secs, rc, new = time.time() - t0, r.returncode, r.stdout + r.stderr
            status = "ok" if rc == 0 else f"exit{rc}"
        except subprocess.TimeoutExpired as e:
            secs, rc, status = time.time() - t0, None, "timeout60s"
            new = ((e.stdout or b"").decode(errors="ignore") if isinstance(e.stdout, bytes) else (e.stdout or ""))
        shutil.rmtree(tmp, ignore_errors=True)
        after = {f: sha(os.path.join(d, f)) for f in ("run.py", "output.txt", "report.md")}
        untouched = before == after
        ok, nk = key_lines(orig), key_lines(new)
        diff = [l for l in difflib.unified_diff(ok, nk, lineterm="", n=0)
                if (l.startswith("+") or l.startswith("-")) and not l.startswith(("+++", "---"))]
        exact = (orig.rstrip() == new.rstrip())
        if status != "ok":
            n_fail += 1
        elif exact:
            n_exact += 1
        else:
            n_dev += 1
        total_diff += len(diff)
        print(f"ITEM {n} status={status} secs={secs:.1f} exact={exact} orig_lines={len(orig.splitlines())} "
              f"new_lines={len(new.splitlines())} key_orig={len(ok)} key_new={len(nk)} diff_key_lines={len(diff)} "
              f"orig_untouched={untouched} dir={d}")
        print(f"TITLE {n} {title[:160]}")
        for l in diff[:6]:
            print(f"DIFF {n} {l[:220]}")
    print(f"SUMMARY sampled=10 exact={n_exact} deviating={n_dev} failed_or_timeout={n_fail} total_diff_key_lines={total_diff}")

if __name__ == "__main__":
    main()
