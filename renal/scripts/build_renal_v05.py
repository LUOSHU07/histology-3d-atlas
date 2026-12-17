"""肾小体 / 滤过屏障 教学模型 v05（Hermes）2026-12-17

v05 在 v04 基础上新增（Codex v2 未覆盖的内容）：
  · 球旁器：致密斑（远端小管片段 + 密集成排的柱状细胞）、
            球旁细胞（入球小动脉壁上的颗粒细胞）、球外系膜细胞
  · 滤过屏障场景：GBM 拆成三层（疏松层-内 / 致密层 / 疏松层-外）

尺度：1 unit = 25 µm。肾小囊外半径 4 units = 100 µm（直径 200 µm），
毛细血管直径约 0.6 units ≈ 15 µm（教学略夸张）。

场景：
  01 肾小体 · Renal corpuscle（集合 01–06 + 摄影棚）
  02 滤过屏障 · 局部展开（集合 07–10 + 摄影棚）

用法： blender -b --factory-startup -P build_renal_v03.py -- <outdir> [width]
"""
import random
import sys
from math import cos, exp, pi, sin, sqrt, tau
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
main_scene.name = "01 肾小体 · Renal corpuscle"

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


m_red = color("血管袢", "aa4240")
m_rose = color("内皮", "c96557")
m_wine = color("管腔", "651c28")
m_rim = color("切缘", "e1aa87")
m_cream = color("壁层", "c59582")
m_nuc = color("核", "713f49")
m_aqua = color("足细胞", "ecc399")
m_teal = color("足突", "db9d74")
m_gold = color("系膜", "995043")
m_coral = color("近端小管", "b67b68")
m_violet = color("基膜", "b48278")
m_white = color("裂孔膜", "f1d1a6")
m_rara = color("基膜 · 疏松层", "d9ab9d")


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


def wall(x, r, a):
    """绕 X 轴的柱面坐标：(x, r sin a, r cos a)。"""
    return Vector((x, r * sin(a), r * cos(a)))


def warp(p, amt=0.075):
    return p + amt * (noise.noise_vector(p * 1.9) + 0.35 * noise.noise_vector(p * 7.5))


