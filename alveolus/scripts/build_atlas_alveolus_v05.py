"""把 pins.json + 四张渲染图打包成自包含的 index.html（base64 嵌入，单文件可离线打开）。"""
import base64
import json
from pathlib import Path

BASE = Path(r"D:/hermeswork/alveolus_v05/final")
pins = json.loads((BASE / "pins.json").read_text(encoding="utf-8"))

META = {
    "alveoli": ("肺泡囊 · 连续肺泡隔（腔内视角）",
                "7 个六角密排的肺泡共用一张连续隔面（162 点 × 56 环逐格生成、交界顶点合并），"
                "开口缘 30 段入口环；隔面上 12 个真肺泡孔（删面开孔 + 孔缘环）贯穿相邻肺泡间隙。"
                "I 型细胞铺路石：391 颗扁核 + 451 条边界曲线；21 颗 II 型细胞各带 10 个层板体与 24 根微绒毛曲线；"
                "9 颗巨噬细胞体素融合 + 108 根丝状伪足；隔内 4 环 + 42 吻合支 + 60 条跨隔吻合支的毛细血管丛、112 颗内皮核、"
                "56 颗周细胞；168 根弹力纤维、98 根胶原纤维、18 颗成纤维细胞、9 颗肥大细胞、8 颗 Club 细胞。"),
    "capillaries": ("隔内毛细血管丛（隐去隔与细胞）",
                    "只留血管丛：每个肺泡 4 条隔内血管环（28 条闭合曲线）+ 42 条吻合支（294 条）+ 60 条跨隔吻合支"
                    "（相邻肺泡之间的短桥），管径 0.050 unit ≈ 3 µm（Ø 约 6 µm）；环上 112 颗内皮核随血管弯曲，"
                    "56 颗周细胞贴壁包裹。真实毛细血管是隔内的片状网，这里用环 + 吻合支近似。"),
    "barrier": ("血气屏障 · 纵切的连续毛细血管",
                "纵切掉面向观察者的一半管壁后看到的管腔内面：连续内皮（5 颗核、9 条紧密连接、11 条边界、200 根糖萼）、"
                "融合基膜（切缘 520 根纤维曲线）、I 型细胞层（4 颗核、150 个胞质小泡）、表面活性物质层（150 个小泡）；"
                "管腔内 6 个双凹红细胞；管外上方 1 颗完整 II 型细胞（10 个层板体、1 个核、380 根微绒毛曲线）。"),
    "layers": ("血气屏障 · 分层剖面",
               "四张波浪片层上下分开：表面活性物质层（150 个小泡）、I 型肺泡细胞层（8 颗核、300 个胞质小泡）、"
               "融合基膜（切缘 86 根纤维曲线）、连续毛细血管内皮（12 颗核、9 条紧密连接、11 条边界）；"
               "片层右侧为碗状剖开的 II 型细胞（7 个层板体 + 核），下方 12 个双凹红细胞。"),
}

VIEW_ORDER = ("alveoli", "capillaries", "barrier", "layers")
views = []
for key in VIEW_ORDER:
    title, intro = META[key]
    src = "data:image/png;base64," + base64.b64encode((BASE / f"{key}.png").read_bytes()).decode()
    items = [[round(x / pins["w"] * 100, 2), round(y / pins["h"] * 100, 2), name, hint]
             for x, y, name, hint in pins["views"][key]]
    views.append({"id": key, "title": title, "intro": intro, "src": src, "items": items})

TEMPLATE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>肺泡与血-气屏障 · 三维图谱 v05</title>
<style>
*{box-sizing:border-box}
html{color-scheme:dark}
body{margin:auto;max-width:1520px;padding:clamp(16px,3vw,44px);background:#0b1118;color:#eef1f3;
  font:16px/1.65 system-ui,"Microsoft YaHei",sans-serif}
