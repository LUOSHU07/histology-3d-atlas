"""肺泡 v04（融合版）断言：对象数、命名、材质、真肺泡孔（壳网格边界环）、非流形边、求值面数。"""
import bmesh
import bpy

BLEND = r"D:/hermeswork/alveolus_v04/final/alveolus.blend"
bpy.ops.wm.open_mainfile(filepath=BLEND)
main = bpy.data.scenes["01 肺泡囊 · Alveolar sac"]
detail = bpy.data.scenes["02 血-气屏障 · 局部展开"]

fails = []
n_ok = 0


def check(cond, msg):
    global n_ok
    if cond:
        n_ok += 1
    else:
        fails.append(msg)
        print("FAIL", msg)


def names(scene):
    return {o.name for o in scene.objects}


def pref(names_, p):
    return [n for n in names_ if n.startswith(p)]


def ev_poly(scene):
    bpy.context.window.scene = scene
    dg = bpy.context.evaluated_depsgraph_get()
    total = 0
    for o in scene.objects:
        if o.type in ("MESH", "CURVE"):
            eo = o.evaluated_get(dg)
            me = eo.to_mesh()
            total += len(me.polygons)
            eo.to_mesh_clear()
    return total


check(len(bpy.data.scenes) == 2, "scene count")
check(main.name == "01 肺泡囊 · Alveolar sac", "main name")
check(detail.name == "02 血-气屏障 · 局部展开", "detail name")
mcols = {c.name for c in main.collection.children}
dcols = {c.name for c in detail.collection.children}
for c in ["01 肺泡壁 · 半剖", "02 I 型肺泡细胞核", "03 I 型肺泡细胞边界", "04 II 型肺泡细胞",
          "05 肺泡孔 · Kohn 孔", "06 肺泡巨噬细胞", "07 I 型细胞小凹", "08 毛细血管网 · 袢与吻合",
          "09 毛细血管内皮核", "10 周细胞", "11 弹力纤维", "12 胶原纤维", "13 成纤维细胞",
          "13b 肥大细胞", "14 肺泡管 · 入口", "01 · 摄影棚"]:
    check(c in mcols, f"main col {c}")
for c in ["15 表面活性物质层", "16 I 型肺泡细胞层", "17 融合基膜", "18 毛细血管内皮", "19 红细胞",
          "20 II 型肺泡细胞 · 剖面", "02 · 摄影棚"]:
    check(c in dcols, f"detail col {c}")

kinds = {}
for o in main.objects:
    kinds[o.type] = kinds.get(o.type, 0) + 1
check(len(main.objects) == 1539, f"main objs {len(main.objects)}")
check(kinds.get("MESH") == 634, f"main mesh {kinds.get('MESH')}")
check(kinds.get("CURVE") == 900, f"main curve {kinds.get('CURVE')}")
check(kinds.get("CAMERA") == 1 and kinds.get("LIGHT") == 4, f"studio {kinds}")
dk = {}
for o in detail.objects:
    dk[o.type] = dk.get(o.type, 0) + 1
check(len(detail.objects) == 812, f"detail objs {len(detail.objects)}")
check(dk.get("MESH") == 51, f"detail mesh {dk.get('MESH')}")
check(dk.get("CURVE") == 756, f"detail curve {dk.get('CURVE')}")
check(dk.get("CAMERA") == 1 and dk.get("LIGHT") == 4, f"detail studio {dk}")

N = names(main)
check(len([n for n in N if n.startswith("肺泡 ") and "半剖" in n]) == 3, "3 shells")
check("肺泡管" in N and "肺泡管上皮核" in N, "duct")
check(len(pref(N, "I 型肺泡细胞核 ")) == 180, f"I nuclei {len(pref(N, 'I 型肺泡细胞核 '))}")
check(len(pref(N, "I 型细胞边界 ")) == 204, f"cell borders {len(pref(N, 'I 型细胞边界 '))}")
check(len(pref(N, "II 型肺泡细胞 ")) == 21, "II cells")
check(len(pref(N, "II 型细胞微绒毛 ")) == 420, f"microvilli {len(pref(N, 'II 型细胞微绒毛 '))}")
check(len(pref(N, "肺泡孔 ")) == 15, "pores")
check(len(pref(N, "肺泡孔底 ")) == 0, "no pore bottoms (真穿孔)")
check(len(pref(N, "肺泡巨噬细胞 ")) == 9, "macrophages")
check(len(pref(N, "巨噬细胞丝状伪足 ")) == 9, "macrophage filopodia")
check(len(pref(N, "I 型细胞小凹 ")) == 3, "caveolae main")
check(len(pref(N, "毛细血管袢 ")) == 48, "loops")
check(len(pref(N, "吻合支 ")) == 45, "bridges")
check(len(pref(N, "环状吻合 ")) == 15, "rings")
check(len(pref(N, "毛细血管内皮核 ")) == 192, "endo nuclei")
check(len(pref(N, "周细胞 ")) == 48, "pericytes")
check(len(pref(N, "弹力纤维 ")) == 180, f"elastic {len(pref(N, '弹力纤维 '))}")
check(len(pref(N, "胶原纤维 ")) == 96, f"collagen {len(pref(N, '胶原纤维 '))}")
check(len(pref(N, "成纤维细胞 ")) == 18, "fibroblast")
check(len(pref(N, "肥大细胞 ")) == 9, f"mast {len(pref(N, '肥大细胞 '))}")
check(len(pref(N, "肥大细胞颗粒 ")) == 9, "mast granules")
check(len(pref(N, "Club 细胞 ")) == 8, f"club {len(pref(N, 'Club 细胞 '))}")
for nm in ["I 型肺泡细胞核 001", "I 型肺泡细胞核 180", "I 型细胞边界 3-68", "I 型细胞边界 1-01",
           "II 型肺泡细胞 21", "II 型细胞微绒毛 21-20", "肺泡孔 15", "肺泡巨噬细胞 09",
           "巨噬细胞丝状伪足 09", "I 型细胞小凹 3", "毛细血管袢 3-16", "吻合支 3-15", "环状吻合 3-5",
           "毛细血管内皮核 192", "周细胞 48", "弹力纤维 180", "胶原纤维 096", "成纤维细胞 18",
           "肥大细胞 09", "肥大细胞颗粒 09", "Club 细胞 08"]:
    check(nm in N, f"main obj {nm}")

