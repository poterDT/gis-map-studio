# -*- coding: utf-8 -*-
# DEPRECATED(v8): 普吉扫描口径旧脚本；新任务地形走 qgis_terrain.py（prep/build）。保留仅作回归/留档，禁止用于新交付。
"""从普吉 1:10000 配准扫描图提取等高线候选矢量（工具计算，禁止手描）。

用法：
  python puji_contours.py --quarter TL --out <工作目录>
  quarter 可选 TL/TR/BL/BR/CENTER/RANDOM（RANDOM 随机挑一个角）
输出：
  contours_raw.npz   路径数组（pixel 坐标 + 投影坐标）、每条路径统计
  preview_ids.png    候选路径彩色编号预览（供人工/agent 审图挑选）
  crop_gray.png      对应窗口原始扫描裁切（供判读高程注记）
  summary.json       窗口范围、投影、路径统计
依赖：QGIS Python (numpy/scipy/shapely/networkx/GDAL)。
"""
import os, sys, json, math, argparse, random
# --- 环境引导：探测 QGIS（不写死 D:\QGIS），注入 PATH / PYTHONPATH / QT_* ---
import sys as _sys
_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (_HERE, os.path.dirname(_HERE)):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
import qgis_env as _qenv
QENV = _qenv.apply()
import numpy as np
from scipy import ndimage as ndi
from osgeo import gdal
import networkx as nx
from shapely.geometry import LineString
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

gdal.UseExceptions()
SRC_DEFAULT = r"F:\ARCGIS数据\实习数据\ex3\70011-12.img"   # 已配准二值图, Xian80 CM102E, 0.847 m/px
GRAY_DEFAULT = r"F:\ARCGIS数据\实习数据\ex3\70011-1.tif"   # 原始扫描（同为二值线划）


def zhang_suen_thin(img):
    """向量化 Zhang-Suen 细化。img: bool, True=线划。返回骨架 bool。"""
    a = img.astype(np.uint8).copy()
    def neighbours(a):
        P = [np.zeros_like(a) for _ in range(9)]
        P[2][1:, :] = a[:-1, :]   # N
        P[3][1:, :-1] = a[:-1, 1:]  # NE
        P[4][:, :-1] = a[:, 1:]   # E
        P[5][:-1, :-1] = a[1:, 1:]  # SE
        P[6][:-1, :] = a[1:, :]   # S
        P[7][:-1, 1:] = a[1:, :-1]  # SW
        P[8][:, 1:] = a[:, :-1]   # W
        P[1][1:, 1:] = a[:-1, :-1]  # NW
        return P
    changed = True
    it = 0
    while changed and it < 120:
        changed = False
        for step in (0, 1):
            P = neighbours(a)
            seq = [P[2], P[3], P[4], P[5], P[6], P[7], P[8], P[1], P[2]]
            B = sum(P[k] for k in range(1, 9))
            A = sum(((seq[k] == 0) & (seq[k + 1] == 1)).astype(np.uint8) for k in range(8))
            if step == 0:
                cond = (P[2] * P[4] * P[6] == 0) & (P[4] * P[6] * P[8] == 0)
            else:
                cond = (P[2] * P[4] * P[8] == 0) & (P[2] * P[6] * P[8] == 0)
            rm = (a == 1) & (B >= 2) & (B <= 6) & (A == 1) & cond
            if rm.any():
                a[rm] = 0
                changed = True
        it += 1
    return a.astype(bool)


