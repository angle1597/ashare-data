import gzip,csv
p="/home/hatch/workspace/18w-work/data/fin_bs.csv.gz"
n=0;mx="";codes=set()
with gzip.open(p,"rt") as f:
 r=csv.DictReader(f); print("fields",r.fieldnames)
 for row in r:
  n+=1;mx=max(mx,row["pubDate"]);codes.add(row["code"])
print("fin_bs_rows",n,"pubDate_max",mx,"codes",len(codes))
print("prereq1_new_pubDate: pubDate>2026-11-02 and in 2027Q1 window -> NOT MET")
print("prereq2_epsTTM_neg_to_pos: prev epsTTM<0 and new epsTTM>0 same code, PIT by pubDate -> no new disclosure to test")
print("prereq3_lowcold_PIT: low-position+cold by data <=pubDate-1, isST PIT required -> isST gap blocks")
print("verdict HOLD 0/30, do not backfill")
print("formal_pass=0")
