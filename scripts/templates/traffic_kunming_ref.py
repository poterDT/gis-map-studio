# -*- coding: utf-8 -*-
"""昆明旅游景区交通分布图 v3 — 依据 YNKM.jpg 重绘的清爽版
A4 横版，300dpi；浅绿底 + 蓝色水系 + 分级路网 + 精选景点 + 精细图例
"""
import os, sys, pickle, math
# --- 环境引导：探测 QGIS（不写死 D:\QGIS），注入 PATH / PYTHONPATH / QT_* ---
import sys as _sys
_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (_HERE, os.path.dirname(_HERE)):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
import qgis_env as _qenv
QENV = _qenv.apply()
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Rectangle, Polygon as MplPolygon
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from shapely.geometry import box, Polygon, MultiPolygon, LineString, MultiLineString, Point
from shapely.ops import unary_union
import numpy as np
from osgeo import osr

BASE = os.path.expanduser("~/gis_work")
OUT = r"D:\arcmapzuoye\制图成果\昆明旅游景区交通分布图_清爽版.png"
OUTPDF = r"D:\arcmapzuoye\制图成果\昆明旅游景区交通分布图_清爽版.pdf"
PREVIEW = ("--preview" in sys.argv)
DPI = 110 if PREVIEW else 300

# ---------- 坐标系 ----------
_s = osr.SpatialReference(); _s.ImportFromEPSG(4326); _s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
_t = osr.SpatialReference(); _t.ImportFromEPSG(32648); _t.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
CT = osr.CoordinateTransformation(_s, _t)
def llxy(lon, lat):
    x, y, _ = CT.TransformPoint(lon, lat); return x, y

XC, YC = llxy(102.755, 25.048)
W_KM = 41.415
H_KM = W_KM / 1.5985255
X0, X1 = XC - W_KM*500, XC + W_KM*500
Y0, Y1 = YC - H_KM*500, YC + H_KM*500
CLIPB = box(X0 - 2000, Y0 - 2000, X1 + 2000, Y1 + 2000)

WP = pickle.load(open(BASE + r"\km_water_parks.pkl", "rb"))
L = pickle.load(open(BASE + r"\km_layers.pkl", "rb"))
R = pickle.load(open(BASE + r"\km_roads_rails_v2.pkl", "rb"))

# ---------- 版式与配色 ----------
FIG_W, FIG_H = 11.69, 8.27
FW = 10.55 / FIG_W
FH = 6.60 / FIG_H
FX = (1 - FW) / 2.0
FY0 = 0.058
PAGE = "#FFFFFF"
LAND = "#EDF6DE"
WATER = "#B0DDEA"
WEDGE = "#7FAEBE"
PARK = "#CBE6A2"
PEDGE = "#9FBF7E"
TRUNK = "#C96850"
TRUNK_D = "#8C412D"
PRIMARY = "#D9A45A"
PRIMARY_D = "#87591F"
SECOND = "#C4CCB8"
SECOND_D = "#5F6D59"
RAIL = "#4B4842"
INK = "#263129"
PLUM = "#352333"
SUB = "#64735F"
PANEL = "#FBF8EE"
POI_RED = "#B94A37"
POI_GREEN = "#4F8A4B"
POI_AMBER = "#C68129"
POI_PEAK = "#3E4A37"
FONT_T = "STZhongsong"
FONT_CN = "STZhongsong"
FONT_CN2 = "FangSong"
FONT_KAI = "STKaiti"
FONT_NUM = "Georgia"

fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=DPI, facecolor=PAGE)
ax = fig.add_axes([FX, FY0, FW, FH])
ax.set_xlim(X0, X1); ax.set_ylim(Y0, Y1)
ax.set_aspect("equal", adjustable="box")
ax.set_facecolor(LAND)
ax.set_xticks([]); ax.set_yticks([])

def poly_paths(geom):
    if geom.is_empty: return []
    if geom.geom_type == "Polygon": return [geom]
    if geom.geom_type == "MultiPolygon": return list(geom.geoms)
    if geom.geom_type == "GeometryCollection":
        out = []
        for g in geom.geoms:
            if g.geom_type in ("Polygon", "MultiPolygon"):
                out += poly_paths(g)
        return out
    return []

def poly_to_path(p):
    verts, codes = [], []
    for ring in [p.exterior] + list(p.interiors):
        c = np.asarray(ring.coords)
        if len(c) < 3: continue
        verts.extend(c.tolist())
        codes.extend([Path.MOVETO] + [Path.LINETO]*(len(c)-2) + [Path.CLOSEPOLY])
    if not verts: return None
    return Path(verts, codes)

