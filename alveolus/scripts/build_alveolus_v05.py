"""肺泡 / 血-气屏障 教学模型 v05（追平版：Codex 连续肺泡隔架构 + Hermes 全部结构，2026-12-18）

架构（来自 Codex microatlas 的见解，本脚本重新实现）：
  · 7 个肺泡按六角密排共享**一张连续肺泡隔**（顶点逐格合并），从开口侧看进去是蜂窝状囊腔；
  · 毛细血管丛长在隔内：每个肺泡 5 条隔内血管环 + 42 条吻合支，逐根 Bezier 曲线；
  · 场景 02 是**纵切的毛细血管**：内皮带细胞边界/紧密连接/糖萼、融合基膜带 520 根纤维、
        Ⅰ 型细胞带小凹与核、表面活性物质带小泡，管腔内 6 个双凹红细胞；表面立一颗 Ⅱ 型细胞（380 根微绒毛曲线）；
  · 场景 03 为分层的波浪片层 + 剖面 Ⅱ 型细胞。

Hermes 保留 / 追加的结构（v04 全部保留）：
  · 真肺泡孔 12 个（在共享隔上删面开孔 → 真正连通两个相邻肺泡，孔缘环）；肺泡入口环 30；
  · 铺路石：60 格/肺泡的 Ⅰ 型核 399 与细胞边界 455 条曲线；
  · Ⅱ 型细胞 21（层板体 10 + 微绒毛 24 曲线）；肺泡巨噬细胞 9（体素融合）+ 丝状伪足 108 曲线；
  · 隔内血管内皮核 140、周细胞 56；弹力纤维 168、胶原纤维 98 曲线；成纤维细胞 18；
  · 肥大细胞 9（各 16 颗嗜碱性颗粒）；Club 细胞 8 + 核 8（肺泡入口处）；Ⅰ 型细胞小凹 7。
  · 24 材质（含大尺度色斑 + 粗糙度起伏）、960 帧? 否；分辨率 1440×979，20 spp。

用法： blender -b --factory-startup --python-exit-code 1 -P build_alveolus_v05.py -- <outdir> [width]
"""
import random
import sys
from math import atan2, cos, pi, sin, sqrt, tau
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
main_scene.name = "01 肺泡囊 · 肺泡隔"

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


m_wall = color("肺泡隔", "d9a08c")
m_rim = color("肺泡隔切缘", "e7b596")
m_border = color("I 型细胞边界", "c18a75")
m_nuc = color("细胞核", "6f3f4c")
m_ii = color("II 型肺泡细胞", "cf8a6f")
m_cap = color("毛细血管", "a43f3e")
m_rose = color("毛细血管 · 动脉端", "c96557")
m_fiber = color("弹力纤维", "b07a5a")
m_coll = color("胶原纤维", "cbb195")
m_mac = color("肺泡巨噬细胞", "b98a6a")
m_pore = color("肺泡孔缘", "f0d9b8")
m_gran = color("嗜碱性颗粒", "7a4b40")
m_peri = color("周细胞", "b06a58")
m_surf = color("表面活性物质", "f1d88f")
m_liquid = color("肺泡表面液膜", "97bdba")
m_epi1 = color("I 型肺泡细胞", "e7b49a")
m_bm = color("融合基膜", "b48278")
m_fibril = color("基膜纤维", "c59a8e")
m_endo = color("毛细血管内皮", "c96557")
m_rbc = color("红细胞", "aa4240")
m_tj = color("紧密连接", "f1d1a6")
m_gly = color("糖萼", "e2a48f")
m_club = color("Club 细胞", "e3b79a")
m_mast = color("肥大细胞", "c39a7c")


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


def add_modifiers(ob, solid=None, bevel=None, offset=0.0):
    if solid:
        m = ob.modifiers.new("组织厚度", "SOLIDIFY")
        m.thickness = solid
        m.offset = offset
    if bevel:
        m = ob.modifiers.new("柔化切缘", "BEVEL")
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


def curve_tube(name, pts, r, mat, taper=1.0, res_u=3, bev=2, cyclic=False):
    """Bezier 曲线管：细结构逐根成可编辑曲线对象。"""
    d = bpy.data.curves.new(name, "CURVE")
    d.dimensions = "3D"
    d.bevel_depth = r
    d.bevel_resolution = bev
    d.resolution_u = res_u
    d.use_fill_caps = not cyclic
    sp = d.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for i, (b, p) in enumerate(zip(sp.bezier_points, pts)):
        b.co = p
        b.handle_left_type = b.handle_right_type = "AUTO"
        b.radius = 1 + (taper - 1) * i / max(1, len(pts) - 1)
    if cyclic:
        sp.use_cyclic_u = True
    ob = bpy.data.objects.new(name, d)
    layer.objects.link(ob)
    d.materials.append(mat)
    return ob


def rbc_obj(name, center, r, axis, mat):
    """双凹圆盘红细胞（局部 z 为盘轴）。"""
    R = axis.to_track_quat("Z", "Y").to_matrix()
    seg, ring = 20, 10
    th0 = r * 0.42 * 0.22
    vs = [tuple(warp(center + R @ Vector((0, 0, th0)), 0.008))]
    for i in range(1, ring):
        phi = pi * i / ring
        rho = sin(phi)
        z = cos(phi) * (0.22 + 0.62 * sin(phi) ** 2)
        for k in range(seg):
            ang = tau * k / seg
            loc = Vector((r * rho * cos(ang), r * 0.96 * rho * sin(ang), r * 0.42 * z))
            vs.append(tuple(warp(center + R @ loc, 0.008)))
    vs.append(tuple(warp(center + R @ Vector((0, 0, -th0)), 0.008)))
    fs = [(0, 1 + k, 1 + (k + 1) % seg) for k in range(seg)]
    for i in range(1, ring - 1):
        h1 = 1 + (i - 1) * seg
        h2 = 1 + i * seg
        fs.extend((h1 + k, h2 + k, h2 + (k + 1) % seg, h1 + (k + 1) % seg) for k in range(seg))
    last = 1 + (ring - 2) * seg
    bi = len(vs) - 1
    fs.extend((last + k, bi, last + (k + 1) % seg) for k in range(seg))
    return mesh_obj(name, vs, fs, mat)