header{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;flex-wrap:wrap}
.brand small{color:#8fd8c9;letter-spacing:.16em;font-weight:600}
h1{font-size:clamp(24px,3vw,42px);line-height:1.15;margin:.15em 0 0}
.tools{display:flex;gap:8px}
button{font:inherit;color:inherit;border:1px solid #3c4f5e;border-radius:10px;background:#121c26;
  padding:8px 14px;cursor:pointer;transition:.15s}
button:hover{background:#1b2b39;border-color:#5d7a8f}
button[aria-pressed="true"]{background:#9fe3d2;color:#082028;border-color:#9fe3d2;font-weight:600}
nav{display:flex;gap:8px;flex-wrap:wrap;margin:18px 0 6px}
main{display:grid;grid-template-columns:minmax(0,1fr) 330px;gap:clamp(16px,2.2vw,32px);align-items:start;margin:8px 0 22px}
figure{position:relative;margin:0;border-radius:16px;overflow:hidden;background:#000;line-height:0}
#art{width:100%;height:auto;display:block;cursor:zoom-in}
#pins button{position:absolute;transform:translate(-50%,-50%);width:32px;height:32px;padding:0;border-radius:50%;
  border:2px solid #fff;background:#0e1a24e6;color:#fff;font:700 14px/1 system-ui;box-shadow:0 2px 10px #000a}
#pins button:hover{border-color:#ffc79f;background:#182736f2}
#pins button[aria-pressed="true"]{background:#ffc79f;color:#23120a;box-shadow:0 0 0 6px #ffc79f3d}
aside{display:flex;flex-direction:column}
.count{color:#ffc79f;letter-spacing:.14em;font-weight:600}
h2{font-size:24px;margin:2px 0 6px}
.intro{color:#b9c7d2;margin:0 0 14px;font-size:15px}
#key{display:grid;grid-template-columns:1fr;gap:4px}
#key button{display:flex;align-items:center;gap:10px;text-align:left;padding:7px 10px;font-size:14px;
  background:transparent;border-color:#233442}
#key button b{flex:none;display:grid;place-items:center;width:22px;height:22px;border-radius:50%;background:#1d2c39;font-size:12px}
#key button[aria-pressed="true"]{background:#16232e;border-color:#618597}
#key button[aria-pressed="true"] b{background:#ffc79f;color:#23120a}
#note{margin:16px 0 0;border-left:3px solid #ffc79f;padding:2px 0 2px 12px;color:#ffe2ce;min-height:84px;font-size:15px}
#note b{color:#ffc79f}
footer{border-top:1px solid #233442;padding-top:14px;color:#8ba0b0;font-size:13.5px}
a{color:#9fe3d2}
dialog{width:100vw;height:100vh;max-width:none;max-height:none;border:0;padding:0;margin:0;background:#05080c;color:#fff}
dialog::backdrop{background:#000c}
dialog img{display:block;margin:0 auto;max-width:100vw;max-height:100vh;cursor:zoom-out}
dialog button{position:fixed;right:16px;top:16px;background:#16232ef0}
@media(max-width:960px){
  main{grid-template-columns:1fr}
  #key{grid-template-columns:1fr 1fr}
  #note{min-height:auto}
}
@media(max-width:560px){
  #key{grid-template-columns:1fr}
  #pins button{width:26px;height:26px;font-size:12px}
  nav{display:grid;grid-template-columns:1fr 1fr}
  h2{font-size:20px}
}
</style>
</head>
<body>
<header>
  <div class="brand"><small>ALVEOLUS ATLAS　/　V05</small><h1>肺泡与血-气屏障 · 三维图谱</h1></div>
  <div class="tools"><button id="toggle" aria-pressed="false">隐藏标注</button><button id="zoom">放大原图</button></div>
</header>
<nav id="nav" aria-label="切换视图"></nav>
<main>
  <figure>
    <img id="art" width="1440" height="979" alt="">
    <div id="pins"></div>
  </figure>
  <aside>
    <small id="count" class="count"></small>
    <h2 id="title"></h2>
    <p id="intro" class="intro"></p>
    <div id="key"></div>
    <p id="note" aria-live="polite"></p>
  </aside>
</main>
<footer>
  点击图上的编号或右侧名称查看结构说明；<code>←</code> <code>→</code> 切换视图；点击图片放大原图。
  四幅图为 Blender 教学渲染，颜色、数量与层间距为示意，不可用于测量。
  <a href="alveolus.blend">Blender 工程</a>　<a href="README.md">说明文档</a>　
  <a href="https://histology.oit.duke.edu/MBS/SysSci/SS-Respiratory/SS-Respiratory.html">Duke 组织学</a>　
  <a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC7366783/">血-气屏障综述</a>
</footer>
<dialog id="dlg"><button id="close">关闭 ×</button><img id="big" alt="无标注原图"></dialog>
<script>
const views = __VIEWS__;
const q = s => document.querySelector(s);
const art = q('#art'), pinsEl = q('#pins'), nav = q('#nav'), keyEl = q('#key'), noteEl = q('#note'), dlg = q('#dlg');
let cur = 0;

function addButton(parent, text, onClick) {
  const b = document.createElement('button');
  b.type = 'button';
  if (text !== undefined) b.textContent = text;
  b.addEventListener('click', onClick);
  parent.appendChild(b);
  return b;
}

function show(i, push) {
  cur = i = (i + views.length) % views.length;
  const v = views[i];
  art.src = v.src; art.alt = v.title;
  q('#title').textContent = v.title;
  q('#intro').textContent = v.intro;
  q('#count').textContent = '0' + (i + 1) + ' / 0' + views.length;
  [...nav.children].forEach((b, k) => b.setAttribute('aria-pressed', k === i));
  pinsEl.replaceChildren(); keyEl.replaceChildren();
  v.items.forEach(([x, y, name, hint], j) => {
    const pick = () => {
      pinsEl.querySelectorAll('button').forEach((b, k) => b.setAttribute('aria-pressed', k === j));
      keyEl.querySelectorAll('button').forEach((b, k) => b.setAttribute('aria-pressed', k === j));
      noteEl.replaceChildren();
      const t = document.createElement('b'); t.textContent = (j + 1) + '. ' + name + '　';
      noteEl.append(t, hint);
    };
    const pin = addButton(pinsEl, String(j + 1), pick);
    pin.style.left = x + '%'; pin.style.top = y + '%';
    pin.title = name; pin.setAttribute('aria-label', name);
    const row = addButton(keyEl, undefined, pick);
    const badge = document.createElement('b'); badge.textContent = j + 1;
    const label = document.createElement('span'); label.textContent = name;
    row.append(badge, label);
    if (j === 0) pick();
  });
  if (push !== false) history.replaceState(null, '', '#' + v.id);
}

views.forEach((v, i) => {
  const b = addButton(nav, '0' + (i + 1) + '　' + v.title, () => show(i));
  b.setAttribute('aria-pressed', false);
});

q('#toggle').addEventListener('click', e => {
  pinsEl.hidden = !pinsEl.hidden;
  e.currentTarget.setAttribute('aria-pressed', String(pinsEl.hidden));
  e.currentTarget.textContent = pinsEl.hidden ? '显示标注' : '隐藏标注';
});
q('#zoom').addEventListener('click', () => { q('#big').src = art.src; dlg.showModal(); });
art.addEventListener('click', () => { q('#big').src = art.src; dlg.showModal(); });
q('#close').addEventListener('click', () => dlg.close());
q('#big').addEventListener('click', () => dlg.close());
dlg.addEventListener('click', e => { if (e.target === dlg) dlg.close(); });
document.addEventListener('keydown', e => {
  if (dlg.open) return;
  if (e.key === 'ArrowRight') show(cur + 1);
  if (e.key === 'ArrowLeft') show(cur - 1);
});
const start = views.findIndex(v => '#' + v.id === location.hash);
show(start < 0 ? 0 : start, false);
</script>
</body>
</html>
"""

html = TEMPLATE.replace("__VIEWS__", json.dumps(views, ensure_ascii=False))
out = BASE / "index.html"
out.write_text(html, encoding="utf-8")
print("wrote", out, len(html), "chars;", {v["id"]: len(v["items"]) for v in views})
