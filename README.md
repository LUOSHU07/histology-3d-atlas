# 肾小体 / 肺泡 三维教学模型（Blender 程序化建模 + 交互图谱）

两套用于组织学教学的三维模型：**肾小体 + 滤过屏障（v06，融合版）** 与 **肺泡 + 血‑气屏障（v05，追平版）**。
全部几何由 `bpy` 脚本程序化生成（无外部贴图、无外部模型），每套包含：2–3 个 Blender 场景、4–5 张渲染（1200×816 起；v03/v04/v05/v06 为 1440×979）、单文件交互图谱（`index.html`，离线可用）、尺度台账、断言脚本与过程文档。

- 肾小体 v06（融合版）：主场景 **621 对象 / 1,237,903 面（求值）**，细部 610 对象 / 372,732 面，18 材质，602 条曲线对象，32 个图谱热区
- 肺泡 v05（最新，追平版）：3 场景，主场景 **2407 对象 / 510,641 面（求值）**，细部 1158 / 266,274 与 174 / 117,123，23 材质，2995 条曲线对象，44 个图谱热区
- 肺泡 v04（前作，融合版）：主场景 **1539 对象 / 2,074,230 面（求值）**，细部 812 对象 / 227,018 面，22 材质，1656 条曲线对象，40 个图谱热区
- 肺泡 v03（前作）：主场景 **697 对象 / 2,042,953 面（求值）**，细部 69 对象 / 214,114 面，20 材质，36 个图谱热区
- 肺泡 v02：主场景 **301 对象 / 223,598 面**，细部 38 对象 / 35,222 面，17 材质，29 个图谱热区
- 肾小体 v05（前作，结构齐全但无有机密度）：主场景 **283 对象 / 179,844 面**，细部 15 对象 / 14,746 面，13 材质，23 个图谱热区

## 有图有真相

### 肾小体 v06 · 融合版（最新，2026-12-17）

![肾小体半剖 v06](renal/v06/corpuscle.png)

![血管球斜观 v06](renal/v06/tuft.png)

![球旁器特写 v06](renal/v06/jga.png)

![滤过屏障 v06](renal/v06/barrier.png)

![滤液侧仰视 v06](renal/v06/slits.png)

图谱页截图（v06，32 热区）：

![图谱页 v06](renal/v06/preview_corpuscle.png)

### 肺泡 v05 · 追平版（最新，2026-12-18）

![肺泡囊 · 连续肺泡隔 v05](alveolus/v05/alveoli.png)

![隔内毛细血管丛 v05](alveolus/v05/capillaries.png)

![血气屏障 · 纵切的连续毛细血管 v05](alveolus/v05/barrier.png)

![血气屏障 · 分层剖面 v05](alveolus/v05/layers.png)

图谱页截图（v05，44 热区）：

![图谱页 v05](alveolus/v05/preview_alveoli.png)

### 肺泡 v04 · 融合版（2026-12-17）

![肺泡囊 · 腔内视角 v04](alveolus/v04/alveolus.png)

![毛细血管网 · 外面观 v04](alveolus/v04/capillaries.png)

![血-气屏障 · 局部展开 v04](alveolus/v04/barrier.png)

![血-气屏障 · 层序 v04](alveolus/v04/layers.png)

图谱页截图（v04，40 热区）：

![图谱页 v04](alveolus/v04/preview_barrier.png)

### 肺泡 v03（2026-12-17）

![肺泡囊 · 腔内视角 v03](alveolus/v03/alveolus.png)

![毛细血管网 · 外面观 v03](alveolus/v03/capillaries.png)

![血-气屏障 · 局部展开 v03](alveolus/v03/barrier.png)

![血-气屏障 · 层序 v03](alveolus/v03/layers.png)

图谱页截图（v03，36 热区）：

![图谱页 v03](alveolus/v03/preview_alveolus.png)

### 肺泡 v02

![肺泡囊 · 腔内视角](alveolus/v02/alveolus.png)

![毛细血管网 · 外面观](alveolus/v02/capillaries.png)

