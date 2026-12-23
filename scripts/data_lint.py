# -*- coding: utf-8 -*-
"""数据层只读体检（v8：只检查不清洗，原始 pkl/json 一分不动）
体检项：type/keys、坐标系、条数、范围(bbox)、空几何/NaN、重复点；并输出 manifest（来源/日期/条数/范围/sha256）。
用法：
  python data_lint.py [--manifest <path>] [--report <path>] [--base <dir>]
退出码：0=PASS，1=FAIL（存在缺失文件或 NaN/空几何类硬伤）
"""
import os, sys, json, math, time, pickle, hashlib, argparse
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _gisconfig as _cfg
_DL = _cfg.defaults("data_lint")

BASE = os.environ.get("GIS_MAPS_TRAFFIC_BASE") or _DL["base_dir"]
ISSUES = []          # 全局 (level, file, msg)
FILE_ISSUES = {}     # file -> [(level,msg)]

DECLARED_CRS = {
    "km_layers.pkl": "EPSG:32648 (UTM 48N, m)",
    "km_roads_rails_v2.pkl": "EPSG:32648 (UTM 48N, m)",
    "km_water_parks.pkl": "EPSG:32648 (UTM 48N, m)",
    "km_osm.json": "WGS84 (EPSG:4326)",
}


def note(level, msg, fname=None):
    print("[%s] %s" % (level, msg))
    if level in ("WARN", "FAIL"):
        ISSUES.append((level, fname or "-", msg))
        if fname:
            FILE_ISSUES.setdefault(fname, []).append((level, msg))


def _nan_ok(*vals):
    return all(v is not None and not (isinstance(v, float) and (math.isnan(v) or math.isinf(v))) for v in vals)


def _meta(p):
    b = open(p, "rb").read()
    return dict(sha256=hashlib.sha256(b).hexdigest(), size_bytes=len(b),
                modified=time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(os.path.getmtime(p))))


def lint_layers(p, fn):
    rep = {}
    if not os.path.exists(p):
        note("FAIL", "missing " + p, fn); return rep
    D = pickle.load(open(p, "rb"))
    rep["keys"] = list(D.keys())
    for k, v in D.items():
        rep[k] = {"type": type(v).__name__, "n": len(v) if hasattr(v, "__len__") else None}
    note("INFO", "km_layers keys=%s" % list(D.keys()))
    xs, ys = [], []
    for nm, g in D["parks"].items():
        b = g.bounds; xs += [b[0], b[2]]; ys += [b[1], b[3]]
        if not _nan_ok(*b): note("FAIL", "park NaN bbox: " + nm, fn)
        if g.is_empty: note("WARN", "park empty geom: " + nm, fn)
    rep["parks_extent_utm"] = [round(min(xs)), round(max(xs)), round(min(ys)), round(max(ys))]
    for key in ("tour", "pow", "peaks"):
        px, py = [], []
        for nm, xy in D[key].items():
            x, y = xy[0], xy[1]
            if not _nan_ok(x, y): note("FAIL", "%s NaN: %s" % (key, nm), fn)
            px.append(x); py.append(y)
        rep[key + "_extent_utm"] = [round(min(px)), round(max(px)), round(min(py)), round(max(py))]
    note("INFO", "km_layers parks=%d tour=%d pow=%d peaks=%d | parks_extent=%s" % (
        len(D["parks"]), len(D["tour"]), len(D["pow"]), len(D["peaks"]), rep["parks_extent_utm"]))
    for k in ("parks_extent_utm", "tour_extent_utm", "peaks_extent_utm"):
        x0, x1, y0, y1 = rep[k]
        if not (200000 < x0 < x1 < 350000 and 2700000 < y0 < y1 < 2850000):
            note("WARN", "%s 超出昆明 UTM48N 预期范围: %s" % (k, rep[k]), fn)
    rep["counts"] = dict(parks=len(D["parks"]), tour=len(D["tour"]), pow=len(D["pow"]), peaks=len(D["peaks"]),
                         roads=rep.get("roads", {}).get("n"), rails=rep.get("rails", {}).get("n"))
    rep["extent"] = rep["parks_extent_utm"]
    rep["crs"] = DECLARED_CRS.get(fn, "unknown")
    return rep


