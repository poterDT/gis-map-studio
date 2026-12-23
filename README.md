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
| MCP 后端任务 | `config/backends.json` 注册：qgis / pure-python / arcmap / pro / geoserver | 接入 4 步见 `backends/<name>.md`；多后端走 MCPHub 聚合 |
| 数据体检 | `scripts/data_lint.py` | 只读：结构 / 坐标系 / 范围 / NaN / 重复 + manifest |

---

## 环境要求

- **Windows**（脚本按 Windows 路径与 PowerShell 口径编写；Linux/macOS 需自行改写路径层）
- **QGIS LTR**（默认装在 `D:\QGIS`，其它位置改 `config/` 与脚本里的 PATH 前置）
- QGIS 自带 **Python 3.12**（默认 `D:\QGIS\apps\Python312\python.exe`）
  已装：numpy / scipy / shapely / networkx / matplotlib / PIL / GDAL / pypdf
- 字体（R-05 白名单）：SimSun / NSimSun / STZhongsong / FangSong / KaiTi / STKaiti /
  Microsoft YaHei / SimHei / DengXian / Georgia / Times New Roman

headless 渲染三件套必须设置：

```bat
set QT_QPA_PLATFORM=offscreen
set QT_QPA_FONTDIR=C:\Windows\Fonts
set QGIS_HEADLESS=1
set PYTHONPATH=D:\QGIS\apps\qgis-ltr\python;D:\QGIS\apps\qgis-ltr\python\plugins
```

> QGIS 自带 Python **没有 ssl 模块**，所有 HTTPS 取数一律走 `curl`。

---

## 安装

本仓库就是一个 Skill 目录（`SKILL.md` 在根）。放进宿主的 skills 目录即可：

```
<skills-root>/gis-map-studio/
    SKILL.md
    references/  scripts/  config/  assets/  tests/  backends/  archive/
```

宿主读取 `SKILL.md` front-matter 的 `name` 与 `description` 决定何时触发。

---

## 换机安装前提（先读这一节，能省掉一次「装完跑不起来」）

本技能是在一台已经配好 QGIS 的机器上长出来的，**不是开箱即用的 pip 包**。换到别人的电脑上，
下面六项是实际会卡住的地方，按此顺序排查：

| # | 阻碍 | 具体位置 | 怎么解 |
|---|---|---|---|
| 1 | **脚本里写死了 `D:\QGIS`** | `qgis_terrain.py:32/755`、`puji_contours.py:16`、`render_route_global.py:17`、`render_traffic_route_map.py:17`，`templates/` 三份参考实现，`tests/regression.py` 4 处 | 改 QGIS 安装目录时，替换脚本顶部 `PATH` 前置串与 `_app.setPrefixPath()`；或先在本机 `mklink /D D:\QGIS <真实目录>` 顶着 |
| 2 | **只能在 QGIS 自带 Python 里跑** | 7 个脚本顶层 `from osgeo import ...`；`qgis_terrain.py` 还顶层 `from qgis.core import ...` | 用 `D:\QGIS\apps\Python312\python.exe`（或对应版本），**不要**用系统 Python + pip 装 GDAL/QGIS——这条路在 Windows 上基本走不通 |
| 3 | **`config/backends.json` 五个后端全指向本机路径** | `C:\tools\qgis-mcp\`、`C:\tools\gis-universal-mcp\`、`C:\Python27\ArcGIS10.8\`、`ArcGIS\Pro\bin\Python\envs\` | 只用本地 QGIS 的话，`backends.json` 可以整份不管；要用 MCP 后端，按 `backends/<name>.md` 四步改写 `cmd/cwd/args` |
| 4 | **回归用例绑定本机数据** | `tests/regression.py` T3 要求 `~/gis_work` 下有 `cfg_TERR1~3.json` 与三张 3507×2480 成图；T5 要求 stops/plan + sha256 | 新机器首跑 T3/T5 必然红，属**预期**；只改脚本时跑 T1/T2/T4 即可，或按注释补 `skip` |
| 5 | **字体缺失 → 直接缺字** | R-05 白名单：SimSun / NSimSun / STZhongsong / FangSong / KaiTi / STKaiti / Microsoft YaHei / SimHei / DengXian / Georgia / TNR | 非中文 Windows 先装中文字体；脚本没有字体存在性预检，缺字只会在成图上暴露 |
| 6 | **外网取数有地域性** | DataV `geo.datav.aliyun.com`（国内域名）、Overpass 三镜像、DEM terrarium；QGIS Python **无 ssl**，HTTPS 只能走 `curl`，而 `curl` 会吃系统代理 | 海外环境自备边界数据；代理坏掉时会表现为「取数 timeout」而非报错，先 `curl -I` 验一条 |

另外两处整洁性问题（不影响运行，但会硌到工具链）：`scripts/templates/admin_yunnan_ref.py`、
`traffic_kunming_ref.py` 带 UTF-8 BOM，`ast.parse` 会报 `invalid non-printable character U+FEFF`；
仓库**没有** `requirements.txt` 与 CI，依赖面是 matplotlib / numpy / shapely / GDAL / scipy / networkx / PIL。

> 一句话：**先装 QGIS LTR，再用它自带的 Python 跑，路径按第 1 条改掉，其余都能容忍。**

---

## 快速开始

```bat
:: 0) 数据体检（只读，先跑再画）
python scripts\data_lint.py

