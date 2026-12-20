# v2 : rendu image par image, chaque image de la video -> instant de scene g(t)
def poser_image(n):
    t = (n - 1) / FPS
    to = g(t); fr = to * FPS + 1
    s.frame_set(int(math.floor(fr)), subframe=fr - math.floor(fr))
    p, v, lens = cam_v2(t)
    cam.location = p; cvise.location = v; cam.data.lens = lens; cam.data.dof.focus_distance = (v - p).length
_args = sys.argv[1:]
_out = _args[_args.index("--out") + 1] if "--out" in _args else os.path.join(ICI, "images")
os.makedirs(_out, exist_ok=True)
if "--test" in _args:
    for t in map(float, _args[_args.index("--test") + 1].split(",")):
        poser_image(int(round(t * FPS)) + 1)
        s.render.filepath = os.path.join(_out, f"test_{t:05.1f}s.png"); bpy.ops.render.render(write_still=True)
elif "--range" in _args:
    a, b = map(int, _args[_args.index("--range") + 1].split(":"))
    for n in range(a, min(b, NF2) + 1):
        poser_image(n)
        s.render.filepath = os.path.join(_out, "f_%04d.png" % n); bpy.ops.render.render(write_still=True)
        print("Saved:", s.render.filepath, flush=True)
