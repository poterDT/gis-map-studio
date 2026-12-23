---
name: gis-homework-maps
description: 按学生 GIS 实习手册口径随机生成三份专题地图作业并只交付 300dpi PNG：①等高线地形图（默认数据源=普吉 1:10000 扫描图 70011-1.tif 配准版，随机截取图幅 1/4 窗口；**交付署名按用户模板口径＝云南普洱地形图**；模板法主脚本 scripts/qgis_terrain.py）；②交通分布图（主题可变：高校/景区/医院等，城市可变）；③行政区划图（省份可变，云南用实习 shp，其他省用工具获取的官方边界）。当用户要求做 GIS 实习作业、普吉/普洱等高线、交通分布图、行政区划图、地图整饰（图例/指北针/比例尺）、或提到"按手册/学生实践手册出图"时使用。所有几何必须由工具计算，禁止手画/SVG 糊弄；图例模板按版本固化；指北针按图种口径；三件套零遮挡。**接单协议：标准手册优先；模糊需求逐步引导清晰化到可执行才收口（references/action-guide.md §3）。每单结束回写坑/需求/布局决策，技能版本+1（action-guide §4）。**
---

# GIS 实习作业三图生成

## 红线（违反任何一条即返工）

1. **工具/MCP 前置**：每次任务开始，先 `tool_search` 发现并调用地图/GIS 相关软件工具（MCP），确认符号资产来源。指北针等符号必须来自软件符号库经工具渲染，**禁止手绘图标**。本 Skill 已锁定的资产（见下）即工具提取产物，可直接复用；需要新符号时必须先经工具渲染再入库。
2. **几何全部工具计算**：等高线来自扫描图骨架提取或 DEM `contour()`；路网/边界来自 shp/OSM/官方 GeoJSON。**禁止手画、禁止凭印象描参考图、禁止用随手 SVG 糊弄**。高程数值必须从扫描图注记判读，禁止编造。
3. **1/4 窗口规则（等高线）**：在普吉图幅内图廓内随机取 1/4（TL/TR/BL/BR 或中央 C，左/右/中皆可）。窗口落在城区导致等高线过少时换象限并告知用户。
4. **三件套零遮挡（硬 0）**：图例、指北针、比例尺包围盒（含白衬垫/描边/阴影）与主图任何要素重叠像素必须 = 0，不是"尽量少"。地形模板法整饰全置图幅外留白；交通/行政用占用栅格硬 0 择空，无口袋时 strip/幅外兜底并告知。渲染脚本输出 occlusion 统计，非 0 禁止交付。
5. **图例模板按版本固化**：同一图种/配色版本用 `scripts/mapkit.py` 的 `TEMPLATES`（contour_brown / traffic_green / admin_green），边框线宽、双线间距、底色、字号一律不许现场即兴改。换配色=换模板条目，不是随手改线。
6. **指北针按图种口径（均工具渲染件）**：地形模板法＝QGIS `NorthArrow_06.svg` 黑、图幅外右上、N 字上方；行政/交通 v6＝图内零占用择空（交通四角星/行政按 v6 定稿资产）。旧"全套唯一 NorthArrow_05"口径已被用户布局指令覆盖（见 references/layout-guide.md §2 决策树）。换资产必须经工具渲染再入库。
7. **比例尺按公里数推算**：用 `mapkit.scalebar`（`nice_bar_km` 由图幅公里宽推算整公里条长），禁止拍脑袋标数。交付前算术复核：条长页宽比 × 图幅公里宽 = 标注值。
8. **只交付 PNG（300dpi）**，不出 PDF。旧版成品先备份或另存新名，不覆盖丢失。
9. **字体白名单**：SimSun/NSimSun/STZhongsong/FangSong/KaiTi/STKaiti/Microsoft YaHei/SimHei/Georgia/Times New Roman。**禁用 Source Han Serif SC**。图例小字用 FangSong。
10. **随机性**：用户未指定时，窗口象限、交通主题、省份自行随机选择并告知；用户指定优先。风格按已验收参考成品，**不要过度高级商务风**。
11. **署名口径**：地形图交付图名＝「云南普洱地形图（X幅）」（用户模板口径）；手册官方地名"昆明普吉"只作数据源说明，不上图名。用户明确指令与手册冲突时用户优先并记录。
12. **接单协议**：标准手册优先按其体系化内容生成；模糊需求按 `references/action-guide.md` §3 槽位梯逐步引导（每轮≤3问、带推荐默认），到软件可执行才收口；新图种/新风格先一张样图拍板再批量。
13. **迭代回写**：每单结束按 action-guide §4 回写 pitfalls/需求总账/布局决策/SKILL 版本/manifest；被否决方案记"勿重试"。
14. **新主题 / 全域版 / 换色纪律**：新主题须同步改 `THEMES`（title/pt_label/stop/route_label）与图例文案，交付前搜旧文案残留；「全局版」用 `--window global`（全要素外包框），不是线路 bbox 局部窗；换色只换 `--bg`（作业1紫/2绿/3蓝）；线路建图用投影主路网、站点先体检 dev（>700 m 换点）；数据层只做只读体检（`scripts/data_lint.py`），不清洗原始 pkl。

