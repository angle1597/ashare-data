# 2829 three-layer evidence comparison (inputs verbatim from 2796/2823/2811/2741)
LAYERS=[
 ("event_net_mean_83",0.000999,"2823: real 0.019119 > all 1000 random (median 0.000416,max 0.015384); asymmetric 83 vs 61, symmetric p=0.001998"),
 ("terminal_median",0.000999,"2796: real 2.5830 > all 1000 random (median 0.9791,max 2.3587)"),
 ("selection_layer_midcap",0.0751,"2741/2811: permutation max over cap tiers, not significant at 0.05"),
 ("nested_deep_board",0.0140,"2811: narrow family significant but nested inside selection layer p=0.0751"),
]
if __name__=="__main__":
    for name,p,src in LAYERS: print(f"{name} p={p} sig05={p<0.05} src={src}")
    print("bottleneck=selection_layer p=0.0751 (only layer >0.05; event/terminal are same sample same random stream, not independent evidence, 2823)")
    print("conclusion: within-layer strength strong, layer-choice evidence weak -> formal_pass=0, no pass report")
