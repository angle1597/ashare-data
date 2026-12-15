#!/usr/bin/env python3
"""4664: announcement-cache fingerprint baseline (stat only, no pickle load, no new scan).
Why it could rise 50% in 10d: pre-registered narrow-gate catalysts on low-position cold names can
trigger revaluation + follow-on buying. Fingerprint change triggers narrow-gate recheck; no change -> HOLD."""
import glob,hashlib,os,time
roots=[os.path.expanduser("~/workspace/ashare-data/research/data"),os.path.expanduser("~/workspace/18w-work")]
hits=[]
for root in roots:
    for p in glob.glob(root+"/*_ann_*")+glob.glob(root+"/*anncatalyst*")+glob.glob(root+"/cache_events5.pkl"):
        if os.path.isfile(p): hits.append(p)
lines=[]
for p in sorted(set(hits)):
    st=os.stat(p)
    rel=p.replace(os.path.expanduser("~"),"~")
    line=f"{rel} size={st.st_size} mtime={time.strftime('%Y-%m-%d %H:%M',time.localtime(st.st_mtime))}"
    lines.append(line); print(line)
fp=hashlib.sha256("\n".join(lines).encode()).hexdigest()
print("files_inventoried=",len(lines))
print("fingerprint_sha256_size_mtime="+fp)
print("baseline_rule=change_triggers_narrow_gate_recheck_no_change_HOLD latest_sample_date=未核实")
print("verdict=HOLD_baseline_set trial_count_this_run=0 formal_pass=0")
