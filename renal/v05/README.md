# 肾小体与滤过屏障 · 教学模型 v05

`renal.blend`（4.3 MB）+ 4 张 1200×816 渲染图 + 单文件网页图谱 `index.html`（7.8 MB，图片内嵌 base64，离线可开）。Blender 5.2.5 LTS，Cycles，AgX Medium High Contrast。

## 网页图谱（index.html）

- 双击即可在浏览器打开，无外部依赖，四张视图：`#corpuscle` / `#tuft` / `#barrier` / `#slits` 可直接定位。
- 图上 23 个编号热区，位置由 Blender 相机投影 `pins_v05.py` 计算（不是手摆）：肾小体 7 个、血管球 5 个、滤过屏障 8 个、滤液侧 3 个。
- 点编号或右侧条目 → 右下说明框更新；「隐藏标注」可关掉热区；「放大原图」/点击图片开全屏弹窗；`←` `→` 切换视图。
- 重建：`python build_atlas_v05.py`（读 `pins.json` + 4 张 png 重打包 `index.html`）。

## 打开

- 直接双击 `renal.blend`，或在 Blender 里 文件 → 打开。
- 顶部「场景」下拉可切换两个场景：`01 肾小体 · Renal corpuscle` / `02 滤过屏障 · 局部展开`。
- 主场景集合：`01 肾小囊`、`02 尿极`、`03 血管极`、`03b 球旁器`、`04 系膜`、`05 肾小球·毛细血管`、`06 脏层·足细胞`、`01 · 摄影棚`。
  关掉 01、02 两个集合就是 `tuft.png` 的视角；关掉 05、06 可看被足细胞盖住的袢。
- 细部场景集合：`07 内皮`、`08 GBM 三层`、`09 足突交错`、`10 裂孔膜`、`02 · 摄影棚`。

## 尺度

1 unit = 25 µm（场景单位即实际 µm 的 1/25）。主要结构实测：

| 结构 | 模型 | 组织学参考 |
| --- | --- | --- |
| 肾小囊直径 | 198 µm | 150–250 µm |
| 近端小管外径 | 58 µm | 40–60 µm |
| 足细胞胞体 | 20 µm | 10–20 µm |
| 入球/出球小动脉 | 27 / 20 µm | 15–30 / 15–25 µm |
| 毛细血管袢管径 | 15 µm | 7–10 µm（教学略放大） |
| 有窗内皮窗孔 | 6–9 µm | 60–100 nm（放大示意） |
| GBM 总厚 | 14 µm | 0.3–0.35 µm（展开图放大） |

## 数量

主场景 283 对象（278 mesh + 相机 + 4 灯）、179,844 基础面；细部场景 15 对象、14,746 面；13 个材质（程序化三层 Noise→Bump + 色带 + 次表面，无外部贴图）。

- 15 条毛细血管袢 + 30 条吻合袢
- 105 个足细胞（胞体、核、4 条主突）+ 105 组足突
- 12 个系膜细胞、90 个壁层上皮核、2×150 根切缘纤维
- 每侧小动脉 5 个平滑肌核 + 4 个红细胞
- 球旁器：致密斑远端小管 + 18 个致密斑细胞 + 5 个球旁细胞 + 4 个球外系膜细胞
- 屏障：有窗内皮 126 窗、GBM 三层（疏松层-内 / 致密层 / 疏松层-外）、交错足突、裂孔膜桥

## 重建与验收

```powershell
$env:BLENDER_USER_RESOURCES='D:\hermeswork\kidney-3d-v2\blender\tools\blender_user'
& 'D:\hermeswork\kidney-3d-v2\blender\blender.cmd' -b --factory-startup --python-exit-code 1 `
  -P 'D:\hermeswork\blender_skill_test\build_renal_v05.py' -- 'D:/hermeswork/blender_skill_test/renal_v05/final' 1200
# 结构断言（在 720 demo 或 final 上都可以跑）
& '...\blender.cmd' -b --factory-startup --disable-autoexec '...\renal_v05\final\renal.blend' `
  --python-exit-code 1 -P 'D:\hermeswork\blender_skill_test\test_renal_v05.py'
```

断言内容：15 袢 / 105 足细胞 / 105 足突 / 30 吻合袢 / 4 个球旁器对象 / GBM 3 层 / 有窗内皮欧拉数 −125（=1−126）/ 13 材质 / 无外部贴图。

## 边界（教学示意，非测量）

- 绝对尺度按组织学典型值设定，但毛细血管管径、窗孔、GBM 厚度为看清层次而放大；
- 足细胞为拼合几何（胞体 + 主突 + 足突），未做体素融合；
- 球旁器为示意性补全（致密斑片段方位按解剖关系摆放，未做真实几何重建）；
- 不能用于测量、CFD 或临床判断。

参考：Duke 组织学 https://histology.oit.duke.edu/MBS/SysSci/SS-Urinary/SS-Urinary.html ；滤过屏障综述 https://pmc.ncbi.nlm.nih.gov/articles/PMC6115656/ ；足细胞 SEM https://pmc.ncbi.nlm.nih.gov/articles/PMC12203975/
