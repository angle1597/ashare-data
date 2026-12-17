import pathlib
for n in (5980,5981,5982,5983):
    assert "formal_pass=0" in pathlib.Path.home().joinpath(f"workspace/{n}_task/output.txt").read_text()
    print(n,"ok")
print("5980-5983 all checked, no new pass, paper HOLD 0/30, formal_pass=0")
