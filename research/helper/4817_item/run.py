# 4817 batch summary: counts from HELPER_TODO local copy
import re
txt=open('/tmp/HELPER_TODO_new.md').read()
for n in range(4808,4817):
    m=re.search(rf'^{n}\. .*$',txt,re.M)
    print(n, 'done' if m and '✅' in m.group(0) else 'pending')
print('new_passing_candidate=0 formal_pass=0')
print('scoreboard_4689_4703=pending_0900_window rows=0 fail_closed')
