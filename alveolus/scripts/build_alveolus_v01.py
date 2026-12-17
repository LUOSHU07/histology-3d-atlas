"""肺泡 / 血-气屏障 教学模型（盲测 v01，Hermes，2026-12-17）

尺度：1 unit = 25 µm。肺泡直径 ≈ 180 µm（半径 3.6 units）；3 个肺泡构成肺泡囊。
场景：
  01 肺泡囊 · Alveolar sac
  02 血-气屏障 · 局部展开
用法： blender -b --factory-startup -P build_alveolus_v01.py -- <outdir> [width]
"""
import random
import sys
from math import cos, pi, sin, tau
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector, noise

args = sys.argv[sys.argv.index("--") + 1:]
OUT = Path(args[0]).resolve()
WIDTH = int(args[1]) if len(args) > 1 else 1100
OUT.mkdir(parents=True, exist_ok=False)

random.seed(41)
noise.seed_set(19)

bpy.ops.wm.read_factory_settings(use_empty=True)
main_scene = bpy.context.scene
main_scene.name = "01 肺泡囊 · Alveolar sac"

groups = {}
layer = None


def group(scene, name):
    global layer
    if name not in groups:
        c = bpy.data.collections.new(name)
        scene.collection.children.link(c)
        groups[name] = c
    layer = groups[name]
    return layer


# ---------------------------------------------------------------- 材质
def color(name, hexcode):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    rgb = tuple((v / 255) ** 2.2 for v in bytes.fromhex(hexcode))
    mat.diffuse_color = (*rgb, 1)
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    bs = nodes.get("Principled BSDF")
    bs.inputs["Roughness"].default_value = 0.47
    try:
        bs.inputs["Subsurface Weight"].default_value = 0.085
        bs.inputs["Subsurface Scale"].default_value = 0.07
    except KeyError:
        pass
    pos = nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    last = None
    for scale, strength, dist in [(5.2, .41, .048), (32, .66, .029), (115, .48, .008)]:
        tex = nodes.new("ShaderNodeTexNoise")
        link(pos, tex.inputs[0])
        tex.inputs["Scale"].default_value = scale
        tex.inputs["Detail"].default_value = 4
        tex.inputs["Distortion"].default_value = .32
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = strength
        bump.inputs["Distance"].default_value = dist
        link(tex.outputs[0], bump.inputs["Height"])
        if last is not None:
            link(last, bump.inputs["Normal"])
        else:
            ramp = nodes.new("ShaderNodeValToRGB")
            for el, f, k in zip(ramp.color_ramp.elements, (.26, .75), (.53, 1.24)):
                el.position = f
                el.color = (*(c * k for c in rgb), 1)
            link(tex.outputs[0], ramp.inputs[0])
            link(ramp.outputs[0], bs.inputs[0])
        last = bump.outputs[0]
    link(last, bs.inputs["Normal"])
    return mat


m_wall = color("肺泡壁", "d9a08c")
m_nuc = color("细胞核", "6f3f4c")
m_ii = color("II 型肺泡细胞", "cf8a6f")
m_cap = color("毛细血管", "a43f3e")
m_fiber = color("弹力纤维", "b07a5a")
m_duct = color("肺泡管", "c07e6c")
m_mac = color("肺泡巨噬细胞", "b98a6a")
m_pore = color("肺泡孔", "f0d9b8")
m_surf = color("表面活性物质", "f1d88f")
m_epi1 = color("I 型肺泡细胞", "e7b49a")
m_bm = color("融合基膜", "b48278")
m_fibril = color("基膜纤维", "c59a8e")
m_endo = color("毛细血管内皮", "c96557")
m_rbc = color("红细胞", "aa4240")
m_tj = color("紧密连接", "f1d1a6")