# ================================================================ 场景 01 · 连续肺泡隔
SP = 2.66
HEX = [(0, 0), (1, 0), (-1, 0), (-.5, .8660254), (.5, .8660254), (-.5, -.8660254), (.5, -.8660254)]
ALV = [(x * SP, z * SP) for x, z in HEX]
DEPTH = 1.98
APO = 1.33
T_TOP = 0.90          # 铺路石网格的开口端
ROWS, COLS = 6, 10
PORE_POS = [(k * pi / 3 + s * 0.22, 0.45) for k in range(6) for s in (-1, 1)]   # 6 面壁 × 2 孔，壁的中段（孔后是两肺泡之间的间隙）
PORE_R = 0.10


def organ(p):
    """整张蜂窝隔共用的整体形变（共享边两侧顶点得到同一点）。"""
    x, y, z = p
    q = Vector((x * 1.13 + .34 * sin(z * 1.28 + x * .49),
                y + .41 * sin(x * 1.4 + z) + .106 * x * x + .055 * z * z,
                z + .28 * cos(x * 1.42 + z * .61)))
    return warp(q + .54 * noise.noise_vector(p * .43), .114)


def pocket(cx, cz, a, t, lift=0.0):
    """六角蜂窝的一个肺泡壁面：a 为绕轴方向，t=0 为底、t=1 为开口缘。"""
    f = (a + pi / 6) % (pi / 3) - pi / 6
    edge = APO / cos(f)
    r = edge * sin(t * pi / 2) * (.89 + .11 * t)
    y = DEPTH * cos(t * pi / 2)
    p = organ(Vector((cx + r * cos(a), y, cz + r * sin(a))))
    if lift:
        c = organ(Vector((cx, y, cz)))
        p = p + (c - p).normalized() * lift
    return p


def normal(cx, cz, a, t):
    return (pocket(cx, cz, a, t, 1.0) - pocket(cx, cz, a, t, 0.0)).normalized()


def frame(cx, cz, a, t):
    n = normal(cx, cz, a, t)
    u, w = n.cross(Vector((0, 0, 1))), None
    if u.length < 1e-5:
        u = n.cross(Vector((0, 1, 0)))
    u.normalize()
    w = n.cross(u).normalized()
    return u, w, n


# ---- 01 连续肺泡隔（7 个六角肺泡共享一张壁；68+? 顶点逐格合并）
group(main_scene, "01 肺泡隔 · 蜂窝共享壁")
SEG, NR = 162, 56
verts, faces = [], []
for cx, cz in ALV:
    base = len(verts)
    verts.append(tuple(pocket(cx, cz, 0.0, 0.0)))
    for j in range(1, NR + 1):
        start = len(verts)
        for k in range(SEG):
            a = (k // 27) * pi / 3 + atan2((k % 27 - 13.5) / 13.5, sqrt(3))
            verts.append(tuple(pocket(cx, cz, a, j / NR)))
            m, h = start + k, start + (k + 1) % SEG
            faces.append((base, m, h) if j == 1 else (m - SEG, m, h, h - SEG))
sept = mesh_obj("肺泡隔 · 共享壁（7 肺泡）", verts, faces, m_wall)
bm = bmesh.new()
bm.from_mesh(sept.data)
bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.0002)
# 真肺泡孔：中心肺泡与 6 个邻肺泡共享壁上的 12 个孔（删面，孔贯穿两肺泡）
pore_pts = [pocket(0.0, 0.0, a, t) for a, t in PORE_POS]
kill = [fc for fc in bm.faces
        if any((fc.calc_center_median() - p).length < PORE_R for p in pore_pts)]
bmesh.ops.delete(bm, geom=kill, context="FACES")
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(sept.data)
bm.free()
sept.data.update()

# ---- 02 肺泡入口环（30 段：六角蜂窝边缘的游离缘）
group(main_scene, "02 肺泡入口环")
seen = set()
rim_n = 0
for cx, cz in ALV:
    for e in range(6):
        a0 = e * pi / 3
        key = tuple(round(v, 3) for v in pocket(cx, cz, a0, 1.0))
        if key in seen:
            continue
        seen.add(key)
        pts = [pocket(cx, cz, a0 + atan2((q - 13.5) / 13.5, sqrt(3)), 1.0) for q in range(27)]
        rim_n += 1
        curve_tube(f"肺泡入口环 {rim_n:02d}", pts, .075, m_rim, res_u=3, bev=2)

# ---- 03 肺泡孔缘（真孔的孔缘环，12 个）
group(main_scene, "03 肺泡孔 · Kohn 孔")
for q, (a, t) in enumerate(PORE_POS, 1):
    p = pocket(0.0, 0.0, a, t)
    e1 = Vector((-sin(a), 0.0, cos(a)))
    e2 = Vector((0.0, 1.0, 0.0))
    pts = [p + .110 * (cos(tau * m / 18) * e1 + sin(tau * m / 18) * e2) for m in range(18)]
    curve_tube(f"肺泡孔缘 {q:02d}", pts, .024, m_pore, res_u=3, bev=2, cyclic=True)

