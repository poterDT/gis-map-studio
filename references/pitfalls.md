# 坑规则表 pitfalls.md（v11 · 规则版 · 2026-12-22）

> 由 v1–v10 时间线（96 条）去重、裁决、规范句化压成 **R-01…R-12（红线）+ K-01…K-16（坑规则）**，一条根因一条规则、多现象挂证据。原始时间线全文存 `archive/pitfalls_v1-v10.md`；逐条去向见 `references/cleaning-ledger.md`。
> 写法固定：「触发条件 / 动作 / 验收 / 证据 / 落点文件」。R/K 编号永久保留不回收；新坑先落 `references/inbox.md`，满 5 条再合并进本表。
> 口径冲突时优先级（R-09）：**用户当轮明确指令 > 手册 > 用户历史定稿 > 本表红线 > 默认模板**。

## 三零门（任何图交付前）

1. **零遮挡**：图例/指北针/比例尺包围盒（含衬垫/描边/阴影）与主图任何要素重叠像素 = 0。
2. **零 AI 痕迹**：比例尺数字单基线无上下错动、等高线完整不断尾、粗线无鼓包、水域无阶梯岸线/矩形洞、注记不飘线不倒字。
3. **零编造数据**：高程只来自扫描注记判读+节律推估落 `verified.json`；边界/路网/线路只来自 shp/官方 GeoJSON/地图 MCP/本地 pkl；判读不出就不赋值。

## R 红线（违反任一条＝返工）