![血-气屏障 · 局部展开](alveolus/v02/barrier.png)

![血-气屏障 · 层序](alveolus/v02/layers.png)

图谱页截图：

![图谱页](alveolus/v02/preview_barrier.png)

### 肾小体 v05（对照 / 前作）

![肾小体半剖](renal/v05/corpuscle.png)

![血管球斜观](renal/v05/tuft.png)

![滤过屏障 · 局部展开](renal/v05/barrier.png)

![滤液侧仰视](renal/v05/slits.png)

### 盲测 v01（第一版，保留作对照）

![肺泡 v01](alveolus/v01/alveolus.png)

## 数据对照（同一口径：求值后）

| 指标 | 肾小体 v06 | 肺泡 v05 | 肺泡 v04 | 肾小体 v05 | 肺泡 v01 | 肺泡 v02 | 肺泡 v03 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 主场景对象（mesh / curve） | **621（592 / 24）** | **2407（649 / 1753）** | **1539（634 / 900）** | 283（278） | 24（19） | 301（296） | 697（692） |
| 主场景面数（求值后） | **1,237,903** | **510,641** | **2,074,230** | 220,757 | 37,350 | 223,598 | 2,042,953 |
| 主场景基础面数（仅 mesh） | **1,182,520** | **232,313** | **1,072,640** | 179,844 | 37,350 | 185,016 | 1,204,314 |
| 细部对象 / 面数（求值） | **610 / 372,732** | **1158 / 266,274 + 174 / 117,123** | **812 / 227,018** | 15 / 49,748 | 14 / 5,510 | 38 / 35,222 | 69 / 214,114 |
| 材质 | **18** | **23** | **22** | 13 | 15 | 17 | 20 |
| 渲染 | **1440×979** | **1440×979** | **1440×979** | 1200×816 | 1200×816 | 1200×816 | 1440×979 |
| 断言 | **PASS 70 0** | **PASS 160 0** | **PASS 110 0** | PASS 283 15 | PASS 24 14 | PASS 68 0 | PASS 81 0 |
| 图谱热区 | **32** | **44** | **40** | 23 | 21 | 29 | 36 |

> 肺泡 v04 / v05 的「基础面」只统计 mesh（曲线控制笼不计入），渲染面数以**求值面**为准；曲线对象共 1656（v04）/ 2995（v05）个。v05 为 3 场景（主 + 纵切屏障 + 分层剖面）。

## 与 Codex（renal_organic v2）的同题对照

![Codex vs Hermes](docs/compare_codex_vs_hermes_renal.png)

**肾小体 v06（融合版）**：几何按 Codex `renal_organic v2` 的有机逻辑重写（105 颗体素融合足细胞 591,796 面、198 窗真网格、602 条 Bezier 曲线），并补上 Codex 没有的结构（球旁器 50 致密斑细胞 + 8 球旁细胞 + 8 球外系膜细胞、30 条吻合袢、GBM 三层）；实测 621 对象 / 基础 1,182,520 / 求值 1,237,903 面 / 18 材质 / 5 视图 / 32 热区 / PASS 70 0，主场景已在对象、基础面、求值面三项上超过 Codex。

![Codex v2 vs v05 vs v06](docs/compare_renal_codex_v05_v06.png)

**肺泡 v04（融合版）**：同一套 Codex 有机逻辑用在肺泡——细结构逐根成 1656 条 Bezier 曲线（I 型细胞边界 204、微绒毛 420、弹力 180、胶原 96、基膜纤维 520、糖萼 200 等）、9 个巨噬细胞胞体做体素融合（voxel 0.030 + SMOOTH）、15 个肺泡孔改成壳上真穿孔（Solidify 孔壁，每壳 6 个边界环）、细部新增剖面 II 型细胞（7 层板体 + 核 + 16 微绒毛），并补上 Club 细胞 8 与肥大细胞 9；实测 1539 对象 / 求值 2,074,230 面 / 22 材质 / 40 热区 / PASS 110 0。

