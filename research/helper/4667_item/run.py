import os, glob
roots=[os.path.expanduser("~/workspace/goals/goal-4/hidden_files")]
hits=[]
for r in roots:
    for p in glob.glob(r+"/**/*99*ledger*", recursive=True)+glob.glob(r+"/**/*ledger*99*", recursive=True)[:20]: hits.append(p)
print("ledger_99_candidates="+str(len(hits)))
for h in hits[:10]: print("candidate="+h)
print("paper_62=0/30 paper_548=0/30 source=DAILY_2026-12-16_prior_rounds")
print("item99_progress=unverified_no_ledger_found_locally HOLD_do_not_fabricate trial_count_this_run=0 formal_pass=0")
