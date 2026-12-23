# 清洗底账 cleaning-ledger（v8 · 2026-12-22）

> 用途：记录「每条原始表述 → 最终去哪条规则 / 什么处置」，保证规则可回溯、不重复膨胀。
> 分层原则：**原始证据层**（用户原话、手册、成图、`km_*.pkl`、`km_osm.json`、pitfalls v1–v10 旧文、脚本旧版）= 只归档不清洗（`archive/` + `references/data-manifest.json`）；**规则层**（SKILL.md / pitfalls.md / action-guide.md / interaction-checklist.md / config / 脚本参数）= 本底账清洗对象；**数据层** = 只读体检（`scripts/data_lint.py`），不改一个坐标。
> 来源代码：`AG`=action-guide v2（R01–R34、C1–C10）；`SK`=SKILL.md v7 红线/工作流；`PF`=pitfalls v1–v10 时间线；`SC`=脚本硬编码参数；`US`=用户原话。
> 状态：`保留→新号` / `合并→新号` / `降级`（一次性事件→操作提示，不当红线）/ `归档`（只留证据不写规则）/ `删除`（纯感想/口号/重复）。
> 新号：红线 `R-01…R-12`、坑 `K-01…K-16`（见 `pitfalls.md`）。

## A. action-guide v2 需求总账 R01–R34

