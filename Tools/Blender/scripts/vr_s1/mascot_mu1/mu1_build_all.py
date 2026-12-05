# blender:mu1-build: stage 1 (split + bake) then stage 2 (fur cards / pom / tail / foot, renders, export) in ONE Blender process.
# Run: bash Tools/blender_run.sh Tools/Blender/scripts/vr_s1/mascot_mu1/mu1_build_all.py mu1_build_all
D = "C:/Users/josia/thanksgiving/Tools/Blender/scripts/vr_s1/mascot_mu1/"
for s in ("mu1_stage1_split_bake.py", "mu1_stage2_parts.py"):
    print("CHECK === running", s, flush=True)
    exec(compile(open(D + s, encoding="utf-8").read(), D + s, "exec"), {"__name__": "__main__"})
