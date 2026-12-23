# -*- coding: utf-8 -*-
"""云南普洱局部地形图（4 km × 3 km）—— 棕色横向清爽版
版式：参照《昆明旅游景区交通分布图_新配色》的白页横向满幅布局；
      暖米棕底 #F4ECDD，居中标题，左上指南针，右上精细双线图例，右下比例尺。
内容：50 m 首曲线 / 100 m 计曲线 + 100 m 计曲线高程注记；无道路、无水体干扰。
DEM：AWS Terrain Tiles (terrarium)，与糯扎渡库区地形图同源。
"""
import os, math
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
from matplotlib.patches import Rectangle, Polygon as MplPolygon, Ellipse
from matplotlib.collections import LineCollection
from scipy.ndimage import gaussian_filter
from shapely.geometry import box as sbox, Polygon as SPoly

plt.rcParams["font.family"] = "SimHei"
plt.rcParams["axes.unicode_minus"] = False

BASE = os.path.expanduser("~/gis_work")
OUTDIR = r"D:\arcmapzuoye\制图成果"
os.makedirs(OUTDIR, exist_ok=True)
PREVIEW = "--preview" in os.sys.argv
DPI = 110 if PREVIEW else 300
OUTNAME = "云南普洱局部地形图_糯扎渡库区_棕色版"

# ============ 图幅：4.0 km × 3.0 km，糯扎渡库区西侧山地 ============
LON_C, LAT_C = 100.43333333333334, 22.666666666666668
KX = 111.320 * math.cos(math.radians(LAT_C))     # km / deg
KY = 110.750                                      # km / deg
WX, WY = -6.77, -4.48                             # 窗口西南角（全局 km 坐标）
LON_W0 = LON_C + WX / KX; LON_W1 = LON_C + (WX + 4.0) / KX
LAT_W0 = LAT_C + WY / KY; LAT_W1 = LAT_C + (WY + 3.0) / KY
print("window lon %.5f-%.5f lat %.5f-%.5f" % (LON_W0, LON_W1, LAT_W0, LAT_W1))

# ============ 配色（暖米棕底 + 赭棕等高线） ============
BG = "#F4ECDD"            # 与参考图同款暖米棕底
PAGE = "#FFFFFF"
INK = "#2B2118"
FRAME = "#1A1410"
C_BAS = "#A27652"          # 首曲线（50 m）
C_IDX = "#653A1B"          # 计曲线（100 m）
C_LAB = "#5A2E12"          # 高程数字
C_PANEL = "#FBF7EE"
C_RULE = "#7A5A3E"

# ============ DEM ============
e = np.load(os.path.join(BASE, "A_nuozhadu_elev.npy")).astype(float)
lon = np.load(os.path.join(BASE, "A_nuozhadu_lon.npy"))
lat = np.load(os.path.join(BASE, "A_nuozhadu_lat.npy"))
if lat[0] > lat[-1]:
    lat = lat[::-1]; e = e[::-1, :]
GX = (lon - LON_C) * KX
GY = (lat - LAT_C) * KY
jc = (GX >= WX - 0.05) & (GX <= WX + 4.05)
jr = (GY >= WY - 0.05) & (GY <= WY + 3.05)
sub = gaussian_filter(e, 3.0)[np.ix_(jr, jc)]
XL = (GX[jc] - WX) * 1000.0
YL = (GY[jr] - WY) * 1000.0
XX, YY = np.meshgrid(XL, YL)
zmin, zmax = float(sub.min()), float(sub.max())
print("DEM local: %.1f ~ %.1f m, shape %s" % (zmin, zmax, sub.shape))

# ============ 画布与图框（A4 横向；横向满幅布局） ============
FIG_W, FIG_H = 11.69, 8.27
fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=DPI, facecolor=PAGE)
fig.text(0.5, 0.951, "云南普洱局部地形图", ha="center", va="center", fontsize=28.0,
         color="black", family="SimSun", fontweight="bold")

FY0 = 0.038
FH = 0.856
FW = FH * FIG_H * (4.0 / 3.0) / FIG_W
FX = (1.0 - FW) / 2.0
# 柔和右下投影（zorder 必须低于坐标轴，避免覆盖整张底图）
fig.add_artist(Rectangle((FX + 0.0048, FY0 - 0.0068), FW, FH, transform=fig.transFigure,
                         facecolor="#7A6A5A", edgecolor="none", alpha=0.40, zorder=-5))
ax = fig.add_axes([FX, FY0, FW, FH], zorder=2)
ax.set_facecolor(BG)
for sp in ax.spines.values():
    sp.set_edgecolor(FRAME); sp.set_linewidth(1.45)
ax.set_xlim(0, 4000); ax.set_ylim(0, 3000)
ax.set_aspect("equal", adjustable="box")
ax.set_xticks([]); ax.set_yticks([])

