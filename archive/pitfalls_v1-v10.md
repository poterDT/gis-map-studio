# 踩坑清单（全部来自真实翻车记录，生成前必读）

> 版本：v9（清洗版 2026-12-22）。配套：`action-guide.md`（R/K 总账与口径裁决表）、`layout-guide.md`、`data.md`。
> 维护规则：新坑追加到文末 `## vN` 节；同一根因只留一条（重复处标「↔见上」）；与现行口径冲突的旧条目以 `action-guide.md §0 口径裁决表` 为准。

## 字体
- **禁用 Source Han Serif SC**：本机 matplotlib 只有 900 字重且缺 ASCII 空格、中点、全角标点，出"豆腐块"。
- 白名单：SimSun / NSimSun / STZhongsong / FangSong / KaiTi / STKaiti / Microsoft YaHei / SimHei / DengXian / Georgia / Times New Roman。
- 图例小字/元信息行（等高距、图幅）用 **FangSong**，不要用 SimSun（曾出现整行汉字丢失只剩数字）。
- `findfont: Failed to find font weight bold for SimSun` 警告无害（自动回落 400），不必处理。

## 画布与图层
- **图框外阴影必须 zorder=-5、axes zorder=2**。阴影若 zorder=1 且在 axes 之上，会给整页盖一层灰绿蒙层（翻过车）。
- 图例/比例尺面板用不透明米白底（alpha≥0.97），半透明会透出底图显脏。
- 保存用 tmp + os.replace；文件被看图软件占用会 PermissionError，落备用名并提示，不要死循环重试。

## 图例
- 长条目（如"计曲线（100 m）"）需要面板宽 ≥0.166 页宽，0.148 会溢出边框（翻过车）。
- 条目文字 9.9pt FangSong；标题 13pt；先预览裁切放大核对文字完整，再出 300dpi。
- 模板锁死：同一图种/配色版本的边框线宽、双线间距、底色一律用 mapkit.TEMPLATES，禁止现场改样式。

## 高程注记
- **水平正排数字放在弯曲等高线上会"飘"离线**（数字下方无线，翻过车）。正确做法：沿切线旋转 + 只选低曲率点（±70m 弦上最大偏离 ≤4.6m）、|角度|≤80°。
- 注记加底图同色 bbox（pad 0.20）遮断线，避免压线。
- 配额：每条路径 round(长度/3000)，上限 2；同值注记间距 ≥700m，异值 ≥330m。
- 只标计曲线；首曲线不标，否则图面乱。

## 等高线密度与窗口
- DEM 版：gaussian sigma 3.0 平滑；丢弃小环（<1500m²）与短线（<120m）；等高距 50m、计曲线 100m。用户明确"不要太密太高级"。
- 扫描版：随机 1/4 窗口可能落在城区（等高线稀少）——提取后检查候选数量与分布，不足则换象限或平移窗口，并告知用户。
- 普吉扫描图是**双线装饰图廓+内侧坐标注记带**结构：页框(列7/行11)→粗装饰框(列565/行904)→坐标注记带→内容内界(列665/行~1015/列8192/行6526)。检测规则：全幅 th0.5 找公里格网锚点，窄带 th0.3 找簇，四边取「页框与首/末格网之间簇列表」的最内侧一条（左/上取 last，右/下取 first）。取错会把图名表、坐标注记框进地图（翻过三次车）。上边界用格网80线(行1070)近似内容顶(行1015)，仅损失约46m，窗口面积仍≈25%。

## 骨架化提取（扫描图）
- 8-连通直接建图会因对角三角产生大量伪交叉点，把长线打碎成渣（翻过车）。必须删除有角点支撑的对角边。
- 端点重连必须用**空间哈希**；O(n²) 两两比对在几万端点时会卡死（翻过车）。
- 公里格网去除会切断等高线，靠端点重连接回；**注记断口约 20–30px**，重连 gap 必须 ≥26px（gap=10 时路径碎成 <300m 短段，注记配额全灭，翻过车）。cos_min=0.5 防误接。
- 建筑实心块按连通域填充率 >0.45 且面积 >4000px 剔除；文字碎点 <28px 剔除。