## 环境（详见 references/data.md）

- Python 固定 `D:\QGIS\apps\Python312\python.exe`；用 osgeo 前 PATH 前置 `D:\QGIS\apps\qgis-ltr\bin;D:\QGIS\bin;D:\QGIS\apps\qt5\bin`。
- **pip 装包不可用**，只用已装库（numpy/scipy/shapely/networkx/matplotlib/PIL/GDAL/pypdf）。
- PowerShell 写中文脚本用 here-string + `Set-Content -Encoding utf8`；读 PowerShell 产物用 `utf-8-sig`。
- **生成前必读 `references/pitfalls.md`**（字体/图层/注记/骨架/命令行全部踩坑记录）。

## 工作流 A：等高线地形图（默认=普吉手册口径）

数据源与投影参数见 `references/data.md`。步骤：

1. 提取（随机象限）：
   ```
   python scripts/puji_contours.py --quarter TL --out <工作目录> --seed <随机数>
   ```
   产出 `contours_raw.npz` / `summary.json` / `preview_ids.png`（候选路径编号）/ `crop_gray.png`（扫描裁切）。
2. **判读高程**：Read `preview_ids.png` 与 `crop_gray.png`，对计曲线注记处裁 2 倍放大块判读（注记常有断笔，如"220"=2200，须结合邻近高程点确认）。用"注记点→最近路径"数值匹配落编号（脚本见 pitfalls 示例思路：np.hypot 最小距离），再沿垂直方向按线距探针数平行链补 ±10 m。**线宽只作辅助线索不作权威**（扫描粗细不均）；判读不出的路径不赋值，禁止编造。赋值覆盖率目标：山地区域清晰等高线尽量全赋；城区道路/铁路/围墙不赋。
3. 预览成图：
   ```
   python scripts/render_contour_map.py --ext <工作目录> --assign elev.json --out <预览.png> --preview --interval 10 --min-label-len 250
   ```
   等高距按扫描图实际（**70011-12.img 实证：首曲线 2.5 m、计曲线 10 m → `--interval 2.5 --index-every 10`**；旧 10/50 假设对该扫描不成立，仅 DEM 方案用；扫描路径碎，`--min-label-len` 用 120–250）。**压线迭代**：读 `occlusion_m`，单件 >150 m 时依次试 `--legend-pos right_low / right / left`（城区/稀疏侧优先），仍超则换象限重提；指北针/比例尺位置固定不动。检查 `labels` 数（=0 说明赋值路径太短/太弯，回 2 补长链）。
