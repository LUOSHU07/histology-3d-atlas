"""在 Blender 后台重新打开肺泡工程，做结构与拓扑断言。"""
import bpy
import bmesh

scenes = sorted(bpy.data.scenes, key=lambda s: s.name)
assert len(scenes) == 2, len(scenes)
main, detail = scenes
assert main.camera and detail.camera

shells = [o for o in main.objects if o.name.startswith("肺泡 ") and "半剖" in o.name]
pores = [o for o in main.objects if o.name.startswith("肺泡孔 ")]
macs = [o for o in main.objects if o.name.startswith("肺泡巨噬细胞 ")]
fibers = [o for o in main.objects if o.name.startswith("弹力纤维 ")]
assert len(shells) == 3, len(shells)
assert len(pores) == 6, len(pores)
assert len(macs) == 3, len(macs)
assert len(fibers) == 3, len(fibers)
for nm in ("I 型肺泡细胞核", "II 型肺泡细胞", "毛细血管网", "肺泡管"):
    assert nm in main.objects, nm

for nm in ("表面活性物质层", "I 型肺泡细胞层", "融合基膜", "毛细血管内皮", "红细胞",
           "紧密连接", "基膜纤维", "内皮细胞核", "I 型细胞核"):
    assert nm in detail.objects, nm

# 肺泡壳加修改器后应为封闭流形（0 条非流形边）
dg = bpy.context.evaluated_depsgraph_get()
ob = bpy.data.objects["肺泡 1 · 半剖"].evaluated_get(dg)
me = ob.to_mesh()
bm = bmesh.new()
bm.from_mesh(me)
bad = sum(1 for e in bm.edges if not e.is_manifold)
print("alveolus 1 evaluated non-manifold edges:", bad, "faces:", len(bm.faces))
bm.free()
ob.to_mesh_clear()
assert bad == 0, bad

assert len(bpy.data.materials) == 15, len(bpy.data.materials)
print("PASS", len(main.objects), len(detail.objects))
