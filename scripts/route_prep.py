# -*- coding: utf-8 -*-
"""主题线路准备（MCP 取点版）：站点坐标来自地图 MCP route_plan_v2（GCJ-02），
本脚本只做 坐标换算 -> 路网建图 -> snapping -> 最短路 -> 显示折线，全部工具计算。
用法：python route_prep.py --osm km_osm.json --stops stops.json --out route_plan.pkl [--pkl km_roads_rails_v2.pkl]
stops.json 格式：{"<主题key>": [["名称", gcj_lon, gcj_lat], ...按线路顺序...], ...}（主题key 对应 config/traffic_themes.json）
红线：禁止手画/直线连接站点；线路=OSM 路网最短路+站点入口连接线；里程=绘制折线实长。
"""
import json, math, pickle, argparse
import numpy as np
import networkx as nx
from scipy.spatial import cKDTree
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _gisconfig as _cfg
_RD = _cfg.defaults("route_prep")

# ---- GCJ-02 -> WGS84（迭代逆解；_tl=transformLat, _tg=transformLon，勿swap）----
A = 6378245.0; EE = 0.00669342162296594323
def _tl(x, y):
    r = -100 + 2*x + 3*y + 0.2*y*y + 0.1*x*y + 0.2*math.sqrt(abs(x))
    r += (20*math.sin(6*x*math.pi) + 20*math.sin(2*x*math.pi))*2/3
    r += (20*math.sin(y*math.pi) + 40*math.sin(y/3*math.pi))*2/3
    r += (160*math.sin(y/12*math.pi) + 320*math.sin(y*math.pi/30))*2/3
    return r
def _tg(x, y):
    r = 300 + x + 2*y + 0.1*x*x + 0.1*x*y + 0.1*math.sqrt(abs(x))
    r += (20*math.sin(6*x*math.pi) + 20*math.sin(2*x*math.pi))*2/3
    r += (20*math.sin(x*math.pi) + 40*math.sin(x/3*math.pi))*2/3
    r += (150*math.sin(x/12*math.pi) + 300*math.sin(x/30*math.pi))*2/3
    return r
def gcj2wgs(lon, lat):
    wlon, wlat = lon, lat
    for _ in range(int(_RD["gcj_iterations"])):
        dlat = _tl(wlon-105, wlat-35); dlon = _tg(wlon-105, wlat-35)
        rl = wlat/180*math.pi
        m = 1 - EE*math.sin(rl)**2; sm = math.sqrt(m)
        dlat = (dlat*180)/((A*(1-EE))/(m*sm)*math.pi)
        dlon = (dlon*180)/(A/sm*math.cos(rl)*math.pi)
        wlon += lon-(wlon+dlon); wlat += lat-(wlat+dlat)
    return wlon, wlat

def hav(a, b):
    lon1, lat1 = a; lon2, lat2 = b
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2-p1; dl = math.radians(lon2-lon1)
    h = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*6371000*math.asin(math.sqrt(h))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--osm", required=True)
    ap.add_argument("--stops", required=True)
    ap.add_argument("--out", default="route_plan.pkl")
    ap.add_argument("--pkl", default=None, help="可选：投影路网 pkl（UTM 32648）补小街道")
    args = ap.parse_args()

    d = json.load(open(args.osm, encoding="utf-8"))
    DRIVE = {"motorway","trunk","primary","secondary","tertiary","unclassified","residential",
             "living_street","motorway_link","trunk_link","primary_link","secondary_link","tertiary_link"}
    G = nx.Graph()
    for e in d["elements"]:
        if e["type"] != "way": continue
        if e.get("tags", {}).get("highway") not in DRIVE: continue
        pts = [(round(p["lon"],6), round(p["lat"],6)) for p in (e.get("geometry") or [])]
        for u, v in zip(pts[:-1], pts[1:]):
            if u == v: continue
            w = hav(u, v)
            if G.has_edge(u, v): G[u][v]["weight"] = min(G[u][v]["weight"], w)
            else: G.add_edge(u, v, weight=w)
    if args.pkl:
        from osgeo import osr
        osr.UseExceptions()
        src = osr.SpatialReference(); src.ImportFromEPSG(32648)
        dst = osr.SpatialReference(); dst.ImportFromEPSG(4326)
        dst.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
        tr = osr.CoordinateTransformation(src, dst)
        p = pickle.load(open(args.pkl, "rb"))
        lines = list(p.get("unnamed_roads", []))
        for cls in p.get("roads", {}).values():
            for ls in cls.values(): lines += ls
        for ln in lines:
            pts = []
            for x, y in ln.coords:
                lo, la, _ = tr.TransformPoint(x, y)
                pts.append((round(lo,6), round(la,6)))
            for u, v in zip(pts[:-1], pts[1:]):
                if u == v: continue
                w = hav(u, v)
                if G.has_edge(u, v): G[u][v]["weight"] = min(G[u][v]["weight"], w)
                else: G.add_edge(u, v, weight=w)
    G = G.subgraph(max(nx.connected_components(G), key=len)).copy()
    print("graph", G.number_of_nodes(), G.number_of_edges())
    keys = np.array(list(G.nodes())); tree = cKDTree(keys)

    stops_in = json.load(open(args.stops, encoding="utf-8-sig"))
    plan = {}
    for key, lst in stops_in.items():
        stops = []
        for nm, glon, glat in lst:
            lon, lat = gcj2wgs(glon, glat)
            _, i = tree.query([lon, lat])
            dev = hav((lon, lat), tuple(keys[i]))
            print("  snap", key, nm, "dev_m", round(dev, 1))
            if dev > _RD["snap_warn_m"]: print("  WARN 入口偏差>%dm，考虑换校区/换点" % int(_RD["snap_warn_m"]))
            stops.append(dict(name=nm, lon=lon, lat=lat, snap=tuple(keys[i])))
        legs, draw = [], [(stops[0]["lon"], stops[0]["lat"])]
        for s, t in zip(stops[:-1], stops[1:]):
            path = nx.shortest_path(G, s["snap"], t["snap"], weight="weight")
            legs.append(sum(G[u][v]["weight"] for u, v in zip(path[:-1], path[1:]))/1000)
            draw.append(s["snap"]); draw.extend(path[1:]); draw.append((t["lon"], t["lat"]))
        km = sum(hav(u, v) for u, v in zip(draw[:-1], draw[1:]))/1000
        plan[key] = dict(label=_cfg.themes().get(key, {}).get("pt_label", key),
                         stops=stops, draw=draw, km=km, legs=legs)
        print(key, "legs_km", [round(x,2) for x in legs], "draw_km", round(km,2))
    pickle.dump(plan, open(args.out, "wb"))
    print("saved", args.out)

if __name__ == "__main__":
    main()