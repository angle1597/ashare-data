#!/usr/bin/env python3
"""1152: rerun 124-failed 63/64 original recorders with ~/workspace/venv-paper/bin/python.
Read-only PAT get-file; dry outputs to temp dir; formal paper records never written.
63 cmd mirrors 124 A_63_original; 64 cmd mirrors 124 B_64_original (formal cold json input).
Compare regenerated JSON vs formal JSON field-by-field (63: run_date expected to differ)."""
import hashlib, json, os, subprocess, sys, tempfile

PAT = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
VENV = os.path.expanduser("~/workspace/venv-paper/bin/python")
FILES = {
 "63_script": "research/helper/63_paper_track/paper_track.py",
 "64_script": "research/helper/64_auction_paper/auction_paper.py",
 "cold_json": "research/helper/paper/cold_2026-12-09.json",
 "cold_auction_json": "research/helper/paper/cold_auction_2026-12-09.json",
 "seed_csv": "research/helper/62_cold_final/candidates.csv",
 "124_report": "research/helper/124_paper-dryrun-1213/report.md",
}

def pat_get(path):
    r = subprocess.run(["python3", PAT, "get-file", "angle1597", "ashare-data", path],
                       capture_output=True, text=True, timeout=120)
    return json.loads(r.stdout)

def diff(a, b, prefix=""):
    """return list of (keypath, formal, regenerated) where differ"""
    out = []
    if type(a) is not type(b) and not (isinstance(a, (int, float)) and isinstance(b, (int, float))):
        return [(prefix, a, b)]
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append((f"{prefix}.{k}", a.get(k, "<missing>"), b.get(k, "<missing>")))
            else:
                out += diff(a[k], b[k], f"{prefix}.{k}")
    elif isinstance(a, list):
        if len(a) != len(b):
            out.append((f"{prefix}.len", len(a), len(b)))
        for i, (x, y) in enumerate(zip(a, b)):
            out += diff(x, y, f"{prefix}[{i}]")
    elif a != b:
        out.append((prefix, a, b))
    return out

def main():
    v = subprocess.run([VENV, "-c",
        "import sys,fastparquet,pandas,numpy;"
        "print(f'python={sys.version.split()[0]} fastparquet={fastparquet.__version__} "
        "pandas={pandas.__version__} numpy={numpy.__version__}')"],
        capture_output=True, text=True, timeout=60)
    print(f"venv={VENV} exit={v.returncode} {v.stdout.strip()}")
    if v.returncode != 0:
        print("venv_stderr_tail=" + " | ".join(v.stderr.strip().splitlines()[-3:])); return 1
    tmp = tempfile.mkdtemp(prefix="h1152_dry_")
    print(f"dry_dir={tmp} (formal records read-only, untouched)")
    src = {}
    for k, p in FILES.items():
        d = pat_get(p); src[k] = d.get("content", "")
        print(f"fetch {k} path={p} status={d.get('status')} sha={str(d.get('sha'))[:12]} "
              f"chars={len(src[k])} sha256={hashlib.sha256(src[k].encode()).hexdigest()[:16]}")
    for k in ("63_script", "64_script"):
        open(os.path.join(tmp, k + ".py"), "w").write(src[k])
    open(os.path.join(tmp, "cold_2026-12-09.json"), "w").write(src["cold_json"])
    open(os.path.join(tmp, "candidates.csv"), "w").write(src["seed_csv"])
    formal63 = json.loads(src["cold_json"]); formal64 = json.loads(src["cold_auction_json"])

    paper = os.path.join(tmp, "paper_dry")
    runs = [
        ("63_original_venv", [VENV, os.path.join(tmp, "63_script.py"),
                              "--paper-dir", paper,
                              "--seed-candidates", os.path.join(tmp, "candidates.csv")]),
        ("64_original_venv", [VENV, os.path.join(tmp, "64_script.py"),
                              "--cold-json", os.path.join(tmp, "cold_2026-12-09.json"),
                              "--paper-dir", paper]),
    ]
    results = {}
    for name, cmd in runs:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        results[name] = r.returncode
        print(f"{name} exit={r.returncode}")
        for line in r.stdout.strip().splitlines():
            print(f"{name}_stdout: {line}")
        if r.returncode != 0:
            tail = (r.stderr or "").strip().splitlines()
            for line in tail[-5:]:
                print(f"{name}_stderr_tail: {line}")
    print(f"dry_files={sorted(os.listdir(paper)) if os.path.isdir(paper) else 'none'}")

    # ---- consistency vs formal records ----
    gen63_path = os.path.join(paper, "cold_2026-12-09.json")
    if os.path.exists(gen63_path):
        gen63 = json.load(open(gen63_path))
        d = diff(formal63, gen63)
        print(f"compare63 formal_signal={formal63['signal_date']} regenerated_signal={gen63['signal_date']} "
              f"diff_fields={len(d)}")
        for k, a, b in d:
            print(f"compare63_diff {k}: formal={a!r} regenerated={b!r}")
        print(f"compare63 funnel={gen63['funnel']} candidates={len(gen63['next_day_candidates'])} "
              f"positions={[(p['code'], p['entry_price'], p['sell_date'], p['status']) for p in gen63['prior_positions']]} "
              f"cumulative={gen63['cumulative']}")
        print(f"compare63 identical_except_run_date={all(k == '.run_date' for k, _, _ in d)}")
    else:
        print("compare63 regenerated_file=missing (see stderr above)")
    gen64_path = os.path.join(paper, "cold_auction_2026-12-09.json")
    if os.path.exists(gen64_path):
        gen64 = json.load(open(gen64_path))
        d = diff(formal64, gen64)
        print(f"compare64 formal_signal={formal64['signal_date']} regenerated_signal={gen64['signal_date']} "
              f"diff_fields={len(d)}")
        for k, a, b in d:
            print(f"compare64_diff {k}: formal={a!r} regenerated={b!r}")
        print(f"compare64 gap_stats={gen64['gap_stats']}")
        print(f"compare64 identical={len(d) == 0}")
    else:
        print("compare64 regenerated_file=missing (see stderr above)")
    ok = all(rc == 0 for rc in results.values())
    print(f"verdict fastparquet_fix={'PASS_both_exit0' if ok else 'FAIL_see_stderr'} "
          f"real_0925_auction=unverified_not_tested_here no_rule_change=True formal_records_untouched=True")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
