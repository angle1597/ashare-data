#!/usr/bin/env python3
"""1233: 1228 patch_draft.diff vs repo HEAD crawl/auction.py, offline re-check.

Inputs in same dir: head_auction.py (read-only pull via PAT helper 2026-12-13,
blob sha bae85087ccc7dccc6057d9e3e1595472f4720fd1, no token inside) and
patch_draft.diff (copy of 1228 draft). No network, no push, no dispatch.
Per hunk: exact-match every context/deleted line at its nominal HEAD position,
search mismatches elsewhere, then actually try git apply --check / patch
--dry-run (full diff and each hunk alone) in a temp dir.
"""
import hashlib, pathlib, re, shutil, subprocess, tempfile

HERE = pathlib.Path(__file__).parent
HEAD = (HERE / "head_auction.py").read_text()
DIFF = (HERE / "patch_draft.diff").read_text()
head_lines = HEAD.splitlines()
CHECKS = FAILS = 0

def check(cond, label):
    global CHECKS, FAILS
    CHECKS += 1
    if not cond:
        FAILS += 1
        print(f"  FAIL {label}")

print("1233 crawl-auction diff vs HEAD check (offline; no push/dispatch/network)")
print(f"head_auction.py lines={len(head_lines)} bytes={len(HEAD.encode())} "
      f"sha256={hashlib.sha256(HEAD.encode()).hexdigest()}")
print("head blob sha (from PAT get-file, recorded): bae85087ccc7dccc6057d9e3e1595472f4720fd1")
print(f"patch_draft.diff lines={len(DIFF.splitlines())} "
      f"sha256={hashlib.sha256(DIFF.encode()).hexdigest()}")

# ---- parse hunks ----
parts = re.split(r"(?m)^(?=@@ )", DIFF)
header = parts[0]
hunks = [p for p in parts[1:] if p.startswith("@@")]
print(f"diff header={header.splitlines()} hunks={len(hunks)}")
check(len(hunks) == 2, "exactly 2 hunks")

verdicts = []
for hi, h in enumerate(hunks, 1):
    m = re.match(r"@@ -(\d+),(\d+) \+(\d+),(\d+) @@", h)
    old_start, old_n, new_start, new_n = map(int, m.groups())
    body = h.splitlines()[1:]
    old_side = [(ln[0], ln[1:]) for ln in body if ln[:1] in (" ", "-")]
    added = [ln[1:] for ln in body if ln[:1] == "+"]
    print(f"\n== HUNK {hi} @@ -{old_start},{old_n} +{new_start},{new_n} @@ "
          f"old_side={len(old_side)} added={len(added)}")
    check(len(old_side) == old_n, f"hunk{hi} old_side count == {old_n}")
    mism = []
    for i, (kind, text) in enumerate(old_side):
        pos = old_start + i  # 1-based nominal position in HEAD
        actual = head_lines[pos - 1] if pos <= len(head_lines) else "<EOF>"
        ok = actual == text
        tag = "ctx" if kind == " " else "del"
        print(f"  {tag} HEAD:{pos} {'MATCH' if ok else 'MISMATCH'} {text!r}")
        if not ok:
            elsewhere = [j + 1 for j, ln in enumerate(head_lines) if ln == text]
            print(f"      actual HEAD:{pos} = {actual!r}; exact elsewhere at {elsewhere or 'nowhere'}")
            mism.append((pos, kind, text, actual, elsewhere))
    verdict = "APPLIES_CLEAN_OFFSET_0" if not mism else "CONFLICT_NOT_APPLICABLE"
    verdicts.append(verdict)
    print(f"  hunk{hi} verdict={verdict} mismatches={len(mism)}/{len(old_side)}")

check(verdicts[0] == "APPLIES_CLEAN_OFFSET_0", "hunk1 clean")
check(verdicts[1] == "CONFLICT_NOT_APPLICABLE", "hunk2 conflict")

# ---- actual apply attempts in temp dir (full + each hunk alone) ----
def try_apply(diff_text, label):
    with tempfile.TemporaryDirectory() as td:
        p = pathlib.Path(td); (p / "crawl").mkdir()
        (p / "crawl/auction.py").write_text(HEAD)
        (p / "d.diff").write_text(diff_text)
        results = {}
        if shutil.which("git"):
            r = subprocess.run(["git", "apply", "--check", "d.diff"], cwd=td,
                               capture_output=True, text=True)
            results["git_apply_check"] = r.returncode
        if shutil.which("patch"):
            r = subprocess.run(["patch", "-p1", "--dry-run", "-i", "d.diff"], cwd=td,
                               capture_output=True, text=True)
            results["patch_dry_run"] = r.returncode
            r3 = subprocess.run(["patch", "-p1", "--dry-run", "--fuzz=3", "-i", "d.diff"],
                                cwd=td, capture_output=True, text=True)
            results["patch_dry_run_fuzz3"] = r3.returncode
        print(f"apply {label}: {results}")
        return results

full = try_apply(DIFF, "full diff")
h1 = try_apply(header + hunks[0], "hunk1 alone")
h2 = try_apply(header + hunks[1], "hunk2 alone")
check(all(v != 0 for v in full.values()), "full diff does not apply (all tools)")
check(all(v == 0 for v in h1.values()), "hunk1 alone applies (all tools)")
check(all(v != 0 for v in h2.values()), "hunk2 alone does not apply (all tools)")

# ---- semantic overlap: what HEAD already changed vs 1228 base (91-line local) ----
print("\n== HEAD vs 1228-base divergence (tail, HEAD:82-97)")
for tok in ['if a.empty and s.empty: raise SystemExit("no auction rows")',
            'print("WARN no auction rows, series only", flush=True)',
            "if a.empty:", "else:"]:
    present = tok in HEAD
    print(f"  HEAD token {tok!r}: {'present' if present else 'ABSENT'}")
    check(present, f"HEAD token {tok}")
for tok in ['if a.empty: raise SystemExit("no auction rows")',
            "for ym, g in a.groupby"]:
    in_diff_old = any(ln == "-" + tok or ln.startswith("-    " + tok.strip()[:20])
                      for ln in DIFF.splitlines())
    print(f"  draft deletes/replaces old form starting {tok!r}: in_diff={in_diff_old}, "
          f"exact-in-HEAD={tok in HEAD}")
check('if a.empty: raise SystemExit("no auction rows")' not in HEAD,
      "old empty-check gone from HEAD")
# draft's own series-only guard duplicates HEAD's already-landed guard in another form
check("if not a.empty else []" in DIFF, "draft has a.empty groupby guard (overlaps HEAD if/else)")

# ---- symbols draft's added code relies on: present in HEAD text or only via common import* ----
print("\n== draft-added-code symbol dependence (HEAD text only; common.py not pulled this item)")
for sym in ["DATA", "ON_GH", "gh(", "today_cn", "target_date", "exit_if_not_trading",
            "upsert", "publish", "is_main", "retry"]:
    print(f"  {sym}: in HEAD text={sym in HEAD} (else presumed from 'from common import *', UNVERIFIED here)")
check("from common import *" in HEAD, "common import* present")
check("DATA" not in HEAD and "ON_GH" not in HEAD,
      "DATA/ON_GH not defined in HEAD auction.py itself")

print(f"\nVERDICTS hunk1={verdicts[0]} hunk2={verdicts[1]} full_diff=NOT_APPLICABLE_AS_IS")
print(f"CHECKS={CHECKS} FAILS={FAILS} trials=0")
print("DONE no push, no dispatch, no HELPER_TODO/SUMMARY edit, no network in run.py")
raise SystemExit(1 if FAILS else 0)