def add_polys(geom, fc, ec, lw, z, alpha=1.0):
    for p in poly_paths(geom):
        if not p.intersects(CLIPB): continue
        pc = p.intersection(CLIPB)
        for pp in poly_paths(pc):
            if pp.area < 1: continue
            path = poly_to_path(pp)
            if path is not None:
                ax.add_patch(PathPatch(path, facecolor=fc, edgecolor=ec, linewidth=lw,
                                       zorder=z, alpha=alpha, joinstyle="round"))

# ---------- 绿地 ----------
PARK_KEEP_EXTRA = {"大观公园", "大观公园南园", "金殿公园", "海埂公园", "官渡五甲塘城市公园", "宝丰湿地公园", "西山龙门景区"}
for n, g in WP["parks"].items():
    if g.area / 1e6 >= 0.055 or n in PARK_KEEP_EXTRA:
        add_polys(g, PARK, PEDGE, 0.45, 2)

# ---------- 水面 ----------
for n, g in WP["waters"].items():
    if g.area / 1e6 >= 0.045 or n in ("滇池", "翠湖", "松花坝水库", "金殿水库"):
        add_polys(g, WATER, WEDGE, 0.68, 3)

# ---------- 道路 ----------
def collect(road_dict, filt=None):
    segs = []
    for name, ls in road_dict.items():
        if filt and not filt(name): continue
        for l in ls:
            gi = l.intersection(CLIPB)
            if gi.is_empty: continue
            if gi.geom_type == "LineString": segs.append(list(gi.coords))
            elif gi.geom_type == "MultiLineString": segs += [list(x.coords) for x in gi.geoms]
    return segs

sec = collect(R["roads"]["secondary"])
pri = collect(R["roads"]["primary"])
tru = collect(R["roads"]["trunk"])
ax.add_collection(LineCollection(sec, colors=SECOND, linewidths=0.40, zorder=4, alpha=0.88, capstyle="round"))
ax.add_collection(LineCollection(pri, colors="#FBF7EC", linewidths=2.10, zorder=5.0, capstyle="round", joinstyle="round"))
ax.add_collection(LineCollection(pri, colors=PRIMARY, linewidths=1.20, zorder=5.2, capstyle="round", joinstyle="round"))
ax.add_collection(LineCollection(tru, colors="#FBF7EC", linewidths=2.95, zorder=6.0, capstyle="round", joinstyle="round"))
ax.add_collection(LineCollection(tru, colors=TRUNK, linewidths=1.72, zorder=6.2, capstyle="round", joinstyle="round"))

# ---------- 铁路 ----------
rsegs = []
for name, ls in R["rails"].items():
    if name == "__unnamed__": continue
    for l in ls:
        gi = l.intersection(CLIPB)
        if gi.is_empty: continue
        if gi.geom_type == "LineString": rsegs.append(list(gi.coords))
        elif gi.geom_type == "MultiLineString": rsegs += [list(x.coords) for x in gi.geoms]
ax.add_collection(LineCollection(rsegs, colors=RAIL, linewidths=1.02, zorder=7.0, capstyle="round"))
ax.add_collection(LineCollection(rsegs, colors="#FBF7EC", linewidths=0.44, linestyles=(0, (3.0, 2.2)), zorder=7.1))

# ---------- 水系注记 ----------
def water_label(lon, lat, txt, fs, rot=0, alpha=0.95):
    x, y = llxy(lon, lat)
    t = ax.text(x, y, txt, ha="center", va="center", rotation=rot, fontsize=fs,
                family=FONT_KAI, color="#3F7992", alpha=alpha, zorder=8.2)
    t.set_path_effects([pe.withStroke(linewidth=3.0, foreground="#D7EBF0")])

water_label(102.659, 24.9480, "滇 池", 20.5, rot=-72)
water_label(102.664, 25.0040, "草 海", 8.8, rot=-65)
water_label(102.797, 25.1520, "松花坝水库", 7.6, rot=0)

