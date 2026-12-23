# CHANGELOG — gis-map-studio

> 版本规则：每单结束或规则层大改 +1；破坏性/结构性变更说明迁移方式。原始证据（archive/）不改，只增。

## v10 — 2026-12-22 · 浅黄配色族 + univ 主题回归 + 三幅实战

**背景**：用户切到本技能重做三幅作业（行政区=湖南；地形=云南普洱手册模板法；路线=昆明高校 6 校），统一指定浅黄底；地形标题按用户令去掉幅别括号。

### 配置/脚本（非破坏，纯新增）
- `scripts/mapkit.py`：TEMPLATES 新增 `contour_yellow / traffic_yellow / admin_yellow`（bg `#FBF3D5`、panel `#FFFCF0`、ink `#2B2416`、rule `#8A7440`）。
- `scripts/render_traffic_route_map.py`、`scripts/render_route_global.py`：`--bg` choices 增加 `yellow`。
- `config/graphics_defaults.json`：traffic.bg 增加 `yellow: {land:#FBF3D5, panel:#FFFCF0}`。
- `config/traffic_themes.json`：加回 `univ` 主题（title 昆明高校路线规划图 / pt_label 高校 / route_label 大学路线 / stop `#6A3FB5`）；scenic、greenway 不变。原 v9 去学生化条目以本条为准（univ 恢复注册）。
- `scripts/render_route_global.py` 新增 `--compact-stops`（全域版站点防叠）：站点圆点缩至 `global_stop_s=96`、字号 `global_stop_fs=7.0`，显示空间贪心错位（环半径 2–42pt×16 向，间距 `global_stop_gap_pt=1.6`），位移 > `global_stop_leader_pt=12pt` 才画引线+锚点（小位移不叠加锚点）；占用栅格 / 注记避让 / SYM_ALL 均改用错位后坐标 `MARK_XY`。`config/graphics_defaults.json` traffic 节同步 4 个键。用户否掉「局部窗」，要求全图版（R25）。

### 产物（300dpi PNG，3507×2480/2481）
- 作业1_浅黄_湖南省行政区划图_v1.png：DataV 430000_full（14 市州）+ `admin_yellow`；三要素 overlap 全 0.000。
- 作业2_浅黄_云南普洱地形图_v1.png：`qgis_terrain.py` build（ex3 `70011-12.img` 东北 1/4 幅、window [4428,1074]、water_mode flood）；图名去幅别；`export 0`、occl_m 0、labels 27、res 2。日志含 GDAL `ERROR 6` 但成图完整（见 inbox）。
- 作业3_浅黄_昆明高校路线规划图_v1.png：`render_traffic_route_map.py --theme univ --legend-strip --bg yellow`，route_km 17.81，compass score 0，无 WARN。（局部窗，用户随后否掉）
- 作业3_浅黄_昆明高校路线规划图_全域_v1.png：`render_route_global.py --theme univ --window global --bg yellow --compact-stops`，全要素外包框 43.81×28.07 km，图例/比例尺 8 km/指北针 score 0，labels 105，route_km 17.81；站点簇 3/4 相距 314 m 原会压盖（3 被 4 遮住），compact 后 2×2 错位 ≤8pt，数字全部可读。

### 回归与回写
- `tests/regression.py` 115/115 PASS；`data_lint.py` LINT PASS；verifier 三张均 passed。
- `references/inbox.md` 新增 4 条（浅黄色口径 / ERROR 6 判读 / 图名覆盖 / 旧 pkl 沿用）。

## v9 — 2026-12-22 · 通用化改造（去学生专用 + MCP 通用底座）

**背景**：技能原为特定实习场景三图定制；本次改为面向所有用户的通用 GIS 生成底座，接入 QGIS / ArcMap / ArcGIS Pro / GeoServer / 纯算法 MCP 后端，并新增三级确认门。

