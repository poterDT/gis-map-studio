# gis-map-studio · GIS 通用生成底座

**把「按手册／规范出一张能交的专业地图」变成一条可复现的软件流水线。**

不是画图工具，是一套**约束**：几何必须由软件算、数据必须能体检、整饰必须是软件原生件、
交付前必须过验收闸门。所有规则都以 R/K 编号固化在 `references/` 里，违反任一条即返工。

> A rules-first GIS map generation baseline for QGIS / ArcGIS / GeoServer.
> Geometry is always computed by GIS software — never hand-drawn. Decoration
> (legend / scale bar / north arrow) is always native. Every deliverable passes
> a zero-occlusion and zero-fabrication gate before it ships.

![GIS 通用生成底座 · 能力总览](docs/overview.png)

<sub>矢量源 `docs/overview.svg`（1600×900，可无损放大）；PNG 为 2 倍渲染 3200×1800。</sub>

---

## 它解决什么问题

用 LLM 出地图，翻车点高度集中在这五处：

| 翻车点 | 本技能的约束 |
|---|---|
| 手画边界、编造高程、凭印象接线 | **R-01 工具前置**：几何、投影、最短路、渲染全部走 GIS 软件 |
| 图例压住主图、比例尺不准 | **R-03 零遮挡硬 0**：三件套（图例/比例尺/指北针）与主图重叠像素 = 0；**R-06** 比例尺算术一致 |
| 数据没体检就开画，越画越错 | **R-02 零编造**：取数前跑 `scripts/data_lint.py`，判读不出就不赋值 |
| 需求没问清就动手，返工三轮 | **R-08 三级确认门**：门1 规格确认单 → 门2 用户明确「开始生成」→ 门3 信心门 |
| 字体乱飞、注记倒字、等高线断尾 | **R-05 字体白名单** + **R-06 零 AI 痕迹**，交付前必做全分辨率裁切目检 |

---

## 能力注册表

| 能力 | 执行器 | 说明 |
|---|---|---|
| 等高线地形图（模板法，默认） | `scripts/qgis_terrain.py` (prep / build) | QGIS 打印布局原生整饰 + 扫描矢量化等高线；真岸线水域 |
| 等高线地形图（matplotlib 备选） | `scripts/render_contour_map.py` | 指定 DEM 方案或备选时用 |
| 交通分布图 / 主题线路规划图 | `scripts/route_prep_local.py` → `render_traffic_route_map.py` / `render_route_global.py` | 主路网建图 → snap → 最短路 → plan pkl → 渲染；`--bg`、`--legend-strip` |
| 行政区划图 | DataV 官方边界 / 本地 shp + `scripts/mapkit.py` | 禁手画边界 |
| MCP 后端任务 | `config/backends.json`（只放占位符）+ `scripts/backends.py` 解析：qgis / pure-python / arcmap / pro / geoserver | 自带 pure-python 后端实现；qgis 后端由 `-WithMcp` 装上游 `qgis-mcp`（GPL）。接入见 `backends/<name>.md` |
| 环境体检 | `scripts/doctor.py` | 解释器 / PyQGIS / GDAL / 字体 / 工作目录 / 后端，逐项给修复命令 |
| 数据体检 | `scripts/data_lint.py` | 只读：结构 / 坐标系 / 范围 / NaN / 重复 + manifest |

---

## 一键安装（Windows，推荐）

把本目录放进 agent 的 skills 目录，然后跑一条命令 —— **没装 QGIS 就连 QGIS 一起装**：

```powershell
powershell -ExecutionPolicy Bypass -File install\install_windows.ps1
# 连 MCP 后端一起准备：  -WithMcp
# 只看计划不下载：        -DryRun
# 已经手工装过 QGIS：     -SkipQgis
```

它按顺序做六件事，任何一步失败都直接告诉你缺什么、怎么补：

