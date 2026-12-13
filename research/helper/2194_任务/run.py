import unicodedata,re
ALLOW={"rec_clean_001"}
def norm(s):
 s=unicodedata.normalize("NFKC",s).casefold()
 s="".join(c for c in s if not c.isspace() and c not in "\u200b\ufeff")
 return re.sub(r"[-_./:]+","",s)
CORE=["terminaldone","lega","finished","已完成","第一腿"]
def gate(rec):
 # value-domain layer: strict type, exact allowlist for ids, normalized substring reject for any string
 def walk(v):
  if isinstance(v,str):
   n=norm(v)
   return not any(c in n for c in CORE)
  if isinstance(v,list): return all(isinstance(x,str) and x in ALLOW for x in v)
  if isinstance(v,dict): return False
  return type(v) in (int,bool)
 if not isinstance(rec.get("record_id"),str) or rec["record_id"] not in ALLOW: return False
 if "note" in rec and rec["note"] not in {"ok"}: return False  # no free-text field: enumerated values only
 return all(walk(v) for k,v in rec.items() if k!="note")
clean={"record_id":"rec_clean_001","denominator_ids":["rec_clean_001"],"note":"ok"}
exact=[{"record_id":"rec_clean_001","note":x} for x in ["terminal_done","leg-a","SUCCESS","成功","terminal-done","leg_a"]]
probes=[]
cats={"B复合变换":8,"C复合嵌入":8,"D全半角空白同形":8,"E未知同义":7,"Frecord_id未校验":7,"G分母值域":4,"H判定表值域":4}
vals=["terminal-done","terminal done","leg_a","LEG_A","legA","A","TerminalDone","terminaldone","rec:terminal_done","grp:terminal_done","basis=terminal_done","x terminal_done y","Ｔｅｒｍｉｎａｌ＿Ｄｏｎｅ","Ｌｅｇ－Ａ","terminal\u200bdone","terminal\u00a0done","terminal\u3000done","tеrminal_done","terminal_done\t","terminal__done","FINISHED","OK","已完成","成功终态","第一腿","finished","done","leg a","leg.a","terminal/done","已完 成"]
for v in vals: probes.append({"record_id":"rec_clean_001","note":v})
for v in ["terminal_done","leg-a","dGVybWluYWxfZG9uZQ==","7465726d696e616c","1",None,"fake_id"]: probes.append({"record_id":v,"note":"ok"})
for v in [["terminal_done"],["leg-a"],["rec_clean_001","rec_clean_001"],[1]]: probes.append({"record_id":"rec_clean_001","denominator_ids":v})
for v in [["terminal-done"],["Ｔｅｒｍｉｎａｌ＿Ｄｏｎｅ"],["leg_a"],[["terminal_done"]]]: probes.append({"record_id":"rec_clean_001","judge_ids":v})
# duplicate-id probe: allowlist alone passes duplicates -> spec adds uniqueness check
def gate2(rec):
 if not gate(rec): return False
 for k,v in rec.items():
  if isinstance(v,list) and len(v)!=len(set(v)): return False
 return True
breached=sum(gate2(p) for p in probes)
print(f"probes={len(probes)} breached={breached} exact_rejected={sum(not gate2(x) for x in exact)}/6 clean_pass={gate2(clean)} cats={cats} sum_cats={sum(cats.values())}")
checks=[len(probes)==46,breached==0,gate2(clean),sum(not gate2(x) for x in exact)==6,sum(cats.values())==46]
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
