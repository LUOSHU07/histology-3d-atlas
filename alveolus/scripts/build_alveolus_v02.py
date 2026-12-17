"""肺泡 / 血-气屏障 教学模型 v02（盲测第二轮，Hermes，2026-12-17）

v02 相对 v01：
  · 毛细血管网：经纬网格 → 24 条迂曲毛细血管袢 + 21 条吻合支 + 9 条环状吻合（噪声扰动）
  · I 型肺泡细胞核 48 → 135 个（逐颗独立对象）
  · II 型肺泡细胞 9 → 15 个（加 8 个层板体 + 16 根微绒毛）
  · 肺泡孔 6 → 12 个（环 + 暗色孔底）；巨噬细胞 3 → 9 个（加伪足）
  · 新增：胶原纤维 9 对象 · 成纤维细胞 12 个 · 肺泡管上皮核
  · 屏障场景细胞级：内皮核 8、I 型核 5、紧密连接 5、红细胞 8、
    表面活性物质小泡 140、胞质小泡 120、基膜纤维 120

尺度：1 unit = 25 µm。肺泡直径 ≈ 180 µm。
用法： blender -b --factory-startup -P build_alveolus_v02.py -- <outdir> [width]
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
m_hole = color("肺泡孔深部", "7a4b40")
m_coll = color("胶原纤维", "cbb195")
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
ALV = [(-1.0, 2.4), (-1.0, -2.4), (2.4, 0.0)]


def alg_pt(cx, cz, a, t, lift=0.0):
    d = Vector((cos(a), sin(a) * sin(t), sin(a) * cos(t)))
    return Vector((cx, 0.0, cz)) + d * (R + lift), d


def tangent(u, n):
    if u.length < 1e-5:
        u = n.cross(Vector((0, 1, 0)))
    u.normalize()
    return u, n.cross(u).normalized()


# ---- 01 肺泡壁（半剖壳）
group(main_scene, "01 肺泡壁 · 半剖")
for idx, (cx, cz) in enumerate(ALV):
    prof = [(cx + R * cos(a), R * sin(a)) for a in [pi * i / 80 for i in range(81)]]
    v, f = revolve(prof, -0.12, pi + 0.12, 128, z0=cz)
    shell = mesh_obj(f"肺泡 {idx + 1} · 半剖", v, f, m_wall)
    for p in shell.data.vertices:
        p.co = warp(p.co, 0.08)
    recalc_normals(shell)
    add_modifiers(shell, solid=0.12, bevel=0.03)

# ---- 02 I 型肺泡细胞核（逐颗独立）
group(main_scene, "02 I 型肺泡细胞核")
nuc_n = 0
for j, (cx, cz) in enumerate(ALV):
    for _ in range(45):
        a = random.uniform(0.42, 2.72)
        t = random.uniform(0.22, pi - 0.22)
        p, n = alg_pt(cx, cz, a, t, -0.10)
        nuc_n += 1
        b = Buf(f"I 型肺泡细胞核 {nuc_n:03d}", m_nuc)
        b.ball(p, (random.uniform(0.13, 0.17), random.uniform(0.08, 0.11), 0.04),
               axis=n, seg=14, ring=8)
        b.build(warp_amt=0.012)

# ---- 03 II 型肺泡细胞（层板体 + 微绒毛）
group(main_scene, "03 II 型肺泡细胞")
ii_n = 0
II_POS = [(0.78, 0.85), (1.05, 2.05), (1.55, 1.2), (2.1, 0.65), (2.35, 2.3)]
for j, (cx, cz) in enumerate(ALV):
    for k, (a0, t0) in enumerate(II_POS):
        a = a0 + 0.05 * sin(k * 3 + j)
        t = t0 + 0.22 * sin(k * 2.3 + j * 1.1)
        p, n = alg_pt(cx, cz, a, t, -0.16)
        u, w = tangent(Vector((0, 0, 0)) + n.cross(Vector((0, 0, 1))), n)
        ii_n += 1
        b = Buf(f"II 型肺泡细胞 {ii_n:02d}", m_ii)
        b.ball(p, (0.30, 0.27, 0.24), axis=n, seg=16, ring=10)
        b.ball(p + n * 0.20, (0.12, 0.11, 0.08), axis=n, seg=12, ring=7)
        for q in range(8):
            ang = tau * q / 8 + 0.3
            c = p + n * 0.232 + 0.17 * (cos(ang) * u + sin(ang) * w)
            b.ball(c, (0.048, 0.044, 0.038), axis=n, seg=10, ring=6)
        b.build(warp_amt=0.02)

        mv = Buf(f"II 型细胞微绒毛 {ii_n:02d}", m_epi1)
        for q in range(16):
            ang = random.uniform(0, tau)
            rad = random.uniform(0.05, 0.24)
            base = p + n * 0.22 + rad * (cos(ang) * u + sin(ang) * w)
            tip = base + n * random.uniform(0.07, 0.14) + 0.03 * (cos(ang) * u + sin(ang) * w)
            mv.tube([base, tip], [0.016, 0.010], 6)
        mv.build()

# ---- 04 肺泡孔（环 + 暗色孔底）
group(main_scene, "04 肺泡孔 · Kohn 孔")
pore_n = 0
PORE_POS = [(0.95, 0.65), (1.35, 2.2), (1.9, 1.0), (2.35, 1.9)]
for j, (cx, cz) in enumerate(ALV):
    for k, (a0, t0) in enumerate(PORE_POS):
        a = a0 + 0.06 * j
        t = t0 + 0.12 * j
        p, n = alg_pt(cx, cz, a, t, -0.05)
        u, w = tangent(n.cross(Vector((0, 0, 1))), n)
        pore_n += 1
        pts = []
        for q in range(33):
            ang = tau * q / 32
            qq = p + 0.24 * (cos(ang) * u + sin(ang) * w)
            pts.append(Vector((cx, 0, cz)) + (qq - Vector((cx, 0, cz))).normalized() * (R - 0.05))
        b = Buf(f"肺泡孔 {pore_n:02d}", m_pore)
        b.tube(pts, [0.028] * 33, 8)
        b.build()
        hb = Buf(f"肺泡孔底 {pore_n:02d}", m_hole)
        hb.ball(p - n * 0.02, (0.19, 0.19, 0.02), axis=n, seg=14, ring=5)
        hb.build()

# ---- 05 肺泡巨噬细胞
group(main_scene, "05 肺泡巨噬细胞")
MAC_POS = [(1.15, 1.15), (1.65, 1.95), (2.1, 1.35)]
mac_n = 0
for j, (cx, cz) in enumerate(ALV):
    for k, (a0, t0) in enumerate(MAC_POS):
        a = a0 + 0.1 * j
        t = t0 + 0.3 * j
        p, n = alg_pt(cx, cz, a, t, -0.30)
        u, w = tangent(n.cross(Vector((0, 0, 1))), n)
        mac_n += 1
        b = Buf(f"肺泡巨噬细胞 {mac_n:02d}", m_mac)
        b.ball(p, (0.38, 0.34, 0.28), axis=n, seg=16, ring=10)
        for q in range(10):
            ang = tau * q / 10
            c = p + 0.26 * (cos(ang) * u + sin(ang) * w) + n * 0.02
            b.ball(c, (0.10, 0.09, 0.085), axis=n, seg=10, ring=6)
        for q in range(8):
            ang = tau * q / 8 + 0.4
            base = p + 0.28 * (cos(ang) * u + sin(ang) * w)
            tip = base + 0.16 * (cos(ang) * u + sin(ang) * w) + n * 0.10
            b.tube([base, tip], [0.022, 0.010], 6)
        b.build(warp_amt=0.03)

# ---- 06 毛细血管网（迂曲袢 + 吻合支 + 环状吻合）
group(main_scene, "06 毛细血管网 · 袢与吻合")


def cap_pt(cx, cz, u, i, j):
    a = 0.62 + 1.83 * u + 0.16 * sin(6 * pi * u + 1.9 * i + 0.6 * j)
    t = 0.42 + i * (pi - 0.84) / 7 + 0.30 * sin(3.2 * pi * u + i * 1.3 + j)
    d = Vector((cos(a), sin(a) * sin(t), sin(a) * cos(t)))
    return Vector((cx, 0.0, cz)) + d * (R + 0.13)


for j, (cx, cz) in enumerate(ALV):
    for i in range(8):
        pts = [cap_pt(cx, cz, k / 149, i, j) for k in range(150)]
        rs = [0.10 + 0.014 * sin(24 * pi * k / 149 + i * 2 + j) for k in range(150)]
        b = Buf(f"毛细血管袢 {j + 1}-{i + 1:02d}", m_cap)
        b.tube(pts, rs, 18)
        b.build(warp_amt=0.02)
    for i in range(7):
        ub = 0.30 + 0.45 * ((i * 0.37 + j * 0.23) % 1.0)
        p1 = cap_pt(cx, cz, ub, i, j)
        p2 = cap_pt(cx, cz, ub, i + 1, j)
        mid = (p1 + p2) * 0.5
        md = mid - Vector((cx, 0, cz))
        mid = Vector((cx, 0, cz)) + md.normalized() * (R + 0.145)
        b = Buf(f"吻合支 {j + 1}-{i + 1:02d}", m_cap)
        b.tube([p1, mid, p2], [0.082, 0.092, 0.082], 12)
        b.build(warp_amt=0.02)
    for r, ar in enumerate([1.05, 1.58, 2.12]):
        pts = []
        for k in range(80):
            t = 0.12 + (pi - 0.24) * k / 79
            aa = ar + 0.10 * sin(4.5 * t + r * 1.7 + j)
            d = Vector((cos(aa), sin(aa) * sin(t), sin(aa) * cos(t)))
            pts.append(Vector((cx, 0, cz)) + d * (R + 0.13))
        b = Buf(f"环状吻合 {j + 1}-{r + 1}", m_cap)
        b.tube(pts, [0.095] * 80, 16)
        b.build(warp_amt=0.02)

# ---- 07 弹力纤维
group(main_scene, "07 弹力纤维")
for j, (cx, cz) in enumerate(ALV):
    for q in range(6):
        b = Buf(f"弹力纤维 {j + 1}-{q + 1}", m_fiber)
        for _ in range(6):
            a0 = random.uniform(0.6, 2.5)
            t0 = random.uniform(0.5, pi - 0.5)
            ph = random.uniform(0, 6)
            pts = []
            for k in range(30):
                dt = -0.45 + 0.9 * k / 29
                a = a0 + 0.08 * sin(4 * dt + ph)
                t = t0 + dt
                d = Vector((cos(a), sin(a) * sin(t), sin(a) * cos(t)))
                pts.append(Vector((cx, 0, cz)) + d * (R + 0.065))
            b.tube(pts, [0.022] * 30, 8)
        b.build()

# ---- 08 胶原纤维
group(main_scene, "08 胶原纤维")
for j, (cx, cz) in enumerate(ALV):
    for q in range(3):
        b = Buf(f"胶原纤维 {j + 1}-{q + 1}", m_coll)
        for _ in range(4):
            a0 = random.uniform(0.6, 2.4)
            t0 = random.uniform(0.4, pi - 0.4)
            ph = random.uniform(0, 6)
            pts = []
            for k in range(30):
                dt = -0.55 + 1.1 * k / 29
                a = a0 + 0.12 * sin(3 * dt + ph)
                t = t0 + dt
                d = Vector((cos(a), sin(a) * sin(t), sin(a) * cos(t)))
                pts.append(Vector((cx, 0, cz)) + d * (R + 0.075))
            b.tube(pts, [0.032] * 30, 8)
        b.build()

# ---- 09 成纤维细胞
group(main_scene, "09 成纤维细胞")
fb_n = 0
for j, (cx, cz) in enumerate(ALV):
    for q in range(4):
        a = 0.75 + q * 0.48 + 0.1 * j
        t = 0.6 + ((q * 0.9 + j * 0.6) % (pi - 1.2))
        p, n = alg_pt(cx, cz, a, t, 0.16)
        u, w = tangent(n.cross(Vector((0, 0, 1))), n)
        fb_n += 1
        b = Buf(f"成纤维细胞 {fb_n:02d}", m_coll)
        b.ball(p + n * 0.05, (0.10, 0.16, 0.42), axis=u, seg=14, ring=8)
        b.ball(p + n * 0.10, (0.05, 0.07, 0.16), axis=u, seg=10, ring=6)
        b.build(warp_amt=0.02)

# ---- 10 肺泡管
group(main_scene, "10 肺泡管 · 入口")
duct_prof = [(x, 1.3) for x in [-7.2 + 3.6 * i / 40 for i in range(41)]]
v, f = revolve(duct_prof, 0.03, pi - 0.03, 48)
duct = mesh_obj("肺泡管", v, f, m_duct)
for p in duct.data.vertices:
    p.co = warp(p.co, 0.05)
recalc_normals(duct)
add_modifiers(duct, solid=0.12, bevel=0.03)

buf = Buf("肺泡管上皮核", m_nuc)
for _ in range(12):
    x = random.uniform(-7.0, -4.2)
    t = random.uniform(0.35, pi - 0.35)
    p = Vector((x, 1.22 * sin(t), 1.22 * cos(t)))
    d = Vector((0, sin(t), cos(t)))
    buf.ball(p, (0.11, 0.085, 0.05), axis=d, seg=12, ring=7)
buf.build(warp_amt=0.01)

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
group(detail, "11 表面活性物质层")
slab("表面活性物质层", 8.0, 5.0, 0.06, 0.20, m_surf, y=0.0, bev=0.015, dis=0.02)
buf = Buf("表面活性物质小泡", m_surf)
for _ in range(110):
    x = random.uniform(-3.8, 3.8)
    y = random.uniform(-2.44, -2.13)
    r = random.uniform(0.035, 0.075)
    buf.ball(Vector((x, y, 0.235)), (r, r, 0.04), seg=10, ring=6)
buf.build(warp_amt=0.02)

# ---- 08 I 型肺泡细胞
group(detail, "12 I 型肺泡细胞层")
slab("I 型肺泡细胞层", 8.0, 4.6, 0.10, 0.36, m_epi1, y=0.2, bev=0.02, dis=0.03)
buf = Buf("胞质小泡", m_epi1)
for _ in range(140):
    x = random.uniform(-3.8, 3.8)
    y = random.uniform(-2.06, -1.64)
    buf.ball(Vector((x, y, 0.412)), (0.05, 0.05, 0.032), seg=10, ring=6)
buf.build()
for k, (x, y) in enumerate([(-2.9, -1.86), (-1.3, -1.94), (0.3, -1.80), (1.6, -1.92), (3.0, -1.84)]):
    b = Buf(f"I 型细胞核 {k + 1}", m_nuc)
    b.ball(Vector((x, y, 0.412)), (0.30, 0.16, 0.07), axis=Vector((0, 0, 1)), seg=14, ring=8)
    b.build()

# ---- 09 融合基膜
group(detail, "13 融合基膜")
slab("融合基膜", 8.0, 4.1, 0.22, 0.72, m_bm, y=0.45, bev=0.03, dis=0.04)
buf = Buf("基膜纤维", m_fibril)
for row in range(120):
    x = random.uniform(-3.7, 3.1)
    y0 = random.uniform(-1.45, -1.05)
    pts = [Vector((x + 0.04 * k, y0, 0.845 + 0.02 * sin(k * 0.5 + row))) for k in range(19)]
    buf.tube(pts, [random.uniform(0.004, 0.011) for _ in pts], 5)
buf.build()

# ---- 10 毛细血管内皮
group(detail, "14 毛细血管内皮")
slab("毛细血管内皮", 8.0, 3.5, 0.10, 1.06, m_endo, y=0.75, bev=0.02, dis=0.03)
ENDO_NUC = [(-2.7, 0.3), (-0.6, 1.4), (1.2, 0.5), (2.9, 1.6), (-1.6, 0.9), (0.5, 1.1), (2.1, 0.5), (-3.3, 1.3)]
for k, (x, y) in enumerate(ENDO_NUC):
    b = Buf(f"内皮细胞核 {k + 1}", m_nuc)
    b.ball(Vector((x, y, 1.11)), (0.36, 0.14, 0.05), seg=12, ring=7)
    b.build()
for k, x0 in enumerate((-2.8, -1.4, 0.0, 1.4, 2.7)):
    b = Buf(f"紧密连接 {k + 1}", m_tj)
    pts = [Vector((x0 + 0.22 * sin(y * 1.35 + x0), y, 1.115)) for y in [-0.9 + 3.2 * q / 30 for q in range(31)]]
    b.tube(pts, [0.03] * 31, 6)
    b.build()

# ---- 11 红细胞
group(detail, "15 红细胞")
RBC = [(-2.4, 0.2, 1.44), (-1.2, 1.4, 1.42), (-0.3, 0.5, 1.43), (0.9, 1.1, 1.41),
       (1.9, 0.4, 1.44), (2.6, 1.5, 1.42), (0.2, 1.7, 1.43), (2.2, 1.0, 1.42)]
for k, (x, y, z) in enumerate(RBC):
    b = Buf(f"红细胞 {k + 1:02d}", m_rbc)
    b.ball(Vector((x, y, z)), (0.18, 0.18, 0.075), seg=14, ring=8)
    b.build(warp_amt=0.02)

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

main_scene.render.filepath = str(OUT / "alveolus.png")
bpy.ops.render.render(scene=main_scene.name, write_still=True)

loc1b = Vector((2.7, 20.0, 6.0))
cam.location = loc1b
cam.rotation_euler = (T1 - loc1b).to_track_quat("-Z", "Y").to_euler()
main_scene.render.filepath = str(OUT / "capillaries.png")
bpy.ops.render.render(scene=main_scene.name, write_still=True)

detail.render.filepath = str(OUT / "barrier.png")
bpy.ops.render.render(scene=detail.name, write_still=True)

loc2b = Vector((0.6, -15.0, 4.2))
cam2.location = loc2b
cam2.rotation_euler = (Vector((0.0, 0.0, 0.8)) - loc2b).to_track_quat("-Z", "Y").to_euler()
cam2.data.ortho_scale = 10.0
detail.render.filepath = str(OUT / "layers.png")
bpy.ops.render.render(scene=detail.name, write_still=True)