# ---- 04 I 型肺泡细胞核（铺路石每格一颗，除 3 格/肺泡为 II 型细胞）
group(main_scene, "04 I 型肺泡细胞核")
DA = (T_TOP - 0.14) / ROWS
DT = tau / COLS
II_CELLS = {(1, 2), (3, 6), (4, 9)}        # 每肺泡 3 个 II 型细胞所在格
nuc_n = 0
for idx, (cx, cz) in enumerate(ALV):
    for k in range(ROWS):
        for l in range(COLS):
            if (k, l) in II_CELLS:
                continue
            a = DT * (l + .5 + (.5 if k % 2 else 0.0)) + random.uniform(-.02, .02)
            t = 0.14 + DA * (k + .5) + .02 * sin(3 * a + idx)
            p = pocket(cx, cz, a, t, .022)
            if any((p - q0).length < 0.16 for q0 in pore_pts):
                continue
            n = normal(cx, cz, a, t)
            nuc_n += 1
            b = Buf(f"I 型肺泡细胞核 {nuc_n:03d}", m_nuc)
            b.ball(p, (random.uniform(.125, .155), random.uniform(.065, .085), .037), axis=n, seg=14, ring=8)
            b.build(warp_amt=0.012)

# ---- 05 I 型肺泡细胞边界（铺路石，逐条曲线）
group(main_scene, "05 I 型肺泡细胞边界")
bor_n = 0
for idx, (cx, cz) in enumerate(ALV):
    for k in range(1, ROWS):                       # 环向（t 恒定）
        t = 0.14 + DA * k
        pts = [pocket(cx, cz, tau * q / 31, t + .026 * sin(3 * tau * q / 31 + k * 1.2 + idx), .012) for q in range(32)]
        bor_n += 1
        curve_tube(f"I 型细胞边界 {bor_n:03d}", pts, .024, m_border, res_u=2, bev=2, cyclic=True)
    for k in range(ROWS):                          # 经向（一格长）
        for l in range(COLS):
            a = DT * (l + (.5 if k % 2 else 0.0))
            pts = [pocket(cx, cz, a + .028 * sin(pi * q / 7) * (1 if l % 2 else -1),
                          0.14 + DA * (k + q / 7), .012) for q in range(8)]
            if any((mid - q0).length < 0.14 for q0 in pore_pts for mid in (pts[3], pts[4])):
                continue
            bor_n += 1
            curve_tube(f"I 型细胞边界 {bor_n:03d}", pts, .024, m_border, res_u=2, bev=2)

# ---- 06 II 型肺泡细胞（21 颗：3/肺泡；层板体 + 核 + 微绒毛 24 曲线）
group(main_scene, "06 II 型肺泡细胞")
ii_n = 0
mv_n = 0
for idx, (cx, cz) in enumerate(ALV):
    for k, l in sorted(II_CELLS):
        a = DT * (l + .5 + (.5 if k % 2 else 0.0))
        t = 0.14 + DA * (k + .5)
        p = pocket(cx, cz, a, t, .058)
        u, w, n = frame(cx, cz, a, t)
        ii_n += 1
        b = Buf(f"II 型肺泡细胞 {ii_n:02d}", m_ii)
        b.ball(p, (.164, .155, .152), axis=n, seg=18, ring=11)
        b.ball(p - n * .045 + u * .05, (.095, .082, .07), axis=n, seg=12, ring=7)
        for q in range(10):
            ang = tau * q / 10 + .3
            c = p + n * .126 + .105 * (cos(ang) * u + sin(ang) * w)
            b.ball(c, (.042, .038, .034), axis=n, seg=10, ring=6)
        b.build(warp_amt=0.02)
        for q in range(24):
            ang = random.uniform(0, tau)
            rad = random.uniform(.03, .135)
            zz = .152 * sqrt(max(.08, 1 - (rad / .164) ** 2)) - .008
            base = p + n * zz + rad * (cos(ang) * u + sin(ang) * w)
            tip = base + n * random.uniform(.055, .10) + .02 * (cos(ang) * u + sin(ang) * w)
            mv_n += 1
            curve_tube(f"II 型细胞微绒毛 {mv_n:03d}", [base, tip], .015, m_epi1, taper=.62, res_u=2, bev=2)

# ---- 07 I 型细胞小凹（腔面 caveolae，7 个对象）
group(main_scene, "07 I 型细胞小凹")
for idx, (cx, cz) in enumerate(ALV):
    b = Buf(f"I 型细胞小凹 {idx + 1}", m_epi1)
    for _ in range(200):
        a = random.uniform(0, tau)
        t = random.uniform(0.16, 0.84)
        p = pocket(cx, cz, a, t, .012)
        n = normal(cx, cz, a, t)
        b.ball(p, (.05, .05, .026), axis=n, seg=8, ring=5)
    b.build()

# ---- 08 隔内毛细血管丛（4 环 + 42 吻合支 / 肺泡，逐根曲线）
group(main_scene, "08 隔内毛细血管丛")
N_RING = 4
N_ANAS = [12, 15, 15]


def tt(u, k, idx):
    return .150 + .165 * k + .034 * sin(5 * u + idx + k) + .022 * cos(8 * u - k)


def net(cx, cz, idx, u, k, extra=0.0):
    return pocket(cx, cz, u, tt(u, k, idx), .004 + extra)


