"""肾小体 v06（融合版）断言：结构计数、欧拉数、材质、面数、无外链贴图。"""
import bmesh
import bpy

BLEND = r"D:/hermeswork/renal_v06/final/renal.blend"
bpy.ops.wm.open_mainfile(filepath=BLEND)
main = bpy.data.scenes["01 肾小体 · Renal corpuscle"]
detail = bpy.data.scenes["02 滤过屏障 · 局部展开"]

fails = []
n_ok = 0


def check(cond, msg):
    global n_ok
    if cond:
        n_ok += 1
    else:
        fails.append(msg)
        print("FAIL", msg)


def pref(scene, p):
    return [o.name for o in scene.objects if o.name.startswith(p)]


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


check(len(bpy.data.scenes) == 2, "scene count")
check(main.name == "01 肾小体 · Renal corpuscle", "main name")
check(detail.name == "02 滤过屏障 · 局部展开", "detail name")

mcols = {c.name for c in main.collection.children}
for c in ["01 肾小囊 · 纤维切缘", "02 尿极 · 近端小管", "03 血管极 · 小动脉", "03a 球旁器 · 致密斑",
          "03b 球旁器 · 球旁细胞", "03c 球旁器 · 球外系膜细胞", "04 系膜 · 基质与支持细胞",
          "05 肾小球 · 迂曲毛细血管", "06 脏层 · 分支足细胞", "01 · 摄影棚"]:
    check(c in mcols, f"main col {c}")
dcols = {c.name for c in detail.collection.children}
for c in ["07 内皮 · 真实开窗网格", "08 肾小球基膜 · GBM 三层", "09 足突交错 · 尿液侧",
          "10 裂孔膜 · 跨足突连接", "02 · 摄影棚"]:
    check(c in dcols, f"detail col {c}")

check(len(main.objects) == 621, f"main objects {len(main.objects)}")
kinds = {}
for o in main.objects:
    kinds[o.type] = kinds.get(o.type, 0) + 1
check(kinds == {"MESH": 592, "CURVE": 24, "CAMERA": 1, "LIGHT": 4}, f"main kinds {kinds}")
check(len(detail.objects) == 610, f"detail objects {len(detail.objects)}")
kinds = {}
for o in detail.objects:
    kinds[o.type] = kinds.get(o.type, 0) + 1
check(kinds == {"MESH": 27, "CURVE": 578, "CAMERA": 1, "LIGHT": 4}, f"detail kinds {kinds}")

for p, n in [("肾小囊", 1), ("切缘细纤维 ", 2), ("壁层细胞隆起 ", 134), ("移行上皮", 1),
             ("小管上皮 ", 54), ("小管上皮核 ", 12), ("微绒毛", 1), ("入球小动脉", 1), ("出球小动脉", 1),
             ("管腔血液 · ", 2), ("红细胞 ", 10), ("平滑肌核 ", 10), ("致密斑 · 远端小管", 1),
             ("致密斑细胞 ", 50), ("球旁细胞 ", 8), ("肾素颗粒 ", 8), ("球外系膜细胞 ", 8),
             ("球外系膜细胞核 ", 8), ("系膜基质", 1), ("系膜细胞 ", 12), ("系膜细胞核 ", 12),
             ("系膜突起 ", 24), ("毛细血管袢 ", 15), ("分支吻合袢 ", 30),
             ("足细胞 · 胞体及主突 ", 105), ("足突群 ", 105)]:
    got = len(pref(main, p))
    check(got == n, f"main {p.strip()} {got} != {n}")

for p, n in [("有窗内皮 · 血液侧朝上", 1), ("内皮细胞核 ", 3), ("内皮细胞边界 ", 3),
             ("糖萼 · 局部示意 ", 320), ("基膜 · 疏松层 (内)", 1), ("基膜 · 致密层", 1),
             ("基膜 · 疏松层 (外)", 1), ("基质纤维示意", 1), ("相邻足细胞主突起 ", 2), ("足突 ", 16),
             ("足突末端 ", 16), ("裂孔膜桥接示意 ", 240)]:
    got = len(pref(detail, p))
    check(got == n, f"detail {p.strip()} {got} != {n}")
check(len(pref(detail, "内皮细胞核 ")) == 3, "endo nuclei")

check(len(bpy.data.materials) == 18, f"materials {len(bpy.data.materials)}")
check(all(im.source != "FILE" for im in bpy.data.images), "no external images")

p_main = ev_poly(main)
p_detail = ev_poly(detail)
check(p_main > 1200000, f"main polys {p_main}")
check(p_detail > 300000, f"detail polys {p_detail}")

# 有窗内皮：198 窗 → 欧拉数 χ = 1 − 198
bm = bmesh.new()
bm.from_mesh(detail.objects["有窗内皮 · 血液侧朝上"].data)
chi = len(bm.verts) - len(bm.edges) + len(bm.faces)
bm.free()
check(chi == 1 - 198, f"fenestrae euler {chi}")

# 足细胞：体素重建后的网格规模 + SMOOTH 修改器
pods = [o for o in main.objects if o.name.startswith("足细胞 · 胞体及主突 ")]
pod_polys = [len(o.data.polygons) for o in pods]
check(min(pod_polys) > 2000 and sum(pod_polys) > 550000, f"podocyte polys {min(pod_polys)} / {sum(pod_polys)}")
check(all(any(m.type == "SMOOTH" for m in o.modifiers) for o in pods), "podocyte SMOOTH")

# 曲线对象
check(sum(1 for o in main.objects if o.type == "CURVE") == 24, "main curves")
check(sum(1 for o in detail.objects if o.type == "CURVE") == 578, "detail curves")

print(f"main polys {p_main}  detail polys {p_detail}  objects {len(main.objects)}/{len(detail.objects)}  chi {chi}")
print(f"podocyte polys min/mean/max {min(pod_polys)}/{sum(pod_polys)//len(pod_polys)}/{max(pod_polys)} total {sum(pod_polys)}")
print(f"PASS {n_ok} {len(fails)}")
if fails:
    raise SystemExit(1)
