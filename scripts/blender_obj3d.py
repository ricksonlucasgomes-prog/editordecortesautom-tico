# Objetos 3D renderizados no Blender (fora do After) -> clipes .mov com fundo transparente.
# Uso (de <episodio>\work):
#   "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup -P "D:/Kit Cortes/scripts/blender_obj3d.py" -- motion/IG01_obj3d.json [--only nome] [--still]
# --still: renderiza so 1 quadro de cada objeto (para conferir) em <out>/<nome>_still.png
# Spec (JSON):
# {"epDir": "...", "fps": 29.97, "size": 800, "out": "Recursos/Broll/IG01/obj3d", "hdri": "Recursos/3D/hdri/studio_small_09_2k.hdr",
#  "rim": "#FF7A1A",
#  "items": [{"name": "cadeado", "kind": "padlock"|"coin"|"<modelo em Recursos/3D>", "t0": 0.2, "t1": 3.05,
#             "ry": -20, "rx": 8, "swing": 12, "side": 1, "open": 2.49, "spinEnd": 9.98, "turns": 2, "ring": [36.3, 37.8], "fit": 0.9}]}
# Tempos t0/t1/open/spinEnd/ring em segundos do corte. O clipe comeca em t0 (quadro 0) e termina em t1.
# Entrada: giro em 3D vindo de lado (whip). Saida: giro de 150 graus nos ultimos 0,26 s. Posicao/escala/sombra ficam no After (dyn.objs).
import bpy, bmesh, json, math, os, sys, subprocess
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SPEC = json.load(open(argv[0], encoding="utf-8-sig"))
ONLY = argv[argv.index("--only") + 1] if "--only" in argv else None
STILL = "--still" in argv
EP = SPEC["epDir"].rstrip("/\\") + "/"
FPS = SPEC.get("fps", 29.97)
SIZE = SPEC.get("size", 800)
OUT = EP + SPEC.get("out", "Recursos/Broll/obj3d")
os.makedirs(OUT, exist_ok=True)


def hexcol(h, a=1.0):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c] + [a]


