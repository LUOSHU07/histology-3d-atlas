"""肺泡 v05（追平版）断言：三场景、连续肺泡隔（真孔边界环）、隔内血管丛、纵切毛细血管、分层片层、材质与求值面数。"""
import bmesh
import bpy

BLEND = r"D:/hermeswork/alveolus_v05/final/alveolus.blend"
bpy.ops.wm.open_mainfile(filepath=BLEND)
main = bpy.data.scenes["01 肺泡囊 · 肺泡隔"]
barrier = bpy.data.scenes["02 血气屏障 · 毛细血管纵切"]
layers = bpy.data.scenes["03 血气屏障 · 分层剖面"]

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


def pref(ns, p):
    return [n for n in ns if n.startswith(p)]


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


check(len(bpy.data.scenes) == 3, f"scenes {len(bpy.data.scenes)}")
for sc, nm in [(main, "01 肺泡囊 · 肺泡隔"), (barrier, "02 血气屏障 · 毛细血管纵切"), (layers, "03 血气屏障 · 分层剖面")]:
    check(sc.name == nm, f"scene name {sc.name}")

mcols = {c.name for c in main.collection.children}
for c in ["01 肺泡隔 · 蜂窝共享壁", "02 肺泡入口环", "03 肺泡孔 · Kohn 孔", "04 I 型肺泡细胞核",
          "05 I 型肺泡细胞边界", "06 II 型肺泡细胞", "07 I 型细胞小凹", "08 隔内毛细血管丛",
          "09 隔内血管内皮核", "10 周细胞", "11 弹力纤维", "12 胶原纤维", "13 成纤维细胞",
          "14 肥大细胞", "15 Club 细胞 · 肺泡入口", "16 肺泡巨噬细胞", "01 · 摄影棚"]:
    check(c in mcols, f"main col {c}")
bcols = {c.name for c in barrier.collection.children}
for c in ["02a 毛细血管腔 · 红细胞", "02b 连续毛细血管内皮", "02c 融合基膜",
          "02d I 型肺泡细胞 · 表面活性物质", "02e II 型肺泡细胞", "02 · 摄影棚"]:
    check(c in bcols, f"barrier col {c}")
lcols = {c.name for c in layers.collection.children}
for c in ["03a 表面活性物质层", "03b I 型肺泡细胞层", "03c 融合基膜", "03d 连续毛细血管内皮",
          "03e 剖面 II 型肺泡细胞", "03f 毛细血管腔 · 红细胞", "03 · 摄影棚"]:
    check(c in lcols, f"layers col {c}")

# 对象类型与总数（实测：2347 / 1158 / 174）
kinds = {}
for o in main.objects:
    kinds[o.type] = kinds.get(o.type, 0) + 1
check(len(main.objects) == 2407, f"main objs {len(main.objects)}")
check(kinds.get("MESH") == 649, f"main mesh {kinds.get('MESH')}")
check(kinds.get("CURVE") == 1753, f"main curve {kinds.get('CURVE')}")
check(kinds.get("CAMERA") == 1 and kinds.get("LIGHT") == 4, f"main studio {kinds}")
bk = {}
for o in barrier.objects:
    bk[o.type] = bk.get(o.type, 0) + 1
check(len(barrier.objects) == 1158, f"barrier objs {len(barrier.objects)}")
check(bk.get("MESH") == 33, f"barrier mesh {bk.get('MESH')}")
check(bk.get("CURVE") == 1120, f"barrier curve {bk.get('CURVE')}")
lk = {}
for o in layers.objects:
    lk[o.type] = lk.get(o.type, 0) + 1
check(len(layers.objects) == 174, f"layers objs {len(layers.objects)}")
check(lk.get("MESH") == 47, f"layers mesh {lk.get('MESH')}")
check(lk.get("CURVE") == 122, f"layers curve {lk.get('CURVE')}")

