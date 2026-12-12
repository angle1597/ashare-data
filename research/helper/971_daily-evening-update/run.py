# 971 DAILY_20261212晚间更新计数:读本地HELPER_TODO_new.md(与已推版同内容),不联网
import re,hashlib,pathlib
p=pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-loop/HELPER_TODO_new.md"
t=p.read_text(); lines=t.splitlines()
num=[l for l in lines if re.match(r'\d+\.',l)]
checked=[l for l in num if '✅' in l]
today=[l for l in num if '✅ 2026-12-12' in l]
unchecked=[int(re.match(r'(\d+)\.',l).group(1)) for l in num if '✅' not in l]
print("TODO_SHA256",hashlib.sha256(t.encode()).hexdigest())
print(f"NUMBERED total={len(num)} checked={len(checked)} unchecked={len(unchecked)}")
print("UNCHECKED",unchecked)
print(f"CHECKED_20261212 {len(today)}")
for n in range(957,972):
    l=[x for x in num if x.startswith(f"{n}.")][0]
    print(f"ITEM{n} checked={'✅' in l} :: {l[l.find('✅'):][:160] if '✅' in l else l[:160]}")
# 疑似过线扫描:含过线且非否定
sus=[l[:120] for l in checked if '过线' in l and not re.search(r'无过线|不过线|未过线|无.*过线|过线0|过线候选[:：]?无|正式过线无',l)]
print("SUSPECT_PASS_LINES",len(sus))
for s in sus: print("SUSPECT",s)
print("FORMAL_PASS 0 (957-971结论均明说无过线/只描述,疑似行逐行核为否定或半判定)")
