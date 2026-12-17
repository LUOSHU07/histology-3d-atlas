"""把肺泡工程 4 个渲染视角里的结构锚点投影为 1200×816 像素坐标 → pins.json"""
import json
from pathlib import Path

import bpy
from mathutils import Vector

BLEND = r"D:/hermeswork/blind_test_alveolus/final/alveolus.blend"
OUT = Path(r"D:/hermeswork/blind_test_alveolus/final/pins.json")
bpy.ops.wm.open_mainfile(filepath=BLEND)

main = bpy.data.scenes["01 肺泡囊 · Alveolar sac"]
detail = bpy.data.scenes["02 血-气屏障 · 局部展开"]
W, H = 1200, 816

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
    return [mw @ v.co for v in ob.data.vertices]


def mean(name):
    vs = verts(name)
    return sum(vs, Vector()) / len(vs)


def nearest_xy(name, view, tx, ty):
    return min(verts(name), key=lambda p: (proj(view, p)[0] - tx) ** 2 + (proj(view, p)[1] - ty) ** 2)


def nearest_center(name, view):
    return nearest_xy(name, view, W / 2, H / 2)


def comp_proj(name, view, tx, ty):
    """连通分量（每颗细胞/核是独立球）的质心投影里，最接近目标像素的那个。"""
    from collections import defaultdict
    me = bpy.data.objects[name].data
    par = list(range(len(me.vertices)))

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a

    for e in me.edges:
        a, b = find(e.vertices[0]), find(e.vertices[1])
        if a != b:
            par[a] = b
    g = defaultdict(list)
    for i in range(len(me.vertices)):
        g[find(i)].append(i)
    best, best_d = None, 1e9
    for idx in g.values():
        c = sum((me.vertices[i].co for i in idx), Vector()) / len(idx)
        x, y = proj(view, c)
        d = (x - tx) ** 2 + (y - ty) ** 2
        if d < best_d:
            best, best_d = (x, y), d
    return best


pins = {}

# ============================================================ 1 肺泡囊 · 腔内
pins["alveolus"] = [
    [*proj("alveolus", nearest_xy("肺泡 1 · 半剖", "alveolus", 0.44 * W, 0.20 * H)), "肺泡壁（半剖）",
     "肺泡壁极薄：I 型肺泡细胞、融合基膜和毛细血管内皮一起构成血-气屏障（最薄处 0.2–0.4 µm）。"],
    [*comp_proj("I 型肺泡细胞核", "alveolus", 0.49 * W, 0.52 * H), "I 型肺泡细胞核",
     "I 型肺泡细胞是覆盖肺泡表面的扁平细胞，核扁、胞质薄，是气体交换的主要场所。"],
    [*comp_proj("II 型肺泡细胞", "alveolus", 0.70 * W, 0.42 * H), "II 型肺泡细胞",
     "II 型肺泡细胞呈立方状，分泌表面活性物质，降低表面张力；也是损伤后可增殖修复的干细胞。"],
    [*proj("alveolus", mean("肺泡孔 05")), "肺泡孔（Kohn 孔）",
     "相邻肺泡之间的小孔，直径约 3–13 µm（图中 0.5 unit ≈ 12 µm 示意），平衡相邻肺泡间压力。"],
    [*proj("alveolus", mean("肺泡巨噬细胞 02")), "肺泡巨噬细胞",
     "肺泡腔内的巨噬细胞（尘细胞），吞噬进入肺泡的颗粒与微生物。"],
    [*proj("alveolus", mean("肺泡管")), "肺泡管 · 入口",
     "肺泡囊经此处与肺泡管相连（由 2–4 个肺泡围绕的肺泡囊结构）。"],
]

# ============================================================ 2 毛细血管网（外面）
pins["capillaries"] = [
    [*proj("capillaries", nearest_xy("毛细血管网", "capillaries", 0.50 * W, 0.42 * H)), "毛细血管网",
     "贴肺泡外壁的连续毛细血管网（管径约 5 µm），红细胞单列通过；它的内皮就是血-气屏障的一层。"],
    [*proj("capillaries", nearest_xy("弹力纤维 02", "capillaries", 0.62 * W, 0.55 * H)), "弹力纤维",
     "肺泡壁结缔组织中的弹性纤维：随吸气被拉长、呼气回缩；胶原纤维则限制过度扩张。"],
    [*proj("capillaries", nearest_xy("肺泡 3 · 半剖", "capillaries", 0.42 * W, 0.68 * H)), "肺泡壁（外面观）",
     "从外面看肺泡囊的壁；相邻肺泡之间的壁称肺泡隔，内含毛细血管网和弹性纤维。"],
]

# ============================================================ 3 血-气屏障
pins["barrier"] = [
    [*proj("barrier", Vector((2.6, -2.35, 0.23))), "表面活性物质层",
     "由 II 型肺泡细胞分泌的磷脂-蛋白膜，铺在肺泡液表面，降低表面张力、防止小肺泡塌陷。"],
    [*proj("barrier", Vector((-2.2, -1.85, 0.41))), "I 型肺泡细胞层",
     "极薄的胞质层（厚约 0.1–0.2 µm，图中放大），占肺泡表面积的绝大部分。"],
    [*proj("barrier", Vector((0.5, -1.30, 0.83))), "融合基膜",
     "上皮与内皮共用的基膜（融合基膜），由上皮基膜与内皮基膜融合而成；真实厚度约 0.1–0.2 µm。"],
    [*proj("barrier", Vector((0.5, 0.55, 1.11))), "毛细血管内皮",
     "连续型内皮（有紧密连接、无窗孔），胞质极薄，与基膜共同构成血-气屏障。"],
    [*proj("barrier", Vector((1.2, 0.5, 1.11))), "内皮细胞核",
     "扁椭圆形的内皮核；在切片上可据此判断内皮细胞的位置。"],
    [*proj("barrier", Vector((-1.8, 0.7, 1.115))), "紧密连接",
     "相邻内皮细胞之间的紧密连接，封住细胞间隙，限制大分子通过。"],
    [*proj("barrier", Vector((0.6, 0.9, 1.43))), "红细胞",
     "单行通过的成熟红细胞；其直径约 7–8 µm，是图上天然的“标尺”（图中 0.36 unit ≈ 9 µm）。"],
]

# ============================================================ 4 层序低角度
pins["layers"] = [
    [*proj("layers", Vector((-2.6, -2.5, 0.20))), "表面活性物质层", "最靠肺泡腔的一层（图最下方）。"],
    [*proj("layers", Vector((-0.8, -2.1, 0.36))), "I 型肺泡细胞层", "表面活性物质层之上：I 型肺泡细胞的胞质层。"],
    [*proj("layers", Vector((0.8, -1.6, 0.72))), "融合基膜", "中间较厚的一层：上皮与内皮共用的基膜。"],
    [*proj("layers", Vector((2.6, -1.0, 1.06))), "毛细血管内皮", "最靠血液的一层：连续型毛细血管内皮。"],
    [*proj("layers", Vector((0.6, 0.9, 1.43))), "红细胞", "血液侧腔内的红细胞（本视图最上方）。"],
]

payload = {"w": W, "h": H,
           "views": {k: [[round(x, 1), round(y, 1), n, h] for x, y, n, h in v] for k, v in pins.items()}}
OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
for k, v in payload["views"].items():
    print("VIEW", k)
    for x, y, n, _ in v:
        print(f"   ({x:6.1f}, {y:6.1f})  {n}")
