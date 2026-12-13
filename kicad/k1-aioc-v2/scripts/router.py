#!/usr/bin/python3
"""Small grid maze router for the AIOC v2 additions (pcbnew, 2 layers, 45-degree moves).
Routes the listed nets on a 0.05 mm grid with design-rule clearance, then the result is checked with KiCad's DRC."""
import pcbnew, sys, heapq, math
import numpy as np
mm = pcbnew.ToMM; MM = pcbnew.FromMM
RES = 0.05; X0, Y0, X1, Y1 = 102.0, 38.5, 126.0, 113.0
W = int(round((X1 - X0) / RES)) + 1; H = int(round((Y1 - Y0) / RES)) + 1
CLR = 0.2; EDGE = 0.3; VIA_D = 0.6; VIA_DRILL = 0.3
LAYERS = [pcbnew.F_Cu, pcbnew.B_Cu]
OUTLINE = [(103.5, 40), (119.5, 40), (119.5, 89), (121.75, 91.25), (124.5, 91.25), (124.5, 111.5), (103.5, 111.5)]
BARRIER = (103.0, 55.6, 120.0, 59.4)

def gx(x): return int(round((x - X0) / RES))
def gy(y): return int(round((y - Y0) / RES))

class Shape:
    def __init__(s, kind, layers, net, a, tag=None): s.kind, s.layers, s.net, s.a, s.tag = kind, layers, net, a, tag

def window(x0, y0, x1, y1, r):
    ix0 = max(gx(x0 - r) - 1, 0); ix1 = min(gx(x1 + r) + 1, W - 1); iy0 = max(gy(y0 - r) - 1, 0); iy1 = min(gy(y1 + r) + 1, H - 1)
    if ix1 < ix0 or iy1 < iy0: return None
    xs = X0 + np.arange(ix0, ix1 + 1) * RES; ys = Y0 + np.arange(iy0, iy1 + 1) * RES
    return ix0, ix1, iy0, iy1, xs[None, :], ys[:, None]

def mark(mask, sh, r):
    """mark cells whose distance to the shape is < r"""
    if sh.kind == 'rect':
        x0, y0, x1, y1 = sh.a; w = window(x0, y0, x1, y1, r)
        if not w: return
        ix0, ix1, iy0, iy1, xs, ys = w
        dx = np.maximum(np.maximum(x0 - xs, xs - x1), 0); dy = np.maximum(np.maximum(y0 - ys, ys - y1), 0)
        d = np.sqrt(dx * dx + dy * dy)
    elif sh.kind == 'seg':
        ax, ay, bx, by, hw = sh.a; w = window(min(ax, bx), min(ay, by), max(ax, bx), max(ay, by), r + hw)
        if not w: return
        ix0, ix1, iy0, iy1, xs, ys = w
        vx, vy = bx - ax, by - ay; L2 = vx * vx + vy * vy
        if L2 == 0: t = 0 * xs + 0 * ys
        else: t = np.clip(((xs - ax) * vx + (ys - ay) * vy) / L2, 0, 1)
        d = np.sqrt((xs - (ax + t * vx)) ** 2 + (ys - (ay + t * vy)) ** 2) - hw
    elif sh.kind == 'circ':
        cx, cy, rad = sh.a; w = window(cx, cy, cx, cy, r + rad)
        if not w: return
        ix0, ix1, iy0, iy1, xs, ys = w
        d = np.sqrt((xs - cx) ** 2 + (ys - cy) ** 2) - rad
    mask[iy0:iy1 + 1, ix0:ix1 + 1] |= (d < r - 1e-6)