## 环境与命令行（含 v2/v3/v5 重复条目，已合并）
- Python 固定用 `D:\QGIS\apps\Python312\python.exe`；import osgeo 前必须把 `D:\QGIS\apps\qgis-ltr\bin;D:\QGIS\bin;D:\QGIS\apps\qt5\bin` 加进 PATH。
- **pip 不可用**：--user 被禁、PyPI 与清华镜像均不通。只用已装库：numpy/scipy/shapely/networkx/matplotlib/PIL/GDAL/pypdf。骨架化用脚本内自带 Zhang-Suen，不要试图装 scikit-image/opencv。
- PowerShell 写中文源码：here-string `@'...'@ | Set-Content -Encoding utf8`；复杂引号禁止内联 `python -c`（必炸 SyntaxError）。
- PowerShell 写出的文件带 BOM，exec 读取时用 `encoding='utf-8-sig'`。
- Word COM 转文本用 `SaveAs2([string]$dst,[int]7)`（SaveAs 报类型转换错）；产物是 GBK，需按 codepage 936 读入再转 UTF-8。
- **QGIS Python 的 urllib 无 ssl**（`unknown url type: https`）：一切 HTTPS 请求改走系统 `curl`（subprocess，--data-urlencode data@文件）。
- Overpass 连续查询会限流（空响应/429）：按主题缓存 ov_<key>.json + 失败退避 25s + 三镜像轮询（overpass-api.de / kumi.systems / private.coffee）。
- 扫描底图研学图：整饰放图框内必遮扫描内容——**整饰一律图框外底带**（fabricated L dict 复用 mapkit 整饰函数），frame_overlap 自检=0 才交付。
- .doc 手册里的图片截图不会进文本；文本里查不到的要求可能在截图里，需另问用户或看原文档。

## 校验与交付
- verifier：`python <skill>/bin/verifier rubric check-file-format <png> --expected-ext png`；PNG 只有存在性检查，**必须另做视觉裁切放大检查**（图例文字、注记压线、比例尺刻度）。
- `pdf text-dump` 不支持 `--contains`（BAD_ARGS）——本作业只交付 PNG，用不到。
- 比例尺复核：条长页宽比例 × 图幅公里数 = 标注公里数，交付前用算术验一遍。
- 预览流程：110dpi 全图 + 四角/图例/比例尺全分辨率裁切 Read 检查，通过后才出 300dpi。
- 旧版成品不覆盖丢失：先备份或另存新名。

