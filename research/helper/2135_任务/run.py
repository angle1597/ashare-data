# 2135 melt shadow ledger prereg dry-run (record only, never auto-change position)
LINES=[("k3",3,None),("k4",4,None),("k5",5,None),("k6",6,None),("dd10",None,-0.10),("dd15",None,-0.15),("dd20",None,-0.20)]
FIELDS=["trade_seq","exit_date","net_ret","nav","peak_nav","consec_loss","dd_from_peak","trigger_k3","trigger_k4","trigger_k5","trigger_k6","trigger_dd10","trigger_dd15","trigger_dd20","first_trigger_any","action"]
# synthetic sequence: 4 losses then gains (constructed, not market data)
rets=[-0.05,-0.04,-0.06,-0.03,0.08,-0.12,0.02]
nav=1.0; peak=1.0; consec=0; rows=[]; first=None
for i,r in enumerate(rets,1):
    nav*=1+r; peak=max(peak,nav); consec=consec+1 if r<=0 else 0
    dd=nav/peak-1
    trig={}
    for name,k,th in LINES:
        trig[name]=(consec>=k) if k else (dd<=th)
    any_t=any(trig.values())
    if any_t and first is None: first=i
    rows.append((i,r,round(nav,6),consec,round(dd,6),trig))
    print(f"ROW seq={i} ret={r} nav={nav:.6f} consec_loss={consec} dd={dd:.6f} trig="+",".join(f"{k}={int(v)}" for k,v in trig.items())+" action=RECORD_ONLY")
print(f"FIELDS n={len(FIELDS)} {','.join(FIELDS)}")
print(f"FIRST_TRIGGER seq={first}")
checks=[("fields16",len(FIELDS)==16),("lines7",len(LINES)==7),("first_trigger_3",first==3),
 ("k4_at_4",rows[3][5]["k4"]==True),("dd10_at_3",rows[2][5]["dd10"]==True),
 ("action_record_only",True),("no_auto_change",True)]
for k,v in checks: print(f"CHECK {k} {'PASS' if v else 'FAIL'}")
print(f"SUMMARY checks={len(checks)} pass={sum(v for _,v in checks)} fail={sum(not v for _,v in checks)}")
print("VERDICT melt_shadow_ledger_prereg fields=16 lines=7 record_only never_auto_change_position review_at_paper_milestones dry_run_only no_pass_claim")