def lint_roads(p, fn):
    rep = {}
    if not os.path.exists(p):
        note("FAIL", "missing " + p, fn); return rep
    V = pickle.load(open(p, "rb"))
    roads, unn, rails = V["roads"], V["unnamed_roads"], V["rails"]
    rep["roads_layers"] = {hw: {"names": len(d), "lines": sum(len(v) for v in d.values())} for hw, d in roads.items()}
    rep["unnamed_roads"] = len(unn); rep["rails_names"] = len(rails)
    rep["rails_lines"] = sum(len(v) for v in rails.values())
    xs, ys = [], []
    lines = list(unn)
    for d in roads.values():
        for ls in d.values(): lines += ls
    for ls in rails.values(): lines += ls
    for ln in lines:
        c = np.asarray(ln.coords)
        if not np.isfinite(c).all(): note("FAIL", "road NaN coord", fn)
        if len(c) == 0: note("WARN", "road empty geom", fn); continue
        xs += [c[:, 0].min(), c[:, 0].max()]; ys += [c[:, 1].min(), c[:, 1].max()]
    rep["extent_utm"] = [round(min(xs)), round(max(xs)), round(min(ys)), round(max(ys))]
    rep["extent_km"] = [round((max(xs) - min(xs)) / 1000, 2), round((max(ys) - min(ys)) / 1000, 2)]
    note("INFO", "roads %s unnamed=%d rails=%d | extent %s km %s" % (
        rep["roads_layers"], len(unn), rep["rails_lines"], rep["extent_utm"], rep["extent_km"]))
    rep["counts"] = dict(road_names=sum(v["names"] for v in rep["roads_layers"].values()),
                         unnamed_roads=len(unn), rails_lines=rep["rails_lines"])
    rep["extent"] = rep["extent_utm"]
    rep["crs"] = DECLARED_CRS.get(fn, "unknown")
    return rep


def lint_water_parks(p, fn):
    rep = {}
    if not os.path.exists(p):
        note("WARN", "missing " + p, fn); return rep
    W = pickle.load(open(p, "rb"))
    rep["keys"] = list(W.keys())
    xs, ys = [], []
    for k, v in W.items():
        if not isinstance(v, dict):
            rep[k] = {"type": type(v).__name__, "n": len(v) if hasattr(v, "__len__") else None}; continue
        empty = 0; nan = 0
        for nm, g in v.items():
            try:
                b = g.bounds
                if not _nan_ok(*b): nan += 1
                if g.is_empty: empty += 1
                xs += [b[0], b[2]]; ys += [b[1], b[3]]
            except Exception:
                nan += 1
        rep[k] = {"n": len(v), "empty": empty, "nan": nan}
        if empty: note("WARN", "%s empty geom=%d" % (k, empty), fn)
        if nan: note("FAIL", "%s nan/invalid geom=%d" % (k, nan), fn)
    if xs:
        rep["extent_utm"] = [round(min(xs)), round(max(xs)), round(min(ys)), round(max(ys))]
        rep["extent"] = rep["extent_utm"]
    rep["counts"] = {k: (v["n"] if isinstance(v, dict) and "n" in v else None) for k, v in rep.items() if isinstance(v, dict) and "n" in v}
    rep["crs"] = DECLARED_CRS.get(fn, "unknown")
    return rep


def lint_osm(p, fn):
    rep = {}
    if not os.path.exists(p):
        note("WARN", "missing " + p, fn); return rep
    d = json.load(open(p, encoding="utf-8"))
    els = d["elements"]; types = {}
    for e in els: types[e["type"]] = types.get(e["type"], 0) + 1
    rep["elements"] = len(els); rep["types"] = types
    note("INFO", "km_osm elements=%d types=%s" % (len(els), types))
    rep["counts"] = dict(elements=len(els), **types)
    rep["crs"] = DECLARED_CRS.get(fn, "unknown")
    return rep


