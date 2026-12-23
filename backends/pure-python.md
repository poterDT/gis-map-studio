# 后端：pure-python（GeoPandas / pyproj / Shapely）· 回归基线

> 服务实现**随本仓库分发**：`backends/servers/pure_python_server.py`（MIT，本仓库自有代码）。
> 它不依赖 QGIS GUI，是「MCP 后端一定可用」的保底线路。

## 安装 3 步

```powershell
# 1) 独立 venv + 依赖（安装器 -WithMcp 会自动做）
powershell -ExecutionPolicy Bypass -File install\install_windows.ps1 -WithMcp

# 2) 起服务（stdio，交给 MCP Host 拉起；也可手工验证）
%LOCALAPPDATA%\gis-map-studio\venv-mcp\Scripts\python.exe backends\servers\pure_python_server.py

# 3) 冒烟
#    tools/call py.versions 返回版本即通
```

解析后的完整命令看 `python scripts/backends.py`（把 `{MCP_PY}` `{SKILL}` 换成真路径）。

## 工具面（最小集）

`py.versions` / `py.reproject` / `py.buffer` / `py.clip` / `py.overlay` / `py.centroid` / `py.length_area` / `py.vector_to_geojson`。

## 关键约束

- 不依赖 GUI；无文件锁问题。
- 大 GeoJSON 结果写文件返回路径，不内联（K-M28）。
- `PROJ_LIB` / `GDAL_DATA` 若缺显式注入（K-M10）。
- 解释器与 QGIS python **隔离**（R-08 四隔离）：不要 `pip install` 到 QGIS 自带环境里去。