ring_n = 0
anas_n = 0
for idx, (cx, cz) in enumerate(ALV):
    for k in range(N_RING):
        pts = [net(cx, cz, idx, tau * q / 47, k) for q in range(48)]
        ring_n += 1
        curve_tube(f"隔内血管环 {idx + 1}-{k + 1}", pts, .050, m_rose if k % 2 else m_cap,
                   res_u=3, bev=3, cyclic=True)
    for k in range(N_RING - 1):
        cnt = N_ANAS[k]
        for m in range(cnt):
            a0 = tau * (m + .27 * k + .13 * idx) / cnt
            pts = []
            for q in range(9):
                u = a0 + .07 * sin(q * .7)
                pts.append(pocket(cx, cz, u, tt(u, k, idx) + (tt(u, k + 1, idx) - tt(u, k, idx)) * q / 8, .006))
            anas_n += 1
            curve_tube(f"吻合支 {idx + 1}-{k + 1}-{m + 1:02d}", pts, .042, m_cap if m % 3 else m_rose,
                       res_u=3, bev=2)

# ---- 08b 跨隔吻合支：相邻肺泡的血管环在共享壁两侧由短桥相连（12 面共享壁 × 5 桥 = 60）
SHARED = [(0, k) for k in range(1, 7)] + [(1, 4), (4, 3), (3, 2), (2, 5), (5, 6), (6, 1)]
bridge_n = 0
for (i, j) in SHARED:
    xi, zi = ALV[i]
    xj, zj = ALV[j]
    a_ij = atan2(zj - zi, xj - xi)
    for k, cnt in ((N_RING - 1, 3), (N_RING - 2, 2)):
        for m in range(cnt):
            du = (m - (cnt - 1) / 2) * 0.11
            pA = net(xi, zi, i, a_ij + du, k)
            pB = net(xj, zj, j, a_ij + pi - du, k)
            mid = (pA + pB) * .5
            bridge_n += 1
            curve_tube(f"跨隔吻合支 {i + 1}-{j + 1}-{m + 1}", [pA, pA.lerp(mid, .65), mid, pB.lerp(mid, .65), pB],
                       .040, m_rose if m == 1 else m_cap, res_u=3, bev=2)

# ---- 09 隔内血管内皮核（每环 4 个）
group(main_scene, "09 隔内血管内皮核")
en_n = 0
for idx, (cx, cz) in enumerate(ALV):
    for k in range(N_RING):
        for m in range(4):
            u = tau * (m + .31 * k + .17 * idx) / 4
            p = net(cx, cz, idx, u, k)
            tang = (net(cx, cz, idx, u + .02, k) - p).normalized()
            en_n += 1
            b = Buf(f"血管内皮核 {en_n:03d}", m_nuc)
            b.ball(p, (.060, .072, .10), axis=tang, seg=12, ring=7)
            b.build()

# ---- 10 周细胞（每肺泡 8 个）
group(main_scene, "10 周细胞")
peri_n = 0
for idx, (cx, cz) in enumerate(ALV):
    for m in range(8):
        k = m % N_RING
        u = tau * (m + .37 * idx) / 8
        p = net(cx, cz, idx, u, k, .052)
        tang = (net(cx, cz, idx, u + .02, k, .052) - net(cx, cz, idx, u - .02, k, .052)).normalized()
        peri_n += 1
        b = Buf(f"周细胞 {peri_n:02d}", m_peri)
        b.ball(p, (.075, .065, .17), axis=tang, seg=12, ring=7)
        b.build(warp_amt=0.02)

# ---- 11 弹力纤维（168 根曲线，沿隔面）
group(main_scene, "11 弹力纤维")
fib_n = 0
for idx, (cx, cz) in enumerate(ALV):
    for q in range(24):
        a0 = random.uniform(0, tau)
        t0 = random.uniform(0.22, 0.92)
        ph = random.uniform(0, 6)
        pts = [pocket(cx, cz, a0 + .32 * dt + .05 * sin(3 * dt + ph), t0 + .06 * dt + .02 * sin(2.5 * dt + ph), .014)
               for dt in [-1 + 2 * k / 9 for k in range(10)]]
        fib_n += 1
        curve_tube(f"弹力纤维 {fib_n:03d}", pts, .018, m_fiber, res_u=3, bev=2)

# ---- 12 胶原纤维（98 根曲线）
group(main_scene, "12 胶原纤维")
coll_n = 0
for idx, (cx, cz) in enumerate(ALV):
    for q in range(14):
        a0 = random.uniform(0, tau)
        t0 = random.uniform(0.24, 0.86)
        ph = random.uniform(0, 6)
        pts = [pocket(cx, cz, a0 + .06 * sin(2.5 * dt + ph), t0 + .19 * dt, .016)
               for dt in [-1 + 2 * k / 9 for k in range(10)]]
        coll_n += 1
        curve_tube(f"胶原纤维 {coll_n:03d}", pts, .024, m_coll, res_u=3, bev=2)

# ---- 13 成纤维细胞（18）
group(main_scene, "13 成纤维细胞")
fb_n = 0
FB_SPLIT = [3, 3, 2, 3, 2, 3, 2]
for idx, (cx, cz) in enumerate(ALV):
    for q in range(FB_SPLIT[idx]):
        a = random.uniform(0, tau)
        t = random.uniform(0.2, 0.8)
        p = pocket(cx, cz, a, t, .035)
        u, w, n = frame(cx, cz, a, t)
        fb_n += 1
        b = Buf(f"成纤维细胞 {fb_n:02d}", m_coll)
        b.ball(p, (.09, .15, .36), axis=u, seg=14, ring=8)
        b.ball(p + n * .06, (.05, .07, .15), axis=u, seg=10, ring=6)
        b.build(warp_amt=0.02)

# ---- 14 肥大细胞（9，各带 16 颗嗜碱性颗粒对象）
group(main_scene, "14 肥大细胞")
MAST = [(0, 1.3, .55), (0, 2.9, .72), (1, .9, .45), (2, 2.1, .66), (3, 1.6, .50),
        (4, 3.3, .78), (5, 2.5, .42), (6, 1.1, .64), (6, 3.6, .52)]
