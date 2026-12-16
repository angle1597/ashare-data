#!/usr/bin/env python3
"""4891 评分板首采窗前预检: 只查本地台账基础设施, 不采集榜单本身."""
import os, csv
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT = os.path.expanduser("~/workspace")
PATTERNS = ["score", "评分", "ledger", "台账"]
NARROW = ["scoreboard", "score-board", "score_board", "评分板"]
PRUNE = {"__pycache__", ".git", "node_modules"}

now = datetime.now(ZoneInfo("Asia/Shanghai"))
print(f"check_time_asia_shanghai={now.isoformat(timespec='seconds')}")
print(f"root={ROOT}")
print(f"filename_patterns={PATTERNS} narrow_patterns={NARROW} (recursive, prune={sorted(PRUNE)})")
print("window=2026-12-16 09:00-09:25 Asia/Shanghai; board_collection=NOT_DONE (pre-window / not authorised)")

counts = {p: 0 for p in PATTERNS}
narrow_hits = []      # scoreboard-like files/dirs
ledger_candidates = []  # (score|评分) AND (ledger|台账|exclusion|排除), or score-board*.csv
all_entries = 0
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in PRUNE]
    for name in dirnames + filenames:
        all_entries += 1
        low = name.lower()
        for p in PATTERNS:
            if p in low:
                counts[p] += 1
        if any(k in low for k in NARROW):
            narrow_hits.append(os.path.join(dirpath, name))
        is_file = name in filenames
        if is_file and ((("score" in low or "评分" in name) and
                         ("ledger" in low or "台账" in name or "exclusion" in low or "排除" in name))
                        or (any(k in low for k in NARROW) and low.endswith(".csv"))):
            ledger_candidates.append(os.path.join(dirpath, name))

print(f"entries_scanned={all_entries}")
for p in PATTERNS:
    print(f"pattern_hits[{p}]={counts[p]}")
print(f"narrow_scoreboard_hits={len(narrow_hits)}")
for path in sorted(narrow_hits):
    try:
        st = os.stat(path)
        mtime = datetime.fromtimestamp(st.st_mtime, ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds")
        print(f"  narrow: {path} size={st.st_size} mtime={mtime} dir={os.path.isdir(path)}")
    except OSError as e:
        print(f"  narrow: {path} stat_error={e}")

# Keyword / field readiness inside narrow text files (expiry + <60 exclusion wording)
kw = {"<60": 0, "过期": 0, "排除": 0, "回避": 0}
for path in sorted(narrow_hits):
    if os.path.isfile(path) and path.lower().endswith((".md", ".txt", ".log", ".json")):
        try:
            text = open(path, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        lines = text.count("\n") + (1 if text else 0)
        found = {k: text.count(k) for k in kw}
        for k in kw:
            kw[k] += found[k]
        print(f"  narrow_text: {os.path.basename(path)} lines={lines} keywords={found}")
print(f"narrow_keyword_totals={kw}")

print(f"exclusion_ledger_candidates={len(ledger_candidates)}")
ledger_rows = 0
for path in sorted(ledger_candidates):
    st = os.stat(path)
    mtime = datetime.fromtimestamp(st.st_mtime, ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds")
    header, rows = "", 0
    if path.lower().endswith(".csv"):
        with open(path, newline="", encoding="utf-8", errors="replace") as f:
            r = list(csv.reader(f))
        header = ",".join(r[0]) if r else ""
        rows = max(len(r) - 1, 0)
    else:
        lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
        header = lines[0] if lines else ""
        rows = max(len(lines) - 1, 0)
    ledger_rows += rows
    print(f"  ledger: {path} size={st.st_size} mtime={mtime} header={header!r} data_rows={rows}")
print(f"exclusion_ledger_data_rows={ledger_rows}")

ready = len(ledger_candidates) > 0 and ledger_rows > 0
print(f"ledger_infrastructure_ready={ready}")
print("score_use=exclusion_only (<60 exclude); buy_signal=NO (>=65 as buy falsified, per task background)")
print("expiry_rule_source=task_background (stale edition => whole-day reject); "
      f"local_narrow_files_mention_过期={kw['过期']>0}")
if not ready:
    print("FAIL_CLOSED: no <60 exclusion ledger file/rows locally => at/after 09:25, "
          "if collection still yields 0 rows or board date != 2026-12-16 edition, reject whole day; "
          "do not pick from stale/empty board")
print("formal_pass=0")

assert all_entries > 0
assert set(counts) == set(PATTERNS)
assert ledger_rows >= 0
assert (ready is False) == (len(ledger_candidates) == 0 or ledger_rows == 0)
print("assertions=PASS")
