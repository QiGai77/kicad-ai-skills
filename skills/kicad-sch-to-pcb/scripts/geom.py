#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""几何判据的「正确实现」——纯标准库，无 EDA 依赖。

为什么单独抽出来：本项目最贵的一族 bug 全是**拿包围盒当真实形状**。
用错形状函数不会报错，只会**静默地虚报"放不下 / 冲突"**，
于是人会得出"这里物理饱和了"的错误结论，并据此写报告、停手。

**先读这段，再写任何"距离 / 重叠 / 净空"判据。**

三种几何体 = 三种距离函数，不要混用：

| 对方是什么 | 用什么 |
|---|---|
| 线段（走线） | `pt_seg_dist` / `seg_seg_dist` |
| 圆（过孔、圆焊盘） | `pt_circle_dist` / `seg_circle_dist` |
| 轴对齐矩形（矩形焊盘） | `seg_rect_dist`（**必须先 `rect_normalize`**） |

单位：本模块不关心单位，**只要全流程统一**（mm 或内部单位都行）。

⚠ 常见错误对照
  ✗ `seg_rect_dist(点, 点的x,y, 走线的两端)` —— 把斜走线的包围盒当矩形，
    一条长斜线的包围盒是大方框，点落进去返回 0 → 到处虚报"放不下"。
  ✓ `pt_seg_dist(点, 走线两端)`
  ✗ 过孔用 `±r` 的方框参与剪枝 —— 45° 方向虚大 √2 倍，会吞掉真实走廊。
  ✓ `pt_circle_dist` / `seg_circle_dist`
  ✗ 矩形参数直接用 `(x1,y1,x2,y2)` 而不规范化 —— 端点顺序任意时矩形是反的，
    早退剪枝会**漏判冲突**。
  ✓ 先 `rect_normalize`
