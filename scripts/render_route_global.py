# -*- coding: utf-8 -*-
"""主题线路规划图 v4 —— 矢量交通分布图底板（新配色模板）+ 路网最短路主题线路

模板来源（已验收）：昆明旅游景区交通分布图_新配色（palB）
  · 页面白、米棕底 #F4ECDD、黑色粗图框+右下灰影
  · 分级蓝色路网（trunk 1.60 / primary 1.32 / unnamed 1.05 / secondary 0.85）
  · 枕木铁路（白描边 + 黑线 + 290m 间距短横）、公园绿面 #D3E5C6
  · 山峰▲ / 寺庙● / 景点●、FangSong 注记 + 白描边、四角星指北针、双线框图例、白底比例尺
叠加层：主题站点（编号圆点）+ route_plan.pkl 的 draw 折线（OSM 路网最短路，工具计算）
整饰定位：占用栅格硬约束 score==0（三件套不得压到任何道路/铁路/公园/POI/站点/线路）；
          顺序 图例→比例尺(多刻度取零占用)→指北针，零占用候选里取离模板锚点最近者；
          密集城区无零占用口袋时加 --legend-strip：图框收窄，三件套移到图框外右侧整饰栏（零遮挡由构造保证）
用法：
  python render_traffic_route_map.py --theme scenic --plan route_plan_skill.pkl --out x.png [--preview] [--legend-strip]
"""
import os, sys, math, pickle, argparse
# --- 环境引导：探测 QGIS（不写死 D:\QGIS），注入 PATH / PYTHONPATH / QT_* ---
import sys as _sys
_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (_HERE, os.path.dirname(_HERE)):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
import qgis_env as _qenv
QENV = _qenv.apply()
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.patches import Rectangle, Polygon as MplPolygon
from matplotlib.collections import LineCollection
from matplotlib.path import Path as MplPath
from matplotlib.transforms import Bbox
from shapely.geometry import box
from osgeo import osr
osr.UseExceptions()

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _gisconfig as _cfg
_TD = _cfg.defaults("traffic")
BASE = os.path.expanduser(os.environ.get("GIS_MAPS_TRAFFIC_BASE") or _TD["base_dir"])

# ---------- 配色（与 palB 模板一致） ----------
PAGE = "white"
LAND = "#F4ECDD"
PARK_F, PARK_E = "#D3E5C6", "#6E8F63"
C_MAIN, C_SEC = "#1F5673", "#4D88A6"
RAIL_C = "#0d0d0d"
PEAK_C = "#111111"
TEMPLE_C = "#D97724"
TOUR_C = "#B53A4A"
PANEL = "#F4FAFC"
ROUTE_C = "#C0392B"

# 站点显示名（仅做括注精简，不改变机构名）
DISPLAY = {
    "云南师范大学(一二一西南联大校区)": "云南师范大学(西南联大校区)",
    "云南师范大学（一二一西南联大校区）": "云南师范大学(西南联大校区)",
}
THEMES = _cfg.themes()

FIG_W, FIG_H = 11.69, 8.27
FX, FY, FW, FH = 0.045, 0.055, 0.91, 0.824
ASPECT = (FW * FIG_W) / (FH * FIG_H)

# ---------- 坐标 ----------
_s = osr.SpatialReference(); _s.ImportFromEPSG(4326); _s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
_d = osr.SpatialReference(); _d.ImportFromEPSG(32648); _d.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
CT = osr.CoordinateTransformation(_s, _d)
def prj(lon, lat):
    x, y, _z = CT.TransformPoint(lon, lat)
    return x, y

_NEED = [os.path.join(BASE, "km_layers.pkl"), os.path.join(BASE, "km_roads_rails_v2.pkl")]
if not all(os.path.exists(f) for f in _NEED):
    sys.exit("[render_route_global] 缺底图数据，缺的是：\n  " + "\n  ".join(f for f in _NEED if not os.path.exists(f))
             + "\n  修复：设 GIS_MAPS_TRAFFIC_BASE 指向含 km_layers.pkl / km_roads_rails_v2.pkl 的目录，"
               "或先跑 route_prep_local.py 生成。本仓库不含任何底图数据。")
D = pickle.load(open(_NEED[0], "rb"))
parks, tour, pow_, peaks = D["parks"], D["tour"], D["pow"], D["peaks"]
V2 = pickle.load(open(_NEED[1], "rb"))
ROADS, UNNAMED_ROADS, RAILS = V2["roads"], V2["unnamed_roads"], V2["rails"]

