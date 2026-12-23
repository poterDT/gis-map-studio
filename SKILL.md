---
name: gis-map-studio
description: 通用 GIS 地图与空间任务生成底座（面向所有用户，不限场景）。用户提供提示词与文档（手册/规范/参考图），本技能经槽位澄清与三级确认门，调用 GIS 软件与 MCP 工具链（QGIS 本地脚本链 / qgis-mcp / ArcMap 桥 / ArcGIS Pro Add-in / GeoServer REST / GeoPandas 纯算法）生成目标文件：专题地图 300dpi PNG/PDF、行政区划图、等高线地形图、交通分布图、主题线路规划图、GeoJSON/shp、空间分析结果、发布图层。当用户要求做 GIS 图、空间分析、数据转换、投影变换、服务发布，或提到"按手册/规范出图"时使用。所有几何由软件工具计算，禁止手画；三件套零遮挡；指北针/比例尺/图例为软件原生件。**需求不完善绝不动工；用户明确说「开始生成」才动工；Agent 判断生成不了时先提醒，用户第二次明确「继续生成」才执行。规则资产＝references/pitfalls.md（R/K 五字段）+ references/pitfalls-mcp.md（MCP 桥接坑组）。**
---

# GIS 通用生成底座（v9 · 通用版 · 2026-12-22）

> 规则资产（先读再干）：`references/pitfalls.md`（R/K 五字段规则表）｜`references/interaction-checklist.md`（双模路由·G1–G8 槽位梯·三级确认门）｜`references/backend-routing.md`（后端选择与降级链）｜`references/pitfalls-mcp.md`（MCP/Windows 桥接坑）｜`references/action-guide.md`（需求总账 + 口径裁决）｜`references/layout-guide.md`（布局常量/决策树）｜`references/data.md`（数据源/环境）｜`config/backends.json`（后端注册表）｜`CHANGELOG.md`。

## 红线（详版五字段见 pitfalls.md / pitfalls-mcp.md；违反任一即返工）

- **R-01 工具前置**：先检索并调用 GIS/MCP 工具；几何、投影、最短路、渲染全由软件算（骨架/DEM/官方边界/本地 pkl/最短路），禁手画/随手 SVG/编造高程。
- **R-02 零编造 + 体检前置**：取数前跑 `scripts/data_lint.py`（只读）PASS；判读不出就不赋值；原始 pkl 不清洗不改坐标。
- **R-03 零遮挡硬 0**：三件套包围盒（含衬垫/描边/阴影）与主图任何要素重叠像素 = 0；日志 `score 0` 无 WARN；无口袋→`--legend-strip`/图幅外兜底并告知。
- **R-04 整饰工具化**：地形＝QGIS 原生 ScaleBar+`NorthArrow_06.svg`（图幅外）；交通/行政＝`mapkit.py` 模板 + 四角星；比例尺数字单基线；图例边框族内随机不照抄。
- **R-05 字体白名单**：SimSun/NSimSun/STZhongsong/FangSong/KaiTi/STKaiti/Microsoft YaHei/SimHei/DengXian/Georgia/TNR；禁 Source Han Serif SC；「千米」固定 SimHei；图例小字 FangSong；放大目检不缺字。
- **R-06 零 AI 痕迹**：比例尺不错动、等高线不断尾、粗线无鼓包、水域无阶梯/矩形洞、注记不倒字。
- **R-07 随机 + 专名表**：未指定→随机并告知；专名放大原件逐字核对；用户明确指令覆盖手册。
- **R-08 三级确认门**：手册成体系→手册模式照做；模糊需求→G1–G4 缺任一不动手，≤3 问带选项+推荐+默认，齐即停出规格确认单（门1）；**用户明确「开始生成」才动工（门2）**；Agent 判断生成不了→先提醒原因，**用户第二次明确「继续生成」才执行**（门3，产物标 forced_unverified）。门2 之前只允许只读探查。
- **R-09 冲突优先级**：用户当轮明确指令 > 手册 > 用户历史定稿 > 红线 > 默认模板；裁决写 C 表。
- **R-10 命名/交付**：`图名[_颜色][_幅名]_vN.<ext>`；默认只交 300dpi PNG（3507×2480/2481）；`present_files` 一次一张；旧定稿不覆盖；同步到其它目录只听明确指令。
- **R-11 拍板门**：新图种/新风格/新窗口/新后端先出 1 张样图拍板再批量。
- **R-12 迭代回写**：5 行复盘 `TASK/REQ/DEC/PIT/SYNC`；新坑先进 `references/inbox.md`；R/K 号永久；版本 +1。
- **R-13 后端路由（v9 新增）**：多后端任务按 `references/backend-routing.md` 选择并告知；auto 降级须日志注明；多 Server 聚合用 MCPHub，工具名带后端前缀（`qgis.buffer`/`pro.buffer`）；stdio 输出洁净（日志全走 stderr，见 pitfalls-mcp.md）。