"""

import math
from typing import Optional, Sequence, Tuple

__all__ = [
    'pt_seg_dist', 'seg_seg_dist', 'pt_circle_dist', 'seg_circle_dist',
    'rect_normalize', 'seg_rect_dist', 'aabb_far',
    'via_need', 'via_legal',
]


# --------------------------------------------------------------------- 基础

def pt_seg_dist(px: float, py: float, x1: float, y1: float,
                x2: float, y2: float) -> float:
    """点到**线段**的距离（不是到直线、也不是到包围盒）。"""
    dx, dy = x2 - x1, y2 - y1
    ln2 = dx * dx + dy * dy
    if ln2 <= 0.0:
        return math.hypot(px - x1, py - y1)
    t = ((px - x1) * dx + (py - y1) * dy) / ln2
    t = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def seg_seg_dist(a: Sequence[float], b: Sequence[float]) -> float:
    """线段 a=((x1,y1),(x2,y2)) 与 b 的最短距离；相交返回 0。"""
    (ax1, ay1), (ax2, ay2) = a
    (bx1, by1), (bx2, by2) = b
    if _seg_intersect(ax1, ay1, ax2, ay2, bx1, by1, bx2, by2):
        return 0.0
    return min(
        pt_seg_dist(ax1, ay1, bx1, by1, bx2, by2),
        pt_seg_dist(ax2, ay2, bx1, by1, bx2, by2),
        pt_seg_dist(bx1, by1, ax1, ay1, ax2, ay2),
        pt_seg_dist(bx2, by2, ax1, ay1, ax2, ay2),
    )


def _seg_intersect(x1, y1, x2, y2, x3, y3, x4, y4) -> bool:
    def cross(ox, oy, ax, ay, bx, by):
        return (ax - ox) * (by - oy) - (ay - oy) * (bx - ox)
    d1 = cross(x3, y3, x4, y4, x1, y1)
    d2 = cross(x3, y3, x4, y4, x2, y2)
    d3 = cross(x1, y1, x2, y2, x3, y3)
    d4 = cross(x1, y1, x2, y2, x4, y4)
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0))


def pt_circle_dist(px: float, py: float, cx: float, cy: float, r: float) -> float:
    """点到**圆边**的距离（圆内为负）。"""
    return math.hypot(px - cx, py - cy) - r


def seg_circle_dist(x1: float, y1: float, x2: float, y2: float,
                    cx: float, cy: float, r: float) -> float:
    """线段到**圆边**的距离 = 线段到圆心的距离 − 半径。"""
    return pt_seg_dist(cx, cy, x1, y1, x2, y2) - r


def rect_normalize(x1: float, y1: float, x2: float, y2: float
                   ) -> Tuple[float, float, float, float]:
    """把任意两个对角点规范成 (xmin, ymin, xmax, ymax)。

    ⚠ 必须做：端点顺序任意，不规范化会让矩形"反过来"，
    从而让早退剪枝（aabb_far）错误地判定"很远" → **漏判真实冲突**。
    """
    return (x1, y1, x2, y2) if x1 <= x2 and y1 <= y2 else (
        min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))


def seg_rect_dist(x1: float, y1: float, x2: float, y2: float,
                  rx1: float, ry1: float, rx2: float, ry2: float) -> float:
    """线段到**轴对齐矩形**的距离；相交或线段在矩形内返回 0。

    仅当对方真的是轴对齐矩形时才用本函数（例如矩形焊盘）。
    """
    rx1, ry1, rx2, ry2 = rect_normalize(rx1, ry1, rx2, ry2)
    # 线段完全在矩形内 / 与矩形相交
    if rx1 <= x1 <= rx2 and ry1 <= y1 <= ry2:
        return 0.0
    if rx1 <= x2 <= rx2 and ry1 <= y2 <= ry2:
        return 0.0
    for (ex1, ey1, ex2, ey2) in ((rx1, ry1, rx2, ry1), (rx2, ry1, rx2, ry2),
                                 (rx2, ry2, rx1, ry2), (rx1, ry2, rx1, ry1)):
        if _seg_intersect(x1, y1, x2, y2, ex1, ey1, ex2, ey2):
            return 0.0
    # 四角到线段 + 线段端点到矩形边
    d = min(pt_seg_dist(rx1, ry1, x1, y1, x2, y2),
            pt_seg_dist(rx2, ry1, x1, y1, x2, y2),
            pt_seg_dist(rx2, ry2, x1, y1, x2, y2),
            pt_seg_dist(rx1, ry2, x1, y1, x2, y2))
    return d


def aabb_far(x1: float, y1: float, x2: float, y2: float,
             rx1: float, ry1: float, rx2: float, ry2: float,
             pad: float) -> bool:
    """早退剪枝：线段包围盒与矩形（外扩 pad 后）是否**确定不可能**冲突。

    ⚠ 剪枝必须"宁可漏判也不误杀"：只有**包围盒都离得远**才能返回 True。
    这里先对矩形规范化，再对**线段的包围盒**做规范化比较。
    """
    rx1, ry1, rx2, ry2 = rect_normalize(rx1, ry1, rx2, ry2)
    lx1, lx2 = (x1, x2) if x1 <= x2 else (x2, x1)
    ly1, ly2 = (y1, y2) if y1 <= y2 else (y2, y1)
    return (lx1 > rx2 + pad or lx2 < rx1 - pad or
            ly1 > ry2 + pad or ly2 < ry1 - pad)


# ------------------------------------------------------- 过孔（通孔）合法性

def via_need(ring_r: float, drill: float,
             clr_copper: float, clr_hole: float) -> float:
    """过孔中心到**别网铜**的最小允许距离 = 三条约束取最严。

    1. 铜环净空：`ring_r + clr_copper`
    2. **孔到铜**：`drill/2 + clr_hole`   ← 常被漏掉，且对细钻头常是最严的
    3. 孔到孔另算（见 via_legal 的 holes 分支）

    例：φ0.5/0.25 的过孔、铜净空 0.10、孔净空 0.25
        → max(0.25+0.10, 0.125+0.25) = max(0.35, **0.375**) = 0.375
        → 漏掉第 2 条就会布出"孔到铜"违规。
    """
    return max(ring_r + clr_copper, drill / 2.0 + clr_hole)


def via_legal(cx: float, cy: float, ring_r: float, drill: float,
              net,
              pads: Sequence[dict] = (), tracks: Sequence[dict] = (),
              vias: Sequence[dict] = (), holes: Sequence[dict] = (),
              clr_copper: float = 0.10, clr_hole: float = 0.25,
              hole_to_hole: float = 0.25,
              board_bbox: Optional[Tuple[float, float, float, float]] = None,
              edge_clear: float = 0.50,
              ) -> Tuple[bool, str]:
    """判断一个通孔过孔能否落在 (cx, cy)。

    参数里的坐标**全部是同一个单位**；速度优先，不要在热点里构造对象。

    pads   : {'net','layers'(set或list),'x1','y1','x2','y2'}  矩形焊盘（含矩形包围盒）
    tracks : {'net','layer','x1','y1','x2','y2','halfw'}
    vias   : {'net','x','y','r'}
    holes  : {'x','y','r'}   所有钻孔（含非金属化孔）

    返回 (是否合法, 原因)。原因只用于日志，不参与逻辑。

    ⚠ 三个容易写错的点：
      1. 只把**真正有铜**的对象当障碍（只有钢网层/机械孔的对象不算铜）；
      2. 通孔过孔对**所有铜层**都生效，因此别网铜按"该对象是否有铜层"判断，
         而不是"是否与我同层"；
      3. 候选点**自身位置**已有的钻孔要跳过（否则落过孔后再也测不出候选）。
    """
    need = via_need(ring_r, drill, clr_copper, clr_hole)

    for p in pads:
        if p.get('net') == net:
            continue
        if not p.get('layers'):
            continue
        d = seg_rect_dist(cx, cy, cx, cy, p['x1'], p['y1'], p['x2'], p['y2'])
        if d < need:
            return False, 'pad[%s]' % (p.get('net') or '-')

    for t in tracks:
        if t.get('net') == net or not t.get('layer'):
            continue
        d = pt_seg_dist(cx, cy, t['x1'], t['y1'], t['x2'], t['y2']) - t['halfw']
        if d < need:
            return False, 'track[%s]@%s' % (t.get('net') or '-', t.get('layer'))

    for v in vias:
        if v.get('net') == net:
            continue
        dd = math.hypot(cx - v['x'], cy - v['y'])
        if dd < need + v['r']:
            return False, 'via[%s]' % (v.get('net') or '-')

    for h in holes:
        dd = math.hypot(cx - h['x'], cy - h['y'])
        if dd < 0.02:                      # 候选点自身已有的孔 → 跳过
            continue
        if dd < drill / 2.0 + h['r'] + hole_to_hole:
            return False, 'hole-to-hole'

    if board_bbox:
        bx1, by1, bx2, by2 = board_bbox
        if (cx - ring_r < bx1 + edge_clear or cx + ring_r > bx2 - edge_clear or
                cy - ring_r < by1 + edge_clear or cy + ring_r > by2 - edge_clear):
            return False, 'board-edge'

    return True, 'OK'


# --------------------------------------------------------------------- 自检

if __name__ == '__main__':
    # 1) 点 vs 斜线：包围盒会返回 0，正确实现不为 0（这就是那一族 bug 的最小复现）
    d_ok = pt_seg_dist(50.0, 90.0, 0.0, 0.0, 100.0, 100.0)
    print('点到斜线距离 = %.4f（若用包围盒会得到 0.0）' % d_ok)
    assert d_ok > 1.0

    # 2) 矩形规范化：反向端点必须给出同样结果
    a = seg_rect_dist(10.0, 5.0, 10.0, 5.0, 0.0, 0.0, 4.0, 4.0)
    b = seg_rect_dist(10.0, 5.0, 10.0, 5.0, 4.0, 4.0, 0.0, 0.0)
    print('矩形规范化前后 = %.4f / %.4f（应为 sqrt(6^2+1^2)=%.4f）'
          % (a, b, math.hypot(6.0, 1.0)))
    assert abs(a - b) < 1e-9 and abs(a - math.hypot(6.0, 1.0)) < 1e-9

    # 3) 过孔三条约束取最严
    print('via_need(φ0.5/0.25, 0.10/0.25) = %.4f（应为 0.375）'
          % via_need(0.25, 0.25, 0.10, 0.25))
    assert abs(via_need(0.25, 0.25, 0.10, 0.25) - 0.375) < 1e-9

    # 4) 线段相交 / 圆
    assert seg_seg_dist(((0, 0), (10, 10)), ((0, 10), (10, 0))) == 0.0
    # 线段 (0,0)-(10,0) 到圆心 (5,5)、半径 2 的**圆边**距离 = 5 - 2 = 3
    d_sc = seg_circle_dist(0, 0, 10, 0, 5, 5, 2)
    print('线段到圆边距离 = %.4f（应为 3.0）' % d_sc)
    assert abs(d_sc - 3.0) < 1e-9
    # 线段穿过圆 → 圆边距离为负
    assert seg_circle_dist(0, 0, 10, 0, 5, 0, 2) < 0
    print('全部自检通过')