# ============ 等高线提取 ============
levels = list(range(int(math.ceil(zmin / 50.0) * 50), int(math.floor(zmax / 50.0) * 50) + 1, 50))
_ft = plt.figure(); _at = _ft.add_subplot(111)
_cs = _at.contour(XX, YY, sub, levels=levels)
_all = [list(s) for s in _cs.allsegs]
plt.close(_ft)

def plen(a):
    return float(np.hypot(np.diff(a[:, 0]), np.diff(a[:, 1])).sum())
def parea(a):
    return float(0.5 * abs(np.sum(a[:-1, 0] * a[1:, 1] - a[1:, 0] * a[:-1, 1])))

AREA_MIN, LEN_MIN = 1500.0, 120.0   # m², m：去掉零碎小圈/短线，保持图面干净
kept, n_drop = [], 0
for lv, segs in zip(levels, _all):
    ks = []
    for s in segs:
        s = np.asarray(s, float)
        if len(s) < 2: continue
        closed = math.hypot(s[0, 0] - s[-1, 0], s[0, 1] - s[-1, 1]) < 12.0
        if closed:
            if parea(s) < AREA_MIN: n_drop += 1; continue
        else:
            if plen(s) < LEN_MIN: n_drop += 1; continue
        ks.append(s)
    kept.append(ks)
print("levels", levels, "paths", sum(len(k) for k in kept), "dropped", n_drop)

for lv, ks in zip(levels, kept):
    if not ks: continue
    idx = (lv % 100 == 0)
    lc = LineCollection(ks, colors=C_IDX if idx else C_BAS,
                        linewidths=1.40 if idx else 0.66,
                        alpha=0.97 if idx else 0.88,
                        zorder=3.2 if idx else 3.0, capstyle="round", joinstyle="round")
    ax.add_collection(lc)

# ============ 高程数字：只在 100 m 计曲线上，沿切线旋转 + 低曲率点 + 避让 ============
# 排除区（与整饰层位置对应，单位 m）
LEG_BOX = sbox(3020, 1930, 4000, 3000)     # 右上图例
COMP_BOX = sbox(0, 2450, 580, 3000)        # 左上指北针
SCALE_BOX = sbox(2800, 0, 4000, 430)       # 右下比例尺
INNER = sbox(200, 180, 3800, 2820)

def ipt(s, ss, p, q):
    return np.array([np.interp(s, ss, p), np.interp(s, ss, q)])

def rot_rect(cx, cy, ang, a, b):
    ca, sa = math.cos(ang), math.sin(ang)
    return SPoly([(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)
                  for dx, dy in ((-a, -b), (a, -b), (a, b), (-a, b))])

placed, label_list, masks = [], [], []
HALF_W, HALF_H = 112.0, 60.0   # 数字占位半宽/半高（含浅色底衬）
DEV_MAX = 4.6                  # ±70 m 弦上的最大偏离（m）：只选低曲率段，避免数字“飘”在弯折下方

def bad_zone(rect):
    return rect.intersects(LEG_BOX) or rect.intersects(COMP_BOX) or rect.intersects(SCALE_BOX) or not INNER.contains(rect)

# 只给计曲线（100 m）编号；每条路径配额按总长度分配
order = sorted([i for i, lv in enumerate(levels) if lv % 100 == 0], key=lambda i: -levels[i])
for li in order:
    lv = levels[li]
    paths = [k for k in kept[li] if plen(k) >= 700.0]
    tot = sum(plen(k) for k in paths)
    if tot < 420:
        continue
    quota = int(max(1, min(2, round(tot / 3000.0))))
    cands = []
    for path in paths:
        p, q = path[:, 0], path[:, 1]
        seg = np.hypot(np.diff(p), np.diff(q))
        ss = np.concatenate([[0.0], np.cumsum(seg)])
        L = ss[-1]
        for s0 in np.arange(95.0, L - 95.0, 20.0):
            p0 = ipt(s0, ss, p, q)
            cx, cy = float(p0[0]), float(p0[1])
            A = ipt(s0 - 70.0, ss, p, q); B = ipt(s0 + 70.0, ss, p, q)
            V = B - A; Lc = float(np.hypot(*V))
            if Lc < 40.0: continue
            dev = 0.0
            for dd in range(-56, 57, 14):
                P = ipt(s0 + dd, ss, p, q)
                dev = max(dev, abs((V[0] * (P[1] - A[1]) - V[1] * (P[0] - A[0])) / Lc))
            if dev > DEV_MAX: continue
            ang = math.atan2(V[1], V[0])
            if ang > math.pi / 2: ang -= math.pi
            if ang < -math.pi / 2: ang += math.pi
            deg = math.degrees(ang)
            if abs(deg) > 80.0: continue
            rect = rot_rect(cx, cy, ang, HALF_W, HALF_H)
            if bad_zone(rect): continue
            if any(rect.intersects(r) for r in masks): continue
            edge = min(cx, 4000 - cx, cy, 3000 - cy)
            score = 1.05 * (1.0 - dev / DEV_MAX) + 0.30 * (1.0 - abs(deg) / 80.0) + 0.22 * min(edge, 420.0) / 420.0
            cands.append((score, cx, cy, ang, deg))
    cands.sort(key=lambda t: -t[0])
    got = 0
    for score, cx, cy, ang, deg in cands:
        if got >= quota: break
        rect = rot_rect(cx, cy, ang, HALF_W, HALF_H)
        if bad_zone(rect): continue
        if any(rect.intersects(r) for r in masks): continue
        if any(math.hypot(cx - x, cy - y) < 330.0 for _, x, y in placed): continue
        if any(math.hypot(cx - x, cy - y) < 700.0 for l, x, y in placed if l == lv): continue
        placed.append((lv, cx, cy)); masks.append(rect)
        label_list.append((lv, cx, cy, deg)); got += 1

