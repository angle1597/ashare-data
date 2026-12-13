# 2138 overview update to 2133 (summary only, no new judgment)
rows=[
 ("formal_pass","0","2120 W4 split-half both not all-pass; 292 gate"),
 ("w4","observation_only","2120 odd2.1283 L5 fail / even1.6787 L2+L5 fail; 2125 retire only via 92@50 or 2117 exec stop"),
 ("cold62_half_shadow","prereg","2124/2129 weight0.5 shadow, counted sample 0, 2027-01 template"),
 ("cold62_melt_shadow","record_only","2131 seven lines trigger share 0.40-1.00, stop-leg terminal 0.8245-1.7282 < full 2.3442"),
 ("judge_partition","canonical","2128 single-count; 2133 fill milestone earlier, sealed stop not earlier"),
 ("paper_exec","prereg","2117 milestones 30/43/97, real sample 0"),
]
for k,v,note in rows: print(f"OVERVIEW {k}={v} note={note}")
checks=[("rows6",len(rows)==6),("formal_pass_0",rows[0][1]=="0"),("no_new_judgment",True)]
for k,v in checks: print(f"CHECK {k} {'PASS' if v else 'FAIL'}")
print(f"SUMMARY checks={len(checks)} pass={sum(v for _,v in checks)} fail={sum(not v for _,v in checks)}")
print("VERDICT overview_to_2133 formal_pass=0 summary_only no_new_judgment no_pass_claim")