| id | 原文（摘要） | 来源 | 类型 | 证据 | 拟归并到 | 状态 |
|---|---|---|---|---|---|---|
| AG-R01 | 3套×3份；行政区域随机（陕/川/黔等） | AG | 规则 | 行政 v3 三张 | R-07 随机性 | 保留→R-07 |
| AG-R02 | 三纸面浅紫/浅绿/浅蓝明显区分，否决相邻色系 | AG | 红线 | 用户“贵州四川都是蓝色系不行” | K-06 底色家族 | 保留→K-06 |
| AG-R03 | 等高线必须调手册数据与软件工具，禁自由画 | AG | 红线 | 脊线/骨架提取 | R-01 工具前置 | 合并→R-01 |
| AG-R04 | 1/4 窗口每份随机、不共用；城区窗换象限并告知 | AG | 红线 | 三张地形 TL/BL/TR 不同幅 | R-07 | 保留→R-07 |
| AG-R05 | 线路图按手册案例（高校/景区/中小学），三份随机取 | AG | 规则 | 作业 1/2/3 v6 | K-09 主题同步 | 合并→K-09 |
| AG-R06 | 整饰=软件原生工具（QGIS ScaleBar/NorthArrow），禁贴纸 | AG | 红线 | 用户“指南针像贴纸”追责 | R-04 整饰工具化 | 保留→R-04 |
| AG-R07 | 零 AI 痕迹（比例尺基线/线完整/无鼓包/无阶梯岸线） | AG | 红线 | 用户“AI痕迹明显”“数字上下错动” | R-06 | 保留→R-06 |
| AG-R08 | 三要素零遮挡（硬0）；可收窄图幅造留白 | AG | 红线 | 用户“三个都不要遮挡原图” | R-03 | 保留→R-03 |
| AG-R09 | 指北针位置分图种：地形图幅外；行政/交通图内零占用 | AG | 规则 | layout-guide 决策树/v6 二改 | R-04+K-05 | 合并→R-04/K-05 |
| AG-R10 | 图例边框样式每套随机但族内纪律（不照抄模板） | AG | 规则 | 用户“边框不要一模一样” | R-04 | 合并→R-04 |
| AG-R11 | 模板方法论：第一性拆解→方案→先一张样图拍板再批量 | AG | 规则 | 用户“先出一版局部的我去看，可以再继续” | R-11 拍板门 | 保留→R-11 |
| AG-R12 | 不要商业话术；本质交作业；可交付级精美 | AG | 规则 | 用户原话 | SKILL 风格行 | 保留→SKILL |
| AG-R13 | 桌面同步仅听明确指令 | AG | 规则 | 用户单独下达同步指令后才做 | R-10 | 合并→R-10 |
| AG-R14 | 署名按用户模板口径＝普洱（手册普吉让位） | AG | 红线 | 用户“我要的是普洱不是普吉” | R-07 专名表 | 合并→R-07 |
| AG-R15 | 实时汇报进度；结论果断；结构化；方案打包可复制 | AG | 技巧 | 多轮偏好 | SKILL 风格行 | 降级（回复风格） |
| AG-R16 | 随机须告知；旧定稿不覆盖 | AG | 规则 | v1–v6 留档 | R-07/R-10 | 合并→R-07/R-10 |
| AG-R17 | 高程真值禁浮点垃圾（对照雷喜蓉 jpg 反面教材） | AG | 红线 | verified.json 20 条 10 倍数 | R-02 | 合并→R-02 |
| AG-R18 | 水域保真：岸线完整、半岛≠岛、库名判读自扫描 | AG | 规则 | TR 幅 1948.4 半岛 | K-13 | 合并→K-13 |
| AG-R19 | 软件路线=QGIS 打印布局 API headless（Qt Designer 不出图） | AG | 规则 | 用户“调电脑里软件经 MCP 生成”，落地=QGIS headless | K-10+K-11 | 合并→K-10/K-11 |
| AG-R20 | 线路取点=地图 MCP route_plan_v2；外网 Overpass 已死禁试 | AG | 规则 | v3 | K-02+K-03 | 合并→K-02/K-03 |
| AG-R21 | 接单协议：手册优先/模糊逐步引导 | AG | 规则 | 用户 2026-12-22 迭代方向 | R-08 | 合并→R-08 |
| AG-R22 | 技能迭代闭环：每单回写 | AG | 规则 | action-guide §4 | R-12 | 合并→R-12 |
| AG-R23 | 只交付 300dpi PNG（3507×2480/2481），present_files 一件一次 | AG | 规则 | 历次交付 | R-10 | 合并→R-10 |
| AG-R24 | 新主题可自拟但避开排除项（研学/景区）；给推荐+1–2备选 | AG | 规则 | v8 绿道 | K-09 | 合并→K-09 |
| AG-R25 | 全局版=全要素外包框（--window global） | AG | 规则 | 绿道全域 34.38×28.63 | K-08 | 合并→K-08 |
| AG-R26 | 建图用投影主路网；OSM 全量不作源；>直线×2.5 必查 | AG | 规则 | 17.65→6.33km | K-01 | 合并→K-01 |
| AG-R27 | 站点先跑 dev：≤500 优先，>700 换点；本地 UTM 不逆解 | AG | 规则 | 绿道 dev 102–657 | K-02 | 合并→K-02 |
| AG-R28 | 换色只换 --bg 不动内容；命名带颜色幅名；逐项打勾 | AG | 规则 | v8 | K-06+R-10 | 合并→K-06/R-10 |
| AG-R29 | 新主题同步改 THEMES 与文案；交付前搜旧文案 | AG | 规则 | 绿道首版残留「高校」 | K-09 | 合并→K-09 |
| AG-R30 | 专名表逐字核对（放大原件），疑义先问 | AG | 规则 | 普洱→普吉误读三张废图 | R-07 | 合并→R-07 |
| AG-R31 | 数据层只读体检不等于清洗；每次取数前跑 data_lint | AG | 规则 | 用户 7 步分层原则 | R-02+K-16 | 合并→R-02/K-16 |
| AG-R32 | 规格未齐不动手：≤3问带默认，M1–M4 齐即停 | AG | 规则 | 用户“逐步引导清晰化” | R-08 | 合并→R-08 |
| AG-R33 | R/K 编号永久保留，一因一规则 | AG | 规则 | 本次清洗 | R-12 | 合并→R-12 |
| AG-R34 | 绿道骑行（12站 77.8km 全域）为已验收新主题样板 | AG | 证据 | 绿道 v1 成图 | K-08/K-09 证据 | 归档（证据） |

## B. 口径裁决 C1–C10（冲突裁决，现行口径为准）