def collect(b):
    shapes = []
    for f in b.GetFootprints():
        for p in f.Pads():
            bb = p.GetBoundingBox(); rect = (mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom()))
            ls = [l for l in LAYERS if p.IsOnLayer(l)]
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH or not ls:
                ls = LAYERS; rect = (rect[0] - 0.1, rect[1] - 0.1, rect[2] + 0.1, rect[3] + 0.1)
            shapes.append(Shape('rect', ls, p.GetNetname(), rect, tag=(f.GetReference(), p.GetNumber())))
    for t in b.GetTracks():
        s, e = t.GetStart(), t.GetEnd()
        if t.GetClass() == "PCB_VIA": shapes.append(Shape('circ', LAYERS, t.GetNetname(), (mm(s.x), mm(s.y), mm(t.GetWidth()) / 2)))
        else: shapes.append(Shape('seg', [t.GetLayer()], t.GetNetname(), (mm(s.x), mm(s.y), mm(e.x), mm(e.y), mm(t.GetWidth()) / 2)))
    for i in range(b.GetAreaCount()):
        z = b.GetArea(i)
        bb = z.GetBoundingBox()
        if z.GetIsRuleArea() or z.GetNetname() == "/GNDU" or (z.GetNetname() == "GND" and mm(bb.GetWidth()) > 10): continue
        shapes.append(Shape('rect', [l for l in LAYERS if z.IsOnLayer(l)], z.GetNetname(), (mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom())), tag=('ZONE', z.GetNetname())))
    return shapes

def static_block(r):
    """board edge and isolation barrier"""
    m = np.zeros((H, W), bool)
    from matplotlib.path import Path
    xs = X0 + np.arange(W) * RES; ys = Y0 + np.arange(H) * RES
    XX, YY = np.meshgrid(xs, ys)
    inside = Path(OUTLINE).contains_points(np.c_[XX.ravel(), YY.ravel()]).reshape(H, W)
    m |= ~inside
    n = len(OUTLINE)
    for i in range(n):
        a, c = OUTLINE[i], OUTLINE[(i + 1) % n]
        mark(m, Shape('seg', LAYERS, '', (a[0], a[1], c[0], c[1], 0.0)), r)
    mark(m, Shape('rect', LAYERS, '', BARRIER), r)
    return m