| 编号 | 一句话 | 触发条件 | 动作 | 验收 | 证据 | 落点文件 |
|---|---|---|---|---|---|---|
| R-01 | 工具前置、几何工具算 | 任务开始 / 需新符号或新几何 | 先 `tool_search` 地图·GIS 工具并调用；等高线走骨架/DEM，路网/边界/线路走 shp/官方 GeoJSON/本地 pkl/最短路；指北针等符号必须工具渲染后入库 | manifest 记数据源与工具；无手画、无随手 SVG、无编造高程 | 用户"调软件工具不是瞎跑"；R03/R06 | `SKILL.md` 红线、工作流 A–D；`assets/compass_north.png` |
| R-02 | 零编造 + 体检前置 | 每次取数前；任何赋值/填坐标 | 先跑 `scripts/data_lint.py`（只读）PASS 再取数；判读不出不赋值；原始 pkl 不清洗不改坐标 | `LINT PASS issues 0`；`references/data-manifest.json` 含 sha256/日期/条数/范围；高程值落 `verified.json` 且为判读真值 | 用户 7 步分层原则；R17/R31；v10 | `scripts/data_lint.py`、`references/data-manifest.json` |
| R-03 | 零遮挡硬 0 | 图例/指北针/比例尺落位 | 占用栅格全幅扫描、硬约束 score==0；图内无口袋→`--legend-strip` 或图幅外兜底并告知；禁止默默退化 | 渲染日志每件 `score 0 (heavy=0 light=0)` 且无 WARN；地形 `occl_m=0`；人眼复核 | 用户"三个都不要遮挡原图"；v4 light 271 被否；v5 硬 0 | `render_route_global.py`、`render_traffic_route_map.py`、`qgis_terrain.py` |
| R-04 | 整饰工具化、原生件 | 画图例/指北针/比例尺 | 地形＝QGIS 原生 ScaleBar + `NorthArrow_06.svg` 图幅外；交通/行政＝`mapkit.py` 模板（`TRAFFIC/ADMIN` 族）+ 四角星；比例尺数字单基线；图例边框族内随机不照抄模板 | 裁切目检文字完整、数字齐平；比例尺算术复核：条长页宽比 × 图幅公里宽 = 标注公里数 | 用户"指南针像贴纸""边框别一模一样""数字上下错动" | `scripts/mapkit.py`、`scripts/qgis_terrain.py` |
| R-05 | 字体白名单 | 任何文字/数字落图 | 只用白名单：SimSun/NSimSun/STZhongsong/FangSong/KaiTi/STKaiti/Microsoft YaHei/SimHei/DengXian/Georgia/TNR；禁 Source Han Serif SC；比例尺单位「千米」固定 SimHei；图例小字/元信息 FangSong | 放大目检不缺字（SimSun ≤11pt「千米」静默空白） | PF-01/03/66（P13+P14 合并） | `config/graphics_defaults.json`、渲染脚本 |
| R-06 | 零 AI 痕迹 | 渲染出预览后 | 逐项查：比例尺基线、等高线断尾、粗线鼓包、水域阶梯/矩形洞、注记倒字 | 110dpi 全图 + 图例/指北针/比例尺/注记区全分辨率裁切 Read 通过才出 300dpi | 用户"AI 痕迹明显"；v5/v7 | `SKILL.md` 验收闸门 |
| R-07 | 随机性 + 专名表 | 用户未指定窗口/主题/省份；出现地名/机构/图幅名 | 未指定→随机选择并告知（1/4 窗口三份不共用，落城区换象限告知）；专名先建表放大原件逐字核对，疑义先问；用户明确指令覆盖手册（普洱≠普吉） | 规格确认单写明随机结果；专名表与原件一致；图名「云南普洱地形图（X幅）」 | 用户"我要的是普尔不是普吉"；v8 普吉三张废图 | `references/interaction-checklist.md`、`cfg_*.json` |
| R-08 | 澄清门槛（双模路由） | 接到需求 | 有成体系手册→手册模式逐条照做；模糊需求→M1–M4 缺任一不动手，≤3 问带选项+推荐+默认，问齐即停并输出规格确认单；M5/M6 默认不问 | 交付前每张图有规格确认单；无"编造填槽" | 用户"逐步引导清晰化再调软件"；AG-R32 | `references/interaction-checklist.md` |
| R-09 | 冲突优先级 | 两处口径打架 | 用户当轮明确指令 > 手册 > 用户历史定稿 > 本表红线 > 默认模板；裁决写进 `action-guide.md` C 表与本表 | 冲突有书面裁决与依据 | AG-C1…C10；PF-84 | `references/action-guide.md` §0、`references/cleaning-ledger.md` §B |
| R-10 | 命名/交付/旧稿 | 出图与交付 | 命名 `图名[_颜色][_幅名]_vN.<ext>`；只交 300dpi PNG（3507×2480/2481）；`present_files` 一次一张；旧定稿不覆盖；桌面同步只听明确指令；verifier 只查存在性须另做视觉裁切 | 文件名合规；verifier passed + 裁切目检；旧版另存 | AG-R13/R16/R23/R28；v8/v9 | `SKILL.md` 验收闸门 |
| R-11 | 样板拍板门 | 新图种/新风格/新窗口/新主题 | 先出 1 张样图给用户拍板，再批量其余 | 有用户"可以/对的"确认记录才批量 | 用户"先出一版局部的我看一下，可以再继续" | `SKILL.md` 工作流 |
| R-12 | 迭代回写 | 每单结束 | 5 行复盘 `TASK/REQ/DEC/PIT/SYNC`；新坑先进 `inbox.md`；满 5 条合并；R/K 号永久；版本 +1 写 CHANGELOG | `CHANGELOG.md` 有新版本条目；inbox 有草稿或已合并 | AG-R22/R33；§4 | `CHANGELOG.md`、`references/inbox.md` |

## K 坑规则（一因一规则，多现象多证据）

