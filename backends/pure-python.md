# 后端：pure-python（GeoPandas/Rasterio/Shapely）· 回归基线

## 安装 4 步
1. 用 `D:\QGIS\apps\Python312\python.exe`（已装 geopandas/shapely/rasterio/gdal）。
2. 起 `pure_python_server.py`（FastMCP），stdio 配进 MCP Host。
3. `tools/call py.versions` 返回版本即通。
4. 冒烟：`py.buffer` 对 1 个面缓冲 100 m，面积误差 <0.1%。

## 工具面（最小集）
`py.versions` / `py.reproject` / `py.buffer` / `py.clip` / `py.overlay` / `py.centroid` / `py.length_area` / `py.vector_to_geojson`。

## 关键约束
- 不依赖 GUI；无文件锁问题。
- 大 GeoJSON 结果写文件返回路径，不内联（K-M28）。
- `PROJ_LIB`/`GDAL_DATA` 若缺显式注入（K-M10）。