ap = argparse.ArgumentParser()
ap.add_argument("--theme", required=True, choices=list(THEMES))
ap.add_argument("--plan", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--preview", action="store_true")
ap.add_argument("--pad", type=float, default=_TD["pad_m"], help="路线外扩边距(米)")
ap.add_argument("--window", default="route", choices=["route", "global"], help="route=按线路bbox外扩pad；global=底图全域(全部路网/公园/POI外包框)")
ap.add_argument("--legend-strip", action="store_true", help="图例+比例尺移到图框右侧空白栏（图内零遮挡）；指北针仍在图内零占用择空")
ap.add_argument("--bg", default="brown", choices=["brown", "green", "purple", "blue", "yellow"], help="底图底色：brown=米棕 palB；green=浅绿（四川 v3 采样）；purple=浅紫（陕西 v3 采样）；blue=浅蓝（贵州 v3 采样）")
ap.add_argument("--compact-stops", action="store_true", help="全域版站点防叠：缩小站点圆点，相距过近的圆点在显示空间贪心错位，并用引线回指真实点位")
args = ap.parse_args()
STRIP = bool(args.legend_strip)
if args.bg != "brown":
    _bgd = _TD["bg"][args.bg]
    LAND, PANEL = _bgd["land"], _bgd["panel"]
if STRIP:
    FW = _TD["strip_frame_w"]
    ASPECT = (FW * FIG_W) / (FH * FIG_H)
SB_BG = "white" if (STRIP or args.bg == "brown") else PANEL      # 比例尺衬垫色

th = THEMES[args.theme]
plan = pickle.load(open(args.plan, "rb"))[args.theme]
dpi = _TD["dpi_preview"] if args.preview else _TD["dpi_final"]
DSC = dpi / 200.0            # 相对 palB 200dpi 的显示缩放
PT = dpi / 72.0              # 1pt = ? px

# ---------- 窗口：路线外扩 pad 后按图框比例 aspect-fit ----------
route_xy = [prj(lo, la) for lo, la in plan["draw"]]
stops_xy = [prj(s["lon"], s["lat"]) for s in plan["stops"]]
axs = [p[0] for p in route_xy + stops_xy]; ays = [p[1] for p in route_xy + stops_xy]
if args.window == "global":
    # 底图全域：全部路网(主干/次干/无名)+铁路+公园+POI 的外包框，再留 450m 边
    gx_, gy_ = [], []
    _all_lines = list(UNNAMED_ROADS)
    for ls in RAILS.values(): _all_lines += ls
    for hw in ("trunk", "primary", "secondary"):
        for ls in ROADS[hw].values(): _all_lines += ls
    for ln in _all_lines:
        for x, y in ln.coords: gx_.append(x); gy_.append(y)
    for gm in parks.values():
        a, b, c, d_ = gm.bounds; gx_ += [a, c]; gy_ += [b, d_]
    for dct in (tour, pow_, peaks):
        for x, y in dct.values(): gx_.append(x); gy_.append(y)
    GM = 450.0
    bx0, bx1 = min(gx_) - GM, max(gx_) + GM
    by0, by1 = min(gy_) - GM, max(gy_) + GM
else:
    bx0, bx1 = min(axs) - args.pad, max(axs) + args.pad
    by0, by1 = min(ays) - args.pad, max(ays) + args.pad
w_, h_ = bx1 - bx0, by1 - by0
if w_ / h_ < ASPECT:
    w_ = h_ * ASPECT
else:
    h_ = w_ / ASPECT
cx_, cy_ = (bx0 + bx1) / 2, (by0 + by1) / 2
X0, X1 = cx_ - w_ / 2, cx_ + w_ / 2
Y0, Y1 = cy_ - h_ / 2, cy_ + h_ / 2
W_KM, H_KM = (X1 - X0) / 1000.0, (Y1 - Y0) / 1000.0
CLIP = box(X0 - 400, Y0 - 400, X1 + 400, Y1 + 400)
S = W_KM / 37.8            # 相对 palB 全图（37.8km 宽）的比例
M_PER_PT = (X1 - X0) / (FW * FIG_W * 72.0)   # 1pt 相当于多少米（数据单位）

fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=dpi, facecolor=PAGE)
fig.text(0.5, 0.952, th["title"], ha="center", va="center", fontsize=30, color="black", family="SimSun")
fig.add_artist(Rectangle((FX + 0.006, FY - 0.010), FW, FH, transform=fig.transFigure,
                         facecolor="#8a8a8a", edgecolor="none", zorder=1))
ax = fig.add_axes([FX, FY, FW, FH], zorder=2)
ax.set_facecolor(LAND)
for sp in ax.spines.values():
    sp.set_linewidth(2.0); sp.set_color("black")
ax.set_xlim(X0, X1); ax.set_ylim(Y0, Y1)
ax.set_aspect("equal", adjustable="box")
ax.set_xticks([]); ax.set_yticks([])

ov = fig.add_axes([FX, FY, FW, FH], zorder=8, frameon=False)
ov.set_xlim(0, 1); ov.set_ylim(0, 1); ov.set_xticks([]); ov.set_yticks([])
ov.patch.set_visible(False)
W_in, H_in = FW * FIG_W, FH * FIG_H

# ---------- 公园面 ----------
def poly_parts(g):
    if g.is_empty: return []
    if g.geom_type == "Polygon": return [g]
    if g.geom_type in ("MultiPolygon", "GeometryCollection"):
        out = []
        for x in g.geoms: out += poly_parts(x)
        return out
    return []

for name, gm in parks.items():
    if not gm.intersects(CLIP): continue
    for p in poly_parts(gm):
        if p.area < 5000: continue
        for pp in poly_parts(p.intersection(CLIP)):
            if pp.area < 2000: continue
            ax.add_patch(MplPolygon(np.asarray(pp.exterior.coords), closed=True, facecolor=PARK_F,
                                    edgecolor=PARK_E, linewidth=0.55, zorder=3))
            for hole in pp.interiors:
                ax.add_patch(MplPolygon(np.asarray(hole.coords), closed=True, facecolor=LAND,
                                        edgecolor=PARK_E, linewidth=0.5, zorder=3.01))

# ---------- 道路 ----------
def clip_lines(lines_iter):
    segs = []
    for ln in lines_iter:
        gi = ln.intersection(CLIP)
        if gi.is_empty: continue
        if gi.geom_type == "LineString": segs.append(np.asarray(gi.coords))
        elif gi.geom_type == "MultiLineString": segs += [np.asarray(g.coords) for g in gi.geoms]
        elif gi.geom_type == "GeometryCollection":
            for g in gi.geoms:
                if g.geom_type == "LineString": segs.append(np.asarray(g.coords))
                elif g.geom_type == "MultiLineString": segs += [np.asarray(x.coords) for x in g.geoms]
    return segs

sec = clip_lines(l for ls in ROADS["secondary"].values() for l in ls)
unn = clip_lines(UNNAMED_ROADS)
pri = clip_lines(l for ls in ROADS["primary"].values() for l in ls)
tru = clip_lines(l for ls in ROADS["trunk"].values() for l in ls)
if sec: ax.add_collection(LineCollection(sec, colors=C_SEC, linewidths=0.85, zorder=4.0, capstyle="round", joinstyle="round"))
if unn: ax.add_collection(LineCollection(unn, colors=C_MAIN, linewidths=1.05, zorder=4.05, capstyle="round", joinstyle="round"))
if pri: ax.add_collection(LineCollection(pri, colors=C_MAIN, linewidths=1.32, zorder=4.1, capstyle="round", joinstyle="round"))
if tru: ax.add_collection(LineCollection(tru, colors=C_MAIN, linewidths=1.60, zorder=4.15, capstyle="round", joinstyle="round"))

# ---------- 铁路：去重 + 枕木 ----------
_cand = []
for _k, _ls in RAILS.items():
    for _ln in _ls:
        gi = _ln.intersection(CLIP)
        if gi.is_empty: continue
        if gi.geom_type == "LineString" and gi.length >= 250: _cand.append(gi)
        elif gi.geom_type == "MultiLineString": _cand += [g for g in gi.geoms if g.length >= 250]
_cand.sort(key=lambda l: -l.length)
_cov = None; _kept = []
for _ln in _cand:
    _b = _ln.buffer(32.0)
    if _cov is not None:
        if _b.difference(_cov).area / max(_b.area, 1e-9) < 0.35: continue
        _cov = _cov.union(_b)
    else:
        _cov = _b
    _kept.append(_ln)