def material(name, col, metal, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = hexcol(col); b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough
    return m


def empty(name, parent=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.location = loc
    if parent: e.parent = parent
    return e


def reset(size=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try: sc.render.engine = eng; break
        except Exception: pass
    try: sc.eevee.taa_render_samples = 48
    except Exception: pass
    try: sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.3
    except Exception: pass
    sc.render.resolution_x = size or SIZE; sc.render.resolution_y = size or SIZE; sc.render.resolution_percentage = 100
    sc.render.fps = 30; sc.render.fps_base = 30 / FPS
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    try: sc.view_settings.view_transform = "AgX"
    except Exception: pass
    for lk in ("AgX - Punchy", "Punchy", "AgX - Medium High Contrast"):
        try: sc.view_settings.look = lk; break
        except Exception: pass
    # luz de estudio (HDRI) + luz principal + contraluz na cor de destaque
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True; nt = w.node_tree
    env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(EP + SPEC.get("hdri", "Recursos/3D/hdri/studio_small_09_2k.hdr"))
    bg = nt.nodes["Background"]; bg.inputs["Strength"].default_value = SPEC.get("hdriStrength", 1.0); nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    def area(name, loc, col, power, size):
        ld = bpy.data.lights.new(name, "AREA"); ld.energy = power; ld.color = hexcol(col)[:3]; ld.size = size
        lo = bpy.data.objects.new(name, ld); sc.collection.objects.link(lo); lo.location = loc
        d = Vector((0, 0, 0)) - Vector(loc); lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    area("key", (-2.6, -3.2, 2.8), "#FFF4E6", SPEC.get("key", 450), 2.0)
    area("rim", (2.8, 2.6, 1.6), SPEC.get("rim", "#FF7A1A"), SPEC.get("rimPower", 700), 1.5)
    area("fill", (2.5, -3.0, -1.0), "#DDE6FF", SPEC.get("fill", 120), 3.0)
    cd = bpy.data.cameras.new("cam"); cd.lens = 50; cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam)
    cam.location = (0, -3.3, 0); cam.rotation_euler = (math.pi / 2, 0, 0); sc.camera = cam
    return sc


def add_mesh(obj, root):
    obj.parent = root
    return obj


def build_padlock(root, it):
    gold = material("ouro", it.get("color", "#D9A441"), 1.0, 0.26); chrome = material("cromo", "#E9EBEF", 1.0, 0.1); black = material("preto", "#0E0E0E", 0.2, 0.45)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0)); body = bpy.context.object; body.scale = (1.4, 0.55, 1.15)
    bpy.ops.object.transform_apply(scale=True); bv = body.modifiers.new("bv", "BEVEL"); bv.width = 0.13; bv.segments = 6
    body.data.materials.append(gold); bpy.ops.object.shade_smooth(); add_mesh(body, root)
    hinge = empty("hinge", root, (-0.42, 0, 0))
    parts = []
    for x in (-0.42, 0.42):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.1, depth=0.75, vertices=48, location=(x, 0, 0.62)); parts.append(bpy.context.object)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.42, minor_radius=0.1, major_segments=64, minor_segments=24, rotation=(math.pi / 2, 0, 0), location=(0, 0, 0.99))
    tor = bpy.context.object; bpy.ops.object.transform_apply(location=True, rotation=True)
    bm = bmesh.new(); bm.from_mesh(tor.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < 0.985], context="VERTS"); bm.to_mesh(tor.data); bm.free()
    parts.append(tor)
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = tor; bpy.ops.object.join(); sh = bpy.context.object
    sh.data.materials.clear(); sh.data.materials.append(chrome); bpy.ops.object.shade_smooth()
    sh.parent = hinge; sh.location = sh.location - Vector((-0.42, 0, 0))
    bpy.ops.mesh.primitive_cylinder_add(radius=0.1, depth=0.06, vertices=40, rotation=(math.pi / 2, 0, 0), location=(0, -0.285, 0.08)); k1 = bpy.context.object
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.285, -0.07)); k2 = bpy.context.object; k2.scale = (0.07, 0.06, 0.24)
    for k in (k1, k2): k.data.materials.append(black); add_mesh(k, root)
    if it.get("open") is not None:
        f0 = (it["open"] - it["t0"]) * FPS
        def kz(f, z): hinge.location = (-0.42, 0, z); hinge.keyframe_insert("location", index=2, frame=f)
        def kr(f, r): hinge.rotation_euler = (0, 0, math.radians(r)); hinge.keyframe_insert("rotation_euler", index=2, frame=f)
        kz(f0, 0); kz(f0 + 0.12 * FPS, 0.5); kz(f0 + 0.22 * FPS, 0.4); kz(f0 + 0.3 * FPS, 0.43)
        kr(f0 + 0.15 * FPS, 0); kr(f0 + 0.5 * FPS, it.get("openAngle", -110))
    return 0.82  # cabe com o arco aberto


def build_coin(root, it):
    gold = material("ouro", it.get("color", "#E0A93A"), 1.0, 0.22); gold2 = material("ouro claro", "#F4C85A", 1.0, 0.16)
    bpy.ops.mesh.primitive_cylinder_add(radius=1, depth=0.16, vertices=128, rotation=(math.pi / 2, 0, 0)); c = bpy.context.object
    bv = c.modifiers.new("bv", "BEVEL"); bv.width = 0.03; bv.segments = 4; c.data.materials.append(gold); bpy.ops.object.shade_smooth(); add_mesh(c, root)
    font = bpy.data.fonts.load("C:/Windows/Fonts/ariblk.ttf")
    for side in (-1, 1):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.86, minor_radius=0.03, major_segments=128, minor_segments=12, rotation=(math.pi / 2, 0, 0), location=(0, side * 0.08, 0))
        r = bpy.context.object; r.data.materials.append(gold2); bpy.ops.object.shade_smooth(); add_mesh(r, root)
        td = bpy.data.curves.new("B", "FONT"); td.body = "B"; td.font = font; td.size = 1.15; td.extrude = 0.03; td.align_x = "CENTER"; td.align_y = "CENTER"; td.bevel_depth = 0.01
        t = bpy.data.objects.new("B", td); bpy.context.scene.collection.objects.link(t); t.data.materials.append(gold2)
        t.rotation_euler = (math.pi / 2, 0, 0 if side < 0 else math.pi); t.location = (0, side * 0.1, 0); add_mesh(t, root)
        for bx in (-0.12, 0.1):
            for bz in (0.5, -0.5):
                bpy.ops.mesh.primitive_cube_add(size=1, location=(bx * (-side), side * 0.1, bz)); b = bpy.context.object; b.scale = (0.075, 0.06, 0.16)
                b.data.materials.append(gold2); add_mesh(b, root)
    return 0.95


