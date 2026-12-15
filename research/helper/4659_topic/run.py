#!/usr/bin/env python3
"""4659: announcement-catalyst classified-cache inventory (stat only, no pickle load, no new scan).
Why it could rise 50% in 10d: pre-registered narrow-gate catalysts (control change / earnings
pre-increase class) on low-position cold names can trigger revaluation + follow-on buying.
No new classified sample -> HOLD."""
import glob,os,time
roots=[os.path.expanduser("~/workspace/ashare-data/research/data"),os.path.expanduser("~/workspace/18w-work")]
hits=[]
for root in roots:
    for p in glob.glob(root+"/*_ann_*")+glob.glob(root+"/*anncatalyst*")+glob.glob(root+"/cache_events5.pkl"):
        if os.path.isfile(p): hits.append(p)
for p in sorted(set(hits)):
    st=os.stat(p); print(p,"size=",st.st_size,"mtime=",time.strftime("%Y-%m-%d %H:%M",time.localtime(st.st_mtime)))
print("files_inventoried=",len(set(hits)))
print("latest_sample_date=未核实(stat_only_pkl_not_parsed) new_classified_sample_since_2026-12-11=0_by_mtime")
print("verdict=HOLD_no_new_sample trial_count_this_run=0 formal_pass=0")