4. Read 预览全图 + 四角/图例/注记裁切放大：文字完整、注记贴线、三件套不压线。不合格回 2/3 调整。
5. 去掉 `--preview` 出 300dpi 定稿 → 校验（见下）→ `present_files` 交付 PNG。

备选 DEM 方案（仅用户明确指定普洱/糯扎渡时）：`scripts/templates/contour_dem_ref.py`，sigma 3.0、等高距 50 m、4×3 km 窗口，数据需重新下载 terrarium 瓦片。

## 工作流 B：交通分布图

1. 定主题与城市（随机或用户指定）：高校/景区/医院/公园等；昆明高校=手册 ex3 原文口径（YNKM.JPG + gpsdata.DBF）。
2. 数据：手册 shp/DBF 优先；现势路网与 POI 用 OSM Overpass（工具获取）。线路分级、配色、画法照 `scripts/templates/traffic_kunming_ref.py`（已验收实现，含昆明数据准备）。
3. 换主题/城市时复制模板改数据层与图例条目，**版式与图例样式仍走 mapkit `traffic_green`**；图例条目顺序可按需重排但边框模板不变。
4. **研学线路规划变体（v4 默认：矢量交通分布图底板 + 研学线路）**：样式母本=用户认可的参考图「昆明旅游景区交通分布图_新配色」（米棕底 #F4ECDD、蓝分级路网、枕木铁路、绿公园、山峰/寺庙/景点符号、双线框图例、四角星指北针、白底比例尺）；**禁止**在扫描地形图上直接画线（v3 扫描底+画线已被用户否决：“不是在上面用线条随便画的这种”）。站点/线路数据仍用 `route_prep.py`（地图 MCP `route_plan_v2` 逐段取点 → GCJ→WGS84 → OSM 路网最短路），产出 `route_plan_skill.pkl`；再跑 `scripts/render_traffic_route_map.py --theme univ|school|scenic --plan route_plan_skill.pkl --out x.png [--pad 1300] [--preview] [--legend-strip]`。要点：① 窗口=线路+站点 bbox 外扩 pad 后按图框比例(1.561；strip 模式 **1.201**) aspect-fit；② 占用栅格 520×340（重要素=公园面/POI/站点/线路 权重 40，轻要素=道路/铁路 权重 1）外扩 0.4% 安全边打分 → **硬约束 score==0（三件套 图例/指北针/比例尺 不得压到任何道路/铁路/公园/POI/站点/线路，含白衬垫与阴影），有 WARN 禁止交付**；零占用候选里取离模板锚点最近者：图例右上、指北针左上、比例尺右下；**占位顺序 图例→比例尺→指北针**；③ 比例尺白衬垫与搜索框同尺寸（SB_W×SB_H）、在“能零占用”的整公里刻度（1/2/3/4/8）里取 bar 最接近图宽 20% 的；单位“千米”必须用 SimHei（SimSun ≤11pt 缺字不显）；④ 密集城区找不到零占用口袋时（如 school 14.18×9.09 km 路网）加 `--legend-strip`（v6 口径）：图框收窄 FW 0.70，**右侧空白栏只放 图例（上）+ 比例尺（下）**（整组竖直居中、图例用独立坐标轴保持原物理尺寸），**指北针仍在图内**用占用栅格零占用择空；加 `--bg green` 切浅绿底（#EFF6EC / 面板 #F6FBF3，四川行政区划图 v3 采样）、`--bg purple` 切浅紫底（#F3EEF9 / 面板 #FAF6EC，陕西行政区划图 v3 采样）、`--bg blue` 切浅蓝底（#EDF3FA / 面板 #F7FAFD，贵州行政区划图 v3 采样），不加仍是米棕 palB 底；⑤ 站点注记：1.6 km 内邻居≥2 视为拥挤簇 → 带括注长名拆两行、朝“远离簇心”方向放；注记离点>14pt 自动加细引线防错配；⑥ 注记 bbox 必须按白描边外扩 1.2~1.6 pt，否则描边会糊到邻字；⑦ 与站点同名/300 m 内的底图 POI 不再重复画点标注；⑧ **全域版与新主题（v7，2026-12-22）**：`scripts/render_route_global.py` 支持 `--window route|global`，全局版=全部路网+铁路+公园+POI 外包框 +450 m 再 aspect-fit（绿道版 34.38×28.63 km）；已扩展主题 `greenway`＝「昆明城市绿道骑行线路规划图」（绿道驿站 `#1E7F4B`、骑行线路）；新主题流程＝在 `THEMES` 增 `title/pt_label/stop/route_label` + `stops_<主题>.json`（WGS84 经纬度）→ `scripts/route_prep_local.py --stops stops.json --out route_plan_<主题>.pkl --key <主题> --label <名>`（**投影主路网建图，勿用 OSM 全量图**；站点 dev 先体检，>700 m 换点）→ 渲染。换色只换 `--bg`，不动内容；新主题须另存 plan pkl，勿覆盖 `route_plan_skill.pkl`；交付前搜旧主题文案（「研学线路」「高校」等）是否残留。
5. 旧口径（扫描底图 YNKM1.img 配准版，**保留备用、勿默认**）：站点坐标用地图 MCP `route_plan_v2`（origin/destination/waypoints type=place，preference=minimize_distance）逐段取回（返回 GCJ-02 经纬度+分段路名里程）；Overpass/Nominatim 已验证不可达，**禁止再试外网取点**。`route_prep.py --osm <OSM缓存json> --stops stops.json --out route_plan.pkl` → `scripts/render_route_map.py --theme univ|school|scenic --plan route_plan.pkl --out x.png`（底图 ex3 YNKM1.img，线路必须路网最短路，整饰置图框外底带）。
5. 预览→裁切检查→300dpi→校验→交付 PNG。

