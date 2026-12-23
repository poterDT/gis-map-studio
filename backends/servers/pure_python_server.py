#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pure-python 纯算法 MCP Server（GeoPandas/Shapely · FastMCP stdio）

后端注册：gis-universal-mcp/config/backends.json → pure-python
  name_prefix=py  transport=stdio  health_check=py.versions  fallback=null（本后端即回归基线）

红线与坑位（对应 references/pitfalls-mcp.md）：
  R-06 / K-M01 / K-M04：stdout 只出 FastMCP 的单行 JSON-RPC；本进程禁止 print/banner/pretty-print，
      一切日志（含 traceback）只写 stderr。
  R-08 / K-M11：解释器绝对路径来自 backends.json command，禁与 QGIS/Pro/ArcMap 环境混用 site-packages。
  K-M02 / K-M15：stdout/stderr 强制 UTF-8 + line buffering；子进程 spawn env 见 backends.json env 节。
  K-M28：单条结果序列化 >64KB 落盘返回路径，不内联超长单行。
  K-M31：工具描述单行纯 ASCII（无换行/反斜杠），防客户端解析异常。
  K-M34：错误返回结构化 {type,message}，message 脱敏（用户目录→~、限长），堆栈只进 stderr。
  K-M33：只暴露白名单原子工具，无任意脚本执行入口。

输入输出：几何一律 GeoJSON 文本（str 参数/str 返回）；外层信封单行 JSON：
  成功 {"ok":true,"data":{...}}   失败 {"ok":false,"error":{"type":"...","message":"..."}}