rsegs = [np.asarray(l.coords) for l in _kept]
sleepers = []
if rsegs:
    ax.add_collection(LineCollection(rsegs, colors="white", linewidths=2.9, zorder=5.0, alpha=0.9, capstyle="round", joinstyle="round"))
    ax.add_collection(LineCollection(rsegs, colors=RAIL_C, linewidths=1.20, zorder=5.1, capstyle="round", joinstyle="round"))
    step, half = 290.0, 88.0
    for xy in rsegs:
        seg = np.diff(xy, axis=0); sl = np.hypot(seg[:, 0], seg[:, 1])
        cum = np.concatenate([[0], np.cumsum(sl)]); total = cum[-1]
        d_ = step * 0.5
        while d_ < total:
            i = min(int(np.searchsorted(cum, d_, side="right") - 1), len(seg) - 1)
            if i < 0: i = 0
            t = (d_ - cum[i]) / max(sl[i], 1e-9)
            p = xy[i] + t * seg[i]
            dd = seg[i] / max(sl[i], 1e-9)
            nx, ny = -dd[1], dd[0]
            sleepers.append([(p[0] - nx * half, p[1] - ny * half), (p[0] + nx * half, p[1] + ny * half)])
            d_ += step
    if sleepers:
        ax.add_collection(LineCollection(sleepers, colors=RAIL_C, linewidths=0.95, zorder=5.2, capstyle="butt"))

# ---------- 点状要素（去掉与主题站点重合的底图点，避免同名重复） ----------
def near_stop(x, y, r=None):
    if r is None:
        r = _TD["near_stop_m"]
    return any(math.hypot(x - sx, y - sy) < r for sx, sy in stops_xy)

peaks_v = {n: p for n, p in peaks.items() if not near_stop(*p)}
pow_v = {n: p for n, p in pow_.items() if not near_stop(*p)}
tour_v = {n: p for n, p in tour.items() if not near_stop(*p)}
for n, (x, y) in peaks_v.items():
    if X0 < x < X1 and Y0 < y < Y1:
        ax.scatter([x], [y], marker="^", s=52, c=PEAK_C, edgecolors=PEAK_C, linewidths=0.5, zorder=6)
for n, (x, y) in pow_v.items():
    if X0 < x < X1 and Y0 < y < Y1:
        ax.scatter([x], [y], marker="o", s=44, c=TEMPLE_C, edgecolors="#8f4a10", linewidths=0.6, zorder=6)
for n, (x, y) in tour_v.items():
    if X0 < x < X1 and Y0 < y < Y1:
        ax.scatter([x], [y], marker="o", s=44, c=TOUR_C, edgecolors="#5c1620", linewidths=0.7, zorder=6)

# ---------- 主题线路（路网最短路折线） ----------
rxy = np.asarray(route_xy)
ax.plot(rxy[:, 0], rxy[:, 1], color="white", linewidth=5.2, alpha=0.95, solid_capstyle="round",
        solid_joinstyle="round", zorder=5.5)
ax.plot(rxy[:, 0], rxy[:, 1], color=ROUTE_C, linewidth=2.7, alpha=1.0, solid_capstyle="round",
        solid_joinstyle="round", zorder=5.6)

# ---------- 主题站点（编号圆点） ----------
STOP_S = _TD.get("global_stop_s", 96.0) if args.compact_stops else 205.0
STOP_FS = _TD.get("global_stop_fs", 7.0) if args.compact_stops else 8.3
MARK_XY = list(stops_xy)
if args.compact_stops:
    # 全域窗图面尺度小，相距数百米的站点圆点会互相压盖：显示空间贪心错位（优先原位，其次近邻环），
    # 圆点偏离真实点位时用细引线回指真实位置（真实点留小锚点），避免指代错位。
    fig.canvas.draw()
    _rend0 = fig.canvas.get_renderer()
    _axb0 = ax.get_window_extent(_rend0)
    _inv0 = ax.transData.inverted()
    _rm = (math.sqrt(STOP_S) / 2.0 + 0.8) * PT          # 圆点半径(px，含白边)
    _sep = 2.0 * _rm + float(_TD.get("global_stop_gap_pt", 1.6)) * PT
    _placed_c = []
    MARK_XY = []
    _max_off = 0.0
    for _i, (_sx, _sy) in enumerate(stops_xy):
        _p = np.asarray(ax.transData.transform((_sx, _sy)), dtype=float)
        _cands = [_p]
        for _rad in (2, 4, 6, 8, 10, 12, 15, 18, 22, 26, 30, 36, 42):
            for _k in range(16):
                _a = 2 * math.pi * _k / 16
                _cands.append(_p + np.asarray([math.cos(_a), math.sin(_a)]) * _rad * PT)
        _chosen = None
        for _c in _cands:
            if (_c[0] < _axb0.x0 + _rm + PT or _c[0] > _axb0.x1 - _rm - PT
                    or _c[1] < _axb0.y0 + _rm + PT or _c[1] > _axb0.y1 - _rm - PT):
                continue
            if all(math.hypot(_c[0] - _q[0], _c[1] - _q[1]) >= _sep for _q in _placed_c):
                _chosen = _c; break
        if _chosen is None:
            _chosen = _p
        _placed_c.append(_chosen)
        _dx, _dy = _inv0.transform((float(_chosen[0]), float(_chosen[1])))
        MARK_XY.append((_dx, _dy))
        _off = math.hypot(_chosen[0] - _p[0], _chosen[1] - _p[1])
        _max_off = max(_max_off, _off / PT)
        if os.environ.get("STOP_DBG"):
            print("  stop %d off %.2f pt | p=(%.1f,%.1f) chosen=(%.1f,%.1f)" % (_i + 1, _off / PT, _p[0], _p[1], _chosen[0], _chosen[1]))
        # 小位移（默认 ≤12pt）只做图面微调、不画引线/锚点，避免圆点内出现"白点"或锚点糊到邻点；
        # 位移超过阈值才用细引线回指真实点位（真实点留小锚点）。
        if _off > float(_TD.get("global_stop_leader_pt", 12.0)) * PT:
            _ux, _uy = (_chosen[0] - _p[0]) / _off, (_chosen[1] - _p[1]) / _off
            _l0 = _inv0.transform((float(_p[0]), float(_p[1])))
            _l1 = _inv0.transform((float(_chosen[0] - _ux * _rm * 0.95), float(_chosen[1] - _uy * _rm * 0.95)))
            ax.plot([_l0[0], _l1[0]], [_l0[1], _l1[1]], color="#2b2b2b", linewidth=0.8, zorder=8.6,
                    solid_capstyle="round")
            ax.scatter([_sx], [_sy], s=9, c=th["stop"], edgecolors="white", linewidths=0.5, zorder=9.3)
    print("compact stops | max offset %.1f pt" % _max_off)
