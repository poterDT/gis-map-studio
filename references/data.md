# 数据源与环境清单（已验证参数）

## 运行环境
- Python：`D:\QGIS\apps\Python312\python.exe`
- GDAL/osgeo 需 PATH 前缀：`D:\QGIS\apps\qgis-ltr\bin;D:\QGIS\bin;D:\QGIS\apps\qt5\bin`
- 已装：numpy、scipy、shapely 2.1、networkx 3.7、matplotlib(Agg)、PIL、GDAL/osgeo、pypdf。**pip 装包不可用**（见 pitfalls）。
- 字体白名单见 pitfalls.md。

## 等高线地形图任务（默认数据源：手册口径）
- **普吉 1:10000 地形图**（练习3 / ex3）：
  - 原始扫描：`F:\ARCGIS数据\实习数据\ex3\70011-1.tif`（8898×7125，二值 0/1，无坐标）
  - **已配准二值图（首选）**：`F:\ARCGIS数据\实习数据\ex3\70011-12.img`
    - 投影 Xian_1980_Degree_GK_CM_102E，像素 0.847 m，8895×7127
    - 备选 `70011.img`（同投影无带号前缀）、`70011-11.img`（zone 34 带号）
  - 内容内界由脚本运行时检测（双线装饰廓取最内侧）：列665..8192、行1070..6526，约 6.37×4.61 km；**1/4 窗口 ≈3.18×2.31 km**
  - 图面：西部山地等高线（高程约 1900–2230 m），中东城区；公里格网 1 km
  - 高程判读：读提取目录 `crop_gray.png` 上的计曲线注记与高程点，**禁止编造**
- 备选 DEM 方案（用户明确指定时才用）：AWS Terrain Tiles (terrarium) 普洱糯扎渡，
  模板 `scripts/templates/contour_dem_ref.py`（数据 npy 在原会话工作目录，需重新下载瓦片）

## 交通分布图任务
- 手册数据（ex3）：`YNKM.JPG`（昆明旅游休闲地图扫描 4387×4691）+ `gpsdata.DBF`（GPS 控制点，WGS84）
  - 主题示例：景区分布、公园分布、医院分布等
- 路网/POI 现势数据：**优先本地缓存 `_map_work\km_osm.json`**；Overpass 外网多已不可用（见 pitfalls v3/环境节），仅 kumi 镜像限次尝试；
  模板 `scripts/templates/traffic_kunming_ref.py` 内含昆明数据准备与分级路网画法
- 主题可换（景区/医院/公园/绿道等），城市可换；线路必须来自真实路网数据
- 配色模板（示意图阶段）：traffic_green（浅绿底 #EDF6DE + 蓝水系 + 分级路网），图例样式锁 mapkit
- **※ 2026-12-21 起线路/交通分布默认改 palB 矢量底板（米棕 #F4ECDD / `--bg green|purple|blue` 可选），见 pitfalls v4/v6 与 render_traffic_route_map.py**

## 行政区划图任务
- 云南（手册数据）：
  - `F:\ARCGIS数据\实习数据\ex4\云南县界.shp`（WGS84，字段"所属州"/CHINESE，按州融合成州市级）
  - `F:\ARCGIS数据\实习数据\ex2\Exec2\云南县界prj.shp`（投影版）、`云南县城prj.shp`（驻地点）、`云南道路prj.shp`
  - 模板 `scripts/templates/admin_yunnan_ref.py`（UTM 47N 投影保证比例尺准确，16 州市色板与图例顺序已定）
- **其他省份**：阿里 DataV 行政区划 GeoJSON（工具获取，禁止手画边界）：
  - 省界+市界：`https://geo.datav.aliyun.com/areas_v3/bound/{省adcode}_full.json`
  - 例：四川 510000、贵州 520000、广东 440000、陕西 610000
  - 用 web_fetch/curl 下载后 shapely 读取，投影到该省中央经线 UTM 再成图
- 配色模板：admin_green，色块唯一值 + 双线框图例（两列），图例顺序可按地理方位重排

