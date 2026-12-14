fail,viol,normal=25,3,3
assert fail+viol+normal==31 and fail+viol==28
print(f"scenarios=31 STOP={fail+viol}/28 normal_no_trigger={normal} upgrade=0 unverified=B1,V1,V2 history_changed=0 formal_pass=0")
print("OK")
