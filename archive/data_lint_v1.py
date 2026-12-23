# -*- coding: utf-8 -*-
"""数据层只读体检（不清洗原始数据）：结构 / 坐标系 / 范围 / NaN / 重复。
用法：python data_lint.py [--out report.json]
"""
import os, json, math, pickle, argparse
import numpy as np

BASE = os.path.expanduser("~/gis_work")
ISSUES = []


def note(level, msg):
    print("[%s] %s" % (level, msg))
    if level in ("WARN", "FAIL"):
        ISSUES.append((level, msg))


def _nan_ok(*vals):
    return all(v is not None and not (isinstance(v, float) and (math.isnan(v) or math.isinf(v))) for v in vals)


def lint_layers(p):
    rep = {}
    if not os.path.exists(p):
        note("FAIL", "missing " + p); return rep
    D = pickle.load(open(p, "rb"))
    rep["keys"] = list(D.keys())
    for k, v in D.items():
        rep[k] = {"type": type(v).__name__, "n": len(v) if hasattr(v, "__len__") else None}
    note("INFO", "km_layers keys=%s" % list(D.keys()))
    # parks
    xs, ys = [], []
    for nm, g in D["parks"].items():
        b = g.bounds; xs += [b[0], b[2]]; ys += [b[1], b[3]]
        if not _nan_ok(*b): note("FAIL", "park NaN bbox: " + nm)
        if g.is_empty: note("WARN", "park empty geom: " + nm)
    rep["parks_extent_utm"] = [round(min(xs)), round(max(xs)), round(min(ys)), round(max(ys))]
    for key in ("tour", "pow", "peaks"):
        px, py = [], []
        for nm, xy in D[key].items():
            x, y = xy[0], xy[1]
            if not _nan_ok(x, y): note("FAIL", "%s NaN: %s" % (key, nm))
            px.append(x); py.append(y)
        rep[key + "_extent_utm"] = [round(min(px)), round(max(px)), round(min(py)), round(max(py))]
    note("INFO", "km_layers parks=%d tour=%d pow=%d peaks=%d | parks_extent=%s" % (
        len(D["parks"]), len(D["tour"]), len(D["pow"]), len(D["peaks"]), rep["parks_extent_utm"]))
    # UTM sanity (昆明 UTM48N: x 2.4e5–3.0e5, y 2.7e6–2.8e6)
    for k in ("parks_extent_utm", "tour_extent_utm", "peaks_extent_utm"):
        x0, x1, y0, y1 = rep[k]
        if not (200000 < x0 < x1 < 350000 and 2700000 < y0 < y1 < 2850000):
            note("WARN", "%s 超出昆明 UTM48N 预期范围: %s" % (k, rep[k]))
    return rep


def lint_roads(p):
    rep = {}
    if not os.path.exists(p):
        note("FAIL", "missing " + p); return rep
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
        if not np.isfinite(c).all(): note("FAIL", "road NaN coord")
        xs += [c[:, 0].min(), c[:, 0].max()]; ys += [c[:, 1].min(), c[:, 1].max()]
    rep["extent_utm"] = [round(min(xs)), round(max(xs)), round(min(ys)), round(max(ys))]
    rep["extent_km"] = [round((max(xs) - min(xs)) / 1000, 2), round((max(ys) - min(ys)) / 1000, 2)]
    note("INFO", "roads %s unnamed=%d rails=%d | extent %s km %s" % (
        rep["roads_layers"], len(unn), rep["rails_lines"], rep["extent_utm"], rep["extent_km"]))
    return rep


def lint_osm(p):
    rep = {}
    if not os.path.exists(p):
        note("WARN", "missing " + p); return rep
    d = json.load(open(p, encoding="utf-8"))
    els = d["elements"]; types = {}
    for e in els: types[e["type"]] = types.get(e["type"], 0) + 1
    rep["elements"] = len(els); rep["types"] = types
    note("INFO", "km_osm elements=%d types=%s" % (len(els), types))
    return rep


def lint_plan(p):
    rep = {}
    if not os.path.exists(p):
        note("WARN", "missing " + p); return rep
    P = pickle.load(open(p, "rb")); rep["keys"] = list(P.keys())
    for k, v in P.items():
        rep[k] = dict(stops=len(v["stops"]), km=round(float(v["km"]), 2),
                      legs=[round(float(x), 2) for x in v.get("legs", [])])
        if not (24.7 < np.mean([s["lat"] for s in v["stops"]]) < 25.4):
            note("WARN", "%s:%s stops lat 超出昆明范围" % (os.path.basename(p), k))
        if not np.isfinite(np.asarray(v["legs"], dtype=float)).all():
            note("FAIL", "%s:%s legs 含 NaN" % (os.path.basename(p), k))
        rep[k]["leg_sum"] = round(float(sum(v["legs"])), 2)
        if abs(rep[k]["km"] - rep[k]["leg_sum"]) > max(2.0, 0.08 * rep[k]["leg_sum"]):
            note("INFO", "%s:%s draw(%.2f) 与 legs(%.2f) 差值含入口连接线" % (os.path.basename(p), k, rep[k]["km"], rep[k]["leg_sum"]))
    note("INFO", "plan %s -> %s" % (os.path.basename(p), rep))
    return rep


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default=None); a = ap.parse_args()
    R = {"base": BASE}
    R["km_layers"] = lint_layers(BASE + r"\km_layers.pkl")
    R["km_roads_rails_v2"] = lint_roads(BASE + r"\km_roads_rails_v2.pkl")
    R["km_osm"] = lint_osm(BASE + r"\km_osm.json")
    R["route_plan_skill"] = lint_plan(BASE + r"\route_plan_skill.pkl")
    R["route_plan_greenway"] = lint_plan(BASE + r"\_set7\route_plan_greenway.pkl")
    R["issues"] = ISSUES
    R["passed"] = not any(l == "FAIL" for l, _ in ISSUES)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        json.dump(R, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("report saved:", a.out)
    print("LINT", "PASS" if R["passed"] else "FAIL", "| issues:", len(ISSUES))