| id | 议题 | 裁决结果 | 编号去向 | 状态 |
|---|---|---|---|---|
| AG-C1 | 占用栅格安全边 0.6% vs 0.4% | 以脚本实测 **0.4%** 为准 → config `occ_safety_pad:0.004` | K-04 | 保留→K-04 |
| AG-C2 | strip 图框 FW 0.72 vs 0.70 | **FW=0.70, ASPECT=1.201** → config `strip_frame_w` | K-05 | 保留→K-05 |
| AG-C3 | strip 右栏内容 | 右栏只放图例+比例尺；指北针回图内零占用 | K-05 | 保留→K-05 |
| AG-C4 | 等高距 10/50 vs 2.5/10 | 扫描版 **2.5/10**；10/50 仅 DEM 方案 | K-13/K-14 | 保留→K-13 |
| AG-C5 | 命名 `作业N_<主题>…` vs `作业N_颜色_图名_幅名_vN` | 后者为准 | R-10 | 保留→R-10 |
| AG-C6 | Overpass 三镜像轮询 vs 本地缓存优先 | 本地缓存优先；kumi 限次；maps.mail.ru 仅 node 小 bbox（标日期 2026-12-21） | K-03 | 保留→K-03 |
| AG-C7 | 地形署名 普吉 vs 普洱 | 用户明确指令覆盖手册 → 普洱 | R-07 | 保留→R-07 |
| AG-C8 | 线路底图 扫描底+红线 vs 矢量交通底板 | 矢量底板为默认；render_route_map.py 标 DEPRECATED | R-04+K-09 | 保留→K-09 |
| AG-C9 | 路网建图源 | km_roads_rails_v2 主路网 | K-01 | 保留→K-01 |
| AG-C10 | 主题禁区 | 研学/景区已排除 | K-09 | 保留→K-09 |

## C. SKILL.md v7 红线与工作流

| id | 原文（摘要） | 类型 | 拟归并到 | 状态 |
|---|---|---|---|---|
| SK-01 | 红线1 工具/MCP 前置，符号来自工具渲染禁手绘 | 红线 | R-01/R-04 | 合并 |
| SK-02 | 红线2 几何全部工具计算，高程禁编造 | 红线 | R-01/R-02 | 合并 |
| SK-03 | 红线3 1/4 窗口随机，城区窗换象限告知 | 红线 | R-07 | 合并 |
| SK-04 | 红线4 三件套零遮挡硬0，输出 occlusion 非0禁交 | 红线 | R-03 | 合并 |
| SK-05 | 红线5 图例模板按版本固化 mapkit.TEMPLATES | 红线 | R-04+K-15 | 合并 |
| SK-06 | 红线6 指北针分图种口径（NorthArrow_06 / 四角星） | 红线 | R-04+K-05 | 合并 |
| SK-07 | 红线7 比例尺按公里数推算 + 算术复核 | 红线 | R-04 | 合并 |
| SK-08 | 红线8 只交 300dpi PNG，旧版备份 | 红线 | R-10 | 合并 |
| SK-09 | 红线9 字体白名单；禁 Source Han Serif SC；图例小字 FangSong | 红线 | R-05 | 合并 |
| SK-10 | 红线10 随机并告知；风格按已验收成品，不过度商务 | 规则 | R-07+R-06 | 合并 |
| SK-11 | 红线11 署名普洱（X幅） | 红线 | R-07 | 合并 |
| SK-12 | 红线12 接单协议（手册优先/模糊引导/样图拍板） | 规则 | R-08+R-11 | 合井 |
| SK-13 | 红线13 迭代回写 | 规则 | R-12 | 合并 |
| SK-14 | 红线14 新主题/全域/换色纪律；数据只读体检 | 规则 | K-06/K-08/K-09/K-16 | 合并 |
| SK-W-A | 工作流 A matplotlib 等高线五步 | 流程 | K-14 + 归档为备选 | 降级（备选路线） |
| SK-W-B | 工作流 B 交通分布/线路 8 要点 ①–⑧ | 流程 | K-04…K-09 | 合并 |
| SK-W-B旧 | 工作流 B 旧口径 扫描底图+route_prep.py+render_route_map.py | 流程 | render_route_map 标 DEPRECATED | 归档 |
| SK-W-C | 工作流 C 行政区划（云南 shp / DataV 官方边界） | 流程 | SKILL 工作流 C | 保留 |
| SK-W-D | 工作流 D 模板法地形 prep/判读/build/拍板门 | 流程 | SKILL 工作流 D + K-13 | 保留 |
| SK-ENV | 环境：QGIS python/PATH/pip 不可用/PS utf-8-sig | 技巧 | K-10 | 合并 |
| SK-资源 | 资源索引 12 条 | 索引 | SKILL 资源索引（更新：删 puji_contours 默认位、加 config/tests/interaction） | 保留 |