def recalc_normals(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


class Buf:
    """累积顶点/面，最后一次性建 mesh。"""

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
        # top fan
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


def add_modifiers(ob, solid=None, bevel=None):
    if solid:
        m = ob.modifiers.new("壁厚", "SOLIDIFY")
        m.thickness = solid
        m.offset = 0
    if bevel:
        m = ob.modifiers.new("软化切缘", "BEVEL")
        m.width = bevel
        m.segments = 3


# ================================================================ 场景 01
# ---- 01 肾小囊
group(main_scene, "01 肾小囊 · 壁层与切缘")

angles = [0.32 + 2.54 * i / 112 for i in range(113)]
profile = [(-4.0 * cos(a), 3.84 * sin(a)) for a in angles]


def revolve(profile, a0, a1, count):
    verts, faces = [], []
    for x, r in profile:
        for j in range(count + 1):
            t = a0 + (a1 - a0) * j / count
            verts.append((x, r * sin(t), r * cos(t)))
    for k in range(len(profile) - 1):
        for j in range(count):
            i0 = k * (count + 1) + j
            i1 = (k + 1) * (count + 1) + j
            faces.append((i0, i1, i1 + 1, i0 + 1))
    return verts, faces


v, f = revolve(profile, -0.12, pi + 0.12, 96)
capsule = mesh_obj("肾小囊 · 半剖", v, f, m_cream)
for p in capsule.data.vertices:
    p.co = warp(p.co, 0.13)
recalc_normals(capsule)
add_modifiers(capsule, solid=0.16, bevel=0.038)

# 切缘
for t in (-0.12, pi + 0.12):
    buf = Buf("切缘", m_rim)
    pts = [wall(x, r, t) + Vector((0, 0, 0)) for x, r in profile]
    pts = [warp(p, 0.13) for p in pts]
    buf.tube(pts, [0.075] * len(pts), 8)
    buf.build()

# 壁层上皮核
buf = Buf("壁层上皮核", m_violet)
for _ in range(90):
    a = random.uniform(0.45, 2.7)
    t = random.uniform(0.2, pi - 0.2)
    p = Vector((-4 * cos(a), 0.985 * 3.84 * sin(a) * sin(t), 0.985 * 3.84 * sin(a) * cos(t)))
    n = Vector((p.x / 16, p.y / 3.84 ** 2, p.z / 3.84 ** 2)).normalized()
    buf.ball(p - n * 0.02, (0.17, 0.10, 0.045), axis=n, seg=12, ring=7)
buf.build(warp_amt=0.02)

# 切缘纤维毛边（每条切缘 150 根细丝）
for edge_i, edge in enumerate((-0.12, pi + 0.12)):
    buf = Buf(f"切缘纤维 {edge_i + 1}", m_rim)
    for j in range(150):
        start = random.uniform(0.32, 2.72)
        end = min(2.86, start + random.uniform(0.09, 0.81))
        rel = random.uniform(-0.084, 0.085)
        pts = []
        for k in range(26):
            a = start + (end - start) * k / 25
            p = wall(-4.0 * cos(a), 3.84 * sin(a), edge + random.uniform(-0.004, 0.004))
            n = Vector((p.x / 16.0, p.y / 3.84 ** 2, p.z / 3.84 ** 2)).normalized()
            pts.append(warp(p + n * (rel + 0.01 * sin(k * 0.5 + j)), 0.13))
        buf.tube(pts, [random.uniform(0.005, 0.018) for _ in pts], 6)
    buf.build()

# ---- 02 尿极 · 近端小管
group(main_scene, "02 尿极 · 近端小管")
tub_profile = [(3.82 + 0.06 * j, 1.03 - 0.09 * sin(j * 0.087)) for j in range(38)]
v, f = revolve(tub_profile, 0.03, pi - 0.03, 40)
tub = mesh_obj("近端小管 · 移行上皮", v, f, m_coral)
for p in tub.data.vertices:
    p.co = warp(p.co, 0.07)
recalc_normals(tub)
add_modifiers(tub, solid=0.20, bevel=0.04)

# 小管上皮隆起 + 核
buf = Buf("小管上皮", m_cream)
bufn = Buf("小管上皮核", m_nuc)
bufv = Buf("微绒毛", m_rim)
for i in range(5):
    for j in range(7):
        t = -0.10 + j * 0.50
        x = 4.10 + 0.40 * i + random.uniform(-0.05, 0.05)
        p = wall(x, 0.82, t)
        axis = wall(0, 1, t)
        buf.ball(p, (0.26, 0.25, 0.30), axis=axis, seg=12, ring=8)
        bufn.ball(p + Vector((0, -0.21 * sin(t), -0.21 * cos(t))), (0.10, 0.12, 0.07),
                  axis=Vector((0, -sin(t), -cos(t))), seg=10, ring=6)
        for _ in range(10):
            a0 = x + random.uniform(-0.18, 0.18)
            b0 = t + random.uniform(-0.20, 0.20)
            bufv.tube([wall(a0, 0.62, b0), wall(a0 + 0.02, random.uniform(0.34, 0.46), b0 + 0.02)],
                      [0.014, 0.007], 5)
buf.build(warp_amt=0.03)
bufn.build(warp_amt=0.02)
bufv.build(warp_amt=0.02)

# ---- 03 血管极 · 小动脉
group(main_scene, "03 血管极 · 小动脉")
for sign, r, nm in [(1, 0.54, "入球小动脉"), (-1, 0.39, "出球小动脉")]:
    pts = []
    for j in range(52):
        u = j / 51
        pts.append(Vector((-5.81 + 2.88 * u, -1.49 * (1 - u) ** 2,
                           sign * (0.55 + 0.68 * (1 - u) ** 1.6) + 0.084 * sin(5 * u))))
    radii = [r * (1 + 0.062 * sin(k * 0.23)) for k in range(52)]
    buf = Buf(nm, m_red if sign > 0 else m_rose)
    buf.tube([warp(p, 0.053) for p in pts], radii, 16, close_ends=False)
    ob = buf.build()
    add_modifiers(ob, solid=0.13, bevel=0.03)

    # 平滑肌核 + 红细胞
    buf_m = Buf(f"{nm} · 平滑肌核", m_wine)
    buf_r = Buf(f"{nm} · 红细胞", m_red)
    for idx in (8, 16, 24, 32, 40):
        p = pts[idx]
        d_t = (pts[min(idx + 1, 51)] - pts[idx - 1]).normalized()
        nrm = d_t.cross(Vector((0, 0, 1)))
        if nrm.length < 1e-3:
            nrm = d_t.cross(Vector((0, 1, 0)))
        nrm.normalize()
        buf_m.ball(p + nrm * (r * 0.95), (0.075, 0.06, 0.165), axis=d_t, seg=10, ring=6)
    for idx in (5, 9, 13, 17):
        p = pts[idx]
        d_t = (pts[idx + 1] - pts[idx - 1]).normalized()
        nrm = d_t.cross(Vector((0, 0, 1)))
        if nrm.length < 1e-3:
            nrm = d_t.cross(Vector((0, 1, 0)))
        nrm.normalize()
        c = p + nrm * random.uniform(-r * 0.45, r * 0.45) + Vector((0, 0, random.uniform(-0.12, 0.12)))
        buf_r.ball(c, (0.12, 0.12, 0.055), axis=d_t, seg=12, ring=8)
    buf_m.build()
    buf_r.build()

# ---- 03b 球旁器（致密斑 / 球旁细胞 / 球外系膜）—— Codex v2 未覆盖
group(main_scene, "03b 球旁器 · 致密斑与球旁细胞")

# 远端小管（致密斑所在片段）：横跨血管极前方
buf = Buf("致密斑 · 远端小管", m_coral)
path = []
for j in range(41):
    t = -1 + 2 * j / 40
    path.append(Vector((-4.22 + 0.10 * t * t, -0.78 + 0.22 * t * t, 0.95 * t)))
radii = [0.40 + 0.03 * sin(j * 0.3) for j in range(41)]
buf.tube(path, radii, 14)
buf.build(warp_amt=0.02)

# 致密斑：贴向肾小球一侧（+x）的密集成排柱状细胞
buf = Buf("致密斑细胞", m_cream)
for j in range(9):
    z = -0.64 + 0.16 * j
    for row in (-1, 1):
        c = Vector((-3.82, -0.78 + 0.16 * row, z))
        buf.ball(c, (0.085, 0.082, 0.17), axis=Vector((1, 0, 0)), seg=10, ring=6)
buf.build(warp_amt=0.015)

# 球旁细胞：入球小动脉壁上面的颗粒细胞
pts_a = []
for j in range(52):
    u = j / 51
    pts_a.append(Vector((-5.81 + 2.88 * u, -1.49 * (1 - u) ** 2,
                         0.55 + 0.68 * (1 - u) ** 1.6 + 0.084 * sin(5 * u))))
buf = Buf("球旁细胞", m_gold)
for idx in (33, 37, 41, 45, 49):
    p = pts_a[idx]
    d_t = (pts_a[min(idx + 1, 51)] - pts_a[idx - 1]).normalized()
    nrm = Vector((-0.25, -0.35, -1.0))
    nrm = (nrm - d_t * nrm.dot(d_t)).normalized()
    buf.ball(p + nrm * 0.56, (0.155, 0.145, 0.16), axis=nrm, seg=12, ring=7)
buf.build(warp_amt=0.015)

# 球外系膜细胞（lacis 细胞）
buf = Buf("球外系膜细胞", m_gold)
for x, y, z in [(-3.95, -0.60, 0.05), (-3.80, -0.52, -0.08),
                (-3.92, -0.42, 0.12), (-3.78, -0.66, 0.16)]:
    buf.ball(Vector((x, y, z)), (0.15, 0.14, 0.15), seg=10, ring=6)
buf.build(warp_amt=0.015)

# ---- 04 系膜
group(main_scene, "04 系膜 · 基质与支持细胞")
buf = Buf("系膜基质", m_gold)
buf.ball(Vector((-0.6, 0, 0)), (2.34, 1.37, 1.35), seg=20, ring=12)
buf.build(warp_amt=0.05)

bufc = Buf("系膜细胞", m_gold)
bufn = Buf("系膜细胞核", m_nuc)
for i in range(12):
    a = tau * i / 12
    p = wall(-1.6 + (i % 4) * 0.76, 1.48, a)
    bufc.ball(p, (0.47, 0.36, 0.36), axis=wall(0, 1, a), seg=12, ring=8)
    bufn.ball(p + wall(0, 0.27, a), (0.21, 0.15, 0.12), axis=wall(0, 1, a), seg=10, ring=6)
    bufc.tube([p, p + wall(0.25 * 1, 0.36, a + 0.34), p + wall(0.56, 0.65, a + 0.5)],
              [0.16, 0.14, 0.06], 8)
    bufc.tube([p, p + wall(-0.25, 0.36, a - 0.34), p + wall(-0.56, 0.65, a - 0.5)],
              [0.16, 0.14, 0.06], 8)
bufc.build(warp_amt=0.03)
bufn.build(warp_amt=0.02)

# ---- 05 肾小球 · 迂曲毛细血管
group(main_scene, "05 肾小球 · 迂曲毛细血管")
NLOOP = 15
UK = 110


def raw(u, i):
    a = i * tau / NLOOP
    s = sin(pi * u)
    phase = 10 * pi * u + 2.4 * i
    x = -3.05 + (5.5 + 0.30 * cos(2.0 * i)) * s + 0.42 * sin(phase) * s ** 0.8
    ang = a + 0.22 * cos(pi * u) + 0.22 * sin(phase + 0.8) + 0.10 * sin(7 * pi * u + i)
    rad = (2.45 + 0.36 * cos(phase)) * (s ** 0.56) * (1 - 0.56 * s ** 9) + 0.55 * sin(2 * pi * u) ** 2
    p = wall(x, rad, ang) + Vector((0, 0, 0.53 * cos(pi * u) * (1 - s) ** 2))
    if p.length > 2.84:
        p *= 2.84 / p.length
    return p


def loop_pt(u, i):
    h = min(0.018, u / 2, (1 - u) / 2)
    return sum((raw(u + h * k, i) * w for k, w in zip(range(-2, 3), (1, 4, 6, 4, 1))), Vector()) / 16


loop_data = []
for i in range(NLOOP):
    pts = [loop_pt(k / (UK - 1), i) for k in range(UK)]
    rs = [0.30 + 0.035 * sin(21 * (k / (UK - 1)) + i) + 0.02 * cos(52 * (k / (UK - 1)) + i)
          for k in range(UK)]
    pts = [warp(p, 0.05) for p in pts]
    loop_data.append((pts, rs))
    buf = Buf(f"毛细血管袢 {i + 1:02d}", m_rose if i % 3 == 0 else m_red)
    buf.tube(pts, rs, 16)
    buf.build()

# 分支吻合袢：相邻两袢之间短桥（每对 2 条，共 30 条）
for i in range(NLOOP):
    p_i = loop_data[i][0]
    p_j = loop_data[(i + 1) % NLOOP][0]
    for uu in (0.30, 0.70):
        k = int((uu + random.uniform(-0.03, 0.03)) * (UK - 1))
        k = max(2, min(UK - 3, k))
        a, b = p_i[k], p_j[k]
        mid = (a + b) * 0.5
        rad_dir = Vector((0, mid.y, mid.z))
        if rad_dir.length > 1e-6:
            mid = mid + rad_dir.normalized() * 0.16
        buf = Buf(f"分支吻合袢 {i + 1:02d}_{int(uu * 100)}", m_rose if i % 2 else m_red)
        buf.tube([a, mid, b], [0.20, 0.215, 0.20], 12)
        buf.build()

# ---- 06 脏层 · 足细胞
group(main_scene, "06 脏层 · 足细胞与突起")
n_pod = 0
for i, (pts, rs) in enumerate(loop_data):
    for u0 in [0.12, 0.24, 0.36, 0.48, 0.60, 0.72, 0.84]:
        k = int((u0 + random.uniform(-0.015, 0.015)) * (UK - 1))
        k = max(4, min(UK - 5, k))
        p = pts[k]
        t_hat = (pts[k + 1] - pts[k - 1]).normalized()
        n_hat = Vector((0, p.y, p.z))
        if n_hat.length < 1e-6:
            continue
        n_hat = (n_hat - t_hat * n_hat.dot(t_hat)).normalized()
        b_hat = t_hat.cross(n_hat).normalized()

        def surf(kk, theta, lift):
            kk = max(0, min(UK - 1, kk))
            return pts[kk] + (rs[kk] + lift) * (n_hat * cos(theta) + b_hat * sin(theta))

        body_c = surf(k, 0.0, 0.13)
        buf = Buf(f"足细胞 {n_pod + 1:03d}", m_aqua if n_pod % 4 else m_teal)
        buf.ball(body_c, (0.40, 0.32, 0.22), axis=n_hat, seg=14, ring=9)
        buf.ball(body_c + n_hat * 0.16, (0.17, 0.13, 0.085), axis=n_hat, seg=10, ring=6)

        feet = Buf(f"足突 {n_pod + 1:03d}", m_teal if n_pod % 4 else m_aqua)
        for d in (-1, 1):
            for e in (-1, 1):
                arm = []
                ar = []
                for m in range(7):
                    kk = k + d * m * 2
                    th = e * (0.12 + 0.62 * m / 6)
                    lift = 0.10 - 0.05 * m / 6
                    arm.append(surf(kk, th, lift))
                    ar.append(0.11 * (1 - m / 6) ** 1.5 + 0.035)
                buf.tube(arm, ar, 8)
                # 足突：从主突向外环绕的小齿
                for m in range(2, 7):
                    kk0 = k + d * m * 2
                    th0 = e * (0.12 + 0.62 * m / 6)
                    pts2 = [surf(kk0, th0, 0.095),
                            surf(kk0 + d * 2, th0 + e * 0.28, 0.078),
                            surf(kk0 + d * 4, th0 + e * 0.55, 0.062)]
                    feet.tube(pts2, [0.032, 0.026, 0.018], 6)
        buf.build(warp_amt=0.02)
        feet.build(warp_amt=0.02)
        n_pod += 1

# ---- 摄影棚（场景 01）
group(main_scene, "01 · 摄影棚")
cam = bpy.data.objects.new("正交相机", bpy.data.cameras.new("镜头"))
layer.objects.link(cam)
main_scene.camera = cam
cam.data.type = "ORTHO"
cam.data.ortho_scale = 13.65
cam.location = (-5, -20, 5)
cam.rotation_euler = (Vector((0, 0, 0)) - Vector((-5, -20, 5))).to_track_quat("-Z", "Y").to_euler()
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
detail = bpy.data.scenes.new("02 滤过屏障 · 局部展开")

# ---- 07 内皮 · 有窗网格
group(detail, "07 内皮 · 有窗网格")
verts, faces, index = [], [], {}
for i in range(14):
    for j in range(9):
        x, y = (i - 6.5) * 0.55, (j - 4.0) * 0.55
        r = random.uniform(0.112, 0.172)
        rings = []
        for outer in (True, False):
            ring = []
            for k in range(16):
                a = k * tau / 16
                rad = 0.275 / max(abs(cos(a)), abs(sin(a))) if outer else r
                pt = (round(x + rad * cos(a), 6), round(y + rad * sin(a), 6), 0.0)
                if pt not in index:
                    index[pt] = len(verts)
                    verts.append(pt)
                ring.append(index[pt])
            rings.append(ring)
        u, vv = rings
        faces.extend((u[k - 1], u[k], vv[k], vv[k - 1]) for k in range(16))
endo = mesh_obj("有窗内皮", verts, faces, m_rose, smooth=False)
endo.location = (-0.6, 0.45, 1.26)
for p in endo.data.vertices:
    p.co = warp(p.co, 0.117)
endo.modifiers.new("内皮厚度", "SOLIDIFY").thickness = 0.16
bev = endo.modifiers.new("窗缘", "BEVEL")
bev.width, bev.segments = 0.024, 3

buf = Buf("内皮细胞核", m_wine)
buf.ball(Vector((-3, 1.5, 1.22)), (1.13, 0.62, 0.27), seg=18, ring=10)
buf.build()

buf = Buf("糖萼", m_cream)
for j in range(4):
    for i in range(40):
        x = -4.95 + i * 0.141 + random.uniform(-0.05, 0.05)
        y = -2.26 + j * 0.34 + random.uniform(-0.12, 0.12)
        buf.tube([Vector((x, y, 1.25)), Vector((x + 0.02, y, 1.41)),
                  Vector((x + random.uniform(-0.08, 0.08), y, 1.55 + random.random() * 0.15))],
                 [0.022, 0.016, 0.008], 5)
buf.build()

# ---- 08 基膜 GBM（三层：疏松层-内 / 致密层 / 疏松层-外）
group(detail, "08 肾小球基膜 · GBM 三层")
for nm, zc, th, mat, strg in [
        ("基膜 · 疏松层 (内)", 0.695, 0.115, m_rara, 0.05),
        ("基膜 · 致密层", 0.48, 0.295, m_violet, 0.10),
        ("基膜 · 疏松层 (外)", 0.265, 0.115, m_rara, 0.05)]:
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, zc))
    slab = bpy.context.object
    slab.name = nm
    slab.dimensions = (8.8, 5.5, th)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for c in list(slab.users_collection):
        c.objects.unlink(slab)
    layer.objects.link(slab)
    slab.data.materials.append(mat)
    bev = slab.modifiers.new("边缘", "BEVEL")
    bev.width, bev.segments = 0.022, 3
    sub = slab.modifiers.new("微起伏", "SUBSURF")
    sub.subdivision_type = "SIMPLE"
    sub.levels = sub.render_levels = 2
    dis = slab.modifiers.new("纤维基质", "DISPLACE")
    dis.texture = bpy.data.textures.new(f"基质纹理-{nm}", "CLOUDS")
    dis.texture.noise_scale, dis.strength = 0.41, strg