for i, (x, y) in enumerate(MARK_XY, 1):
    ax.scatter([x], [y], s=STOP_S, c=th["stop"], edgecolors="white", linewidths=1.2 if args.compact_stops else 1.4, zorder=9.0)
    ax.text(x, y, str(i), color="white", fontsize=STOP_FS, ha="center", va="center",
            family="Georgia", fontweight="bold", zorder=9.2)

# ================= 占用栅格 → 三件套位置搜索 =================
# 重要素（公园面 / POI 符号 / 站点 / 线路）权重 40，轻要素（道路 / 铁路）权重 1
NU, NV = int(_TD["occ_grid"][0]), int(_TD["occ_grid"][1])
occH = np.zeros((NV, NU), dtype=bool)
occL = np.zeros((NV, NU), dtype=bool)
def mark(arr, us, vs, r=0):
    iu = np.clip((np.asarray(us) * NU).astype(int), 0, NU - 1)
    iv = np.clip((np.asarray(vs) * NV).astype(int), 0, NV - 1)
    for du in range(-r, r + 1):
        for dv in range(-r, r + 1):
            arr[np.clip(iv + dv, 0, NV - 1), np.clip(iu + du, 0, NU - 1)] = True

def uv_of(xy):
    a = np.asarray(xy, dtype=float)
    return (a[:, 0] - X0) / (X1 - X0), (a[:, 1] - Y0) / (Y1 - Y0)

def mark_lines(arr, segs, step=0.0008, r=0):
    us, vs = [], []
    for s in segs:
        u, v = uv_of(s)
        for i in range(len(u) - 1):
            du, dv = u[i + 1] - u[i], v[i + 1] - v[i]
            n = max(1, int(math.hypot(du, dv) / step))
            us.extend(np.linspace(u[i], u[i + 1], n + 1)); vs.extend(np.linspace(v[i], v[i + 1], n + 1))
    if us: mark(arr, us, vs, r)

for segs in (sec, unn, pri, tru, rsegs):
    mark_lines(occL, segs, r=0)
mark_lines(occH, [[(p[0], p[1]) for p in route_xy]], step=0.0008, r=2)
gu, gv = np.meshgrid((np.arange(NU) + 0.5) / NU, (np.arange(NV) + 0.5) / NV)
gx = X0 + gu * (X1 - X0); gy = Y0 + gv * (Y1 - Y0)
gpts = np.column_stack([gx.ravel(), gy.ravel()])
for name, gm in parks.items():
    if not gm.intersects(CLIP): continue
    for p in poly_parts(gm.intersection(CLIP)):
        if p.area < 2000: continue
        ins = MplPath(np.asarray(p.exterior.coords)).contains_points(gpts)
        occH |= ins.reshape(NV, NU)
for dct in (peaks_v, pow_v, tour_v):
    for n, (x, y) in dct.items():
        if X0 < x < X1 and Y0 < y < Y1:
            mark(occH, [(x - X0) / (X1 - X0)], [(y - Y0) / (Y1 - Y0)], r=4)
for x, y in MARK_XY:
    mark(occH, [(x - X0) / (X1 - X0)], [(y - Y0) / (Y1 - Y0)], r=7)

def box_score(u0, v0, w, h, heavy_only=False):
    iu0, iu1 = int(max(0, u0) * NU), int(min(1, u0 + w) * NU)
    iv0, iv1 = int(max(0, v0) * NV), int(min(1, v0 + h) * NV)
    if iu1 <= iu0 or iv1 <= iv0: return 10 ** 9
    hsh = int(occH[iv0:iv1, iu0:iu1].sum())
    lsh = int(occL[iv0:iv1, iu0:iu1].sum())
    return _TD["occ_weight_heavy"] * hsh + _TD["occ_weight_light"] * lsh, hsh, lsh

if os.environ.get("V4_DBG"):
    for j in range(29, -1, -1):
        row = ""
        for i in range(60):
            bh = occH[int(j * NV / 30):int((j + 1) * NV / 30), int(i * NU / 60):int((i + 1) * NU / 60)]
            bl = occL[int(j * NV / 30):int((j + 1) * NV / 30), int(i * NU / 60):int((i + 1) * NU / 60)]
            row += "#" if bh.mean() > 0.25 else ("o" if bh.any() else ("+" if bl.any() else "."))
        print("%2d %s" % (j, row))

# --- 图例尺寸常量（三种模式共用同一模板尺寸） ---
leg_items = [(th["pt_label"], "theme"), (th.get("route_label", "主题线路"), "route"), ("景点", "tour"), ("寺庙", "temple"),
             ("山峰", "peak"), ("道路", "road"), ("铁路", "rail"), ("公园", "park")]
LEG_W = 0.140
row_h = 0.0255
LEG_H = 0.0585 + len(leg_items) * row_h
R_COMP = 0.040
COMP_HW = R_COMP * 1.42 * (H_in / W_in) + 0.013
COMP_HH = R_COMP * 1.36 + 0.024
SB_PAD = 0.010
SB_H = 0.064

TAKEN = []     # 已占用的三件套矩形 (u0,v0,u1,v1)，互斥
def free_of_taken(u0, v0, u1, v1, pad=0.006):
    for (a0, b0, a1, b1) in TAKEN:
        if u0 - pad < a1 and u1 + pad > a0 and v0 - pad < b1 and v1 + pad > b0: return False
    return True

def search(name, w, h, anchor_xy, pref_uv, step=0.004):
    """全幅扫描，硬约束 score==0：整饰不允许压到任何道路、铁路、公园、POI、站点、线路
    （打分前外扩 0.4% 安全边）。在全部零占用候选里，取离模板默认锚点 pref_uv 最近的一个。
    仅当全幅都不存在零占用位置时才退化为最小 score（打印 WARN 提示）。"""
    best = None
    for u in np.arange(0.014, 0.986, step):
        for v in np.arange(0.014, 0.986, step):
            bx0, by0 = u + anchor_xy[0], v + anchor_xy[1]
            if bx0 < 0.012 or by0 < 0.012 or bx0 + w > 0.988 or by0 + h > 0.988: continue
            if not free_of_taken(bx0, by0, bx0 + w, by0 + h): continue
            _sp = _TD["occ_safety_pad"]
            sc = box_score(bx0 - _sp, by0 - _sp, w + 2 * _sp, h + 2 * _sp)
            d = abs(u - pref_uv[0]) + abs(v - pref_uv[1])
            key = (sc[0], d)
            if best is None or key < best[0]: best = (key, u, v, sc)
    if best is None:
        raise SystemExit("no room for " + name)
    if best[0][0] > 0:
        print("  WARN [%s] 无零占用位置，min score %d (heavy=%d light=%d)" % (name, best[0][0], best[3][1], best[3][2]))
    print("  [%s] score %d (heavy=%d light=%d) at (%.3f,%.3f)" % (name, best[0][0], best[3][1], best[3][2], best[1], best[2]))
    return (best[0][0], best[1], best[2], best[3])