![肺泡 v03 vs v04](docs/compare_alveolus_v03_v04.png)

**肺泡 v05（追平版）**：采用同日 Codex 肺泡（`microatlas/lung.py`，2026-12-18）的架构——六角密排 7 肺泡、共享入口缘的连续隔面、隔内 4 环 + 42 吻合支血管丛、纵切波浪管 + 阶梯层缘的屏障、分层波浪片层 + 剖面 II 型细胞（同种子 41/19，几何独立重写）——并保留 v04 的全部结构：真肺泡孔 12、铺路石 391 核 / 451 边界、体素融合巨噬细胞 9 + 108 丝状伪足、168 弹力纤维 / 98 胶原纤维 / 18 成纤维细胞、肥大细胞 9、Club 细胞 8、I 型小凹；纵切片上的糖萼 200 / 紧密连接 9 / 内皮边界 11 / 基膜纤维 520 / 层板体 10 / 微绒毛 380 全部逐根曲线，红细胞改为双凹圆盘；另补 60 条跨隔吻合支把 7 个肺泡各自的血管丛连成一片。实测 3 场景 / 3739 对象 / 2995 曲线 / 23 材质 / 求值面 510,641 + 266,274 + 117,123 / 8.5 MB / 44 热区 / PASS 160 0；Codex 肺泡同口径为 3 场景 / 954 对象 / 731 曲线 / 15 材质 / 求值 326,736 + 76,546 + 121,501 / 2.84 MB。**已知简化**：Codex 的 `pocket` 参数化使相邻肺泡只在入口缘贴合（深部壁面彼此分开），v05 只在入口缘合并顶点（430 个），不是真正的共享平面隔；孔开在本侧壁上、孔后是两肺泡壁之间的间隙。主场景尺度 1 unit = 50 µm、场景 02/03 为 1 unit = 3.4 µm，逐项台账见 `alveolus/v05/README.md`。

![Codex vs v04 vs v05](docs/compare_alveolus_codex_v04_v05.png)

同一脚本在 Blender 5.2.5 重开实测：Codex 主场景 498 对象（469 mesh + 24 curve）、基础 1,159,394 / 求值 1,208,113 面、细部 593 对象（568 curve）、592 个曲线对象、12 材质、文件 29.55 MB；Hermes 肾小体 v05 为 283 对象 / 220,757 面 / 4.12 MB；肺泡 v02 为 301 对象 / 223,598 面；**肺泡 v03 为 697 对象 / 基础 1,204,314 / 求值 2,042,953 面 / 20 材质 / 36 热区**（对象、基础/求值面、材质均超过 Codex；细部对象 69 vs 593 仍少，因为 Codex 用 592 条独立曲线而 v03 全为合并 mesh）。逐项与结论见 [docs/Codex与Hermes对比_肾小体v05_肺泡v02.md](docs/Codex与Hermes对比_肾小体v05_肺泡v02.md)、[docs/肺泡模型v03_追平Codex记录.md](docs/肺泡模型v03_追平Codex记录.md) 、[docs/肾小体模型v06_融合版记录.md](docs/肾小体模型v06_融合版记录.md)、[docs/肺泡模型v04_融合版记录.md](docs/肺泡模型v04_融合版记录.md) 与 [docs/肺泡模型v05_追平记录.md](docs/肺泡模型v05_追平记录.md)。

![肺泡 v01 → v02 → v03](docs/compare_alveolus_v01_v02_v03.png)

## 目录结构

