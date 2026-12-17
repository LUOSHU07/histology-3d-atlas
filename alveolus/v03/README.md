# 肺泡 / 血-气屏障 · 教学模型 v03

`alveolus.blend`（35 MB）+ 4 张 **1440×979** 渲染 + 单文件图谱 `index.html`（9.6 MB）。Blender 5.2.5 LTS，Cycles 20 spp，AgX Medium High Contrast。

v03 = 追平 Codex `renal_organic v2` 的密度与画面量级（同题对照见 docs），并比 v02 更进一步：肺泡壁被 I 型细胞边界铺成“铺路石”，毛细血管上加了内皮核与周细胞，屏障场景补了糖萼、细胞边界、II 型细胞局部与更多纤维。

## 打开

- 双击 `index.html`（离线可用，`#alveolus` `#capillaries` `#barrier` `#layers` 直达视图）。
- 或在 Blender 打开 `alveolus.blend`，顶部场景下拉切换 `01 肺泡囊 · Alveolar sac` / `02 血-气屏障 · 局部展开`。
- 主场景 15 个集合：`01 肺泡壁 · 半剖`、`02 I 型肺泡细胞核`、`03 I 型肺泡细胞边界`、`04 II 型肺泡细胞`、`05 肺泡孔 · Kohn 孔`、`06 肺泡巨噬细胞`、`07 I 型细胞小凹`、`08 毛细血管网 · 袢与吻合`、`09 毛细血管内皮核`、`10 周细胞`、`11 弹力纤维`、`12 胶原纤维`、`13 成纤维细胞`、`14 肺泡管 · 入口`、`01 · 摄影棚`。
- 细部场景 6 个集合：`15 表面活性物质层`、`16 I 型肺泡细胞层`、`17 融合基膜`、`18 毛细血管内皮`、`19 红细胞`、`02 · 摄影棚`。

## 尺度（1 unit = 25 µm）

| 结构 | 模型 | 组织学参考 |
| --- | --- | --- |
| 肺泡直径 | 7.35 units ≈ 184 µm | 200–500 µm（KenHub） |
| I 型细胞铺路石格 | 约 1.0–1.3 units ≈ 25–32 µm | I 型细胞扁平、铺展（真实更大，示意） |
| 肺泡孔直径 | 0.51 units ≈ 13 µm | 3–13 µm |
| II 型肺泡细胞 | 0.60 units ≈ 15 µm | 10–15 µm |
| 层板体 | 0.096 units ≈ 2.4 µm | 约 0.2–2 µm |
| 肺泡巨噬细胞 | 0.76 units ≈ 19 µm | 15–25 µm |
| 成纤维细胞 | 长 0.84 units ≈ 21 µm | 10–30 µm |
| 毛细血管管径 | 0.20 units = 5 µm | 5–8 µm |
| 内皮核（毛细血管） | 长 0.23 units ≈ 6 µm | 内皮核长轴 5–10 µm |
| 周细胞 | 长 0.40 units ≈ 10 µm | 10–20 µm |
| 血-气屏障总厚 | 1.2 units ≈ 30 µm | 最薄 0.2–0.4 µm（放大示意） |
| 肺泡壁壳厚 | 0.12 units = 3 µm | 含毛细血管壁，示意 |

## 数量（v03）

主场景 **697 对象（692 mesh + 相机 + 4 灯）、基础面 1,204,314 / 求值面 2,042,953、15 集合**；
细部场景 **69 对象（64 mesh）、基础面 207,994 / 求值面 214,114、6 集合**；
**20 个**程序化材质（v02 的 17 + I 型细胞边界、周细胞、糖萼；大尺度色斑×粗糙度起伏 + 三层 Noise→Bump + 次表面）。

主场景
- 3 个肺泡半剖（半径 3.6 units；放样 320×620，Solidify 0.12 + Bevel 0.03 + 双尺度噪声位移）
- 180 个 I 型核（每格一颗，60/肺泡）；3 个 I 型细胞边界对象（6 行 ×10 列/肺泡）
- 21 个 II 型细胞（每颗 10 层板体 + 1 核）+ 21 个微绒毛对象（20 根/颗）
- 15 个肺泡孔（环）+ 15 个孔底（暗色）；9 个巨噬细胞（16 膜泡 + 12 伪足）
- 3 个 I 型细胞小凹对象（腔面 250 个/肺泡）
- 48 条毛细血管袢（16/肺泡，230 点×24 边）、45 条吻合支（15/肺泡）、15 条环状吻合（5/肺泡）
- 192 个毛细血管内皮核（4/袢）、48 个周细胞（1/袢）
- 30 个弹力纤维对象（10/肺泡 ×6 段 = 180 段）、24 个胶原纤维对象（8/肺泡 ×4 束 = 96 束）、18 个成纤维细胞
- 肺泡管 + 18 个肺泡管上皮核