## v2：QGIS 原生布局路线（用户否决 matplotlib 手贴整饰后启用）
- **出图引擎 = QGIS Desktop 打印布局 API**（QgsLayout + 原生 ScaleBar/Picture/Shape/Label），不是 `qgis-ltr-designer.bat`（那只是 Qt Designer 表单设计器，不出图）。
- GUI Python 控制台 exec 重脚本会卡死 UI（join/label 在 UI 线程）；改用 **headless**：`QT_QPA_PLATFORM=offscreen` + `QT_QPA_FONTDIR=C:\Windows\Fonts`（offscreen 字体库默认为空 → 全部文字豆腐块，翻过车）+ `QgsApplication([],False)` + `setPrefixPath('D:/QGIS/apps/qgis-ltr',True)`。
- QGIS 自带 Python **无 ssl**（https urlopen 报 unknown url type）→ 网络抓取一律 curl.exe。
- 3.44 API 差异：`QgsLayoutItemScaleBar.setStyle("Double Box")` 字符串；`setLabelVerticalPlacement(LabelAboveSegment/LabelBelowSegment)`；`SegmentSizeFixed` + `setNumberOfSegments`；无 setPreferredSegmentWidth。`setFrameStrokeWidth` 收 **QgsLayoutMeasurement** 不是 QgsLayoutSize。`setLabeling` 收 **QgsVectorLayerSimpleLabeling(pal)**。`sizeWithUnits()/positionWithUnits()` 无参。QFont 第二参必须 int。
- **QgsLayoutItemLegend 自动尺寸不可靠**（resizeToContents 后仍溢框/漏行）→ 图例改用原生 Shape+Label 手工排布，尺寸完全可控；边框族（双线奶油/无框/单线彩框+偏移阴影）按套随机。
- **QgsLayoutItemMap 会按 extent 宽高比自缩 item 尺寸**：setExtent 后必须 `layout.refresh()` 再读 `positionWithUnits()/sizeWithUnits()` 拿真实矩形，据此放北针/图例/比例尺/阴影（否则比例尺飘到页外、阴影错位，翻过车）。
- 扫描提取的 npz 坐标是**窗内局部坐标**，转地图坐标必须加窗原点 (wx0,wy0)，否则内容挤左上角、右下空白（翻过车）。
- 比例尺整段放**图廓外下缘**最稳（不压线）；段长用 `pick_seg`：total_km = 70mm × km_per_mm / 4，取 ≤total 的最大整齐值（公式写反会选出 200km 段撑爆页面，翻过车）。
- 手册 ex3 的 **YNKM1.img 已是配准成品**（Xian80 CM102E，但 crs().authid() 为空）→ `rl.setCrs(EPSG:4326)` 后才能与 WGS84 POI 同框（OTF 不认空 CRS，底图整层消失，翻过车）。gpsdata.DBF 是 15 个学生 GPS 点，dwx.txt 才是 5 个命名控制点。
- 行政县级边界：DataV `areas_v3/bound/<省码>_full.json` 拿市，再逐市 `_full.json` 拿县并打 city 标签；curl 逐条抓（QGIS python 无 ssl）。
- Overpass 镜像 maps.mail.ru 查询带 way 会 504；只查 node + 小 bbox + timeout25 才稳。
- MCP 桌面打字：cu.type 会把 `-` 和 `\` 打重（路径变 2026--12--21）→ 长路径一律剪贴板 ctrl+v；仍不稳就直接 headless，别在 GUI 控制台耗轮次。

## v3：研学线路 MCP 取点版（2026-12-21 翻车记录）
- **Overpass 三镜像已死**（502 满载/空响应）、Nominatim 挂起空返回：POI 坐标改走地图 MCP `route_plan_v2`（place 起终点，返回经纬度+分段路名里程）。禁止再试外网取点浪费轮次。〔清洗补：kumi 镜像 2026-12-21 曾偶可用；仍以本地缓存优先，限次尝试，不做三镜像轮询。〕
- MCP 返回 **GCJ-02**：叠加 WGS84 配准扫描前必须逆解换算。逆解里 `_tl`=transformLat、`_tg`=transformLon，**swap 一次偏移方向就反**（偏差 687m、snapping 全错、里程乱）。换算后必须与 OSM 同名 way 质心比对（应 <50m，实测 16.8m）。
- snapping 入口偏差：校区 80–310m、公园门口 300–660m 属正常 → 显示折线加「站点↔snap 入口连接线」保证线到达圆点；**>700m 或某段里程数倍于 MCP 段里程 = 路网空洞**（OSM 缓存缺滇池西岸高海辅道、西华北路桥 → 21km/9.5km 绕行）。先合并 pkl `unnamed_roads`（UTM 32648→4326）补小街道；仍绕就换校区/换点（三中呈贡校区出底图纬度下界、金殿/西山拉爆纬度跨度，均换掉）。
- 无向图最短路忽略单行线，里程比 MCP driving 短 10–40% 属正常；**数倍差异才是空洞**。MCP 里程只作交叉核验，图例里程=绘制折线实长。
- 窗口 aspect-fit：纬度跨度×框比(≈2.05) > 底图宽(24.65km) 时 clamp 出**灰边**。margin 三档收缩 (0.016/0.014)→(0.008/0.006)→(0.004/0.003)，仍不合比则兜底取底图全宽、纬度按框比反算居中。
- 站点注记避让框 w/h **必须按 dpi 与窗口 ppm 换算**（ch_px=fontsize*dpi/72，ppm=框高px/图幅米数）；写死像素常量在大窗口下框估小→注记叠字（翻过车）。
- 图例 meta 单行超框宽：拆两行 + width=0.20 + row_h=0.032；底图来源注记行 y=0.016 避开图例框下缘（0.026）。
- 比例尺 `nice_bar_km` 系数 0.16 + 四分之一整数系列 (0.4/0.8/2/4/8/20…)，避免 1.25/3.75 小数刻度（翻过车）。
## v5：模板法地形图（qgis_terrain.py，2026-12-21）
- 70011-12.img 是**单波段二值 0=墨 1=纸**（无调色板）；方向反了或多掩膜索引错会全 0 候选。实证等高距 2.5m/计曲线 10m（verified.json 20 条），SKILL 正文的 10/50 对该扫描不成立；elev_full.json 1788/1808 是占位 2002.5 禁用。
- 扫描矢量化在注记/交点处断线：keep 路径极碎（1120 条 <30px）。**端点接续必须"面对面"门**：gap 向量与 a 外向同向(≥0.6)、与 b 外向反向(≤-0.6)，半径 45px；只按方向 cos 门会把邻线横向误接成"疙瘩"。
- 粗计曲线用线符号渲染必出"毛毛虫"（叠线段双绘+圆帽鼓包）→ 改 **shapely buffer+unary_union 面填充**；buffer 必须用**地图米坐标 mp** 不是像素坐标 p（用 p 几何落图幅外整层消失，翻过车）；半径=半线宽mm×m_per_mm（本幅 4.2m）。idx 短残段 <45px 丢弃否则孤立粗点。
- 水域签名=水平虚线行周期≈25px（活跃行≥4、行距 4–40px 占比≥0.5）；closing(ink,4) 会把虚线填实使水域消失，禁止。居民区=左下 45° 3 链晕线 closing4 固化，门 extent≥0.45/rect≥0.55/ch[m]≥0.45；面积门别拍 2500（真实村块 1248–2475px² 全灭→图例撒谎）。
- QgsPalLayerSettings 无 OverPoint 枚举：placement=AroundPoint + predefinedPosition=OverPoint；Curved 注记配 upsidedownLabels=Upright 防倒字。
- 点层只用于注记载体时必须设隐形 marker（size 0+outline no），否则默认渲染器露粉圆点。
- 〔重复条目已合并至「环境与命令行」节〕Edit 工具偶发 "Native execution failed" 仍适用：重试或改脚本替换。

## v4：研学线路图改走「矢量交通分布图底板」（2026-12-21 用户定稿口径）
- 用户否决 v3（扫描底图+叠加红线）：“我要最终是这种效果的，而不是你在上面用线条随便画的这种”→ 参考图「昆明旅游景区交通分布图_新配色」= 矢量底板（#F4ECDD/蓝分级路网/枕木铁路/双线框图例/四角星指北针/白底比例尺）。**研学线路图默认用 `scripts/render_traffic_route_map.py`，`render_route_map.py` 仅留作扫描底图备用。**
- 该参考底图**不画水面**（滇池位置像素=底色 #F4ECDD），别自己加湖面图层。
- 三件套定位用占用栅格：520×340；重要素（公园面/POI/站点/线路）权重 40、轻要素（道路/铁路）权重 1；**打分前外扩 0.4% 安全边**（脚本实测 `box_score(bx0-0.004,…,w+0.008,…)`；不外扩时比例尺白衬垫会啃到小公园边角）〔清洗：旧写 0.6%，以脚本 0.4% 为准〕。角区互斥优先：图例右上、指北针左上、比例尺右下；角区最优点权重 >1500 才全幅兜底（实测：高校/中小学角区可放；景区角区被铁路/公园占满 → 兜底到左侧空白，四周零遮挡）。〔⚠ 已被 v5 硬 score==0 全幅扫描取代，仅存档〕
- 比例尺白衬垫矩形 **必须与搜索框同尺寸**（SB_W×SB_H=bar+0.062 × 0.072，alpha=1.0）；曾经衬垫比搜索框高 0.009 → 压到公园边界、且 alpha0.9 透出底下路线的“鬼影”像印刷缺陷。
- 站点注记错配是最大坑：单行名（11~13 字≈1.2km 宽）挤不进密集簇 → 被推到别的圆点旁边（“5 号旁边写云南民大”）。解决：① 1.6 km 内邻居≥2 → 认作拥挤簇，带括注长名拆两行（主体/括注），并朝“远离簇心”方向首发候选；② 注记离点位 >14 pt 自动画 0.75pt 细引线；③ 试排用 commit=False，先比较再落子。
- `get_window_extent` 后 **按白描边线宽外扩 bbox**（1.5pt 描边→外扩 1.5pt+），否则后放注记的“人/民”等首字被邻字描边糊掉。
- 与站点同名或 <300 m 的底图 POI（如 圆通寺/翠湖公园）点与注记一起跳过，避免双份；公园面仍保留（只跳公园名注记）。

## v5：三件套「零遮挡」硬约束（2026-12-21 用户再次追责后定稿）
- 用户原话：“图例以及比例尺不能遮挡主图”。v4 首版允许轻要素重叠（univ 图例 light 271 / 比例尺 95；school 图例 378 / 指北针 219 / 比例尺 305；scenic 比例尺 264）→ 被否。**新红线：图例/指北针/比例尺的包围盒（含白衬垫、白描边、阴影）与任何道路/铁路/公园/POI/站点/线路的重叠像素必须 = 0，不是“尽量少”。**
- `search()` 改为全幅扫描、硬约束 `score==0`、在零占用候选里取离模板锚点（图例右上/指北针左上/比例尺右下）最近者；**只有打印 WARN 说明该图确实不存在零占用位**，禁止默默退化交付。
- 落位顺序：**图例 → 比例尺 → 指北针**（比例尺是“长横条”，在城市路网里最难塞，先占；指北针最小最后补位）。比例尺在能零占用的整数刻度 1/2/3/4/8 km 里取 bar 最接近图宽 20% 的（univ/scenic 实测 1 km/4 km 才零占用，2 km 会压路）。
- 密集城区（school，14.18×9.09 km 路网）几何上根本没有 0.140×0.2625 的空白口袋（实测最大空白块仅 0.183×0.133）→ **用 `--legend-strip`**：图框收窄 FW 0.91→0.72〔历史值：v6 已改 FW=0.70〕，右侧白边成为“整饰栏”（指北针栏顶、图例栏中、比例尺栏底，全部在图框外 → 零遮挡由构造保证）。图例必须放在**独立坐标轴**并沿用原数据单位（1 单位=0.91 fig 宽 / FH fig 高），否则会随 FW 缩小把“研学线路”等字挤到边框上。整饰栏模式窗口会自动变窄（school 14.18→11.22 km，路线 bbox+pad 仍保证在窗内）。
- 验收：渲染日志中每个件必须是 `score 0 (heavy=0 light=0)`；带 WARN 的图不许交付。strip 模式须人眼复核图例文字没有贴/出内框线。
- 小字号缺字坑：**SimSun(simsun.ttc) 在 matplotlib ≤11pt 时“千米”两字不渲染（无报错、无 warning，图上直接空白）**；比例尺单位“千米”改 `family="SimHei"`（实测 10pt 正常），数字仍可用 SimSun。交付前务必放大看比例尺单位在不在。
- 成品命名：`作业N_<主题>线路规划图_v5.png`（v4 及更早作废）〔⚠ 已被现行命名 `作业N_颜色_图名_vN.png` 取代，见 action-guide C5〕，300dpi 3507×2481；一次 present 一张。

## v6：右栏只放「图例+比例尺」，指北针回图内；浅绿/浅紫/浅蓝底版（2026-12-21 用户二改；v5 的 strip 版式同时废止）
- 用户改口径：“右边的区域单独开一行放空白区；指南针放在页面内部，只把图例和比例尺放空白区；然后按这个底图背景重做”（参照件＝`作业2_浅绿_四川省行政区划图_v3.png`：图框收窄到左侧、指南针在图内、图例在右侧白边、底色浅绿）。
- 命令：`--legend-strip --bg green`。`--legend-strip` 含义已改：图框 FW=0.70（右栏约占 25% 页宽），**右栏只放 图例（上）+ 比例尺（下），整组竖直居中**；**指北针回到图内**，用占用栅格 `search("compass 图内")` 零占用择空（school 实测零占用位置在窗口上部中段 (0.454,0.774)）。`--bg green`：框内底 `#EFF6EC`、图例面板 `#F6FBF3`（从四川图 v3 采样），页面仍白；公园面 `#D3E5C6` 在浅绿底上对比够用，不必改色。
- 比例尺衬垫色 `SB_BG`：strip 模式/棕底＝white；图内+绿底＝PANEL（否则浅绿底上会出现一块白补丁）。
- 改右栏版式时记得：图例物理尺寸不能变（独立坐标轴 legax 沿用图内版数据单位 1 单位=0.91 fig 宽 / FH fig 高），直接把它画在 ovs 里会随 FW 缩水把“研学线路”挤到框线外。
- `--bg purple`（2026-12-21 追加）：框内底 `#F3EEF9`、图例面板 `#FAF6EC`（从 `作业1_浅紫_陕西省行政区划图_v3.png` 采样；等高线浅紫 v2 用的是 `#EFE9F5`，以行政区划 v3 为准）。浅紫版三主题都走 `--legend-strip --bg purple`：univ 窗口 9.53×7.93 km、比例尺 2 km、指北针图内零占用 (0.098,0.818)；scenic 窗口 15.58×12.97 km、比例尺 3 km（4 km 装不进右栏 0.304 ov 宽）、指北针 (0.074,0.898)；school 同前（11.22×9.09 → 现 FW0.70 口径 10.91×9.09 km、2 km）。
- `--bg blue`（2026-12-21 追加）：框内底 `#EDF3FA`、图例面板 `#F7FAFD`（从 `作业3_浅蓝_贵州省行政区划图_v3.png` 采样）。底色四选：brown（米棕 palB 默认）/green/purple/blue，均配 `--legend-strip` 出 v6 版式；各主题窗口与比例尺随 FW=0.70 重算（scenic 浅蓝＝15.58×12.97 km、3 km）。

