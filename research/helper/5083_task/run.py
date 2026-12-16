import os,glob,csv,re
W=os.path.expanduser("~/workspace"); H=os.path.expanduser("~")
print("daily_pick_files",[os.path.basename(p) for p in sorted(glob.glob(W+"/daily-pick*"))])
led=os.path.join(W,"goals/goal-4/hidden_files/paper-548/ledger.csv")
print("paper548_ledger_exists",os.path.exists(led),"lines",sum(1 for _ in open(led)) if os.path.exists(led) else None)
if os.path.exists(led): print("paper548_head",open(led).read()[:300].replace(chr(10),' | '))
for d in ["2026-12-14","2026-12-15","2026-12-16"]:
    p=f"{H}/memory/{d}.md"; t=open(p,errors='ignore').read() if os.path.exists(p) else ""
    for k in ["09:32","09:27","纸面空仓","paper-empty","0/30","HOLD"]:
        print(d,k,t.count(k))
    hits=[l.strip()[:180] for l in t.splitlines() if ("09:32" in l or "09:27" in l) and any(x in l for x in ["空仓","empty","电科","西安","证通","首跑","33"])]
    for h in hits[:6]: print(" HIT",d,h)
for f in sorted(glob.glob(W+"/data-3y/gap_2026121*.csv")):
    with open(f) as fh: r=csv.reader(fh); hdr=next(r); n=sum(1 for _ in r)
    print(os.path.basename(f),"rows",n,"cols",hdr,"has_isST","isST" in hdr,"has_amount","amount" in hdr)
print("formal_pass=0")