buf = Buf("基质纤维", m_violet)
for row in range(70):
    z = random.uniform(0.27, 0.67)
    x = random.uniform(-4.3, 3.5)
    pts = [Vector((x + 0.046 * k, -2.736, z + 0.024 * sin(k * 0.44 + row))) for k in range(19)]
    pts = [warp(p, 0.048) for p in pts]
    buf.tube(pts, [random.uniform(0.004, 0.012) for _ in pts], 5)
buf.build()

# ---- 09 足突交错
group(detail, "09 足突交错 · 尿液侧")
buf = Buf("交错足突", m_aqua)
buf2 = Buf("交错足突 B", m_teal)
for d, this in ((-1, buf), (1, buf2)):
    for k in range(8):
        x = -3.53 + 1.06 * k + 0.265 * d
        pts = []
        for j in range(10):
            y = d * (2.64 - 0.478 * j) - 0.66
            pts.append(Vector((x + 0.145 * sin(1.62 * y + 0.71 * x), y, -0.45 - 0.42 * exp(-j))))
        this.tube(pts, [0.248 * (0.81 ** 0 + 0.0) for _ in pts], 10)
buf.build()
buf2.build()

# ---- 10 裂孔膜
group(detail, "10 裂孔膜 · 跨足突连接")
buf = Buf("裂孔膜", m_white)
for i in range(15):
    x = -3.53 + 0.53 * i + 0.6
    for j in range(15):
        y = -2.3 + j * 0.211
        pts = [Vector((x + 0.145 * sin(1.62 * y + 0.71 * x) + dx, y, -0.38)) for dx in (-0.26, 0.0, 0.26)]
        buf.tube(pts, [0.029] * 3, 5)