## 双模路由 + 三级确认门（详见 interaction-checklist.md）

| 输入 | 模式 | 动作 |
|---|---|---|
| 标准、体系化手册/规范/参考成图 | A 手册模式 | 读全→专名表→抽 Spec Sheet→冲突检测→选执行器/后端→取数→样图/自检→回写 |
| 模糊/一句话需求 | B 澄清模式 | 槽位梯 G1 任务类型→G2 数据→G3 范围/CRS→G4 主题样式（G5 后端 auto、G6 规格默认 300dpi PNG、G7 并行默认单任务、G8 默认一次性）；每轮≤3 问；G1–G4 齐即停，输出规格确认单（门1） |
| 上下文可推断 | 直接继承 | 只确认真正缺的字段 |
| **门2 开工令** | 任何模式 | 用户明确「开始生成/按确认单做」→ 才允许启动 GIS 进程、写产物 |
| **门3 信心门** | Agent 判断生成不了 | 提醒「生成不了+原因+可选项」；用户第二次明确「继续生成」→ 执行并标记 |

## 能力注册表（v9）

| 能力 | 执行器 | 说明 |
|---|---|---|
| 等高线地形图（模板法） | `scripts/qgis_terrain.py`（prep/build） | QGIS 打印布局原生整饰 + 扫描矢量化等高线；窗口/图名由 cfg 控制 |
| 等高线地形图（matplotlib 备选） | `scripts/render_contour_map.py` | 仅指定 DEM 方案或备选时用 |
| 交通分布图 / 主题线路规划图 | `scripts/route_prep_local.py` → `scripts/render_traffic_route_map.py` / `render_route_global.py` | 主题集中在 `config/traffic_themes.json`；`--window route|global`、`--bg brown|green|purple|blue`、`--legend-strip` |
| 行政区划图 | DataV 官方边界 / 本地 shp + `mapkit.py` admin 族 | 禁手画边界 |
| MCP 后端（v9 新增） | `config/backends.json` 注册：qgis / pure-python / arcmap / pro / geoserver | 接入 4 步见各 `backends/<name>.md`；并行任务直接并发 `tools/call`，多后端走 MCPHub 聚合 |

## 环境（详版 references/data.md）

- **QGIS 位置不写死**：一律 `import qgis_env; QENV = qgis_env.apply()`（在 `from osgeo`/`from qgis.core` **之前**）。
  解析顺序：`GIS_QGIS_PREFIX` → `config/env.local.json` → PATH 里的 `qgis-ltr-bin.exe` → 常见安装位扫描。
  `apply()` 负责 PATH、`PYTHONPATH`、`sys.path`、`os.add_dll_directory`、`QT_QPA_*`、`QGIS_PREFIX_PATH`。
  它还会把 QGIS 的 bin 前置、并在本进程内剔除「含同名 DLL 的其他 PATH 目录」（JDK / MySQL Shell /
  微信开发者工具等），这是 `ImportError: DLL load failed while importing _core` 的真实外因；
  `doctor.py` 会打一行 `PATH 遮蔽` 说明剔了谁。**不要绕过 `apply()` 自己拼 PATH。**
- **首装/换机**：跑 `install\install_windows.ps1`（没装 QGIS 会下载最新 LTR MSI 静默安装并回写配置）。
  自检：`scripts/doctor.py`（逐项 + 修复命令）、`tests/smoke.py`（真渲染一张 PNG）。
- **字体不靠运气**：`scripts/fonts.py` 做 R-05 替代链（`pick()`）与 Noto 兜底（`--fetch`），
  QGIS 侧 `install_qt()` 注册内置字体；缺字不再静默发生，`doctor.py` 会列「缺失→替代」。
