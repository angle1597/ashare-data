def code(gap,issued,attempts,fv):
 if fv is None: return "NO_GO_REFUSE_DENOM"
 if issued==0 and attempts==0 and fv==0: return "GO_PAPER_EMPTY_RECORD"
 if gap and fv==0: return "GO_RECORD_ONLY"
 if not gap and fv==0: return "GO_RECORD_ATTEMPTS_ONLY"
 return "GO_PAPER_MAIN"
cases={(True,6,3,0):code(True,6,3,0),(False,6,3,0):code(False,6,3,0),(False,0,0,0):code(False,0,0,0),(False,6,3,2):code(False,6,3,2),(False,6,3,None):code(False,6,3,None)}
for k,v in cases.items(): print(k,v)
checks=[cases[(True,6,3,0)]=="GO_RECORD_ONLY",cases[(False,6,3,0)]=="GO_RECORD_ATTEMPTS_ONLY",cases[(False,0,0,0)]=="GO_PAPER_EMPTY_RECORD",cases[(False,6,3,2)]=="GO_PAPER_MAIN"]
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