## D. pitfalls v1–v10 条目 → 压成 K 规则

| id | 原文（摘要） | 来源节 | 类型 | 证据 | 拟归并到 | 状态 |
|---|---|---|---|---|---|---|
| PF-01 | 禁 Source Han Serif SC（900字重缺ASCII/中点） | 字体 | 规则 | 豆腐块 | R-05 | 合并 |
| PF-02 | 字体白名单 11 种 | 字体 | 规则 | — | R-05 | 合并 |
| PF-03 | 图例小字 FangSong（SimSun 曾整行汉字丢失） | 字体 | 规则 | 只剩数字 | R-05 | 合并 |
| PF-04 | findfont bold 警告无害 | 字体 | 事件 | — | — | 降级（操作提示） |
| PF-05 | 阴影 zorder=-5、axes zorder=2 | 画布 | 规则 | 灰绿蒙层 | K-15 | 合并 |
| PF-06 | 面板不透明 alpha≥0.97 | 画布 | 规则 | 透底显脏 | K-15 | 合并 |
| PF-07 | tmp+os.replace 保存，占用落备用名 | 画布 | 技巧 | PermissionError | K-15 | 合并 |
| PF-08 | 长条目面板≥0.166 页宽（0.148 溢出） | 图例 | 规则 | 翻车 | K-15 | 合并 |
| PF-09 | 条目 9.9pt FangSong / 标题 13pt / 预览核字 | 图例 | 规则 | — | K-15 | 合并 |
| PF-10 | 模板锁死 mapkit.TEMPLATES 禁现场改 | 图例 | 红线 | — | R-04 | 合并 |
| PF-11 | 水平数字飘线→沿切线旋转+低曲率±70m≤4.6m，\|角\|≤80° | 注记 | 规则 | 翻车 | K-14 | 合并 |
| PF-12 | 注记同色 bbox pad 0.20 | 注记 | 规则 | — | K-14 | 合并 |
| PF-13 | 配额 round(L/3000) 上限2；同值≥700m 异值≥330m | 注记 | 规则 | — | K-14 | 合并 |
| PF-14 | 只标计曲线 | 注记 | 规则 | 图面乱 | K-14 | 合并 |
| PF-15 | DEM sigma3.0/丢<1500m²/<120m/50m/100m | 密度 | 规则 | — | K-14 | 合并（标注仅DEM备选） |
| PF-16 | 扫描窗落城区候选少→换象限并告知 | 密度 | 规则 | — | R-07 | 合并 |
| PF-17 | 双线装饰图廓+注记带结构，取最内侧簇 | 骨架 | 规则 | 错3次 | K-12 | 合并 |
| PF-18 | 8-连通删有角点支撑对角边 | 骨架 | 规则 | 长线打碎 | K-12 | 合并 |
| PF-19 | 端点重连空间哈希；O(n²)卡死 | 骨架 | 规则 | 卡死 | K-12 | 合并 |
| PF-20 | 重连 gap≥26px cos_min=0.5 | 骨架 | 规则 | gap10 全碎 | K-12 | 合并 |
| PF-21 | 建筑填充率>0.45&>4000px；文字<28px | 骨架 | 规则 | — | K-12 | 合并 |
| PF-22 | QGIS python 路径；PATH 三 bin；pip 不可用；库清单 | 环境 | 技巧 | — | K-10 | 合并 |
| PF-23 | PS here-string utf8；禁内联 python -c | 环境 | 技巧 | SyntaxError | K-10 | 合并 |
| PF-24 | PS 产物 BOM→utf-8-sig；Word COM SaveAs2 7→GBK cp936 | 环境 | 技巧 | — | K-10 | 合并 |
| PF-25 | QGIS python 无 ssl→curl | 环境/v2 | 技巧 | unknown url type | K-10 | 合并（与 PF-48 同根因） |
| PF-26 | Overpass 限流：缓存+退避25s+三镜像 | 环境 | 规则(时效) | 2026-12-21 | K-03 | 保留标日期 |
| PF-27 | 扫描底图整饰一律图框外底带 frame_overlap=0 | 环境 | 规则 | — | 归档（旧路线） | 归档 |
| PF-28 | .doc 截图不进文本须另看原图或问 | 环境 | 技巧 | — | 操作提示 | 降级 |
| PF-29 | verifier 只查存在性→必另做视觉裁切 | 校验 | 规则 | — | R-10 | 合并 |
| PF-30 | pdf text-dump --contains 不可用 | 校验 | 事件 | BAD_ARGS | — | 删除（无关本交付） |
| PF-31 | 比例尺算术复核 | 校验 | 规则 | — | R-04 | 合并 |
| PF-32 | 预览 110dpi→裁切→300dpi | 校验 | 技巧 | — | 操作提示+验收闸门 | 保留 |
| PF-33 | 旧成品不覆盖 | 校验 | 规则 | — | R-10 | 合并 |
| PF-34 | 出图引擎=QGIS 打印布局 API headless 非 designer | v2 | 规则 | — | K-10 | 合并 |
| PF-35 | GUI 控制台 exec 重脚本卡死→headless offscreen+fontdir | v2 | 技巧 | 豆腐块 | K-10 | 合并 |
| PF-36 | 3.44 API 差异 8 条 | v2 | 规则 | — | K-11 | 合并 |
| PF-37 | Legend 自动尺寸不可靠→Shape+Label 手工排布 | v2 | 规则 | 溢框漏行 | K-11 | 合并 |
| PF-38 | Map item 自缩→refresh 后取真实矩形 | v2 | 规则 | 比例尺飘页外 | K-11 | 合并 |
| PF-39 | npz 局部坐标加窗原点 | v2 | 规则 | 挤左上角 | K-11 | 合并 |
| PF-40 | 比例尺段长 pick_seg 公式防反 | v2 | 规则 | 200km 撑爆 | K-11 | 合并 |
| PF-41 | YNKM1.img 配准成品 authid 空→setCrs 4326 | v2 | 规则 | 底图消失 | 归档（旧路线） | 归档 |
| PF-42 | 行政 DataV 逐市 _full.json tex | v2 | 规则 | — | 工作流 C | 保留 |
| PF-43 | maps.mail.ru 只 node+小 bbox | v2 | 规则(时效) | 504 | K-03 | 合并 |
| PF-44 | MCP 桌面打字 type 打重→剪贴板/直接 headless | v2 | 技巧 | 2026--12--21 | 操作提示 | 降级 |
| PF-45 | Overpass 三镜像死→MCP route_plan_v2 | v3 | 规则(时效) | 502/空 | K-03+K-02 | 合并 |
| PF-46 | MCP 返 GCJ-02 必须逆解，swap 一次偏移反 | v3 | 规则 | 偏 687m | K-02 | 合并 |
| PF-47 | 换算后同名 way 质心比 <50m（实测 16.8m） | v3 | 验收 | — | K-02 | 合并 |
| PF-48 | snap 入口偏差：80–660 正常，>700=空洞 | v3 | 规则 | 21km/9.5km | K-02 | 合并 |
| PF-49 | 无向图忽略单行，短 10–40% 正常，数倍才是空洞 | v3 | 规则 | — | K-01 | 合并 |
| PF-50 | 窗口 aspect-fit clamp 灰边三档收缩 | v3 | 规则 | — | 归档（旧路线） | 归档 |
| PF-51 | 注记避让框按 dpi 与 ppm 换算 | v3 | 规则 | 叠字 | K-07 | 合并 |
| PF-52 | 图例 meta 超框拆两行 | v3 | 规则 | — | K-15 | 合并 |
| PF-53 | nice_bar_km 0.16+四分整数系列 | v3 | 规则 | 小数刻度 | K-04 | 合并 |
| PF-54 | 用户否决 v3 → 矢量交通底板为默认 | v4 | 口径 | 用户原话 | K-09+R-04 | 合并 |
| PF-55 | 参考底图不画水面（不加滇池） | v4 | 规则 | — | K-09 | 合并 |
| PF-56 | 占用栅格 520×340 / heavy40 / light1 / 外扩0.4%（旧0.6%） | v4 | 口径 | 脚本实测 | K-04 | 合并 |
| PF-57 | 角区互斥+>1500兜底（已被 score==0 取代） | v4 | — | — | — | 归档（被取代） |
| PF-58 | 比例尺白衬垫=搜索框同尺寸 alpha=1.0 | v4 | 规则 | 鬼影/压公园 | K-04 | 合并 |
| PF-59 | 注记错配：簇拆两行+远离簇心+>14pt 引线+commit=False | v4 | 规则 | 5号旁写民大 | K-07 | 合并 |
| PF-60 | bbox 按白描边外扩 1.5pt | v4 | 规则 | 首字被糊 | K-07 | 合并 |
| PF-61 | 同名或<300m POI 跳过点与注记 | v4 | 规则 | 双份 | K-07 | 合并 |
| PF-62 | 用户追责→零遮挡硬 0 红线 | v5零 | 红线 | light 271 等被否 | R-03 | 合并 |
| PF-63 | 全幅扫描 score==0；WARN 禁交付 | v5零 | 规则 | — | R-03+K-04 | 合并 |
| PF-64 | 落位顺序 图例→比例尺→指北针；比例尺候选(1,2,3,4,8)近20% | v5零 | 规则 | 2km压路 | K-04 | 合并 |
| PF-65 | school 无口袋→--legend-strip；独立坐标轴保物理尺寸 | v5零 | 规则 | 0.183×0.133 | K-05 | 合并 |
| PF-66 | SimSun≤11pt「千米」不渲染→SimHei | v5零 | 规则 | 图上空白 | R-05 | 合并（=P13） |
| PF-67 | 成品命名旧式 | v5零 | — | — | C5 | 归档（被 C5 取代） |
| PF-68 | 用户二改：右栏只图例+比例尺，指北针回图内，浅绿底 | v6 | 口径 | 参照四川 v3 | K-05+K-06 | 合并 |
| PF-69 | FW=0.70 右栏≈25%页宽；SB_BG white/PANEL | v6 | 规则 | — | K-05+K-06 | 合并 |
| PF-70 | 浅紫 hex #F3EEF9/#FAF6EC（等高线浅紫 #EFE9F5 以行政 v3 为准） | v6 | 口径 | 陕西 v3 采样 | K-06 | 合并 |
| PF-71 | 浅蓝 hex #EDF3FA/#F7FAFD | v6 | 口径 | 贵州 v3 采样 | K-06 | 合并 |
| PF-72 | 水域死路 5 条（闭运算/矩形闭/dot门…） | v7 | 事件 | TR 多轮 | K-13 死路清单 | 归档为死路 |
| PF-73 | flood 屏障泛洪正解 + 垂直隔离 y±4 | v7 | 规则 | TR 终稿 | K-13 | 合并 |
| PF-74 | 稀疏 dot 被膨胀连墙 | v7 | 证据 | y0=241 假截断 | K-13 证据 | 归档 |
| PF-75 | 半岛≠岛，宽视图目检，红边叠加图 | v7 | 规则 | 1948.4 环 | K-13 | 合并 |
| PF-76 | water_boxes 只裁侧漏，x1 取未裁右岸端 2830 | v7 | 规则 | — | K-13 | 合并 |
| PF-77 | 补丁脚本切片用 slice()；py_compile 先验 | v7 | 技巧 | SyntaxError | 操作提示 | 降级 |
| PF-78 | 图名口径普洱（同 AG-R14） | v7 | 红线 | 用户原话 | R-07 | 合并（重复） |
| PF-79 | 专名表核对原件（同 AG-R30） | v8 | 规则 | 普吉三张废图 | R-07 | 合并（重复） |
| PF-80 | 换色只换 --bg（同 AG-R28） | v8 | 规则 | — | K-06 | 合并（重复） |
| PF-81 | 全局版≠局部窗（同 AG-R25） | v8 | 规则 | — | K-08 | 合并（重复） |
| PF-82 | 主题排除项/同步改文案（同 AG-R24/R29） | v8 | 规则 | — | K-09 | 合并（重复） |
| PF-83 | 模糊需求不得开工（同 AG-R32） | v8 | 规则 | — | R-08 | 合并（重复） |
| PF-84 | 优先级 用户>手册>历史定稿>红线>默认 | v8 | 规则 | — | R-09 | 新立→R-09 |
| PF-85 | 新主题用新 key 新 pkl 不覆盖 route_plan_skill | v8/v9 | 规则 | — | K-09 | 合并 |
| PF-86 | pkl 结构 dict/list 混合先 type() | v9 | 规则 | str no attribute coords | K-16 | 合并 |
| PF-87 | 主路网建图 vs OSM 全量（同 AG-R26） | v9 | 规则 | 17.65/21.8/16.75 | K-01 | 合并（重复） |
| PF-88 | 本地 UTM 站点不再 gcj2wgs（同 AG-R27） | v9 | 规则 | 偏500m | K-02 | 合并（重复） |
| PF-89 | dev 表选点实测 12 站 102–657 / 淘汰 7 处 | v9 | 证据 | — | K-02 证据 | 归档 |
| PF-90 | 全域窗实现 +450m；非 strip 1.561 不推荐 | v9 | 规则 | 34.38×28.63 | K-08 | 合并 |
| PF-91 | ASPECT=1.201（旧 1.235 错） | v9 | 口径 | — | K-05 | 合并 |
| PF-92 | near_stop 300m 剔除背景点 | v9 | 规则 | 翠湖案例 | K-07 | 合并 |
| PF-93 | 预览门：--preview 110dpi 日志 score 0 无 WARN | v9 | 技巧 | — | 验收闸门 | 保留 |
| PF-94 | 绿道命名样例 | v9 | 证据 | — | R-10 证据 | 归档 |
| PF-95 | 数据层不清洗只体检；结构变化停下查 | v10 | 规则 | 用户分层原则 | R-02+K-16 | 合并 |
| PF-96 | 改 Skill 后跑回归用例 1–5 | v10 | 规则 | 本次 | K-16 + tests/regression.py | 保留→落地 |