## v7：扫描水域提取最终法＝flood 屏障泛洪（2026-12-21 TR 幅多轮死路后定稿）
- **死路清单（勿重试）**：① 全局 closing 种子→整窗纸面；② bbox 内 closing 2/3/4/6→岸线扫描断口宽于闭运算仍漏；③ 行纹理 dot 链+矩形闭运算→阶梯状假岸线+矩形洞（用户嫌 AI 痕迹）；④ dot 链门太弱（每行≥4 短段）→全窗活跃行；⑤ 长 dot 链门+closing(27,61)→库名文字列切断链、横闭桥接邻线。
- **正解 flood**：bar=ink&~dot（dot=短段≤6px+邻 gap≤15+非 45° 晕线链+**垂直隔离**：y±4 同列墨占比≤0.2）；bar 膨胀 it=6 封断口；纸面连通域取种子所在 comp；再膨胀 it & ~bar 还原岸线内缘；closing9 吸 dot/文字；fill_holes 后只回填 <2500px² 小洞（文字字腔）；最后 ∩ water_boxes 裁掉侧漏。rings_of 用 matplotlib allsegs 取外环+洞环，poly_layer 支持多环。
- **垂直隔离是关键判别**：水 dot 行距≈25px 垂直孤立；数字笔画垂直连续→留作屏障。若把数字也当 dot 移除，岛/半岛岸线在高程注记处断口→泛洪漏进陆地→"岛洞"消失（holes 0 假象）。
- **稀疏 dot 区会被膨胀连成墙**：长 dot 链门版 dot 掩膜漏掉上半库稀疏点→dil6 把残留 dot 连成屏障墙切断泛洪（bbox y0=241 假截断）。垂直隔离版恢复稀疏点→水域完整到窗顶。
- **半岛≠岛**：目检宽视图确认 1948.4 环是半岛（颈部连右岸），holes 0 正确；别为"补洞"填掉半岛。红边叠加图（mask edge 染红贴扫描）是定位漏点/截断的唯一可靠手段。
- water_boxes 只裁侧漏（左坝线 x0、右岸端 x1），不塑造岸线；box 边切到水道会留直线段→x1 取未裁 comp 的右岸端（dil6 实测 2821→取 2830）。
- 补丁脚本切片赋值写 `seg = idx[st]:idx[en]+1` 是 SyntaxError→必须 `slice(...)`；py_compile 先验再跑 prep/build。
- **图名口径**：手册 ex3 官方地名＝昆明市西山区普吉（70011-1.tif），但用户模板（云南普洱地形图.png/.jpg，jpg 为雷喜蓉作业、含西北沙河水库/大坝＝同一水系）署名普洱；用户明确"我要的是普洱不是普吉"→交付图名一律「云南普洱地形图（X幅）」，cfg.title 控制；数据源不变。别按手册地名自作主张署名。

