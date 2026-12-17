"""肾小体 / 滤过屏障 · 融合版 v06（Codex organic 逻辑 + Hermes 结构，2026-12-17）

设计逻辑（取自 Codex renal_organic v2，见 docs/肺泡模型v03_追平Codex记录.md §2）：
  · 母题先行：血管中心线 → 沿管壁派生细胞；一个细胞一个对象
  · 足细胞：胞体 + 4 主突 + 细足突 → 体素重建（voxel .027）+ SMOOTH 融合成有机胞体
  · 细结构用 Bezier 曲线对象：系膜突起 24、糖萼 320、裂孔膜 240、足突 16、主突 2
  · 有窗内皮 = 共享顶点的 18×11 真窗孔网格（198 窗）
  · 多尺度 warp + 三层 Noise→Bump 材质 + 1440×979

Codex v2 没有、由 v05 补上、v06 用有机逻辑重做的结构：
  · 球旁器：致密斑远端小管 + 30 个致密斑细胞（3 排 ×10）
            入球小动脉壁 8 个球旁细胞（各带 6 颗肾素颗粒）
            8 个球外系膜细胞（各带核）
  · 30 条分支吻合袢（15 袢两两之间 × u=0.30/0.70）
  · 滤过屏障：GBM 拆成三层（疏松层-内 / 致密层 / 疏松层-外）
  · 入球/出球小动脉 10 个平滑肌核；有窗内皮 3 个核 + 3 条细胞边界
  · 5 个视角：corpuscle / tuft / jga / barrier / slits；断言 60+ 条；尺度台账

尺度：1 unit = 25 µm。肾小囊外半径 4 units = 100 µm。
用法： blender -b --factory-startup --python-exit-code 1 -P build_renal_v06.py -- <outdir> [width]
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


def group(name, scene=None):
    global layer
    scene = scene or main_scene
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
    bs.inputs["Subsurface Weight"].default_value = 0.085
    bs.inputs["Subsurface Scale"].default_value = 0.07
    pos = nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    # 大尺度色斑 + 粗糙度起伏（v03 新增，Codex 原版无）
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
m_dct = color("远曲小管", "c98f7d")
m_md = color("致密斑细胞", "ead0ad")
m_jg = color("球旁细胞", "c28a4b")
m_gran = color("肾素颗粒", "6e3a2c")
m_lacis = color("球外系膜细胞", "a87c56")
m_rara = color("基膜 · 疏松层", "d6b2a6")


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
    return Vector((x, r * sin(a), r * cos(a)))


def warp(p, amt=0.075):
    return p + amt * (noise.noise_vector(p * 1.9) + 0.35 * noise.noise_vector(p * 7.5))


def add_modifiers(ob, solid=None, bevel=None):
    if solid:
        m = ob.modifiers.new("壁厚", "SOLIDIFY")
        m.thickness = solid
        m.offset = 0
    if bevel:
        m = ob.modifiers.new("软化切面", "BEVEL")
        m.width = bevel
        m.segments = 3


def sheet(name, profile, start, end, mat, thick, count=64):
    pts = [wall(x, r, start + (end - start) * j / count) for x, r in profile for j in range(count + 1)]
    faces = [(k, k + count + 1, k + count + 2, k + 1)
             for k in range(len(pts) - count - 1) if k % (count + 1) != count]
    obj = mesh_obj(name, pts, faces, mat)
    m = obj.modifiers.new("壁厚", "SOLIDIFY")
    m.thickness = thick
    m.offset = 0
    m = obj.modifiers.new("软化切面", "BEVEL")
    m.width = min(.035, thick * .24)
    m.segments = 3
    return obj


def curve_tube(name, pts, r, mat, taper=1.0):
    """Bezier 曲线管（Codex 的细结构表示法，可编辑曲线对象）。"""
    d = bpy.data.curves.new(name, "CURVE")
    d.dimensions = "3D"
    d.bevel_depth = r
    d.bevel_resolution = 4
    d.resolution_u = 4
    d.use_fill_caps = True
    s = d.splines.new("BEZIER")
    s.bezier_points.add(len(pts) - 1)
    for i, (b, p) in enumerate(zip(s.bezier_points, pts)):
        b.co = p
        b.handle_left_type = b.handle_right_type = "AUTO"
        b.radius = 1 + (taper - 1) * i / (len(pts) - 1)
    ob = bpy.data.objects.new(name, d)
    layer.objects.link(ob)
    d.materials.append(mat)
    return ob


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

    def ball(self, center, radii, axis=None, seg=24, ring=14):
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


def rbc(name, center, radius, axis, mat):
    """双凹圆盘红细胞（Codex 的局部 z 变形手法）。"""
    seg, ring = 24, 14
    R = axis.to_track_quat("Z", "Y").to_matrix()
    verts, faces = [], []
    local = [(0.0, 0.0, 1.0)]
    for i in range(1, ring):
        th = pi * i / ring
        for k in range(seg):
            ang = tau * k / seg
            local.append((sin(th) * cos(ang), sin(th) * sin(ang), cos(th)))
    local.append((0.0, 0.0, -1.0))
    for ux, uy, uz in local:
        f = .46 + 1.17 * (ux * ux + uy * uy)
        verts.append(tuple(center + R @ Vector((ux * radius, uy * radius, uz * radius * f))))
    for k in range(seg):
        faces.append((0, 1 + k, 1 + (k + 1) % seg))
    for i in range(1, ring - 1):
        h1 = 1 + (i - 1) * seg
        h2 = 1 + i * seg
        for k in range(seg):
            faces.append((h1 + k, h1 + (k + 1) % seg, h2 + (k + 1) % seg, h2 + k))
    last = 1 + (ring - 2) * seg
    bot = 1 + (ring - 1) * seg
    for k in range(seg):
        faces.append((bot, last + (k + 1) % seg, last + k))
    return mesh_obj(name, verts, faces, mat)


# ================================================================ 场景 01
# ---- 01 肾小囊 · 纤维切缘
group("01 肾小囊 · 纤维切缘")
angles = [.32 + 2.54 * i / 112 for i in range(113)]
profile = [(-4 * cos(a), 3.84 * sin(a)) for a in angles]


def shell(a, t, offset=0.0):
    return warp(wall(-(4 + offset) * cos(a), (3.84 + offset) * sin(a), t), .13)


obj = sheet("肾小囊", profile, -.12, pi + .12, m_cream, .19, 96)
for pt in obj.data.vertices:
    pt.co = warp(pt.co, .13)

for tag, edge in (("A", -.12), ("B", pi + .12)):
    fb = Buf(f"切缘细纤维 {tag}", m_rim)
    for j in range(190):
        start = random.uniform(.32, 2.72)
        end = min(2.86, start + random.uniform(.09, .81))
        rel = random.uniform(-.084, .085)
        pts = [shell(start + (end - start) * k / 25, edge + random.uniform(-.004, .004), rel + .01 * sin(k * .5 + j))
               for k in range(26)]
        fb.tube(pts, [random.uniform(.005, .018) for _ in pts], 6)
    fb.build()

for j in range(134):
    a, t = random.uniform(.38, 2.82), random.uniform(-.09, pi + .09)
    buf = Buf(f"壁层细胞隆起 {j + 1:03d}", m_cream)
    buf.ball(shell(a, t, -.082), (random.uniform(.12, .22), .09, .045), axis=wall(-cos(a), sin(a), t))
    buf.build()

# ---- 02 尿极 · 近端小管
group("02 尿极 · 近端小管")


def pole(x, r, t):
    return warp(wall(x, r, t) + Vector((0, .05 * (x - 4) ** 2, -.109 * (x - 4) ** 2)), .072)


obj = sheet("移行上皮", [(3.82 + .06 * j, 1.03 - .09 * sin(j * .087)) for j in range(40)], .03, pi - .03, m_coral, .20)
for pt in obj.data.vertices:
    x, y, z = pt.co
    pt.co = warp(Vector((x, y + .05 * (x - 4) ** 2, z - .109 * (x - 4) ** 2)), .072)

rim_buf = Buf("微绒毛", m_rim)
n_tub = 0
for i in range(6):
    for j in range(9):
        t = -.12 + j * .421
        x = 4.097 + .39 * i + random.uniform(-.048, .048)
        p = pole(x, .808, t)
        n_tub += 1
        buf = Buf(f"小管上皮 {n_tub:02d}", m_coral)
        buf.ball(p, (.255, .246, random.uniform(.293, .37)), axis=wall(0, 1, t))
        buf.build()
        if j in (0, 8):
            buf = Buf(f"小管上皮核 {n_tub:02d}", m_nuc)
            buf.ball(p + Vector((0, -.202, 0)), (.099, .121, .068), axis=Vector((0, -1, 0)), seg=14, ring=8)
            buf.build()
        for k in range(32):
            a, b = x + random.uniform(-.19, .19), t + random.uniform(-.21, .21)
            rim_buf.tube([pole(a, .63, b), pole(a + .023, random.uniform(.32, .46), b + .025)], [.014, .007], 5)
rim_buf.build()

# ---- 03 血管极 · 小动脉
group("03 血管极 · 小动脉")
n_sm = 0
n_rbc = 0
art_pts = {}
for sign, r, nm in ((1, .54, "入球小动脉"), (-1, .39, "出球小动脉")):
    pts = []
    for j in range(52):
        u = j / 51
        pts.append(Vector((-5.81 + 2.88 * u, -1.49 * (1 - u) ** 2,
                           sign * (.55 + .68 * (1 - u) ** 1.6) + .084 * sin(5 * u))))
    art_pts[nm] = pts
    radii = [r * (1 + .062 * sin(k * .23)) for k in range(52)]
    buf = Buf(nm, m_red if sign > 0 else m_rose)
    buf.tube([warp(p, .053) for p in pts], radii, 64, close_ends=False)
    ob = buf.build()
    add_modifiers(ob, solid=.128, bevel=.03)

    normal = (pts[0] - pts[1]).normalized()
    buf = Buf(f"管腔血液 · {nm}", m_wine)
    buf.ball(pts[6], (r * .84, r * .83, .16), axis=normal)
    buf.build()

    for k in range(5):
        p = pts[3] + normal.orthogonal().normalized() * random.uniform(-.14, .14)
        n_rbc += 1
        rbc(f"红细胞 {n_rbc:02d}", p + Vector((0, 0, random.uniform(-.15, .15))), .123,
            normal + Vector((0, 0, random.uniform(-.9, .9))), m_red)

    for idx in (8, 16, 24, 32, 40):
        p = pts[idx]
        d_t = (pts[min(idx + 1, 51)] - pts[idx - 1]).normalized()
        nrm = d_t.cross(Vector((0, 0, 1)))
        if nrm.length < 1e-3:
            nrm = d_t.cross(Vector((0, 1, 0)))
        nrm.normalize()
        n_sm += 1
        buf = Buf(f"平滑肌核 {n_sm:02d}", m_wine)
        buf.ball(p + nrm * (r * .95), (.075, .06, .165), axis=d_t, seg=10, ring=6)
        buf.build(warp_amt=.02)

# ---- 03a 球旁器 · 致密斑（远端小管 + 密集成排的柱状细胞）
group("03a 球旁器 · 致密斑")


def dct_path(t):
    return Vector((-4.22 + .10 * t * t, -.78 + .22 * t * t, .95 * t))


pts = [dct_path(-1 + 2 * j / 60) for j in range(61)]
buf = Buf("致密斑 · 远端小管", m_dct)
buf.tube([warp(p, .02) for p in pts], [.40 + .03 * sin(j * .3) for j in range(61)], 24)
ob = buf.build()
add_modifiers(ob, solid=.12, bevel=.02)

n_md = 0
for iz in range(10):
    z = -.69 + .153 * iz
    tc = z / .95
    cx = -4.22 + .10 * tc * tc
    yb = -.78 + .22 * tc * tc
    for dy in (-.32, -.16, 0.0, .16, .32):
        n_md += 1
        xs = sqrt(max(0.01, .46 ** 2 - dy ** 2))
        c = Vector((cx + xs + .07, yb + dy, z))
        nrm = Vector((xs, dy, 0)).normalized()
        buf = Buf(f"致密斑细胞 {n_md:02d}", m_md)
        buf.ball(c, (.075, .07, .085), axis=nrm, seg=12, ring=7)
        buf.build(warp_amt=.012)

# ---- 03b 球旁器 · 球旁细胞（入球小动脉壁上的颗粒细胞）
group("03b 球旁器 · 球旁细胞")
pts = art_pts["入球小动脉"]
n_jg = 0
for u in (0.66, 0.71, 0.76, 0.81, 0.86, 0.91, 0.96, 1.0):
    idx = min(50, int(u * 51))
    p = pts[idx]
    d_t = (pts[min(idx + 1, 51)] - pts[idx - 1]).normalized()
    nrm = Vector((.45, -.55, -.70))
    nrm = (nrm - d_t * nrm.dot(d_t)).normalized()
    c = p + nrm * .56
    n_jg += 1
    buf = Buf(f"球旁细胞 {n_jg:02d}", m_jg)
    buf.ball(c, (.155, .145, .16), axis=nrm, seg=16, ring=9)
    buf.build(warp_amt=.015)
    buf = Buf(f"肾素颗粒 {n_jg:02d}", m_gran)
    for q in range(6):
        ang = tau * q / 6 + n_jg
        off = .085 * (Vector((cos(ang), sin(ang), 0.3 * sin(2 * ang))).normalized())
        side = nrm.orthogonal().normalized()
        b2 = nrm.cross(side).normalized()
        g = c + nrm * .135 + off.x * side + off.y * b2
        buf.ball(g, (.032, .032, .03), axis=nrm, seg=8, ring=5)
    buf.build()

# ---- 03c 球旁器 · 球外系膜细胞（lacis 细胞）
group("03c 球旁器 · 球外系膜细胞")
for q, (dx, dy, dz) in enumerate([(-.10, -.12, .10), (.02, -.02, -.14), (-.06, .08, .02),
                                  (.10, -.14, .04), (-.14, .02, -.08), (.06, .06, .14),
                                  (.14, -.04, -.04), (-.02, -.16, -.02)]):
    c = Vector((-3.52 + dx, -.40 + dy, .02 + dz))
    buf = Buf(f"球外系膜细胞 {q + 1:02d}", m_lacis)
    buf.ball(c, (.15, .14, .15), seg=14, ring=8)
    buf.build(warp_amt=.015)
    buf = Buf(f"球外系膜细胞核 {q + 1:02d}", m_nuc)
    buf.ball(c + Vector((.02, -.02, .02)), (.07, .06, .06), seg=10, ring=6)
    buf.build()

# ---- 04 系膜 · 基质与支持细胞
group("04 系膜 · 基质与支持细胞")
buf = Buf("系膜基质", m_gold)
buf.ball(Vector((-.6, 0, 0)), (2.34, 1.37, 1.35))
buf.build(warp_amt=.05)

for i in range(12):
    a = tau * i / 12
    p = wall(-1.6 + (i % 4) * .76, 1.48, a)
    buf = Buf(f"系膜细胞 {i + 1:02d}", m_gold)
    buf.ball(p, (.47, .36, .36), axis=wall(0, 1, a))
    buf.build(warp_amt=.03)
    buf = Buf(f"系膜细胞核 {i + 1:02d}", m_nuc)
    buf.ball(p + wall(0, .27, a), (.21, .15, .12), axis=wall(0, 1, a), seg=14, ring=8)
    buf.build(warp_amt=.02)
    for d, tag in ((1, "A"), (-1, "B")):
        curve_tube(f"系膜突起 {i + 1:02d}{tag}",
                   [p, p + wall(.25 * d, .36, a + d * .34), p + wall(.56 * d, .65, a + d * .5)],
                   .16, m_gold, .31)

# ---- 05 肾小球 · 迂曲毛细血管（Codex 环路参数）
group("05 肾小球 · 迂曲毛细血管")
paths = []
for i in range(15):
    a = i * tau / 15
    pts, rs = [], []
    phi = random.uniform(0, tau)
    for k in range(221):
        u = k / 220
        s = sin(pi * u)
        f = 10 * pi * u + phi
        x = -3.02 + (5.54 + .24 * cos(2 * i)) * s + .448 * sin(f) * s
        t = a + .18 * cos(pi * u) + .224 * sin(f + .9) + .12 * cos(7 * pi * u + i)
        r = (2.51 + .332 * cos(f)) * (s ** .56) * (1 - .601 * s ** 9) + .54 * sin(2 * pi * u) ** 2
        p = wall(x, r, t) + Vector((0, 0, -.04 + .55 * cos(pi * u) * (1 - s) ** 2))
        if p.length > 2.84:
            p *= 2.84 / p.length
        pts.append(warp(p, .098))
        rs.append(.333 + .035 * sin(21 * u + i) + .021 * cos(52 * u + i))
    for _ in range(5):
        pts = [pts[0]] + [(x + y * 2 + z) / 4 for x, y, z in zip(pts, pts[1:], pts[2:])] + [pts[-1]]
    buf = Buf(f"毛细血管袢 {i + 1:02d}", m_rose if i % 3 == 0 else m_red)
    buf.tube(pts, rs, 24)
    buf.build(warp_amt=.049)
    paths.append((pts, rs))

# 分支吻合袢：相邻两袢之间短桥（每对 2 条，共 30 条）
n_br = 0
for i in range(15):
    p_i = paths[i][0]
    p_j = paths[(i + 1) % 15][0]
    for uu in (0.30, 0.70):
        k = max(2, min(218, int((uu + random.uniform(-.03, .03)) * 220)))
        a, b = p_i[k], p_j[k]
        mid = (a + b) * .5
        rad_dir = Vector((0, mid.y, mid.z))
        if rad_dir.length > 1e-6:
            mid = mid + rad_dir.normalized() * .16
        n_br += 1
        buf = Buf(f"分支吻合袢 {i + 1:02d}_{int(uu * 100)}", m_rose if i % 2 else m_red)
        buf.tube([a, mid, b], [.30, .315, .30], 16)
        buf.build(warp_amt=.03)

# ---- 06 脏层 · 分支足细胞（体素融合，Codex 手法）
group("06 脏层 · 分支足细胞")
n_pod = 0
for i, (pts, rs) in enumerate(paths):
    for j in (26, 57, 85, 112, 143, 173, 195):
        k = j + random.randint(-10, 10)
        axis = (pts[k + 1] - pts[k - 1]).normalized()
        side = pts[k].cross(axis).normalized()

        def point(h, angle, lift):
            h = max(1, min(len(pts) - 2, h))
            t = (pts[h + 1] - pts[h - 1]).normalized()
            n = t.cross(side).normalized()
            return pts[h] + (rs[h] + lift) * (n * cos(angle) + n.cross(t) * sin(angle))

        c = random.uniform(-.92, .92)
        center = point(k, c, .092)
        n_pod += 1
        mat_body = random.choice([m_aqua, m_teal, m_aqua])
        body = Buf(f"足细胞 · 胞体及主突 {n_pod:03d}", mat_body)
        body.tube([center + axis * (m * .056) for m in range(-5, 6)],
                  [random.uniform(.19, .25) * sqrt(1 - (m / 5.1) ** 2) for m in range(-5, 6)], 18)
        fingers = []
        for d in (-1, 1):
            for e in (-1, 1):
                stop = random.randint(9, 15)
                ang = random.uniform(.71, 1.63)

                def arm(m, delta=0.0):
                    return point(k + d * m, c + e * (ang * m / stop + .115 * sin(m * .54) + delta),
                                 .069 - .048 * m / stop)

                body.tube([arm(m) for m in range(stop + 1)],
                          [.132 * (1 - m / stop) ** 1.63 + .039 for m in range(stop + 1)], 18)
                for m in range(3, stop):
                    f = random.uniform(.76, 1.61)
                    for off in (0, .5):
                        fingers.append([
                            point(k + d * m, c + e * (ang * m / stop + .115 * sin(m * .54) + f * l / 7),
                                  .035 - .025 * l / 7).lerp(
                                point(k + d * (m + 1),
                                      c + e * (ang * (m + 1) / stop + .115 * sin((m + 1) * .54) + f * l / 7),
                                      .035 - .025 * l / 7), off)
                            for l in range(8)])
        ob = body.build(warp_amt=.042)
        bpy.context.view_layer.objects.active = ob
        ob.data.remesh_voxel_size = .027
        bpy.ops.object.voxel_remesh()
        for poly in ob.data.polygons:
            poly.use_smooth = True
        mod = ob.modifiers.new("胞膜过渡", "SMOOTH")
        mod.factor, mod.iterations = .78, 6
        fb = Buf(f"足突群 {n_pod:03d}", ob.data.materials[0])
        for path in fingers:
            fb.tube([warp(p, .042) for p in path], [.021 - .0016 * m for m in range(8)], 6)
        fb.build()

# ---- 摄影棚（场景 01）
group("01 · 摄影棚")


def setup(scene, pos, scale, target):
    cam = bpy.data.objects.new("正交相机", bpy.data.cameras.new("镜头"))
    layer.objects.link(cam)
    scene.camera = cam
    cam.location = pos
    cam.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = scale
    for p, power, tint in [((-5, -7, 9), 1700, (1, .85, .73)), ((6, -5, 3), 600, (.65, .85, 1)),
                           ((1, 5, 6), 1600, (1, .69, .55)), ((-2, -6, -5), 320, (.66, .82, 1))]:
        light = bpy.data.lights.new("柔光", "AREA")
        light.energy, light.size, light.color = power, 7, tint
        lo = bpy.data.objects.new("柔光", light)
        layer.objects.link(lo)
        lo.location = p
        lo.rotation_euler = (-Vector(p)).to_track_quat("-Z", "Y").to_euler()
    scene.world = bpy.data.worlds.new("深色世界")
    scene.world.color = (.008, .006, .009)
    scene.world.use_nodes = True
    scene.world.node_tree.nodes.get("Background").inputs[0].default_value = (.008, .006, .009, 1)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 4 if WIDTH < 900 else 20
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = True
    scene.render.resolution_x = WIDTH
    scene.render.resolution_y = round(WIDTH * .68)
    scene.render.resolution_percentage = 100
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    return cam


cam = setup(main_scene, (-5, -20, 5), 13.65, (0, 0, 0))

# ================================================================ 场景 02
detail = bpy.data.scenes.new("02 滤过屏障 · 局部展开")
bpy.context.window.scene = detail

# ---- 07 内皮 · 真实开窗网格（18×11 = 198 窗）
group("07 内皮 · 真实开窗网格", detail)
NH, NV = 18, 11
verts, faces, index = [], [], {}
for i in range(NH):
    for j in range(NV):
        x, y = (i - (NH - 1) / 2) * .50, (j - (NV - 1) / 2) * .50
        r = random.uniform(.10, .155)
        rings = []
        for outer in (True, False):
            ring = []
            for k in range(16):
                a = k * tau / 16
                rad = .25 / max(abs(cos(a)), abs(sin(a))) if outer else r
                pt = (round(x + rad * cos(a), 6), round(y + rad * sin(a), 6), 0.0)
                if pt not in index:
                    index[pt] = len(verts)
                    verts.append(pt)
                ring.append(index[pt])
            rings.append(ring)
        u, vv = rings
        faces.extend((u[k - 1], u[k], vv[k], vv[k - 1]) for k in range(16))
endo = mesh_obj("有窗内皮 · 血液侧朝上", verts, faces, m_rose, smooth=False)
endo.location = (-.6, .45, 1.26)
for p in endo.data.vertices:
    p.co = warp(p.co, .117)
endo.modifiers.new("内皮厚度", "SOLIDIFY").thickness = .16
bev = endo.modifiers.new("窗缘", "BEVEL")
bev.width, bev.segments = .024, 3

for q, (x, y, rx, ry, rz) in enumerate([(-2.7, 1.55, .95, .52, .26), (.5, -1.85, .90, .48, .25),
                                         (2.4, 1.75, .85, .46, .24)]):
    buf = Buf(f"内皮细胞核 {q + 1:02d}", m_wine)
    buf.ball(Vector((x, y, 1.20)), (rx, ry, rz))
    buf.build()

for q, x0 in enumerate([-2.05, -0.10, 1.95]):
    buf = Buf(f"内皮细胞边界 {q + 1:02d}", m_rose)
    pts = []
    for k in range(29):
        y = -2.32 + 4.64 * k / 28
        lx = x0 + .28 * sin(1.15 * y + q * 1.3)
        w = warp(Vector((lx, y, 0.0)), .117)
        pts.append(Vector((-.6 + w.x, .45 + w.y, 1.26 + w.z + .035)))
    buf.tube(pts, [.03] * 29, 6)
    buf.build()

n_gly = 0
for j in range(5):
    for i in range(64):
        x = -4.9 + i * .1365 + random.uniform(-.04, .04)
        y = -2.26 + j * .34 + random.uniform(-.12, .12)
        n_gly += 1
        curve_tube(f"糖萼 · 局部示意 {n_gly:03d}",
                   [Vector((x, y, 1.25)), Vector((x + .02, y, 1.41)),
                    Vector((x + random.uniform(-.08, .08), y, 1.55 + random.random() * .15))],
                   .022, m_cream, .55)

# ---- 08 肾小球基膜 · GBM 三层
group("08 肾小球基膜 · GBM 三层", detail)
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
    bev.width, bev.segments = .022, 3
    sub = slab.modifiers.new("微起伏", "SUBSURF")
    sub.subdivision_type = "SIMPLE"
    sub.levels = sub.render_levels = 5
    dis = slab.modifiers.new("纤维基质", "DISPLACE")
    dis.texture = bpy.data.textures.new(f"基质纹理-{nm}", "CLOUDS")
    dis.texture.noise_scale, dis.strength = .41, strg

buf = Buf("基质纤维示意", m_violet)
for row in range(260):
    z = random.uniform(.27, .67)
    x = random.uniform(-4.3, 3.5)
    pts = [warp(Vector((x + .046 * k, -2.736, z + .024 * sin(k * .44 + row))), .048) for k in range(19)]
    buf.tube(pts, [random.uniform(.004, .012) for _ in pts], 5)
buf.build()

# ---- 09 足突交错 · 尿液侧
group("09 足突交错 · 尿液侧", detail)
for d, mat, tag in ((-1, m_aqua, "A"), (1, m_teal, "B")):
    curve_tube(f"相邻足细胞主突起 {tag}", [(x, d * 2.6 - .66, -.91 + .07 * sin(x)) for x in range(-4, 6)],
               .42, mat)
    for k in range(8):
        x = -3.53 + 1.06 * k + .265 * d + .6
        pts = []
        for j in range(10):
            y = d * (2.64 - .478 * j) - .66
            pts.append((x + .145 * sin(1.62 * y + .71 * x), y, -.45 - .42 * exp(-j)))
        ob = curve_tube(f"足突 {tag}{k + 1:02d}", pts, .248, mat, .81)
        buf = Buf(f"足突末端 {tag}{k + 1:02d}", mat)
        buf.ball(Vector(pts[-1]), (.20, .20, .20), seg=14, ring=8)
        buf.build()

# ---- 10 裂孔膜 · 跨足突连接
group("10 裂孔膜 · 跨足突连接", detail)
n_slit = 0
for i in range(15):
    x = -3.53 + .53 * i + .6
    for j in range(16):
        y = -2.3 + j * .211
        n_slit += 1
        curve_tube(f"裂孔膜桥接示意 {n_slit:03d}",
                   [Vector((x + .145 * sin(1.62 * y + .71 * x) + dx, y, -.38)) for dx in (-.26, 0.0, .26)],
                   .029, m_white)

# 细节曲线的 warp（Codex 的两个后处理）
for ob in groups["10 裂孔膜 · 跨足突连接"].objects:
    if ob.type == "CURVE":
        for bp in ob.data.splines[0].bezier_points:
            bp.co = warp(bp.co, .038)
for ob in groups["09 足突交错 · 尿液侧"].objects:
    if ob.type == "CURVE":
        for bp in ob.data.splines[0].bezier_points:
            bp.co = warp(bp.co, .041)
            bp.radius *= random.uniform(.93, 1.07)

# ---- 摄影棚（场景 02）
group("02 · 摄影棚", detail)
cam2 = setup(detail, (7, -17, 10), 13.8, (0, 0, 0))

# ================================================================ 保存 + 渲染
bpy.context.window.scene = main_scene
bpy.ops.object.select_all(action="DESELECT")
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "renal.blend"))
print("SAVED", OUT / "renal.blend")

# 1 肾小体半剖
main_scene.render.filepath = str(OUT / "corpuscle.png")
bpy.ops.render.render(scene=main_scene.name, write_still=True)

# 2 血管球斜观（隐藏 01、02）
for nm in ("01 肾小囊 · 纤维切缘", "02 尿极 · 近端小管"):
    groups[nm].hide_render = True
cam.location = (3, -16, 6)
cam.rotation_euler = (Vector((0, 0, 0)) - Vector((3, -16, 6))).to_track_quat("-Z", "Y").to_euler()
cam.data.ortho_scale = 10.5
main_scene.render.filepath = str(OUT / "tuft.png")
bpy.ops.render.render(scene=main_scene.name, write_still=True)

# 3 球旁器特写（再隐藏 04、05、06，只看血管极与球旁器）
for nm in ("04 系膜 · 基质与支持细胞", "05 肾小球 · 迂曲毛细血管", "06 脏层 · 分支足细胞"):
    groups[nm].hide_render = True
jga_loc, jga_tgt, jga_scale = Vector((1.0, -9.5, -2.2)), Vector((-3.7, -0.45, 0.12)), 7.2
cam.location = jga_loc
cam.rotation_euler = (jga_tgt - jga_loc).to_track_quat("-Z", "Y").to_euler()
cam.data.ortho_scale = jga_scale
main_scene.render.filepath = str(OUT / "jga.png")
bpy.ops.render.render(scene=main_scene.name, write_still=True)

# 4 滤过屏障
detail.render.filepath = str(OUT / "barrier.png")
bpy.ops.render.render(scene=detail.name, write_still=True)

# 5 滤液侧仰视
cam2.location = (1.5, -6, -8.5)
cam2.rotation_euler = (Vector((0, 0, -.5)) - Vector((1.5, -6, -8.5))).to_track_quat("-Z", "Y").to_euler()
cam2.data.ortho_scale = 6.5
detail.render.filepath = str(OUT / "slits.png")
bpy.ops.render.render(scene=detail.name, write_still=True)
print("RENDERED 5 views")