for mast_n, (idx, a0, t0) in enumerate(MAST, 1):
    cx, cz = ALV[idx]
    p = pocket(cx, cz, a0, t0, .075)
    u, w, n = frame(cx, cz, a0, t0)
    b = Buf(f"肥大细胞 {mast_n:02d}", m_mast)
    b.ball(p, (.155, .125, .115), axis=n, seg=14, ring=8)
    b.build(warp_amt=0.02)
    g = Buf(f"肥大细胞颗粒 {mast_n:02d}", m_gran)
    for q in range(16):
        ang = random.uniform(0, tau)
        rad = random.uniform(.02, .115)
        c = p + n * random.uniform(-.04, .085) + rad * (cos(ang) * u + sin(ang) * w)
        g.ball(c, (.030, .030, .030), seg=8, ring=5)
    g.build()

# ---- 15 Club 细胞（8，肺泡入口处）+ 核
group(main_scene, "15 Club 细胞 · 肺泡入口")
for cl_n in range(8):
    a = tau * (cl_n + .3) / 8
    p = pocket(0.0, 0.0, a, .955, .05)
    u, w, n = frame(0.0, 0.0, a, .955)
    b = Buf(f"Club 细胞 {cl_n + 1:02d}", m_club)
    b.ball(p, (.16, .145, .12), axis=n, seg=14, ring=8)
    b.build(warp_amt=0.015)
    nb = Buf(f"Club 细胞核 {cl_n + 1:02d}", m_nuc)
    nb.ball(p + n * .012, (.075, .07, .055), axis=n, seg=12, ring=7)
    nb.build()

# ---- 16 肺泡巨噬细胞（9：体素融合 + 丝状伪足 12 曲线/颗）
group(main_scene, "16 肺泡巨噬细胞")
MAC = [(0, 1.9, .48), (1, 2.7, .55), (2, 1.2, .46), (3, 2.3, .52), (4, .8, .50),
       (5, 2.9, .44), (6, 1.7, .58), (0, 4.4, .40), (3, 4.9, .46)]
mac_n = 0
fil_n = 0
for idx, a0, t0 in MAC:
    cx, cz = ALV[idx]
    p = pocket(cx, cz, a0, t0, .30)
    u, w, n = frame(cx, cz, a0, t0)
    mac_n += 1
    b = Buf(f"肺泡巨噬细胞 {mac_n:02d}", m_mac)
    rad_body = [.27 * sqrt(max(.05, 1 - (.34 * (m - 4) / 4 / .36) ** 2)) * (.92 + .16 * sin(m * 1.9 + mac_n))
                for m in range(9)]
    b.tube([p + u * (.34 * m / 8) for m in range(9)], rad_body, 14)
    for q in range(14):
        ang = tau * q / 14 + .3 * mac_n
        rr = .20 if q % 2 else .26
        c0 = p + rr * (cos(ang) * u + sin(ang) * w) + n * (.05 if q % 2 else 0.0)
        b.ball(c0, (.085, .08, .075), axis=(c0 - p).normalized(), seg=10, ring=6)
    for q in range(8):
        ang = tau * q / 8 + .5
        d1 = cos(ang) * u + sin(ang) * w
        base = p + .24 * d1
        tip = base + .22 * d1 + n * (.02 + .05 * (q % 3))
        b.tube([base, (base + tip) * .5 + n * .03, tip], [.075, .06, .045], 8)
    ob = b.build(warp_amt=0.02)
    bpy.context.view_layer.objects.active = ob
    ob.data.remesh_voxel_size = 0.030
    bpy.ops.object.voxel_remesh()
    for poly in ob.data.polygons:
        poly.use_smooth = True
    mod = ob.modifiers.new("膜过渡", "SMOOTH")
    mod.factor, mod.iterations = .72, 5
    for q in range(12):
        ang = tau * q / 12 + .4
        base = p + .27 * (cos(ang) * u + sin(ang) * w)
        tip = base + .15 * (cos(ang) * u + sin(ang) * w) + n * (.08 + .04 * (q % 3))
        fil_n += 1
        curve_tube(f"巨噬细胞丝状伪足 {mac_n:02d}-{q + 1:02d}", [base, tip], .018, m_mac, taper=.55, res_u=2, bev=2)

# ---- 场景 01 摄影棚
def studio(scene, cam_pos, cam_tgt, ortho):
    cam = bpy.data.objects.new("正交相机", bpy.data.cameras.new("镜头"))
    layer.objects.link(cam)
    scene.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = ortho
    cam.location = cam_pos
    cam.rotation_euler = (Vector(cam_tgt) - Vector(cam_pos)).to_track_quat("-Z", "Y").to_euler()
    for p, power, tint in [((-5, -7, 9), 1700, (1, .85, .73)), ((6, -5, 3), 600, (.65, .85, 1)),
                           ((1, 5, 6), 1600, (1, .69, .55)), ((-2, -6, -5), 320, (.66, .82, 1))]:
        ld = bpy.data.lights.new("柔光", "AREA")
        ld.energy, ld.size, ld.color = power, 7, tint
        lo = bpy.data.objects.new("柔光", ld)
        layer.objects.link(lo)
        lo.location = p
        lo.rotation_euler = (-Vector(p)).to_track_quat("-Z", "Y").to_euler()
    scene.world = bpy.data.worlds.new("深色世界")
    scene.world.color = (.008, .006, .009)
    scene.world.use_nodes = True
    scene.world.node_tree.nodes.get("Background").inputs[0].default_value = (.008, .006, .009, 1)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 4 if WIDTH < 900 else 20
    scene.cycles.use_denoising = True
    scene.render.resolution_x = WIDTH
    scene.render.resolution_y = round(WIDTH * 0.68)
    scene.render.resolution_percentage = 100
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    return cam


