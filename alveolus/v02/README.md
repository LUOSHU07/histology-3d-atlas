# 肺泡 / 血-气屏障 · 教学模型 v02

`alveolus.blend`（约 2 MB）+ 4 张 1200×816 渲染 + 单文件图谱 `index.html`（6.8 MB）。Blender 5.2.5 LTS，Cycles，AgX Medium High Contrast。

v01（同目录上一级的 `final/`）是盲测第一版；v02 是追到肾小体 v05 标准（并超过）的重做版。

## 打开

- 双击 `index.html`（离线可用，`#alveolus` `#capillaries` `#barrier` `#layers` 可直达）。
- 或在 Blender 打开 `alveolus.blend`：顶部场景下拉切换 `01 肺泡囊 · Alveolar sac` / `02 血-气屏障 · 局部展开`。
- 主场景集合：`01 肺泡壁 · 半剖`、`02 I 型肺泡细胞核`、`03 II 型肺泡细胞`、`04 肺泡孔 · Kohn 孔`、`05 肺泡巨噬细胞`、`06 毛细血管网 · 袢与吻合`、`07 弹力纤维`、`08 胶原纤维`、`09 成纤维细胞`、`10 肺泡管 · 入口`、`01 · 摄影棚`。
- 细部场景集合：`11 表面活性物质层`、`12 I 型肺泡细胞层`、`13 融合基膜`、`14 毛细血管内皮`、`15 红细胞`、`02 · 摄影棚`。

## 尺度（1 unit = 25 µm）

| 结构 | 模型 | 组织学参考 |
| --- | --- | --- |
| 肺泡直径 | 7.35 units ≈ 184 µm | 200–500 µm（KenHub） |
| 肺泡孔直径 | 0.51 units ≈ 13 µm | 3–13 µm |
| II 型肺泡细胞 | 0.60 units ≈ 15 µm | 10–15 µm |
| 层板体 | 0.096 units ≈ 2.4 µm | 约 0.2–2 µm |
| 微绒毛 | 直径 0.032 units ≈ 0.8 µm | 亚微米（示意放大） |
| 肺泡巨噬细胞 | 0.76 units ≈ 19 µm | 15–25 µm |
| 成纤维细胞 | 长 0.84 units ≈ 21 µm | 10–30 µm |
| 毛细血管管径 | 0.20 units = 5 µm | 5–8 µm |
| 血-气屏障总厚 | 1.2 units ≈ 30 µm | 最薄处 0.2–0.4 µm（放大示意） |
| 肺泡壁壳厚 | 0.12 units = 3 µm | 含毛细血管壁，示意 |

## 数量（v02）

主场景 **301 对象（296 mesh + 相机 + 4 灯）、223,598 面（求值后）、11 集合**；细部场景 **38 对象（33 mesh）、35,222 面、6 集合**；**17 个**程序化材质（同 `color()`：三层 Noise→Bump + 色带 + 次表面，无外部贴图）。

主场景
- 3 个肺泡半剖（半径 3.6 units，壳 80×128 放样 + Solidify 0.12 + Bevel 0.03 + 噪声位移）
- 135 个 I 型肺泡细胞核（逐颗独立对象）
- 15 个 II 型肺泡细胞（每个含 8 个层板体、1 个核；每颗另配 16 根微绒毛对象，共 15 个微绒毛对象）
- 12 个肺泡孔（环）+ 12 个肺泡孔底（暗色孔底）
- 9 个肺泡巨噬细胞（10 个膜泡 + 8 条伪足）
- 24 条毛细血管袢（每肺泡 8 条，150 点 × 18 边，半径沿程起伏）、21 条吻合支、9 条环状吻合
- 18 个弹力纤维对象（108 段弧）、9 个胶原纤维对象（36 束）、12 个成纤维细胞
- 肺泡管 + 12 个肺泡管上皮核

细部场景（台阶式，层间距拉开）
- 表面活性物质层 + 110 个表面活性物质小泡
- I 型肺泡细胞层 + 5 个 I 型细胞核 + 140 个胞质小泡（caveolae）
- 融合基膜 + 120 根基膜纤维
- 毛细血管内皮 + 8 个内皮细胞核 + 5 条紧密连接
- 8 个红细胞

## 热区与图谱

`pins_alveolus_v02.py` 用 Blender 相机投影得到 29 个热区（7 / 6 / 11 / 5），`build_atlas_alveolus_v02.py` 打包成单文件 `index.html`；CDP 验证标签切换、热区点击、隐藏标注、放大对话框、←/→ 键全部通过。

## 重建与验收

```powershell
$B='D:\hermeswork\kidney-3d-v2\blender\blender.cmd'
$env:BLENDER_USER_RESOURCES='D:\hermeswork\kidney-3d-v2\blender\tools\blender_user'
$env:TMP='D:\hermeswork\kidney-3d-v2\blender\build\tmp'; $env:TEMP=$env:TMP
& $B -b --factory-startup --python-exit-code 1 -P 'D:\hermeswork\blind_test_alveolus\build_alveolus_v02.py' -- 'D:/hermeswork/blind_test_alveolus/final_v02' 1200
& $B -b --factory-startup --disable-autoexec 'D:/hermeswork/blind_test_alveolus/final_v02/alveolus.blend' --python-exit-code 1 -P 'D:\hermeswork\blind_test_alveolus\test_alveolus_v02.py'
& $B -b --factory-startup --python-exit-code 1 -P 'D:\hermeswork\blind_test_alveolus\pins_alveolus_v02.py'
python 'D:\hermeswork\blind_test_alveolus\build_atlas_alveolus_v02.py'
```

断言（`test_alveolus_v02.py`）：2 场景、6+11 集合、301/38 对象、135 I 核 / 15 II 细胞 / 15 微绒毛 / 12 孔 / 12 孔底 / 9 巨噬 / 24 袢 / 21 吻合支 / 9 环 / 18 弹力 / 9 胶原 / 12 成纤维、材质 17、主场景 >200k 面、肺泡壳求值后 0 非流形边（22,016 面）→ `alveolus 1 evaluated non-manifold edges: 0 faces: 22016`、`main polys 223598  detail polys 35222  objects 301/38`、`PASS 68 0`。

## 边界（教学示意，不可测量）

- 肺泡数（3）、毛细血管密度、各类细胞数目均简化；一处肺泡囊真实含 2–4 个肺泡，图中 3 个。
- 血-气屏障各层为看清而放大（约 100 倍），肺泡壁壳厚、微绒毛直径、小泡/穴尺寸同样放大；
- 肺泡孔以环 + 暗色孔底表示孔缘（不是布尔真穿孔）；肺泡管只做入口段（Ø 65 µm，小于真实 ~0.2–0.5 mm）；
- 表面活性物质小泡、胞质小泡、层板体等为示意元素，不代表真实数目/尺寸；
- 不能用于测量、CFD 或临床判断。

参考：Duke 组织学 Respiratory（https://histology.oit.duke.edu/MBS/SysSci/SS-Respiratory/SS-Respiratory.html）；Medcell 呼吸系统实验（https://www.medcell.org/tbl/histology_of_the_respiratory_system/reading.php）；血-气屏障综述 PMC7366783（https://pmc.ncbi.nlm.nih.gov/articles/PMC7366783/）；KenHub alveoli（https://www.kenhub.com/en/library/anatomy/alveoli）。
