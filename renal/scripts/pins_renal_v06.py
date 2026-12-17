"""把肾小体 v06 五个视角的锚点投影成 1440×979 像素坐标 → pins.json"""
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

BLEND = r"D:/hermeswork/renal_v06/final/renal.blend"
OUT = Path(r"D:/hermeswork/renal_v06/final/pins.json")
bpy.ops.wm.open_mainfile(filepath=BLEND)

main = bpy.data.scenes["01 肾小体 · Renal corpuscle"]
detail = bpy.data.scenes["02 滤过屏障 · 局部展开"]
W, H = 1440, 979

VIEWS = {
    "corpuscle": (main, Vector((-5, -20, 5)), Vector((0, 0, 0)), 13.65),
    "tuft": (main, Vector((3, -16, 6)), Vector((0, 0, 0)), 10.5),
    "jga": (main, Vector((1.0, -9.5, -2.2)), Vector((-3.7, -0.45, 0.12)), 7.2),
    "barrier": (detail, Vector((7, -17, 10)), Vector((0, 0, 0)), 13.8),
    "slits": (detail, Vector((1.5, -6, -8.5)), Vector((0, 0, -0.5)), 6.5),
}


def proj(view, p):
    _, loc, tgt, s = VIEWS[view]
    R = (tgt - loc).to_track_quat("-Z", "Y").to_matrix()
    right, up = R @ Vector((1, 0, 0)), R @ Vector((0, 1, 0))
    d = p - loc
    nx = 0.5 + d.dot(right) / s
    ny = 0.5 + d.dot(up) / (s * H / W)
    return [round(nx * W, 1), round((1 - ny) * H, 1)]


def pts_of(name):
    ob = bpy.data.objects[name]
    mw = ob.matrix_world
    if ob.type == "CURVE":
        return [mw @ bp.co for sp in ob.data.splines for bp in sp.bezier_points]
    return [mw @ v.co for v in ob.data.vertices]


def mean(name):
    vs = pts_of(name)
    return sum(vs, Vector()) / len(vs)


def pick(prefix, view, tx, ty):
    best, bd = None, 1e9
    for ob in list(main.objects) + list(detail.objects):
        if ob.name.startswith(prefix):
            x, y = proj(view, mean(ob.name))
            d = (x - tx) ** 2 + (y - ty) ** 2
            if d < bd:
                best, bd = ob.name, d
    return best


def nearest_xy(name, view, tx, ty):
    return min(pts_of(name), key=lambda p: (proj(view, p)[0] - tx) ** 2 + (proj(view, p)[1] - ty) ** 2)


def pods():
    return [o.name for o in main.objects if o.name.startswith("足细胞 · 胞体及主突 ")]


def pod_near(view, tx, ty):
    return min(pods(), key=lambda n: (proj(view, mean(n))[0] - tx) ** 2 + (proj(view, mean(n))[1] - ty) ** 2)


def front_pod(view):
    _, loc, _, _ = VIEWS[view]
    return min(pods(), key=lambda n: (mean(n) - loc).length)


def loop_pin(view, tx, ty):
    centers = [mean(n) for n in pods()]
    best, best_d = None, 1e9
    for ob in main.objects:
        if ob.name.startswith("毛细血管袢 "):
            for p in pts_of(ob.name):
                if any((p - c).length < 0.55 for c in centers):
                    continue
                x, y = proj(view, p)
                d = (x - tx) ** 2 + (y - ty) ** 2
                if d < best_d:
                    best, best_d = p, d
    return best


def art(sign, u):
    return Vector((-5.81 + 2.88 * u, -1.49 * (1 - u) ** 2,
                   sign * (0.55 + 0.68 * (1 - u) ** 1.6) + 0.084 * math.sin(5 * u)))


# 致密斑斑块中心细胞
cells = [o.name for o in main.objects if o.name.startswith("致密斑细胞 ")]
md_pin = max(cells, key=lambda n: mean(n).x - abs(mean(n).z) * 0.5)
md_c = mean(md_pin)

pins = {}

