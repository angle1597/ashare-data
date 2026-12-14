# 2826 paper ledger template self-check: schema only, zero fabricated records
FIELDS=["row_type","track","date","signal_date","entry_date","exit_date","code","settled_n","nav_025","nav_05","nav_10","net_mean_05","win_rate","max_dd","verdict","blocked_reason","acceptance_items_pass","criteria_version","note"]
TRACKS={"COLD62":"2821-v1","W4_MID":"2743-v1.1","W4_ALL":"2743-v1.1对照"}
MILESTONES={"COLD62":[10,20,30,40,50],"W4_MID":[10,15,20,30,50],"W4_ALL":[10,20,30,50]}
def validate(rows):
    errs=[]
    for i,r in enumerate(rows):
        if r["row_type"] not in ("BLOCKED","MILESTONE","SETTLED"): errs.append(f"row{i} bad row_type")
        if r["track"] not in TRACKS: errs.append(f"row{i} bad track")
        if r["row_type"]=="BLOCKED" and not r["blocked_reason"]: errs.append(f"row{i} BLOCKED needs reason")
        if r["row_type"]=="BLOCKED" and r["verdict"] not in ("BLOCKED",""): errs.append(f"row{i} BLOCKED verdict must be BLOCKED")
        if r["row_type"]=="MILESTONE":
            if int(r["settled_n"]) not in MILESTONES.get(r["track"],[]): errs.append(f"row{i} non-milestone n (no peeking)")
            if r["verdict"] not in ("CONTINUE","EXTEND","RETAIN","RETIRE"): errs.append(f"row{i} bad milestone verdict")
    return errs
if __name__=="__main__":
    print("fields="+",".join(FIELDS))
    print("tracks="+str(TRACKS))
    print("milestones="+str(MILESTONES))
    print("template_data_rows=0 fabricated_records=0")
    print("empty_template_errors="+str(validate([])))
    # synthetic format fixtures only (not paper records, deleted logic check)
    fx=[{"row_type":"BLOCKED","track":"W4_MID","verdict":"BLOCKED","blocked_reason":"isST_missing","settled_n":""},
        {"row_type":"MILESTONE","track":"COLD62","verdict":"CONTINUE","blocked_reason":"","settled_n":"10"}]
    print("fixture_errors="+str(validate(fx)))
    bad=[{"row_type":"MILESTONE","track":"COLD62","verdict":"RETAIN","blocked_reason":"","settled_n":"11"}]
    print("peek_guard_errors="+str(validate(bad)))
    print("acceptance_state=0/6 (2824) formal_pass=0 paper=0/30")