# ---------------------------------------------------------------- 几何工具
def mesh_obj(name, verts, faces, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    layer.objects.link(ob)
    if mat is not None:
        me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = smooth
    return ob


def warp(p, amt=0.075):
    return p + amt * (noise.noise_vector(p * 1.9) + 0.35 * noise.noise_vector(p * 7.5))


def recalc_normals(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


def add_modifiers(ob, solid=None, bevel=None):
    if solid:
        m = ob.modifiers.new("壁厚", "SOLIDIFY")
        m.thickness = solid
        m.offset = 0
    if bevel:
        m = ob.modifiers.new("软化切缘", "BEVEL")
        m.width = bevel
        m.segments = 3


class Buf:
    def __init__(self, name, mat):
        self.name = name
        self.mat = mat
        self.v = []
        self.f = []

    def tube(self, pts, radii, n=12, close_ends=True):
        if len(pts) < 2:
            return
        start = len(self.v)
        t0 = (pts[1] - pts[0]).normalized()
        side = t0.orthogonal().normalized()
        for j, p in enumerate(pts):
            t = (pts[min(j + 1, len(pts) - 1)] - pts[max(j - 1, 0)]).normalized()
            side = (side - t * side.dot(t)).normalized()
            b = t.cross(side)
            for k in range(n):
                a = tau * k / n
                self.v.append(tuple(p + radii[j] * (side * cos(a) + b * sin(a))))
            if j:
                h = start + (j - 1) * n
                self.f.extend((h + k, h + (k + 1) % n, h + n + (k + 1) % n, h + n + k)
                              for k in range(n))
        if close_ends:
            self.f.append(tuple(reversed(range(start, start + n))))
            self.f.append(tuple(range(len(self.v) - n, len(self.v))))

    def ball(self, center, radii, axis=None, seg=14, ring=9):
        a, b, c = radii
        R = axis.to_track_quat("Z", "Y").to_matrix() if axis is not None else None
        base = len(self.v)
        top = center + (R @ Vector((0, 0, c)) if R else Vector((0, 0, c)))
        self.v.append(tuple(top))
        for i in range(1, ring):
            th = pi * i / ring
            z = c * cos(th)
            rr = sin(th)
            for k in range(seg):
                ang = tau * k / seg
                loc = Vector((a * rr * cos(ang), b * rr * sin(ang), z))
                self.v.append(tuple(center + (R @ loc if R else loc)))
        bottom = center + (R @ Vector((0, 0, -c)) if R else Vector((0, 0, -c)))
        self.v.append(tuple(bottom))
        for k in range(seg):
            self.f.append((base, base + 1 + k, base + 1 + (k + 1) % seg))
        for i in range(1, ring - 1):
            h1 = base + 1 + (i - 1) * seg
            h2 = base + 1 + i * seg
            for k in range(seg):
                self.f.append((h1 + k, h1 + (k + 1) % seg, h2 + (k + 1) % seg, h2 + k))
        last = base + 1 + (ring - 2) * seg
        bot = base + 1 + (ring - 1) * seg
        for k in range(seg):
            self.f.append((bot, last + (k + 1) % seg, last + k))

    def build(self, warp_amt=0.0, smooth=True):
        if warp_amt:
            self.v = [tuple(warp(Vector(p), warp_amt)) for p in self.v]
        return mesh_obj(self.name, self.v, self.f, self.mat, smooth)


def revolve(profile, a0, a1, count, z0=0.0):
    """绕 X 轴回转；profile 的 (x, r) 支持 r=0 的极点（单顶点扇形收口）。"""
    verts, faces, rings = [], [], []
    for x, r in profile:
        if r < 1e-9:
            rings.append(("pole", len(verts)))
            verts.append((x, 0.0, z0))
        else:
            start = len(verts)
            for j in range(count + 1):
                t = a0 + (a1 - a0) * j / count
                verts.append((x, r * sin(t), r * cos(t) + z0))
            rings.append(("ring", start))
    for k in range(len(profile) - 1):
        (ka, ia), (kb, ib) = rings[k], rings[k + 1]
        if ka == "ring" and kb == "ring":
            for j in range(count):
                faces.append((ia + j, ib + j, ib + j + 1, ia + j + 1))
        elif ka == "pole" and kb == "ring":
            for j in range(count):
                faces.append((ia, ib + j, ib + j + 1))
        elif ka == "ring" and kb == "pole":
            for j in range(count):
                faces.append((ia + j, ib, ia + j + 1))
    return verts, faces


# ================================================================ 场景 01
R = 3.6
ALV = [(-1.0, 2.4), (-1.0, -2.4), (2.4, 0.0)]  # (cx, cz) 三个肺泡球心


def alg_pt(cx, cz, a, t, lift=0.0):
    """肺泡球面：a 为极角（0..π），t 为绕 X 轴角（y≥0 半），lift 为沿法线的偏移。"""
    d = Vector((cos(a), sin(a) * sin(t), sin(a) * cos(t)))
    return Vector((cx, 0.0, cz)) + d * (R + lift), d


# ---- 01 肺泡壁
group(main_scene, "01 肺泡壁 · 半剖与上皮")
for idx, (cx, cz) in enumerate(ALV):
    prof = [(cx + R * cos(a), R * sin(a)) for a in [pi * i / 48 for i in range(49)]]
    v, f = revolve(prof, -0.12, pi + 0.12, 72, z0=cz)
    shell = mesh_obj(f"肺泡 {idx + 1} · 半剖", v, f, m_wall)
    for p in shell.data.vertices:
        p.co = warp(p.co, 0.08)
    recalc_normals(shell)
    add_modifiers(shell, solid=0.12, bevel=0.03)

buf = Buf("I 型肺泡细胞核", m_nuc)
for cx, cz in ALV:
    for _ in range(16):
        a = random.uniform(0.5, 2.65)
        t = random.uniform(0.3, pi - 0.3)
        p, n = alg_pt(cx, cz, a, t, -0.10)
        buf.ball(p, (0.17, 0.10, 0.045), axis=n, seg=10, ring=6)
buf.build(warp_amt=0.015)

buf = Buf("II 型肺泡细胞", m_ii)
for j, (cx, cz) in enumerate(ALV):
    for k, (a, t) in enumerate([(0.85, 1.0 + j * 0.3), (1.55, 2.1 - j * 0.2), (2.25, 0.8 + j * 0.4)]):
        p, n = alg_pt(cx, cz, a, t, -0.16)
        buf.ball(p, (0.30, 0.27, 0.24), axis=n, seg=12, ring=8)
        buf.ball(p + n * 0.20, (0.12, 0.11, 0.08), axis=n, seg=10, ring=6)
buf.build(warp_amt=0.02)

# ---- 02 肺泡孔
group(main_scene, "02 肺泡孔 · Kohn 孔")
pore_n = 0
for j, (cx, cz) in enumerate(ALV):
    for (a, t) in [(1.25, 0.72 + j * 0.2), (2.05, 2.25 - j * 0.15)]:
        pore_n += 1
        p, n = alg_pt(cx, cz, a, t, -0.05)
        u = n.cross(Vector((0, 0, 1)))
        if u.length < 1e-5:
            u = n.cross(Vector((0, 1, 0)))
        u.normalize()
        w = n.cross(u)
        pts = []
        for k in range(25):
            ang = tau * k / 24
            q = p + 0.24 * (cos(ang) * u + sin(ang) * w)
            pts.append(Vector((cx, 0, cz)) + (q - Vector((cx, 0, cz))).normalized() * (R - 0.05))
        buf = Buf(f"肺泡孔 {pore_n:02d}", m_pore)
        buf.tube(pts, [0.028] * 25, 6)
        buf.build()

# ---- 03 肺泡巨噬细胞
group(main_scene, "03 肺泡巨噬细胞")
for idx, (cx, cz) in enumerate(ALV):
    a, t = [(1.15, 1.15), (1.65, 1.95), (2.0, 1.35)][idx]
    p, n = alg_pt(cx, cz, a, t, -0.30)
    u = n.cross(Vector((0, 0, 1)))
    if u.length < 1e-5:
        u = n.cross(Vector((0, 1, 0)))
    u.normalize()
    w = n.cross(u)
    buf = Buf(f"肺泡巨噬细胞 {idx + 1:02d}", m_mac)
    buf.ball(p, (0.38, 0.34, 0.28), axis=n, seg=14, ring=9)
    for k in range(6):
        ang = tau * k / 6
        c = p + 0.26 * (cos(ang) * u + sin(ang) * w) + n * 0.04
        buf.ball(c, (0.10, 0.09, 0.085), axis=n, seg=8, ring=5)
    buf.build(warp_amt=0.03)

# ---- 04 毛细血管网（外表面）
group(main_scene, "04 毛细血管网")
buf = Buf("毛细血管网", m_cap)
for j, (cx, cz) in enumerate(ALV):
    for i, a0 in enumerate([0.70, 1.10, 1.50, 1.90, 2.30, 2.62]):
        pts = []
        for k in range(61):
            t = -0.10 + (pi + 0.20) * k / 60
            a = a0 + 0.05 * sin(3 * t + i * 1.7 + j)
            d = Vector((cos(a), sin(a) * sin(t), sin(a) * cos(t)))
            pts.append(Vector((cx, 0, cz)) + d * (R + 0.13))
        buf.tube(pts, [0.10] * 61, 10)
    for tk in (0.55, 1.15, 1.75, 2.35):
        pts = []
        for k in range(41):
            a = 0.5 + (2.6 - 0.5) * k / 40
            t = tk + 0.05 * sin(2.6 * a + tk)
            d = Vector((cos(a), sin(a) * sin(t), sin(a) * cos(t)))
            pts.append(Vector((cx, 0, cz)) + d * (R + 0.13))
        buf.tube(pts, [0.10] * 41, 10)
buf.build(warp_amt=0.03)

# ---- 05 弹力纤维（外表面）
group(main_scene, "05 弹力纤维")
for idx, (cx, cz) in enumerate(ALV):
    buf = Buf(f"弹力纤维 {idx + 1:02d}", m_fiber)
    for _ in range(12):
        a0 = random.uniform(0.6, 2.5)
        t0 = random.uniform(0.5, pi - 0.5)
        ph = random.uniform(0, 6)
        pts = []
        for k in range(25):
            dt = -0.45 + 0.9 * k / 24
            a = a0 + 0.08 * sin(4 * dt + ph)
            t = t0 + dt
            d = Vector((cos(a), sin(a) * sin(t), sin(a) * cos(t)))
            pts.append(Vector((cx, 0, cz)) + d * (R + 0.065))
        buf.tube(pts, [0.022] * 25, 5)
    buf.build()

# ---- 06 肺泡管
group(main_scene, "06 肺泡管 · 入口")
duct_prof = [(x, 1.3) for x in [-7.2 + 3.6 * i / 24 for i in range(25)]]
v, f = revolve(duct_prof, 0.03, pi - 0.03, 28)
duct = mesh_obj("肺泡管", v, f, m_duct)
for p in duct.data.vertices:
    p.co = warp(p.co, 0.05)
recalc_normals(duct)
add_modifiers(duct, solid=0.12, bevel=0.03)

# ---- 摄影棚（场景 01）
group(main_scene, "01 · 摄影棚")
cam = bpy.data.objects.new("正交相机", bpy.data.cameras.new("镜头"))
layer.objects.link(cam)
main_scene.camera = cam
cam.data.type = "ORTHO"
cam.data.ortho_scale = 18.0
T1 = Vector((0.7, 0.0, 0.0))
loc1 = Vector((-1.3, -20.0, 8.0))
cam.location = loc1
cam.rotation_euler = (T1 - loc1).to_track_quat("-Z", "Y").to_euler()
for p, power, tint in [((-5, -7, 9), 1500, (1, .85, .73)), ((6, -5, 3), 520, (.65, .85, 1)),
                       ((1, 5, 6), 1520, (1, .69, .55)), ((-2, -6, -5), 260, (.66, .82, 1))]:
    ld = bpy.data.lights.new("柔光", "AREA")
    ld.energy, ld.size, ld.color = power, 6, tint
    lo = bpy.data.objects.new("柔光", ld)
    layer.objects.link(lo)
    lo.location = p
    lo.rotation_euler = (-Vector(p)).to_track_quat("-Z", "Y").to_euler()

main_scene.world = bpy.data.worlds.new("深色世界")
main_scene.world.color = (.008, .006, .009)
main_scene.world.use_nodes = True
main_scene.world.node_tree.nodes.get("Background").inputs[0].default_value = (.008, .006, .009, 1)
main_scene.render.engine = "CYCLES"
main_scene.cycles.samples = 4 if WIDTH < 900 else 16
main_scene.cycles.use_denoising = True
main_scene.render.resolution_x = WIDTH
main_scene.render.resolution_y = round(WIDTH * 0.68)
main_scene.render.resolution_percentage = 100
try:
    main_scene.view_settings.look = "AgX - Medium High Contrast"
except TypeError:
    pass

# ================================================================ 场景 02
detail = bpy.data.scenes.new("02 血-气屏障 · 局部展开")


def slab(name, sx, sy, sz, z, mat, y=0.0, bev=0.02, sub=2, dis=0.03):
    bpy.ops.mesh.primitive_cube_add(location=(0, y, z))
    ob = bpy.context.object
    ob.name = name
    ob.dimensions = (sx, sy, sz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    layer.objects.link(ob)
    ob.data.materials.append(mat)
    b = ob.modifiers.new("边缘", "BEVEL")
    b.width, b.segments = bev, 3
    s = ob.modifiers.new("微起伏", "SUBSURF")
    s.subdivision_type = "SIMPLE"
    s.levels = s.render_levels = sub
    d = ob.modifiers.new("微纹理", "DISPLACE")
    d.texture = bpy.data.textures.new(f"纹理-{name}", "CLOUDS")
    d.texture.noise_scale, d.strength = 0.41, dis
    return ob


# ---- 07 表面活性物质
group(detail, "07 表面活性物质层")
slab("表面活性物质层", 8.0, 5.0, 0.06, 0.20, m_surf, y=0.0, bev=0.015, dis=0.02)

# ---- 08 I 型肺泡细胞
group(detail, "08 I 型肺泡细胞层")
slab("I 型肺泡细胞层", 8.0, 4.6, 0.10, 0.36, m_epi1, y=0.2, bev=0.02, dis=0.03)
buf = Buf("I 型细胞核", m_nuc)
for x, y in [(-1.8, -0.9), (1.6, 1.0), (0.2, -0.4)]:
    buf.ball(Vector((x, y, 0.295)), (0.30, 0.20, 0.05), seg=12, ring=7)
buf.build()

# ---- 09 融合基膜
group(detail, "09 融合基膜")
slab("融合基膜", 8.0, 4.1, 0.22, 0.72, m_bm, y=0.45, bev=0.03, dis=0.04)
buf = Buf("基膜纤维", m_fibril)
for row in range(40):
    x = random.uniform(-3.7, 3.1)
    y0 = random.uniform(-1.45, -1.05)
    pts = [Vector((x + 0.04 * k, y0, 0.845 + 0.02 * sin(k * 0.5 + row))) for k in range(19)]
    buf.tube(pts, [random.uniform(0.004, 0.011) for _ in pts], 5)
buf.build()

# ---- 10 毛细血管内皮
group(detail, "10 毛细血管内皮")
slab("毛细血管内皮", 8.0, 3.5, 0.10, 1.06, m_endo, y=0.75, bev=0.02, dis=0.03)
buf = Buf("内皮细胞核", m_nuc)
for x, y in [(-2.7, 0.3), (-0.6, 1.4), (1.2, 0.5), (2.9, 1.6)]:
    buf.ball(Vector((x, y, 1.11)), (0.36, 0.14, 0.05), seg=12, ring=7)
buf.build()

buf = Buf("紧密连接", m_tj)
for x0 in (-2.2, 0.2, 2.4):
    pts = [Vector((x0 + 0.25 * sin(y * 1.3 + x0), y, 1.115))
           for y in [-0.9 + 3.2 * k / 30 for k in range(31)]]
    buf.tube(pts, [0.03] * 31, 6)
buf.build()

# ---- 11 红细胞
group(detail, "11 红细胞")
buf = Buf("红细胞", m_rbc)
for x, y, z in [(-2.4, 0.2, 1.44), (-1.2, 1.4, 1.42), (-0.3, 0.5, 1.43),
                (0.9, 1.1, 1.41), (1.9, 0.4, 1.44), (2.6, 1.5, 1.42)]:
    buf.ball(Vector((x, y, z)), (0.18, 0.18, 0.075), seg=14, ring=8)
buf.build(warp_amt=0.02)

# ---- 摄影棚（场景 02）
group(detail, "02 · 摄影棚")
cam2 = bpy.data.objects.new("正交相机2", bpy.data.cameras.new("镜头2"))
layer.objects.link(cam2)
detail.camera = cam2
cam2.data.type = "ORTHO"
cam2.data.ortho_scale = 13.8
loc2 = Vector((7.0, -17.0, 10.8))
T2 = Vector((0.0, 0.0, 0.8))
cam2.location = loc2
cam2.rotation_euler = (T2 - loc2).to_track_quat("-Z", "Y").to_euler()
for p, power, tint in [((-5, -7, 9), 1500, (1, .85, .73)), ((6, -5, 3), 520, (.65, .85, 1)),
                       ((1, 5, 6), 1520, (1, .69, .55)), ((-2, -6, -5), 260, (.66, .82, 1))]:
    ld = bpy.data.lights.new("柔光2", "AREA")
    ld.energy, ld.size, ld.color = power, 6, tint
    lo = bpy.data.objects.new("柔光2", ld)
    layer.objects.link(lo)
    lo.location = p
    lo.rotation_euler = (-Vector(p)).to_track_quat("-Z", "Y").to_euler()

detail.world = bpy.data.worlds.new("深色世界2")
detail.world.color = (.008, .006, .009)
detail.world.use_nodes = True
detail.world.node_tree.nodes.get("Background").inputs[0].default_value = (.008, .006, .009, 1)
detail.render.engine = "CYCLES"
detail.cycles.samples = 4 if WIDTH < 900 else 16
detail.cycles.use_denoising = True
detail.render.resolution_x = WIDTH
detail.render.resolution_y = round(WIDTH * 0.68)
detail.render.resolution_percentage = 100
try:
    detail.view_settings.look = "AgX - Medium High Contrast"
except TypeError:
    pass

# ================================================================ 保存 + 渲染
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "alveolus.blend"))
print("SAVED", OUT / "alveolus.blend")

# 1) 肺泡囊 · 腔内视角（从 -y 看半剖开口）
main_scene.render.filepath = str(OUT / "alveolus.png")
bpy.ops.render.render(scene=main_scene.name, write_still=True)

# 2) 肺泡囊 · 外面视角（从 +y 看毛细血管网）
loc1b = Vector((2.7, 20.0, 6.0))
cam.location = loc1b
cam.rotation_euler = (T1 - loc1b).to_track_quat("-Z", "Y").to_euler()
main_scene.render.filepath = str(OUT / "capillaries.png")
bpy.ops.render.render(scene=main_scene.name, write_still=True)

# 3) 血-气屏障
detail.render.filepath = str(OUT / "barrier.png")
bpy.ops.render.render(scene=detail.name, write_still=True)

# 4) 血-气屏障 · 层序低角度（看五层的侧边叠压）
loc2b = Vector((0.6, -15.0, 4.2))
cam2.location = loc2b
cam2.rotation_euler = (Vector((0.0, 0.0, 0.8)) - loc2b).to_track_quat("-Z", "Y").to_euler()
cam2.data.ortho_scale = 10.0
detail.render.filepath = str(OUT / "layers.png")
bpy.ops.render.render(scene=detail.name, write_still=True)