group(main_scene, "01 · 摄影棚")
cam1 = studio(main_scene, (5.0, -17.0, 5.0), (0.0, 0.5, 0.0), 13.6)

# ================================================================ 场景 02 · 血气屏障（纵切毛细血管）


def cyl(x, t, r):
    return warp(Vector((x, r * sin(t), r * cos(t) + .145 * sin(.93 * x) - .29)), .063)


def strip(name, mat, r0, thick, t0, t1, x0=-4.54, x1=4.54, nu=89, nv=55):
    verts = [tuple(cyl(x0 + (x1 - x0) * i / (nu - 1), t0 + (t1 - t0) * j / (nv - 1), r0))
             for i in range(nu) for j in range(nv)]
    faces = [(i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j)
             for i in range(nu - 1) for j in range(nv - 1)]
    ob = mesh_obj(name, verts, faces, mat)
    add_modifiers(ob, solid=thick, bevel=min(.028, .24 * thick))
    return ob


barrier = bpy.data.scenes.new("02 血气屏障 · 毛细血管纵切")
group(barrier, "02a 毛细血管腔 · 红细胞")
for q, (x, t, rad) in enumerate([(-3.3, 1.05, .42), (-1.9, 1.75, .30), (-.6, 1.20, .48), (.7, 1.95, .22),
                                 (1.9, 1.15, .46), (3.0, 1.70, .34)], 1):
    rbc_obj(f"红细胞 {q:02d}", cyl(x, t, rad), 1.05, Vector((1.0, 0.0, 0.0)), m_rbc)

group(barrier, "02b 连续毛细血管内皮")
strip("肺毛细血管内皮", m_endo, 1.36, .142, -.42, pi + .42)
EN_NUC = [(-3.35, 1.25), (-1.85, 1.70), (-.40, 1.42), (1.05, 1.90), (2.60, 1.33)]
for q, (x, t) in enumerate(EN_NUC, 1):
    e_r = Vector((0.0, sin(t), cos(t)))
    b = Buf(f"内皮细胞核 {q:02d}", m_nuc)
    b.ball(cyl(x, t, 1.272), (.82, .30, .17), axis=e_r, seg=14, ring=8)
    b.build(warp_amt=0.01)
for q, x0 in enumerate([-3.6, -2.7, -1.8, -.9, 0.0, .9, 1.8, 2.7, 3.6], 1):
    pts = [cyl(x0 + .10 * sin(t * 1.35 + x0), t, 1.292) for t in [-.30 + (pi + .60) * m / 13 for m in range(14)]]
    curve_tube(f"紧密连接 {q}", pts, .026, m_tj, res_u=2, bev=2)
for q, x0 in enumerate([-3.9, -3.2, -2.5, -1.7, -1.0, -.2, .5, 1.2, 2.0, 2.8, 3.5], 1):
    pts = [cyl(x0 + .08 * sin(1.5 * t + x0 * .7), t, 1.290) for t in [-.30 + (pi + .60) * m / 13 for m in range(14)]]
    curve_tube(f"内皮细胞边界 {q:02d}", pts, .019, m_endo, res_u=2, bev=2)
for q in range(200):
    x = random.uniform(-4.2, 4.2)
    t = random.uniform(.05, pi - .05)
    h = random.uniform(.07, .16)
    curve_tube(f"糖萼 {q + 1:03d}", [cyl(x, t, 1.286), cyl(x + .03, t + .02, 1.286 - h)],
               .012, m_gly, taper=.5, res_u=2, bev=2)

group(barrier, "02c 融合基膜")
strip("融合基膜", m_bm, 1.488, .118, -.38, pi + .38)
for row in range(520):
    x0 = random.uniform(-4.3, 2.9)
    t0 = random.uniform(-.375, -.345) if row % 2 else random.uniform(pi + .345, pi + .375)
    r0 = random.uniform(1.44, 1.535)
    pts = [cyl(x0 + .045 * k, t0 + .010 * sin(k * .55 + row), r0 + .008 * sin(k * .4 + row)) for k in range(17)]
    curve_tube(f"基膜纤维 {row + 1:03d}", pts, random.uniform(.0045, .011), m_fibril, res_u=2, bev=3)

group(barrier, "02d I 型肺泡细胞 · 表面活性物质")
strip("I 型肺泡细胞层", m_epi1, 1.631, .17, -.34, pi + .34)
for q, (x, t) in enumerate([(-2.1, .78), (-.45, 1.55), (1.25, 1.18), (2.85, 1.92)], 1):
    e_r = Vector((0.0, sin(t), cos(t)))
    b = Buf(f"I 型细胞核 {q}", m_nuc)
    b.ball(cyl(x, t, 1.716), (.80, .34, .15), axis=e_r, seg=14, ring=8)
    b.build(warp_amt=0.01)
b = Buf("胞质小泡", m_epi1)
for _ in range(150):
    x = random.uniform(-4.3, 4.3)
    t = random.uniform(-.335, -.292) if random.random() < .5 else random.uniform(pi + .292, pi + .335)
    e_r = Vector((0.0, sin(t), cos(t)))
    b.ball(cyl(x, t, 1.722), (.06, .06, .034), axis=e_r, seg=8, ring=5)
b.build()
strip("表面活性物质层", m_surf, 1.758, .08, -.29, pi + .29)
b = Buf("表面活性物质小泡", m_surf)
for _ in range(150):
    x = random.uniform(-4.2, 4.2)
    t = random.uniform(-.25, pi + .25)
    e_r = Vector((0.0, sin(t), cos(t)))
    rr = random.uniform(.04, .075)
    b.ball(cyl(x, t, 1.80), (rr, rr, .036), axis=e_r, seg=10, ring=6)