## 工作流 C：行政区划图

1. 定省份（随机或用户指定）。
2. 云南：`ex4/云南县界.shp` 按"所属州"融合成州市级，照 `scripts/templates/admin_yunnan_ref.py`（UTM 47N、16 州市色板、图例顺序已定）。
3. 其他省：工具下载 DataV 官方边界 `https://geo.datav.aliyun.com/areas_v3/bound/{省adcode}_full.json`（省+市界），shapely 读取后投影到该省中央经线 UTM 再成图；**禁止手画省界**。
4. 图例走 mapkit `admin_green`（唯一值色块+双线框，条目多时两列），色板可换但模板结构不变。
5. 预览→裁切检查→300dpi→校验→交付 PNG。

## 工作流 D：地形图·模板法（用户拍板口径，默认优先于 A 的 matplotlib 路线）

主脚本 `scripts/qgis_terrain.py`（prep/build 双模式；W/IMG 可用环境变量 `QGIS_TERRAIN_WORK`/`QGIS_TERRAIN_IMG` 覆盖）。方法论母本＝用户模板《云南普洱地形图.png》：QGIS 打印布局原生整饰 + 扫描矢量化等高线 + 真岸线水域。

1. **prep**（`QGIS_TERRAIN_MODE=prep` + `QGIS_TERRAIN_CFG=<cfg.json>`）：提取水域/居民区候选与联络表 `res_sheet_<Q>.png`。水域最终法＝**flood 屏障泛洪**（dot=短段≤6px+垂直隔离 y±4；bar=ink&~dot 膨胀 6 封断口；种子纸面连通域；还原膨胀 &~bar；closing9；<2500px² 小洞回填；∩water_boxes 裁侧漏）；半岛≠岛，目检宽视图确认。死路清单见 pitfalls v7，**勿重试 closing 拼块**。
2. **判读**：Read 联络表与 2 倍裁切块判读库名/计曲线注记锚点；`probe_assign.py` 节律射线 BFS 推估 → 只提交 10 倍数真值写 verified/elev_full/label_pids；判读不出不赋值。
3. **build**（`QGIS_TERRAIN_MODE=build`）：cfg 控窗口/纸面/图名/注记网格门(25mm)/res_keep/res_names；整饰全图幅外（常量见 layout-guide §1A）；导出 300dpi PNG + occl 统计。
4. **拍板门**：新窗口/新风格先出 1 张样图供用户拍板，拍板后批量其余（R11）。
5. 校验与交付同下节；QA 裁切＝图名带/图例/比例尺/水域/注记。

