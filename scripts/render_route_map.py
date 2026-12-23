# -*- coding: utf-8 -*-
# DEPRECATED(v8): 单点扫描旧版；新任务走 render_route_global.py / render_traffic_route_map.py。保留仅作回归/留档，禁止用于新交付。
"""主题线路规划图成图（手册配准扫描底图 + OSM 最短路overlay）。
整饰（图例/指北针/比例尺）全部置于图框外底带 -> 不遮挡底图（压线恒0）。
用法：
  python render_route_map.py --theme scenic --plan route_plan.pkl --out x.png [--preview]
主题->模板：scenic=traffic_blue(浅蓝) greenway=traffic_green(浅绿)
"""
import os, sys, json, math, argparse, pickle
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mapkit as mk

SCAN = r"F:\ARCGIS数据\实习数据\ex3\YNKM1.img"
THEME = {
    "scenic": dict(tpl="traffic_blue", title="昆明旅游景区线路规划图",
                   pt_label="景区", stop="#27AE60", route="#C0392B"),
    "greenway": dict(tpl="traffic_green", title="昆明城市绿道骑行线路规划图",
                     pt_label="绿道驿站", stop="#1E7F4B", route="#C0392B"),
}
FIG_W, FIG_H = 11.69, 8.27


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--theme", required=True, choices=list(THEME))
    ap.add_argument("--plan", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--preview", action="store_true")
    args = ap.parse_args()
    th = THEME[args.theme]
    T = mk.TEMPLATES[th["tpl"]]
    plan = pickle.load(open(args.plan, "rb"))[args.theme]
    stops, route = plan["stops"], plan["draw"]

    from osgeo import gdal
    gdal.UseExceptions()
    ds = gdal.Open(SCAN)
    gt = ds.GetGeoTransform()
    RW, RH = ds.RasterXSize, ds.RasterYSize
    lon0, lat0, dpx = gt[0], gt[3], gt[1]

    pts = [(s["lon"], s["lat"]) for s in stops] + list(route)
    FX, FW, FY0, FH = 0.065, 0.87, 0.315, 0.60
    target = (FW * FIG_W) / (FH * FIG_H)
    for mLon, mLat in ((0.016, 0.014), (0.008, 0.006), (0.004, 0.003)):
        lonW = min(p[0] for p in pts) - mLon; lonE = max(p[0] for p in pts) + mLon
        latS = min(p[1] for p in pts) - mLat; latN = max(p[1] for p in pts) + mLat
        latC = (latS + latN) / 2
        KX = 111320 * math.cos(math.radians(latC)) / 1000.0   # km / deg lon
        KY = 110900 / 1000.0                                # km / deg lat
        for _ in range(3):
            kw, kh = (lonE - lonW) * KX, (latN - latS) * KY
            if kw / kh < target:
                need = kh * target / KX; c = (lonW + lonE) / 2
                lonW, lonE = c - need / 2, c + need / 2
            else:
                need = kw / target / KY; c = (latS + latN) / 2
                latS, latN = c - need / 2, c + need / 2
            lonW = max(lonW, lon0); lonE = min(lonE, lon0 + RW * dpx)
            latN = min(latN, lat0); latS = max(latS, lat0 - RH * dpx)
        kw, kh = (lonE - lonW) * KX, (latN - latS) * KY
        if abs(kw / kh - target) / target < 0.02:
            break
    kw, kh = (lonE - lonW) * KX, (latN - latS) * KY
    if abs(kw / kh - target) / target >= 0.02:
        # 兜底：取底图全宽消除灰边，纬度按框比反算（站点居中）
        lonW, lonE = lon0, lon0 + RW * dpx
        kw = (lonE - lonW) * KX
        need = kw / target / KY
        c = (min(p[1] for p in pts) + max(p[1] for p in pts)) / 2
        latS, latN = c - need / 2, c + need / 2
        latN = min(latN, lat0); latS = max(latS, lat0 - RH * dpx)
    km_w, km_h = (lonE - lonW) * KX, (latN - latS) * KY
    xoff = int(round((lonW - lon0) / dpx)); yoff = int(round((lat0 - latN) / dpx))
    xsize = int(round((lonE - lonW) / dpx)); ysize = int(round((latN - latS) / dpx))
    arr = ds.ReadAsArray(xoff, yoff, xsize, ysize)
    img = np.transpose(arr, (1, 2, 0))

    dpi = 110 if args.preview else 300
    mk.setup_fonts()
    fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=dpi, facecolor=T["bg"])
    fig.text(0.5, 0.955, th["title"], ha="center", va="center", fontsize=28,
             color="black", family="SimSun", fontweight="bold")
    fig.add_artist(Rectangle((FX + 0.0048, FY0 - 0.0068), FW, FH, transform=fig.transFigure,
                             facecolor="#7A6A5A", edgecolor="none", alpha=0.40, zorder=-5))
    ax = fig.add_axes([FX, FY0, FW, FH], zorder=2)
    ax.set_xlim(0, km_w * 1000); ax.set_ylim(0, km_h * 1000)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_edgecolor(T["frame"]); sp.set_linewidth(1.45)
    ax.imshow(img, extent=(0, km_w * 1000, 0, km_h * 1000), zorder=1, interpolation="lanczos")

    def XY(lon, lat):
        return (lon - lonW) * KX * 1000, (lat - latS) * KY * 1000

    rp = np.array([XY(*p) for p in route])
    ax.plot(rp[:, 0], rp[:, 1], color="#FFFFFF", lw=5.0, alpha=0.90, zorder=4,
            solid_capstyle="round", solid_joinstyle="round")
    ax.plot(rp[:, 0], rp[:, 1], color=th["route"], lw=2.8, alpha=0.97, zorder=5,
            solid_capstyle="round", solid_joinstyle="round")

    # 站点：编号圆点 + 名称注记（四向避让）
    placed = []
    for i, s in enumerate(stops, 1):
        x, y = XY(s["lon"], s["lat"])
        ax.scatter([x], [y], s=150, color=th["stop"], edgecolors="white", linewidths=1.4, zorder=6)
        ax.text(x, y, str(i), color="white", fontsize=8.6, ha="center", va="center",
                family="Georgia", fontweight="bold", zorder=7)
        name = s["name"]
        ch_px = 10.2 * dpi / 72.0
        ppm = (FH * FIG_H * dpi) / (km_h * 1000.0)   # 像素/米
        w = (len(name) * ch_px + 0.36 * ch_px + 8) / ppm
        h = (1.2 * ch_px + 0.36 * ch_px) / ppm
        off = 0.55 * h
        best = None
        for dx, dy in ((off, off), (-off - w, off), (off, -off - h), (-off - w, -off - h),
                       (off, 0), (-off - w, 0)):
            r = (x + dx, y + dy, x + dx + w, y + dy + h)
            if r[0] < 60 or r[2] > km_w * 1000 - 60 or r[1] < 60 or r[3] > km_h * 1000 - 60:
                continue
            if any(not (r[2] < q[0] or q[2] < r[0] or r[3] < q[1] or q[3] < r[1]) for q in placed):
                continue
            best = r; break
        if best is None:
            best = (x + off, y + off, x + off + w, y + off + h)
        placed.append(best)
        ax.text(best[0] + 0.18 * ch_px / ppm, best[1] + h / 2, name, fontsize=10.2, family="FangSong",
                color="#20242A", va="center", ha="left", zorder=7,
                bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="none", alpha=0.86))

    # 底带整饰（图框外，压线恒0）
    ov = fig.add_axes([0, 0, 1, 1], zorder=20, frameon=False)
    ov.set_xlim(0, 1); ov.set_ylim(0, 1); ov.set_xticks([]); ov.set_yticks([])
    ov.patch.set_visible(False)
    Lband = dict(FIG_W=FIG_W, FIG_H=FIG_H, FX=FX, FY0=0.05, FW=FW, FH=0.245)
    items = [(th["pt_label"], "patch", dict(fc=th["stop"], ec="white")),
             ("规划线路（路网最短路）", "line", dict(color=th["route"], lw=2.2)),
             ("手册配准底图", "patch", dict(fc="#C9C9C9", ec="#8A8A8A"))]
    meta = (f"线路总长　{plan['km']:.1f} km　站点　{len(stops)} 个",
            f"图幅　{km_w:.1f} km × {km_h:.1f} km")
    bb_leg = mk.legend_panel(ov, Lband, th["tpl"], items, meta, pos="tl", width=0.20, row_h=0.032)
    Lcomp = dict(FIG_W=FIG_W, FIG_H=FIG_H, FX=0.315, FY0=0.05, FW=0.16, FH=0.245)
    bb_comp = mk.add_compass(fig, Lcomp, size=0.075, margin=0.016)
    bb_scale = mk.scalebar(ov, Lband, km_w, pos="br")
    fig.text(FX, 0.016, "底图：实习手册 ex3 昆明配准图 YNKM1.img（Xian80 / CM102E）　线路：OSM 路网最短路计算",
             fontsize=9.0, family="FangSong", color="#3A3A3A", ha="left", va="center")
    # 遮挡自检：整饰 bbox 与图框交集必须为 0
    frame = (FX, FY0, FX + FW, FY0 + FH)
    occ = {}
    for nm, bb in (("legend", bb_leg), ("compass", bb_comp), ("scalebar", bb_scale)):
        ix = max(0.0, min(bb[2], frame[2]) - max(bb[0], frame[0]))
        iy = max(0.0, min(bb[3], frame[3]) - max(bb[1], frame[1]))
        occ[nm] = round(ix * iy, 6)
    print("frame_overlap", occ, "km", round(km_w, 2), round(km_h, 2), "route_km", round(plan["km"], 2))
    mk.save_png(fig, args.out, dpi=dpi)
    print("saved", args.out)


if __name__ == "__main__":
    main()