### 定位与文档
- **skill 名/目录**：`gis-homework-maps` → `gis-map-studio`；SKILL.md 全文重写为通用版（v9）。
- **交互协议**：槽位梯改为 G1–G8（任务类型/数据/范围 CRS/主题样式/后端/输出/并行/迭代）；新增**三级确认门**（门1 规格确认单 → 门2 用户「开始生成」→ 门3 信心不足先提醒、用户第二次「继续生成」才执行）。
- **新增** `references/backend-routing.md`、`references/pitfalls-mcp.md`（MCP/Windows 八大坑组）、`config/backends.json`、`backends/{qgis,arcmap,pro,geoserver,pure-python}.md`、`scripts/mcp_stdio_clean_server.py`（stdio 洁净模板）。
- **去学生化**：删除 `univ`/`school` 主题与「高校/研学/作业/学生」措辞；`config/traffic_themes.json` 仅留通用主题（scenic/greenway）；渲染脚本图例文案改读 `route_label`（默认「主题线路」）；`route_prep.py` label 改读主题配置；测试期望同步。
- 命名规范：`图名[_颜色][_幅名]_vN.<ext>`；配色序号改为「第1套浅紫/第2套浅绿/第3套浅蓝」。
- 历史证据留 `archive/` 只读；历史数据 key 保留（`route_plan_skill.pkl` 的旧 key 不改数据）。

### 兼容性
- 旧主题 key `univ`/`school` 的渲染入口移除（数据仍可从旧 pkl 读取，但不再作为主题注册）；新主题在 `config/traffic_themes.json` 注册。
- 回归口径：T1 主题期望改为 scenic/greenway；其余口径不变。

## v8 — 2026-12-22 · 规则资产清洗（用户 7 步清洗方案）

**背景**：技能经 3 套×3 份作业、地形模板法三幅、绿道全域版实战后，pitfalls 膨胀为 v1–v10 时间线（96 条）、action-guide 与 SKILL 多处重复、脚本参数散落硬编码。用户下达 7 步清洗令：洗规则层，不洗原始证据层与数据层。

### 规则层（清洗对象）
- **新增 `references/cleaning-ledger.md`**：清洗底账 190 条（AG 44 + SK 21 + PF 96 + SC 29），字段 id/原文/来源/类型/证据/拟归并/状态；去重 9 组、冲突裁决 C1–C10、时效条目标日期、旧脚本标 deprecated。
- **重写 `references/pitfalls.md` → v11 规则版**：v1–v10 压成 **R-01…R-12 红线 + K-01…K-16 坑规则**，每条五字段（触发条件/动作/验收/证据/落点文件）+ 三零门 + 死路清单 + 操作提示（一次性经验降级）。原文存 `archive/pitfalls_v1-v10.md`。
- **新增 `references/interaction-checklist.md`**：入口判定、手册模式八步、M1–M6 槽位梯、提问规范（≤3 问、带选项+推荐+默认）、规格确认单模板、话术模板 5 条。用户迭代方向（手册优先；模糊需求逐步澄清到可调 MCP 出图再收口）落为 R-07/R-08/R-09。
- **重写 `SKILL.md` → v8**：只留红线（R-01…R-12 摘要）+ 双模路由 + 工作流 A–D + 验收闸门 + 资源索引；17.3KB→7.4KB，明细全部下沉 references。旧版存 `archive/SKILL_v7.md`。
- **`references/action-guide.md`**：保留 v2 需求总账 R01–R34 与口径裁决 C1–C10（编号永久），§2 坑速查改为指向 pitfalls.md。
- **归档**：`archive/` 新增 SKILL_v7.md、pitfalls_v1-v10.md、action-guide_v2.md、layout-guide_v1.md、data_v1.md、data_lint_v1.py。
- **新增 `references/inbox.md`**：新坑草稿区（满 5 条合并）。
- **新增 `CHANGELOG.md`**（本文件）。

