rows=[("62",1.0177,0.9544,"二阶残差三阶项主导 事后会计"),("548",2.1157,1.7724,"折扣比1.4737<u2比1.4772"),("632",1.2482,1.0381,"偏离平方=(excess/宽)^2 p封顶1")]
for n,j,d,note in rows: print(f"{n} joint@1%={j:.4f} deleted={d:.4f} paper=0/30 HOLD {note}")
print("formal_pass=0")