if not STRIP:
    # --- 图例（palB 模板：面板+双线框+标题分隔线+符号列）先占位 ---
    _sb = search("legend", LEG_W, LEG_H, (0.0, 0.0),
                 (0.988 - LEG_W, 0.988 - LEG_H))                      # 零占用；锚点偏好右上角
    LX, LEG_TOP, leg_sc = _sb[1], _sb[2] + LEG_H, _sb[3]
    LEG_BOT = LEG_TOP - LEG_H
    TAKEN.append((LX - 0.006, LEG_BOT - 0.012, LX + LEG_W + 0.012, LEG_TOP + 0.006))

    # --- 比例尺（第二占位）：在“能零占用的整数刻度”里取 bar 长最接近图宽 20% 的 ---
    def sb_geom(total):
        nseg = total if total <= 4 else 4
        barw = total / W_KM
        return nseg, barw, barw + 0.050
    _tot_order = [v for v, _ in sorted([(v, abs(v / W_KM - _TD["bar_target_frac"])) for v in _TD["bar_candidates_km"]], key=lambda t: t[1])]
    SB_TOTAL = SB_NSEG = SB_W = None
    SB_X = SB_Y = None
    _fall = None
    for _tot in _tot_order:
        _nseg, _barw, _wbox = sb_geom(_tot)
        _r = search("scalebar %dkm" % _tot, _wbox, SB_H, (-SB_PAD, -SB_PAD), (0.988 - _wbox, 0.014))
        if _r[0] == 0:
            SB_TOTAL, SB_NSEG, SB_W = _tot, _nseg, _wbox
            SB_X, SB_Y, sb_sc = _r[1], _r[2], _r[3]
            break
        if _fall is None or _r[0] < _fall[0][0]:
            _fall = (_r, _tot, _nseg, _wbox)
    if SB_TOTAL is None:
        (_r, SB_TOTAL, SB_NSEG, SB_W) = _fall
        SB_X, SB_Y, sb_sc = _r[1], _r[2], _r[3]
        print("  WARN 比例尺无零占用刻度，退化取", SB_TOTAL, "km score", _r[0])
    TAKEN.append((SB_X - SB_PAD, SB_Y - SB_PAD, SB_X - SB_PAD + SB_W, SB_Y - SB_PAD + SB_H))

    # --- 指北针（中心锚，最后占位：体量最小，最易塞进剩余空位） ---
    _cb = search("compass", 2 * COMP_HW, 2 * COMP_HH, (-COMP_HW, -COMP_HH),
                 (0.014 + COMP_HW, 0.988 - COMP_HH))                  # 零占用；锚点偏好左上角
    COMP_X, COMP_Y, comp_sc = _cb[1], _cb[2], _cb[3]
    TAKEN.append((COMP_X - COMP_HW, COMP_Y - COMP_HH, COMP_X + COMP_HW, COMP_Y + COMP_HH))
    print("occupancy H %.1f%% L %.1f%% | window %.2f x %.2f km | bar %d km" % (
        occH.mean() * 100, occL.mean() * 100, W_KM, H_KM, SB_TOTAL))
    CMP_AX = LEG_AX = ScbAx = ov
else:
    # 右侧空白栏：图框收窄(FW=0.70)，图例+比例尺放在图框外右侧空白（页面白底）→ 零遮挡；
    # 指北针仍放图内，用占用栅格零占用择空。ovs = 与 ov 同物理比例的整幅坐标层；legax = 图例独立坐标轴（保持原物理尺寸）
    ovs = fig.add_axes([0, 0, 1, 1], zorder=8, frameon=False)
    ovs.set_xlim(0, 1.0 / FW); ovs.set_ylim(0, 1.0 / FH)
    ovs.set_xticks([]); ovs.set_yticks([]); ovs.patch.set_visible(False)
    OX, OY = FX / FW, FY / FH
    SX, SY = 1.0 / FW, 1.0 / FH
    STR_X0 = OX + 1.0 + 0.040           # 右栏左界（ovs 单位）
    STR_W = SX - 0.020 - STR_X0         # 右栏宽
    # 图例+比例尺 作为一组，在右栏内竖直居中（参照四川行政区划图 v3 的右栏版式）
    LEG_TOP_OVS = OY + 0.5 + (LEG_H + 0.165) / 2.0
    LEG_BOT_OVS = LEG_TOP_OVS - LEG_H
    _WL = (LEG_W + 0.010) * 0.91        # 数据 1 单位 = 图内版 1 ov-x 单位
    _HL = (LEG_H + 0.016) * FH          # 数据 1 单位 = 图内版 1 ov-y 单位
    _panel_left = FX + FW + (0.988 - (FX + FW) - LEG_W * 0.91) / 2
    _XL = _panel_left - 0.002 * 0.91
    _YL = FY + (LEG_BOT_OVS - 0.008) * FH
    legax = fig.add_axes([_XL, _YL, _WL, _HL], zorder=9, frameon=False)
    legax.set_xlim(1.0 - 0.002, 1.0 + LEG_W + 0.008)
    legax.set_ylim(-0.008, LEG_H + 0.008)
    legax.set_xticks([]); legax.set_yticks([]); legax.patch.set_visible(False)
    LX, LEG_BOT, LEG_TOP = 1.0, 0.0, LEG_H
    # 比例尺：右栏宽内能装下、且 bar 长最接近图宽 20% 的整数刻度；放在图例下方 0.15 ov
    _cands = sorted([(v, abs(v / W_KM - _TD["bar_target_frac"])) for v in _TD["bar_candidates_km"]], key=lambda t: t[1])
    SB_TOTAL = None
    for _v, _ in _cands:
        _wbox = _v / W_KM + 0.050
        if _wbox <= STR_W - 0.016:
            SB_TOTAL, SB_W = _v, _wbox
            break
    if SB_TOTAL is None:
        SB_TOTAL, SB_W = 1, 1.0 / W_KM + 0.050
    SB_NSEG = SB_TOTAL if SB_TOTAL <= 4 else 4
    SB_BOX_L = STR_X0 + (STR_W - SB_W) / 2
    SB_X = SB_BOX_L + SB_PAD
    SB_Y = LEG_BOT_OVS - 0.155
    # 指北针：图内零占用（锚点偏好左上角）
    _cb = search("compass 图内", 2 * COMP_HW, 2 * COMP_HH, (-COMP_HW, -COMP_HH),
                 (0.014 + COMP_HW, 0.988 - COMP_HH))
    COMP_X, COMP_Y, comp_sc = _cb[1], _cb[2], _cb[3]
    CMP_AX = ov
    ScbAx = ovs
    LEG_AX = legax
    print("STRIP-RIGHT | window %.2f x %.2f km | bar %d km | col %.3f ov | legend fig[%.3f,%.3f,%.3f,%.3f]" % (
        W_KM, H_KM, SB_TOTAL, STR_W, _XL, _YL, _WL, _HL))