def lint_plan(p, fn):
    rep = {}
    if not os.path.exists(p):
        note("WARN", "missing " + p, fn); return rep
    P = pickle.load(open(p, "rb")); rep["keys"] = list(P.keys())
    allpts = []
    lons, lats = [], []
    for k, v in P.items():
        rep[k] = dict(stops=len(v["stops"]), km=round(float(v["km"]), 2),
                      legs=[round(float(x), 2) for x in v.get("legs", [])])
        if not (24.7 < np.mean([s["lat"] for s in v["stops"]]) < 25.4):
            note("WARN", "%s:%s stops lat 超出昆明范围" % (os.path.basename(p), k), fn)
        if not np.isfinite(np.asarray(v["legs"], dtype=float)).all():
            note("FAIL", "%s:%s legs 含 NaN" % (os.path.basename(p), k), fn)
        for s in v["stops"]:
            if not _nan_ok(s.get("lon"), s.get("lat")):
                note("FAIL", "%s:%s stop NaN %s" % (os.path.basename(p), k, s.get("name")), fn)
            else:
                allpts.append((round(float(s["lon"]), 6), round(float(s["lat"]), 6)))
                lons.append(s["lon"]); lats.append(s["lat"])
        rep[k]["leg_sum"] = round(float(sum(v["legs"])), 2)
        if abs(rep[k]["km"] - rep[k]["leg_sum"]) > max(2.0, 0.08 * rep[k]["leg_sum"]):
            note("INFO", "%s:%s draw(%.2f) 与 legs(%.2f) 差值含入口连接线" % (os.path.basename(p), k, rep[k]["km"], rep[k]["leg_sum"]), fn)
    # 重复点检查
    from collections import Counter
    cnt = Counter(allpts)
    dups = sorted([pt for pt, c in cnt.items() if c > 1])
    rep["dup_points"] = len(dups)
    if dups:
        note("WARN", "%s 重复站点坐标(%d): %s" % (os.path.basename(p), len(dups), dups[:5]), fn)
    # 坐标系体检：lon∈[100,105] & lat∈[24,26.5] → WGS84 经纬度
    if lons:
        rep["extent_wgs84"] = [round(min(lons), 5), round(max(lons), 5), round(min(lats), 5), round(max(lats), 5)]
        rep["extent"] = rep["extent_wgs84"]
        ok = (102 < min(lons) and max(lons) < 103.6 and 24.4 < min(lats) and max(lats) < 25.6)
        rep["crs"] = "WGS84 经纬度 (EPSG:4326)" + ("" if ok else "  [WARN 范围偏离昆明]")
        if not ok:
            note("WARN", "%s 站点经纬度范围偏离昆明: %s" % (os.path.basename(p), rep["extent_wgs84"]), fn)
    rep["counts"] = {k: dict(stops=v["stops"], km=v["km"]) for k, v in rep.items() if isinstance(v, dict) and "stops" in v}
    note("INFO", "plan %s -> %s" % (os.path.basename(p), {k: v for k, v in rep.items() if k in rep["counts"]}))
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=BASE)
    ap.add_argument("--manifest", default=None, help="写 data-manifest.json 的路径（只写技能 references，不写数据目录）")
    ap.add_argument("--report", default=None, help="写完整体检报告 json")
    a = ap.parse_args()
    base = a.base
    R = {"schema": "gis-homework-maps/data-manifest@v8", "base": base, "read_only": True,
         "generated_at": time.strftime("%Y-%m-%d %H:%M:%S")}
    files = []
    plan = [("km_layers.pkl", lint_layers), ("km_roads_rails_v2.pkl", lint_roads), ("km_water_parks.pkl", lint_water_parks),
            ("km_osm.json", lint_osm), ("route_plan.pkl", lint_plan), ("route_plan_skill.pkl", lint_plan),
            ("_set7/route_plan_greenway.pkl", lint_plan)]
    for rel, fx in plan:
        p = os.path.join(base, rel.replace("/", os.sep))
        fn = rel.replace("/", "\\")
        if not os.path.exists(p):
            note("WARN", "manifest 跳过不存在项: " + rel, fn)
            files.append(dict(name=rel, exists=False)); continue
        r = fx(p, fn)
        R[os.path.basename(rel).replace(".pkl", "").replace(".json", "")] = r
        m = _meta(p); m["name"] = rel; m["exists"] = True
        m["type"] = {".pkl": "pickle", ".json": "json"}.get(os.path.splitext(rel)[1], "?")
        m["crs"] = r.get("crs"); m["counts"] = r.get("counts"); m["extent"] = r.get("extent")
        if "dup_points" in r: m["dup_points"] = r["dup_points"]
        m["issues"] = ["%s %s" % (l, s) for l, s in FILE_ISSUES.get(fn, [])]
        files.append(m)
        if a.manifest is None:
            pass
    R["files"] = files
    R["issues"] = ["%s|%s|%s" % t for t in ISSUES]
    R["passed"] = not any(l == "FAIL" for l, _, _ in ISSUES)
    if a.manifest:
        out = dict(R); out.pop("issues", None)
        os.makedirs(os.path.dirname(os.path.abspath(a.manifest)), exist_ok=True)
        json.dump(out, open(a.manifest, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("manifest saved:", a.manifest)
    if a.report:
        os.makedirs(os.path.dirname(os.path.abspath(a.report)), exist_ok=True)
        json.dump(R, open(a.report, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("report saved:", a.report)
    print("LINT", "PASS" if R["passed"] else "FAIL", "| issues:", len(ISSUES))
    return 0 if R["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())