```
alveolus/
  v05/        alveolus.blend, 4 张 1440×979 渲染（alveoli/capillaries/barrier/layers）, index.html, pins.json, README.md, preview_*.png
  v04/        alveolus.blend, 4 张 1440×979 渲染, index.html, pins.json, README.md, preview_*.png
  v03/        alveolus.blend, 4 张 1440×979 渲染, index.html, pins.json, README.md, preview_*.png
  v02/        alveolus.blend, 4 张渲染, index.html, pins.json, README.md, preview_*.png
  v01/        盲测第一版（同结构）
  scripts/    build_alveolus_v01.py … v05.py, test_*.py, pins_*.py, build_atlas_*.py
renal/
  v06/        renal.blend, 5 张 1440×979 渲染（含 jga）, index.html, pins.json, README.md, preview_*.png
  v05/        renal.blend, 4 张渲染, index.html, pins.json, README.md, preview_*.png
  scripts/    build_renal_v05.py / v06.py, test_renal_*.py, pins_*.py, build_atlas_*.py
docs/
  肺泡模型v05_追平记录.md         采用 Codex 肺泡架构并保留 v04 结构清单（含 Codex / v04 / v05 三方对比图）
  肺泡模型v04_融合版记录.md      Codex 有机逻辑用在肺泡：曲线细结构、体素巨噬细胞、真肺泡孔、剖面 II 型细胞（含 v03→v04 对比图）
  肾小体模型v06_融合版记录.md      按 Codex 有机逻辑重写并补齐球旁器/吻合袢/GBM 三层（含三方对比图）
  肺泡模型v03_追平Codex记录.md      v03 追平 Codex 的实测对照与改法（含 v01→v03 对比图）
  肺泡模型v02追赶与流程总结.md      v01→v02 的七步流程、踩坑与规则沉淀
  肺泡血-气屏障盲测记录.md          换器官盲测：协议、参考数字、判定
  肾小体模型搭建流程.md              肾小体 v05 的八步流程
  肾小体模型v05最终记录.md
  肾小体模型v04完善与超越评估.md
  肾小球建模方法对比_Codex_vs_Hermes.md
```

## 打开方式

- **图谱**：双击任一 `index.html`（离线单文件；肾小体 v06 有 `#corpuscle` / `#tuft` / `#jga` / `#barrier` / `#slits`，肺泡 v05 有 `#alveoli` / `#capillaries` / `#barrier` / `#layers`，肺泡 v03 / v04 有 `#alveolus` / `#capillaries` / `#barrier` / `#layers`）。
- **Blender**：打开 `alveolus.blend` 或 `renal.blend`，顶部「场景」下拉切换场景（v05 为 01 肺泡囊 · 肺泡隔 / 02 血气屏障 · 毛细血管纵切 / 03 血气屏障 · 分层剖面）；
  小键盘 `0` 进入渲染相机视角；右上角大纲里按集合逐层开关（如 v05 隐藏 `01 肺泡隔 · 蜂窝共享壁` 等 13 个集合即得毛细血管视角）。

## 复现

需要 Blender 5.2.5 LTS（Windows）。脚本可传入输出目录与宽度；`720` 用于查结构（~20 s/版），`1200` 为定稿。