| # | 动作 | 说明 |
|---|---|---|
| 1 | 探测 QGIS | 走 `scripts/qgis_env.py`（环境变量 → 配置 → PATH → 常见安装位扫描），**已装就跳过下载** |
| 2 | 装 QGIS | 解析 `download.qgis.org` 上最新 LTR MSI → 校验 `.sha256sum` → `msiexec /qn` 静默安装（约 1.3 GB） |
| 3 | 写本机配置 | 探测到的 QGIS 根目录写进 `config/env.local.json`（**已 gitignore，不会提交**） |
| 4 | 补字体 | 机上没有中文字体时下载 Noto Sans/Serif SC（OFL，可再分发） |
| 5 | 体检 | 跑 `scripts/doctor.py`：解释器 / PyQGIS / GDAL / 字体 / 工作目录 / 后端，逐项给修复命令 |
| 6 | `-WithMcp` | 建独立 venv，装 `qgis-mcp`（GPL 上游项目）与 pure-python 后端依赖，再打印后端状态 |

装完自检两条：

```powershell
<QGIS目录>\apps\Python3*\python.exe scripts\doctor.py    # 环境逐项体检
<QGIS目录>\apps\Python3*\python.exe tests\smoke.py       # 真渲染一张 PNG 验证链路
```

> 不需要装 QGIS 的场景：只做行政区划 / 线路规划这类 **matplotlib** 出图的活，`scripts/render_*.py`
> 在系统 Python 里也能跑；凡是 `qgis_terrain.py`、`puji_contours.py` 这类 PyQGIS 脚本则必须有 QGIS。

---

## 环境要求

- **Windows 10/11**（脚本按 Windows 路径与 PowerShell 口径编写；Linux/macOS 需自行改写路径层）
- **QGIS LTR 3.28+**，用**它自带的 Python**（`apps\Python3*\python.exe`）—— 已含
  GDAL / numpy / scipy / shapely / matplotlib / PIL，不需要 pip 另外装
- **一款中文字体**（R-05 白名单：SimSun / NSimSun / STZhongsong / FangSong / KaiTi /
  STKaiti / Microsoft YaHei / SimHei / DengXian / Georgia / Times New Roman）。
  缺字体不再靠运气：`scripts/fonts.py` 会替代，一款中文字体都没有时安装器自动下 Noto
- 磁盘 ~2 GB（QGIS 本体 1.3 GB）

**QGIS 装在哪由 `scripts/qgis_env.py` 解析，不再写死在脚本里。** 解析顺序：

```
1) 环境变量 GIS_QGIS_PREFIX
2) config/env.local.json 的 qgis_prefix（安装器写入）
3) PATH 里的 qgis-ltr-bin.exe
4) 常见安装位扫描：C:\OSGeo4W / D:\QGIS / C:\Program Files\QGIS 3.* / %LOCALAPPDATA%\Programs\QGIS*
```

headless 渲染所需的 `PATH / PYTHONPATH / QT_QPA_PLATFORM / QT_QPA_FONTDIR / QGIS_PREFIX_PATH`
全部由 `qgis_env.apply()` 在脚本内注入（含 Windows 的 `os.add_dll_directory`，
否则 `_core.pyd` 会报「找不到指定的模块」）。手工设也行：

```bat
set QT_QPA_PLATFORM=offscreen
set QT_QPA_FONTDIR=C:\Windows\Fonts
set QGIS_HEADLESS=1
set GIS_QGIS_PREFIX=<QGIS根目录>
```

**一个真实踩过的坑**：机器上装了 JDK、MySQL Shell、微信开发者工具这类软件后，它们的 `bin`
会被塞进 PATH，里面带同名 DLL（`zip.dll` 之类）。Windows 的加载器会先在 PATH 里按名字找到
那些 DLL，于是 `import qgis.core` 报 `DLL load failed while importing _core: 找不到指定的模块`
——**跟 QGIS 装没装对一点关系都没有**。`qgis_env.apply()` 的做法是：把 QGIS 的 bin 目录提到
PATH 最前，再把「含同名 DLL 的其他目录」在本进程内临时剔除（系统目录永不剔除），并在
`doctor.py` 里打一行 `PATH 遮蔽` 告警，让你知道它替你挡了什么。副作用只有一个：那些目录里的
命令行工具在本进程里要写全路径才能调。

| 环境变量 | 作用 | 默认 |
|---|---|---|
| `GIS_QGIS_PREFIX` | QGIS 根目录 | 自动探测 |
| `GIS_MAPS_CFG_DIR` | 配置目录覆盖 | `<skill>/config` |
| `QGIS_TERRAIN_WORK` | 地形工作目录 | `~/gis_work` |
| `GIS_MAPS_TRAFFIC_BASE` | 路网底图数据目录 | `config/graphics_defaults.json` 的 `base_dir` |
| `GIS_MAPS_MCP_PY` | MCP 独立 venv 解释器 | `%LOCALAPPDATA%\gis-map-studio\venv-mcp` |

