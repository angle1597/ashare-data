TEMPLATE_VERSION="632-increase-template-v1"  # 6571定版,替换6576占位632-ledger-v1
PLACEHOLDER="632-ledger-v1"
def append_row(header_version,row_version,ledger):
    if not header_version: return "REJECT缺版本",ledger
    if header_version!=TEMPLATE_VERSION: return "REJECT版本不一致",ledger
    if row_version!=TEMPLATE_VERSION: return "REJECT行版本不一致",ledger
    return "ACCEPT",ledger+row_version+"\n"
cases=[]
led="# candidate=632 template_version="+TEMPLATE_VERSION+"\n"
v,led2=append_row(TEMPLATE_VERSION,TEMPLATE_VERSION,led); cases.append(("S1定版一致计数",v=="ACCEPT" and led2.startswith(led)))
v,l=append_row(PLACEHOLDER,TEMPLATE_VERSION,led); cases.append(("S2占位版账本被拒(预期)",v.startswith("REJECT") and l==led))
v,l=append_row(TEMPLATE_VERSION,PLACEHOLDER,led); cases.append(("S3占位行拒绝",v.startswith("REJECT") and l==led))
v,l=append_row("",TEMPLATE_VERSION,led); cases.append(("S4表头缺版本拒绝",v.startswith("REJECT")))
v,l=append_row(TEMPLATE_VERSION,"",led); cases.append(("S5行版本空拒绝",v.startswith("REJECT")))
for n,ok in cases: print(("PASS " if ok else "FAIL ")+n)
print(f"template_version={TEMPLATE_VERSION} placeholder_replaced={PLACEHOLDER}")
print(f"synthetic_checks={sum(ok for _,ok in cases)}/{len(cases)}")
print("formal_pass=0")