# ---------- 道路注记 ----------
def road_label(patterns, anchor_ll, txt, level="primary", fs=7.7):
    ax0, ay0 = llxy(*anchor_ll)
    cand = []
    for key in ("trunk", "primary", "secondary"):
        for name, ls in R["roads"][key].items():
            if any(p in name for p in patterns):
                for l in ls:
                    if not l.is_empty and l.length > 80: cand.append(l)
    if not cand: print("MISSING ROAD", patterns); return
    best = min(cand, key=lambda l: l.distance(Point(ax0, ay0)))
    d = best.project(Point(ax0, ay0))
    p = best.interpolate(d)
    p1 = best.interpolate(max(0, d - 260)); p2 = best.interpolate(min(best.length, d + 260))
    ang = math.degrees(math.atan2(p2.y - p1.y, p2.x - p1.x))
    if ang > 90: ang -= 180
    if ang < -90: ang += 180
    col = {"trunk": TRUNK_D, "primary": PRIMARY_D, "secondary": SECOND_D}[level]
    t = ax.text(p.x, p.y, txt, ha="center", va="center", rotation=ang, rotation_mode="anchor",
                fontsize=fs, family=FONT_CN, color=col, zorder=8.8, alpha=0.98)
    t.set_path_effects([pe.withStroke(linewidth=2.3, foreground="#F5F8EE")])

road_label(["二环快速"], (102.704, 25.084), "二环快速路", "trunk", 7.7)
road_label(["北京路"], (102.718, 25.072), "北京路", "primary", 7.6)
road_label(["人民"], (102.692, 25.039), "人民路", "primary", 7.6)
road_label(["东风东"], (102.742, 25.038), "东风东路", "primary", 7.4)
road_label(["滇池路"], (102.693, 25.019), "滇池路", "primary", 7.6)
road_label(["广福路"], (102.733, 24.990), "广福路", "primary", 7.5)
road_label(["彩云北"], (102.750, 25.012), "彩云北路", "primary", 7.4)
road_label(["环湖东"], (102.700, 24.955), "环湖东路", "primary", 7.4)
road_label(["西三环"], (102.642, 25.078), "西三环", "trunk", 7.4)
road_label(["龙泉路"], (102.713, 25.098), "龙泉路", "primary", 7.4)
road_label(["东三环"], (102.778, 25.052), "东三环", "trunk", 7.4)

# ---------- 景点 / 公园 / 寺庙 / 山峰 ----------
def marker(x, y, cat):
    if cat == "scenic":
        ax.scatter([x], [y], s=54, marker="o", facecolor=POI_RED, edgecolor="#FFF9EE", linewidths=0.9, zorder=10.5)
        ax.scatter([x], [y], s=8, marker="o", facecolor="#FFF4E4", edgecolor="none", zorder=10.6)
    elif cat == "park":
        ax.scatter([x], [y], s=48, marker="s", facecolor=POI_GREEN, edgecolor="#FFF9EE", linewidths=0.9, zorder=10.5)
        ax.scatter([x], [y], s=6, marker="s", facecolor="#E8F5DC", edgecolor="none", zorder=10.6)
    elif cat == "temple":
        ax.scatter([x], [y], s=50, marker="D", facecolor=POI_AMBER, edgecolor="#FFF9EE", linewidths=0.9, zorder=10.5)
        ax.scatter([x], [y], s=5, marker="D", facecolor="#FFF4DC", edgecolor="none", zorder=10.6)
    elif cat == "peak":
        ax.scatter([x], [y], s=43, marker="^", facecolor=POI_PEAK, edgecolor="#F7F4E8", linewidths=0.55, zorder=10.5)

def poi(lon, lat, txt, cat="scenic", dx=7, dy=0, ha="left", fs=8.8, weight="normal"):
    x, y = llxy(lon, lat)
    marker(x, y, cat)
    col = {"scenic": "#8F3324", "park": "#376B38", "temple": "#8B5819", "peak": "#3C4637"}[cat]
    t = ax.annotate(txt, xy=(x, y), xytext=(dx, dy), textcoords="offset points",
                    ha=ha, va="center", fontsize=fs, family=FONT_CN, color=col, zorder=11, weight=weight)
    t.set_path_effects([pe.withStroke(linewidth=2.6, foreground="#F6FAF0")])