print("labels", len(label_list), {lv: sum(1 for t in label_list if t[0] == lv) for lv in levels if lv % 100 == 0})
for lv, cx, cy, deg in label_list:
    ax.text(cx, cy, str(int(lv)), rotation=deg, rotation_mode="anchor", ha="center", va="center",
            fontsize=9.8, color=C_LAB, family="Georgia", fontweight="bold",
            zorder=4.4, bbox=dict(boxstyle="round,pad=0.20,rounding_size=0.16", facecolor=BG, edgecolor="none"))

# ============ 叠加整饰层（页面坐标） ============
ov = fig.add_axes([0, 0, 1, 1], zorder=20, frameon=False)
ov.set_xlim(0, 1); ov.set_ylim(0, 1); ov.set_xticks([]); ov.set_yticks([])
ov.patch.set_visible(False)

# ----- 指北针（左上角，米白圆托 + 黑白八向星，N/E/S/W）-----
def compass(cx, cy, r):
    for k in range(8):
        a = math.pi / 2 - k * math.pi / 4
        rr = r if k % 2 == 0 else r * 0.40
        a2, a3 = a - math.pi / 8, a + math.pi / 8
        def pt(rad, ang, frac=1.0):
            return (cx + rad * frac * math.cos(ang) * (FIG_H / FIG_W), cy + rad * frac * math.sin(ang))
        ov.add_patch(MplPolygon([pt(rr, a), pt(rr * 0.18, a2), (cx, cy)], closed=True,
                                facecolor="#15110D", edgecolor="#15110D", linewidth=0.4, zorder=9))
        ov.add_patch(MplPolygon([pt(rr, a), (cx, cy), pt(rr * 0.18, a3)], closed=True,
                                facecolor="#8A8174", edgecolor="#15110D", linewidth=0.4, zorder=9))
    fs = 10.2
    ov.text(cx, cy + r * 1.48, "N", ha="center", va="center", fontsize=fs, color="#15110D", zorder=9, family="Times New Roman", fontweight="bold")
    ov.text(cx, cy - r * 1.48, "S", ha="center", va="center", fontsize=fs, color="#15110D", zorder=9, family="Times New Roman")
    ov.text(cx - r * 1.46 * (FIG_H / FIG_W), cy, "W", ha="center", va="center", fontsize=fs, color="#15110D", zorder=9, family="Times New Roman")
    ov.text(cx + r * 1.46 * (FIG_H / FIG_W), cy, "E", ha="center", va="center", fontsize=fs, color="#15110D", zorder=9, family="Times New Roman")

COMP_CX, COMP_CY, COMP_R = FX + 0.051, FY0 + FH - 0.057, 0.0275
_plr = 0.050
ov.add_patch(Ellipse((COMP_CX, COMP_CY), width=2 * _plr * (FIG_H / FIG_W), height=2 * _plr,
                     facecolor=C_PANEL, edgecolor="#A58A6C", linewidth=0.7, alpha=0.96, zorder=8.0))
compass(COMP_CX, COMP_CY, COMP_R)

# ----- 图例（右上角，米白底 + 精细双线框）-----
LW_, LH_ = 0.166, 0.250
LX = FX + FW - 0.018 - LW_
LTOP = FY0 + FH - 0.018
LB = LTOP - LH_
ov.add_patch(Rectangle((LX + 0.0032, LB - 0.0042), LW_, LH_, facecolor="#000000", alpha=0.12, edgecolor="none", zorder=6.0))
ov.add_patch(Rectangle((LX, LB), LW_, LH_, facecolor=C_PANEL, edgecolor=INK, linewidth=1.2, zorder=6.2))
ov.add_patch(Rectangle((LX + 0.0034, LB + 0.0034), LW_ - 0.0068, LH_ - 0.0068, facecolor="none", edgecolor=INK, linewidth=0.42, zorder=6.3))
ov.text(LX + LW_ / 2, LTOP - 0.029, "图\u3000例", fontsize=13.0, ha="center", va="center", zorder=7, family="SimSun", fontweight="bold", color=INK)
ov.plot([LX + 0.014, LX + LW_ - 0.014], [LTOP - 0.052, LTOP - 0.052], color=C_RULE, linewidth=0.6, alpha=0.8, zorder=6.6)

