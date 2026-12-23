# inbox — 新坑/新需求/新口径草稿区（v8）

> 规则（R-12）：新踩的坑、新需求、新口径裁决**先写这里**，不直接改 `pitfalls.md` / `action-guide.md`。
> 每条一行，格式：`YYYY-MM-DD｜类型(坑/需求/口径/技巧)｜一句话现象/要求｜证据(成图/日志/用户原话摘录)｜拟归并到(R-xx/K-xx/新号)`。
> **满 5 条** 或每次大改时，合并进 `pitfalls.md`（R/K 五字段）或 `action-guide.md`（R 总账/C 裁决表），清空已完成行并写 CHANGELOG。

## 待合并（5 条）

- 2026-12-22｜坑/需求｜线路图局部窗被用户否（「要的是全图版本，不是局部」）：路线主题当用户未指明范围或手册要求「昆明高校路线规划图」时默认/补出 `--window global` 全域版；全域窗下 300–700 m 间距的站点圆点会互相压盖（3/4 相距 314 m，全图 1pt≈57 m，直径 14pt 必叠）→ 加 `--compact-stops`（圆点 s=96/pt、显示空间贪心错位、位移≤12pt 不画锚点）；初版把锚点画进圆点内呈"白点"已修｜作业3 全域 v1｜拟 K-08 补全域站点簇规则
- 2026-12-22｜口径｜用户指定底图「浅黄」：bg `#FBF3D5` / panel `#FFFCF0` / ink `#2B2416` / rule `#8A7440`；已注册 mapkit 三套 yellow 模板（contour_yellow/traffic_yellow/admin_yellow）、`--bg yellow`（两个线路脚本）、`graphics_defaults.json` traffic.bg.yellow、`traffic_themes.json` 加回 `univ`（title 昆明高校路线规划图 / pt_label 高校 / route_label 大学路线）｜作业1–3 浅黄成图｜C 表新增配色族条目
- 2026-12-22｜坑｜`qgis_terrain.py` build 日志出现 `ERROR 6: The PNG driver does not support update access to existing datasets.` 且进程 exit 1，但 stdout `TERRAIN TR export 0`（QgsLayoutExporter.Success=0）且 PNG 完整写出（1935514B、3507×2480、300dpi、裁切无异常）——验收以 export 返回码 + 文件可读 + 裁切为准，勿凭进程 exit code 判失败｜作业2 日志｜拟 K 新号
- 2026-12-22｜口径｜用户当轮明确指令覆盖手册图名：地形图标题删掉幅别括号（「云南普洱地形图」，元信息保留「东北 1/4 幅」）；路线图主题 title「昆明高校路线规划图」；行政区「湖南省行政区划图」——适用 R-09 冲突优先级｜用户原话「把括号及里面文字删除」｜C 表新增
- 2026-12-22｜需求｜路线图沿用旧 pkl（`route_plan_skill.pkl` key=univ：云南财经大学龙泉南院→云南师大一二一西南联大→云南大学东陆→云南民族大学莲华→昆明理工莲华→西南林业大学，17.81 km），未重新取数；DataV `430000_full.json` curl 直下可用（14 市州）｜终稿｜data.md 补一行