- **解释器**：用 QGIS 自带的 Python（`apps\Python3*\python.exe`），pip 不可用；已装 numpy/scipy/shapely/
  networkx/matplotlib/PIL/GDAL/pypdf。QGIS python 无 ssl → HTTPS 走 curl（注意系统代理会吃掉 curl）。
- **后端**：`config/backends.json` 只放占位符（`{PY} {SKILL} {QGIS_PREFIX} {MCP_PY} {HOME}`），
  由 `scripts/backends.py` 解析；`install_windows.ps1 -WithMcp` 一次装好 qgis-mcp 与 pure-python 后端。
- 补丁/脚本一律 Write 成 `.py` 再跑（PowerShell 内联 `python -c` 三引号必炸）；PS 产物读 `utf-8-sig`；Word COM `SaveAs2(…,7)` 产物按 cp936 读。
- **所有可调参数在 `config/`**：`config/graphics_defaults.json`、`config/traffic_themes.json`、`config/backends.json`；改口径改 JSON，不改代码；`GIS_MAPS_CFG_DIR` 可换配置目录，`GIS_MAPS_TRAFFIC_BASE` 可换数据根。
- MCP Server 骨架：`scripts/mcp_stdio_clean_server.py`（stdio 洁净模板：stdout 只单行 JSON-RPC、日志全 stderr、stdin EOF 看门狗）；自带的 pure-python 后端实现见 `backends/servers/pure_python_server.py`。

## 工作流 A：等高线地形图 · matplotlib 路线（备选；默认走 D）

`scripts/puji_contours.py`（DEPRECATED 仅参考算法）提候选 → 判读注记真值 → `scripts/render_contour_map.py --ext <目录> --assign elev.json --out <png> [--preview]`（参数默认在 config.contour）。压线迭代看 `occlusion_m`，>150 m 换 `--legend-pos` 或换象限。

## 工作流 B：交通分布图 / 主题线路规划图（矢量底板）

1. 定主题与城市（随机或指定）；主题集中在 `config/traffic_themes.json`，新主题须同步改 JSON 与图例文案。
2. 站点/线路：本地图层/stops json（WGS84）→ `scripts/route_prep_local.py --stops stops.json --out route_plan_<主题>.pkl --key <主题> --label <名>`（主路网建图、snap、最短段、打印 dev 与绕路 CHECK）。地图 MCP 取点仅作 GCJ→WGS84 逆解后使用；外网镜像按时效规则。
3. 渲染：`scripts/render_traffic_route_map.py --theme <主题> --plan <plan>.pkl --out x.png [--pad 1300] [--preview] [--legend-strip] [--bg …]`；全域/新主题用 `scripts/render_route_global.py --window route|global …`。
4. 硬规则：窗口=bbox+pad 或 `--window global` 全要素外包框+450 m；占用栅格 520×340、heavy 40/light 1、外扩 0.4%、score==0、图例→比例尺→指北针；密集城区 `--legend-strip`：FW 0.70、右栏只放图例+比例尺、指北针回图内。
5. 预览 110dpi→日志核对→裁切检查→300dpi→验收闸门→交付。

## 工作流 C：行政区划图

1. 定范围（随机或指定并告知）。本地 shp 融合按字段；无本地数据用 curl 下载 DataV 官方边界 `https://geo.datav.aliyun.com/areas_v3/bound/{adcode}_full.json`，投影到中央经线 UTM 成图；禁手画边界。
2. 图例走 `mapkit.py` admin 族模板（条目多时两列）；多幅配色明显区分；指北针图内占用栅格零占用择空。
3. 预览→裁切→300dpi→验收→交付。

## 工作流 D：地形图 · 模板法（默认优先）

主脚本 `scripts/qgis_terrain.py`（prep/build；`QGIS_TERRAIN_WORK`/`QGIS_TERRAIN_IMG`/`QGIS_TERRAIN_CFG`/`QGIS_TERRAIN_MODE`）。QGIS 打印布局原生整饰 + 扫描矢量化等高线 + 真岸线水域。

1. **prep**：提水域/居民区候选与联络表；水域＝flood 屏障泛洪；半岛≠岛，宽视图目检。
2. **判读**：读联络表与 2 倍裁切块判读库名/计曲线注记锚点；判读不出不赋值。
3. **build**：cfg 控窗口/纸面/图名/注记网格门；整饰全图幅外；产物 300dpi PNG + `occl_m`。
4. **拍板门**：新窗口/新风格先出 1 张样图，拍板后批量（R-11）。
5. 验收同下节；QA 裁切＝图名带/图例/比例尺/水域/注记。

