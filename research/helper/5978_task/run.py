TABLE19=[("62",1.0177,0.9544,0),("548",2.1157,1.7724,0),("632",1.2482,1.0381,0)]
for name,joint,deleted,legs in TABLE19:
    assert legs==0
    print(f"{name} joint@1%={joint:.4f} deleted={deleted:.4f} paper={legs}/30 HOLD")
print("5970-5972 merged; formal_pass=0")