# ---------- 指北针（palB 四角星） ----------
def compass(cx, cy, r):
    for k in range(8):
        a = math.pi / 2 - k * math.pi / 4
        rr = r if k % 2 == 0 else r * 0.40
        a2, a3 = a - math.pi / 8, a + math.pi / 8
        def cv(rad, ang):
            return (cx + rad * math.cos(ang) * (H_in / W_in), cy + rad * math.sin(ang))
        CMP_AX.add_patch(MplPolygon([cv(rr, a), cv(rr * 0.18, a2), (cx, cy)], closed=True, facecolor="#1c1c1c",
                                edgecolor="#1c1c1c", linewidth=0.4, zorder=9))
        CMP_AX.add_patch(MplPolygon([cv(rr, a), (cx, cy), cv(rr * 0.18, a3)], closed=True, facecolor="#5a5a5a",
                                edgecolor="#1c1c1c", linewidth=0.4, zorder=9))
    fs = 9.6
    kx = (H_in / W_in)
    for txt, dx, dy in (("N", 0, r * 1.36), ("S", 0, -r * 1.36), ("W", -r * 1.42 * kx, 0), ("E", r * 1.42 * kx, 0)):
        CMP_AX.text(cx + dx, cy + dy, txt, ha="center", va="center", fontsize=fs, color="#111111",
                zorder=9, family="Times New Roman")
compass(COMP_X, COMP_Y, R_COMP)

# ---------- 图例 ----------
LEG_AX.add_patch(Rectangle((LX + 0.0045, LEG_BOT - 0.0045), LEG_W, LEG_H, facecolor="#000000", alpha=0.16,
                       edgecolor="none", zorder=6.0))
LEG_AX.add_patch(Rectangle((LX, LEG_BOT), LEG_W, LEG_H, facecolor=PANEL, edgecolor="#1b1b1b", linewidth=1.15, zorder=6.2))
LEG_AX.add_patch(Rectangle((LX + 0.0042, LEG_BOT + 0.0042), LEG_W - 0.0084, LEG_H - 0.0084, facecolor="none",
                       edgecolor="#1b1b1b", linewidth=0.45, alpha=0.75, zorder=6.3))
_tp, _title_h = 0.0080, 0.0400
LEG_AX.text(LX + LEG_W / 2, LEG_TOP - _tp - _title_h * 0.5, "图\u3000例", fontsize=12.0, ha="center", va="center",
        zorder=7, family="SimHei", color="#111111")
_div_y = LEG_TOP - _tp - _title_h
LEG_AX.plot([LX + 0.013, LX + LEG_W - 0.013], [_div_y, _div_y], color="#1b1b1b", linewidth=0.6, alpha=0.85, zorder=6.6)
_gap_ = 0.0030
y_first = _div_y - _gap_ - row_h * 0.5
sy_x = LX + 0.0410
tx_x = LX + 0.0765
for i, (label, kind) in enumerate(leg_items):
    yy = y_first - i * row_h
    if kind == "peak":
        LEG_AX.scatter([sy_x], [yy], marker="^", s=46, c="#111111", edgecolors="#111111", linewidths=0.4, zorder=7)
    elif kind == "temple":
        LEG_AX.scatter([sy_x], [yy], marker="o", s=40, c=TEMPLE_C, edgecolors="#8f4a10", linewidths=0.65, zorder=7)
    elif kind == "tour":
        LEG_AX.scatter([sy_x], [yy], marker="o", s=40, c=TOUR_C, edgecolors="#5c1620", linewidths=0.65, zorder=7)
    elif kind == "theme":
        LEG_AX.scatter([sy_x], [yy], marker="o", s=64, c=th["stop"], edgecolors="white", linewidths=1.1, zorder=7.1)
    elif kind == "route":
        LEG_AX.plot([sy_x - 0.020, sy_x + 0.020], [yy, yy], color=ROUTE_C, linewidth=2.3, solid_capstyle="round", zorder=7)
    elif kind == "road":
        LEG_AX.plot([sy_x - 0.020, sy_x + 0.020], [yy, yy], color=C_MAIN, linewidth=1.9, solid_capstyle="round", zorder=7)
    elif kind == "rail":
        x0_, x1_ = sy_x - 0.020, sy_x + 0.020
        LEG_AX.plot([x0_, x1_], [yy, yy], color=RAIL_C, linewidth=1.25, solid_capstyle="butt", zorder=7)
        for tx in np.linspace(x0_ + 0.004, x1_ - 0.004, 5):
            LEG_AX.plot([tx, tx], [yy - 0.0072, yy + 0.0072], color=RAIL_C, linewidth=1.0, solid_capstyle="butt", zorder=7.1)
    elif kind == "park":
        LEG_AX.add_patch(Rectangle((sy_x - 0.021, yy - 0.0105), 0.042, 0.021, facecolor=PARK_F, edgecolor=PARK_E,
                               linewidth=0.75, zorder=7))
    LEG_AX.text(tx_x, yy, label, fontsize=10.2, ha="left", va="center", zorder=7, family="FangSong", color="#1b1b1b")

# ---------- 比例尺 ----------
def scale_bar(x0f, y0f, total_km, nseg):
    seg_f = total_km / nseg / W_KM
    bh = 0.022
    # 白衬垫：与搜索框 SB_W×SB_H 完全一致（避免压到框外要素）
    ScbAx.add_patch(Rectangle((x0f - SB_PAD, y0f - SB_PAD), SB_W, SB_H,
                           facecolor=SB_BG, edgecolor="none", alpha=1.0, zorder=7.5))
    for i in range(nseg):
        ScbAx.add_patch(Rectangle((x0f + i * seg_f, y0f), seg_f, bh, facecolor="black" if i % 2 == 0 else "white",
                               edgecolor="black", linewidth=0.9, zorder=8))
    for i in range(nseg + 1):
        ScbAx.text(x0f + i * seg_f, y0f + bh + 0.007, str(int(round(i * total_km / nseg))), ha="center", va="bottom",
                fontsize=10.0, color="black", zorder=8, family="SimSun")
    ScbAx.text(x0f + nseg * seg_f + 0.009, y0f + bh + 0.007, "千米", ha="left", va="bottom", fontsize=10.0,
            color="black", zorder=8, family="SimHei")   # SimSun 小字号缺字（实测"千米"不显），单位用 SimHei