### 脚本与配置层（参数化，默认值逐项与 v7 一致）
- **新增 `scripts/_gisconfig.py` + `config/graphics_defaults.json` + `config/traffic_themes.json`**：主题、pad、near_stop、crowd、leader、occ 栅格/权重/安全边、比例尺候选/目标、FW、bg 四色、dpi、contour argparse 默认、route_prep 阈值/迭代/DRIVE 类、terrain 字体/注记门、data_lint 根目录与文件单 → 全部外置 JSON；env `GIS_MAPS_CFG_DIR` / `GIS_MAPS_TRAFFIC_BASE` 可覆盖。
- 已参数化：`render_traffic_route_map.py`、`render_route_global.py`、`render_contour_map.py`、`route_prep.py`、`route_prep_local.py`、`qgis_terrain.py`、`data_lint.py`。
- `puji_contours.py`、`render_route_map.py` 加 `DEPRECATED(v8)` 标记，仅回归/留档。
- **升级 `scripts/data_lint.py`**：文件级 sha256/大小/修改日期、声明坐标系与规划点范围核验、重复站点坐标检查、`--manifest` 写 `references/data-manifest.json`、`--report` 写 `references/data-lint-report.json`；全程只读。

### 数据层（只体检，不清洗）
- `data_lint.py --manifest` 实跑：**LINT PASS issues 0**；7 个数据文件 hash 入 `references/data-manifest.json`（`km_layers.pkl`/`km_roads_rails_v2.pkl`/`km_water_parks.pkl`/`km_osm.json`/`route_plan.pkl`/`route_plan_skill.pkl`/`_set7/route_plan_greenway.pkl`）。原始文件一个字节未动。

### 测试（第 7 步）
- **新增 `tests/regression.py`** 回归用例 1–5：①配置与 v7 硬编码逐项等价；②脚本 argparse 默认值与旧值一致；③三张地形 v2 PNG 存在且 3507×2480、cfg 图名正确；④mapkit 模板/比例尺算术；⑤data_lint 只读返回 passed + manifest hash 与当前文件一致。跑通 5/5。

### 兼容性提示
- **有意变更（非等价）**：`config.contour` 的 4 项由脚本旧默认值更新为口径裁决值——title「云南普吉局部地形图」→「云南普洱局部地形图」（C7）、interval 10→2.5、index_every 50→10（C4 扫描实证）、min_label_len 700→150（扫描路径碎）；其余 contour/traffic/route_prep/terrain 默认逐项与 v7 一致（tests/regression.py T1 锁定）。
- 不改坐标、不改数据、不改已交付成图（`_map_work/out/地形绘制{1,2,3}_…_v2.png` 及桌面 `作业\1|2|3` 定稿未触碰）。
- 旧写法仍可用：`data_lint.py --out report.json` 改为 `--report`；原 `--out` 未保留（仅内部脚本，无对外调用）。若需恢复，把 `--report` 参数改回 `--out` 即可。

## v7 — 2026-12-22 · 绿道全域版与行动指南 v1
- 新增 `render_route_global.py`（--window route|global、greenway 主题、--bg 四色、--legend-strip）。
- 新增 `route_prep_local.py`（本地 WGS84 站点→主路网建图→snap→最短路）。
- 新增 `qgis_terrain.py` 模板法地形（prep/build、flood 水域）、`references/action-guide.md` v1、`references/layout-guide.md` v1；SKILL 增红线 11–14。地形三幅 v2 交付（署名 云南普洱地形图）。

## v1–v6（摘要，证据见 archive/ 与 pitfalls 原文）
- v1–v3：骨架化提取、QGIS 原生布局 headless、地图 MCP 取点。
- v4：线路图改矢量交通底板；占用栅格择空初版。
- v5：模板法地形；三件套零遮挡硬 0；strip 初版。
- v6：strip 右栏只放图例+比例尺、指北针回图内；浅绿/浅紫/浅蓝底版。