def trace_skeleton(skel):
    """骨架像素 -> 折线集合。在端点/交叉点断开。
    构图时删除有角点支撑的对角边（消除三角连接，避免伪交叉点把线打碎）。"""
    ys, xs = np.nonzero(skel)
    G = nx.Graph()
    G.add_nodes_from(zip(ys.tolist(), xs.tolist()))
    S_ = skel
    E = S_[:, :-1] & S_[:, 1:]
    Sv = S_[:-1, :] & S_[1:, :]
    SE = S_[:-1, :-1] & S_[1:, 1:] & ~S_[:-1, 1:] & ~S_[1:, :-1]
    SW = S_[:-1, 1:] & S_[1:, :-1] & ~S_[:-1, :-1] & ~S_[1:, 1:]
    def pairs(mask, dy, dx):
        yy, xx = np.nonzero(mask)
        return zip(zip(yy.tolist(), xx.tolist()), zip((yy + dy).tolist(), (xx + dx).tolist()))
    # E/S 的 mask 坐标即左上像素
    G.add_edges_from(pairs(E, 0, 1))
    G.add_edges_from(pairs(Sv, 1, 0))
    G.add_edges_from(pairs(SE, 1, 1))
    yy, xx = np.nonzero(SW)   # SW 上端像素为 (y, x+1)，下端 (y+1, x)
    G.add_edges_from(zip(zip(yy.tolist(), (xx + 1).tolist()), zip((yy + 1).tolist(), xx.tolist())))
    deg = dict(G.degree())
    paths = []
    visited_edges = set()
    nodes_special = [n for n, d in deg.items() if d != 2]
    def walk(start, nxt):
        path = [start, nxt]
        visited_edges.add(frozenset((start, nxt)))
        prev, cur = start, nxt
        while deg.get(cur) == 2:
            nbrs = [q for q in G[cur] if q != prev]
            if not nbrs: break
            nxt2 = nbrs[0]
            e = frozenset((cur, nxt2))
            if e in visited_edges: break
            visited_edges.add(e)
            path.append(nxt2)
            prev, cur = cur, nxt2
        return path
    for n in nodes_special:
        for q in G[n]:
            e = frozenset((n, q))
            if e in visited_edges: continue
            paths.append(walk(n, q))
    for comp in nx.connected_components(G):
        if all(deg.get(n) == 2 for n in comp):
            start = next(iter(comp))
            q = next(iter(G[start]))
            if frozenset((start, q)) in visited_edges: continue
            paths.append(walk(start, q))
    out = [np.array([(x, y) for y, x in p], float) for p in paths if len(p) >= 3]
    return merge_paths(out)