## 统一整饰资产
- **指北针（全套图唯一）**：`assets/compass_north.png`（400×400 RGBA）
  - 来源：QGIS 符号库 NorthArrow_05，经 MCP/工具提取渲染，非手绘
  - 原始候选库：`D:\arcmapzuoye\制图成果\_指南针候选\`（13 个 QGIS 符号渲染件）
  - 更换唯一途径：用户明确指定新编号后替换此资产文件，全套图同步
- 图例模板：`scripts/mapkit.py` 的 TEMPLATES（contour_brown / traffic_green / admin_green）

## 参考成品（风格基准，勿覆盖）
- `D:\arcmapzuoye\制图成果\云南普洱局部地形图_糯扎渡库区_棕色版.png`（棕色等高线版式基准）
- `D:\arcmapzuoye\制图成果\昆明旅游景区交通分布图_新配色.png` / `_清爽版.png`
- `D:\arcmapzuoye\制图成果\云南省行政区划图_新配色.png`
- 用户桌面参考：`<用户桌面>/昆明旅游景区交通分布图_新配色.png`（米棕底 #F4ECDD 取样源）

## 手册位置
- `F:\ARCGIS数据\实习文档\`：ex1–ex5（ex3=配准+矢量化等高线+点位提取；ex2=属性/GPS；ex4=融合/投影）
- 手册文本转换件在原会话 `_map_work\_手册_*.txt`（GBK→UTF8 已转）

## 普吉扫描实证补充（2026-12-21 会话）
- **等高距实证：首曲线 2.5 m、计曲线 10 m**（图廓外注记"1985国家高程基准，等高距为2 5米"，小数点二值化丢失）。渲染用 `--interval 2.5 --index-every 10`；旧"10/50"假设作废。
- 粗线判据：summary 的 width 不可靠；用 `compute_widths.py` 产 `widths.json`（简化顶点 EDT×2 的 p50），**p50>=3.4 为计曲线**（首曲线 2.0/2.83，计曲线 4.0/4.47）。
- 高程锚定高效法：读裁切放大图上的**高程点**（带 dot 的散点注记），`auto_anchor.py` 取最近计曲线（keep 且 p50>=3.4）、值=round(v/10)*10；比沿剖面数线可靠（注记断口/蜿蜒会破坏节律计数）。
- 城区地物（道路/房屋/晕线/田埂）不是等高线：`filter_contours.py` 产 keep_pids（等高线）与 detail_pids（地物）；渲染 `--keep-pids`+`--detail-pids` 把地物画淡色细线底图细节，**压线统计只计等高线**。
- 压线红线 150 m 只对"城区角稀疏窗"可达：普吉城区核心约 sheet px x3560-5930、y3240-6300；窗口左上/左/左下须落在城区（如 BR 象限 4429,3798 实测 94/21/0 m）。山地象限任何整饰位置都超阈值。
- 扫描碎路径注记：`--min-label-len 120 --max-dev 10 --label-hw 80` 可出 4 个左右注记；默认 4.6/112 会 labels=0。
- OSM Overpass 可用镜像：`https://maps.mail.ru/osm/tools/overpass/api/interpreter`（需浏览器 UA）；overpass-api.de 常 406/502，kumi/private.coffee 500，osm.ch 仅瑞士。

## 昆明线路图本地数据（_map_work，2026-12-22 清洗补录）
- `km_layers.pkl`：`parks`(dict name→Polygon, 40) / `tour`(dict name→(x,y), 18) / `pow`(dict, 23) / `peaks`(dict name→(x,y), 24) / `bbox`；**坐标 EPSG:32648 (UTM 48N)**；parks 取点用 `representative_point()`。
- `km_roads_rails_v2.pkl`：`roads` = dict{hw: dict{name: [LineString]}}（trunk/primary/secondary）、`unnamed_roads` = list[LineString]、`rails` = dict{name: [LineString]}；同为 UTM 32648。
- `km_osm.json`：5895 elements；可挖 museum/historic/marketplace/tea/flower 等 POI（无现成坐标字典，需解析 node 坐标）。
- `route_plan_skill.pkl`：旧三主题（历史 key：univ/school/scenic，已冻结不再新增）×{label, stops[6], draw, km, legs}；**不覆盖**。
- `_set7\route_plan_greenway.pkl` + `stops_greenway.json`：绿道骑行主题（12 站，主路网最短路，legs sum 71.43 km，draw 77.83 km）；GM 点 WGS84。
- 建图规矩：用 `km_roads_rails_v2` 主路网建图（不要用 km_osm 全量图）；站点 dev 先体检（见 pitfalls v9）。
