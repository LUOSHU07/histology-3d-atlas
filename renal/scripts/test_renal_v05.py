"""在 Blender 后台重新打开 v05 工程，做结构与拓扑断言。"""
import bpy
import bmesh

scenes = sorted(bpy.data.scenes, key=lambda s: s.name)
assert len(scenes) == 2, len(scenes)
main, detail = scenes
assert main.camera and detail.camera
assert all(not c.hide_render for c in main.collection.children)

loops = [o for o in main.objects if o.name.startswith("毛细血管袢")]
pods = [o for o in main.objects if o.name.startswith("足细胞 ")]
feet = [o for o in main.objects if o.name.startswith("足突 ")]
bridges = [o for o in main.objects if o.name.startswith("分支吻合袢")]
assert len(loops) == 15, len(loops)
assert len(pods) == 105, len(pods)
assert len(feet) == 105, len(feet)
assert len(bridges) == 30, len(bridges)

# 球旁器（v05 新增）
for nm in ("致密斑 · 远端小管", "致密斑细胞", "球旁细胞", "球外系膜细胞"):
    assert nm in main.objects, nm

# GBM 三层（v05 新增）
slabs = [o for o in detail.objects if o.name.startswith("基膜 · ")]
assert len(slabs) == 3, len(slabs)

# 有窗内皮：126 个窗格 → 单连通带 126 个洞 → 欧拉示性数 1 - 126
endo = detail.objects["有窗内皮"]
bm = bmesh.new()
bm.from_mesh(endo.data)
chi = len(bm.verts) - len(bm.edges) + len(bm.faces)
print("endo V/E/F:", len(bm.verts), len(bm.edges), len(bm.faces), "chi:", chi)
assert chi == 1 - 126, chi
bm.free()

assert len(bpy.data.materials) == 13
assert not any(im.source == "FILE" and not im.packed_file for im in bpy.data.images)
print("PASS", len(main.objects), len(detail.objects))