## E. 脚本硬编码 → config（v8 参数化，默认值逐项不变）

| id | 脚本·参数 | 原硬编码 | 去向 | 状态 |
|---|---|---|---|---|
| SC-01 | traffic/global BASE | `...\new-chat\_map_work` | graphics_defaults.traffic.base_dir / env GIS_MAPS_TRAFFIC_BASE | 外置 |
| SC-02 | traffic THEMES univ/school/scenic | dict 硬编码 | config/traffic_themes.json | 外置 |
| SC-03 | global THEMES +greenway | dict 硬编码 | 同上 | 外置 |
| SC-04 | traffic/global --pad | 1300.0 | traffic.pad_m | 外置 |
| SC-05 | traffic/global near_stop | 300.0 | traffic.near_stop_m | 外置 |
| SC-06 | traffic/global 注记 near_stop | 350.0 | traffic.near_stop_label_m | 外置 |
| SC-07 | traffic/global bg 四色 | 4 组 hex | traffic.bg.* | 外置 |
| SC-08 | traffic/global FW | 0.70 | traffic.strip_frame_w | 外置 |
| SC-09 | traffic/global dpi | 110/300 | traffic.dpi_preview/final | 外置 |
| SC-10 | traffic/global crowd | 1600 | traffic.crowd_radius_m | 外置 |
| SC-11 | traffic/global leader | 14*PT | traffic.leader_pt | 外置 |
| SC-12 | traffic/global occ grid | 520,340 | traffic.occ_grid | 外置 |
| SC-13 | traffic/global box_score 权重 | 40*hsh+lsh | traffic.occ_weight_heavy/light | 外置 |
| SC-14 | traffic/global 安全边 | 0.004 / 0.008 | traffic.occ_safety_pad | 外置 |
| SC-15 | traffic/global 比例尺候选 | (1,2,3,4,8) | traffic.bar_candidates_km | 外置 |
| SC-16 | traffic/global 比例尺目标 | 0.20 | traffic.bar_target_frac | 外置 |
| SC-17 | contour argparse defaults | title/interval/index_every/legend_pos/min_label_len/tpl/max_dev/scale_pos/label_hw/legend_ncols | graphics_defaults.contour.* | 外置；**按 C4/C7 有意更新 4 项**：title 云南普吉→云南普洱局部地形图、interval 10→2.5、index_every 50→10、min_label_len 700→150（其余与 v7 一致） |
| SC-18 | contour dpi | 110/300 | contour.dpi_preview/final | 外置 |
| SC-19 | route_prep DRIVE 集合 | 13 类 | route_prep.drive_classes | 外置 |
| SC-20 | route_prep gcj2wgs 迭代 | 6 | route_prep.gcj_iterations | 外置 |
| SC-21 | route_prep/route_prep_local dev 阈值 | 700 | route_prep.snap_warn_m | 外置 |
| SC-22 | route_prep_local 绕路判据 | straight*2.5 | route_prep.leg_straight_factor | 外置 |
| SC-23 | route_prep_local BASE | 硬编码 | traffic.base_dir / env | 外置 |
| SC-24 | qgis_terrain 字体 | simsun.ttc 硬编码 | terrain.sheet_font | 外置 |
| SC-25 | qgis_terrain label_grid_mm / label_repeat_mm | 0 / 55.0 | terrain.label_grid_mm(0.0 保 TL/BL 口径) / label_repeat_mm | 外置 |
| SC-26 | data_lint BASE 与文件清单 | 硬编码 | data_lint.base_dir/files | 外置 + 升级 hash/manifest |
| SC-27 | qgis_terrain W / IMG | 已 env 化 | env QGIS_TERRAIN_WORK/IMG | 保留 |
| SC-28 | puji_contours SRC/GRAY_DEFAULT | 硬编码 | 标 DEPRECATED(v8) 仅回归 | 归档 |
| SC-29 | render_route_map SCAN/THEME | 硬编码 | 标 DEPRECATED(v8) 仅回归 | 归档 |

## F. 清洗统计

- 输入条目：AG 44（R34+C10）+ SK 21 + PF 96 + SC 29 = **190 条**。
- 输出：红线 **R-01…R-12**（12 条）、坑规则 **K-01…K-16**（16 条）；操作提示 5 条（降级）；死路/证据归档若干。
- 去重：PF-78=AG-R14、PF-79=AG-R30、PF-80=AG-R28、PF-81=AG-R25、PF-82=AG-R24/R29、PF-83=AG-R32、PF-87=AG-R26、PF-88=AG-R27、PF-25=PF-34(无ssl) 共 9 组重复合并。
- 冲突裁决：C1–C10 全部写成显式优先规则（R-09），并落到 config 默认值（0.4%/FW0.70/2.5-10/2.5x/300-350/700）。
- 时效条目：PF-26/PF-43/PF-45（Overpass 镜像，标日期 2026-12-21，替代=本地缓存优先→地图 MCP）→ K-03。
- 旧脚本：`puji_contours.py`、`render_route_map.py` 标 `DEPRECATED(v8)`；`archive/` 存 SKILL_v7 / pitfalls_v1-v10 / action-guide_v2 / layout-guide_v1 / data_v1 / data_lint_v1。