# ============================================================ 1 肾小体半剖
pod_c = front_pod("corpuscle")
prox = pick("小管上皮 ", "corpuscle", 0.80 * W, 0.52 * H)
pins["corpuscle"] = [
    [*proj("corpuscle", art(1, 0.25)), "入球小动脉",
     "把血液送入毛细血管袢。管壁外侧有平滑肌核，管腔内有双凹圆盘状的红细胞。"],
    [*proj("corpuscle", art(-1, 0.25)), "出球小动脉",
     "把滤过后的血液引回肾内小血管。管径比入球小动脉略细。"],
    [*proj("corpuscle", md_c), "球旁器 · 致密斑",
     "远端小管贴向血管极的一排高柱状细胞，感受小管液 NaCl，经球-管反馈调节入球小动脉口径。"],
    [*proj("corpuscle", max(pts_of("肾小囊"), key=lambda p: p.z)), "肾小囊 · 壁层",
     "单层扁平上皮加基膜围成的囊；壁层与脏层（足细胞）之间是肾小囊腔，收集原尿。"],
    [*proj("corpuscle", mean(pod_c)), "足细胞",
     "脏层上皮（105 颗）。胞体贴在血管袢外侧，伸出主突，再分出大量细足突包绕血管。"],
    [*proj("corpuscle", loop_pin("corpuscle", 0.50 * W, 0.50 * H)), "毛细血管袢",
     "15 条迂曲的袢，彼此以 30 条吻合支相连；血液在这里被滤过。"],
    [*proj("corpuscle", mean(prox)), "近端小管",
     "尿极延续为近端小管：单层立方上皮，腔面有刷状缘（微绒毛），重吸收原尿中大部分水和溶质。"],
]

# ============================================================ 2 血管球斜观
pod_t = pod_near("tuft", 0.62 * W, 0.48 * H)
suffix = pod_t.split()[-1]
pctr = mean(pod_t)
arm_tip = max(pts_of(pod_t), key=lambda p: (p - pctr).length)
bridge = pick("分支吻合袢 ", "tuft", 0.62 * W, 0.68 * H)
pins["tuft"] = [
    [*proj("tuft", loop_pin("tuft", 0.40 * W, 0.34 * H)), "毛细血管袢",
     "血管袢管径约 0.67 单位（16.7 µm，教学略放大），表面被足细胞的突起覆盖。"],
    [*proj("tuft", pctr), "足细胞胞体",
     "胞体位于血管袢外侧，由体素重建把胞体与主突融合成一体。"],
    [*proj("tuft", arm_tip), "主突", "从胞体伸出的粗突起，沿血管袢表面走行，再分出足突。"],
    [*proj("tuft", min(pts_of("足突群 " + suffix),
                       key=lambda p: (proj("tuft", p)[0] - 0.53 * W) ** 2 + (proj("tuft", p)[1] - 0.63 * H) ** 2)), "足突",
     "主突分出的指状细突（每颗足细胞数百根，独立网格），与相邻足细胞的足突交错，只留 30–40 nm 裂隙。"],
    [*proj("tuft", mean(bridge)), "吻合袢", "相邻毛细血管袢之间的短桥（共 30 条），使血管球成为连续的毛细血管网。"],
    [*proj("tuft", md_c), "球旁器 · 致密斑", "血管极处远端小管壁上的致密斑，在血管球外侧可见。"],
]

# ============================================================ 3 球旁器特写
jg = pick("球旁细胞 ", "jga", 0.50 * W, 0.47 * H)
gran = pick("肾素颗粒 ", "jga", 0.57 * W, 0.52 * H)
lacis = pick("球外系膜细胞 ", "jga", 0.53 * W, 0.545 * H)
md_jga = pick("致密斑细胞 ", "jga", 0.45 * W, 0.62 * H)
dct_wall = max(pts_of("致密斑 · 远端小管"), key=lambda p: p.z + 0.4 * p.x)
pins["jga"] = [
    [*proj("jga", mean(md_jga)), "致密斑细胞",
     "远端小管壁上 50 个高柱状细胞（10 列 ×5 排）密集成斑；核染浅，是钠感受器。"],
    [*proj("jga", dct_wall), "致密斑 · 远端小管", "穿过血管极的远端小管片段；致密斑就位于贴向肾小球的一侧壁。"],
    [*proj("jga", mean(jg)), "球旁细胞（近球细胞）",
     "入球小动脉壁上的上皮样细胞，胞质内含肾素颗粒，分泌肾素。"],
    [*proj("jga", mean(gran)), "肾素颗粒", "球旁细胞胞质中的分泌颗粒（示意），储藏肾素。"],
    [*proj("jga", mean(lacis)), "球外系膜细胞",
     "位于入球、出球小动脉与致密斑之间三角区的细胞（lacis 细胞），与球内系膜相连。"],
    [*proj("jga", art(1, 0.55)), "入球小动脉", "管壁上有球旁细胞；管腔内可见红细胞。"],
    [*proj("jga", art(-1, 0.55)), "出球小动脉", "管壁较薄，由环行平滑肌构成。"],
]