scale_bar(SB_X, SB_Y, SB_TOTAL, SB_NSEG)

# ================= 注记：自动避让 =================
fig.canvas.draw()
rend = fig.canvas.get_renderer()
axb = ax.get_window_extent(rend)

def ov_box(x0, y0, x1, y1):
    p0 = ov.transData.transform((x0, y0)); p1 = ov.transData.transform((x1, y1))
    return Bbox.from_extents(min(p0[0], p1[0]), min(p0[1], p1[1]), max(p0[0], p1[0]), max(p0[1], p1[1]))

OBST = [
    ov_box(LX - 0.004, LEG_BOT - 0.012, LX + LEG_W + 0.010, LEG_TOP + 0.004),
    ov_box(COMP_X - COMP_HW - 0.002, COMP_Y - COMP_HH - 0.002, COMP_X + COMP_HW + 0.002, COMP_Y + COMP_HH + 0.002),
    ov_box(SB_X - SB_PAD - 0.002, SB_Y - SB_PAD - 0.002, SB_X - SB_PAD + SB_W + 0.002, SB_Y - SB_PAD + SB_H + 0.002),
]
SYM_ALL = []
for _d in (peaks_v, pow_v, tour_v):
    for _n, (_x, _y) in _d.items():
        if X0 < _x < X1 and Y0 < _y < Y1:
            _pp = ax.transData.transform((_x, _y))
            SYM_ALL.append(Bbox.from_extents(_pp[0] - 11 * DSC, _pp[1] - 11 * DSC, _pp[0] + 11 * DSC, _pp[1] + 11 * DSC))
_stop_r = math.sqrt(STOP_S) / 2.0 * PT + 1.0
for _x, _y in MARK_XY:
    _pp = ax.transData.transform((_x, _y))
    SYM_ALL.append(Bbox.from_extents(_pp[0] - _stop_r, _pp[1] - _stop_r, _pp[0] + _stop_r, _pp[1] + _stop_r))
# 线路折线也作为障碍（注记不压线）
_rp = ax.transData.transform(np.column_stack([rxy[:, 0], rxy[:, 1]]))
for _i in range(len(_rp) - 1):
    _x0, _y0 = _rp[_i]; _x1, _y1 = _rp[_i + 1]
    _n = max(1, int(math.hypot(_x1 - _x0, _y1 - _y0) / (8 * DSC)))
    for _t in np.linspace(0, 1, _n + 1):
        _px = _x0 + _t * (_x1 - _x0); _py = _y0 + _t * (_y1 - _y0)
        SYM_ALL.append(Bbox.from_extents(_px - 4 * DSC, _py - 4 * DSC, _px + 4 * DSC, _py + 4 * DSC))

placed = []
LIM = 3 * DSC
HALO = [pe.withStroke(linewidth=2.4, foreground="white", alpha=0.88)]
HALO_STOP = [pe.withStroke(linewidth=3.0, foreground="white", alpha=0.92)]

def radial_cands(x, y, gap_pt, pref_deg=0.0, start_scale=1.0):
    """绕点位一圈的候选：gap_pt=文字边缘到点位的空隙（pt），按半径逐圈放大。"""
    out = []
    order = [0, 22.5, -22.5, 45, -45, 67.5, -67.5, 90, -90, 112.5, -112.5, 135, -135, 157.5, -157.5, 180]
    for sc in (1.0, 1.5, 2.2, 3.0, 4.0, 5.2, 6.6, 8.2, 10.0):
        rr = gap_pt * sc * M_PER_PT
        for o in order:
            ang = math.radians(pref_deg + o)
            cs, sn = math.cos(ang), math.sin(ang)
            dx, dy = rr * cs, rr * sn
            ha = "left" if cs > 0.38 else ("right" if cs < -0.38 else "center")
            va = "bottom" if sn > 0.38 else ("top" if sn < -0.38 else "center")
            out.append((dx, dy, ha, va))
    return out

def try_place(x, y, s, fs, fam, cands, color="#1f1f1f", halo=HALO, zorder=7.0, commit=True, pad_pt=1.6):
    """返回 (候选序号, text, bbox)；bbox 已含白描边外扩，避免描边压到别的注记。"""
    for k, (dx, dy, ha, va) in enumerate(cands):
        t = ax.text(x + dx, y + dy, s, fontsize=fs, family=fam, ha=ha, va=va, color=color,
                    zorder=zorder, clip_on=False, path_effects=halo)
        bb = t.get_window_extent(rend).expanded(1.03, 1.18)
        _p = pad_pt * PT
        bb = Bbox.from_extents(bb.x0 - _p, bb.y0 - _p, bb.x1 + _p, bb.y1 + _p)
        ok = (bb.x0 >= axb.x0 + LIM and bb.x1 <= axb.x1 - LIM and bb.y0 >= axb.y0 + LIM and bb.y1 <= axb.y1 - LIM)
        if ok:
            for ob in OBST + SYM_ALL + placed:
                if bb.overlaps(ob):
                    ok = False; break
        if ok:
            if commit: placed.append(bb)
            return k, t, bb
        t.remove()
    return None

def two_line(name):
    """带括注的长名拆两行：主体一行 + 括注一行（缩短宽度，便于紧贴点位）。"""
    if "(" in name and len(name) > 8:
        a, b = name.split("(", 1)
        return a + "\n(" + b
    return name