def merge_paths(paths, gap=26.0, cos_min=0.5):
    """把被格网/注记打断的折线按端点邻近+方向一致重新接起来（空间哈希，O(n)）。"""
    paths = [p for p in paths if len(p) >= 2]
    for _ in range(4):
        ends = []
        grid = {}
        for i, p in enumerate(paths):
            for side in (0, 1):
                pt = p[0] if side == 0 else p[-1]
                tan = p[1] - p[0] if side == 0 else p[-1] - p[-2]
                n = np.hypot(*tan)
                if n > 0: tan = tan / n
                e = len(ends)
                ends.append((i, side, pt, tan))
                cell = (int(pt[0] // gap), int(pt[1] // gap))
                grid.setdefault(cell, []).append(e)
        used = set()
        merged = []
        for a in range(len(ends)):
            i, si, pi, ti = ends[a]
            if i in used: continue
            cx, cy = int(pi[0] // gap), int(pi[1] // gap)
            best = None
            for gx in (cx - 1, cx, cx + 1):
                for gy in (cy - 1, cy, cy + 1):
                    for b in grid.get((gx, gy), ()):
                        if b <= a: continue
                        j, sj, pj, tj = ends[b]
                        if j == i or j in used: continue
                        d = float(np.hypot(*(pi - pj)))
                        if d > gap: continue
                        dot = float(np.dot(ti, tj))
                        ok = dot < -cos_min if si == sj else dot > cos_min
                        if not ok: continue
                        if best is None or d < best[0]:
                            best = (d, j, sj)
            if best is None: continue
            d, j, sj = best
            pi_arr, pj_arr = paths[i], paths[j]
            if si == 1 and sj == 0: new = np.vstack([pi_arr, pj_arr])
            elif si == 0 and sj == 1: new = np.vstack([pj_arr, pi_arr])
            elif si == 1 and sj == 1: new = np.vstack([pi_arr, pj_arr[::-1]])
            else: new = np.vstack([pi_arr[::-1], pj_arr])
            used.add(i); used.add(j)
            merged.append(new)
        if not merged: break
        paths = [p for k, p in enumerate(paths) if k not in used] + merged
    return paths


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=SRC_DEFAULT)
    ap.add_argument("--gray", default=GRAY_DEFAULT)
    ap.add_argument("--quarter", default="RANDOM", choices=["TL", "TR", "BL", "BR", "CENTER", "RANDOM"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--wx", type=int, default=None, help="自定义窗口左上像素x（平移窗口，覆盖quarter）")
    ap.add_argument("--wy", type=int, default=None)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    q = args.quarter
    if q == "RANDOM":
        rng = random.Random(args.seed)
        q = rng.choice(["TL", "TR", "BL", "BR"])
    ds = gdal.Open(args.src)
    a = ds.ReadAsArray()
    black = (a == 0)
    gt = ds.GetGeoTransform()
    H, W = black.shape
    # 内图廓两级检测：全幅阈值找公里格网线 -> 在格网带内低阈值找图廓（第二/倒数第二簇）
    def clusters(idx):
        if len(idx) == 0: return []
        groups = [[idx[0]]]
        for v in idx[1:]:
            if v - groups[-1][-1] <= 3: groups[-1].append(v)
            else: groups.append([v])
        return [int(np.mean(g)) for g in groups]
    vc_full = clusters(np.nonzero(black.mean(axis=0) > 0.5)[0])
    hc_full = clusters(np.nonzero(black.mean(axis=1) > 0.5)[0])
    rband = slice(hc_full[1] + 200, hc_full[-2] - 200)
    cband = slice(vc_full[1] + 200, vc_full[-2] - 200)
    vc = clusters(np.nonzero(black[rband, :].mean(axis=0) > 0.3)[0])
    hc = clusters(np.nonzero(black[:, cband].mean(axis=1) > 0.3)[0])
    # 双线图廓：页框与首/末格网线之间的簇为图廓双线+margin注记带，取最内侧一条
    xl = [v for v in vc if vc_full[0] + 50 < v < vc_full[1] - 50]
    xr = [v for v in vc if vc_full[-2] + 50 < v < vc_full[-1] - 50]
    yt = [v for v in hc if hc_full[0] + 50 < v < hc_full[1] - 50]
    yb = [v for v in hc if hc_full[-2] + 50 < v < hc_full[-1] - 50]
    x0, x1 = (xl[-1] if xl else vc[1]) + 4, (xr[0] if xr else vc[-2]) - 4
    y0, y1 = (yt[-1] if yt else hc[1]) + 4, (yb[0] if yb else hc[-2]) - 4
    print("inner frame px", x0, x1, y0, y1)
    iw, ih = x1 - x0, y1 - y0
    hw, hh = iw // 2, ih // 2
    if q == "TL": wx0, wy0 = x0, y0
    elif q == "TR": wx0, wy0 = x0 + hw, y0
    elif q == "BL": wx0, wy0 = x0, y0 + hh
    elif q == "BR": wx0, wy0 = x0 + hw, y0 + hh
    else: wx0, wy0 = x0 + iw // 4, y0 + ih // 4
    if args.wx is not None and args.wy is not None:
        wx0, wy0 = args.wx, args.wy
        q = f"SHIFT({wx0},{wy0})"
    win = black[wy0:wy0 + hh, wx0:wx0 + hw].copy()
    wh, ww = win.shape
    # 去公里格网线（长直线）
    for q_ in ("row", "col"):
        f = win.mean(axis=1) if q_ == "row" else win.mean(axis=0)
        idx = np.nonzero(f > 0.45)[0]
        for i in idx:
            for d in (-1, 0, 1):
                j = i + d
                if q_ == "row" and 0 <= j < wh: win[j, :] = False
                if q_ == "col" and 0 <= j < ww: win[:, j] = False
    # 预过滤连通域：去文字碎点与建筑实心块
    lab, n = ndi.label(win, structure=np.ones((3, 3)))
    sizes = ndi.sum(win, lab, range(1, n + 1))
    objs = ndi.find_objects(lab)
    keep_ids = []
    for i, sl in enumerate(objs):
        sz = sizes[i]
        if sz < 28: continue
        bh = sl[0].stop - sl[0].start; bw = sl[1].stop - sl[1].start
        fill = sz / max(1, bh * bw)
        if sz > 4000 and fill > 0.45: continue   # 实心建筑/晕线块
        keep_ids.append(i + 1)
    win = np.isin(lab, keep_ids)
    print("window px", ww, wh, "components kept", len(keep_ids), "black px", int(win.sum()))
    # 细化 + 追踪
    skel = zhang_suen_thin(win)
    print("skeleton px", int(skel.sum()))
    paths = trace_skeleton(skel)
    # 统计与筛选
    edt = ndi.distance_transform_edt(win)
    recs = []
    for p in paths:
        if len(p) < 8: continue
        L = float(np.hypot(np.diff(p[:, 0]), np.diff(p[:, 1])).sum())
        if L < 120: continue
        chord = float(np.hypot(p[-1, 0] - p[0, 0], p[-1, 1] - p[0, 1]))
        straight = chord / max(L, 1e-6)
        # 简化
        ls = LineString(p).simplify(1.6)
        sp = np.array(ls.coords)
        widths = edt[np.clip(p[:, 1].astype(int), 0, wh - 1), np.clip(p[:, 0].astype(int), 0, ww - 1)]
        medw = float(np.median(widths)) * 2.0
        axis_par = (abs(p[-1, 0] - p[0, 0]) < 4) or (abs(p[-1, 1] - p[0, 1]) < 4)
        recs.append(dict(pts=sp, length=L, straight=straight, width=medw, axis=bool(axis_par)))
    # 等高线候选：非轴平行、蜿蜒或长、线宽细
    cand = [r for r in recs if (not r["axis"] or r["length"] > 900) and r["width"] <= 6.0]
    cand.sort(key=lambda r: -r["length"])
    print("paths", len(recs), "candidates", len(cand))
    # 保存
    np.savez_compressed(os.path.join(args.out, "contours_raw.npz"),
                        **{f"p{i}": r["pts"] for i, r in enumerate(cand)},
                        meta=np.array([wx0, wy0, ww, wh]))
    stats = [dict(id=i, length=round(r["length"]), straight=round(r["straight"], 3),
                  width=round(r["width"], 2)) for i, r in enumerate(cand)]
    mx0 = gt[0] + wx0 * gt[1]; my0 = gt[3] + wy0 * gt[5]
    summary = dict(quarter=q, window_px=[int(wx0), int(wy0), int(ww), int(hh)],
                   pixel_m=gt[1], window_km=[ww * gt[1] / 1000, hh * abs(gt[5]) / 1000],
                   proj="Xian_1980_Degree_GK_CM_102E", origin_m=[mx0, my0],
                   n_candidates=len(cand), stats=stats)
    json.dump(summary, open(os.path.join(args.out, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # 预览：候选路径按编号着色
    fig, ax = plt.subplots(figsize=(13, 10), dpi=110)
    ax.imshow(~win, cmap="gray", vmin=0, vmax=1, alpha=0.30)
    cmap = plt.get_cmap("tab20")
    for i, r in enumerate(cand[:120]):
        p = r["pts"]
        ax.plot(p[:, 0], p[:, 1], color=cmap(i % 20), lw=1.2)
        mid = p[len(p) // 2]
        ax.text(mid[0], mid[1], str(i), fontsize=6.5, color="red",
                bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.75))
    ax.set_xlim(0, ww); ax.set_ylim(hh, 0); ax.set_xticks([]); ax.set_yticks([])
    ax.set_title(f"quarter {q}  candidates {len(cand)}")
    fig.tight_layout(); fig.savefig(os.path.join(args.out, "preview_ids.png")); plt.close(fig)
    # 原始扫描裁切（判读高程用）
    dg = gdal.Open(args.gray)
    ga = dg.ReadAsArray()
    ggt = dg.GetGeoTransform()
    # 原始 tif 与配准 img 尺寸几乎一致，按比例映射
    sx = ga.shape[1] / W; sy = ga.shape[0] / H
    crop = ga[int(wy0 * sy):int((wy0 + hh) * sy), int(wx0 * sx):int((wx0 + ww) * sx)]
    from PIL import Image
    Image.fromarray((crop * 255).astype(np.uint8)).save(os.path.join(args.out, "crop_gray.png"))
    print("saved to", args.out)


if __name__ == "__main__":
    main()