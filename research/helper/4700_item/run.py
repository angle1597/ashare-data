import re
txt=open("HELPER_TODO.md",encoding="utf-8",errors="replace").read().splitlines()
for l in txt:
    m=re.match(r"^(4689|469[6-9]|4700)\.\s",l)
    if m: print(m.group(1), "checked" if "✅" in l else "unchecked", l[-160:])
print("formal_pass=0 daily summary, no new passing candidate")