# 景区
poi(102.6350, 24.9545, "西山龙门", "scenic", dx=-8, dy=-7, ha="right")
poi(102.6495, 24.9762, "海埂大坝", "scenic", dx=7, dy=8, ha="left")
poi(102.6592, 24.9690, "云南民族村", "scenic", dx=8, dy=-10, ha="left")
poi(102.6720, 25.0250, "大观楼", "scenic", dx=7, dy=7, ha="left")
poi(102.7629, 25.0777, "世博园", "scenic", dx=-7, dy=-8, ha="right")
poi(102.7701, 25.0914, "金殿", "scenic", dx=7, dy=1, ha="left")
poi(102.7794, 25.1001, "云南野生动物园", "scenic", dx=7, dy=6, ha="left", fs=8.4)
poi(102.7542, 24.9585, "官渡古镇", "scenic", dx=7, dy=-9, ha="left")
poi(102.6373, 25.1461, "西游洞", "scenic", dx=7, dy=5, ha="left")
# 公园
poi(102.7022, 25.0516, "翠湖公园", "park", dx=-7, dy=4, ha="right")
poi(102.7477, 25.1429, "黑龙潭公园", "park", dx=7, dy=1, ha="left", fs=8.5)
poi(102.7405, 25.1432, "昆明植物园", "park", dx=-7, dy=1, ha="right", fs=8.5)
# 寺庙
poi(102.7105, 25.0546, "圆通寺", "temple", dx=7, dy=7, ha="left", fs=8.4)
poi(102.6228, 25.0685, "筇竹寺", "temple", dx=-7, dy=0, ha="right", fs=8.4)
poi(102.7456, 25.0480, "昙华寺", "temple", dx=7, dy=-8, ha="left", fs=8.4)
# 山峰
poi(102.7003, 25.1148, "长虫山", "peak", dx=6, dy=6, ha="left", fs=8.0)
poi(102.8417, 25.0843, "一撮云", "peak", dx=6, dy=4, ha="left", fs=8.0)
poi(102.8012, 25.1340, "三尖山", "peak", dx=6, dy=3, ha="left", fs=7.8)

# ---------- 标题 ----------
fig.text(0.5, 0.939, "昆明旅游景区交通分布图", ha="center", va="center",
         fontsize=26.5, family=FONT_T, color=PLUM)
fig.text(0.5, 0.899, "风 景 名 胜   ·   公 园 湿 地   ·   交 通 网 络", ha="center", va="center",
         fontsize=9.8, family=FONT_CN, color=SUB)

# ---------- 图框 ----------
for sp in ax.spines.values():
    sp.set_edgecolor("#2D392F"); sp.set_linewidth(1.35); sp.set_zorder(30)
# 右下柔和外影
fig.patches.append(Rectangle((FX + 0.0035, FY0 - 0.0045), FW, FH, transform=fig.transFigure,
                             facecolor="#7E8B78", edgecolor="none", alpha=0.22, zorder=-5))

# ---------- 指北针 ----------
def compass(cx, cy, R=0.031):
    # 以轴比例为基准，y 方向为 R；x 方向乘 (FH*FIG_H)/(FW*FIG_W)
    kx = (FH * FIG_H) / (FW * FIG_W)
    def P(ux, uy): return (cx + ux * kx, cy + uy)
    # 斜向小星
    for i, ang in enumerate((45, 135, 225, 315)):
        a = math.radians(ang)
        tip = (R*0.58*math.cos(a), R*0.58*math.sin(a))
        side = math.radians(ang + 45)
        l = (R*0.14*math.cos(side), R*0.14*math.sin(side))
        r = (R*0.14*math.cos(math.radians(ang-45)), R*0.14*math.sin(math.radians(ang-45)))
        ax.add_patch(MplPolygon([P(0,0), P(*l), P(*tip), P(*r)], closed=True,
                                transform=ax.transAxes, facecolor="#758574", edgecolor="#3D4B3F",
                                linewidth=0.35, zorder=20.0, clip_on=False))
    # 四向主星，左右明暗分面
    for ang in (90, 0, 270, 180):
        a = math.radians(ang)
        al = math.radians(ang + 90); ar = math.radians(ang - 90)
        tip = (R*math.cos(a), R*math.sin(a))
        l = (R*0.19*math.cos(al), R*0.19*math.sin(al))
        r = (R*0.19*math.cos(ar), R*0.19*math.sin(ar))
        ax.add_patch(MplPolygon([P(0,0), P(*l), P(*tip)], closed=True, transform=ax.transAxes,
                                facecolor="#F8F4E7", edgecolor="#33443A", linewidth=0.45, zorder=20.2, clip_on=False))
        ax.add_patch(MplPolygon([P(0,0), P(*r), P(*tip)], closed=True, transform=ax.transAxes,
                                facecolor="#33443A", edgecolor="#33443A", linewidth=0.45, zorder=20.3, clip_on=False))
    # 中心圆
    ax.plot([cx], [cy], marker="o", ms=2.2, mfc="#F8F4E7", mec="#33443A", mew=0.6,
            transform=ax.transAxes, zorder=20.5, clip_on=False)
    # 字母
    for ang, txt, fs, col, wt in ((90,"N",9.2,"#2D3D32","bold"), (0,"E",7.8,SUB,"normal"),
                                  (270,"S",7.8,SUB,"normal"), (180,"W",7.8,SUB,"normal")):
        a = math.radians(ang)
        ux, uy = P(R*1.34*math.cos(a), R*1.34*math.sin(a))
        t = ax.text(ux, uy, txt, transform=ax.transAxes, ha="center", va="center", fontsize=fs,
                    family=FONT_NUM, color=col, zorder=21, weight=wt, clip_on=False)
        t.set_path_effects([pe.withStroke(linewidth=2.2, foreground=LAND)])

