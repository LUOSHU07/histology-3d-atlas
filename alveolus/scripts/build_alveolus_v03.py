"""肺泡 / 血-气屏障 教学模型 v03（追平 Codex 密度版，Hermes，2026-12-17）

v03 相对 v02：
  · 肺泡壁：160×96 → 360×640 放样 + 双尺度噪声位移（多 3 倍面）
  · 新增 I 型肺泡细胞边界（铺路石网格，6 行 ×10 列/肺泡），每格一颗核（60/肺泡）
  · 毛细血管：8→16 条袢/肺泡、14→15 条吻合支、3→5 条环状吻合；袢管 200 点×22 边
    新增 240 个毛细血管内皮核、48 个周细胞（逐颗独立对象）
  · 弹力纤维 10 对象/肺泡（180 段弧）、胶原纤维 8 对象/肺泡（96 束）、成纤维细胞 18
  · 新增 I 型细胞小凹 3 对象（腔面 250 个/肺泡）
  · 细部：内皮细胞边界 11、糖萼、II 型细胞局部 1、基膜纤维 300、小泡 160/240、红细胞 12

尺度：1 unit = 25 µm。肺泡直径 ≈ 180 µm。
用法： blender -b --factory-startup -P build_alveolus_v03.py -- <outdir> [width]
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

random.seed(73)
noise.seed_set(23)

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

    # 大尺度色斑 + 粗糙度起伏
    big = nodes.new("ShaderNodeTexNoise")
    link(pos, big.inputs[0])
    big.inputs["Scale"].default_value = 1.35
    big.inputs["Detail"].default_value = 3
    big.inputs["Roughness"].default_value = 0.55
    mottle = nodes.new("ShaderNodeValToRGB")
    mottle.color_ramp.elements[0].position = 0.30
    mottle.color_ramp.elements[0].color = (0.76, 0.76, 0.76, 1)
    mottle.color_ramp.elements[1].position = 0.74
    mottle.color_ramp.elements[1].color = (1.12, 1.12, 1.12, 1)
    link(big.outputs[0], mottle.inputs[0])
    rramp = nodes.new("ShaderNodeValToRGB")
    rramp.color_ramp.elements[0].position = 0.30
    rramp.color_ramp.elements[0].color = (0.58, 0.58, 0.58, 1)
    rramp.color_ramp.elements[1].position = 0.78
    rramp.color_ramp.elements[1].color = (0.34, 0.34, 0.34, 1)
    link(big.outputs[0], rramp.inputs[0])
    link(rramp.outputs[0], bs.inputs["Roughness"])

    last = None
    base_ramp = None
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
            base_ramp = ramp
        last = bump.outputs[0]
    link(last, bs.inputs["Normal"])
    mix = nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 0.55
    link(base_ramp.outputs[0], mix.inputs[1])
    link(mottle.outputs[0], mix.inputs[2])
    link(mix.outputs[0], bs.inputs[0])
    return mat


m_wall = color("肺泡壁", "d9a08c")
m_border = color("I 型细胞边界", "c18a75")
m_nuc = color("细胞核", "6f3f4c")
m_ii = color("II 型肺泡细胞", "cf8a6f")
m_cap = color("毛细血管", "a43f3e")
m_fiber = color("弹力纤维", "b07a5a")
m_duct = color("肺泡管", "c07e6c")
m_mac = color("肺泡巨噬细胞", "b98a6a")
m_pore = color("肺泡孔", "f0d9b8")
m_hole = color("肺泡孔深部", "7a4b40")
m_coll = color("胶原纤维", "cbb195")
m_peri = color("周细胞", "b06a58")
m_surf = color("表面活性物质", "f1d88f")
m_epi1 = color("I 型肺泡细胞", "e7b49a")
m_bm = color("融合基膜", "b48278")
m_fibril = color("基膜纤维", "c59a8e")
m_endo = color("毛细血管内皮", "c96557")
m_rbc = color("红细胞", "aa4240")
m_tj = color("紧密连接", "f1d1a6")
m_gly = color("糖萼", "e2a48f")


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


def shell_warp(p):
    """肺泡壁的位移（与壳顶点一致）：低频 + 细褶皱"""
    p = warp(p, 0.08)
    return p + 0.018 * noise.noise_vector(p * 3.6) + 0.005 * noise.noise_vector(p * 9.0)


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
A0, A1 = 0.50, 2.66           # 上皮格在 a 方向的范围
T0, T1 = 0.20, pi - 0.20      # 上皮格在 t 方向的范围
ROWS, COLS = 6, 10


def alg_pt(cx, cz, a, t, lift=0.0):
    d = Vector((cos(a), sin(a) * sin(t), sin(a) * cos(t)))
    return Vector((cx, 0.0, cz)) + d * (R + lift), d


def p_on(cx, cz, a, t, lift=0.0):
    """贴在（已位移的）肺泡壁面上的点"""
    p, n = alg_pt(cx, cz, a, t, lift)
    return shell_warp(p), n


def tangent(u, n):
    if u.length < 1e-5:
        u = n.cross(Vector((0, 1, 0)))
    u.normalize()
    return u, n.cross(u).normalized()


# ---- 01 肺泡壁（半剖壳，360×640 放样 + 双尺度位移）
group(main_scene, "01 肺泡壁 · 半剖")
for idx, (cx, cz) in enumerate(ALV):
    prof = [(cx + R * cos(a), R * sin(a)) for a in [pi * i / 320 for i in range(321)]]
    v, f = revolve(prof, -0.12, pi + 0.12, 620, z0=cz)
    shell = mesh_obj(f"肺泡 {idx + 1} · 半剖", v, f, m_wall)
    for p in shell.data.vertices:
        p.co = shell_warp(p.co)
    recalc_normals(shell)
    add_modifiers(shell, solid=0.12, bevel=0.03)

# ---- 02 I 型肺泡细胞核（每格一颗，60/肺泡）
group(main_scene, "02 I 型肺泡细胞核")
nuc_n = 0
DA = (A1 - A0) / ROWS
DT = (T1 - T0) / COLS
for j, (cx, cz) in enumerate(ALV):
    for k in range(ROWS):
        for l in range(COLS):
            a = A0 + DA * (k + 0.5) + random.uniform(-0.03, 0.03)
            t = T0 + DT * (l + 0.5 + (0.5 if k % 2 else 0.0)) + random.uniform(-0.03, 0.03)
            p, n = p_on(cx, cz, a, t, -0.09)
            nuc_n += 1
            b = Buf(f"I 型肺泡细胞核 {nuc_n:03d}", m_nuc)
            b.ball(p, (random.uniform(0.13, 0.17), random.uniform(0.09, 0.12), 0.045),
                   axis=n, seg=14, ring=8)
            b.build(warp_amt=0.012)

# ---- 03 I 型肺泡细胞边界（铺路石网格）
group(main_scene, "03 I 型肺泡细胞边界")
for j, (cx, cz) in enumerate(ALV):
    b = Buf(f"I 型细胞边界 {j + 1}", m_border)
    for k in range(1, ROWS):                      # 环向（a 恒定）
        ab = A0 + DA * k
        pts = []
        for q in range(60):
            t = T0 + (T1 - T0) * q / 59
            a = ab + 0.035 * sin(3.5 * t + k * 1.2 + j)
            p, _ = p_on(cx, cz, a, t, -0.075)
            pts.append(p)
        b.tube(pts, [0.024] * 60, 6)
    for k in range(ROWS):                         # 经向短线（a 方向一格）
        for l in range(COLS + 1 if k % 2 == 0 else COLS):
            t = T0 + DT * (l + (0.5 if k % 2 else 0.0))
            if t > T1 + 1e-6:
                continue
            pts = []
            for q in range(20):
                a = A0 + DA * (k + q / 19)
                tt = t + 0.03 * sin(pi * q / 19) * (1 if l % 2 else -1)
                p, _ = p_on(cx, cz, a, tt, -0.075)
                pts.append(p)
            b.tube(pts, [0.024] * 20, 6)
    b.build()

# ---- 04 II 型肺泡细胞（层板体 + 微绒毛）
group(main_scene, "04 II 型肺泡细胞")
ii_n = 0
II_POS = [(0.72, 0.80), (0.95, 2.15), (1.30, 1.25), (1.62, 2.55), (1.95, 0.68),
          (2.25, 1.78), (2.46, 2.60)]
for j, (cx, cz) in enumerate(ALV):
    for k, (a0, t0) in enumerate(II_POS):
        a = a0 + 0.05 * sin(k * 3 + j)
        t = t0 + 0.2 * sin(k * 2.3 + j * 1.1)
        p, n = p_on(cx, cz, a, t, -0.16)
        u, w = tangent(n.cross(Vector((0, 0, 1))), n)
        ii_n += 1
        b = Buf(f"II 型肺泡细胞 {ii_n:02d}", m_ii)
        b.ball(p, (0.30, 0.27, 0.24), axis=n, seg=16, ring=10)
        b.ball(p + n * 0.20, (0.12, 0.11, 0.08), axis=n, seg=12, ring=7)
        for q in range(10):
            ang = tau * q / 10 + 0.3
            c = p + n * 0.232 + 0.17 * (cos(ang) * u + sin(ang) * w)
            b.ball(c, (0.048, 0.044, 0.038), axis=n, seg=10, ring=6)
        b.build(warp_amt=0.02)

        mv = Buf(f"II 型细胞微绒毛 {ii_n:02d}", m_epi1)
        for q in range(20):
            ang = random.uniform(0, tau)
            rad = random.uniform(0.05, 0.24)
            base = p + n * 0.22 + rad * (cos(ang) * u + sin(ang) * w)
            tip = base + n * random.uniform(0.07, 0.15) + 0.03 * (cos(ang) * u + sin(ang) * w)
            mv.tube([base, tip], [0.016, 0.010], 6)
        mv.build()

# ---- 05 肺泡孔（环 + 暗色孔底）
group(main_scene, "05 肺泡孔 · Kohn 孔")
pore_n = 0
PORE_POS = [(0.85, 0.65), (1.20, 2.30), (1.65, 1.00), (2.05, 1.90), (2.45, 0.55)]
for j, (cx, cz) in enumerate(ALV):
    for k, (a0, t0) in enumerate(PORE_POS):
        a = a0 + 0.06 * j
        t = t0 + 0.12 * j
        p, n = p_on(cx, cz, a, t, -0.05)
        u, w = tangent(n.cross(Vector((0, 0, 1))), n)
        pore_n += 1
        pts = []
        for q in range(41):
            ang = tau * q / 40
            qq = p + 0.24 * (cos(ang) * u + sin(ang) * w)
            pts.append(Vector((cx, 0, cz)) + (qq - Vector((cx, 0, cz))).normalized() * (R - 0.05))
        b = Buf(f"肺泡孔 {pore_n:02d}", m_pore)
        b.tube(pts, [0.03] * 41, 8)
        b.build()
        hb = Buf(f"肺泡孔底 {pore_n:02d}", m_hole)
        hb.ball(p - n * 0.02, (0.19, 0.19, 0.02), axis=n, seg=16, ring=5)
        hb.build()

# ---- 06 肺泡巨噬细胞
group(main_scene, "06 肺泡巨噬细胞")
MAC_POS = [(1.15, 1.15), (1.65, 1.95), (2.1, 1.35)]
mac_n = 0
for j, (cx, cz) in enumerate(ALV):
    for k, (a0, t0) in enumerate(MAC_POS):
        a = a0 + 0.1 * j
        t = t0 + 0.3 * j
        p, n = p_on(cx, cz, a, t, -0.30)
        u, w = tangent(n.cross(Vector((0, 0, 1))), n)
        mac_n += 1
        b = Buf(f"肺泡巨噬细胞 {mac_n:02d}", m_mac)
        b.ball(p, (0.38, 0.34, 0.28), axis=n, seg=16, ring=10)
        for q in range(16):
            ang = tau * q / 16
            rr = 0.20 if q % 2 else 0.27
            c = p + rr * (cos(ang) * u + sin(ang) * w) + n * (0.04 if q % 2 else 0.0)
            b.ball(c, (0.085, 0.08, 0.075), axis=n, seg=10, ring=6)
        for q in range(12):
            ang = tau * q / 12 + 0.4
            base = p + 0.28 * (cos(ang) * u + sin(ang) * w)
            tip = base + 0.15 * (cos(ang) * u + sin(ang) * w) + n * (0.08 + 0.04 * (q % 3))
            b.tube([base, tip], [0.02, 0.009], 6)
        b.build(warp_amt=0.03)

# ---- 07 I 型细胞小凹（腔面 caveolae）
group(main_scene, "07 I 型细胞小凹")
for j, (cx, cz) in enumerate(ALV):
    b = Buf(f"I 型细胞小凹 {j + 1}", m_epi1)
    for _ in range(250):
        a = random.uniform(0.42, 2.72)
        t = random.uniform(0.2, pi - 0.2)
        p, n = p_on(cx, cz, a, t, -0.065)
        b.ball(p, (0.05, 0.05, 0.028), axis=n, seg=8, ring=5)
    b.build()

# ---- 08 毛细血管网（16 袢 + 15 吻合支 + 5 环状吻合 / 肺泡）
group(main_scene, "08 毛细血管网 · 袢与吻合")
NLOOP = 16
CAP_WARP = 0.05


def cap_pt(cx, cz, u, i, j):
    a = 0.62 + 1.83 * u + 0.14 * sin(6 * pi * u + 1.9 * i + 0.6 * j)
    t = 0.42 + i * (pi - 0.84) / (NLOOP - 1) + 0.16 * sin(3.2 * pi * u + 0.9 * j) \
        + 0.05 * sin(7 * pi * u + i * 2.1)
    d = Vector((cos(a), sin(a) * sin(t), sin(a) * cos(t)))
    return Vector((cx, 0.0, cz)) + d * (R + 0.13)


def cap_frame(cx, cz, u, i, j):
    p = cap_pt(cx, cz, u, i, j)
    p2 = cap_pt(cx, cz, min(1.0, u + 0.01), i, j)
    tang = (p2 - p).normalized()
    nrm = (p - Vector((cx, 0, cz))).normalized()
    return p, tang, nrm


for j, (cx, cz) in enumerate(ALV):
    for i in range(NLOOP):
        pts = [cap_pt(cx, cz, k / 229, i, j) for k in range(230)]
        rs = [0.10 + 0.014 * sin(24 * pi * k / 229 + i * 2 + j) for k in range(230)]
        b = Buf(f"毛细血管袢 {j + 1}-{i + 1:02d}", m_cap)
        b.tube(pts, rs, 24)
        b.build(warp_amt=CAP_WARP)
    for i in range(NLOOP - 1):
        ub = 0.30 + 0.45 * ((i * 0.37 + j * 0.23) % 1.0)
        p1 = cap_pt(cx, cz, ub, i, j)
        p2 = cap_pt(cx, cz, ub, i + 1, j)
        mid = (p1 + p2) * 0.5
        md = mid - Vector((cx, 0, cz))
        mid = Vector((cx, 0, cz)) + md.normalized() * (R + 0.145)
        b = Buf(f"吻合支 {j + 1}-{i + 1:02d}", m_cap)
        b.tube([p1, mid, p2], [0.082, 0.092, 0.082], 14)
        b.build(warp_amt=CAP_WARP)
    for r, ar in enumerate([0.85, 1.25, 1.65, 2.05, 2.42]):
        pts = []
        for k in range(200):
            t = 0.12 + (pi - 0.24) * k / 199
            aa = ar + 0.10 * sin(4.5 * t + r * 1.7 + j)
            d = Vector((cos(aa), sin(aa) * sin(t), sin(aa) * cos(t)))
            pts.append(Vector((cx, 0, cz)) + d * (R + 0.13))
        b = Buf(f"环状吻合 {j + 1}-{r + 1}", m_cap)
        b.tube(pts, [0.095] * 200, 28)
        b.build(warp_amt=CAP_WARP)

# ---- 09 毛细血管内皮核（沿袢 4 个 / 条）
group(main_scene, "09 毛细血管内皮核")
endo_n = 0
for j, (cx, cz) in enumerate(ALV):
    for i in range(NLOOP):
        for uk in (0.12, 0.36, 0.62, 0.86):
            p, tang, nrm = cap_frame(cx, cz, uk, i, j)
            c = warp(p + nrm * 0.080, CAP_WARP)
            endo_n += 1
            b = Buf(f"毛细血管内皮核 {endo_n:03d}", m_nuc)
            b.ball(c, (0.07, 0.085, 0.115), axis=tang, seg=12, ring=6)
            b.build()

# ---- 10 周细胞（每条袢 1 个）
group(main_scene, "10 周细胞")
peri_n = 0
for j, (cx, cz) in enumerate(ALV):
    for i in range(NLOOP):
        uk = 0.2 + 0.6 * ((i * 0.37 + j * 0.21) % 1.0)
        p, tang, nrm = cap_frame(cx, cz, uk, i, j)
        c = warp(p + nrm * 0.095, CAP_WARP)
        peri_n += 1
        b = Buf(f"周细胞 {peri_n:02d}", m_peri)
        b.ball(c, (0.085, 0.075, 0.20), axis=tang, seg=12, ring=7)
        b.build(warp_amt=0.02)

# ---- 11 弹力纤维
group(main_scene, "11 弹力纤维")
for j, (cx, cz) in enumerate(ALV):
    for q in range(10):
        b = Buf(f"弹力纤维 {j + 1}-{q + 1:02d}", m_fiber)
        for _ in range(6):
            a0 = random.uniform(0.6, 2.5)
            t0 = random.uniform(0.5, pi - 0.5)
            ph = random.uniform(0, 6)
            pts = []
            for k in range(44):
                dt = -0.45 + 0.9 * k / 43
                a = a0 + 0.08 * sin(4 * dt + ph)
                t = t0 + dt
                d = Vector((cos(a), sin(a) * sin(t), sin(a) * cos(t)))
                pts.append(Vector((cx, 0, cz)) + d * (R + 0.065))
            b.tube(pts, [0.022] * 44, 10)
        b.build()

# ---- 12 胶原纤维
group(main_scene, "12 胶原纤维")
for j, (cx, cz) in enumerate(ALV):
    for q in range(8):
        b = Buf(f"胶原纤维 {j + 1}-{q + 1:02d}", m_coll)
        for _ in range(4):
            a0 = random.uniform(0.6, 2.4)
            t0 = random.uniform(0.4, pi - 0.4)
            ph = random.uniform(0, 6)
            pts = []
            for k in range(44):
                dt = -0.55 + 1.1 * k / 43
                a = a0 + 0.12 * sin(3 * dt + ph)
                t = t0 + dt
                d = Vector((cos(a), sin(a) * sin(t), sin(a) * cos(t)))
                pts.append(Vector((cx, 0, cz)) + d * (R + 0.075))
            b.tube(pts, [0.032] * 44, 10)
        b.build()

# ---- 13 成纤维细胞
group(main_scene, "13 成纤维细胞")
fb_n = 0
for j, (cx, cz) in enumerate(ALV):
    for q in range(6):
        a = 0.70 + q * 0.34 + 0.08 * j
        t = 0.55 + ((q * 0.83 + j * 0.6) % (pi - 1.1))
        p, n = alg_pt(cx, cz, a, t, 0.16)
        p = warp(p, 0.08)
        u, w = tangent(n.cross(Vector((0, 0, 1))), n)
        fb_n += 1
        b = Buf(f"成纤维细胞 {fb_n:02d}", m_coll)
        b.ball(p + n * 0.05, (0.10, 0.16, 0.42), axis=u, seg=14, ring=8)
        b.ball(p + n * 0.10, (0.05, 0.07, 0.16), axis=u, seg=10, ring=6)
        b.build(warp_amt=0.02)

# ---- 14 肺泡管
group(main_scene, "14 肺泡管 · 入口")
duct_prof = [(x, 1.3) for x in [-7.2 + 3.6 * i / 48 for i in range(49)]]
v, f = revolve(duct_prof, 0.03, pi - 0.03, 64)
duct = mesh_obj("肺泡管", v, f, m_duct)
for p in duct.data.vertices:
    p.co = warp(p.co, 0.05)
recalc_normals(duct)
add_modifiers(duct, solid=0.12, bevel=0.03)

buf = Buf("肺泡管上皮核", m_nuc)
for _ in range(18):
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
T1v = Vector((0.7, 0.0, 0.0))
loc1 = Vector((-1.3, -20.0, 8.0))
cam.location = loc1
cam.rotation_euler = (T1v - loc1).to_track_quat("-Z", "Y").to_euler()
for p, power, tint in [((-5, -7, 9), 1700, (1, .85, .73)), ((6, -5, 3), 600, (.65, .85, 1)),
                       ((1, 5, 6), 1600, (1, .69, .55)), ((-2, -6, -5), 320, (.66, .82, 1))]:
    ld = bpy.data.lights.new("柔光", "AREA")
    ld.energy, ld.size, ld.color = power, 7, tint
    lo = bpy.data.objects.new("柔光", ld)
    layer.objects.link(lo)
    lo.location = p
    lo.rotation_euler = (-Vector(p)).to_track_quat("-Z", "Y").to_euler()

main_scene.world = bpy.data.worlds.new("深色世界")
main_scene.world.color = (.008, .006, .009)
main_scene.world.use_nodes = True
main_scene.world.node_tree.nodes.get("Background").inputs[0].default_value = (.008, .006, .009, 1)
main_scene.render.engine = "CYCLES"
main_scene.cycles.samples = 4 if WIDTH < 900 else 20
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


# ---- 15 表面活性物质
group(detail, "15 表面活性物质层")
slab("表面活性物质层", 8.0, 5.0, 0.06, 0.20, m_surf, y=0.0, bev=0.015, dis=0.02)
buf = Buf("表面活性物质小泡", m_surf)
for _ in range(220):
    x = random.uniform(-3.8, 3.8)
    y = random.uniform(-2.44, -2.13)
    r = random.uniform(0.035, 0.075)
    buf.ball(Vector((x, y, 0.235)), (r, r, 0.04), seg=10, ring=6)
buf.build(warp_amt=0.02)

# ---- 16 I 型肺泡细胞
group(detail, "16 I 型肺泡细胞层")
slab("I 型肺泡细胞层", 8.0, 4.6, 0.10, 0.36, m_epi1, y=0.2, bev=0.02, dis=0.03)
buf = Buf("胞质小泡", m_epi1)
for _ in range(300):
    x = random.uniform(-3.8, 3.8)
    y = random.uniform(-2.06, -1.64)
    buf.ball(Vector((x, y, 0.412)), (0.05, 0.05, 0.032), seg=10, ring=6)
buf.build()
for k, (x, y) in enumerate([(-3.2, -1.86), (-2.2, -1.94), (-1.2, -1.80), (-0.2, -1.92), (0.8, -1.84),
                            (1.8, -1.90), (2.6, -1.82), (3.3, -1.92)]):
    b = Buf(f"I 型细胞核 {k + 1}", m_nuc)
    b.ball(Vector((x, y, 0.412)), (0.30, 0.16, 0.07), axis=Vector((0, 0, 1)), seg=14, ring=8)
    b.build()

# ---- 17 融合基膜
group(detail, "17 融合基膜")
slab("融合基膜", 8.0, 4.1, 0.22, 0.72, m_bm, y=0.45, bev=0.03, dis=0.04)
buf = Buf("基膜纤维", m_fibril)
for row in range(520):
    x = random.uniform(-3.7, 3.1)
    y0 = random.uniform(-1.45, -1.05)
    pts = [Vector((x + 0.0225 * k, y0, 0.845 + 0.02 * sin(k * 0.5 + row))) for k in range(33)]
    buf.tube(pts, [random.uniform(0.004, 0.011) for _ in pts], 10)
buf.build()

# ---- 18 毛细血管内皮
group(detail, "18 毛细血管内皮")
slab("毛细血管内皮", 8.0, 3.5, 0.10, 1.06, m_endo, y=0.75, bev=0.02, dis=0.03)
ENDO_NUC = [(-3.1, 0.4), (-2.4, 1.4), (-1.6, 0.7), (-0.7, 1.5), (0.1, 0.9), (0.9, 0.4),
            (1.7, 1.3), (2.4, 0.6), (3.1, 1.6), (-2.9, 1.0), (-0.3, 0.5), (1.3, 1.0)]
for k, (x, y) in enumerate(ENDO_NUC):
    b = Buf(f"内皮细胞核 {k + 1:02d}", m_nuc)
    b.ball(Vector((x, y, 1.11)), (0.36, 0.14, 0.05), seg=12, ring=7)
    b.build()
TJ = [-3.2, -2.4, -1.6, -0.8, 0.0, 0.8, 1.6, 2.4, 3.2]
for k, x0 in enumerate(TJ):
    b = Buf(f"紧密连接 {k + 1}", m_tj)
    pts = [Vector((x0 + 0.20 * sin(y * 1.35 + x0), y, 1.115)) for y in [-0.9 + 3.2 * q / 30 for q in range(31)]]
    b.tube(pts, [0.028] * 31, 6)
    b.build()
for k, x0 in enumerate([-3.3, -2.6, -1.9, -1.2, -0.5, 0.2, 0.9, 1.6, 2.3, 3.0, 3.5]):
    b = Buf(f"内皮细胞边界 {k + 1:02d}", m_endo)
    pts = [Vector((x0 + 0.16 * sin(1.5 * y + x0 * 0.7), y, 1.112)) for y in [-0.9 + 3.1 * q / 39 for q in range(40)]]
    b.tube(pts, [0.020] * 40, 6)
    b.build()
b = Buf("糖萼", m_gly)
for _ in range(200):
    x = random.uniform(-3.6, 3.6)
    y = random.uniform(-0.85, 2.2)
    h = random.uniform(0.06, 0.14)
    b.tube([Vector((x, y, 1.11)), Vector((x + 0.03, y + 0.02, 1.11 + h))], [0.012, 0.006], 5)
b.build()

# ---- 19 红细胞
group(detail, "19 红细胞")
RBC = [(-3.0, 0.3, 1.44), (-2.2, 1.3, 1.42), (-1.4, 0.6, 1.43), (-0.5, 1.4, 1.41),
       (0.4, 0.4, 1.44), (1.2, 1.1, 1.42), (2.0, 0.5, 1.43), (2.7, 1.5, 1.42),
       (0.9, 1.8, 1.42), (2.4, 1.0, 1.43), (-1.0, 1.8, 1.42), (3.2, 0.4, 1.42),
       (-2.8, 1.9, 1.42), (3.4, 1.3, 1.42), (1.6, 2.0, 1.43), (-0.4, 2.2, 1.42)]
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
for p, power, tint in [((-5, -7, 9), 1700, (1, .85, .73)), ((6, -5, 3), 600, (.65, .85, 1)),
                       ((1, 5, 6), 1600, (1, .69, .55)), ((-2, -6, -5), 320, (.66, .82, 1))]:
    ld = bpy.data.lights.new("柔光2", "AREA")
    ld.energy, ld.size, ld.color = power, 7, tint
    lo = bpy.data.objects.new("柔光2", ld)
    layer.objects.link(lo)
    lo.location = p
    lo.rotation_euler = (-Vector(p)).to_track_quat("-Z", "Y").to_euler()

detail.world = bpy.data.worlds.new("深色世界2")
detail.world.color = (.008, .006, .009)
detail.world.use_nodes = True
detail.world.node_tree.nodes.get("Background").inputs[0].default_value = (.008, .006, .009, 1)
detail.render.engine = "CYCLES"
detail.cycles.samples = 4 if WIDTH < 900 else 20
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
cam.rotation_euler = (T1v - loc1b).to_track_quat("-Z", "Y").to_euler()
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