b.build()

group(barrier, "02e II 型肺泡细胞")
t_ii, x_ii = .62, -2.25
p_ii = cyl(x_ii, t_ii, 1.80 + .62)
n_ii = Vector((0.0, sin(t_ii), cos(t_ii)))
u_ii = n_ii.cross(Vector((1.0, 0.0, 0.0))).normalized()
w_ii = n_ii.cross(u_ii).normalized()
b = Buf("II 型肺泡细胞", m_ii)
b.ball(p_ii, (1.55, 1.45, 1.30), axis=n_ii, seg=24, ring=14)
b.build(warp_amt=0.03)
b = Buf("II 型细胞核", m_nuc)
b.ball(p_ii - n_ii * 1.02 + u_ii * .30, (.80, .68, .50), axis=n_ii, seg=16, ring=9)
b.build()
for q in range(10):
    ang = tau * q / 10 + .25
    c = p_ii + n_ii * .98 + .92 * (cos(ang) * u_ii + sin(ang) * w_ii)
    b = Buf(f"层板体 {q + 1:02d}", m_ii)
    b.ball(c, (.30, .28, .24), axis=n_ii, seg=12, ring=7)
    b.build()
for q in range(380):
    ang = random.uniform(0, tau)
    b_ang = random.uniform(.06, 1.48)
    d = (sin(b_ang) * cos(ang) * 1.55 * u_ii + sin(b_ang) * sin(ang) * 1.45 * w_ii + cos(b_ang) * 1.30 * n_ii)
    base = p_ii + .985 * d
    tip = base + d.normalized() * random.uniform(.22, .42) + n_ii * .06
    curve_tube(f"纵切 · II 型细胞微绒毛 {q + 1:03d}", [base, (base + tip) * .5 + n_ii * .02, tip], .022, m_epi1,
               taper=.6, res_u=2, bev=2)

group(barrier, "02 · 摄影棚")
studio(barrier, (-8.0, -18.0, 6.0), (0.0, 0.0, 0.03), 11.65)

# ================================================================ 场景 03 · 分层（剖面 II 型细胞）
layers = bpy.data.scenes.new("03 血气屏障 · 分层剖面")
group(layers, "03a 表面活性物质层")


def thin(x, y, z):
    return warp(Vector((x, y, z + .22 * cos(x * 1.29 + y * .3) + .089 * sin(y * 2.8 + x * .5))), .052)


def sheet(name, mat, z, h, x0=-4.2, x1=4.2, y0=-1.88, y1=1.87, nx=101, ny=54):
    verts = [tuple(thin(x0 + (x1 - x0) * i / (nx - 1), y0 + (y1 - y0) * j / (ny - 1), z))
             for i in range(nx) for j in range(ny)]
    faces = [(i * ny + j, i * ny + j + 1, (i + 1) * ny + j + 1, (i + 1) * ny + j)
             for i in range(nx - 1) for j in range(ny - 1)]
    ob = mesh_obj(name, verts, faces, mat)
    add_modifiers(ob, solid=h, bevel=min(.028, .24 * h))
    return ob


sheet("分层 · 表面活性物质层", m_surf, 2.07, .082)
b = Buf("分层 · 表面活性物质小泡", m_surf)
for _ in range(150):
    x = random.uniform(-3.9, 3.9)
    y = random.uniform(-1.55, 1.5)
    rr = random.uniform(.035, .07)
    b.ball(thin(x, y, 2.07 + .07), (rr, rr, .036), axis=Vector((0, 0, 1)), seg=10, ring=6)
b.build()

group(layers, "03b I 型肺泡细胞层")
sheet("分层 · I 型肺泡细胞层", m_epi1, 1.24, .332)
for q, (x, y) in enumerate([(-3.2, -1.30), (-2.2, -.90), (-1.2, -1.20), (-.2, -.70), (.8, -1.10),
                            (1.8, -.80), (2.6, -1.25), (-3.5, .40)], 1):
    b = Buf(f"分层 · I 型细胞核 {q:02d}", m_nuc)
    b.ball(thin(x, y, 1.24 + .172), (.30, .16, .07), axis=Vector((0, 0, 1)), seg=14, ring=8)
    b.build()
b = Buf("分层 · 胞质小泡", m_epi1)
for _ in range(300):
    x = random.uniform(-3.8, 3.9)
    y = random.uniform(-1.6, 1.6)
    b.ball(thin(x, y, 1.24 + .172), (.05, .05, .03), seg=10, ring=6)
b.build()

group(layers, "03c 融合基膜")
sheet("分层 · 融合基膜", m_bm, .24, .228)
for j in range(86):
    x = random.uniform(-4.18, 3.19)
    pts = [thin(x + .058 * k, -1.86, .24 + .075 * sin(k * .6 + j)) for k in range(17)]
    curve_tube(f"分层 · 基膜纤维 {j + 1:03d}", pts, .011, m_fibril, res_u=2, bev=3)

group(layers, "03d 连续毛细血管内皮")
sheet("分层 · 连续毛细血管内皮", m_endo, -.73, .339)
ENDO_NUC = [(-3.1, .40), (-2.4, 1.40), (-1.6, .70), (-.7, 1.50), (.1, .90), (.9, .40),
            (1.7, 1.30), (2.4, .60), (3.1, 1.60), (-2.9, 1.00), (-.3, .50), (1.3, 1.00)]
for q, (x, y) in enumerate(ENDO_NUC, 1):
    b = Buf(f"分层 · 内皮细胞核 {q:02d}", m_nuc)
    b.ball(thin(x, y, -.73 + .178), (.36, .14, .05), axis=Vector((0, 0, 1)), seg=12, ring=7)
    b.build()