| 编号 | 一句话 | 触发条件 | 动作 | 验收 | 证据 | 落点文件 |
|---|---|---|---|---|---|---|
| K-01 | 建图源只用投影主路网 | 线路需 snap/最短路 | 用 `km_roads_rails_v2`（trunk/primary/secondary/unnamed）UTM→WGS84 建无向图（haversine 权重）；不用 `km_osm` 全量小街 | 任意两站最短路 ≤ 直线×2.5（超出打印 CHECK 必查）；无向图比 MCP 里程短 10–40% 属正常，数倍才是空洞 | 世博园→昙华寺 17.65→6.33km；海埂大坝→民族村 21.8→1.62km；昙华寺→官渡 16.75→6.72km | `route_prep_local.py`、config `route_prep.leg_straight_factor=2.5` |
| K-02 | 站点取点与 dev 体检 | 站点来自地图 MCP / 本地图层 / 新选点 | MCP 点 GCJ-02→WGS84 逆解（`gcj_iterations=6`）后与同名 way 质心比；本地 UTM 点直接转不再逆解；先跑 dev 表：≤500m 优先，>700m 换点（`snap_warn_m`） | 质心差 <50m（实测 16.8m）；每站 dev 打印；超阈值换点并留记录 | swap 一次偏 687m；西山 2687/龙门 4004 淘汰；绿道 12 站 102–657m | `route_prep.py`、`route_prep_local.py`、config `route_prep` |
| K-03 | 外网取点（时效规则，标日期 2026-12-21） | 需要 POI/路网补充 | 本地缓存优先；kumi Overpass 限次；maps.mail.ru 仅 node+小 bbox；三镜像轮询已死不再试；替代＝地图 MCP `route_plan_v2` | 不因外网空返回耗轮次；取点有缓存或 MCP 记录 | Overpass 502/空响应，Nominatim 挂起；kumi 偶可用 | `references/data.md` |
| K-04 | 占用栅格择空 | 交通/行政图内放三件套 | 栅格 520×340；heavy=40（面/POI/站点/线路）light=1（道路/铁路）；打分前外扩 0.4%；硬 score==0；落位序 图例→比例尺→指北针；锚点 图例右上/指北针左上/比例尺右下；比例尺候选整公里 (1,2,3,4,8) 取 bar 最接近图宽 20%；白衬垫与搜索框同尺寸 alpha=1.0 | 日志 `score 0 (heavy=0 light=0)`；白衬垫不啃边、不透鬼影 | v4 旧 0.6% 以脚本 0.4% 为准；旧版主题 light271/378 被否；2km 压路 | `render_route_global.py`、`render_traffic_route_map.py`、config `traffic.*` |
| K-05 | strip 右栏版式 | 密集城区无零占用口袋（旧版中小学主题最大空白块 0.183×0.133 < 0.140×0.2625） | `--legend-strip`：FW=0.70、ASPECT=1.201；右栏只放 图例（上）+比例尺（下）竖直居中；图例用独立坐标轴保持原数据单位不动物理尺寸；指北针回图内占用栅格择空 | 零遮挡由构造保证 + 指北针日志 `[compass 图内] score 0`；图例文字不贴/不出内框线 | v5 旧 FW0.72→v6 FW0.70；ASPECT 旧 1.235 错 | `render_route_global.py`、config `strip_frame_w=0.70` |
| K-06 | 底色家族与换色 | 多幅套图需明显区分 / 用户说"换某色" | `--bg purple|green|blue|brown`（第1套浅紫 `#F3EEF9/#FAF6EC`、第2套浅绿 `#EFF6EC/#F6FBF3`、第3套浅蓝 `#EDF3FA/#F7FAFD`、默认米棕 `#F4ECDD/#F4FAFC`）；换色只换 `--bg` 不动内容；strip/SB_BG=white，图内+绿底=PANEL | 三张 300dpi 并排一眼可分（否决相邻蓝色系）；文件名带颜色；逐项对照用户原话打勾 | 用户"贵州四川都是蓝色系不行"；四川/陕西/贵州 v3 采样 | config `traffic.bg`、渲染脚本 `--bg` |
| K-07 | 站点注记避让 | 站点+注记落位 | 1.6km 内邻居≥2→拥挤簇：长名拆两行、朝远离簇心方向；离点>14pt 自动 0.75pt 细引线；bbox 按白描边 1.2–1.6pt 外扩；试排 commit=False；与站点同名或<300m 底图 POI 跳过点与注记；避让框按 dpi 与 ppm 换算 | 无错配（名字写在别站旁）、无糊字、无叠字、无双份标注 | v4 "5 号旁写云南民大"；描边糊首字 | config `traffic.crowd_radius_m/leader_pt/near_stop_m` |
| K-08 | 全域窗 vs 局部窗 | 用户说"全局/全域/整幅" | `--window global`：全部路网+铁路+公园+POI 外包框 +450m 再 aspect-fit（绿道 34.38×28.63km 覆数据 33.48×27.17km）；局部=线路 bbox+`--pad 1300` | 全局图四角要素不裁边；非 strip 1.561 会留空带不推荐 | 绿道全域 v1 | `render_route_global.py`、config `pad_m` |
| K-09 | 主题/口径同步 | 换主题、新主题、新省份 | 主题集中改 `config/traffic_themes.json`（title/pt_label/stop/route_label）；新主题新 stops json + 新 plan pkl，不覆盖 `route_plan_skill.pkl`；行政区云南用 shp、其他省用 DataV 官方边界；线路图默认矢量交通底板（不画滇池水面、不加不存在公园），渲染后全文搜旧文案 | 无旧文案残留；图例条目与 THEMES 一致；边界来自官方 GeoJSON | v8 绿道首版残留旧文案；v4 用户否决扫描底+红线 | config `traffic_themes.json`、`SKILL.md` 工作流 B/C |
| K-10 | 环境与执行 | 任何命令行/QGIS 调用 | Python 固定 `D:\QGIS\apps\Python312\python.exe`；用前 PATH 前置 `D:\QGIS\apps\qgis-ltr\bin;D:\QGIS\bin;D:\QGIS\apps\qt5\bin`；pip 不可用；QGIS headless：`QT_QPA_PLATFORM=offscreen`+`QT_QPA_FONTDIR=C:\Windows\Fonts`+`QGIS_HEADLESS=1`+PYTHONPATH 两路径；QGIS python 无 ssl→curl；重脚本补丁一律 Write `.py` 再跑（PS 内联 `python -c` 三引号必炸）；PS 产物用 `utf-8-sig`，Word COM `SaveAs2(…,7)` 产物 GBK(cp936) | import osgeo/QGIS 成功、无 SyntaxError、中文无乱码 | v2 豆腐块；PS SyntaxError；无 ssl | `SKILL.md` 环境节、`references/data.md` |
| K-11 | QGIS 布局 API 细节 | 写 `qgis_terrain.py` build | `QgsLayoutItemMap` 会自缩：setExtent 后 `layout.refresh()` 再读 `positionWithUnits()/sizeWithUnits()`；图例不用 `QgsLayoutItemLegend` 改用 Shape+Label；`setFrameStrokeWidth` 收 `QgsLayoutMeasurement`；`setStyle("Double Box")`；`placement=AroundPoint`+`predefinedPosition=OverPoint`；`upsidedownLabels=Upright`；点层隐形 marker(size 0+outline no)；扫描 npz 窗内局部坐标加窗原点 (wx0,wy0) | 北针/图例/比例尺/阴影位置正确、比例尺不出页、注记不倒字无粉点 | v2/v5 踩坑记录 | `scripts/qgis_terrain.py` |
| K-12 | 扫描提取·骨架 | 从 70011 系列扫描提等高线 | 双线装饰图廓取页框与首末格网之间最内侧簇（左/上 last、右/下 first）；8-连通删有角点支撑的对角边；端点空间哈希重连 gap≥26px、cos_min=0.5；剔除建筑（填充率>0.45 且 >4000px）与文字（<28px） | `summary.json` 路径数正常、长链占比高；注记配额不全灭；无图名/坐标框被框进地图 | 取错三次车；gap=10 路径碎成 <300m；O(n²) 卡死 | `puji_contours.py`（DEPRECATED 仅参考算法）、`qgis_terrain.py` prep |
| K-13 | 模板法地形（qgis_terrain） | 出 1:10000 模板法地形（工作流 D） | prep 提候选→判读 10 倍数真值→build；水域＝flood 屏障泛洪（dot=短段≤6px+垂直隔离 y±4；bar=ink&~dot 膨胀 6；纸面连通域；还原 &~bar；closing9；只回填 <2500px² 小洞；∩water_boxes 裁侧漏）；粗计曲线＝shapely buffer+unary_union 面填充（地图米坐标，半径=半线宽mm×m_per_mm≈4.2m）；等高距 2.5/10；`title` 由 cfg 控制＝「云南普洱地形图（X幅）」 | `occl_m=0`；岸线连续无阶梯/矩形洞；粗线无毛毛虫；图名/图例/比例尺裁切通过 | TR 幅 1948.4 半岛 holes=0；图名普洱口径 | `scripts/qgis_terrain.py`、`cfg_TERR*.json`、config `terrain.*` |
| K-14 | matplotlib 等高线备选路线 | 仅在用户要 DEM 版或轻量预览时 | `render_contour_map.py`：旋转注记只选低曲率点（±70m 弦偏离≤4.6m、\|角\|≤80°）、只标计曲线、注记同色 bbox pad 0.20、配额 round(L/3000)≤2、同值间距≥700m/异值≥330m；DEM 版 sigma3.0、丢<1500m²/<120m、50m/100m 仅此路线 | 注记贴线不飘、无重叠、labels 数正常 | 高程注记节；C4 | `render_contour_map.py`、config `contour.*` |
| K-15 | 版式杂项 | matplotlib 成图 | 图框外阴影 zorder=-5、axes zorder=2；面板 alpha≥0.97；长条目面板≥0.166 页宽；条目 9.9pt FangSong、标题 13pt；meta 超宽拆两行；保存 tmp+os.replace 占用落备用名 | 无灰蒙层、无透底、无溢框 | 画布与图层节；v3 | `scripts/mapkit.py`、渲染脚本 |
| K-16 | 数据层结构与回归 | 读写 pkl / 改 Skill | `roads`=dict名→[LineString]、`rails` 同、`unnamed_roads`=list、`parks`=dict名→Polygon、`tour/pow/peaks`=dict名→(x,y)：先 `type()` 再 `.values()/.items()`；数据只读体检不清洗；每次取数前 lint；改 Skill 后跑 `tests/regression.py` 5 例 | `data_lint.py` PASS；回归 5/5；数据文件 sha256 与 manifest 一致（未被动过） | v9 `str object has no attribute coords`；用户分层原则 | `scripts/data_lint.py`、`tests/regression.py`、`references/data-manifest.json` |