## 工作流 E：MCP 后端任务（v9 新增，详见 backend-routing.md）

1. 后端接入 4 步：GIS 软件装桥接插件（QGIS 插件 / ArcMap socket 桥 / Pro Add-in）→ 起本地端口（socket/named pipe）→ 起配套 FastMCP Server（stdio 配进 MCP Host）→ tools/call 链路验证。
2. 选后端：按 `backend-routing.md` 任务类型映射；auto 模式首选健康检查通过者，失败沿降级链。
3. 并行：多任务直接并发 `tools/call`（不经前端 UI）；同一工程文件加互斥锁；多后端接 MCPHub 统一鉴权/日志/路由、工具名加前缀消歧。
4. 桥接坑一律查 `references/pitfalls-mcp.md`（stdio 洁净、编码、管道死锁、进程残留、环境隔离、ArcMap py2.7 双层桥等）。

## 验收闸门（交付前逐项）

0. **数据**：`python scripts/data_lint.py` → `LINT PASS`，原始数据 sha256 未变。
1. **回归**（改过 Skill/脚本/配置才跑）：`python tests/regression.py` 全过。
2. **渲染日志**：三件套每件 `score 0`、无 WARN；地形 `occl_m=0`；labels 数正常。
3. **格式**：PNG 存在性检查 + **必做视觉裁切**。
4. **视觉**：Read 全图缩略 + 图例/指北针/比例尺/注记区全分辨率裁切：无缺字、无压线、数字齐平、比例尺算术一致、无 AI 痕迹（三零门）。
5. **命名/旧稿/清单**：`图名[_颜色][_幅名]_vN.<ext>`；旧定稿不覆盖；对照规格确认单与用户原话逐项打勾。
6. **交付**：`present_files` 只交最终产物，一次一张配引导语；回复风格直接、结构化、无商业话术。
7. **MCP 任务附加**：stdio 流 0 污染行；后端选择/降级写日志；并行任务 manifest 记录 DAG 与锁。

## 资源索引

- `references/pitfalls.md` — **R/K 五字段规则表（生成前必读）** + 三零门 + 死路清单。
- `references/pitfalls-mcp.md` — MCP/Windows 桥接八大坑组 + 排障顺序。
- `references/interaction-checklist.md` — 双模路由、G1–G8 槽位梯、三级确认门、提问规范、规格确认单、话术模板。
- `references/backend-routing.md` — 任务类型→后端映射、降级链、MCPHub 聚合、并行规范。
- `references/action-guide.md` — 需求总账 R 系列、口径裁决 C 表、迭代闭环、inbox。
- `references/layout-guide.md` — 布局常量 / 三要素决策树 / 字号色彩 / 优化方案 / 被否决记录。
- `references/data.md` — 数据源 / 投影 / 字体 / 资产来源。
- `references/inbox.md` — 新坑/新需求草稿区（满 5 条合并）。
- `backends/qgis.md` / `arcmap.md` / `pro.md` / `geoserver.md` / `pure-python.md` — 各后端安装 4 步、健康检查、坑链接、降级对象。
- `config/graphics_defaults.json`、`config/traffic_themes.json`、`config/backends.json` — 全部外置参数。
- `scripts/qgis_terrain.py` — 模板法地形主脚本；`scripts/mapkit.py` — 共享排版；`scripts/mcp_stdio_clean_server.py` — MCP stdio 洁净模板。
- `scripts/render_route_global.py`、`scripts/render_traffic_route_map.py` — 线路图渲染（全域/局部、--bg、--legend-strip）。
- `scripts/route_prep_local.py`、`scripts/route_prep.py` — 站点→投影主路网→snap→最短路→plan pkl。
- `scripts/render_contour_map.py` — matplotlib 等高线备选路线。
- `scripts/data_lint.py` — 只读数据体检 + manifest。
- `scripts/_gisconfig.py` — 配置加载器；`scripts/templates/` — 已验收参考实现。
- `scripts/puji_contours.py`、`scripts/render_route_map.py` — **DEPRECATED** 仅回归/留档。
- `assets/compass_north.png` — 指北针资产；`archive/` — 历史规则资产存档（只读证据，早期 v7/v8 文档仅作追溯）；`tests/regression.py` — 回归用例；`CHANGELOG.md` — 版本记录。
