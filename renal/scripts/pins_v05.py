"""把 v05 四个渲染视角里各结构的 3D 锚点投影成 1200×816 像素坐标，输出 pins.json。"""
import json
from pathlib import Path

import bpy
from mathutils import Vector

BLEND = r"D:/hermeswork/blender_skill_test/renal_v05/final/renal.blend"
OUT = Path(r"D:/hermeswork/blender_skill_test/renal_v05/final/pins.json")
bpy.ops.wm.open_mainfile(filepath=BLEND)

main = bpy.data.scenes["01 肾小体 · Renal corpuscle"]
detail = bpy.data.scenes["02 滤过屏障 · 局部展开"]
W, H = 1200, 816

VIEWS = {
    "corpuscle": (main, Vector((-5, -20, 5)), Vector((0, 0, 0)), 13.65),
    "tuft": (main, Vector((3, -16, 6)), Vector((0, 0, 0)), 10.5),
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


def verts(name):
    ob = bpy.data.objects[name]
    mw = ob.matrix_world
    return [mw @ v.co for v in ob.data.vertices]


def mean(name):
    vs = verts(name)
    return sum(vs, Vector()) / len(vs)


def nearest_center(name, view):
    """对象顶点中离画面中心最近的那个（保证 pin 落在该对象表面上）。"""
    return min(verts(name), key=lambda p: abs(proj(view, p)[0] - W / 2) + abs(proj(view, p)[1] - H / 2))


def nearest_xy(name, view, tx, ty):
    """对象顶点中离指定像素目标最近的那个。"""
    return min(verts(name), key=lambda p: (proj(view, p)[0] - tx) ** 2 + (proj(view, p)[1] - ty) ** 2)


def pod_near(view, tx, ty):
    """投影中心最接近目标像素的足细胞。"""
    return min((o.name for o in main.objects if o.name.startswith("足细胞 ")),
               key=lambda n: (proj(view, mean(n))[0] - tx) ** 2 + (proj(view, mean(n))[1] - ty) ** 2)


def pod_center(name):
    return mean(name)


def pod_centers():
    return [pod_center(o.name) for o in main.objects if o.name.startswith("足细胞 ")]


# ---- 血管极中心线（与 build_renal_v05.py 的公式一致）
def art(sign, u):
    return Vector((-5.81 + 2.88 * u, -1.49 * (1 - u) ** 2,
                   sign * (0.55 + 0.68 * (1 - u) ** 1.6) + 0.084 * __import__("math").sin(5 * u)))


def loop_pin(view, centers, tx=None, ty=None):
    """所有袢顶点里离目标像素最近、且不落在足细胞上的一个。"""
    tx = W / 2 if tx is None else tx
    ty = H / 2 if ty is None else ty
    best, best_d = None, 1e9
    for o in main.objects:
        if not o.name.startswith("毛细血管袢"):
            continue
        for p in verts(o.name):
            if any((p - c).length < 0.55 for c in centers):
                continue
            x, y = proj(view, p)
            d = (x - tx) ** 2 + (y - ty) ** 2
            if d < best_d:
                best, best_d = p, d
    return best


def front_pod(view):
    """视线上最靠前（相机距离最近）的足细胞。"""
    _, loc, _, _ = VIEWS[view]
    return min((o.name for o in main.objects if o.name.startswith("足细胞 ")),
               key=lambda n: (pod_center(n) - loc).length)


pins = {}

# ============================================================ corpuscle
centers = pod_centers()
pod = front_pod("corpuscle")
pins["corpuscle"] = [
    [*proj("corpuscle", art(1, 0.22)), "入球小动脉", "把血液送入毛细血管袢。管壁外侧可见平滑肌核，管腔内有红细胞。"],
    [*proj("corpuscle", art(-1, 0.22)), "出球小动脉", "把滤过后的血液引回肾内小血管。管径比入球小动脉略细。"],
    [*proj("corpuscle", mean("致密斑细胞")), "球旁器 · 致密斑", "远端小管贴着血管极的一排柱状细胞，感受小管液的 NaCl，经球-管反馈调节入球小动脉口径。"],
    [*proj("corpuscle", max(verts("肾小囊 · 半剖"), key=lambda p: p.z)), "肾小囊 · 壁层", "单层扁平上皮加基膜围成的囊。壁层与脏层（足细胞）之间是肾小囊腔，收集原尿。"],
    [*proj("corpuscle", pod_center(pod)), "足细胞", "脏层上皮。胞体贴在毛细血管外，伸出主突，再分出许多足突包绕血管袢。"],
    [*proj("corpuscle", loop_pin("corpuscle", centers)), "毛细血管袢", "15 条迂曲的袢，彼此以 30 条吻合支相连；血液在这里被滤过。"],
    [*proj("corpuscle", nearest_center("小管上皮", "corpuscle")), "近端小管", "尿极延续为近端小管，腔面有刷状缘（微绒毛），负责重吸收原尿中大部水和溶质。"],
]

# ============================================================ tuft
pod_t = pod_near("tuft", 0.62 * W, 0.48 * H)
suffix = pod_t.split()[-1]
pctr = pod_center(pod_t)
arm_tip = max(verts(pod_t), key=lambda p: (p - pctr).length)
bridge = min((o.name for o in main.objects if o.name.startswith("分支吻合袢")),
             key=lambda n: (proj("tuft", mean(n))[0] - 0.50 * W) ** 2 + (proj("tuft", mean(n))[1] - 0.62 * H) ** 2)
pins["tuft"] = [
    [*proj("tuft", loop_pin("tuft", centers, 0.40 * W, 0.34 * H)), "毛细血管袢", "血管袢的管径约 0.6 单位（15 µm，教学略放大），表面被足细胞的突起覆盖。"],
    [*proj("tuft", pctr), "足细胞胞体", "胞体位于血管袢外侧，里面是核（图中较暗的椭圆）。"],
    [*proj("tuft", arm_tip), "主突", "从胞体伸出的粗突起，沿血管袢表面走行，再分出足突。"],
    [*proj("tuft", mean("足突 " + suffix)), "足突", "主突分出的细指状突起，与相邻足细胞的足突交错，只留 30–40 nm 的裂隙。"],
    [*proj("tuft", mean(bridge)), "吻合袢", "相邻毛细血管袢之间的短桥，使血管球成为一个连续的毛细血管网。"],
]

# ============================================================ barrier
pins["barrier"] = [
    [*proj("barrier", Vector((-0.6, 0.45, 1.26))), "有窗内皮", "毛细血管内皮细胞很薄，上有直径 60–100 nm 的窗孔（图中放大），血浆能通过，血细胞不能。"],
    [*proj("barrier", mean("内皮细胞核")), "内皮细胞核", "扁平的内皮核被局部隆起地表示出来，界定一个内皮细胞的范围。"],
    [*proj("barrier", Vector((-1.9, -2.75, 0.695))), "基膜 · 疏松层（内）", "GBM 三层结构的最内层（靠血液侧）。三层合起来厚约 300–350 nm。"],
    [*proj("barrier", Vector((0.5, -2.75, 0.48))), "基膜 · 致密层", "中间最厚的一层，由 IV 型胶原、层粘连蛋白等交联成网，是主要的分子筛。"],
    [*proj("barrier", Vector((2.9, -2.75, 0.265))), "基膜 · 疏松层（外）", "靠足细胞的一侧，与足突的基膜面相邻。"],
    [*proj("barrier", min(verts("交错足突"), key=lambda p: p.y)), "足突", "足细胞伸出的指状突起，交错贴附在基膜外侧。"],
    [*proj("barrier", max(verts("裂孔膜"), key=lambda p: p.x)), "裂孔膜", "相邻足突之间由裂孔膜相连，是滤过屏障的最后一道（也是最重要的）屏障。"],
    [*proj("barrier", mean("糖萼")), "糖萼", "内皮表面的多糖蛋白被覆层，带负电，阻挡带负电的大分子。"],
]

# ============================================================ slits
pins["slits"] = [
    [*proj("slits", mean("交错足突")), "足突（A 侧）", "来自相邻足细胞的一组足突。"],
    [*proj("slits", mean("交错足突 B")), "足突（B 侧）", "从另一侧伸入的足突，与 A 侧交错排列。"],
    [*proj("slits", mean("裂孔膜")), "裂孔膜", "跨在相邻足突裂隙上的细桥，示意裂孔膜。"],
]

payload = {"w": W, "h": H, "views": {k: [[round(x, 1), round(y, 1), n, h] for x, y, n, h in v]
                                     for k, v in pins.items()}}
OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
for k, v in payload["views"].items():
    print("VIEW", k)
    for x, y, n, _ in v:
        print(f"   ({x:6.1f}, {y:6.1f})  {n}")