# ============================================================ 4 滤过屏障
endo_pt = nearest_xy("有窗内皮 · 血液侧朝上", "barrier", 0.38 * W, 0.30 * H)
nuc = pick("内皮细胞核 ", "barrier", 0.36 * W, 0.24 * H)
border = pick("内皮细胞边界 ", "barrier", 0.45 * W, 0.30 * H)
gly = pick("糖萼 · 局部示意 ", "barrier", 0.55 * W, 0.26 * H)
feets = [p for o in detail.objects if o.name.startswith("足突 ") for p in pts_of(o.name)]
feets_end = [p for o in detail.objects if o.name.startswith("足突末端 ") for p in pts_of(o.name)]
slits_pts = [p for o in detail.objects if o.name.startswith("裂孔膜桥接示意 ") for p in pts_of(o.name)]
pins["barrier"] = [
    [*proj("barrier", endo_pt), "有窗内皮",
     "内皮细胞薄，上有直径 60–100 nm 的窗孔（图中放大为 5–8 µm）；血浆能通过，血细胞不能。198 个窗孔是真网格。"],
    [*proj("barrier", mean(nuc)), "内皮细胞核", "扁平的内皮核把核区顶起，界定一个内皮细胞的范围。"],
    [*proj("barrier", mean(border)), "内皮细胞边界", "相邻内皮细胞的侧缘（示意线），与窗孔网格共同表示一层内皮细胞。"],
    [*proj("barrier", mean(gly)), "糖萼", "内皮腔面的多糖-蛋白被覆层（320 条细丝示意），带负电，阻挡带负电的大分子。"],
    [*proj("barrier", Vector((-1.9, -2.75, 0.695))), "基膜 · 疏松层（内）", "GBM 三层最靠血液侧的一层（疏松层，透明层）。"],
    [*proj("barrier", Vector((0.5, -2.75, 0.48))), "基膜 · 致密层", "中间最厚的一层，由 Ⅳ 型胶原、层粘连蛋白等交联成网，是主要的分子筛。"],
    [*proj("barrier", Vector((2.9, -2.75, 0.265))), "基膜 · 疏松层（外）", "靠足细胞的一侧，与足突的基膜面相邻。"],
    [*proj("barrier", min(feets, key=lambda p: p.y)), "足突", "足细胞伸出的指状突起（图中一类为曲线对象），交错贴附在基膜外侧。"],
    [*proj("barrier", max(slits_pts, key=lambda p: p.x)), "裂孔膜", "相邻足突之间由裂孔膜相连（240 条桥接示意），是滤过屏障最后一道、也是最关键的屏障。"],
]

# ============================================================ 5 滤液侧仰视
pins["slits"] = [
    [*proj("slits", mean("足突 A04")), "足突（A 侧）", "来自一侧相邻足细胞的一组足突（交错排列）。"],
    [*proj("slits", mean("足突 B04")), "足突（B 侧）", "来自另一侧足细胞的一组足突，与 A 侧交错排列。"],
    [*proj("slits", mean(pick("裂孔膜桥接示意 ", "slits", 0.52 * W, 0.42 * H))), "裂孔膜",
     "跨在相邻足突裂隙上的细桥（240 条示意）。"],
]

payload = {"w": W, "h": H,
           "views": {k: [[round(x, 1), round(y, 1), n, h] for x, y, n, h in v] for k, v in pins.items()}}
OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
for k, v in payload["views"].items():
    print("VIEW", k, len(v))
    for x, y, n, _ in v:
        print(f"   ({x:6.1f}, {y:6.1f})  {n}")
