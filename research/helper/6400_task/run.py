import glob,os
hits=[]
for pat in ["*20261218*","*2026-12-18*","*1218*"]:
 for d in [os.path.expanduser("~/workspace"),os.path.expanduser("~/workspace/goals/goal-4/hidden_files")]:
  for p in glob.glob(os.path.join(d,pat)):
   if any(k in os.path.basename(p).lower() for k in ["score","评分","workbuddy"]): hits.append(p)
print("score_20261218_hits",hits)
print("12-18版未到09:00补采时点无落盘仅12-16版42行<60主板26、12-17缺版排除线HOLD旧版禁用缺版不补,formal_pass=0")