## v8：交互与需求坑（2026-12-22 清洗新增；协议见 action-guide §3）
- **地名/图幅名先核对原件**：手册写「普洱」，曾误读成「普吉」连出三张废图并反复返工 → 建「专名表」逐字核对（放大读扫描件）；疑义先问，核对不过不开工。
- **换色只换 `--bg`**：用户说「西南幅换成浅蓝色」就只动颜色不动内容；文件名带 `作业N_颜色_图名_幅名_vN`，交付前对照用户原话逐项打勾。
- **「全局版」≠ 局部窗**：`--pad 1300` 是线路 bbox 局部窗；用户说全局/全域/整幅 → `--window global`（全要素外包框+450m 边；绿道版 34.38×28.63 km）。
- **自拟主题先查排除项**（本轮排除：研学、景区），给推荐+1–2 备选不列长菜单；主题必须同步改 `THEMES`（title/pt_label/stop/route_label）与图例文案，交付前全文搜旧文案（如「研学线路」「高校」）是否残留。
- **模糊需求不得直接开工**：最小规格集 M1–M4 缺项先问（≤3 问、带默认与选项）；M5 配色/M6 交付规格用默认不问；问齐即停并输出规格确认单。
- **手册模式优先级**：用户当轮明确指令 > 手册 > 用户历史定稿 > SKILL 红线 > 默认模板；手册与 Skill 默认冲突以手册为准并记录。
- **旧主题脚本不换名**：`THEMES` 里 key 与文件名/图例文案要一致；新主题用新 key 新 plan pkl，不覆盖 `route_plan_skill.pkl`。