N = names(main)
check(len(pref(N, "肺泡隔 · 共享壁")) == 1, "single shared septum")
check(len(pref(N, "肺泡入口环 ")) == 30, f"rim rings {len(pref(N, '肺泡入口环 '))}")
check(len(pref(N, "肺泡孔缘 ")) == 12, f"pore rims {len(pref(N, '肺泡孔缘 '))}")
check(len(pref(N, "肺泡孔底 ")) == 0 and "肺泡孔 01" not in N, "真孔无底")
check(len(pref(N, "I 型肺泡细胞核 ")) == 391, f"I nuclei {len(pref(N, 'I 型肺泡细胞核 '))}")
check(len(pref(N, "I 型细胞边界 ")) == 451, f"I borders {len(pref(N, 'I 型细胞边界 '))}")
check(len(pref(N, "II 型肺泡细胞 ")) == 21, "II cells")
check(len(pref(N, "II 型细胞微绒毛 ")) == 504, f"microvilli {len(pref(N, 'II 型细胞微绒毛 '))}")
check(len(pref(N, "I 型细胞小凹 ")) == 7, "caveolae")
check(len(pref(N, "隔内血管环 ")) == 28, f"plexus rings {len(pref(N, '隔内血管环 '))}")
check(len(pref(N, "吻合支 ")) == 294, f"anastomoses {len(pref(N, '吻合支 '))}")
check(len(pref(N, "跨隔吻合支 ")) == 60, f"bridges {len(pref(N, '跨隔吻合支 '))}")
check(len(pref(N, "血管内皮核 ")) == 112, f"endo nuclei {len(pref(N, '血管内皮核 '))}")
check(len(pref(N, "周细胞 ")) == 56, "pericytes")
check(len(pref(N, "弹力纤维 ")) == 168, f"elastic {len(pref(N, '弹力纤维 '))}")
check(len(pref(N, "胶原纤维 ")) == 98, f"collagen {len(pref(N, '胶原纤维 '))}")
check(len(pref(N, "成纤维细胞 ")) == 18, "fibroblasts")
check(len(pref(N, "肥大细胞 ")) == 9 and len(pref(N, "肥大细胞颗粒 ")) == 9, "mast cells")
check(len(pref(N, "Club 细胞 ")) == 8 and len(pref(N, "Club 细胞核 ")) == 8, "club cells")
check(len(pref(N, "肺泡巨噬细胞 ")) == 9, "macrophages")
check(len(pref(N, "巨噬细胞丝状伪足 ")) == 108, "filopodia")
for nm in ["肺泡隔 · 共享壁（7 肺泡）", "肺泡入口环 30", "肺泡孔缘 12", "I 型肺泡细胞核 391",
           "I 型细胞边界 451", "II 型肺泡细胞 21", "II 型细胞微绒毛 504", "I 型细胞小凹 7",
           "隔内血管环 7-4", "吻合支 7-3-15", "跨隔吻合支 1-2-3", "跨隔吻合支 1-7-1", "血管内皮核 112", "周细胞 56", "弹力纤维 168",
           "胶原纤维 098", "成纤维细胞 18", "肥大细胞 09", "肥大细胞颗粒 09", "Club 细胞 08",
           "Club 细胞核 08", "肺泡巨噬细胞 09", "巨噬细胞丝状伪足 09-12"]:
    check(nm in N, f"main obj {nm}")

B = names(barrier)
for nm in ["肺毛细血管内皮", "融合基膜", "I 型肺泡细胞层", "表面活性物质层", "I 型细胞核 4",
           "胞质小泡", "表面活性物质小泡", "II 型肺泡细胞", "II 型细胞核", "层板体 10",
           "纵切 · II 型细胞微绒毛 380", "红细胞 06", "紧密连接 9", "内皮细胞边界 11", "糖萼 200",
           "基膜纤维 520", "内皮细胞核 05"]:
    check(nm in B, f"barrier obj {nm}")
check(len(pref(B, "基膜纤维 ")) == 520, f"GBM fibers {len(pref(B, '基膜纤维 '))}")
check(len(pref(B, "糖萼 ")) == 200, "glycocalyx")
check(len(pref(B, "纵切 · II 型细胞微绒毛 ")) == 380, "barrier microvilli")
check(len(pref(B, "红细胞 ")) == 6, "barrier RBC")
check(len(pref(B, "层板体 ")) == 10, "lamellar bodies")
check(len(pref(B, "紧密连接 ")) == 9 and len(pref(B, "内皮细胞边界 ")) == 11, "barrier junctions")
check(len(pref(B, "内皮细胞核 ")) == 5 and len(pref(B, "I 型细胞核 ")) == 4, "barrier nuclei")

L = names(layers)
for nm in ["分层 · 表面活性物质层", "分层 · 表面活性物质小泡", "分层 · I 型肺泡细胞层", "分层 · 胞质小泡",
           "分层 · 融合基膜", "分层 · 基膜纤维 086", "分层 · 连续毛细血管内皮", "分层 · 内皮细胞核 12",
           "分层 · 紧密连接 9", "分层 · 内皮细胞边界 11", "分层 · II 型肺泡细胞（剖面）", "分层 · 层板体 07",
           "分层 · II 型细胞核（剖面）", "分层 · 剖面微绒毛 16", "分层 · 红细胞 12"]:
    check(nm in L, f"layers obj {nm}")
check(len(pref(L, "分层 · 基膜纤维 ")) == 86, f"layers fibers {len(pref(L, '分层 · 基膜纤维 '))}")
check(len(pref(L, "分层 · I 型细胞核 ")) == 8, "layers I nuclei")
check(len(pref(L, "分层 · 内皮细胞核 ")) == 12, "layers endo nuclei")
check(len(pref(L, "分层 · 层板体 ")) == 7, "layers lamellar")
check(len(pref(L, "分层 · 剖面微绒毛 ")) == 16, "layers villi")
check(len(pref(L, "分层 · 红细胞 ")) == 12, "layers RBC")