细部场景（台阶式，层间距拉开）
- 表面活性物质层 + 220 个表面活性物质小泡
- I 型肺泡细胞层 + 300 个胞质小泡 + 8 个 I 型细胞核
- 融合基膜 + 520 根基膜纤维
- 毛细血管内皮 + 12 个内皮细胞核 + 9 条紧密连接 + 11 条内皮细胞边界 + 糖萼（200 根细丝）
- 16 个红细胞

## 热区与图谱

`pins_alveolus_v03.py` 用 Blender 相机投影（1440×979）得到 **36 个热区（9 / 9 / 13 / 5）**；`build_atlas_alveolus_v03.py` 打包成单文件 `index.html`（按 pins 的 w/h 归一化）；CDP 验证标签切换、热区点击、隐藏标注、放大对话框、←/→ 键全部通过。

## 重建与验收

```powershell
$B='D:\hermeswork\kidney-3d-v2\blender\blender.cmd'
$env:BLENDER_USER_RESOURCES='D:\hermeswork\kidney-3d-v2\blender\tools\blender_user'
$env:TMP='D:\hermeswork\kidney-3d-v2\blender\build\tmp'; $env:TEMP=$env:TMP
& $B -b --factory-startup --python-exit-code 1 -P 'D:\hermeswork\blind_test_alveolus\build_alveolus_v03.py' -- 'D:/hermeswork/blind_test_alveolus/final_v03' 1440
& $B -b --factory-startup --disable-autoexec 'D:/hermeswork/blind_test_alveolus/final_v03/alveolus.blend' --python-exit-code 1 -P 'D:\hermeswork\blind_test_alveolus\test_alveolus_v03.py'
& $B -b --factory-startup --python-exit-code 1 -P 'D:\hermeswork\blind_test_alveolus\pins_alveolus_v03.py'
python 'D:\hermeswork\blind_test_alveolus\build_atlas_alveolus_v03.py'
```

断言（`test_alveolus_v03.py`，81 项）：2 场景、6+15 集合、697/69 对象、180 I 核 / 3 边界 / 21 II 细胞 / 21 微绒毛 / 15 孔 / 15 孔底 / 9 巨噬 / 3 小凹 / 48 袢 / 45 吻合支 / 15 环 / 192 内皮核 / 48 周细胞 / 30 弹力 / 24 胶原 / 18 成纤维、20 材质、主场景 >1.2M 面、细部 >200k 面、肺泡壳求值后 0 非流形边 →
`alveolus 1 evaluated non-manifold edges: 0 faces: 474824`、`main polys 2042953  detail polys 214114  objects 697/69`、`PASS 81 0`。

## 边界（教学示意，不可测量）

- 肺泡数（3）、毛细血管密度、各类细胞数目均简化；肺泡囊真实含 2–4 个肺泡；
- I 型细胞铺路石格 25–32 µm，小于真实 I 型细胞铺展面积（示意，便于看清细胞边界）；
- 血-气屏障各层为看清而放大（约 100 倍），肺泡壁壳厚、微绒毛、小泡/小凹尺寸同样放大；
- 肺泡孔 = 环 + 暗色孔底（不是布尔真穿孔）；肺泡管只做入口段（Ø 65 µm，小于真实 ~0.2–0.5 mm）；
- 表面活性物质小泡、胞质小泡、层板体、内皮核、周细胞等为示意元素，不代表真实数目/尺寸；
- 不能用于测量、CFD 或临床判断。

参考：Duke 组织学 Respiratory（https://histology.oit.duke.edu/MBS/SysSci/SS-Respiratory/SS-Respiratory.html）；Medcell 呼吸系统实验（https://www.medcell.org/tbl/histology_of_the_respiratory_system/reading.php）；血-气屏障综述 PMC7366783（https://pmc.ncbi.nlm.nih.gov/articles/PMC7366783/）；KenHub alveoli（https://www.kenhub.com/en/library/anatomy/alveoli）。