:: 1) 地形图（模板法）
python scripts\qgis_terrain.py prep  --cfg config\terrain_xxx.json
python scripts\qgis_terrain.py build --cfg config\terrain_xxx.json

:: 2) 主题线路图
python scripts\route_prep_local.py --stops stops.json --out plan.pkl --key metro --label "示例主题"
python scripts\render_traffic_route_map.py --theme metro --plan plan.pkl --out out\图名_v1.png --preview

:: 3) 回归（改过脚本/配置才跑）
python tests\regression.py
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
references/
  pitfalls.md                 R/K 五字段规则表（生成前必读）+ 三零门 + 死路清单
  pitfalls-mcp.md             MCP / Windows 桥接八大坑组
  interaction-checklist.md    双模路由、G1–G8 槽位梯、三级确认门、话术
  backend-routing.md          任务类型 → 后端映射、降级链
  layout-guide.md             布局常量 / 三要素决策树 / 字号色彩
  action-guide.md             需求总账 R 系列、口径裁决 C 表
  data.md                     数据源 / 投影 / 字体 / 资产来源
  inbox.md                    新坑草稿区
backends/                     qgis / arcmap / pro / geoserver / pure-python 接入 4 步
scripts/
  qgis_terrain.py             模板法地形主脚本
  mapkit.py                   共享排版（色板 / 图例 / 比例尺 / 指北针）
  render_traffic_route_map.py 局部线路图渲染
  render_route_global.py      全域线路图渲染
  route_prep_local.py         站点 → 主路网 → snap → 最短路 → plan
  data_lint.py                只读数据体检 + manifest
  mcp_stdio_clean_server.py   MCP stdio 洁净模板（stdout 单行 JSON-RPC）
  templates/                  已验收参考实现
config/                       全部外置参数
assets/compass_north.png      指北针资产
tests/regression.py           回归用例 1–5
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
- 路径层默认 Windows + `D:\QGIS`；换机器只需改 PATH 前置与 `config/`。
- 本仓库**不含任何底图数据**。行政区划走 DataV 官方边界或自有 shp；DEM 走公开源；
  数据版权与使用条款由使用者自行遵守。

---

## 许可

MIT，见 [LICENSE](LICENSE)。

## 致谢

规则体系来自多轮实战返工（`CHANGELOG.md` 有完整留痕），其中 R/K 编号一旦分配永久不复用。