for q, x0 in enumerate([-3.2, -2.4, -1.6, -.8, 0.0, .8, 1.6, 2.4, 3.2], 1):
    pts = [thin(x0 + .20 * sin(y * 1.35 + x0), y, -.73 + .180) for y in [-.9 + 3.2 * m / 12 for m in range(13)]]
    curve_tube(f"分层 · 紧密连接 {q}", pts, .026, m_tj, res_u=2, bev=2)
for q, x0 in enumerate([-3.3, -2.6, -1.9, -1.2, -.5, .2, .9, 1.6, 2.3, 3.0, 3.5], 1):
    pts = [thin(x0 + .16 * sin(1.5 * y + x0 * .7), y, -.73 + .178) for y in [-.9 + 3.1 * m / 12 for m in range(13)]]
    curve_tube(f"分层 · 内皮细胞边界 {q:02d}", pts, .019, m_endo, res_u=2, bev=2)

group(layers, "03e 剖面 II 型肺泡细胞")
II_C = Vector((2.70, -1.95, 1.34))
b = Buf("分层 · II 型肺泡细胞（剖面）", m_ii)
b.ball(II_C, (.40, .34, .24), axis=Vector((0, 0, 1)), seg=24, ring=14)
ob = b.build(warp_amt=0.015)
bm = bmesh.new()
bm.from_mesh(ob.data)
bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                       plane_co=(0.0, -1.79, 0.0), plane_no=(0.0, 1.0, 0.0), clear_inner=True)
bm.to_mesh(ob.data)
bm.free()
ob.data.update()
m = ob.modifiers.new("胞壁", "SOLIDIFY")
m.thickness = .035
m.offset = -1.0
for poly in ob.data.polygons:
    poly.use_smooth = True
for q, (dx, dz, dy, rr) in enumerate([(-.18, .02, -.030, .058), (-.06, -.07, -.060, .052), (.06, .06, -.020, .055),
                                      (.18, -.01, -.070, .050), (-.11, .11, -.080, .047), (.11, -.09, -.050, .048),
                                      (0.00, 0.00, -.115, .050)]):
    b = Buf(f"分层 · 层板体 {q + 1:02d}", m_ii)
    b.ball(Vector((2.70 + dx, -1.79 + dy, 1.34 + dz)), (rr, rr, rr), seg=12, ring=7)
    b.build()
b = Buf("分层 · II 型细胞核（剖面）", m_nuc)
b.ball(Vector((2.90, -1.67, 1.42)), (.10, .055, .07), seg=12, ring=7)
b.build()
for q in range(16):
    phi = tau * q / 16 + .4
    rho = .78 * sqrt(.25 + .75 * ((q * .37) % 1.0))
    fx, fy = rho * cos(phi), rho * sin(phi)
    base = Vector((2.70 + .35 * fx, -1.95 + .32 * fy, 1.34 - .24 * sqrt(max(.05, 1 - rho * rho))))
    tip = base + Vector((.03 * fx, .02 * fy, -1.0)) * random.uniform(.06, .10)
    curve_tube(f"分层 · 剖面微绒毛 {q + 1:02d}", [base, (base + tip) * .5, tip], .015, m_epi1, taper=.6, res_u=2, bev=2)

group(layers, "03f 毛细血管腔 · 红细胞")
RBC3 = [(-3.2, -.2, -1.95), (-1.6, .4, -1.85), (-.4, -.4, -1.95), (.7, .2, -1.90), (1.8, -.3, -1.95),
        (2.9, .5, -1.85), (-2.6, 1.1, -1.80), (-.9, 1.3, -1.75), (1.0, 1.2, -1.80), (2.4, 1.4, -1.75),
        (3.5, -1.1, -1.80), (-3.5, -1.3, -1.80)]
for q, (x, y, z) in enumerate(RBC3, 1):
    rbc_obj(f"分层 · 红细胞 {q:02d}", Vector((x, y, z)), .52, Vector((0, 0, 1)), m_rbc)

group(layers, "03 · 摄影棚")
cam3 = studio(layers, (5.0, -19.0, 5.0), (0.0, 0.0, 0.02), 11.98)

# ================================================================ 保存 + 渲染
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "alveolus.blend"))
print("SAVED", OUT / "alveolus.blend")

main_scene.render.filepath = str(OUT / "alveoli.png")
bpy.ops.render.render(scene=main_scene.name, write_still=True)

# 只渲染血管丛：隐藏隔、细胞等集合（不回存）
HIDE_FOR_CAP = ("01 肺泡隔 · 蜂窝共享壁", "02 肺泡入口环", "03 肺泡孔 · Kohn 孔", "04 I 型肺泡细胞核",
                "05 I 型肺泡细胞边界", "06 II 型肺泡细胞", "07 I 型细胞小凹", "11 弹力纤维", "12 胶原纤维",
                "13 成纤维细胞", "14 肥大细胞", "15 Club 细胞 · 肺泡入口", "16 肺泡巨噬细胞")
for c in main_scene.collection.children:
    if c.name in HIDE_FOR_CAP:
        c.hide_render = True
cam1.location = Vector((5.0, -16.0, 4.6))
cam1.rotation_euler = (Vector((0.0, 0.5, 0.0)) - cam1.location).to_track_quat("-Z", "Y").to_euler()
cam1.data.ortho_scale = 14.0
main_scene.render.filepath = str(OUT / "capillaries.png")
bpy.ops.render.render(scene=main_scene.name, write_still=True)

barrier.render.filepath = str(OUT / "barrier.png")
bpy.ops.render.render(scene=barrier.name, write_still=True)

layers.render.filepath = str(OUT / "layers.png")
bpy.ops.render.render(scene=layers.name, write_still=True)