> QGIS 自带 Python **没有 ssl 模块**，所有 HTTPS 取数一律走 `curl`。

---

## 安装（作为 Skill）

本仓库就是一个 Skill 目录（`SKILL.md` 在根）。放进宿主的 skills 目录即可：

```
<skills-root>/gis-map-studio/
    SKILL.md
    install/  scripts/  config/  references/  backends/  tests/  assets/  archive/
```

宿主读取 `SKILL.md` front-matter 的 `name` 与 `description` 决定何时触发。
**装完先跑 `install\install_windows.ps1`**（已装 QGIS 时它只做配置回写与体检，很快）。

---

## 换机契约：原来会卡住的地方，现在怎样了

| 原来 | 现在 |
|---|---|
| 8 处写死 `D:\QGIS`（`qgis_terrain` / `puji_contours` / 两个 route 渲染 / 3 个模板 / 回归） | 全部改为 `qgis_env.apply()` 探测注入，脚本里**没有任何绝对路径**；`T1.portable.no_abs_path` 是回归硬门，谁再写死就红 |
| 只能在 QGIS Python 里跑 | 这条**保留**（PyQGIS 无 pip 可行解），但安装器直接装 QGIS + 用它的 Python，不需要你判断 |
| `backends.json` 五个后端指向本机 | 改成占位符 `{PY} {SKILL} {QGIS_PREFIX} {MCP_PY} {HOME}`，由 `scripts/backends.py` 解析；`-WithMcp` 一步装好 `qgis-mcp` 与 pure-python 后端 |
| 回归绑本机数据，新机器必红 | T3/T5 检测不到数据即 **SKIP 并打印原因**，不再 FAIL；新增 `tests/smoke.py` 做无数据冒烟 |
| 字体缺失静默掉字 | `scripts/fonts.py` 做替代链 + Noto 兜底；`doctor.py` 把「缺失→替代」逐条列出；QGIS 侧 `install_qt()` 注册内置字体 |
| 外网取数有地域性（DataV / Overpass / terrarium） | **归使用者**：本仓库不带底图数据，数据源按 `references/data.md` 自备；取数失败会以明确 timeout 呈现 |

还剩一处**故意不修**：
- 本仓库不含 `requirements.txt`：依赖面就是 QGIS 自带的那个栈，写 `requirements.txt` 反而误导人直接用系统 Python 装 GDAL。

---

## 快速开始

```powershell
# 先定位 QGIS 自带 python（装完一次就够）
$PY = (python scripts\qgis_env.py --json | ConvertFrom-Json).python

# 0) 环境体检（只读，先跑再画）
& $PY scripts\doctor.py

# 1) 数据体检（只读）
& $PY scripts\data_lint.py

# 2) 地形图（模板法）
& $PY scripts\qgis_terrain.py prep  --cfg config\terrain_xxx.json
& $PY scripts\qgis_terrain.py build --cfg config\terrain_xxx.json

# 3) 主题线路图
& $PY scripts\route_prep_local.py --stops stops.json --out plan.pkl --key metro --label "示例主题"
& $PY scripts\render_traffic_route_map.py --theme metro --plan plan.pkl --out out\图名_v1.png --preview

# 4) 回归 / 冒烟（改过脚本或换过机器才跑）
& $PY tests\regression.py
& $PY tests\smoke.py
```

工作目录默认 `~/gis_work`，可用环境变量覆盖：`QGIS_TERRAIN_WORK`、`GIS_MAPS_TRAFFIC_BASE`、
`GIS_MAPS_CFG_DIR`。

**所有可调参数都在 `config/`**（`graphics_defaults.json`、`traffic_themes.json`、`backends.json`）：
改口径改 JSON，不改代码。

---

## 三级确认门（最容易忽略、但最省钱的部分）

