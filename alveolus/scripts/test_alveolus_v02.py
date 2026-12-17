"""肺泡 v02 断言脚本：对象数、命名、材质、非流形边、面数。"""
import bmesh
import bpy

BLEND = r"D:/hermeswork/blind_test_alveolus/final_v02/alveolus.blend"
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
        if o.type == "MESH":
            eo = o.evaluated_get(dg)
            me = eo.to_mesh()
            total += len(me.polygons)
            eo.to_mesh_clear()
    return total


# ---- 场景与集合
check(len(bpy.data.scenes) == 2, "scene count")
check(main.name == "01 肺泡囊 · Alveolar sac", "main name")
check(detail.name == "02 血-气屏障 · 局部展开", "detail name")
mcols = {c.name for c in main.collection.children}
dcols = {c.name for c in detail.collection.children}
for c in ["01 肺泡壁 · 半剖", "02 I 型肺泡细胞核", "03 II 型肺泡细胞", "04 肺泡孔 · Kohn 孔",
          "05 肺泡巨噬细胞", "06 毛细血管网 · 袢与吻合", "07 弹力纤维", "08 胶原纤维",
          "09 成纤维细胞", "10 肺泡管 · 入口", "01 · 摄影棚"]:
    check(c in mcols, f"main col {c}")
for c in ["11 表面活性物质层", "12 I 型肺泡细胞层", "13 融合基膜", "14 毛细血管内皮", "15 红细胞", "02 · 摄影棚"]:
    check(c in dcols, f"detail col {c}")

# ---- 主场景对象数
kinds = {}
for o in main.objects:
    kinds[o.type] = kinds.get(o.type, 0) + 1
check(len(main.objects) == 301, f"main objs {len(main.objects)}")
check(kinds.get("MESH") == 296, f"main mesh {kinds.get('MESH')}")
check(kinds.get("CAMERA") == 1 and kinds.get("LIGHT") == 4, f"studio {kinds}")

N = names(main)
check([n for n in N if n.startswith("肺泡 ") and "半剖" in n].__len__() == 3, "3 shells")
check("肺泡管" in N and "肺泡管上皮核" in N, "duct")
check(len(pref(N, "I 型肺泡细胞核 ")) == 135, f"I nuclei {len(pref(N, 'I 型肺泡细胞核 '))}")
check(len(pref(N, "II 型肺泡细胞 ")) == 15, "II cells")
check(len(pref(N, "II 型细胞微绒毛 ")) == 15, "microvilli")
check(len(pref(N, "肺泡孔 ")) == 12, "pores")
check(len(pref(N, "肺泡孔底 ")) == 12, "pore bottoms")
check(len(pref(N, "肺泡巨噬细胞 ")) == 9, "macrophages")
check(len(pref(N, "毛细血管袢 ")) == 24, "loops")
check(len(pref(N, "吻合支 ")) == 21, "bridges")
check(len(pref(N, "环状吻合 ")) == 9, "rings")
check(len(pref(N, "弹力纤维 ")) == 18, "elastic")
check(len(pref(N, "胶原纤维 ")) == 9, "collagen")
check(len(pref(N, "成纤维细胞 ")) == 12, "fibroblast")
for nm in ["I 型肺泡细胞核 001", "I 型肺泡细胞核 135", "II 型肺泡细胞 01", "II 型细胞微绒毛 15",
           "肺泡孔 12", "肺泡孔底 12", "肺泡巨噬细胞 09", "毛细血管袢 3-08", "吻合支 3-07",
           "环状吻合 3-3", "弹力纤维 3-6", "胶原纤维 3-3", "成纤维细胞 12"]:
    check(nm in N, f"main obj {nm}")

# ---- 细部场景
D = names(detail)
check(len(detail.objects) == 38, f"detail objs {len(detail.objects)}")
for nm in ["表面活性物质层", "表面活性物质小泡", "I 型肺泡细胞层", "胞质小泡", "融合基膜", "基膜纤维",
           "毛细血管内皮", "紧密连接 5", "红细胞 08"]:
    check(nm in D, f"detail obj {nm}")
check(len(pref(D, "内皮细胞核 ")) == 8, "endo nuclei")
check(len(pref(D, "I 型细胞核 ")) == 5, "I nuclei in barrier")
check(len(pref(D, "紧密连接 ")) == 5, "TJ")
check(len(pref(D, "红细胞 ")) == 8, "RBC")

# ---- 材质
check(len(bpy.data.materials) == 17, f"materials {len(bpy.data.materials)}")

# ---- 面数
p_main = ev_poly(main)
check(p_main > 200000, f"main polys {p_main}")
p_detail = ev_poly(detail)
check(p_detail > 30000, f"detail polys {p_detail}")

# ---- 非流形边（肺泡壳求值后）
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

print(f"main polys {p_main}  detail polys {p_detail}  objects {len(main.objects)}/{len(detail.objects)}")
print(f"PASS {n_ok} {len(fails)}")
if fails:
    raise SystemExit(1)