"""
import json
import math
import os
import sys
import time
import traceback

# --- 编码与缓冲（K-M02 / K-M15）---
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
os.environ.setdefault("PYTHONUTF8", "1")
try:
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    sys.stderr.reconfigure(encoding="utf-8", line_buffering=True)
except Exception:
    pass

import logging

logging.basicConfig(
    stream=sys.stderr,
    level=logging.INFO,
    format="[pure-python] %(levelname)s %(message)s",
)
LOG = logging.getLogger("pure-python")

import geopandas as gpd
import pyproj
import shapely
from shapely.geometry import mapping, shape

try:
    import importlib.metadata as _im
    _MCP_VER = _im.version("mcp")
except Exception:
    _MCP_VER = "unknown"

# 大结果落盘目录（K-M28）：默认落在 skill 自己的 out/ 下，换机不会写丢；
# 需要换个位置时设 GIS_MCP_OUT 覆盖（占位符见 config/backends.json）。
_HERE = os.path.dirname(os.path.abspath(__file__))            # <skill>/backends/servers
_SKILL = os.path.dirname(os.path.dirname(_HERE))              # <skill>
_DEFAULT_OUT = os.path.join(_SKILL, "out", "mcp")
OUT_DIR = os.environ.get("GIS_MCP_OUT") or _DEFAULT_OUT
MAX_INLINE_CHARS = 65536

# shapely buffer 样式常量（int 兼容 shapely 2.x 全版本）
_CAP = {"round": 1, "flat": 2, "square": 3}
_JOIN = {"round": 1, "mitre": 2, "bevel": 3}

_GEOM_TYPES = {
    "Point", "MultiPoint", "LineString", "MultiLineString",
    "Polygon", "MultiPolygon", "GeometryCollection",
}


# ---------------------------------------------------------------- 信封与脱敏

def _redact(msg: str) -> str:
    """错误脱敏（K-M34）：用户目录→~，单行，限长。"""
    try:
        home = os.path.expanduser("~")
        if home and home != "~":
            msg = msg.replace(home, "~")
    except Exception:
        pass
    msg = " ".join(str(msg).split())
    return msg[:500]


def _dumps(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def _ok(**data) -> str:
    """成功信封；超长落盘（K-M28）。"""
    payload = _dumps({"ok": True, "data": data})
    if len(payload) > MAX_INLINE_CHARS:
        try:
            os.makedirs(OUT_DIR, exist_ok=True)
            path = os.path.join(OUT_DIR, "result_%d_%d.json" % (os.getpid(), int(time.time() * 1000)))
            with open(path, "w", encoding="utf-8") as f:
                f.write(payload)
            LOG.info("result spilled to %s (%d chars)", path, len(payload))
            return _dumps({"ok": True, "data": {"saved_to": path, "bytes": len(payload),
                                                "note": "result too large for inline JSON-RPC (K-M28)"}})
        except Exception as exc:  # 落盘失败也要给结构化错误，不抛裸堆栈
            LOG.error("spill failed: %s", traceback.format_exc())
            return _err(exc)
    return payload


def _err(exc: BaseException) -> str:
    LOG.error("%s: %s\n%s", type(exc).__name__, _redact(str(exc)), traceback.format_exc())
    return _dumps({"ok": False, "error": {"type": type(exc).__name__, "message": _redact(str(exc))}})


# ---------------------------------------------------------------- GeoJSON 出入

def _crs_from_fc(obj: dict):
    """读旧式 GeoJSON crs 成员（urn:ogc:def:crs:EPSG::3857 / EPSG:4326）。"""
    crs_obj = obj.get("crs") if isinstance(obj, dict) else None
    if not isinstance(crs_obj, dict):
        return None
    name = (crs_obj.get("properties") or {}).get("name") or ""
    if not isinstance(name, str) or not name:
        return None
    if "EPSG::" in name:
        return "EPSG:" + name.split("EPSG::")[-1].strip()
    if name.upper().startswith("EPSG:"):
        return name.strip()
    return name  # 其余交给 pyproj 解析（如 urn:ogc:def:crs:OGC:1.3:CRS84）


def _load_gdf(geojson_text: str, source_crs: str | None = None) -> gpd.GeoDataFrame:
    """GeoJSON 文本 → GeoDataFrame。接受 FeatureCollection / Feature / 裸几何。
    CRS 优先级：显式 source_crs > crs 成员 > 默认 EPSG:4326（RFC 7946）。"""
    if not isinstance(geojson_text, str) or not geojson_text.strip():
        raise ValueError("geojson must be a non-empty string")
    try:
        obj = json.loads(geojson_text)
    except json.JSONDecodeError as exc:
        raise ValueError("invalid GeoJSON: %s" % exc) from exc
    if not isinstance(obj, dict):
        raise ValueError("GeoJSON root must be an object")
    t = obj.get("type")
    if t == "FeatureCollection":
        features = obj.get("features")
        if not isinstance(features, list):
            raise ValueError("FeatureCollection.features must be a list")
    elif t == "Feature":
        features = [obj]
    elif t in _GEOM_TYPES:
        features = [{"type": "Feature", "properties": {}, "geometry": obj}]
    else:
        raise ValueError("unsupported GeoJSON type: %r" % t)
    if not features:
        raise ValueError("GeoJSON has zero features")
    geoms, props = [], []
    for i, feat in enumerate(features):
        if not isinstance(feat, dict):
            raise ValueError("feature[%d] must be an object" % i)
        geom_obj = feat.get("geometry")
        if geom_obj is None:
            raise ValueError("feature[%d] has null geometry" % i)
        try:
            geoms.append(shape(geom_obj))
        except Exception as exc:
            raise ValueError("feature[%d] bad geometry: %s" % (i, exc)) from exc
        p = feat.get("properties")
        props.append(p if isinstance(p, dict) else {})
    crs = source_crs or _crs_from_fc(obj) or "EPSG:4326"
    return gpd.GeoDataFrame(props, geometry=geoms, crs=crs)


def _jsonable(v):
    if v is None or isinstance(v, (str, bool, int)):
        return v
    if isinstance(v, float):
        return None if math.isnan(v) else v
    if hasattr(v, "item"):  # numpy 标量
        try:
            return _jsonable(v.item())
        except Exception:
            pass
    if isinstance(v, (list, tuple)):
        return [_jsonable(x) for x in v]
    return str(v)


def _dump_gdf(gdf: gpd.GeoDataFrame) -> str:
    """GeoDataFrame → 单行 FeatureCollection 文本；非 WGS84 时带 crs 成员以便回读。"""
    geom_col = gdf.geometry.name
    features = []
    for _, row in gdf.iterrows():
        geom = row.geometry
        props = {}
        for k in gdf.columns:
            if k == geom_col:
                continue
            val = _jsonable(row[k])
            if val is not None:
                props[str(k)] = val
        features.append({
            "type": "Feature",
            "properties": props,
            "geometry": mapping(geom) if geom is not None and not geom.is_empty else None,
        })
    fc = {"type": "FeatureCollection", "features": features}
    epsg = None
    try:
        epsg = gdf.crs.to_epsg() if gdf.crs is not None else None
    except Exception:
        epsg = None
    if gdf.crs is not None and epsg not in (4326, None):
        fc["crs"] = {"type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::%d" % epsg}}
    return _dumps(fc)


def _as_list(v) -> list:
    return list(v) if isinstance(v, (list, tuple)) else [v]


# ---------------------------------------------------------------- 工具实现

def _tool_versions() -> dict:
    import platform
    return {
        "python": platform.python_version(),
        "geopandas": gpd.__version__,
        "shapely": shapely.__version__,
        "pyproj": pyproj.__version__,
        "mcp_sdk": _MCP_VER,
        "platform": platform.platform(),
        "executable": sys.executable,
        "server": "pure_python_server",
        "server_version": "1.0.0",
        "time": int(time.time()),
    }


def _tool_buffer(geojson: str, distance: float, resolution: int = 16,
                 cap_style: str = "round", join_style: str = "round") -> dict:
    if not isinstance(distance, (int, float)) or isinstance(distance, bool) or not math.isfinite(distance):
        raise ValueError("distance must be a finite number")
    cap = _CAP.get(str(cap_style).lower())
    join = _JOIN.get(str(join_style).lower())
    if cap is None:
        raise ValueError("cap_style must be one of: round, flat, square")
    if join is None:
        raise ValueError("join_style must be one of: round, mitre, bevel")
    gdf = _load_gdf(geojson)
    out = gdf.copy()
    out["geometry"] = gdf.geometry.buffer(float(distance), quad_segs=int(resolution),
                                          cap_style=cap, join_style=join)
    return {"geojson": _dump_gdf(out), "feature_count": int(len(out)),
            "distance": float(distance), "crs": str(gdf.crs) if gdf.crs else None}


def _tool_clip(geojson: str, clip_geojson: str, clip_crs: str | None = None) -> dict:
    gdf = _load_gdf(geojson)
    clip = _load_gdf(clip_geojson, source_crs=clip_crs)
    if gdf.crs is not None and clip.crs is not None and gdf.crs != clip.crs:
        clip = clip.to_crs(gdf.crs)
    out = gpd.clip(gdf, clip)
    if len(out) == 0:
        LOG.warning("clip produced zero features")
    out = out.reset_index(drop=True)
    return {"geojson": _dump_gdf(out), "feature_count": int(len(out)),
            "crs": str(gdf.crs) if gdf.crs else None}


def _tool_reproject(geojson: str, target_crs: str, source_crs: str | None = None) -> dict:
    if not isinstance(target_crs, str) or not target_crs.strip():
        raise ValueError("target_crs is required (e.g. EPSG:32648)")
    gdf = _load_gdf(geojson, source_crs=source_crs)
    if gdf.crs is None:
        raise ValueError("source CRS unknown; pass source_crs")
    out = gdf.to_crs(target_crs.strip())
    return {"geojson": _dump_gdf(out), "feature_count": int(len(out)),
            "source_crs": str(gdf.crs), "target_crs": str(out.crs)}


def _tool_centroid(geojson: str, source_crs: str | None = None) -> dict:
    gdf = _load_gdf(geojson, source_crs=source_crs)
    out = gdf.copy()
    out["geometry"] = gdf.geometry.centroid
    return {"geojson": _dump_gdf(out), "feature_count": int(len(out)),
            "crs": str(gdf.crs) if gdf.crs else None,
            "note": "centroid computed in layer CRS; reproject to projected CRS for metric accuracy"}


def _tool_area(geojson: str, source_crs: str | None = None,
               equal_area_crs: str | None = None) -> dict:
    gdf = _load_gdf(geojson, source_crs=source_crs)
    if equal_area_crs:
        areas = gdf.to_crs(equal_area_crs).geometry.area
        used_crs, unit = equal_area_crs, "equal_area_crs_units"
    else:
        areas = gdf.geometry.area
        epsg = gdf.crs.to_epsg() if gdf.crs is not None else None
        unit = "crs_units_sq" if epsg not in (4326, None) else "square_degrees"
        used_crs = str(gdf.crs) if gdf.crs else None
        if unit == "square_degrees":
            LOG.warning("geographic CRS: planar area is square degrees; pass equal_area_crs for metric area")
    vals = [float(a) for a in areas]
    return {"areas": vals, "total": float(sum(vals)), "count": len(vals),
            "unit": unit, "crs": used_crs,
            "note": None if unit != "square_degrees" else
            "square degrees; pass equal_area_crs (e.g. EPSG:6933) for square meters"}


def _tool_dissolve(geojson: str, by: str | None = None, source_crs: str | None = None) -> dict:
    gdf = _load_gdf(geojson, source_crs=source_crs)
    if by is not None:
        if by not in gdf.columns:
            raise ValueError("column %r not found (columns: %s)" % (by, ", ".join(map(str, gdf.columns))))
        out = gdf.dissolve(by=by, as_index=False)
    else:
        union = gdf.geometry.union_all()
        out = gpd.GeoDataFrame({"dissolved": [1]}, geometry=[union], crs=gdf.crs)
    out = out.reset_index(drop=True)
    return {"geojson": _dump_gdf(out), "feature_count": int(len(out)),
            "by": by, "crs": str(gdf.crs) if gdf.crs else None}


def _tool_simplify(geojson: str, tolerance: float, preserve_topology: bool = True,
                   source_crs: str | None = None) -> dict:
    if not isinstance(tolerance, (int, float)) or isinstance(tolerance, bool) or not math.isfinite(tolerance):
        raise ValueError("tolerance must be a finite number (layer CRS units)")
    if tolerance < 0:
        raise ValueError("tolerance must be >= 0")
    gdf = _load_gdf(geojson, source_crs=source_crs)
    out = gdf.copy()
    out["geometry"] = gdf.geometry.simplify(float(tolerance), preserve_topology=bool(preserve_topology))
    return {"geojson": _dump_gdf(out), "feature_count": int(len(out)),
            "tolerance": float(tolerance), "crs": str(gdf.crs) if gdf.crs else None}


# ---------------------------------------------------------------- FastMCP 注册

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("pure-python-gis")


@mcp.tool(name="py.versions", description="Health check: return Python, geopandas, shapely, pyproj and mcp SDK versions plus executable path.")
def py_versions() -> str:
    try:
        return _ok(**_tool_versions())
    except Exception as exc:
        return _err(exc)


@mcp.tool(name="py.buffer", description="Buffer every feature of input GeoJSON by distance (layer CRS units). Args: geojson (text), distance (number), resolution (int, default 16), cap_style (round|flat|square), join_style (round|mitre|bevel). Returns single-line JSON envelope with buffered GeoJSON.")
def py_buffer(geojson: str, distance: float, resolution: int = 16,
              cap_style: str = "round", join_style: str = "round") -> str:
    try:
        return _ok(**_tool_buffer(geojson, distance, resolution, cap_style, join_style))
    except Exception as exc:
        return _err(exc)


@mcp.tool(name="py.clip", description="Clip input GeoJSON by a clip GeoJSON geometry (same CRS; clip reprojected automatically when both CRS known). Args: geojson (text), clip_geojson (text), clip_crs (str, optional). Returns clipped features as single-line JSON envelope.")
def py_clip(geojson: str, clip_geojson: str, clip_crs: str | None = None) -> str:
    try:
        return _ok(**_tool_clip(geojson, clip_geojson, clip_crs))
    except Exception as exc:
        return _err(exc)


@mcp.tool(name="py.reproject", description="Reproject input GeoJSON to target CRS. Args: geojson (text), target_crs (e.g. EPSG:32648), source_crs (str, optional, overrides crs member). Returns reprojected GeoJSON with crs member in single-line JSON envelope.")
def py_reproject(geojson: str, target_crs: str, source_crs: str | None = None) -> str:
    try:
        return _ok(**_tool_reproject(geojson, target_crs, source_crs))
    except Exception as exc:
        return _err(exc)


@mcp.tool(name="py.centroid", description="Compute centroid point for every feature of input GeoJSON in its layer CRS. Args: geojson (text), source_crs (str, optional). Returns Point features in single-line JSON envelope.")
def py_centroid(geojson: str, source_crs: str | None = None) -> str:
    try:
        return _ok(**_tool_centroid(geojson, source_crs))
    except Exception as exc:
        return _err(exc)


@mcp.tool(name="py.area", description="Compute planar area per feature and total for input GeoJSON. Args: geojson (text), source_crs (str, optional), equal_area_crs (str, optional, e.g. EPSG:6933 for square meters). Returns areas list in single-line JSON envelope.")
def py_area(geojson: str, source_crs: str | None = None, equal_area_crs: str | None = None) -> str:
    try:
        return _ok(**_tool_area(geojson, source_crs, equal_area_crs))
    except Exception as exc:
        return _err(exc)


@mcp.tool(name="py.dissolve", description="Dissolve all features of input GeoJSON into one geometry, or group by a property column. Args: geojson (text), by (column name, optional), source_crs (str, optional). Returns dissolved GeoJSON in single-line JSON envelope.")
def py_dissolve(geojson: str, by: str | None = None, source_crs: str | None = None) -> str:
    try:
        return _ok(**_tool_dissolve(geojson, by, source_crs))
    except Exception as exc:
        return _err(exc)


@mcp.tool(name="py.simplify", description="Douglas-Peucker simplify input GeoJSON geometries. Args: geojson (text), tolerance (number, layer CRS units), preserve_topology (bool, default true), source_crs (str, optional). Returns simplified GeoJSON in single-line JSON envelope.")
def py_simplify(geojson: str, tolerance: float, preserve_topology: bool = True,
                source_crs: str | None = None) -> str:
    try:
        return _ok(**_tool_simplify(geojson, tolerance, preserve_topology, source_crs))
    except Exception as exc:
        return _err(exc)


def main() -> int:
    LOG.info("pure_python_server starting (stdio) exe=%s geopandas=%s shapely=%s",
             sys.executable, gpd.__version__, shapely.__version__)
    try:
        mcp.run(transport="stdio")
    finally:
        LOG.info("pure_python_server exited")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
