#!/usr/bin/env python3
"""4238 复跑一致性抽检：固定种子随机抽5项复跑比对原output.txt。
池=helper-work下有run.py+output.txt的已交付项，避开4222(约138秒长跑)。
复跑stdout只进内存/临时比对，不覆盖原output.txt；不联网(抽中项若联网则如实记录)。
"""
import difflib, hashlib, os, random, subprocess, sys, time
BASE = os.path.expanduser("~/workspace/helper-work")
SEED = 4238
EXCLUDE = {4222, 4238}
TIMEOUT = 180

pool = []
for name in sorted(os.listdir(BASE)):
    if not name.endswith("_topic"):
        continue
    try:
        n = int(name.split("_")[0])
    except ValueError:
        continue
    d = os.path.join(BASE, name)
    if os.path.isfile(os.path.join(d, "run.py")) and os.path.isfile(os.path.join(d, "output.txt")):
        pool.append(n)
eligible = [n for n in pool if n not in EXCLUDE]
sample = sorted(random.Random(SEED).sample(eligible, 5))
print(f"FUNNEL pool_all={len(pool)} pool_range={pool[0]}..{pool[-1]} exclude={sorted(EXCLUDE)} eligible={len(eligible)} seed={SEED} sample={sample} timeout_s={TIMEOUT}")

n_ident = n_diff = n_fail = 0
for n in sample:
    d = os.path.join(BASE, f"{n}_topic")
    orig = open(os.path.join(d, "output.txt"), "rb").read()
    oh = hashlib.sha256(orig).hexdigest()
    t0 = time.time()
    try:
        p = subprocess.run([sys.executable, "run.py"], cwd=d, capture_output=True, timeout=TIMEOUT)
        elapsed = time.time() - t0
        new = p.stdout
        nh = hashlib.sha256(new).hexdigest()
        ident = (new == orig)
        ol = orig.decode("utf-8", "replace").splitlines()
        nl = new.decode("utf-8", "replace").splitlines()
        diff = list(difflib.unified_diff(ol, nl, lineterm="", n=0))
        nchg = sum(1 for x in diff if x[:1] in "+-" and not x.startswith(("+++", "---")))
        print(f"ITEM {n} rc={p.returncode} elapsed_s={elapsed:.2f} orig_bytes={len(orig)} new_bytes={len(new)} "
              f"orig_lines={len(ol)} new_lines={len(nl)} identical={ident} diff_changed_lines={nchg} "
              f"orig_sha256={oh} new_sha256={nh} stderr_bytes={len(p.stderr)}")
        if p.stderr:
            print(f"ITEM {n} stderr_head={p.stderr.decode('utf-8','replace')[:300]!r}")
        if not ident:
            for x in diff[:20]:
                print(f"ITEM {n} DIFF {x[:300]}")
        if ident and p.returncode == 0:
            n_ident += 1
        elif p.returncode != 0:
            n_fail += 1
        else:
            n_diff += 1
    except subprocess.TimeoutExpired:
        print(f"ITEM {n} TIMEOUT elapsed_s={time.time()-t0:.2f} timeout_s={TIMEOUT} orig_bytes={len(orig)} orig_sha256={oh}")
        n_fail += 1

print(f"SUMMARY sampled={len(sample)} identical={n_ident} diff={n_diff} fail_or_timeout={n_fail} formal_pass=0")
print("NOTE 复跑stdout未写入原output.txt；一致性仅指当前本地数据下字节级复现，不证明结论正确性")
