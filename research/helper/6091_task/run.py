import gzip, csv, struct, re, hashlib, os, datetime
base="/home/hatch/workspace/18w-work/data"
for fn in ["fin_bs.csv.gz","fin_bs.parquet"]:
    p=os.path.join(base,fn); d=open(p,'rb').read()
    print(fn, "bytes", len(d), "mtime", datetime.datetime.fromtimestamp(os.path.getmtime(p)).isoformat(timespec='seconds'), "sha256[:16]", hashlib.sha256(d).hexdigest()[:16])
# csv.gz measured
rows=0; pub_min=None; pub_max=None; stat_max=None; codes=set()
with gzip.open(os.path.join(base,"fin_bs.csv.gz"),'rt',encoding='utf-8') as f:
    r=csv.DictReader(f); cols=r.fieldnames
    for row in r:
        rows+=1; codes.add(row['code'])
        pub_min=row['pubDate'] if pub_min is None or row['pubDate']<pub_min else pub_min
        pub_max=row['pubDate'] if pub_max is None or row['pubDate']>pub_max else pub_max
        stat_max=row['statDate'] if stat_max is None or row['statDate']>stat_max else stat_max
print("csv.gz rows",rows,"cols",cols,"codes",len(codes),"pubDate",pub_min,pub_max,"statDate_max",stat_max)
# parquet footer: thrift compact protocol generic decode to get num_rows (FileMetaData field 3)
d=open(os.path.join(base,"fin_bs.parquet"),'rb').read()
assert d[:4]==b'PAR1' and d[-4:]==b'PAR1'
flen=struct.unpack('<I', d[-8:-4])[0]; foot=d[-8-flen:-8]
print("parquet footer_len",flen)
# printable stat strings
strs=[s.decode() for s in re.findall(rb'[ -~]{4,}', foot)]
for key in ["pubDate","statDate"]:
    i=strs.index(key); print("parquet footer stats",key,strs[i+1:i+3])
# compact protocol parser
pos=0
def varint():
    global pos; shift=0; result=0
    while True:
        b=foot[pos]; pos+=1; result|=(b&0x7f)<<shift
        if not (b&0x80): break
        shift+=7
    return result
def zigzag(n): return (n>>1) ^ -(n&1)
def read_val(ttype):
    global pos
    if ttype==1 or ttype==2: return ttype==1  # bool true/false encoded in type
    if ttype==3: v=foot[pos]; pos+=1; return v-256 if v>127 else v
    if ttype in (4,5,6): return zigzag(varint())
    if ttype==7:
        v=struct.unpack('<d', foot[pos:pos+8])[0]; pos+=8; return v
    if ttype==8:
        n=varint(); v=foot[pos:pos+n]; pos+=n; return v
    if ttype==9:
        hdr=foot[pos]; pos+=1; size=hdr>>4; et=hdr&0xf
        if size==15: size=varint()
        return [read_val(et) for _ in range(size)]
    if ttype==10:
        n=varint()
        if n==0: return {}
        hdr=foot[pos]; pos+=1; kt=hdr>>4; vt=hdr&0xf
        return {read_val(kt):read_val(vt) for _ in range(n)}
    if ttype==12: return read_struct()
    raise ValueError(f"ttype {ttype} at {pos}")
def read_struct():
    global pos; out={}; last=0
    while True:
        hdr=foot[pos]; pos+=1
        if hdr==0: break
        delta=hdr>>4; ttype=hdr&0xf
        if delta==0:
            fid=zigzag(varint())
        else:
            fid=last+delta
        last=fid
        out[fid]=read_val(ttype)
    return out
meta=read_struct()
print("parquet version",meta.get(1),"num_rows",meta.get(3),"row_groups",len(meta.get(4,[])))
schema=meta.get(2,[])
names=[]
for el in schema:
    if isinstance(el,dict) and 4 in el:
        v=el[4]; names.append(v.decode() if isinstance(v,bytes) else v)
print("parquet schema_names",names)
print("rows_match", meta.get(3)==rows)
print("pubDate_max_match_footer_vs_csv", pub_max=="2026-11-02")
print("note: full cell-by-cell parquet decode unavailable (no pyarrow/fastparquet/duckdb); consistency judged on num_rows+schema+footer min/max stats only, cell equality 未核实")
print("formal_pass=0 HOLD (no fresh disclosure; do not trigger paper)")
