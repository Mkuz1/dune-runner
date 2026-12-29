# truck.py — the Dune Runner 6x6, modelled from Mohamad's five-view reference
# sheet. Game coordinates: +Y up, +Z forward,
# origin on the ground. Numbers were measured off the sheet: the side view is
# 186 px/m, the front and rear views 188 px/m at the sheet's 2000 px width.
import math
import numpy as np
from mathutils import Matrix, Vector
from p6lib import *

R, TW = 0.47, 0.318                       # 37" tyre
AF, AM, AR, TRACK = 1.80, -1.20, -2.35, 0.88   # keep in step with CAR in vehicle.js
CABR, BEDF, BEDR = -0.855, -0.868, -3.04
AW, AY, AH = 0.565, 0.60, 0.515           # wheel-arch opening: half width, centre, height
SILL = 0.62
import os
LITE = os.environ.get("TRUCK_LITE") == "1"     # phones and tablets: same truck, fewer triangles

# small radii are invisible at driving distance: spend triangles only on big soft shapes
_rbox = Part.rbox
def rbox(self, key, c, size, r=0.02, rot=(0, 0, 0)):
    return self.box(key, c, size, rot) if r <= (.03 if LITE else .008) else _rbox(self, key, c, size, r, rot)
Part.rbox = rbox
cos, sin, pi = math.cos, math.sin, math.pi

def sstep(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0); return t * t * (3 - 2 * t)
def curve(pts):
    """Smooth monotone interpolation through (x, y) points."""
    pts = sorted(pts); X = [p[0] for p in pts]; Y = [p[1] for p in pts]; n = len(X)
    d = [(Y[i + 1] - Y[i]) / (X[i + 1] - X[i]) for i in range(n - 1)]
    m = [d[0]] + [0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i]) for i in range(1, n - 1)] + [d[-1]]
    def f(x):
        x = min(max(x, X[0]), X[-1]); i = max(0, min(n - 2, sum(1 for v in X if v <= x) - 1))
        h = X[i + 1] - X[i]; t = (x - X[i]) / h
        return ((1 + 2 * t) * (1 - t) ** 2 * Y[i] + t * (1 - t) ** 2 * h * m[i] + t * t * (3 - 2 * t) * Y[i + 1] + t * t * (t - 1) * h * m[i + 1])
    return f
def lin(a, b, n): return [a + (b - a) * i / (n - 1) for i in range(n)]