1. **门1 规格确认单**：任务类型 / 数据 / 范围与 CRS / 主题样式 四项齐了才出确认单；每轮最多问 3 个带选项的问题。
2. **门2 开工令**：用户明确说「开始生成」才允许启动 GIS 进程、写产物。此前只做只读探查。
3. **门3 信心门**：Agent 判断做不出来时，先说清「做不出＋原因＋可选项」；用户**第二次**明确「继续生成」才执行，产物标记 `forced_unverified`。

---

## 目录结构

```
SKILL.md                      主文件：能力表 / 工作流 A–E / 验收闸门 / 资源索引
install/
  install_windows.ps1         一键安装：探测/下载/静默装 QGIS → 写配置 → 字体 → 体检 → 可选 MCP
  README.md                   安装器参数与常见失败
scripts/
  qgis_env.py                 ★ QGIS 环境解析（前缀/python/PATH/sys.path/DLL 目录），全库唯一入口
  fonts.py                    ★ 字体可用性治理（替代链 + Noto 兜底 + Qt 注册）
  backends.py                 ★ 后端注册表解析（{PY}/{SKILL}/{MCP_PY} 占位符 → 真路径）
  doctor.py                   ★ 环境体检（一条命令说清哪一步会挂）
  qgis_terrain.py             模板法地形主脚本
  mapkit.py                   共享排版（色板 / 图例 / 比例尺 / 指北针）
  render_traffic_route_map.py 局部线路图渲染
  render_route_global.py      全域线路图渲染
  route_prep_local.py         站点 → 主路网 → snap → 最短路 → plan
  data_lint.py                只读数据体检 + manifest
  mcp_stdio_clean_server.py   MCP stdio 洁净模板（stdout 单行 JSON-RPC）
  templates/                  已验收参考实现
backends/
  servers/pure_python_server.py   自带 pure-python MCP 后端（MIT，不依赖 QGIS GUI）
references/                   R/K 规则表、坑位、槽位梯、后端路由、布局、数据源
config/                       全部外置参数（backends.json 只放占位符）
assets/compass_north.png      指北针资产
tests/
  smoke.py                    无数据冒烟：QGIS 起引擎 → 出 PNG → 验中文取字
  regression.py               回归用例 1–5（缺数据自动 SKIP）
archive/                      历史规则资产（只读证据，v7/v8 追溯用）
CHANGELOG.md                  版本记录（每单 +1）
```

---

## 验收闸门（交付前逐项）

0. `data_lint.py` → `LINT PASS`，原始数据 sha256 未变
1. 改过脚本/配置 → `tests/regression.py` 全过
2. 渲染日志：三件套每件 `score 0`、无 WARN；地形 `occl_m = 0`
3. 格式：PNG 存在性 + **必做视觉裁切**
4. 视觉：全图缩略 + 图例/指北针/比例尺/注记区**全分辨率**裁切，查无缺字、无压线、数字齐平、比例尺算术一致
5. 命名：`图名[_颜色][_幅名]_vN.<ext>`；旧定稿不覆盖

---

## 已知边界

- 只覆盖**现代图种**（等高线、交通/线路、行政区划）。历史地图等其它图种需要自行补执行器，
  本仓库不内置历史底图与其投影处理。
- `scripts/puji_contours.py`、`scripts/render_route_map.py` 为 **DEPRECATED**，仅留作回归与算法参考。
- **Windows only**（路径层、PowerShell、Word COM 口径）。Linux/macOS 需自行改写，不算支持范围。
- 本仓库**不含任何底图数据**。行政区划走 DataV 官方边界或自有 shp；DEM 走公开源；
  数据版权与使用条款由使用者自行遵守。
- **许可分层**（重要）：
  - 本仓库代码 = **MIT**；
  - `qgis-mcp`（QGIS 驱动后端）是**上游 GPL-2.0 独立项目**，本仓库**不分发**它，
    只由安装器 `-WithMcp` 在你的机器上按需安装 —— 因此不要把它拷进本仓库再以 MIT 发布；
  - ArcGIS Pro / ArcMap 为闭源商业软件，仓库内只有接入说明，不含任何代码；
  - 字体：仓库不含系统字体；兜底的 Noto Sans/Serif SC 为 **SIL OFL 1.1**，可自由再分发。

---

## 许可

MIT，见 [LICENSE](LICENSE)。

## 致谢

规则体系来自多轮实战返工（`CHANGELOG.md` 有完整留痕），其中 R/K 编号一旦分配永久不复用。