buf.build()

# ---- 摄影棚（场景 02）
group(detail, "02 · 摄影棚")
cam2 = bpy.data.objects.new("正交相机2", bpy.data.cameras.new("镜头2"))
layer.objects.link(cam2)
detail.camera = cam2
cam2.data.type = "ORTHO"
cam2.data.ortho_scale = 13.8
cam2.location = (7, -17, 10)
cam2.rotation_euler = (Vector((0, 0, 0)) - Vector((7, -17, 10))).to_track_quat("-Z", "Y").to_euler()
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
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "renal.blend"))
print("SAVED", OUT / "renal.blend")

for sc, nm in [(main_scene, "corpuscle"), (detail, "barrier")]:
    sc.render.filepath = str(OUT / (nm + ".png"))
    bpy.ops.render.render(scene=sc.name, write_still=True)

# 隐藏囊壁和小管 → 看血管球
for cn in ("01 肾小囊 · 壁层与切缘", "02 尿极 · 近端小管"):
    groups[cn].hide_render = True
cam.location = (3, -16, 6)
cam.rotation_euler = (-cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.ortho_scale = 10.5
main_scene.render.filepath = str(OUT / "tuft.png")
bpy.ops.render.render(scene=main_scene.name, write_still=True)
for cn in ("01 肾小囊 · 壁层与切缘", "02 尿极 · 近端小管"):
    groups[cn].hide_render = False

# 滤液侧仰视（肾小囊侧向上看足突和裂孔膜）
cam2.location = (1.5, -6.0, -8.5)
cam2.rotation_euler = (Vector((0, 0, -0.5)) - cam2.location).to_track_quat("-Z", "Y").to_euler()
cam2.data.ortho_scale = 6.5
detail.render.filepath = str(OUT / "slits.png")
bpy.ops.render.render(scene=detail.name, write_still=True)