```powershell
# 肺泡 v05（追平版，1440）
& blender -b --factory-startup --python-exit-code 1 -P alveolus/scripts/build_alveolus_v05.py -- <outdir> 1440
& blender -b --factory-startup --disable-autoexec <outdir>/alveolus.blend --python-exit-code 1 -P alveolus/scripts/test_alveolus_v05.py
& blender -b --factory-startup --python-exit-code 1 -P alveolus/scripts/pins_alveolus_v05.py
python alveolus/scripts/build_atlas_alveolus_v05.py

# 肺泡 v04（融合版，1440）
& blender -b --factory-startup --python-exit-code 1 -P alveolus/scripts/build_alveolus_v04.py -- <outdir> 1440
& blender -b --factory-startup --disable-autoexec <outdir>/alveolus.blend --python-exit-code 1 -P alveolus/scripts/test_alveolus_v04.py
& blender -b --factory-startup --python-exit-code 1 -P alveolus/scripts/pins_alveolus_v04.py
python alveolus/scripts/build_atlas_alveolus_v04.py

# 肾小体 v06（融合版，1440）
& blender -b --factory-startup --python-exit-code 1 -P renal/scripts/build_renal_v06.py -- <outdir> 1440
& blender -b --factory-startup --disable-autoexec <outdir>/renal.blend --python-exit-code 1 -P renal/scripts/test_renal_v06.py
& blender -b --factory-startup --python-exit-code 1 -P renal/scripts/pins_renal_v06.py
python renal/scripts/build_atlas_renal_v06.py

# 肺泡 v03（1440）
& blender -b --factory-startup --python-exit-code 1 -P alveolus/scripts/build_alveolus_v03.py -- <outdir> 1440
& blender -b --factory-startup --disable-autoexec <outdir>/alveolus.blend --python-exit-code 1 -P alveolus/scripts/test_alveolus_v03.py
& blender -b --factory-startup --python-exit-code 1 -P alveolus/scripts/pins_alveolus_v03.py
python alveolus/scripts/build_atlas_alveolus_v03.py

# 肺泡 v02
& blender -b --factory-startup --python-exit-code 1 -P alveolus/scripts/build_alveolus_v02.py -- <outdir> 1200
& blender -b --factory-startup --disable-autoexec <outdir>/alveolus.blend --python-exit-code 1 -P alveolus/scripts/test_alveolus_v02.py
& blender -b --factory-startup --python-exit-code 1 -P alveolus/scripts/pins_alveolus_v02.py
python alveolus/scripts/build_atlas_alveolus_v02.py

# 肾小体 v05
& blender -b --factory-startup --python-exit-code 1 -P renal/scripts/build_renal_v05.py -- <outdir> 1200
& blender -b --factory-startup --disable-autoexec <outdir>/renal.blend --python-exit-code 1 -P renal/scripts/test_renal_v05.py
& blender -b --factory-startup --python-exit-code 1 -P renal/scripts/pins_v05.py
python renal/scripts/build_atlas_v05.py
```

> 脚本里的路径是作者本机绝对路径（`D:/hermeswork/...`），换机时把 `BLEND` / `OUT` / `BASE` 改成自己的路径即可。

## 共同设定

- 尺度：肾小体与肺泡 v01–v04 为 **1 unit = 25 µm**；肺泡 v05 主场景为 **1 unit = 50 µm**（由肺泡开口与毛细血管定标）、场景 02/03 为 **1 unit = 3.4 µm**（由红细胞 Ø 2.1 unit ≈ 7.1 µm 定标）；各 `README.md` 里列了逐项尺度台账（模型值 vs 组织学参考）。
- 渲染：Cycles，AgX Medium High Contrast，深色世界，4 盏面光；1200×816 16 spp（肾小体 v05、肺泡 v02）或 1440×979 20 spp（肺泡 v03 / v04 / v05、肾小体 v06）。
- 材质：全程序化（Position → 3 层 Noise → Bump 链 + ColorRamp + 次表面散射；v03 起加大尺度色斑与粗糙度起伏，v04/v05/v06 沿用；v05 为 23 种）。
- 有机逻辑（v06 / v04 / v05）：细结构逐根 Bezier 曲线对象、细胞级对象、体素融合、真孔网格；v05 另采用 Codex 肺泡的连续入口隔、隔内血管丛与纵切/分层屏障。
- 边界：**教学示意，不可用于测量 / CFD / 临床**。数量、间距、层厚经过放大或简化（详见各 `README.md` 的「边界」）。
- 组织学参考：Duke Histology（Urinary / Respiratory）、Medcell、KenHub、PMC 综述（PMC6115656 滤过屏障、PMC7366783 血‑气屏障）。

## 致谢与来源

模型、脚本与文档由本机 AI 智能体（Hermes）在 Blender 5.2.5 上完成；肾小体 v05 的形象参照来自同机 Codex 的 `renal_organic` 版本（对比见 `docs/肾小球建模方法对比_Codex_vs_Hermes.md`），v06 与肺泡 v04 的几何逻辑直接采用 Codex `renal_organic v2` 的有机做法并在此基础上补齐结构；肺泡 v05 的架构（连续入口隔、隔内血管丛、纵切毛细血管、分层片层）采用同机 Codex 的 `microatlas/lung.py`（2026-12-18），几何独立重写并保留 v04 全部结构清单。
