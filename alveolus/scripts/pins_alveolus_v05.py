"""把肺泡 v05（追平版）的 4 个视角（肺泡囊 / 隔内血管丛 / 纵切毛细血管 / 分层剖面）里的结构锚点投影为 1440×979 坐标 → pins.json"""
import json
from pathlib import Path

import bpy
from mathutils import Vector

BLEND = r"D:/hermeswork/alveolus_v05/final/alveolus.blend"
OUT = Path(r"D:/hermeswork/alveolus_v05/final/pins.json")
bpy.ops.wm.open_mainfile(filepath=BLEND)

main = bpy.data.scenes["01 肺泡囊 · 肺泡隔"]
barrier = bpy.data.scenes["02 血气屏障 · 毛细血管纵切"]
layers = bpy.data.scenes["03 血气屏障 · 分层剖面"]
W, H = 1440, 979

# 与 build_alveolus_v05.py 的渲染机位一致（capillaries 为隐藏细胞集合后的机位）
VIEWS = {
    "alveoli": (main, Vector((5.0, -17.0, 5.0)), Vector((0.0, 0.5, 0.0)), 13.6),
    "capillaries": (main, Vector((5.0, -16.0, 4.6)), Vector((0.0, 0.5, 0.0)), 14.0),
    "barrier": (barrier, Vector((-8.0, -18.0, 6.0)), Vector((0.0, 0.0, 0.03)), 11.65),
    "layers": (layers, Vector((5.0, -19.0, 5.0)), Vector((0.0, 0.0, 0.02)), 11.98),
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
    if ob.type == "CURVE":
        return [mw @ bp.co for sp in ob.data.splines for bp in sp.bezier_points]
    return [mw @ v.co for v in ob.data.vertices]


def mean(name):
    vs = verts(name)
    return sum(vs, Vector()) / len(vs)


def nearest_xy(name, view, tx, ty):
    return min(verts(name), key=lambda p: (proj(view, p)[0] - tx) ** 2 + (proj(view, p)[1] - ty) ** 2)


def pick(prefix, view, tx, ty):
    """视角所在场景里，质心投影最靠近 (tx, ty) 的对象名。"""
    scene = VIEWS[view][0]
    best, bd = None, 1e9
    for ob in scene.objects:
        if ob.type in ("MESH", "CURVE") and ob.name.startswith(prefix):
            x, y = proj(view, mean(ob.name))
            d = (x - tx) ** 2 + (y - ty) ** 2
            if d < bd:
                best, bd = ob.name, d
    return best


def mp(name):
    """对象质心投影；视角按对象所属场景推断。"""
    ob = bpy.data.objects[name]
    view = {main: "alveoli", barrier: "barrier", layers: "layers"}[ob.users_scene[0]]
    return proj(view, mean(name))


def on(name, view, tx, ty):
    """对象上最靠近目标像素的点。"""
    return proj(view, nearest_xy(name, view, tx, ty))


pins = {}

# ============================================================ 1 肺泡囊 · 连续肺泡隔（腔内）
alv = []
alv.append([*on("肺泡隔 · 共享壁（7 肺泡）", "alveoli", 1000, 330), "肺泡隔（7 个肺泡共享的连续壁）",
            "7 个六角密排的肺泡共用一张连续隔面：每格 162 点 × 56 环逐点生成，交界处顶点合并成一张壁（单层面、无厚度；真实隔厚约 2–10 µm，这里靠入口环与两侧血管丛表达厚度）。"])
alv.append([*on(pick("肺泡入口环 ", "alveoli", 0.40 * W, 0.30 * H), "alveoli", 506, 363), "肺泡入口环",
            "每个肺泡开口处的游离缘（30 段六角边，逐段曲线，管径 0.075 unit ≈ 4.5 µm）：在切面上是隔的断面，I 型细胞贴着它翻折到相邻肺泡。"])
alv.append([*on(pick("I 型肺泡细胞核 ", "alveoli", 0.46 * W, 0.44 * H), "alveoli", 668, 431), "I 型肺泡细胞核",
            "I 型肺泡细胞核扁平、随壁面倾斜（391 颗：铺路石每格一颗，II 型细胞所在格除外）；I 型细胞覆盖约 95% 的肺泡表面积，是气体交换的地方。"])
alv.append([*on(pick("I 型细胞边界 ", "alveoli", 0.42 * W, 0.52 * H), "alveoli", 621, 504), "I 型肺泡细胞边界",
            "铺路石网格：每肺泡 6 行 × 10 列，环向界线 + 一格长的经向界线共 451 条曲线；相邻细胞在此借紧密连接封闭上皮。"])
alv.append([*mp("II 型肺泡细胞 04"), "II 型肺泡细胞",
            "立方形细胞（21 颗，每肺泡 3 颗），顶面隆起 10 个层板体小丘 + 核；分泌表面活性物质，也是损伤后增殖修复的干细胞。"])
alv.append([*on(pick("II 型细胞微绒毛 ", "alveoli", 0.41 * W, 0.80 * H), "alveoli", 590, 783), "II 型细胞微绒毛",
            "II 型细胞顶面的短微绒毛（每颗 24 根曲线，共 504 根），帮助分泌与铺展表面活性物质。"])
alv.append([*mp("肺泡孔缘 02"), "肺泡孔（Kohn 孔，真穿孔）",
            "在隔上真正删面开的孔（每肺泡 6 面壁 × 2 孔，共 12 孔；孔径 0.20 unit ≈ 12 µm，真实 3–13 µm），孔缘环只是包住锯齿边的加亮管；孔贯穿隔面，孔后是相邻肺泡之间的间隙。"])
alv.append([*mp("肺泡巨噬细胞 07"), "肺泡巨噬细胞",
            "肺泡腔内的巨噬细胞（9 颗）：胞体、14 个膜泡与 8 条粗伪足先拼成体素，再体素重建 + Smooth 融合成一个连续胞膜；12 根细丝状伪足单独保留为曲线。"])
alv.append([*on("I 型细胞小凹 5", "alveoli", 894, 233), "I 型细胞小凹（caveolae）",
            "I 型细胞腔面的质膜小凹（每肺泡 200 个，合并成 7 个对象），参与液体与大分子转运。"])
alv.append([*on(pick("隔内血管环 ", "alveoli", 0.44 * W, 0.68 * H), "alveoli", 630, 667), "隔内毛细血管（隔内血管环）",
            "毛细血管长在隔内、紧贴壁面：每个肺泡 4 条环状血管（28 条）+ 42 条吻合支（294 条）+ 跨隔吻合支 60 条，逐根 Bezier 曲线；真实毛细血管网的“片状”走行用环 + 吻合支近似。"])
alv.append([*mp("Club 细胞 05"), "Club 细胞（棒状细胞）",
            "肺泡入口缘上的圆顶状细胞（8 颗 + 核）：分泌 Club 细胞分泌蛋白（CC16/SCGB1A1），参与上皮修护并辅助表面活性物质成分；本版不建肺泡管管道，Club 细胞直接放在入口缘。"])
alv.append([*mp("肥大细胞 09"), "肥大细胞",
            "隔内结缔组织的肥大细胞（9 颗），胞质 16 颗嗜碱性颗粒（合并成 1 个对象）；脱颗粒时释放组胺、肝素。"])
alv.append([*on(pick("弹力纤维 ", "alveoli", 0.80 * W, 0.72 * H), "alveoli", 1152, 705), "弹力纤维",
            "沿隔面走行的弹性纤维（168 条曲线）：吸气时被拉长，呼气时回缩驱动被动呼气。"])
pins["alveoli"] = alv

# ============================================================ 2 隔内血管丛（渲染时隐藏隔与细胞）
cap = []
cap.append([*on("隔内血管环 3-2", "capillaries", 460, 454), "隔内血管环",
            "每条血管环绕肺泡一周（48 点闭合曲线，管径 0.050 unit ≈ 3 µm → 毛细血管 Ø 约 6 µm，符合 5–8 µm）；相邻血管环之间由吻合支连通。"])
n = pick("吻合支 ", "capillaries", 0.63 * W, 0.68 * H)
cap.append([*on(n, "capillaries", 907, 666), "吻合支",
            "血管环之间的短吻合支（每肺泡 42 条，共 294 条），把 4 条环连成一张片状毛细血管网；红细胞在这些通道里单列通过。"])
n = pick("跨隔吻合支 1-5-", "capillaries", 825, 335)
cap.append([*on(n, "capillaries", 825, 335), "跨隔吻合支（相邻肺泡之间）",
            "相邻肺泡的血管环在共享壁两侧由短桥相连（12 面共享壁 × 5 桥 = 60 条）：一条深、一条浅（4 环/2 环），把 7 个肺泡各自的血管丛连成一张连续的血流网络。"])
cap.append([*mp("血管内皮核 067"), "毛细血管内皮核",
            "沿血管走行的长椭圆形内皮核（每环 4 颗，共 112 颗），随血管弯曲倾斜。"])
cap.append([*mp("周细胞 45"), "周细胞",
            "贴附在血管外壁的周细胞（每肺泡 8 颗，共 56 颗），含收缩蛋白，可调节局部血流。"])
cap.append([*mp("周细胞 10"), "周细胞 · 另一处",
            "周细胞沿血管长轴呈梭形包裹，与内皮共享基膜。"])
pins["capillaries"] = cap

# ============================================================ 3 血气屏障 · 纵切的连续毛细血管
bar = []
bar.append([*on("表面活性物质层", "barrier", 348, 792), "表面活性物质层（肺泡面）",
            "血-气屏障最外侧（靠肺泡腔）的一层薄膜：磷脂-蛋白复合物（图中厚 0.08 unit），降低表面张力、防止呼气末肺泡塌陷。"])
bar.append([*on("表面活性物质小泡", "barrier", 640, 345), "表面活性物质小泡",
            "表面活性物质层表面的小泡（150 个，1 个对象）：示意活性物质从液面下小泡向液膜补充。"])
bar.append([*on("I 型肺泡细胞层", "barrier", 600, 762), "I 型肺泡细胞层",
            "极薄的 I 型细胞胞质层（真实厚约 0.1–0.2 µm；图中 0.17 unit 放大以便看出层次）。"])
bar.append([*mp("I 型细胞核 2"), "I 型细胞核",
            "扁平的 I 型细胞核沿血管长轴排列（4 颗）；核处胞质变薄处即屏障最薄点。"])
bar.append([*on("胞质小泡", "barrier", 760, 305), "胞质小泡（caveolae）",
            "I 型细胞靠肺泡面的质膜小凹（150 个）：内皮与上皮两侧的小泡是液体转运的通道。"])
bar.append([*on("融合基膜", "barrier", 880, 682), "融合基膜",
            "上皮与内皮共用的融合基膜（真实厚约 0.3 µm；图中 0.12 unit）：Ⅳ 型胶原、层粘连蛋白构成的网状过滤层。"])
n = pick("基膜纤维 ", "barrier", 450, 765)
bar.append([*on(n, "barrier", 450, 765), "基膜纤维（切缘）",
            "基膜阶梯状切缘上露出的胶原/微原纤维（520 根曲线）：使基膜在切面上读成“编织的”而不是均质块。"])
bar.append([*on("肺毛细血管内皮", "barrier", 1010, 650), "连续毛细血管内皮",
            "连续型内皮（无窗孔）：本场景中内皮被纵切掉面向观察者的一侧，可看到管腔内面。"])
bar.append([*mp("内皮细胞核 05"), "内皮细胞核",
            "隆起的内皮核（5 颗）：使管壁局部增厚，是判断内皮位置的标志。"])
n = pick("紧密连接 ", "barrier", 0.70 * W, 0.55 * H)
bar.append([*on(n, "barrier", 1008, 538), "紧密连接",
            "相邻内皮细胞之间的紧密连接（9 条曲线，横跨管壁半周）：封住细胞间隙，限制大分子通过。"])
n = pick("内皮细胞边界 ", "barrier", 0.30 * W, 0.55 * H)
bar.append([*on(n, "barrier", 432, 538), "内皮细胞边界",
            "内皮细胞之间的边界线（11 条曲线），与紧密连接一起证明内皮是单层铺砌。"])
n = pick("糖萼 ", "barrier", 0.57 * W, 0.56 * H)
bar.append([*on(n, "barrier", 820, 560), "糖萼",
            "内皮腔面的糖萼（200 根细曲线，长 0.07–0.16 unit）：带负电的糖蛋白被覆，参与屏障与抗凝。"])
bar.append([*mp("红细胞 06"), "红细胞（双凹圆盘）",
            "管腔内的成熟红细胞（6 个，双凹圆盘网格）：取 r = 1.05 unit ≈ 3.6 µm 半径 → Ø 约 7.1 µm，是场景 02/03 的天然标尺（1 unit ≈ 3.4 µm）。"])
bar.append([*mp("II 型肺泡细胞"), "II 型肺泡细胞",
            "坐落在表面活性物质层上的完整 II 型细胞（本场景放大到半径 1.5 unit ≈ 5 µm，真实直径 10–15 µm）：顶面被 380 根微绒毛曲线覆盖。"])
bar.append([*mp("层板体 06"), "层板体（lamellar body）",
            "胞质顶部的 10 个层板体（同心层状膜包裹表面活性物质）：真实直径 0.2–2 µm。"])
n = pick("纵切 · II 型细胞微绒毛 ", "barrier", 0.36 * W, 0.255 * H)
bar.append([*on(n, "barrier", 520, 250), "II 型细胞微绒毛（380 根）",
            "单颗 II 型细胞顶面 380 根微绒毛曲线（每根 3 点、锥形收细 0.6），与主场景的 24 根/颗（示意密度）形成两种密度对照。"])
bar.append([*mp("II 型细胞核"), "II 型细胞核",
            "从胞体基侧隆起、朝向管腔的 II 型细胞核（半露出胞膜外）。"])
pins["barrier"] = bar

# ============================================================ 4 分层剖面
pins["layers"] = [
    [*on("分层 · 表面活性物质层", "layers", 500, 255), "表面活性物质层",
     "最靠肺泡腔的一层（图中最上方），表面铺 150 个表面活性物质小泡。"],
    [*on("分层 · I 型肺泡细胞层", "layers", 620, 355), "I 型肺泡细胞层",
     "表面活性物质层之下：I 型细胞胞质层，表面有 8 颗核与 300 个胞质小泡。"],
    [*on("分层 · 融合基膜", "layers", 450, 480), "融合基膜",
     "中间的基膜层：切缘上有 86 根基膜纤维曲线。"],
    [*on("分层 · 连续毛细血管内皮", "layers", 820, 610), "连续毛细血管内皮",
     "最靠血液的一层：内皮表面有 12 颗内皮核、9 条紧密连接与 11 条细胞边界。"],
    [*mp("分层 · 红细胞 06"), "红细胞", "内皮下方的血液侧：12 个双凹红细胞。"],
    [*on("分层 · II 型肺泡细胞（剖面）", "layers", 1035, 385), "II 型肺泡细胞（剖面）",
     "碗状剖开的 II 型细胞（切去面向观察者的一半，露出 7 个层板体与核）；顶面 16 根微绒毛朝向表面活性物质层。"],
    [*mp("分层 · 紧密连接 1"), "紧密连接（内皮细胞间）", "内皮细胞之间的紧密连接（9 条曲线，横跨片层）：封住细胞间隙；与 11 条细胞边界一起把内皮铺成单层。"],
    [*mp("分层 · 基膜纤维 001"), "基膜纤维（切缘）", "基膜切缘上的 86 根纤维曲线。"],
]

payload = {"w": W, "h": H,
           "views": {k: [[round(x, 1), round(y, 1), n, h] for x, y, n, h in v] for k, v in pins.items()}}
OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
for k, v in payload["views"].items():
    print("VIEW", k, len(v))
    for x, y, n, _ in v:
        print(f"   ({x:6.1f}, {y:6.1f})  {n}")

for k, v in payload["views"].items():
    mind, pair = 1e9, None
    for i in range(len(v)):
        for j in range(i + 1, len(v)):
            d = ((v[i][0] - v[j][0]) ** 2 + (v[i][1] - v[j][1]) ** 2) ** 0.5
            if d < mind:
                mind, pair = d, (v[i][2], v[j][2])
    print("MINDIST", k, round(mind, 1), pair)