def build_model(root, it):
    p = EP + "Recursos/3D/" + it["kind"] + "/" + it["kind"] + ".gltf"
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p)
    for o in set(bpy.data.objects) - before:
        if o.parent is None: o.parent = root
    return it.get("fit", 0.95)


def normalize(root, fit):
    bpy.context.view_layer.update()
    pts = []
    for o in root.children_recursive:
        if o.type in ("MESH", "FONT", "CURVE"):
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ctr = (mn + mx) / 2; rad = (mx - mn).length / 2
    s = fit / rad  # esfera de raio 'fit' (a camera ve ~2,37 de largura a 3,3 m com lente 50)
    root.scale = (s, s, s); root.location = -ctr * s


def ease_back(u, k=1.70158):
    u -= 1; return u * u * ((k + 1) * u + k) + 1


def animate(roll, tilt, yaw, it, nf):
    t0 = it["t0"]; dur = it["t1"] - t0; side = it.get("side", 1)
    for f in range(nf + 1):
        t = f / FPS; g = t0 + t
        y = it.get("ry", 0) + it.get("swing", 0) * math.sin(t * 1.7)
        if t < 0.45: y += -side * 95 * (1 - ease_back(t / 0.45))
        if t > dur - 0.26: u = (t - (dur - 0.26)) / 0.26; y += side * 150 * u * u
        if it.get("spinEnd"):
            se = it["spinEnd"] - t0; turns = it.get("turns", 2)
            y += 360 * turns * (1 - (1 - min(1, t / se)) ** 2) - 360 * turns
        r = 0
        if it.get("ring") and it["ring"][0] <= g <= it["ring"][1]: r = 7 * math.sin(g * 2 * math.pi * 11)
        yaw.rotation_euler = (0, 0, math.radians(y)); yaw.keyframe_insert("rotation_euler", index=2, frame=f)
        roll.rotation_euler = (0, math.radians(r), 0); roll.keyframe_insert("rotation_euler", index=1, frame=f)
    tilt.rotation_euler = (math.radians(it.get("rx", 0)), 0, 0)


for it in SPEC["items"]:
    if ONLY and it["name"] != ONLY: continue
    sc = reset(it.get("size"))
    roll = empty("roll"); tilt = empty("tilt", roll); yaw = empty("yaw", tilt); root = empty("root", yaw)
    fit = build_padlock(root, it) if it["kind"] == "padlock" else build_coin(root, it) if it["kind"] == "coin" else build_model(root, it)
    normalize(root, fit)
    nf = int(round((it["t1"] - it["t0"]) * FPS))
    animate(roll, tilt, yaw, it, nf)
    sc.frame_start = 0; sc.frame_end = nf
    if STILL:
        sc.frame_set(int(it.get("stillAt", 0.8) * FPS)); sc.render.filepath = OUT + "/" + it["name"] + "_still.png"; bpy.ops.render.render(write_still=True)
        print("STILL", it["name"], sc.render.filepath); continue
    d = OUT + "/" + it["name"] + "_png/"; os.makedirs(d, exist_ok=True)
    sc.render.filepath = d + "f_"; bpy.ops.render.render(animation=True)
    mov = OUT + "/" + it["name"] + ".mov"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-start_number", "0", "-i", d + "f_%04d.png",
                    "-c:v", "prores_ks", "-profile:v", "4", "-pix_fmt", "yuva444p10le", "-alpha_bits", "16", mov], check=True)
    print("OK", it["name"], mov, nf + 1, "quadros")
