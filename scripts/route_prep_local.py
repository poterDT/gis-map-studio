# -*- coding: utf-8 -*-
"""本地站点(UTM32648 图层转 WGS84，或已是 WGS84 经纬度) -> 投影主路网建图 -> snap -> 最短路 -> plan pkl

用法：
  python route_prep_local.py --stops stops.json --out route_plan_x.pkl --key greenway --label 绿道
  stops.json 格式：{"greenway": [["站名", lon, lat], ...按顺序...]}   (WGS84 经纬度)
要点（pitfalls v9）：
  · 建图源固定用 km_roads_rails_v2（trunk/primary/secondary/unnamed），不要用 km_osm 全量小街（连通性差会绕路）
  · 站点若来自地图 MCP(GCJ-02) 必须先 gcj2wgs；本地 pkl 图层已是 WGS84，不要再逆解
  · 打印每站 dev(m)，>700m 警告换点；段里程 > 直线×2.5 打印 CHECK
"""
import json, math, pickle, argparse
import numpy as np
import networkx as nx
from scipy.spatial import cKDTree
from osgeo import osr
osr.UseExceptions()

import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _gisconfig as _cfg
_RD = _cfg.defaults("route_prep")
BASE = os.environ.get("GIS_MAPS_TRAFFIC_BASE") or _cfg.defaults("traffic")["base_dir"]
_s = osr.SpatialReference(); _s.ImportFromEPSG(32648)
_d = osr.SpatialReference(); _d.ImportFromEPSG(4326)
_d.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
TR = osr.CoordinateTransformation(_s, _d)


def utm2wgs(x, y):
    lo, la, _ = TR.TransformPoint(x, y)
    return round(lo, 6), round(la, 6)


def hav(a, b):
    lon1, lat1 = a; lon2, lat2 = b
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1; dl = math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(h))


def add_pts(G, pts):
    for u, v in zip(pts[:-1], pts[1:]):
        if u == v: continue
        w = hav(u, v)
        if G.has_edge(u, v): G[u][v]["weight"] = min(G[u][v]["weight"], w)
        else: G.add_edge(u, v, weight=w)


def build_pkl_graph(pkl_path):
    p = pickle.load(open(pkl_path, "rb"))
    G = nx.Graph()
    lines = list(p.get("unnamed_roads", []))
    for cls in p.get("roads", {}).values():
        for ls in cls.values(): lines += ls
    for ln in lines:
        add_pts(G, [utm2wgs(x, y) for x, y in ln.coords])
    cc = sorted(nx.connected_components(G), key=len, reverse=True)
    print("graph nodes %d edges %d cc %s" % (G.number_of_nodes(), G.number_of_edges(), [len(c) for c in cc[:4]]))
    return G.subgraph(cc[0]).copy()


def run(key, label, stops_in, G, out, save=True):
    keys = np.array(list(G.nodes())); tree = cKDTree(keys)
    stops = []
    for nm, lo, la in stops_in:
        dv, ix = tree.query([lo, la]); nd = tuple(keys[ix]); dev = hav((lo, la), nd)
        flag = "  <-- WARN >%dm 换点" % int(_RD["snap_warn_m"]) if dev > _RD["snap_warn_m"] else ""
        print("  snap %-12s dev %5.0f m%s" % (nm, dev, flag))
        stops.append(dict(name=nm, lon=lo, lat=la, snap=nd))
    legs, draw = [], [(stops[0]["lon"], stops[0]["lat"])]
    for s, t in zip(stops[:-1], stops[1:]):
        path = nx.shortest_path(G, s["snap"], t["snap"], weight="weight")
        legs.append(sum(G[u][v]["weight"] for u, v in zip(path[:-1], path[1:])) / 1000)
        draw.append(s["snap"]); draw.extend(path[1:]); draw.append((t["lon"], t["lat"]))
        straight = hav((s["lon"], s["lat"]), (t["lon"], t["lat"])) / 1000
        if legs[-1] > straight * _RD["leg_straight_factor"]:
            print("  CHECK leg %s→%s %.2fkm vs 直线 %.2fkm (>2.5x，查绕路/snap)" % (s["name"], t["name"], legs[-1], straight))
    km = sum(hav(u, v) for u, v in zip(draw[:-1], draw[1:])) / 1000
    print(key, "legs", [round(v, 2) for v in legs], "sum", round(sum(legs), 2), "draw", round(km, 2))
    plan = {key: dict(label=label, stops=stops, draw=draw, km=km, legs=legs)}
    if save:
        pickle.dump(plan, open(out, "wb"))
        print("saved", out)
    return plan


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stops", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--key", default="greenway")
    ap.add_argument("--label", default="绿道")
    ap.add_argument("--pkl", default=BASE + r"\km_roads_rails_v2.pkl")
    a = ap.parse_args()
    G = build_pkl_graph(a.pkl)
    sj = json.load(open(a.stops, encoding="utf-8-sig"))
    run(a.key, a.label, sj[a.key], G, a.out)