## v9：路网建图、站点取点与全域窗（2026-12-22 绿道全域版实战）
- **pkl 结构坑**：`roads` 是 dict 名称→[LineString]（trunk/primary/secondary 三层），`rails` 是 dict 名称→[LineString]，`unnamed_roads` 是 list，`parks` 是 dict 名称→shapely Polygon（取代表点用 `representative_point()`），`tour/pow/peaks` 是 dict 名称→(x,y)。对 dict 直接迭代/`np.vstack` 会 `could not convert string to float` / `'str' object has no attribute 'coords'` → 先 `type()` 再写 `.values()`/`.items()`。
- **建图源用投影主路网**：把 `km_roads_rails_v2`（trunk/primary/secondary/unnamed）UTM→WGS84 建无向图（haversine 权重）。OSM 全量路网（含 residential/unclassified/tertiary）局部连通性差、snap 易落孤立支路 → 实测 世博园→昙华寺 17.65 km（正解 6.33 km）、海埂大坝→民族村 21.8 km（正解 1.62 km）、昙华寺→官渡森林 16.75 km（正解 6.72 km）。判据：某段里程 > 直线×2.5 或数倍于常识 → 查 snap/换建图源。
- **本地 UTM 站点不再 gcj2wgs**：`km_layers` 的 parks/tour/pow/peaks 是 EPSG:32648 坐标，转 WGS84 直接用；只有地图 MCP 返回点才逆解（否则偏 ~500 m）。
- **选点先跑 dev 表**：station→最近主路网节点距离。绿道版实测：新河湖滨生态湿地 303 / 西华公园 118 / 翠湖公园 303 / 莲花池公园 102 / 月牙潭公园 455 / 昆明植物园 223 / 昆明瀑布公园 181 / 世博园(parks) 657 / 昙华寺公园 538 / 官渡森林公园 147 / 巫家坝运动公园 111 / 西亮塘湿地公园 428 m（全部可用）。淘汰：海埂大坝 1753、云南民族村 1458、世博园(tour) 1018、西山风景区 2687、西山龙门 4004、郊野公园 1269、云南民族大观园 2305。
- **全域窗实现**：`--window global` 取全部路网+铁路+公园+POI 外包框 +450 m 再 aspect-fit；strip 模式 ASPECT=1.201 下窗口 34.38×28.63 km 完整覆盖（数据 33.48×27.17 km）。非 strip 1.561 会左右各留 ~4.7 km 空带，不推荐。
- **strip 框比**：FW=0.70 → ASPECT=(0.70×11.69)/(0.824×8.27)=**1.201**（旧文档 1.235 是错的，已改）。
- **站点注记**：近停靠点 300 m 内背景点剔除（`near_stop`）；翠湖站附近 昆明动物园(838m)/圆通寺(878m) 不会被剔，属真实相邻地理，可接受；站点标签仍按拥挤簇/引线机制处理。
- **预览门**：先 `--preview` 110 dpi，确认日志 `[compass 图内] score 0`、无 WARN、`labels/road labels` 数量正常，再出 300 dpi。
- **命名**：`作业1_浅紫_昆明城市绿道骑行线路规划图_v1.png`（作业1 浅紫 / 作业2 浅绿 / 作业3 浅蓝）。

## v10：数据层体检与回归（2026-12-22 清洗制度）
- 数据层**不清洗只体检**：`scripts/data_lint.py` 只读打印 pkl 结构/keys/坐标/bbox/NaN/重复并写报告 JSON；原始数据不改，历史成图可复现。
- 每次取数前跑一次 lint；体检脚本报错或结构变化（如某层变 list/dict）→ 停下查原因再出图。
- 改 Skill 后跑回归：①行政区划（浅紫）②地形手册样式（普洱梅子湖幅）③线路局部版（高校研学 v6）④线路全局版（绿道骑行）⑤模糊需求 1 条（应走澄清而非开工）。