## 接单协议与迭代闭环（必读 references/action-guide.md）

- 接单：手册优先 / 模糊引导槽位梯 / 冲突用户优先并记录 / 样图拍板门（action-guide §3）。
- 迭代：每单回写 pitfalls 节+1、需求 Rxx、布局决策、SKILL 版本+1、manifest.json、脚本沉淀参数化（action-guide §4）。
- 布局常量/决策树/字号色彩/优化方案 O1–O10/被否决记录：`references/layout-guide.md`。

## 校验与交付

0. 数据体检（每次取数前，只读）：`python scripts/data_lint.py --out <report.json>`，报告 `LINT PASS / issues 0` 才继续；原始 pkl 不改。
1. 格式校验：`python <verifier-hub>/bin/verifier rubric check-file-format <png> --expected-ext png`（调用前先读 verifier-hub SKILL.md）。
2. 视觉校验（PNG 必做）：Read 全图缩略 + 图例/指北针/比例尺/注记区全分辨率裁切；核对文字无缺字、无压线、比例尺算术正确；渲染日志须 `score 0` 且无 WARN。
3. 命名与旧稿：`作业N_颜色_图名_幅名_vN.png`；旧定稿不覆盖（备份/另存新名）；对照用户原话逐项打勾。
4. `present_files` 只交付最终 300dpi PNG；一次一张、配简短引导语。

## 资源索引

- `references/pitfalls.md` — 踩坑清单，**生成前必读**。
- `references/action-guide.md` — 需求总账 R01–R22 / 坑总账 / 接单协议 / 迭代闭环（**接单与收单必读**）。
- `references/layout-guide.md` — 三图种布局常量 / 三要素决策树 / 字号色彩规范 / 优化方案 O1–O10 / 被否决记录。
- `references/data.md` — 数据源/投影/字体/资产来源清单，选数据时读。
- `scripts/qgis_terrain.py` — 模板法地形图主脚本（prep/build；flood 水域；原生整饰；W/IMG 环境变量可覆盖）。
- `scripts/mapkit.py` — 共享排版：`new_page / add_compass / legend_panel / scalebar / bbox_to_data / save_png`，TEMPLATES 三套固化图例。
- `scripts/puji_contours.py` — 普吉扫描图 1/4 窗口等高线提取（内图廓两级检测+Zhang-Suen 细化+空间哈希重连）。
- `scripts/render_contour_map.py` — 等高线成图（旋转注记+避让+遮挡统计）。
- `scripts/templates/` — 三份已验收参考实现（traffic_kunming_ref / admin_yunnan_ref / contour_dem_ref）。
- `scripts/render_route_global.py` — 线路图全域/局部通用渲染（`--theme univ|school|scenic|greenway --window route|global --bg brown|green|purple|blue --legend-strip`）。
- `scripts/route_prep_local.py` — 本地 WGS84 站点（stops json）→ 投影主路网建图 → snap → 最短路 → plan pkl（打印 dev、绕路 CHECK）。
- `scripts/data_lint.py` — 数据层只读体检（结构/坐标系/范围/NaN/重复 → report.json）。
- `assets/compass_north.png` — 旧口径指北针资产（QGIS NorthArrow_05 工具渲染件）；交通/行政 v6 起用脚本内四角星罗盘绘制。