check(len(bpy.data.materials) == 23, f"materials {len(bpy.data.materials)}")
ext = [i.name for i in bpy.data.images if i.source == "FILE"]
check(not ext, f"external images {ext}")
n_curve = sum(1 for o in bpy.data.objects if o.type == "CURVE")
check(n_curve == 2995, f"curves {n_curve}")

p_main = ev_poly(main)
p_bar = ev_poly(barrier)
p_lay = ev_poly(layers)
check(p_main > 490000, f"main eval polys {p_main}")
check(p_bar > 250000, f"barrier eval polys {p_bar}")
check(p_lay > 110000, f"layers eval polys {p_lay}")
print(f"eval polys main {p_main} barrier {p_bar} layers {p_lay} sum {p_main + p_bar + p_lay}")

# 连续肺泡隔：7 格顶点合并（基础顶点数少于 7 格独立之和），真孔 → 12 个孔边界环 + 1 条外缘环
sept = bpy.data.objects["肺泡隔 · 共享壁（7 肺泡）"]
check(len(sept.data.vertices) < 7 * (1 + 56 * 162), f"merged verts {len(sept.data.vertices)}")
bm = bmesh.new()
bm.from_mesh(sept.data)
bedges = [e for e in bm.edges if len(e.link_faces) == 1]
seen = set()
loops = []
for e in bedges:
    if e.index in seen:
        continue
    stack, vs = [e], []
    while stack:
        cur = stack.pop()
        if cur.index in seen:
            continue
        seen.add(cur.index)
        vs.extend(cur.verts)
        for v in cur.verts:
            for e2 in v.link_edges:
                if len(e2.link_faces) == 1 and e2.index not in seen:
                    stack.append(e2)
    loops.append(len({v.index for v in vs}))
bm.free()
print("septum boundary loops", sorted(loops))
check(len(loops) == 13, f"boundary loops {len(loops)}")
check(sum(1 for n in loops if n > 200) == 1, "outer rim loop")
check(sum(1 for n in loops if 10 <= n <= 60) == 12, "12 pore loops")

# 孔缘为闭合环；入口环 27 点
rim = bpy.data.objects["肺泡孔缘 01"]
check(rim.type == "CURVE" and rim.data.splines[0].use_cyclic_u, "pore rim cyclic")
check(len(bpy.data.objects["肺泡入口环 01"].data.splines[0].bezier_points) == 27, "entry ring points")

# 纵切片层：SOLIDIFY + BEVEL；求值后闭合（非流形 0）
for nm in ["肺毛细血管内皮", "融合基膜", "I 型肺泡细胞层", "表面活性物质层"]:
    ob = bpy.data.objects[nm]
    ms = {m.type for m in ob.modifiers}
    check("SOLIDIFY" in ms and "BEVEL" in ms, f"{nm} modifiers {ms}")
bpy.context.window.scene = barrier
dg = bpy.context.evaluated_depsgraph_get()
eo = bpy.data.objects["肺毛细血管内皮"].evaluated_get(dg)
me = eo.to_mesh()
bm = bmesh.new()
bm.from_mesh(me)
nonman = sum(1 for e in bm.edges if not e.is_manifold)
bm.free()
eo.to_mesh_clear()
print("endothelium evaluated non-manifold", nonman)
check(nonman == 0, f"strip non-manifold {nonman}")
for nm in ["分层 · 表面活性物质层", "分层 · I 型肺泡细胞层", "分层 · 融合基膜", "分层 · 连续毛细血管内皮"]:
    check("SOLIDIFY" in {m.type for m in bpy.data.objects[nm].modifiers}, f"layers sheet {nm} solid")
check("SOLIDIFY" in {m.type for m in bpy.data.objects["分层 · II 型肺泡细胞（剖面）"].modifiers}, "cutaway II solidify")
check(len(bpy.data.objects["II 型肺泡细胞"].data.polygons) > 0, "barrier II cell mesh")

# 巨噬细胞：体素融合 + SMOOTH；红细胞为双凹网格
mac = bpy.data.objects["肺泡巨噬细胞 01"]
check(len(mac.data.polygons) > 1500, f"macrophage polys {len(mac.data.polygons)}")
check(any(m.type == "SMOOTH" for m in mac.modifiers), "macrophage SMOOTH")
check(mac.data.remesh_voxel_size > 0, f"macrophage voxel {mac.data.remesh_voxel_size}")
check(len(bpy.data.objects["红细胞 01"].data.polygons) >= 200, "RBC biconcave mesh")

print(f"PASS {n_ok} {len(fails)}")
if fails:
    raise SystemExit(1)