class Router:
    def __init__(s, b):
        s.b = b; s.shapes = collect(b); s.log = []
    def masks(s, net, hw, clr):
        blk = []
        st = static_block(max(EDGE, clr) + hw)
        for li, l in enumerate(LAYERS):
            m = st.copy()
            for sh in s.shapes:
                if sh.net != net and l in sh.layers: mark(m, sh, clr + hw)
            blk.append(m)
        # via: needs room on both layers
        stv = static_block(max(EDGE, clr) + VIA_D / 2); vb = stv.copy()
        for sh in s.shapes:
            if sh.net != net: mark(vb, sh, clr + VIA_D / 2)
            elif sh.kind == 'rect' and sh.tag and sh.tag[0] != 'ZONE': mark(vb, sh, 0.05)   # no via-in-pad
            elif sh.kind == 'circ': mark(vb, sh, 0.6)   # hole-to-hole spacing for same-net vias
        return blk, vb
    def own(s, tags_or_shapes):
        ms = [np.zeros((H, W), bool) for _ in LAYERS]
        for sh in tags_or_shapes:
            for li, l in enumerate(LAYERS):
                if l in sh.layers: mark(ms[li], sh, 0.026 if sh.kind != 'rect' else -0.05 + 0.0)
        return ms
    def pad(s, ref, num):
        r = [sh for sh in s.shapes if sh.tag == (ref, num)]
        assert r, (ref, num); return r[0]
    def route(s, net, pads, width, clr=CLR, via_cost=6.0, bcost=1.0, extra_targets=(), seed_all=False):
        """pads: list of (ref, pad) ; first one seeds the tree, others are connected one by one"""
        hw = width / 2
        tree = [s.pad(*pads[0])] + [sh for sh in s.shapes if sh.tag in extra_targets]
        if seed_all: tree = [sh for sh in s.shapes if sh.net == net and sh.tag not in pads[1:]]
        for pd in pads[1:]:
            blk, vb = s.masks(net, hw, clr)
            src = s.pad(*pd)
            # shrink pad rects a little so that the track end lies well inside the pad
            def inner(sh):
                if sh.kind != 'rect': return sh
                x0, y0, x1, y1 = sh.a; d = min(0.15, (x1 - x0) / 2 - 0.01, (y1 - y0) / 2 - 0.01)
                return Shape('rect', sh.layers, sh.net, (x0 + d, y0 + d, x1 - d, y1 - d), sh.tag)
            smask = [np.zeros((H, W), bool) for _ in LAYERS]; tmask = [np.zeros((H, W), bool) for _ in LAYERS]
            for li, l in enumerate(LAYERS):
                if l in src.layers: mark(smask[li], inner(src), 0.03)
                for sh in tree:
                    if l in sh.layers: mark(tmask[li], inner(sh), 0.03)
            path = s.dijkstra(blk, vb, smask, tmask, via_cost, bcost)
            if path is None:
                s.log.append("FAILED %s %s" % (net, pd)); print("FAILED", net, pd); tree.append(src); continue
            new = s.emit(net, path, width)
            tree += new + [src]
            s.shapes += new
        return True
    def dijkstra(s, blk, vb, smask, tmask, via_cost, bcost):
        INF = 1e18; dist = [np.full((H, W), INF) for _ in LAYERS]; prev = {}
        pq = []
        for li in range(2):
            ys, xs = np.nonzero(smask[li])
            for y, x in zip(ys.tolist(), xs.tolist()):
                dist[li][y, x] = 0; pq.append((0.0, li, y, x))
        heapq.heapify(pq)
        mv = [(1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142)]
        vc = via_cost / RES; lc = [1.0, bcost]
        b0, b1 = blk; end = None
        while pq:
            d, li, y, x = heapq.heappop(pq)
            if d > dist[li][y, x]: continue
            if tmask[li][y, x]: end = (li, y, x); break
            bl = blk[li]; dl = dist[li]; c = lc[li]
            for dx, dy, w in mv:
                nx, ny = x + dx, y + dy
                if nx < 0 or ny < 0 or nx >= W or ny >= H or bl[ny, nx]: continue
                if dx and dy and (bl[y, nx] or bl[ny, x]): continue
                nd = d + w * c
                if nd < dl[ny, nx]: dl[ny, nx] = nd; prev[(li, ny, nx)] = (li, y, x); heapq.heappush(pq, (nd, li, ny, nx))
            ol = 1 - li
            if not vb[y, x] and not blk[ol][y, x]:
                nd = d + vc
                if nd < dist[ol][y, x]: dist[ol][y, x] = nd; prev[(ol, y, x)] = (li, y, x); heapq.heappush(pq, (nd, ol, y, x))
        if end is None: return None
        path = [end]
        while path[-1] in prev: path.append(prev[path[-1]])
        return path[::-1]
    def emit(s, net, path, width):
        b = s.b; ni = b.FindNet(net); new = []
        def P(x, y): return pcbnew.VECTOR2I(MM(X0 + x * RES), MM(Y0 + y * RES))
        i = 0; n = len(path)
        while i < n - 1:
            li, y, x = path[i]; lj, y2, x2 = path[i + 1]
            if lj != li:
                v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetWidth(MM(VIA_D)); v.SetDrill(MM(VIA_DRILL)); v.SetNet(ni); v.SetViaType(pcbnew.VIATYPE_THROUGH)
                v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); b.Add(v)
                new.append(Shape('circ', LAYERS, net, (X0 + x * RES, Y0 + y * RES, VIA_D / 2))); i += 1; continue
            d = (x2 - x, y2 - y); j = i + 1
            while j < n - 1 and path[j + 1][0] == li and (path[j + 1][2] - path[j][2], path[j + 1][1] - path[j][1]) == d: j += 1
            _, ye, xe = path[j]
            t = pcbnew.PCB_TRACK(b); t.SetStart(P(x, y)); t.SetEnd(P(xe, ye)); t.SetWidth(MM(width)); t.SetLayer(LAYERS[li]); t.SetNet(ni); b.Add(t)
            new.append(Shape('seg', [LAYERS[li]], net, (X0 + x * RES, Y0 + y * RES, X0 + xe * RES, Y0 + ye * RES, width / 2)))
            i = j
        return new
    def via(s, net, x, y):
        b = s.b; v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); v.SetWidth(MM(VIA_D)); v.SetDrill(MM(VIA_DRILL))
        v.SetNet(b.FindNet(net)); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); b.Add(v)
        s.shapes.append(Shape('circ', LAYERS, net, (x, y, VIA_D / 2)))