D = names(detail)
for nm in ["表面活性物质层", "表面活性物质小泡", "I 型肺泡细胞层", "胞质小泡", "融合基膜",
           "毛细血管内皮", "红细胞 16", "基膜纤维 520", "糖萼 200", "内皮细胞边界 11",
           "紧密连接 9", "II 型肺泡细胞（剖面）", "II 型细胞核（剖面）", "层板体 07", "剖面微绒毛 16"]:
    check(nm in D, f"detail obj {nm}")
check(len(pref(D, "内皮细胞核 ")) == 12, "endo nuclei detail")
check(len(pref(D, "I 型细胞核 ")) == 8, "I nuclei detail")
check(len(pref(D, "紧密连接 ")) == 9, "TJ")
check(len(pref(D, "内皮细胞边界 ")) == 11, "endo borders")
check(len(pref(D, "基膜纤维 ")) == 520, "GBM fibers")
check(len(pref(D, "糖萼 ")) == 200, "glycocalyx")
check(len(pref(D, "层板体 ")) == 7, "lamellar bodies")
check(len(pref(D, "红细胞 ")) == 16, "RBC")

check(len(bpy.data.materials) == 22, f"materials {len(bpy.data.materials)}")
ext = [i.name for i in bpy.data.images if i.source == "FILE"]
check(not ext, f"external images {ext}")
n_curve = sum(1 for o in bpy.data.objects if o.type == "CURVE")
check(n_curve == 1656, f"curves {n_curve}")

p_main = ev_poly(main)
check(p_main > 2000000, f"main polys {p_main}")
p_detail = ev_poly(detail)
check(p_detail > 200000, f"detail polys {p_detail}")

# 壳：求值后闭合（非流形边 0）；基础网格上 15 个肺泡孔边界环 + 两端开口 = 17 个边界环
bpy.context.window.scene = main
dg = bpy.context.evaluated_depsgraph_get()
ev = bpy.data.objects["肺泡 1 · 半剖"].evaluated_get(dg)
me = ev.to_mesh()
bm = bmesh.new()
bm.from_mesh(me)
nonman = sum(1 for e in bm.edges if not e.is_manifold)
faces = len(bm.faces)
bm.free()
ev.to_mesh_clear()
print(f"alveolus 1 evaluated non-manifold edges: {nonman} faces: {faces}")
check(nonman == 0, "non-manifold")

bm = bmesh.new()
bm.from_mesh(bpy.data.objects["肺泡 1 · 半剖"].data)
bedges = [e for e in bm.edges if len(e.link_faces) == 1]
seen = set()
loops = 0
for e in bedges:
    if e.index in seen:
        continue
    loops += 1
    stack = [e]
    while stack:
        cur = stack.pop()
        if cur.index in seen:
            continue
        seen.add(cur.index)
        for v in cur.verts:
            for e2 in v.link_edges:
                if len(e2.link_faces) == 1 and e2.index not in seen:
                    stack.append(e2)
bm.free()
print(f"shell 1 base boundary loops: {loops} (1 条半剖切缘 + 5 个肺泡孔边界环)")
check(loops == 6, f"boundary loops {loops}")

# 巨噬细胞体素融合：网格面数 > 1500，带 SMOOTH 修改器
mac = bpy.data.objects["肺泡巨噬细胞 01"]
check(len(mac.data.polygons) > 1500, f"macrophage polys {len(mac.data.polygons)}")
check(any(m.type == "SMOOTH" for m in mac.modifiers), "macrophage SMOOTH")
check(mac.data.remesh_voxel_size > 0, f"macrophage voxel size {mac.data.remesh_voxel_size}")

print(f"main polys {p_main}  detail polys {p_detail}  objects {len(main.objects)}/{len(detail.objects)}")
print(f"PASS {n_ok} {len(fails)}")
if fails:
    raise SystemExit(1)
