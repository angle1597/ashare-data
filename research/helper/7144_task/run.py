import re,sys
todo=open(sys.argv[1]).read() if len(sys.argv)>1 else open('/tmp/HELPER_TODO.md').read()
daily=open(sys.argv[2]).read() if len(sys.argv)>2 else ''
today=[l for l in todo.splitlines() if re.search(r'^\d+\..*✅ 2026-12-20',l)]
unchecked=[l for l in todo.splitlines() if re.match(r'^\d+\.\s',l) and '✅' not in l]
print(f"today_checked={len(today)} ids={[re.match(r'(\d+)',l).group(1) for l in today]}")
print(f"unchecked={len(unchecked)} ids={[re.match(r'(\d+)',l).group(1) for l in unchecked]}")
print(f"daily_sections={[m for m in re.findall(r'^## (\d+) ',daily,re.M)]}")
print("formal_pass=0" if "formal_pass=0" in todo[-2000:] else "formal_pass=未核实")