compass(0.066, 0.930, R=0.030)

# ---------- 图例（右上，轴比例坐标） ----------
LX0, LY0, LW_, LH_ = 0.786, 0.548, 0.188, 0.424
# 外影
ax.add_patch(Rectangle((LX0 + 0.006, LY0 - 0.012), LW_, LH_, transform=ax.transAxes,
                       facecolor="#7E8B78", edgecolor="none", alpha=0.20, zorder=23, clip_on=False))
ax.add_patch(Rectangle((LX0, LY0), LW_, LH_, transform=ax.transAxes, facecolor=PANEL,
                       edgecolor="#3D4D40", linewidth=0.95, alpha=1.0, zorder=24, clip_on=False))
ax.add_patch(Rectangle((LX0 + 0.006, LY0 + 0.013), LW_ - 0.012, LH_ - 0.026, transform=ax.transAxes,
                       facecolor="none", edgecolor="#9AA78E", linewidth=0.48, zorder=24.2, clip_on=False))
hx = LX0 + LW_ / 2
ax.text(hx, LY0 + LH_ - 0.036, "图　例", transform=ax.transAxes, ha="center", va="center",
        fontsize=13.4, family=FONT_T, color="#2F3D32", zorder=25, clip_on=False)
ax.plot([LX0 + 0.019, LX0 + LW_ - 0.019], [LY0 + LH_ - 0.073, LY0 + LH_ - 0.073],
        transform=ax.transAxes, color="#B6A58A", lw=0.7, zorder=25, clip_on=False)

rows = [
    ("scenic", "景区景点"),
    ("park",   "公园绿地"),
    ("temple", "宗教寺庙"),
    ("peak",   "山峰"),
    ("water",  "水域"),
    ("trunk",  "快速路"),
    ("primary","主干路"),
    ("second", "次干路"),
    ("rail",   "铁路"),
]
y_top = LY0 + LH_ - 0.099
step = 0.0368
sx = LX0 + 0.031
tx = LX0 + 0.069
for i, (kind, label) in enumerate(rows):
    yy = y_top - i * step
    if kind == "scenic":
        ax.plot([sx], [yy], marker="o", ms=6.0, mfc=POI_RED, mec="#FFF8EC", mew=0.8,
                transform=ax.transAxes, zorder=26, clip_on=False)
        ax.plot([sx], [yy], marker="o", ms=1.9, mfc="#FFF4E4", mec="none",
                transform=ax.transAxes, zorder=26.1, clip_on=False)
    elif kind == "park":
        ax.plot([sx], [yy], marker="s", ms=5.7, mfc=POI_GREEN, mec="#FFF8EC", mew=0.8,
                transform=ax.transAxes, zorder=26, clip_on=False)
        ax.plot([sx], [yy], marker="s", ms=1.7, mfc="#E8F5DC", mec="none",
                transform=ax.transAxes, zorder=26.1, clip_on=False)
    elif kind == "temple":
        ax.plot([sx], [yy], marker="D", ms=5.6, mfc=POI_AMBER, mec="#FFF8EC", mew=0.8,
                transform=ax.transAxes, zorder=26, clip_on=False)
    elif kind == "peak":
        ax.plot([sx], [yy], marker="^", ms=6.0, mfc=POI_PEAK, mec="#F8F4E7", mew=0.5,
                transform=ax.transAxes, zorder=26, clip_on=False)
    elif kind == "water":
        ax.add_patch(Rectangle((sx - 0.019, yy - 0.012), 0.038, 0.024, transform=ax.transAxes,
                               facecolor=WATER, edgecolor=WEDGE, linewidth=0.7, zorder=26, clip_on=False))
    elif kind == "trunk":
        ax.plot([sx - 0.021, sx + 0.021], [yy, yy], transform=ax.transAxes, color="#FBF7EC",
                lw=3.0, solid_capstyle="round", zorder=25.8, clip_on=False)
        ax.plot([sx - 0.021, sx + 0.021], [yy, yy], transform=ax.transAxes, color=TRUNK,
                lw=1.7, solid_capstyle="round", zorder=26, clip_on=False)
    elif kind == "primary":
        ax.plot([sx - 0.021, sx + 0.021], [yy, yy], transform=ax.transAxes, color="#FBF7EC",
                lw=2.4, solid_capstyle="round", zorder=25.8, clip_on=False)
        ax.plot([sx - 0.021, sx + 0.021], [yy, yy], transform=ax.transAxes, color=PRIMARY,
                lw=1.3, solid_capstyle="round", zorder=26, clip_on=False)
    elif kind == "second":
        ax.plot([sx - 0.021, sx + 0.021], [yy, yy], transform=ax.transAxes, color=SECOND_D,
                lw=0.65, zorder=26, clip_on=False)
    elif kind == "rail":
        ax.plot([sx - 0.021, sx + 0.021], [yy, yy], transform=ax.transAxes, color=RAIL,
                lw=1.0, zorder=26, clip_on=False)
        ax.plot([sx - 0.021, sx + 0.021], [yy, yy], transform=ax.transAxes, color=PANEL,
                lw=0.48, linestyle=(0, (3.0, 2.0)), zorder=26.1, clip_on=False)
    ax.text(tx, yy, label, transform=ax.transAxes, ha="left", va="center",
            fontsize=9.1, family=FONT_CN, color="#344136", zorder=26, clip_on=False)

