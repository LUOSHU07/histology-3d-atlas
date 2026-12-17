"""把肺泡 v04 的 4 个视角里的结构锚点投影为 1440×979 像素坐标 → pins.json"""
import json
from pathlib import Path

import bpy
from mathutils import Vector

BLEND = r"D:/hermeswork/alveolus_v04/final/alveolus.blend"
OUT = Path(r"D:/hermeswork/alveolus_v04/final/pins.json")
bpy.ops.wm.open_mainfile(filepath=BLEND)

main = bpy.data.scenes["01 肺泡囊 · Alveolar sac"]
detail = bpy.data.scenes["02 血-气屏障 · 局部展开"]
W, H = 1440, 979

VIEWS = {
    "alveolus": (main, Vector((-1.3, -20.0, 8.0)), Vector((0.7, 0.0, 0.0)), 18.0),
    "capillaries": (main, Vector((2.7, 20.0, 6.0)), Vector((0.7, 0.0, 0.0)), 18.0),
    "barrier": (detail, Vector((7.0, -17.0, 10.8)), Vector((0.0, 0.0, 0.8)), 13.8),
    "layers": (detail, Vector((0.6, -15.0, 4.2)), Vector((0.0, 0.0, 0.8)), 10.0),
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
    best, bd = None, 1e9
    for ob in bpy.data.objects:
        if ob.type in ("MESH", "CURVE") and ob.name.startswith(prefix):
            x, y = proj(view, mean(ob.name))
            d = (x - tx) ** 2 + (y - ty) ** 2
            if d < bd:
                best, bd = ob.name, d
    return best


pins = {}

# ============================================================ 1 肺泡囊 · 腔内
alv = []
alv.append([*proj("alveolus", nearest_xy("肺泡 1 · 半剖", "alveolus", 0.44 * W, 0.20 * H)), "肺泡壁（半剖）",
            "肺泡壁极薄：I 型肺泡细胞、融合基膜和毛细血管内皮一起构成血-气屏障（最薄处 0.2–0.4 µm）。"])
n = pick("I 型细胞边界 ", "alveolus", 0.47 * W, 0.30 * H)
alv.append([*proj("alveolus", nearest_xy(n, "alveolus", 0.47 * W, 0.30 * H)), "I 型肺泡细胞边界",
            "相邻 I 型肺泡细胞之间的连接线（每条边界一根曲线对象），把肺泡面铺成“铺路石”样。"])
n = pick("I 型肺泡细胞核 ", "alveolus", 0.49 * W, 0.52 * H)
alv.append([*proj("alveolus", mean(n)), "I 型肺泡细胞核",
            "I 型肺泡细胞是覆盖肺泡表面的扁平细胞，核扁、胞质薄，是气体交换的主要场所。"])
n = pick("II 型肺泡细胞 ", "alveolus", 0.70 * W, 0.42 * H)
alv.append([*proj("alveolus", mean(n)), "II 型肺泡细胞",
            "II 型肺泡细胞呈立方状，顶面有层板体与微绒毛，分泌表面活性物质；也是损伤后可增殖修复的干细胞。"])
n = pick("II 型细胞微绒毛 ", "alveolus", 0.76 * W, 0.34 * H)
alv.append([*proj("alveolus", mean(n)), "II 型细胞微绒毛",
            "II 型细胞游离面的短小突起（每根一条曲线），扩大表面积并帮助分泌、铺展表面活性物质。"])
n = pick("肺泡孔 ", "alveolus", 0.525 * W, 0.105 * H)
alv.append([*proj("alveolus", mean(n)), "肺泡孔（Kohn 孔）",
            "真实穿孔：在肺泡壁上删面开孔，由 Solidify 生成孔壁、Bevel 圆化（孔径 0.40 unit ≈ 10 µm；真实 3–13 µm）；外圈环只是加亮的孔缘。相邻肺泡借此平衡压力。"])
n = pick("肺泡巨噬细胞 ", "alveolus", 0.37 * W, 0.68 * H)
alv.append([*proj("alveolus", mean(n)), "肺泡巨噬细胞",
            "肺泡腔内的巨噬细胞（尘细胞）：胞体、膜泡与粗伪足经体素重建融合成一个整体（voxel 0.030 + Smooth），细丝状伪足单独保留。"])
n = pick("I 型细胞小凹 ", "alveolus", 0.55 * W, 0.25 * H)
alv.append([*proj("alveolus", nearest_xy(n, "alveolus", 0.55 * W, 0.25 * H)), "I 型细胞小凹",
            "I 型肺泡细胞腔面的质膜小凹（caveolae），参与液体与分子转运。"])
alv.append([*proj("alveolus", nearest_xy("肺泡管", "alveolus", 0.085 * W, 0.50 * H)), "肺泡管 · 入口",
            "肺泡囊经此处与肺泡管相连（肺泡囊由 2–4 个肺泡围成）。"])
n = pick("Club 细胞 ", "alveolus", 0.14 * W, 0.55 * H)
alv.append([*proj("alveolus", mean(n)), "Club 细胞（棒状细胞）",
            "肺泡管壁上的圆顶状细胞（旧称 Clara 细胞），分泌 Club 细胞分泌蛋白等，参与上皮修护；并与 II 型细胞一起产生表面活性物质成分。"])
pins["alveolus"] = alv

# ============================================================ 2 毛细血管网（外面）
cap = []
n = pick("毛细血管袢 ", "capillaries", 0.50 * W, 0.42 * H)
cap.append([*proj("capillaries", mean(n)), "毛细血管袢",
            "贴肺泡外壁的连续毛细血管袢（管径约 5 µm），走行迂曲、彼此吻合；红细胞单列通过。"])
n = pick("吻合支 ", "capillaries", 0.48 * W, 0.47 * H)
cap.append([*proj("capillaries", mean(n)), "吻合支",
            "相邻毛细血管袢之间的短吻合支，使肺泡壁的血流可以侧支沟通。"])
n = pick("环状吻合 ", "capillaries", 0.60 * W, 0.30 * H)
cap.append([*proj("capillaries", mean(n)), "环状吻合",
            "围绕肺泡的血管环，与袢及吻合支一起把毛细血管网连成网。"])
n = pick("毛细血管内皮核 ", "capillaries", 0.55 * W, 0.50 * H)
cap.append([*proj("capillaries", mean(n)), "毛细血管内皮核",
            "沿血管壁的长椭圆形内皮核；每个核使管壁微微隆起。"])
n = pick("周细胞 ", "capillaries", 0.45 * W, 0.32 * H)
cap.append([*proj("capillaries", mean(n)), "周细胞",
            "附着在毛细血管外壁的周细胞，含收缩蛋白，可调节局部血流。"])
n = pick("弹力纤维 ", "capillaries", 0.62 * W, 0.55 * H)
cap.append([*proj("capillaries", mean(n)), "弹力纤维",
            "肺泡壁结缔组织中的弹性纤维（每根一条曲线，共 180 根）：随吸气被拉长、呼气回缩。"])
n = pick("胶原纤维 ", "capillaries", 0.55 * W, 0.68 * H)
cap.append([*proj("capillaries", mean(n)), "胶原纤维",
            "胶原纤维束与弹力纤维伴行（共 96 根曲线），限制肺泡过度扩张、提供抗张强度。"])
n = pick("成纤维细胞 ", "capillaries", 0.28 * W, 0.62 * H)
cap.append([*proj("capillaries", mean(n)), "成纤维细胞",
            "位于肺泡隔结缔组织内的梭形细胞，合成胶原与弹性纤维。"])
n = pick("肥大细胞 ", "capillaries", 0.64 * W, 0.11 * H)
cap.append([*proj("capillaries", mean(n)), "肥大细胞",
            "肺泡隔结缔组织内的肥大细胞，胞质充满嗜碱性颗粒（肝素、组胺等）；过敏时脱颗粒。"])
cap.append([*proj("capillaries", nearest_xy("肺泡 3 · 半剖", "capillaries", 0.42 * W, 0.68 * H)), "肺泡壁（外面观）",
            "从外面看肺泡囊的壁；相邻肺泡之间的壁称肺泡隔，内含毛细血管网和弹性纤维。"])
pins["capillaries"] = cap

# ============================================================ 3 血-气屏障
bar = []
bar.append([*proj("barrier", Vector((-1.0, -2.35, 0.23))), "表面活性物质层",
            "由 II 型肺泡细胞分泌的磷脂-蛋白膜，铺在肺泡液表面，降低表面张力、防止小肺泡塌陷。"])
n = pick("表面活性物质小泡", "barrier", 0.47 * W, 0.665 * H)
bar.append([*proj("barrier", nearest_xy(n, "barrier", 0.47 * W, 0.665 * H)), "表面活性物质小泡",
            "表面活性物质在液面上的微泡/小泡（示意），帮助铺展成连续薄膜。"])
bar.append([*proj("barrier", Vector((-2.2, -1.85, 0.41))), "I 型肺泡细胞层",
            "极薄的胞质层（厚约 0.1–0.2 µm，图中放大），占肺泡表面积的绝大部分。"])
n = pick("I 型细胞核 ", "barrier", 0.235 * W, 0.575 * H)
bar.append([*proj("barrier", mean(n)), "I 型细胞核",
            "扁平的 I 型肺泡细胞核，沿肺泡壁长轴排列。"])
n = pick("胞质小泡", "barrier", 0.545 * W, 0.665 * H)
bar.append([*proj("barrier", nearest_xy(n, "barrier", 0.545 * W, 0.665 * H)), "胞质小泡（caveolae）",
            "I 型肺泡细胞膜上的质膜小凹，参与液体与分子转运。"])
bar.append([*proj("barrier", Vector((0.5, -1.30, 0.83))), "融合基膜",
            "上皮与内皮共用的基膜（融合基膜），由上皮基膜与内皮基膜融合而成；真实厚度约 0.1–0.2 µm。"])
n = pick("基膜纤维", "barrier", 0.60 * W, 0.50 * H)
bar.append([*proj("barrier", nearest_xy(n, "barrier", 0.60 * W, 0.50 * H)), "基膜纤维",
            "暴露出来的基膜胶原/微原纤维网（Ⅳ 型胶原、层粘连蛋白等，逐根曲线 520 根）。"])
bar.append([*proj("barrier", Vector((0.5, 0.55, 1.11))), "毛细血管内皮",
            "连续型内皮（有紧密连接、无窗孔），胞质极薄，与基膜共同构成血-气屏障。"])
n = pick("内皮细胞核 ", "barrier", 0.60 * W, 0.45 * H)
bar.append([*proj("barrier", mean(n)), "内皮细胞核",
            "扁椭圆形的内皮核；在切片上可据此判断内皮细胞的位置。"])
n = pick("紧密连接 ", "barrier", 0.40 * W, 0.40 * H)
bar.append([*proj("barrier", mean(n)), "紧密连接",
            "相邻内皮细胞之间的紧密连接（曲线对象），封住细胞间隙，限制大分子通过。"])
n = pick("内皮细胞边界 ", "barrier", 0.29 * W, 0.37 * H)
bar.append([*proj("barrier", mean(n)), "内皮细胞边界",
            "内皮细胞之间的侧缘线（示意，曲线对象），与紧密连接一起把内皮铺成单层。"])
n = pick("糖萼", "barrier", 0.70 * W, 0.55 * H)
bar.append([*proj("barrier", nearest_xy(n, "barrier", 0.70 * W, 0.55 * H)), "糖萼（局部）",
            "内皮腔面的糖萼层（逐根曲线 200 根）：带负电的糖蛋白被覆，参与屏障与抗凝。"])
n = pick("红细胞 ", "barrier", 0.72 * W, 0.42 * H)
bar.append([*proj("barrier", mean(n)), "红细胞",
            "单行通过的成熟红细胞；其直径约 7–8 µm，是图上天然的“标尺”（图中 0.36 unit ≈ 9 µm）。"])
n = pick("II 型肺泡细胞（剖面）", "barrier", 0.80 * W, 0.72 * H)
bar.append([*proj("barrier", mean(n)), "II 型肺泡细胞（剖面）",
            "碗状剖开的 II 型肺泡细胞：切去靠基膜的一半，露出 7 个层板体（lamellar body，储存表面活性物质）与核；顶面有 16 根微绒毛。"])
pins["barrier"] = bar

# ============================================================ 4 层序低角度
pins["layers"] = [
    [*proj("layers", Vector((-2.6, -2.5, 0.20))), "表面活性物质层", "最靠肺泡腔的一层（图最下方）。"],
    [*proj("layers", Vector((-0.8, -2.1, 0.36))), "I 型肺泡细胞层", "表面活性物质层之上：I 型肺泡细胞的胞质层。"],
    [*proj("layers", Vector((0.8, -1.6, 0.72))), "融合基膜", "中间较厚的一层：上皮与内皮共用的基膜。"],
    [*proj("layers", Vector((2.6, -1.0, 1.06))), "毛细血管内皮", "最靠血液的一层：连续型毛细血管内皮。"],
    [*proj("layers", Vector((0.6, 0.9, 1.43))), "红细胞", "血液侧腔内的红细胞（本视图最上方）。"],
    [*proj("layers", mean("II 型肺泡细胞（剖面）")), "II 型肺泡细胞（剖面）",
     "从层序低角度看到的剖面 II 型细胞：与 I 型细胞同层，顶面朝向表面活性物质层。"],
]

payload = {"w": W, "h": H,
           "views": {k: [[round(x, 1), round(y, 1), n, h] for x, y, n, h in v] for k, v in pins.items()}}
OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
for k, v in payload["views"].items():
    print("VIEW", k, len(v))
    for x, y, n, _ in v:
        print(f"   ({x:6.1f}, {y:6.1f})  {n}")