## 死路清单（勿重试，归档为证据）

- 水域：① 全局 closing 种子→整窗纸面；② bbox 内 closing 2/3/4/6→漏；③ 行纹理 dot 链+矩形闭运算→阶梯岸线+矩形洞；④ dot 链门太弱→全窗活跃行；⑤ 长 dot 链门+closing(27,61)→库名切断链。→ 用 K-13 flood。
- 粗计曲线用线符号渲染→毛毛虫；QGIS buffer 用像素坐标→整层落在图幅外。
- `QgsLayoutItemLegend` 自动尺寸、`closing(ink,4)` 填实水域虚线、SimSun 小字「千米」、图内随手贴 compass 贴纸。
- 外网三镜像轮询 Overpass / Nominatim 取点 → K-03。
- OSM 全量小街建图 → K-01。
- `qgis-ltr-designer.bat`（Qt Designer 表单设计器）不出图 → 出图引擎＝QGIS 打印布局 API headless。

## 操作提示（一次性经验，降级不当红线）

1. 预览先 110dpi 全图 + 四角/图例/比例尺全分辨率裁切 Read，过了才出 300dpi（日志先看 `score 0` 无 WARN）。
2. 长渲染放后台；Edit 偶发 "Native execution failed" 重试或改脚本替换。
3. 补丁脚本切片赋值用 `slice()`，`py_compile` 先验再跑。
4. MCP 桌面打字 `-`/`\` 会打重，长路径用剪贴板；不稳就直接 headless。
5. `.doc` 手册里的截图不进文本，要求可能在截图里 → 另看原图或问用户。
6. `findfont: Failed to find font weight bold for SimSun` 警告无害。