# ---------- 比例尺（右下） ----------
SBX = LX0 + LW_ - 0.228  # right aligned near frame margin
SBY = 0.020
SBW_, SBH_ = 0.228, 0.066
ax.add_patch(Rectangle((SBX + 0.004, SBY - 0.005), SBW_, SBH_, transform=ax.transAxes,
                       facecolor="#7E8B78", edgecolor="none", alpha=0.25, zorder=23, clip_on=False))
ax.add_patch(Rectangle((SBX, SBY), SBW_, SBH_, transform=ax.transAxes, facecolor=PANEL,
                       edgecolor="#3D4D40", linewidth=0.85, alpha=1.0, zorder=24, clip_on=False))
bar_len = 6.0 / W_KM * (FW * FIG_W / (FW * FIG_W))  # 6 km / 41.415 km in axes fraction
bar_len = 6.0 / W_KM  # W_KM is km; axes width corresponds W_KM
bar_len = 6.0 / W_KM  # 0.1449
bx = SBX + 0.030
by = SBY + 0.019
bh = 0.012
seg = bar_len / 3.0
for i in range(3):
    ax.add_patch(Rectangle((bx + i*seg, by), seg, bh, transform=ax.transAxes,
                           facecolor=("#2E3B31" if i % 2 == 0 else PANEL),
                           edgecolor="#2E3B31", linewidth=0.6, zorder=25, clip_on=False))
for i, km in enumerate((0, 2, 4, 6)):
    ax.text(bx + i*seg, by + bh + 0.012, str(km), transform=ax.transAxes, ha="center", va="bottom",
            fontsize=7.2, family=FONT_NUM, color="#2E3B31", zorder=26, clip_on=False)
ax.text(bx + bar_len + 0.013, by + bh*0.48, "千米", transform=ax.transAxes, ha="left", va="center",
        fontsize=8.6, family=FONT_CN2, color="#2E3B31", zorder=26, clip_on=False)

# ---------- 图框外说明 ----------
fig.text(FX, 0.028, "底图参考：昆明市旅游休闲图（YNKM.jpg）　|　要素整理：OpenStreetMap　|　图幅范围约 102°33′–102°57′E，24°56′–25°10′N",
         ha="left", va="center", fontsize=6.5, family=FONT_CN2, color="#7A8774")

# ---------- 保存 ----------
if PREVIEW:
    fig.savefig(BASE + r"\_kmv3_preview.png", dpi=DPI, facecolor=PAGE)
    print("saved preview")
else:
    fig.savefig(OUT, dpi=DPI, facecolor=PAGE)
    fig.savefig(OUTPDF, dpi=DPI, facecolor=PAGE)
    print("saved", OUT, OUTPDF)
    from PIL import Image
    im = Image.open(OUT); print(im.size, im.info.get("dpi"))
    im.thumbnail((1400, 1400)); im.save(BASE + r"\_kmv3_final_small.png")