def pipe(P, key, pts, r, segs=10, bend=0.0, nb=5):
    """A tube through points, optionally with rounded bends."""
    if LITE: segs = max(5, segs // 2 + 1); nb = 2
    pts = [np.array(p, float) for p in pts]
    if bend:
        q = [pts[0]]
        for i in range(1, len(pts) - 1):
            a, b = pts[i - 1] - pts[i], pts[i + 1] - pts[i]; la, lb = np.linalg.norm(a), np.linalg.norm(b)
            d = min(bend, la * .48, lb * .48); A, B = pts[i] + a / la * d, pts[i] + b / lb * d
            q += [(1 - t) ** 2 * A + 2 * t * (1 - t) * pts[i] + t * t * B for t in lin(0, 1, nb + 1)]
        pts = q + [pts[-1]]
    rows = []; u = None
    for i, p in enumerate(pts):
        t = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; t = t / np.linalg.norm(t)
        if u is None: u = np.cross(t, [0, 0, 1.0] if abs(t[2]) < .9 else [0, 1.0, 0])
        u = u - t * np.dot(u, t); u /= np.linalg.norm(u); v = np.cross(t, u)
        rad = r[i] if isinstance(r, (list, tuple)) else r
        rows.append([tuple(p + rad * (cos(2 * pi * k / segs) * u + sin(2 * pi * k / segs) * v)) for k in range(segs)])
    P.grid(rows, key)

# ---- surface definitions ----
# flank: half width of the body at height y, from sill to roof
SX = curve([(0.60, .915), (.70, .938), (.82, .953), (.955, .957), (.975, .965), (1.12, .966), (1.26, .958), (1.34, .943), (1.395, .918),
            (1.44, .886), (1.50, .862), (1.62, .822), (1.75, .778), (1.88, .733), (1.98, .698)])
# bed flank: carries the shoulder a little higher
BX = curve([(0.60, .915), (.70, .938), (.82, .953), (.955, .957), (.975, .965), (1.12, .966), (1.30, .961), (1.42, .946), (1.48, .930), (1.515, .905)])
HOOD = curve([(1.0, 1.497), (1.25, 1.492), (1.76, 1.472), (2.147, 1.442), (2.40, 1.392), (2.50, 1.350), (2.55, 1.322)])
NZ = 2.55
def fz(x): return NZ - 0.15 * (min(abs(x), .95) / .93) ** 2.6            # nose, swept back at the corners
def yaw(x):
    e = .01; return -math.atan((fz(abs(x) + e) - fz(abs(x) - e)) / (2 * e)) * (1 if x > 0 else -1)

def arch_poly(az, w=AW, h=AH, n=22):
    return [(az + w, 0.2)] + [(az + w * cos(pi * k / n), AY + h * sin(pi * k / n)) for k in range(n + 1)] + [(az - w, 0.2)]
def line(p, q, w=0.0065):
    p, q = np.array(p, float), np.array(q, float); d = (q - p) / np.linalg.norm(q - p); n = np.array([-d[1], d[0]]) * w / 2; e = d * w * .4
    return [tuple(p - n - e), tuple(q - n + e), tuple(q + n + e), tuple(p + n - e)]
def seams(view, pts, w=0.0065, key="grille"): return [(view, line(pts[i], pts[i + 1], w), key) for i in range(len(pts) - 1)]

ARCHES = [("side", arch_poly(a), None) for a in (AF, AM, AR)] + [("side", [(AR + .3, .2), (AM - .3, .2), (AM - .3, .93), (AR + .3, .93)], None)]
W_FRONT = round_poly([(.885, 1.452), (.185, 1.452), (.185, 1.868), (.560, 1.868)], .045)
W_REAR = round_poly([(.030, 1.458), (-.625, 1.458), (-.625, 1.872), (.030, 1.872)], .05)
W_BAND = round_poly([(.965, 1.425), (-.655, 1.432), (-.655, 1.900), (.560, 1.900)], .06)
SCREEN = round_poly([(-.790, 1.512), (.790, 1.512), (.655, 1.892), (-.655, 1.892)], .05)
SCREEN_B = round_poly([(-.835, 1.46), (.835, 1.46), (.690, 1.925), (-.690, 1.925)], .05)

# baked occlusion and road dust, as vertex colour
def grime(p, n):
    x, y, z = float(p[0]), float(p[1]), float(p[2])
    low = min(max((1.02 - y) / 0.50, 0.0), 1.0)
    d = min(math.hypot(z - a, y - R) for a in (AF, AM, AR)); well = min(max((0.70 - d) / 0.28, 0.0), 1.0)
    ao = 1.0 - 0.32 * well - 0.10 * low
    if n[1] < -0.4: ao *= 0.6
    # mud thrown back by each wheel, like the splashes behind the arches on the sheet
    spl = max(math.exp(-(((z - (a - .72)) / .22) ** 2)) for a in (AF, AR)) * max(0, 1.0 - max(y - .62, 0) / .30)
    dust = min(1.0, low ** 1.6 * 0.5 + spl * .55)
    return (ao * (1 - .16 * dust), ao * (1 - .23 * dust), ao * (1 - .36 * dust))

outside = lambda p: np.array([p[0], (p[1] - 1.0) * .8, 0.0])

# ======================= CAB (doors, pillars, screen, roof in one skin) =======================
cab = Part("p6_cab")
YE = curve([(-.855, 1.905), (-.80, 1.925), (-.55, 1.945), (0, 1.952), (.36, 1.940), (.50, 1.915), (.58, 1.872), (.70, 1.775), (1.09, 1.452)])
BOW = curve([(-.2, 0), (.2, .02), (.55, .10), (1.09, .165)])
CROWN = curve([(-.855, .050), (.4, .048), (.7, .012), (1.09, .012)])
LOW = [.62, .66, .73, .82, .955, .975, 1.03, 1.12, 1.21, 1.28, 1.335, 1.375, 1.405]
def cab_row(z):
    ye = YE(z); r = .060 if ye > 1.6 else .040; yt = max(ye - r, 1.407)
    half = [(SX(y), y, z) for y in LOW] + [(SX(y), y, z) for y in lin(1.405, yt, 9)[1:]]
    x0, w = SX(yt), SX(yt) - r
    half += [(w + r * cos(a), yt + (ye - yt) * sin(a), z + BOW(z) * .10 * sin(a)) for a in lin(0, pi / 2, 6)[1:]]
    for t in lin(1, 0, 8)[1:]:
        k = 1 - t * t
        half.append((w * t, ye + CROWN(z) * k, z + BOW(z) * (.10 + .90 * k)))
    return half + [(-x, y, q) for x, y, q in half[-2::-1]]
Z_CAB = lin(-.855, -.79, 5) + lin(-.72, .30, 13) + lin(.36, .74, 12) + lin(.79, 1.09, 8)
if LITE: Z_CAB = Z_CAB[:5:2] + lin(-.72, .30, 7) + lin(.36, .74, 8) + lin(.79, 1.09, 5)
rows = [cab_row(z) for z in Z_CAB]
glass = [("side", W_FRONT, "glass"), ("side", W_REAR, "glass"), ("front", SCREEN, "glass")]
doors = (seams("side", [(1.02, 1.425), (1.072, 1.36), (1.072, .86)]) + seams("side", [(.128, 1.425), (.128, .685)])
         + seams("side", [(-.700, 1.90), (-.742, 1.60), (-.742, 1.08), (-.66, .95)]) + seams("side", [(1.03, .685), (-.60, .685)]))
cab.panel(rows, "paint", glass + [("side", W_BAND, "trim"), ("front", SCREEN_B, "trim")] + ARCHES + doors
          + [("top", line((s * .632, .42), (s * .632, -.85), .016), "trim") for s in (1, -1)], out=outside)
# inner lining, so you can see into a finished cabin rather than through a shell
hole = [(v, p, None) for v, p, _ in glass] + ARCHES
cab.panel([r[4:-4] for r in rows[::2 if LITE else 1]], "interior", hole, out=outside, offset=-.035, flip=True)

# rear wall with its window
back = lambda x, y: -.855 - .012 * (1 - (x / .9) ** 2)
ys = lin(1.0, 1.955, 14)
rows = [[(min(SX(y) - .004, .90) * u, min(y, 1.905 + .05 * (1 - u * u)), CABR) for u in lin(-1, 1, 15)] for y in ys]
RW = round_poly([(-.70, 1.555), (.70, 1.555), (.60, 1.865), (-.60, 1.865)], .05)
RWB = round_poly([(-.735, 1.525), (.735, 1.525), (.632, 1.892), (-.632, 1.892)], .06)
cab.panel(rows, "paint", [("rear", RW, "glass"), ("rear", RWB, "trim")], out=lambda p: np.array([0, 0, -1.]))
cab.panel(rows, "interior", [("rear", RW, None)], out=lambda p: np.array([0, 0, -1.]), offset=-.03, flip=True)
cab.set_vcol(grime); cab.finalize(smooth_angle=40)

# ======================= FRONT WINGS + BONNET =======================
body = Part("p6_body")
LOWF = LOW
def front_row(z):
    roll = 1 - math.sqrt(max(1 - sstep(NZ - .05, NZ, z) ** 2, 0)); s = sstep(1.75, NZ, z)
    T = HOOD(z) - .036 - .022 * roll; r = .085; yt = T - r
    k = 1 - .034 * sstep(1.9, NZ, z) - .022 * roll
    f = (yt - .62) / (1.405 - .62)
    half = [(SX(.62 + (y - .62)) * k, .62 + (y - .62) * f, z) for y in LOWF]
    w = half[-1][0] - r * .82
    half += [(w + r * .82 * cos(a), yt + r * sin(a), z) for a in lin(0, pi / 2, 7)[1:]]
    for t in (.92, .80, .70, .635, .60, .57, .54, .515, .46, .34, .18, 0):
        bulge = .024 * sstep(.62, .52, t) * sstep(NZ + .02, 2.2, z)       # raised centre with creased edges
        half.append((w * t, T + .024 * (1 - t * t) + bulge, z))
    half = [(x, y, q - (NZ - fz(x)) * s) for x, y, q in half]
    return half + [(-x, y, q) for x, y, q in half[-2::-1]]
rows = [front_row(z) for z in (lin(1.09, 2.0, 7) + lin(2.10, 2.48, 5) + lin(2.50, NZ, 4) if LITE else lin(1.09, 2.0, 15) + lin(2.05, 2.48, 9) + lin(2.50, NZ, 6))]
cowl = [(x, 1.345 - .165 * (x / .83) ** 2) for x in lin(-.83, .83, 13)] + [(.83, 1.0), (-.83, 1.0)]
wings = [("side", [(2.18, .2), (2.8, .2), (2.8, .878), (2.18, .878)], None), ("top", cowl, "trim")]
for s in (1, -1):
    wings += seams("top", [(s * .828, 1.10), (s * .832, 1.8), (s * .820, 2.44)])
body.panel(rows, "paint", ARCHES + wings, out=outside)
# nose panel under the bonnet edge
edge = [p for p in front_row(NZ)]
def nose_top(x):
    e = sorted((p[0], p[1]) for p in edge if p[1] > 1.0); xs = [p[0] for p in e]
    return float(np.interp(x, xs, [p[1] for p in e]))
xm = max(p[0] for p in edge if p[1] > .88)
nx = lin(-1, 1, 25)
rows = []
for v in lin(0, 1, 9):
    rows.append([(u * xm, .878 + (nose_top(u * xm * .999) - .878) * v, fz(u * xm)) for u in nx])
body.panel(rows, "paint", [("front", round_poly([(-.53, .965), (.53, .965), (.53, 1.31), (-.53, 1.31)], .06), "grille")], out=lambda p: np.array([0, 0, 1.]))
body.panel([[(u * xm, .878, fz(u * xm) - .30 * v) for u in nx] for v in (0, 1)], "trim", out=lambda p: np.array([0, -1., 0]))

# ======================= BED =======================
YB = [.64, .68, .75, .84, .955, .975, 1.03, 1.12, 1.22, 1.31, 1.38, 1.44, 1.48, 1.505, 1.515]
def bed_side(z, s):
    roll = 1 - math.sqrt(max(1 - sstep(BEDR + .05, BEDR, z) ** 2, 0)) if z < BEDR + .05 else 0
    return [(s * (BX(y) - .045 * roll), y, z) for y in YB]
for s in (1, -1):
    rows = [bed_side(z, s) for z in lin(BEDF, BEDR + .06, 8 if LITE else 24) + lin(BEDR + .045, BEDR, 3 if LITE else 6)]
    body.panel(rows[::3] + [rows[-1]], "paint", ARCHES, out=lambda p: np.array([p[0], 0, 0]), offset=-.012)     # backing
    body.panel(rows, "paint", ARCHES + seams("side", [(-2.93, .92), (-2.93, .64)], .005), out=lambda p: np.array([p[0], 0, 0]))
    # rail cap, inner wall, front return
    body.rbox("trim", (s * .868, 1.519, (BEDF + BEDR) / 2 - .002), (.098, .022, BEDF - BEDR - .012), r=.009)
    body.box("trim", (s * .815, 1.31, (BEDF + BEDR) / 2), (.02, .41, BEDF - BEDR - .04))
# tailgate: pressed panel, two shut lines
def gate(x, y):
    a = min(sstep(.79, .755, abs(x)), sstep(.915, .935, y), sstep(1.295, 1.275, y))
    g = sum(math.exp(-((y - v) / .010) ** 2) for v in (1.215, 1.115, 1.01)) * sstep(.75, .72, abs(x))
    return BEDR + .012 * a - .006 * min(g, 1)
xs = sorted(set(lin(-.905, .905, 13) + [s * v for s in (1, -1) for v in (.70, .725, .75, .765, .78, .795)]))
yy = sorted(set(lin(.64, 1.50, 14) + [.915, .925, .935, 1.275, 1.285, 1.295] + [v + d for v in (1.215, 1.115, 1.01) for d in (-.018, -.009, 0, .009, .018)]))
rows = [[(min(BX(y) - .045, 9) / .905 * x if abs(x) > .9 else x, y, gate(x, y)) for x in xs] for y in yy]
body.panel(rows, "paint", seams("rear", [(.812, .78), (.812, 1.51)]) + seams("rear", [(-.812, .78), (-.812, 1.51)])
           + seams("rear", [(-.812, .78), (.812, .78)]), out=lambda p: np.array([0, 0, -1.]))
body.box("paint", (0, 1.07, BEDR + .030), (1.74, .84, .01))
body.rbox("paint", (0, 1.500, BEDR + .024), (1.78, .034, .05), r=.015)
body.box("trim", (0, 1.31, BEDR + .055), (1.62, .40, .02))
body.box("paint", (0, 1.22, BEDF - .008), (1.80, .60, .012)); body.box("trim", (0, 1.31, BEDF - .024), (1.62, .42, .02))
body.set_vcol(grime); body.finalize(smooth_angle=40)

# ======================= WHEEL =======================
wh = Part("p6_wheel")
RIM = .236
wh.lathe("rubber", [(RIM - .004, -.120), (.262, -.146), (.33, -.160), (.395, -.158), (.434, -.146), (.452, -.120), (.456, 0),
                    (.452, .120), (.434, .146), (.395, .158), (.33, .160), (.262, .146), (RIM - .004, .120)], segs=44)
for sx in (1, -1):                                               # raised rings on the sidewall
    for r0 in ((.300, .372) if sx > 0 and not LITE else ()): wh.lathe("rubber", [(r0 - .004, sx * .155), (r0, sx * .1655), (r0 + .004, sx * .155)], segs=36)
def block(pts, r1, drop=None):
    """Tread block: polygon of (angle, axial x) from the carcass out to r1."""
    n = len(pts); b0 = len(wh.faces)
    P3 = lambda a, x, r: wh._v((x, r * cos(a), r * sin(a)))
    ca = sum(p[0] for p in pts) / n; cx = sum(p[1] for p in pts) / n
    top = [P3(ca + (a - ca) * .90, cx + (x - cx) * .92, r1 - (drop(x) if drop else 0)) for a, x in pts]
    bot = [P3(a, x, .444 - (drop(x) if drop else 0)) for a, x in pts]
    wh._face(top, "rubber")
    for i in range(n): j = (i + 1) % n; wh._face([bot[i], bot[j], top[j], top[i]], "rubber")
    wh._face(bot[::-1], "rubber"); wh._end_closed(b0)
NP = 18 if LITE else 22; pt = 2 * pi / NP
for i in range(NP):
    for s in (1, -1):
        a = (i + (.5 if s < 0 else 0)) * pt
        block([(a - s * .30 * pt, s * .004), (a + s * .12 * pt, s * .004), (a + s * .42 * pt, s * .052), (a + s * .30 * pt, s * .068), (a - s * .06 * pt, s * .062)], R)
        block([(a + s * .50 * pt, s * .060), (a + s * .86 * pt, s * .066), (a + s * .98 * pt, s * .104), (a + s * .66 * pt, s * .112), (a + s * .52 * pt, s * .090)], R)
        # shoulder lug that wraps down on to the sidewall, long and short alternating
        for q, (o, wd, end) in enumerate(((.02, .36, .385), (.52, .34, .408)) if not LITE else ((.02, .5, .392),) if s > 0 else ()):
            b0 = len(wh.faces); aa = a + s * o * pt; rows = []
            for r_, x_, t_ in ((R - .001, .108, 1), (R - .006, .150, 1), (.440, .1655, .95), (end, .1690, .85)):
                h = wd * pt * t_ * .5; ri, xi = (r_ - .030, x_) if r_ > .455 else (r_ - .004, x_ - .022)
                rows.append([(s * x_, r_ * cos(aa - h), r_ * sin(aa - h)), (s * x_, r_ * cos(aa + h), r_ * sin(aa + h)),
                             (s * xi, ri * cos(aa + h * 1.1), ri * sin(aa + h * 1.1)), (s * xi, ri * cos(aa - h * 1.1), ri * sin(aa - h * 1.1))])
            wh.grid(rows, "rubber")
# rim: rolled lip, deep barrel, six tapered spokes, hub
wh.lathe("gunmetal", [(RIM - .010, .118), (RIM + .006, .132), (RIM + .010, .142), (RIM + .002, .149), (RIM - .014, .145), (RIM - .026, .120), (RIM - .034, .060), (RIM - .034, -.12), (RIM, -.12)], segs=40)
wh.cyl("chassis", (-.075, 0, 0), RIM - .03, RIM - .03, .03, segs=28)
wh.cyl("metal", (-.02, 0, 0), .165, .165, .024, segs=28)                  # brake disc behind the spokes
wh.rbox("chassis", (.0, .12, .06), (.07, .07, .12), r=.015)
for i in range(6):
    M = Matrix.Rotation(2 * pi * i / 6, 4, 'X'); rows = []
    for r_, w0, x_, th in ((.040, .030, .112, .045), (.085, .030, .116, .045), (.150, .030, .106, .040), (.198, .036, .104, .040), (.216, .046, .112, .045)):
        c = [(x_ - th, -w0 - .004), (x_ - .010, -w0 - .002), (x_, -w0 + .009), (x_ - .003, 0), (x_, w0 - .009), (x_ - .010, w0 + .002), (x_ - th, w0 + .004)]
        rows.append([tuple(M @ Vector((x, r_, z))) for x, z in c])
    wh.grid(rows, "gunmetal")
wh.cyl("gunmetal", (.095, 0, 0), .078, .070, .060, segs=24)
wh.cyl("gunmetal", (.132, 0, 0), .036, .030, .022, segs=18); wh.cyl("silver", (.1445, 0, 0), .014, .012, .006, segs=12)
for i in range(6):
    a = 2 * pi * i / 6 + pi / 6; wh.cyl("gold", (.128, .054 * cos(a), .054 * sin(a)), .0105, .009, .020, segs=6)
wh.finalize(smooth_angle=38)

# ======================= DETAIL =======================
D = Part("p6_detail")
def slab(key, x0, x1, y0, y1, o0, o1, s=1, n=7, b=.006):
    """A bar lying on the swept nose, standing o0..o1 proud of it."""
    rows = []
    for i, x in enumerate(lin(x0, x1, n)):
        z = fz(x); e = b * .8 if i in (0, n - 1) else 0
        rows.append([(s * x, y0 + e, z + o0), (s * x, y0 + e, z + o1 - b), (s * x, y0 + b + e, z + o1 - e), (s * x, y1 - b - e, z + o1 - e), (s * x, y1 - e, z + o1 - b), (s * x, y1 - e, z + o0)])
    D.grid(rows, key)

# ---- grille: thick rounded frame, broad centre bar, slats and ribs ----
GO = [(-.567, .932), (.567, .932), (.567, 1.338), (-.567, 1.338)]; o = round_poly(GO, .085, 6)
inn = round_poly([(-.492, .992), (.492, .992), (.492, 1.283), (-.492, 1.283)], .045, 6); m = len(o); rows = []
def ring(P2, dz, k=1.0): return [(x * k, 1.135 + (y - 1.135) * k, fz(x) + dz) for x, y in P2]
_b = len(D.faces)
D.grid(list(map(list, zip(*[ring(o, -.02), ring(o, .030), ring(o, .044, .985), ring(inn, .050, 1.02), ring(inn, .040), ring(inn, -.005)]))) + [[r_[0] for r_ in [ring(o, -.02), ring(o, .030), ring(o, .044, .985), ring(inn, .050, 1.02), ring(inn, .040), ring(inn, -.005)]]],
       "trim", closed_u=False, cap_start=False, cap_end=False)
D.faces[_b:] = [(f_[0][::-1], f_[1]) for f_ in D.faces[_b:]]
slab("trim", -.497, .497, 1.108, 1.190, 0, .040, b=.012)
for y in (1.032, 1.072, 1.215, 1.250): slab("trim", -.495, .495, y - .006, y + .006, 0, .026, b=.004)
for i in range(7):
    x = (i - 3) * .142
    for y0, y1 in ((.995, 1.108), (1.19, 1.282)): D.rbox("trim", (x, (y0 + y1) / 2, fz(x) + .010), (.012, y1 - y0, .02), r=.004)

# ---- stacked twin headlights with amber light guides ----
for s in (1, -1):
    for y0, y1, up in ((1.182, 1.312, 1), (.998, 1.130, 0)):
        slab("grille", .560, .890, y0, y1, -.02, .006, s)
        ya, yb = (y1 - .021, y1 - .005) if up else (y0 + .005, y0 + .021)
        slab("lampDrl", .566, .886, ya, yb, 0, .013, s, b=.004)
        slab("lampDrl", .868, .886, y0 + .006, y1 - .006, 0, .013, s, n=3, b=.004)
        yc = (y0 + y1) / 2 + (-.008 if up else .008)
        for x in (.662, .790):
            q = (0, yaw(s * x), 0); z = fz(x)
            D.rbox("silver", (s * x, yc, z + .010), (.112, .080, .016), r=.0085, rot=q)
            D.rbox("grille", (s * x, yc, z + .014), (.094, .064, .016), r=.007, rot=q)
            D.rbox("chrome", (s * x, yc, z + .0165), (.074, .048, .016), r=.0085, rot=q)
            D.rbox("lampWhite", (s * x, yc, z + .019), (.044, .026, .016), r=.0085, rot=q)
    slab("paint", .560, .905, 1.134, 1.178, -.01, .012, s)

# ---- plate bumper with swept wings ----
def plate(key, st, flip=1):
    D.grid([[(x, y, z) for y, z in sec] for x, sec in st], key)
def bsec(x):
    a = abs(x); f = 2.725 - max(0, a - .50) * .60; bt = .562 + max(0, a - .50) * .30; tp = .893 - max(0, a - .93) * .35
    return [(tp, f - .30), (tp, f - .055), (tp - .022, f - .012), (.70 + (bt - .562) * .5, f), (bt + .012, f - .055), (bt, f - .085), (bt, f - .30)]
plate("metal", [(x, bsec(x)) for x in (-1.035, -.965, -.50, 0, .50, .965, 1.035)]); bz = lambda x: 2.725 - max(0, abs(x) - .5) * .6
for s in (1, -1):
    q = (0, s * .54, 0); x = .635
    D.cyl("trim", (s * x, .748, bz(x) + .000), .066, .066, .03, segs=22, axis='Z', rot=Matrix.Rotation(s * .54, 4, 'Y'))
    Q = Matrix.Rotation(s * .54, 4, 'Y'); at = lambda d, dx=0, dy=0: tuple(np.array([s * x, .748 + dy, bz(x)]) + np.array([s * sin(.54) * d + cos(.54) * dx, 0, cos(.54) * d - s * sin(.54) * dx]))
    D.cyl("gold", at(.012), .056, .054, .014, segs=22, axis='Z', rot=Q); D.cyl("lampAmber", at(.016), .050, .040, .018, segs=18, axis='Z', rot=Q)
    for k in range(0 if LITE else 5): D.box("gold", at(.0255, (k - 2) * .016), (.003, .066 - abs(k - 2) * .010, .003), (0, s * .54, 0))
    D.rbox("grille", (s * .245, .745, 2.7205), (.118, .092, .012), r=.005)                # winch windows
    # red bow shackles on their tabs
    D.rbox("metal", (s * .40, .690, 2.745), (.030, .100, .085), r=.008)
    pipe(D, "red", [(s * .40 + .046 * sin(a) * (1 if abs(a) > .9 else 1), .628 - .047 * cos(a), 2.758) for a in lin(-2.45, 2.45, 15)], .0125, 8)
    D.cyl("red", (s * .40, .672, 2.758), .011, .011, .105, segs=8); D.cyl("silver", (s * .40 - .062, .672, 2.758), .014, .014, .018, segs=6)
D.rbox("trim", (0, .690, 2.7235), (.200, .048, .008), r=.003)
for x, y in ((-.12, .79), (.12, .79), (-.145, .68), (.145, .68), (-.26, .60), (.26, .60)): D.cyl("gold", (x, y, 2.716), .007, .007, .02, segs=6, axis='Z')
# hoop and its side stays
pipe(D, "metal", [(-.475, .885, 2.60), (-.335, 1.098, 2.690), (.335, 1.098, 2.690), (.475, .885, 2.60)], .0265, 12, bend=.10)
for s in (1, -1): pipe(D, "metal", [(s * .405, 1.000, 2.650), (s * .56, .955, 2.62), (s * .745, .880, 2.47)], .021, 10, bend=.08)
# skid plate: pressed, light grey
D.grid([[(w * u, y, z) for u in lin(-1, 1, 9)] + [(w * u, y + .012, z - .012) for u in lin(1, -1, 9)] for w, y, z in ((.47, .575, 2.64), (.47, .555, 2.60), (.40, .440, 2.46), (.365, .395, 2.34), (.34, .385, 2.05))], "skid")
for x in (-.18, 0, .18): D.rbox("grille", (x, .492, 2.528), (.085, .035, .02), r=.008, rot=(.75, 0, 0))

# ---- wheel-arch flares with pocket bolts, and dark liners ----
def flare(path, s, width=.100, depth=.112, key="trim"):
    prof = [(-.35, -.06), (1.0, -.02), (1.02, .10), (.97, .30), (.80, .62), (.45, .93), (.14, 1.02), (-.20, 1.0)]
    rows = []; n = len(path)
    for i, (z, y) in enumerate(path):
        a, b = np.array(path[max(0, i - 1)]), np.array(path[min(n - 1, i + 1)]); t = b - a; l = np.linalg.norm(t); nz, ny = -t[1] / l, t[0] / l
        if ny < 0 and abs(ny) > .5: nz, ny = -nz, -ny
        base = SX(min(max(y, .62), 1.3))
        rows.append([(s * (base + depth * o_), y + ny * width * w, z + nz * width * w) for o_, w in prof])
    D.grid(rows, key)
    return rows
def ell(az, a0, a1, n): return [(az + AW * cos(a), AY + AH * sin(a)) for a in lin(a0, a1, n)]
aw = math.asin((.955 - AY) / AH)
front_path = ell(AF, .50, pi + .0, 24)
rear_path = [(AM + AW, .62)] + ell(AM, .06, pi - aw, 20) + [(AM - .50, .932), ((AM + AR) / 2, .924), (AR + .50, .932)] + ell(AR, aw, pi - .06, 20) + [(AR - AW, .64)]
rear_path = rear_path[::1]
def bolts(rows, s, every, start):
    for r_ in rows[start::every]:
        p = (np.array(r_[4]) + np.array(r_[5])) / 2; D.cyl("silver", tuple(p), .0095, .0095, .022, segs=8)
for s in (1, -1):
    f = [(z, y) for z, y in front_path][::-1]; bolts(flare(f, s), s, 4, 2)
    bolts(flare(rear_path[::-1], s), s, 5, 3)
    for az in (AF, AM, AR):
        pth = [(az + (AW + .012) * cos(a), AY + (AH + .012) * sin(a)) for a in lin(0, pi, 16)]
        D.panel([[(s * x, y, z) for z, y in pth] for x in (.935, .50)], "chassis", out=lambda p, az=az: np.array([0, AY - p[1], az - p[2]]))
        D.quad("chassis", (s * .50, .62, az - AW), (s * .50, .62, az + AW), (s * .50, 1.12, az + AW * .7), (s * .50, 1.12, az - AW * .7), outward_from=(0, .9, az))

# ---- handles, tow mirrors ----
for s in (1, -1):
    for z in (.300, -.573):
        D.rbox("paint", (s * .957, 1.262, z), (.012, .062, .17), r=.005)
        D.rbox("trim", (s * .981, 1.274, z), (.030, .036, .205), r=.012); D.rbox("trim", (s * .966, 1.274, z + .075), (.03, .050, .05), r=.012)
    zm = .985
    for y, r_ in ((1.555, .017), (1.452, .015)): pipe(D, "trim", [(s * .855, y - .01, zm - .03), (s * 1.02, y, zm)], r_, 8)
    D.rbox("trim", (s * .875, 1.50, zm - .03), (.05, .17, .09), r=.02)
    D.rbox("trim", (s * 1.095, 1.560, zm + .005), (.185, .282, .118), r=.042)
    D.rbox("chrome", (s * 1.095, 1.602, zm - .052), (.150, .150, .010), r=.004); D.rbox("chrome", (s * 1.095, 1.466, zm - .052), (.150, .072, .010), r=.004)
    D.rbox("lampWhite", (s * 1.172, 1.505, zm + .040), (.034, .050, .055), r=.012)

# ---- running boards ----
for s in (1, -1):
    pipe(D, "metal", [(s * .90, .585, 1.13), (s * 1.005, .572, 1.03), (s * 1.005, .572, -.52), (s * .90, .585, -.62)], .031, 12, bend=.09)
    D.box("metal", (s * .925, .585, .255), (.13, .016, 1.45))
    for i in range(14): D.box("trim", (s * .935, .595, .90 - i * .10), (.09, .006, .035))
    for z in (.85, .25, -.35): D.box("chassis", (s * .74, .590, z), (.42, .04, .05))
    D.box("trim", (s * .885, .625, .24), (.05, .03, 1.62))

# ---- snorkel up the right-hand pillar ----
X = -1
pipe(D, "trim", [(X * .945, 1.300, 1.50), (X * .958, 1.335, 1.36), (X * .945, 1.42, 1.18), (X * .800, 1.850, .690), (X * .790, 1.950, .665)], .052, 14)
D.cyl("trim", (X * .790, 1.925, .665), .058, .058, .05, segs=16, axis='Y')
D.rbox("trim", (X * .790, 2.005, .690), (.150, .105, .150), r=.030); D.rbox("grille", (X * .790, 2.008, .766), (.120, .078, .012), r=.005)
for i in range(4): D.box("trim", (X * .790, 1.980 + i * .019, .772), (.118, .006, .006))
for i in range(4): D.box("trim", (X * .790 - .045 + i * .030, 2.008, .772), (.006, .076, .006))

# ---- wipers, cowl ----
for s, x0 in ((1, -.10), (1, .62)):
    ang = lin(0, 1, 6); P3 = lambda x: (x, 1.512 + .012 * (1 - (x / .8) ** 2), 1.045 + .165 * (1 - (x / .80) ** 2) + .020)
    pipe(D, "grille", [(P3(x0 - .54 * t)[0], P3(x0 - .54 * t)[1] + .030 * sin(pi * t) * .5, P3(x0 - .54 * t)[2] - .010 * sin(pi * t)) for t in ang], .0075, 6)
    D.cyl("grille", (x0, 1.500, P3(x0)[2] + .012), .018, .018, .03, segs=10, axis='Y')

# ---- roof rack and light bar ----
ry = lambda x: 1.952 + .048 * (1 - (x / .70) ** 2)
RX, Z0, Z1 = .565, .500, -.735
def loop(y, r_): pipe(D, "trim", [(0, y, Z0), (RX, y, Z0), (RX, y, Z1), (-RX, y, Z1), (-RX, y, Z0), (0, y, Z0)], r_, 8, bend=.07, nb=4)
loop(2.062, .015); loop(2.120, .014)
for z in (.40, .16, -.10, -.36, -.62): D.rbox("trim", (0, 2.060, z), (1.12, .018, .040), r=.006)
for s in (1, -1):
    for z in (.36, -.10, -.56):
        D.rbox("trim", (s * .585, 2.020, z), (.030, .100, .075), r=.008); D.rbox("trim", (s * .610, 1.982, z), (.070, .022, .095), r=.008)
        D.box("trim", (s * RX, 2.09, z), (.016, .06, .030))
D.rbox("trim", (0, 2.116, .545), (.980, .078, .070), r=.014); D.rbox("grille", (0, 2.116, .5785), (.945, .056, .008), r=.003)
if LITE: D.box("lampBar", (0, 2.116, .5835), (.93, .046, .004))
for i in range(0 if LITE else 22):
    for y in (2.104, 2.129): D.box("lampBar", (-.4515 + i * .043, y, .5835), (.036, .020, .004))
for s in (1, -1): D.rbox("trim", (s * .510, 2.105, .53), (.03, .10, .05), r=.008)

# ---- third brake light ----
D.rbox("trim", (0, 1.930, CABR - .008), (.330, .042, .030), r=.012); D.rbox("lampRed", (0, 1.930, CABR - .022), (.150, .028, .012), r=.005)
for s in (1, -1): D.rbox("lampWhite", (s * .118, 1.930, CABR - .022), (.070, .026, .010), r=.004)

# ---- bed: ribbed liner, wheel tubs ----
FL = 1.105; mid = (BEDF + BEDR) / 2
D.box("trim", (0, FL - .02, mid), (1.63, .04, BEDF - BEDR - .06))
for i in range(15): D.rbox("trim", (-.70 + i * .10, FL + .004, mid - .02), (.045, .016, 2.02), r=.006)
for s in (1, -1):
    for az in (AM, AR): D.rbox("trim", (s * .74, FL + .06, az), (.20, .17, .92), r=.07)
D.box("chassis", (0, 1.02, mid), (1.0, .10, 2.1))

# ---- sport bar ----
def sx_(y): return SX(y) + .030
def hoop(z, top, r_): pipe(D, "trim", [(-.880, 1.52, z), (-(sx_(1.85)), 1.85, z), (-.665, top, z), (.665, top, z), (sx_(1.85), 1.85, z), (.880, 1.52, z)], r_, 12, bend=.10)
hoop(-.925, 2.045, .030); 
for s in (1, -1):
    pipe(D, "trim", [(s * .690, 2.035, -.93), (s * .715, 1.990, -1.12), (s * .800, 1.70, -1.72), (s * .845, 1.525, -1.93)], .027, 10, bend=.12)
    pipe(D, "trim", [(s * .815, 1.80, -.93), (s * .790, 1.78, -1.10), (s * .845, 1.525, -1.80)], .022, 8, bend=.10)
    D.rbox("trim", (s * .868, 1.535, -.925), (.09, .02, .12), r=.006); D.rbox("trim", (s * .852, 1.535, -1.87), (.07, .02, .20), r=.006)
    pipe(D, "trim", [(s * .36, 2.04, -.93), (s * .36, 1.99, -1.16)], .018, 8)
pipe(D, "trim", [(-.72, 1.985, -1.16), (.72, 1.985, -1.16)], .022, 10)

# ---- recovery boards, leaning in against the bar ----
def board(s):
    L, Hh = 1.005, .310; cz, cy = -1.452, 1.745; lean = .27
    M = Matrix.Translation(Vector((s * .868, cy, cz))) @ Matrix.Rotation(s * lean, 4, 'Z')
    def T(x, y, z): return tuple(M @ Vector((s * x, y, z)))
    out_ = [(-.5, -.30), (-.5, .30), (-.455, .5), (.455, .5), (.5, .30), (.5, -.30), (.455, -.5), (-.455, -.5)]
    loops = [(-.012, 1.0), (.006, 1.0), (.014, .975)]
    D.grid([[T(x, v * Hh * k, u * L * k) for u, v in out_] for x, k in loops], "orange")
    for y in (-.088, 0, .088): D.grid([[T(x, y + v, u * .40) for u, v in ((-1, -w), (-1.02, 0), (-1, w), (1, w), (1.02, 0), (1, -w))] for x, w in ((.010, .026), (.030, .016))], "orange")
    def cube(x, y, z, sz, key="orange"):
        b = len(D.faces); D.box(key, (0, 0, 0), sz); vs = sorted({i for f_ in D.faces[b:] for i in f_[0]})
        for i in vs: p = D.verts[i].co.v; D.verts[i].co = Vector(T(x + p[0], y + p[1], z + p[2]))
        if s < 0: D.faces[b:] = [(f_[0][::-1], f_[1]) for f_ in D.faces[b:]]
    for i in range(12):
        z = -.42 + i * .0765
        for y in (() if LITE else (-.088, 0, .088)): cube(.034, y, z, (.014, .030, .020))
        for y in (() if LITE else (-.044, .044)): cube(.018, y, z + .035, (.014, .018, .022))
    for v in (-1, 1):
        for i in range(4): cube(.0145, v * .128, -.30 + i * .20, (.004, .024, .095), "grille")
        for u in (-1, 1): cube(.018, v * .105, u * .455, (.014, .022, .022), "silver")
board(1); board(-1)

# ---- jerry cans and spare ----
for s in (1, -1):
    c = (s * .615, FL + .275, -2.72)
    D.rbox("red", c, (.185, .50, .36), r=.036)
    for sx in (1, -1):
        for a in (.62, -.62): D.rbox("red", (c[0] + sx * .091, c[1] - .02, c[2]), (.012, .030, .36), r=.005, rot=(a, 0, 0))
    for dx in (-.045, 0, .045): D.rbox("red", (c[0] + dx, c[1] + .272, c[2] + .02), (.020, .022, .16), r=.008)
    for dz in (-.05, .09): D.rbox("red", (c[0], c[1] + .258, c[2] + dz), (.12, .035, .022), r=.008)
    D.cyl("trim", (c[0], c[1] + .268, c[2] - .13), .030, .028, .045, segs=14, axis='Y')
    D.box("trim", (c[0], c[1] - .06, c[2]), (.192, .035, .366))
for s in (1, -1): pipe(D, "trim", [(s * .30, FL, -1.90), (s * .30, 1.45, -1.18), (s * .30, FL, -1.10)], .020, 8, bend=.05)
add_instance("p6_spare", "p6_wheel", Matrix.Translation(Vector((0, 1.475, -1.50))) @ Matrix.Rotation(-.62, 4, 'X') @ Matrix.Rotation(pi / 2, 4, 'Z'))

# ---- tail lamps, latch, rear bumper, hitch ----
for s in (1, -1):
    D.rbox("grille", (s * .886, 1.195, BEDR + .040), (.150, .502, .106), r=.016)
    D.rbox("lampRed", (s * .888, 1.312, BEDR + .036), (.142, .246, .106), r=.016); D.rbox("red", (s * .885, 1.312, BEDR - .018), (.060, .170, .006), r=.002)
    D.rbox("lampAmber", (s * .888, 1.113, BEDR + .036), (.136, .070, .106), r=.012)
    D.rbox("lampWhite", (s * .888, 1.018, BEDR + .036), (.136, .072, .106), r=.012)
D.rbox("trim", (0, 1.368, BEDR - .004), (.296, .066, .026), r=.012); D.rbox("grille", (0, 1.362, BEDR - .017), (.250, .030, .006), r=.002)
def rsec(x):
    a = abs(x); f = -3.160 + max(0, a - .30) * .10; bt = .588 + max(0, a - .45) * .13
    return [(.756, f + .26), (.756, f + .02), (.742, f), (.66, f - .004), (bt, f + .035), (bt, f + .26)]
D.grid([[(x, y, z) for y, z in rsec(x)] for x in (-.985, -.93, -.45, -.27, .27, .45, .93, .985)], "metal")
D.rbox("trim", (0, .672, -3.166), (.470, .118, .012), r=.005); D.box("trim", (0, .759, -3.04), (1.5, .006, .17))
for s in (1, -1):
    D.rbox("trim", (s * .315, .668, -3.163), (.076, .096, .014), r=.005); D.rbox("lampWhite", (s * .315, .668, -3.170), (.056, .076, .010), r=.004)
    D.rbox("metal", (s * .53, .640, -3.17), (.028, .10, .06), r=.008)
    pipe(D, "metal", [(s * .53 + .043 * sin(a), .560 - .043 * cos(a), -3.178) for a in lin(-2.45, 2.45, 13)], .012, 8); D.cyl("metal", (s * .53, .602, -3.178), .010, .010, .10, segs=8)
D.box("chassis", (0, .555, -3.03), (.085, .085, .34)); D.rbox("silver", (0, .550, -3.225), (.052, .050, .12), r=.006)
D.cyl("chrome", (0, .590, -3.262), .012, .012, .05, segs=10, axis='Y')
D.lathe("chrome", [(.001, -.026), (.018, -.019), (.026, 0), (.018, .019), (.001, .026)], segs=14, closed=False, center=(0, .632, -3.262), axis='Y')

# ---- chassis, axles, springs ----
for s in (1, -1): D.box("chassis", (s * .43, .72, -.10), (.09, .17, 5.2))
for z in (2.3, .9, .1, -.6, -1.78, -2.95): D.box("chassis", (0, .72, z), (.86, .10, .09))
D.box("chassis", (0, .84, .25), (1.70, .05, 1.75)); D.box("chassis", (0, .90, 1.80), (.98, .30, 1.05))
D.rbox("chassis", (0, .60, .50), (.34, .22, .70), r=.05); D.rbox("chassis", (.55, .66, -.05), (.30, .20, .80), r=.05)
def diff(z):
    D.cyl("chassis", (0, R, z), .056, .056, 1.46, segs=14)
    D.lathe("chassis", [(.05, -.24), (.085, -.16), (.145, -.07), (.150, .07), (.085, .16), (.05, .24)], segs=18, center=(0, R - .015, z))
for z in (AF, AM, AR): diff(z)
for s in (1, -1):
    pipe(D, "chassis", [(s * .16, .47, AF + .16), (s * .70, .44, AF + .14)], .030, 8); pipe(D, "chassis", [(s * .30, .60, .95), (s * .62, .46, AF - .06)], .034, 8)
    pipe(D, "chassis", [(s * .50, .62, -.35), (s * .60, .42, AM)], .034, 8)
    for z in (AF - .03, AM + .10, AR + .10):
        pipe(D, "silver", [(s * .60, .50, z), (s * .54, 1.02, z)], .026, 10)
        n = 46
        if not LITE: pipe(D, "red", [(s * (.594 - .045 * k / n) + .050 * cos(k * .85), .60 + .38 * k / n, z + .050 * sin(k * .85)) for k in range(n + 1)], .0075, 5)
    D.rbox("chassis", (s * .60, .60, (AM + AR) / 2), (.07, .13, .80), r=.02)
pipe(D, "metal", [(0, .60, 1.45), (0, .60, -.10), (0, .50, AM + .12)], .036, 10); pipe(D, "metal", [(0, .50, AM - .12), (0, .50, AR + .12)], .036, 10)
# side-exit exhaust behind the running board: the turbo flame comes out here
pipe(D, "chassis", [(-.40, .60, .10), (-.72, .520, -.42), (-1.00, .500, -.49)], .034, 12, bend=.10); pipe(D, "chrome", [(-.92, .508, -.47), (-1.050, .496, -.50)], .040, 14)

# ======================= INTERIOR =======================
D.box("interior", (0, .93, .12), (1.72, .04, 1.9))
rows = [[(x, y, z - .06 * (x / .85) ** 2) for y, z in ((1.05, .62), (1.30, .66), (1.42, .72), (1.455, .80), (1.462, 1.00), (1.40, 1.04), (1.05, 1.0))] for x in lin(-.84, .84, 9)]
D.grid(rows, "interior")
D.rbox("interior", (.40, 1.475, .82), (.34, .07, .20), r=.03); D.rbox("grille", (0, 1.40, .665), (.26, .15, .02), r=.008); D.rbox("interior", (0, 1.10, .15), (.24, .30, .90), r=.04)
for s in (1, -1):
    for z, y in (((.15, 1.10),) if LITE else ((.15, 1.10), (-.62, 1.10))):
        D.rbox("interior", (s * .40, y, z + .06), (.50, .16, .50), r=.06)
        D.rbox("interior", (s * .40, y + .30, z - .17), (.48, .56, .13), r=.055, rot=(-.20, 0, 0)); D.rbox("interior", (s * .40, y + .665, z - .245), (.27, .185, .10), r=.045, rot=(-.12, 0, 0))
sw = Matrix.Translation(Vector((.40, 1.42, .60))) @ Matrix.Rotation(-.45, 4, 'X')
pipe(D, "grille", [tuple(sw @ Vector((.185 * cos(a), .185 * sin(a), 0))) for a in lin(0, 2 * pi, 25)], .0145, 8)
for a in (0, pi, -pi / 2): pipe(D, "grille", [tuple(sw @ Vector((0, 0, .02))), tuple(sw @ Vector((.18 * cos(a), .18 * sin(a), 0)))], .014, 6)
D.rbox("grille", (0, 1.835, .68), (.24, .065, .025), r=.012)
D.set_vcol(grime); D.finalize(smooth_angle=42)

AXLES = {"front": AF, "middle": AM, "rear": AR, "track": TRACK, "wheelR": R, "wheelW": TW}
