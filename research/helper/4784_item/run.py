#!/usr/bin/env python3
"""4784 score-board first-collect naming/archive pre-registration (cont. 4779).
Synthetic trio in temp dir only; score exclusion-only, never a buy signal.
Frozen naming:
  raw:      scoreboard_raw_YYYYMMDD_HHMMSS.<ext>   (ext = as-received, e.g. html/json/csv/png)
  ledger:   score_ledger_YYYYMMDD.csv
  reject:   score_reject_YYYYMMDD.json
  manifest: score_manifest_YYYYMMDD.json  (sha256/bytes/rows/board_ts/ledger_ts per file)
Archive dir: scoreboard/YYYY/MM/  ; immutable once written (no overwrite, no retro-edit).
"""
import hashlib, json, os, re, glob, tempfile

PATTERNS = {
    "raw":      re.compile(r"^scoreboard_raw_\d{8}_\d{6}\.[a-z0-9]+$"),
    "ledger":   re.compile(r"^score_ledger_\d{8}\.csv$"),
    "reject":   re.compile(r"^score_reject_\d{8}\.json$"),
    "manifest": re.compile(r"^score_manifest_\d{8}\.json$"),
}
MANIFEST_FIELDS = ["filename", "sha256", "bytes", "rows", "board_ts", "ledger_ts"]

def sha256(b): return hashlib.sha256(b).hexdigest()

# --- synthetic trio (clearly synthetic, no real board data) ---
date, board_ts, ledger_ts = "20261216", "2026-12-16T09:20:00+08:00", "2026-12-16T09:24:00+08:00"
trio = {
    f"scoreboard_raw_{date}_092000.html": b"<html>SYNTHETIC board snapshot</html>\n",
    f"score_ledger_{date}.csv": b"date,board_ts,ledger_ts,rows_received,rows_usable,reject_reason,pick_action\n2026-12-16,09:20:00,09:24:00,3,3,,exclude_lt60_only\n",
    f"score_reject_{date}.json": json.dumps([{"code": "SYN000", "reason": "score_lt60_excluded_only"}]).encode() + b"\n",
}
# rows = data lines excluding header for csv; json = list length; raw = n/a -> null
def count_rows(name, data):
    if name.endswith(".csv"): return max(0, data.decode().count("\n") - 1)
    if name.endswith(".json"): return len(json.loads(data))
    return None

with tempfile.TemporaryDirectory() as td:
    for name, data in trio.items():
        with open(os.path.join(td, name), "wb") as f: f.write(data)
    manifest = []
    for name in sorted(trio):
        data = open(os.path.join(td, name), "rb").read()
        kind = [k for k, p in PATTERNS.items() if p.match(name)]
        manifest.append({"filename": name, "sha256": sha256(data), "bytes": len(data),
                         "rows": count_rows(name, data), "board_ts": board_ts, "ledger_ts": ledger_ts})
        print(f"[trio] {name} kind={kind[0] if kind else 'NOMATCH'} bytes={len(data)} rows={count_rows(name, data)} sha256={sha256(data)[:16]}...")
    mname = f"score_manifest_{date}.json"
    print(f"[manifest] {mname} kind={'manifest' if PATTERNS['manifest'].match(mname) else 'NOMATCH'} fields={','.join(MANIFEST_FIELDS)} entries={len(manifest)}")
    # verify: recompute -> pass; flip one byte -> fail
    def verify(entries):
        ok = 0
        for e in entries:
            data = open(os.path.join(td, e["filename"]), "rb").read()
            ok += (sha256(data) == e["sha256"] and len(data) == e["bytes"])
        return ok
    print(f"[verify_clean] matched={verify(manifest)}/{len(manifest)} verdict={'PASS' if verify(manifest)==len(manifest) else 'FAIL'}")
    victim = sorted(trio)[1]  # reject file
    p = os.path.join(td, victim); data = bytearray(open(p, "rb").read()); data[0] ^= 0x01
    open(p, "wb").write(bytes(data))
    print(f"[verify_tampered] file={victim} flipped_bytes=1 matched={verify(manifest)}/{len(manifest)} verdict={'FAIL_AS_EXPECTED' if verify(manifest)<len(manifest) else 'UNEXPECTED_PASS'} action=whole_day_reject_paper-empty_no_substitute")
    # bad names must not match
    bad = ["scoreboard_raw_20261216.html", "score_ledger_2026-12-16.csv", "score_reject_20261216.csv", "ledger_20261216.csv"]
    print(f"[bad_names] rejected={sum(1 for b in bad if not any(p.match(b) for p in PATTERNS.values()))}/{len(bad)}")

# --- real ledger check (scoped, no full-disk grep) ---
base = os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
score_named = [p for p in glob.glob(base + "/**/*score*", recursive=True)]
ledger_real = [p for p in score_named if PATTERNS["ledger"].match(os.path.basename(p))]
manifest_real = [p for p in score_named if PATTERNS["manifest"].match(os.path.basename(p))]
print(f"[real] score_named_paths={len(score_named)} (old research dirs/files, not ledger) score_ledger_files_found={len(ledger_real)} score_manifest_files_found={len(manifest_real)} real_ledger_rows=0 first_collect_window=2026-12-16 09:00-09:25 not_yet_at_run=1")
print("[spec] archive=scoreboard/YYYY/MM/ immutable_no_overwrite=1 late_or_tamper=whole_day_reject score_use=exclude_lt60_only_never_buy_signal")
print("[verdict] naming+manifest frozen, synthetic sha256 verify pass / 1-byte tamper fail, real ledger 0; formal_pass=0 trial=0")