# 1) 主题站点（优先；拥挤簇内改两行排版并朝“远离簇心”方向放；被挤远时加引线避免错配）
inv = ax.transData.inverted()
for i, (st, (x, y)) in enumerate(zip(plan["stops"], MARK_XY)):
    nm = DISPLAY.get(st["name"], st["name"])
    _tx, _ty = stops_xy[i]
    nb = [(ox, oy) for j, (ox, oy) in enumerate(stops_xy) if j != i and math.hypot(ox - _tx, oy - _ty) < _TD["crowd_radius_m"]]
    crowded = len(nb) >= 2
    if nb:
        ncx = sum(p[0] for p in nb) / len(nb); ncy = sum(p[1] for p in nb) / len(nb)
        pref = math.degrees(math.atan2(y - ncy, x - ncx))
    else:
        pref = 0.0
    cands = radial_cands(x, y, 12.0, pref_deg=pref)
    nm2 = two_line(nm) if crowded else nm
    r1 = try_place(x, y, nm2, 9.0, "SimHei", cands, color="#141414", halo=HALO_STOP, zorder=7.6, commit=False)
    if r1 is None and nm2 != nm:
        r1 = try_place(x, y, nm, 9.0, "SimHei", cands, color="#141414", halo=HALO_STOP, zorder=7.6, commit=False)
    if r1 is None:
        r1 = try_place(x, y, nm, 9.0, "SimHei", radial_cands(x, y, 12.0)[16:], color="#141414", halo=HALO_STOP,
                       zorder=7.6, commit=False)
    if r1 is None:
        print("WARN stop label fallback:", nm)
        continue
    placed.append(r1[2])
    bb = r1[2]
    dp = ax.transData.transform((x, y))
    nx = min(max(dp[0], bb.x0), bb.x1); ny = min(max(dp[1], bb.y0), bb.y1)
    dist = math.hypot(nx - dp[0], ny - dp[1])
    if dist > _TD["leader_pt"] * PT:                       # 注记离圆点超过 14pt → 画引线
        ux, uy = (nx - dp[0]) / dist, (ny - dp[1]) / dist
        sx, sy = inv.transform((dp[0] + ux * (_stop_r + 0.6), dp[1] + uy * (_stop_r + 0.6)))
        tx, ty = inv.transform((nx, ny))
        ax.plot([sx, tx], [sy, ty], color="#2b2b2b", linewidth=0.75, zorder=6.6,
                solid_capstyle="round", clip_on=False)

# 2) 景点 / 寺庙 / 山峰 / 公园
for n, (x, y) in tour_v.items():
    if X0 < x < X1 and Y0 < y < Y1:
        try_place(x, y, n, 8.0, "FangSong", radial_cands(x, y, 9.5))
for n, (x, y) in pow_v.items():
    if X0 < x < X1 and Y0 < y < Y1:
        try_place(x, y, n, 7.8, "FangSong", radial_cands(x, y, 9.0))
for n, (x, y) in peaks_v.items():
    if X0 < x < X1 and Y0 < y < Y1:
        try_place(x, y, n, 7.8, "FangSong", radial_cands(x, y, 9.0, pref_deg=180))
all_names = list(tour) + list(pow_)
for n, gm in parks.items():
    if gm.area < 18000: continue
    if any(p in n or n in p for p in all_names): continue
    pt = gm.representative_point()
    if near_stop(pt.x, pt.y, r=_TD["near_stop_label_m"]): continue
    if not (X0 < pt.x < X1 and Y0 < pt.y < Y1): continue
    for (dx, dy, ha, va) in [(0, 0, "center", "center")] + radial_cands(pt.x, pt.y, 10.0):
        t = ax.text(pt.x + dx, pt.y + dy, n, fontsize=7.8, family="FangSong", ha=ha, va=va, color="#1f1f1f",
                    zorder=7, clip_on=False, path_effects=HALO)
        _b = t.get_window_extent(rend).expanded(1.03, 1.18)
        _p = 1.5 * PT
        bb = Bbox.from_extents(_b.x0 - _p, _b.y0 - _p, _b.x1 + _p, _b.y1 + _p)
        if (bb.x0 >= axb.x0 + LIM and bb.x1 <= axb.x1 - LIM and bb.y0 >= axb.y0 + LIM and bb.y1 <= axb.y1 - LIM
                and not any(bb.overlaps(ob) for ob in OBST + SYM_ALL + placed)):
            placed.append(bb); break
        t.remove()

# 3) 道路名称：沿路采样找空位
MAIN_LABELS = ["人民西路", "人民中路", "人民东路", "北京路", "学府路", "滇缅大道", "西昌路", "一二一大街",
               "环城北路", "环城东路", "环城南路", "环城西路", "东风东路", "白塔路", "金碧路", "青年路",
               "滇池路", "广福路", "彩云北路", "二环东路", "二环南路", "二环北路", "二环西路",
               "东三环路", "北三环路", "昆洛路", "龙泉路", "穿金路", "白龙路", "普吉路", "春雨路",
               "碧鸡路", "环湖东路", "春城路", "西园路", "近华浦路", "大观路", "建设路", "安康路",
               "官南大道", "前兴路", "日新路", "新迎路", "东郊路", "黑林铺", "马街"]
name2ls = {}
for hw in ("trunk", "primary", "secondary"):
    for n, ls in ROADS[hw].items():
        if n in MAIN_LABELS:
            name2ls.setdefault(n, (hw, []))
            name2ls[n][1].extend(ls)
RHALO = [pe.withStroke(linewidth=2.0, foreground="white", alpha=0.86)]
n_rl = 0
for n in MAIN_LABELS:
    if n not in name2ls: continue
    hw, ls = name2ls[n]
    done = False
    for ln in sorted(ls, key=lambda l: -l.length)[:4]:
        gi = ln.intersection(CLIP)
        if gi.is_empty or gi.geom_type != "LineString" or gi.length < 700 * max(S, 0.35): continue
        ln = gi
        for tpos in (0.5, 0.38, 0.62, 0.26, 0.74, 0.14, 0.86):
            pt = ln.interpolate(tpos, normalized=True)
            pa = ln.interpolate(max(0, tpos - 0.03), normalized=True)
            pb = ln.interpolate(min(1, tpos + 0.03), normalized=True)
            ang = math.degrees(math.atan2(pb.y - pa.y, pb.x - pa.x))
            if ang > 90: ang -= 180
            if ang < -90: ang += 180
            tt = ax.text(pt.x, pt.y, n, fontsize=7.2, color="#154C66", ha="center", va="center", rotation=ang,
                         rotation_mode="anchor", zorder=7.3, family="FangSong", clip_on=False, path_effects=RHALO)
            bb = tt.get_window_extent(rend).expanded(1.06, 1.25)
            _p = 1.2 * PT
            bb = Bbox.from_extents(bb.x0 - _p, bb.y0 - _p, bb.x1 + _p, bb.y1 + _p)
            if (any(bb.overlaps(ob) for ob in OBST + placed + SYM_ALL) or bb.x0 < axb.x0 + LIM or bb.x1 > axb.x1 - LIM
                    or bb.y0 < axb.y0 + LIM or bb.y1 > axb.y1 - LIM):
                tt.remove(); continue
            placed.append(bb); n_rl += 1; done = True; break
        if done: break
print("labels", len(placed), "road labels", n_rl)

os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
fig.savefig(args.out, dpi=dpi, facecolor=PAGE)
plt.close(fig)
print("saved", args.out, "| route_km", round(plan["km"], 2))