items = [("计曲线（100 m）", "idx"), ("首曲线（50 m）", "bas"), ("高程注记", "label")]
row_h = 0.037
y_first = LTOP - 0.080
sx = LX + 0.040
tx = LX + 0.064
for i, (name, kind) in enumerate(items):
    yy = y_first - i * row_h
    if kind == "idx":
        ov.plot([sx - 0.022, sx + 0.022], [yy, yy], color=C_IDX, linewidth=1.65, solid_capstyle="round", zorder=7)
    elif kind == "bas":
        ov.plot([sx - 0.022, sx + 0.022], [yy, yy], color=C_BAS, linewidth=0.95, solid_capstyle="round", zorder=7)
    elif kind == "label":
        ov.text(sx, yy, "1100", fontsize=8.6, ha="center", va="center", zorder=7, family="Georgia", fontweight="bold", color=C_LAB)
    ov.text(tx, yy, name, fontsize=9.9, ha="left", va="center", zorder=7, family="FangSong", color=INK)

y_sep = LTOP - 0.190
ov.plot([LX + 0.014, LX + LW_ - 0.014], [y_sep, y_sep], color=C_RULE, linewidth=0.45, alpha=0.55, zorder=6.6)
ov.text(LX + 0.016, LTOP - 0.207, "等高距　50 米", fontsize=9.7, ha="left", va="center", zorder=7, family="FangSong", color="#4A3728")
ov.text(LX + 0.016, LTOP - 0.229, "图幅　4 km × 3 km", fontsize=9.7, ha="left", va="center", zorder=7, family="FangSong", color="#4A3728")

# ----- 比例尺（右下角，米白底条，0–0.8 km）-----
SB_W, SB_H = 0.222, 0.068
SBX = FX + FW - 0.018 - SB_W
SBY = FY0 + 0.018
ov.add_patch(Rectangle((SBX + 0.0025, SBY - 0.0035), SB_W, SB_H, facecolor="#000000", alpha=0.10, edgecolor="none", zorder=7.0))
ov.add_patch(Rectangle((SBX, SBY), SB_W, SB_H, facecolor=C_PANEL, edgecolor=INK, linewidth=0.9, alpha=0.98, zorder=7.2))
bar_x0 = SBX + 0.018
bar_len = FW * (0.8 / 4.0)
bar_y0 = SBY + 0.022
bar_h = 0.016
marks = [0.0, 0.2, 0.4, 0.6, 0.8]
for i in range(len(marks) - 1):
    xa = bar_x0 + marks[i] * bar_len; xb = bar_x0 + marks[i + 1] * bar_len
    ov.add_patch(Rectangle((xa, bar_y0), xb - xa, bar_h, facecolor=INK if i % 2 == 0 else C_PANEL,
                           edgecolor=INK, linewidth=0.8, zorder=8))
ov.add_patch(Rectangle((bar_x0, bar_y0), bar_len, bar_h, facecolor="none", edgecolor=INK, linewidth=1.0, zorder=8.1))
for v in marks:
    lab = ("%g" % v)
    ov.text(bar_x0 + v * bar_len, bar_y0 + bar_h + 0.006, lab, ha="center", va="bottom", fontsize=9.0,
            color=INK, zorder=8, family="Georgia")
ov.text(bar_x0 + bar_len + 0.011, bar_y0 + bar_h / 2, "千米", ha="left", va="center", fontsize=9.8,
        color=INK, zorder=8, family="FangSong")

for ext in ("png", "pdf"):
    dst = os.path.join(OUTDIR, (("_clean_" if PREVIEW else "") + OUTNAME + ".") + ext)
    tmp = os.path.join(OUTDIR, "_nz_local_clean_tmp." + ext)
    fig.savefig(tmp, dpi=DPI, facecolor=PAGE)
    try:
        os.replace(tmp, dst)
    except PermissionError:
        alt = os.path.join(OUTDIR, "_clean_locked." + ext)
        os.replace(tmp, alt); dst = alt; print("locked ->", alt)
    print("saved", dst)
plt.close(fig)
print("FW %.3f FH %.3f FX %.3f  km/in %.2f" % (FW, FH, FX, 4.0 / (FW * FIG_W * 2.54)))