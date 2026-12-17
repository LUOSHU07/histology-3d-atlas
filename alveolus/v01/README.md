# 肺泡 / 血-气屏障 · 教学模型（盲测 v01）

`alveolus.blend`（1.2 MB）+ 4 张 1200×816 渲染 + 单文件图谱 `index.html`（6.6 MB）。Blender 5.2.5 LTS，Cycles，AgX Medium High Contrast。

## 打开

- 双击 `index.html`（离线可用，`#alveolus` `#capillaries` `#barrier` `#layers` 可直达）。
- 或在 Blender 打开 `alveolus.blend`：顶部场景下拉切换 `01 肺泡囊 · Alveolar sac` / `02 血-气屏障 · 局部展开`。
- 主场景集合：`01 肺泡壁`、`02 肺泡孔`、`03 肺泡巨噬细胞`、`04 毛细血管网`、`05 弹力纤维`、`06 肺泡管`、`01 · 摄影棚`。
- 细部场景集合：`07 表面活性物质层`、`08 I 型肺泡细胞层`、`09 融合基膜`、`10 毛细血管内皮`、`11 红细胞`、`02 · 摄影棚`。

## 尺度（1 unit = 25 µm）

| 结构 | 模型 | 组织学参考 |
| --- | --- | --- |
| 肺泡直径 | 7.35 units ≈ 184 µm | 200–500 µm（KenHub） |
| 肺泡孔直径 | 0.51 units ≈ 13 µm | 3–13 µm |
| II 型肺泡细胞 | 0.60 units ≈ 15 µm | 10–15 µm |
| 肺泡巨噬细胞 | 0.70 units ≈ 18 µm | 15–25 µm |
| 毛细血管管径 | 0.20 units = 5 µm | 5–8 µm |
| 血-气屏障总厚 | 1.2 units ≈ 30 µm | 最薄处 0.2–0.4 µm（放大示意） |
| 肺泡壁壳厚 | 0.12 units = 3 µm | 含毛细血管壁，示意 |

## 数量

主场景 24 对象（19 mesh + 相机 + 4 灯）、37,350 面；细部场景 14 对象（9 mesh + 相机 + 4 灯）、5,510 面；15 个程序化材质（同 `color()` 三层 Noise→Bump + 色带 + 次表面，无外部贴图）。

- 3 个肺泡半剖（半径 3.6 units）、1 段肺泡管
- 48 个 I 型肺泡细胞核、9 个 II 型肺泡细胞（3/肺泡）、6 个肺泡孔、3 个肺泡巨噬细胞
- 毛细血管网 30 条路径（每肺泡 6 环 + 4 纵弧）、弹力纤维 36 段
- 屏障：表面活性物质层、I 型肺泡细胞层（3 核）、融合基膜（60 根纤维）、毛细血管内皮（4 核 + 3 条紧密连接）、6 个红细胞

## 重建与验收

```powershell
$B='D:\hermeswork\kidney-3d-v2\blender\blender.cmd'
$env:BLENDER_USER_RESOURCES='D:\hermeswork\kidney-3d-v2\blender\tools\blender_user'
$env:TMP='D:\hermeswork\kidney-3d-v2\blender\build\tmp'; $env:TEMP=$env:TMP
& $B -b --factory-startup --python-exit-code 1 -P 'D:\hermeswork\blind_test_alveolus\build_alveolus_v01.py' -- 'D:/hermeswork/blind_test_alveolus/final' 1200
& $B -b --factory-startup --disable-autoexec 'D:/hermeswork/blind_test_alveolus/final/alveolus.blend' --python-exit-code 1 -P 'D:\hermeswork\blind_test_alveolus\test_alveolus_v01.py'
& $B -b --factory-startup --python-exit-code 1 -P 'D:\hermeswork\blind_test_alveolus\pins_alveolus.py'
python 'D:\hermeswork\blind_test_alveolus\build_atlas_alveolus.py'
```

断言脚本：3 个肺泡壳 / 6 个肺泡孔 / 3 个巨噬细胞 / 3 个弹力纤维对象 / 4 个主场景对象名 / 9 个细部对象名 / 肺泡壳求值后 0 条非流形边 / 15 个材质 → `PASS 24 14`。

## 边界

- 教学示意：肺泡数（3）、毛细血管密度、各类细胞数目均简化；
- 血-气屏障各层为了看清而放大（约 100 倍），肺泡壁壳厚也经过放大；
- 肺泡孔以环状管表示孔缘，并非真实穿孔网格；肺泡管只做了入口段（Ø 65 µm，小于真实 ~0.2–0.5 mm）；
- 不能用于测量、CFD、临床判断。

参考：Duke 组织学 Respiratory（https://histology.oit.duke.edu/MBS/SysSci/SS-Respiratory/SS-Respiratory.html）；Medcell 呼吸系统实验（https://www.medcell.org/tbl/histology_of_the_respiratory_system/reading.php）；血-气屏障综述 PMC7366783（https://pmc.ncbi.nlm.nih.gov/articles/PMC7366783/）；KenHub alveoli（https://www.kenhub.com/en/library/anatomy/alveoli）。
