#!/usr/bin/env python3
"""1216 citation check only: every cited number must appear verbatim in the
cited item's output.txt and in this memo's report.md. No backtest."""
import glob, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STAGE = os.path.dirname(HERE)
report = open(os.path.join(HERE, "report.md"), encoding="utf-8").read()

# (source item id, token as cited)
CHECKS = [
    ("1203", "2.5198"), ("1203", "2.1780"), ("1203", "1.6293"),
    ("1203", "2.3912"), ("1203", "1.9868"), ("1203", "1.3652"),
    ("1203", "2.4369"), ("1203", "2.2082"), ("1203", "1.8118"),
    ("1204", "4.8644"), ("1204", "3.4146"), ("1204", "1.6782"),
    ("1203", "2.0272"), ("1203", "2.3626"), ("1203", "1.7125"),
    ("1203", "2.3209"), ("1204", "2.6376"), ("1204", "4.2434"),
    ("1203", "-0.2211"), ("1203", "-0.2332"), ("1203", "-0.2577"),
    ("1203", "-0.1690"), ("1203", "-0.1923"), ("1203", "-0.2563"),
    ("1203", "-0.3635"), ("1203", "-0.3672"), ("1203", "-0.3747"),
    ("1204", "-0.3189"), ("1204", "-0.3526"), ("1204", "-0.4493"),
    ("1203", "1.3420"), ("1203", "1.6045"), ("1203", "1.1088"),
    ("1203", "1.7528"), ("1203", "1.5798"), ("1203", "1.3977"),
    ("1204", "2.6825"), ("1204", "1.2574"),
    ("1203", "1.3572"), ("1203", "-0.3080"), ("1203", "1.2018"),
    ("1203", "1.1294"), ("1203", "0.1009"), ("1203", "0.9625"),
    ("1203", "0.9284"), ("1203", "2021-01-04"), ("1203", "2026-12-11"),
    ("1153", "0.9828"), ("1153", "0.2790"), ("1153", "4.7736"),
    ("1207", "1.2008"), ("1207", "0.0090"), ("1207", "0.0310"),
    ("1207", "0.064"),
    ("1202", "18207"), ("1202", "1.3723"),
    ("1206", "0.0205"), ("1206", "1.8755"),
    ("1205", "23.03"), ("1205", "65.13"),
    ("1204", "1.2422"), ("1204", "1.0647"), ("1204", "2.1245"),
    ("1204", "0.8550"),
    ("1210", "0.9805"), ("1210", "0.7252"),
    ("1211", "1.5993"), ("1211", "1.5032"),
    ("1209", "0.2098"),
    ("1208", "0.2208"), ("1208", "1.4140"),
]

cache, fails = {}, 0
for src, tok in CHECKS:
    if src not in cache:
        hits = glob.glob(os.path.join(STAGE, src + "_*", "output.txt"))
        assert len(hits) == 1, (src, hits)
        cache[src] = open(hits[0], encoding="utf-8").read()
    ok_out, ok_rep = tok in cache[src], tok in report
    print(f"CHECK src={src} token={tok} in_output={ok_out} in_report={ok_rep}")
    fails += 0 if (ok_out and ok_rep) else 1

for banned in ("1212", "1213", "1214", "1215"):
    ok = banned not in report
    print(f"CHECK unfinished_not_cited={banned} absent={ok}")
    fails += 0 if ok else 1

print(f"SUMMARY checks={len(CHECKS) + 4} fails={fails}")
print("VERDICT no_passing_candidate; paper_track_only=eps_two_leg; abandon=W4,panic_solo,epscold_solo,new_filters")
sys.exit(1 if fails else 0)
