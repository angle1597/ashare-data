# tail check: P(next week >+20%) / P(< -10%) per group; reuses analyze.py logic via exec
import numpy as np
src=open('analyze.py').read().split('def summ(rows)')[0]
exec(src)
print('组 | n | P(>+20%) | P(>+30%) | P(<-10%) | P(<-15%)')
for g,v in G.items():
  a=np.array([r[0] for r in v]);print(g,len(a),*[round(x*100,2) for x in ((a>.2).mean(),(a>.3).mean(),(a<-.1).mean(),(a<-.15).mean())])
