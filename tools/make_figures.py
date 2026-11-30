"""Generate the research illustrations (SVG) used on the topic pages.

Usage:  python3 tools/make_figures.py
Output: assets/img/research/*.svg

All figures share the same style: line drawings in the site's navy, with one
accent element in burgundy, depth shading for 3D wireframes, transparent background.
"""
import math
import os

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "img", "research")
NAVY, RED, SOFT, SOFTRED, GREY = "#2a3a64", "#8e2f33", "#c9d2e6", "#ecd3d5", "#8a93a8"
FONT = "Georgia, 'Times New Roman', serif"
W, H = 600, 450


def svg(body, w=W, h=H):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'font-family="{FONT}">{body}</svg>\n')


def save(name, content):
    with open(os.path.join(OUT, name), "w") as f:
        f.write(content)
    print("wrote", name, len(content) // 1024, "KB")


def text(x, y, s, size=22, color=NAVY, italic=True, anchor="middle", extra=""):
    st = ' font-style="italic"' if italic else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" text-anchor="{anchor}"{st}{extra}>{s}</text>'


class View:
    """Rotation about the vertical axis, then tilt towards the viewer, then scale."""

    def __init__(self, rot, tilt, scale, cx=W / 2, cy=H / 2):
        self.cr, self.sr, self.ct, self.st = math.cos(rot), math.sin(rot), math.cos(tilt), math.sin(tilt)
        self.s, self.cx, self.cy = scale, cx, cy

    def p(self, P):
        x, y, z = P
        x1, y1 = x * self.cr - y * self.sr, x * self.sr + y * self.cr
        Y = z * self.ct - y1 * self.st
        depth = y1 * self.ct + z * self.st  # small = front
        return (self.cx + x1 * self.s, self.cy - Y * self.s, depth)


def wire(view, curves, color=NAVY, width=1.0, amin=0.12, amax=0.9, rng=None):
    """Draw 3D polylines with opacity decreasing with depth (6 opacity buckets)."""
    pts = [[view.p(P) for P in c] for c in curves]
    if rng is None:
        ds = [q[2] for c in pts for q in c]
        rng = (min(ds), max(ds))
    lo, hi = rng
    buckets = [[] for _ in range(6)]
    for c in pts:
        for a, b in zip(c, c[1:]):
            t = ((a[2] + b[2]) / 2 - lo) / (hi - lo + 1e-9)
            k = max(0, min(5, int(t * 6)))
            buckets[k].append(f"M{a[0]:.1f} {a[1]:.1f}L{b[0]:.1f} {b[1]:.1f}")
    out = ""
    for k, b in enumerate(buckets):
        if b:
            op = amax - (amax - amin) * k / 5
            out += (f'<path d="{"".join(b)}" stroke="{color}" stroke-width="{width}" '
                    f'stroke-opacity="{op:.2f}" fill="none" stroke-linecap="round"/>')
    return out, rng


def lin(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


def arrow_head(x, y, ang, color, size=10):
    a1, a2 = ang + math.pi - 0.4, ang + math.pi + 0.4
    return (f'<path d="M{x:.1f} {y:.1f}L{x + size * math.cos(a1):.1f} {y + size * math.sin(a1):.1f}'
            f'L{x + size * math.cos(a2):.1f} {y + size * math.sin(a2):.1f}Z" fill="{color}"/>')


def sphere_grid(center, r, nlat=9, nlon=16, n=60):
    cx, cy, cz = center
    curves = []
    for i in range(1, nlat):
        ph = -math.pi / 2 + math.pi * i / nlat
        curves.append([(cx + r * math.cos(ph) * math.cos(t), cy + r * math.cos(ph) * math.sin(t), cz + r * math.sin(ph))
                       for t in lin(0, 2 * math.pi, n)])
    for j in range(nlon):
        t = 2 * math.pi * j / nlon
        curves.append([(cx + r * math.cos(ph) * math.cos(t), cy + r * math.cos(ph) * math.sin(t), cz + r * math.sin(ph))
                       for ph in lin(-math.pi / 2, math.pi / 2, n // 2)])
    return curves


def contours(f, xs, ys, levels):
    """Marching squares. f is a 2D list f[i][j] at (xs[i], ys[j]); None = outside. Returns {level: path}."""
    out = {}
    for L in levels:
        segs = []
        for i in range(len(xs) - 1):
            for j in range(len(ys) - 1):
                v = [f[i][j], f[i + 1][j], f[i + 1][j + 1], f[i][j + 1]]
                if any(x is None for x in v):
                    continue
                c = [(xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1])]
                pts = []
                for k in range(4):
                    a, b = v[k] - L, v[(k + 1) % 4] - L
                    if (a < 0) != (b < 0):
                        t = a / (a - b)
                        p, q = c[k], c[(k + 1) % 4]
                        pts.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
                for k in range(0, len(pts) - 1, 2):
                    (x0, y0), (x1, y1) = pts[k], pts[k + 1]
                    segs.append(f"M{x0:.1f} {y0:.1f}L{x1:.1f} {y1:.1f}")
        out[L] = "".join(segs)
    return out


# ---------------------------------------------------------------- figures

def harmonic_map():
    v = View(rot=0.55, tilt=0.42, scale=118, cy=235)
    n = 10
    sheet = [[(u, w, 1.25) for u in lin(-1, 1, 20)] for w in lin(-1, 1, n)] + \
            [[(u, w, 1.25) for w in lin(-1, 1, 20)] for u in lin(-1, 1, n)]

    def onto(a, b):  # inverse stereographic projection onto the upper cap of the unit sphere
        a, b = 1.25 * a, 1.25 * b
        d = 1 + a * a + b * b
        return (2 * a / d, 2 * b / d, -0.85 + (1 - a * a - b * b) / d)

    img = [[onto(u, w) for u in lin(-1, 1, 30)] for w in lin(-1, 1, n)] + \
          [[onto(u, w) for w in lin(-1, 1, 30)] for u in lin(-1, 1, n)]
    body, rng = wire(v, sphere_grid((0, 0, -0.85), 1, 7, 14), SOFT, 1, 0.25, 0.9)
    b2, _ = wire(v, sheet, NAVY, 1.1, 0.35, 0.95)
    b3, _ = wire(v, img, NAVY, 1.1, 0.25, 0.95, rng)
    hl = [[(u, 0.4, 1.25) for u in lin(-1, 1, 30)]]
    b4, _ = wire(v, hl, RED, 2.4, 0.9, 1)
    b5, _ = wire(v, [[onto(u, 0.4) for u in lin(-1, 1, 40)]], RED, 2.4, 0.9, 1, rng)
    x0, y0, _ = v.p((1.35, -1.1, 1.0))
    x1, y1, _ = v.p((1.35, -1.1, -0.2))
    arr = (f'<path d="M{x0:.1f} {y0:.1f}C{x0 + 40:.1f} {y0 + 40:.1f} {x1 + 40:.1f} {y1 - 40:.1f} {x1:.1f} {y1:.1f}" '
           f'stroke="{RED}" stroke-width="2" fill="none"/>' + arrow_head(x1, y1, math.atan2(40, -40), RED))
    lab = text(x0 + 52, (y0 + y1) / 2 + 6, "φ", 30, RED)
    mx, my, _ = v.p((-1.1, -1.1, 1.25))
    nx, ny, _ = v.p((0, 0, -0.85))
    nx, ny = nx - 1.32 * v.s, ny + 8
    save("harmonic-map.svg", svg(body + b2 + b3 + b4 + b5 + arr + lab +
                                 text(mx - 18, my + 6, "M", 28) + text(nx, ny, "N", 28)))


def catenoid():
    v = View(rot=0.3, tilt=0.32, scale=95, cy=225)
    curves = [[(math.cosh(w) * math.cos(u), math.cosh(w) * math.sin(u), w) for u in lin(0, 2 * math.pi, 72)]
              for w in lin(-1.3, 1.3, 14)]
    curves += [[(math.cosh(w) * math.cos(u), math.cosh(w) * math.sin(u), w) for w in lin(-1.3, 1.3, 30)]
               for u in lin(0, 2 * math.pi, 36)[:-1]]
    body, rng = wire(v, curves, NAVY, 1)
    neck, _ = wire(v, [[(math.cos(u), math.sin(u), 0) for u in lin(0, 2 * math.pi, 90)]], RED, 2.4, 0.4, 1, rng)
    save("catenoid.svg", svg(body + neck))


def contact_planes():
    v = View(rot=-1.2, tilt=0.42, scale=74, cy=230)
    quads = []
    s = 0.46
    for x in lin(-2, 2, 4):
        for y in lin(-2, 2, 4):
            a = (0, s, 0)
            nb = math.sqrt(1 + y * y)
            b = (s / nb, 0, s * y / nb)
            c = (x, y, 0)
            corners = [tuple(c[i] + sa * a[i] + sb * b[i] for i in range(3)) for sa, sb in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
            P = [v.p(q) for q in corners]
            quads.append((sum(q[2] for q in P) / 4, P, abs(y) < 0.01))
    quads.sort(key=lambda q: -q[0])
    body = ""
    for d, P, mid in quads:
        pts = " ".join(f"{q[0]:.1f},{q[1]:.1f}" for q in P)
        col = RED if mid else NAVY
        fill = SOFTRED if mid else SOFT
        body += f'<polygon points="{pts}" fill="{fill}" fill-opacity="0.75" stroke="{col}" stroke-width="1.3" stroke-linejoin="round"/>'
    # axes
    o = v.p((-2.9, -2.9, -0.9))
    ax = ""
    for e, lab in [((1.2, 0, 0), "x"), ((0, 1.2, 0), "y"), ((0, 0, 1.2), "z")]:
        q = v.p((-2.9 + e[0], -2.9 + e[1], -0.9 + e[2]))
        ax += f'<path d="M{o[0]:.1f} {o[1]:.1f}L{q[0]:.1f} {q[1]:.1f}" stroke="{GREY}" stroke-width="1.4"/>'
        ax += arrow_head(q[0], q[1], math.atan2(q[1] - o[1], q[0] - o[0]), GREY, 8)
        ax += text(q[0] + 10 * math.cos(math.atan2(q[1] - o[1], q[0] - o[0])), q[1] + 6 + 10 * math.sin(math.atan2(q[1] - o[1], q[0] - o[0])), lab, 18, GREY)
    save("contact-planes.svg", svg(body))


def reeb_component():
    X = lambda x: 300 + x * 190
    Y = lambda y: 410 - y * 120
    body = ""
    cs = [c / 2 for c in range(-12, 7)]
    for c in cs:
        pts = []
        for x in lin(-0.999, 0.999, 400):
            y = c + 1 / (1 - x * x) - 1
            if 0 <= y <= 3:
                pts.append(f"{X(x):.1f} {Y(y):.1f}")
            elif pts and y > 3:
                pts.append(f"{X(x):.1f} {Y(3):.1f}")
        if len(pts) > 1:
            body += f'<path d="M{"L".join(pts)}" stroke="{NAVY}" stroke-width="1.2" fill="none" stroke-opacity="0.85"/>'
    # outside the component: horizontal-ish leaves of the complementary region
    for xx in (-1, 1):
        body += f'<path d="M{X(xx):.1f} {Y(0):.1f}L{X(xx):.1f} {Y(3):.1f}" stroke="{RED}" stroke-width="3"/>'
    body = f'<clipPath id="c"><rect x="{X(-1.3):.1f}" y="{Y(3):.1f}" width="{X(1.3) - X(-1.3):.1f}" height="{Y(0) - Y(3):.1f}"/></clipPath><g clip-path="url(#c)">{body}</g>'
    body += text(X(1) + 28, Y(1.5), "T²", 24, RED)
    save("reeb-component.svg", svg(body))


def fubini_study():
    v = View(rot=0.6, tilt=0.38, scale=105, cy=265)
    body, rng = wire(v, sphere_grid((0, 0, 1), 1, 9, 16), NAVY, 1, 0.15, 0.9)
    plane = [[(x, y, 0) for x in lin(-2.6, 2.6, 2)] for y in lin(-2.6, 2.6, 13)] + \
            [[(x, y, 0) for y in lin(-2.6, 2.6, 2)] for x in lin(-2.6, 2.6, 13)]
    pb, _ = wire(v, plane, SOFT, 1, 0.5, 1)
    N = (0, 0, 2)
    rays = ""
    for (a, b) in [(1.9, -1.2), (-1.4, 1.7), (0.9, 2.2)]:
        t = 4 / (a * a + b * b + 4)
        q = (t * a, t * b, 2 - 2 * t)
        p0, p1, p2 = v.p(N), v.p(q), v.p((a, b, 0))
        rays += f'<path d="M{p0[0]:.1f} {p0[1]:.1f}L{p2[0]:.1f} {p2[1]:.1f}" stroke="{RED}" stroke-width="1.4" stroke-dasharray="5 4"/>'
        rays += f'<circle cx="{p1[0]:.1f}" cy="{p1[1]:.1f}" r="4.5" fill="{RED}"/><circle cx="{p2[0]:.1f}" cy="{p2[1]:.1f}" r="4.5" fill="{RED}"/>'
    n = v.p(N)
    rays += f'<circle cx="{n[0]:.1f}" cy="{n[1]:.1f}" r="5" fill="{NAVY}"/>'
    c = v.p((2.6, -2.6, 0))
    s = v.p((0.8, -0.8, 1.9))
    save("fubini-study.svg", svg(pb + body + rays + text(c[0] + 10, c[1] + 26, "ℂ", 28) +
                                 text(s[0] + 60, s[1] - 10, "ℂP¹", 26)))


def hodge_diamond():
    rows = [[(0, 0)], [(1, 0), (0, 1)], [(2, 0), (1, 1), (0, 2)], [(2, 1), (1, 2)], [(2, 2)]]
    body = ""
    pos = {}
    for k, row in enumerate(rows):
        y = 70 + 78 * k
        for i, (p, q) in enumerate(row):
            x = 300 + (i - (len(row) - 1) / 2) * 120
            pos[(p, q)] = (x, y)
            col = RED if (p, q) in [(1, 0), (0, 1), (2, 1), (1, 2)] else NAVY
            body += (f'<text x="{x:.1f}" y="{y:.1f}" font-size="28" fill="{col}" text-anchor="middle" font-style="italic">h'
                     f'<tspan dy="-12" font-size="17">{p},{q}</tspan></text>')
    # conjugation symmetry
    yv = pos[(1, 1)][1] - 9
    body += f'<path d="M140 {yv}L460 {yv}" stroke="{GREY}" stroke-width="1" stroke-dasharray="3 5"/>'
    body += f'<path d="M300 40L300 400" stroke="{GREY}" stroke-width="1" stroke-dasharray="3 5"/>'
    # Lefschetz arrow H^1 -> H^3
    x0, y0 = pos[(0, 1)][0] + 55, pos[(0, 1)][1] - 8
    x1, y1 = pos[(1, 2)][0] + 55, pos[(1, 2)][1] - 8
    body += (f'<path d="M{x0} {y0}C{x0 + 85} {y0 + 20} {x1 + 85} {y1 - 20} {x1} {y1}" stroke="{RED}" stroke-width="2" fill="none"/>'
             + arrow_head(x1, y1, math.atan2(20, -85), RED))
    body += text(x0 + 105, (y0 + y1) / 2 + 8, "L", 26, RED, anchor="start")
    save("hodge-diamond.svg", svg(body))


def double_complex():
    O, D = (130, 380), 85
    P = lambda p, q: (O[0] + p * D, O[1] - q * D)
    body = ""
    for p in range(4):
        for q in range(4):
            x, y = P(p, q)
            if p < 3:
                body += f'<path d="M{x + 12} {y}L{x + D - 14} {y}" stroke="{SOFT}" stroke-width="1.6"/>' + arrow_head(x + D - 12, y, 0, SOFT, 8)
            if q < 3:
                body += f'<path d="M{x} {y - 12}L{x} {y - D + 14}" stroke="{SOFT}" stroke-width="1.6"/>' + arrow_head(x, y - D + 12, -math.pi / 2, SOFT, 8)
    zig = [((0, 2), (1, 2)), ((1, 1), (1, 2)), ((1, 1), (2, 1)), ((2, 0), (2, 1))]
    for a, b in zig:
        (x0, y0), (x1, y1) = P(*a), P(*b)
        ang = math.atan2(y1 - y0, x1 - x0)
        body += (f'<path d="M{x0 + 12 * math.cos(ang):.1f} {y0 + 12 * math.sin(ang):.1f}L{x1 - 14 * math.cos(ang):.1f} {y1 - 14 * math.sin(ang):.1f}" '
                 f'stroke="{RED}" stroke-width="3"/>' + arrow_head(x1 - 12 * math.cos(ang), y1 - 12 * math.sin(ang), ang, RED, 11))
    on = {a for e in zig for a in e}
    for p in range(4):
        for q in range(4):
            x, y = P(p, q)
            body += f'<circle cx="{x}" cy="{y}" r="6.5" fill="{RED if (p, q) in on else NAVY}"/>'
    x, y = P(3, 0)
    body += text(x + 50, y + 8, "p", 24, GREY)
    x, y = P(0, 3)
    body += text(x, y - 32, "q", 24, GREY)
    body += text(O[0] + 1.5 * D, O[1] + 42, "∂", 26) + text(O[0] - 40, O[1] - 1.5 * D + 8, "∂̄", 26)
    save("double-complex.svg", svg(body))


def poincare_disc():
    cx, cy, R = 300, 225, 190
    n = 18
    body = f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="{SOFT}" fill-opacity="0.25" stroke="{NAVY}" stroke-width="2"/>'

    def geod(a, b, color, width, op):
        d = (b - a) / 2
        r = R * math.tan(d)
        x0, y0 = cx + R * math.cos(a), cy - R * math.sin(a)
        x1, y1 = cx + R * math.cos(b), cy - R * math.sin(b)
        return (f'<path d="M{x0:.1f} {y0:.1f}A{r:.1f} {r:.1f} 0 0 1 {x1:.1f} {y1:.1f}" stroke="{color}" '
                f'stroke-width="{width}" stroke-opacity="{op}" fill="none"/>')

    for k in range(n):
        a = 2 * math.pi * k / n
        body += geod(a, a + 2 * math.pi * 5 / n, NAVY, 1.1, 0.75)
        body += geod(a, a + 2 * math.pi * 3 / n, NAVY, 0.9, 0.4)
    body += geod(0.35, 0.35 + 2 * math.pi * 7 / n, RED, 2.6, 1)
    save("poincare-disc.svg", svg(body))


def loxodrome():
    v = View(rot=0.4, tilt=0.35, scale=165, cy=225)
    body, rng = wire(v, sphere_grid((0, 0, 0), 1, 12, 20), NAVY, 1, 0.1, 0.75)
    k = 2.6
    curve = []
    for ph in lin(-1.48, 1.48, 900):
        lam = k * math.atanh(math.sin(ph))
        curve.append((math.cos(ph) * math.cos(lam), math.cos(ph) * math.sin(lam), math.sin(ph)))
    lx, _ = wire(v, [curve], RED, 2.4, 0.25, 1, rng)
    save("loxodrome.svg", svg(body + lx))


def enneper():
    v = View(rot=0.35, tilt=0.55, scale=88, cy=215)

    def E(r, t):
        return (r * math.cos(t) - r ** 3 / 3 * math.cos(3 * t), -r * math.sin(t) - r ** 3 / 3 * math.sin(3 * t), r * r * math.cos(2 * t))

    curves = [[E(r, t) for t in lin(0, 2 * math.pi, 120)] for r in lin(0.12, 1.45, 12)]
    curves += [[E(r, t) for r in lin(0, 1.45, 30)] for t in lin(0, 2 * math.pi, 48)[:-1]]
    body, rng = wire(v, curves, NAVY, 1, 0.15, 0.9)
    edge, _ = wire(v, [[E(1.45, t) for t in lin(0, 2 * math.pi, 240)]], RED, 2.4, 0.35, 1, rng)
    save("enneper.svg", svg(body + edge))


def hopf():
    """Hopf fibres on a torus of revolution: they are Villarceau circles, pairwise linked."""
    v = View(rot=0.3, tilt=0.75, scale=78, cy=230)
    R, r = 2.0, 1.0
    th = math.asin(r / R)
    T = lambda u, w: ((R + r * math.cos(w)) * math.cos(u), (R + r * math.cos(w)) * math.sin(u), r * math.sin(w))
    grid = [[T(u, w) for w in lin(0, 2 * math.pi, 50)] for u in lin(0, 2 * math.pi, 40)[:-1]]
    grid += [[T(u, w) for u in lin(0, 2 * math.pi, 120)] for w in lin(0, 2 * math.pi, 14)[:-1]]
    body, rng = wire(v, grid, SOFT, 0.9, 0.25, 0.95)

    def villarceau(phi):
        pts = []
        for t in lin(0, 2 * math.pi, 200):
            x, y, z = r + R * math.cos(t), R * math.sin(t) * math.cos(th), R * math.sin(t) * math.sin(th)
            pts.append((x * math.cos(phi) - y * math.sin(phi), x * math.sin(phi) + y * math.cos(phi), z))
        return pts

    # sanity check: the circle lies on the torus
    for (x, y, z) in villarceau(0.3)[::20]:
        assert abs((math.hypot(x, y) - R) ** 2 + z * z - r * r) < 1e-9
    fb, _ = wire(v, [villarceau(phi) for phi in lin(0, 2 * math.pi, 7)[:-1]], RED, 2.0, 0.3, 1, rng)
    save("hopf-fibration.svg", svg(body + fb))


def nodal_square():
    N = 140
    xs, ys = lin(0, 1, N), lin(0, 1, N)
    u = lambda x, y: math.sin(3 * math.pi * x) * math.sin(math.pi * y) + math.sin(math.pi * x) * math.sin(3 * math.pi * y)
    f = [[u(x, y) for y in ys] for x in xs]
    m = max(abs(val) for row in f for val in row)
    levels = [m * t for t in (-0.85, -0.6, -0.35, -0.12, 0.12, 0.35, 0.6, 0.85)]
    S, ox, oy = 370, 115, 40
    paths = contours(f, [ox + x * S for x in xs], [oy + (1 - y) * S for y in ys], levels + [0])
    body = f'<rect x="{ox}" y="{oy}" width="{S}" height="{S}" fill="none" stroke="{NAVY}" stroke-width="2"/>'
    for L in levels:
        col = NAVY if L > 0 else GREY
        dash = "" if L > 0 else ' stroke-dasharray="4 4"'
        body += f'<path d="{paths[L]}" stroke="{col}" stroke-width="1.2" fill="none" stroke-opacity="0.8"{dash}/>'
    body += f'<path d="{paths[0]}" stroke="{RED}" stroke-width="3" fill="none" stroke-linecap="round"/>'
    save("nodal-square.svg", svg(body))


def nodal_disc():
    def J1(x):
        s, term = 0.0, x / 2
        for k in range(40):
            s += term
            term *= -(x / 2) ** 2 / ((k + 1) * (k + 2))
        return s

    j12 = 7.0155866698
    N = 160
    R, cx, cy = 190, 300, 225
    xs, ys = lin(-1, 1, N), lin(-1, 1, N)
    f = [[(J1(j12 * math.hypot(x, y)) * (x / (math.hypot(x, y) + 1e-12)) if math.hypot(x, y) <= 1.0 else None)
          for y in ys] for x in xs]
    m = max(abs(val) for row in f for val in row if val is not None)
    levels = [m * t for t in (-0.8, -0.5, -0.25, 0.25, 0.5, 0.8)]
    paths = contours(f, [cx + x * R for x in xs], [cy - y * R for y in ys], levels)
    body = f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{NAVY}" stroke-width="2"/>'
    for L in levels:
        col = NAVY if L > 0 else GREY
        dash = "" if L > 0 else ' stroke-dasharray="4 4"'
        body += f'<path d="{paths[L]}" stroke="{col}" stroke-width="1.2" fill="none" stroke-opacity="0.8"{dash}/>'
    r1 = R * 3.8317059702 / j12  # interior nodal circle
    body += f'<circle cx="{cx}" cy="{cy}" r="{r1:.1f}" fill="none" stroke="{RED}" stroke-width="3"/>'
    body += f'<path d="M{cx} {cy - R}L{cx} {cy + R}" stroke="{RED}" stroke-width="3"/>'
    save("nodal-disc.svg", svg(body))


def yang_baxter():
    """Braid form of the Yang-Baxter equation: s1 s2 s1 = s2 s1 s2 on three strands."""
    gap, step, top = 62, 105, 60
    colors = [NAVY, RED, GREY]

    def strand(x0, x1, y0, ts):
        pts = []
        for t in ts:  # cubic Bezier with vertical tangents from (x0, y0) to (x1, y0 + step)
            u = 1 - t
            x = u ** 3 * x0 + 3 * u * u * t * x0 + 3 * u * t * t * x1 + t ** 3 * x1
            y = y0 + step * (1.5 * u * u * t + 1.5 * u * t * t + t ** 3)
            pts.append(f"{x:.1f} {y:.1f}")
        return "M" + "L".join(pts)

    def braid(cx, word):
        xs = [cx + (k - 1) * gap for k in range(3)]
        pos = [0, 1, 2]  # pos[j] = strand currently at position j
        out = ""
        for level, i in enumerate(word):
            y0 = top + level * step
            for j in range(3):
                if j not in (i, i + 1):
                    out += f'<path d="M{xs[j]:.1f} {y0}L{xs[j]:.1f} {y0 + step}" stroke="{colors[pos[j]]}" stroke-width="5" fill="none" stroke-linecap="round"/>'
            a, b = pos[i], pos[i + 1]
            ts = [k / 40 for k in range(41)]
            under = strand(xs[i + 1], xs[i], y0, [t for t in ts if t <= .36]) + strand(xs[i + 1], xs[i], y0, [t for t in ts if t >= .64])
            over = strand(xs[i], xs[i + 1], y0, ts)
            out += f'<path d="{under}" stroke="{colors[b]}" stroke-width="5" fill="none" stroke-linecap="round"/>'
            out += f'<path d="{over}" stroke="{colors[a]}" stroke-width="5" fill="none" stroke-linecap="round"/>'
            pos[i], pos[i + 1] = b, a
        for j in range(3):
            for y in (top, top + 3 * step):
                out += f'<circle cx="{xs[j]:.1f}" cy="{y}" r="5" fill="{colors[(0, 1, 2)[j] if y == top else pos[j]]}"/>'
        return out

    body = braid(165, [0, 1, 0]) + braid(435, [1, 0, 1])
    body += text(300, top + 1.5 * step + 12, "=", 44, NAVY, italic=False)
    body += text(165, top + 3 * step + 50, "r₁₂ r₂₃ r₁₂", 32) + text(435, top + 3 * step + 50, "r₂₃ r₁₂ r₂₃", 32)
    save("yang-baxter.svg", svg(body))


def biharmonic_torus():
    """The map T^2 -> S^2, (g, t) -> (k g, alpha): equator (harmonic) and the parallel alpha = pi/4."""
    # torus on the left, depth-shaded wireframe
    vt = View(rot=0.0, tilt=0.95, scale=78, cx=150, cy=250)
    R, r = 1.0, 0.42
    tor = [[((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))
            for a in lin(0, 2 * math.pi, 72)] for b in lin(0, 2 * math.pi, 10)[:-1]]
    tor += [[((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))
             for b in lin(0, 2 * math.pi, 36)] for a in lin(0, 2 * math.pi, 24)[:-1]]
    body, _ = wire(vt, tor, NAVY, 1.0, amin=0.10, amax=0.75)

    # sphere on the right, faint grid plus two circles
    vs = View(rot=0.0, tilt=0.32, scale=118, cx=440, cy=215)
    grid, _ = wire(vs, sphere_grid((0, 0, 0), 1, nlat=8, nlon=12), NAVY, 0.6, amin=0.04, amax=0.22)
    body += grid + f'<circle cx="440" cy="215" r="118" fill="none" stroke="{NAVY}" stroke-width="1.6"/>'

    def parallel(alpha, color):
        z, rad = math.cos(alpha), math.sin(alpha)
        pts = [vs.p((rad * math.cos(t), rad * math.sin(t), z)) for t in lin(0, 2 * math.pi, 120)]
        # in this view the half with positive depth faces the viewer (lower half of the ellipse)
        front = "".join(("M" if i == 0 or pts[i - 1][2] <= 0 else "L") + f"{q[0]:.1f} {q[1]:.1f}"
                        for i, q in enumerate(pts) if q[2] > 0)
        back = "".join(("M" if i == 0 or pts[i - 1][2] > 0 else "L") + f"{q[0]:.1f} {q[1]:.1f}"
                       for i, q in enumerate(pts) if q[2] <= 0)
        return (f'<path d="{back}" stroke="{color}" stroke-width="2.4" stroke-dasharray="7 6" fill="none"/>'
                f'<path d="{front}" stroke="{color}" stroke-width="3.2" fill="none" stroke-linecap="round"/>')

    body += parallel(math.pi / 2, NAVY) + parallel(math.pi / 4, RED)
    top = vs.p((-0.45, math.sqrt(0.5 - 0.45 ** 2), math.cos(math.pi / 4)))     # front point of the red circle
    eq = vs.p((-0.3, math.sqrt(1 - 0.09), 0))                                                 # front point of the equator

    def arrow(p0, c, p1, color):
        ang = math.atan2(p1[1] - c[1], p1[0] - c[0])
        return (f'<path d="M{p0[0]:.1f} {p0[1]:.1f}Q{c[0]:.1f} {c[1]:.1f} {p1[0]:.1f} {p1[1]:.1f}" '
                f'stroke="{color}" stroke-width="2" fill="none"/>' + arrow_head(p1[0], p1[1], ang, color, 12))

    body += arrow((150, 205), (190, 60), (top[0] - 6, top[1] - 8), RED)
    body += arrow((150, 300), (250, 430), (eq[0] - 2, eq[1] + 10), NAVY)
    body += text(250, 98, "α = π/4", 24, RED) + text(285, 392, "α = π/2", 24, NAVY)
    body += text(150, 365, "𝕋²", 30, NAVY, italic=False) + text(565, 330, "𝕊²", 30, NAVY, italic=False)
    body += text(592, 108, "𝕊¹(1/√2)", 20, RED, italic=False, anchor="end")
    save("biharmonic-torus.svg", svg(body))


def r_harmonic_parallels():
    """The parallels of radius 1/sqrt(r) of the unit sphere S^2, r = 1..8: each one is r-harmonic.
    Static version: assets/site.js replaces it with an animation."""
    cx, cy, R, e = 250, 262, 170, math.radians(25)
    ce, se = math.cos(e), math.sin(e)
    proj = lambda x, y, z: (cx + R * x, cy - R * (y * se + z * ce))
    vis = lambda x, y, z: -y * ce + z * se >= 0

    def curve(pts, color, width, dash_hidden=True, alpha=1.0):
        out, front, back = "", [], []
        for seg_vis in (False, True):
            d, pen = "", False
            for P in pts:
                if vis(*P) == seg_vis:
                    X, Y = proj(*P)
                    d += f"{'L' if pen else 'M'}{X:.1f} {Y:.1f}"
                    pen = True
                else:
                    pen = False
            if d:
                extra = ' stroke-dasharray="3 4"' if not seg_vis and dash_hidden else ""
                a = alpha if seg_vis else alpha * 0.35
                out += (f'<path d="{d}" stroke="{color}" stroke-width="{width}" fill="none" '
                        f'stroke-opacity="{a:.2f}" stroke-linecap="round"{extra}/>')
        return out

    N = 240
    body = (f'<defs><radialGradient id="sph" cx="40%" cy="35%" r="70%"><stop offset="0" stop-color="#ffffff"/>'
            f'<stop offset="1" stop-color="#dfe5f1"/></radialGradient></defs>'
            f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="url(#sph)" stroke="{NAVY}" stroke-width="1.6"/>')
    for k in range(6):                                   # meridians
        ph = k * math.pi / 6
        pts = [(math.cos(t) * math.cos(ph), math.cos(t) * math.sin(ph), math.sin(t))
               for t in (2 * math.pi * i / N for i in range(N + 1))]
        body += curve(pts, GREY, 0.8, alpha=0.5)
    for r in range(1, 9):
        h, rho = math.sqrt(1 - 1 / r), 1 / math.sqrt(r)
        pts = [(rho * math.cos(t), rho * math.sin(t), h) for t in (2 * math.pi * i / N for i in range(N + 1))]
        body += curve(pts, RED, 2.4 if r in (1, 2, 8) else 1.3, alpha=1 if r in (1, 2, 8) else 0.6)
    X, Y = proj(0, 0, 1)
    body += f'<circle cx="{X:.1f}" cy="{Y:.1f}" r="3" fill="{NAVY}"/>'
    for r, lab in ((1, "r = 1, harmonic"), (2, "r = 2, biharmonic"), (8, "r = 8")):
        h, rho = math.sqrt(1 - 1 / r), 1 / math.sqrt(r)
        X, Y = proj(rho, 0, h)
        body += text(X + (34 if r == 8 else 10), Y + (2 if r == 8 else 6), lab, 19, RED, anchor="start")
    save("r-harmonic-parallels.svg", svg(body))


def chm_family(k=2, t=0.8, c=1.065926062):
    """A genus-two member of the family Sigma_{k,t} of I. I. Onnis, B. C. Valerio, J. A. M. Vilhena,
    Ann. Mat. Pura Appl. 204 (2025), 2433-2451 (their Fig. 2b): t = 1 gives the Costa-Hoffman-Meeks surface.
    Weierstrass data on w^(k+1) = z^k (z^2-1):  g = c (z^2-1)/((z^2-t^2) w),  eta = (z^2-t^2)^2/(z^2-1)^2 (z/w)^k dz,
    with c = c(k,t) from their formula (33). One fundamental piece (z in the first quadrant) is computed and
    the other 11 are obtained with the symmetry group (shown in navy; the computed piece is in red)."""
    import cmath
    gx = [(-0.9324695142, 0.1713244924), (-0.6612093865, 0.3607615730), (-0.2386191861, 0.4679139346),
          (0.2386191861, 0.4679139346), (0.6612093865, 0.3607615730), (0.9324695142, 0.1713244924)]

    def phi(z):
        w = cmath.exp((k * cmath.log(z) + cmath.log(z * z - 1)) / (k + 1))
        z2 = z * z
        eta = (z2 - t * t) ** 2 / (z2 - 1) ** 2 * (z / w) ** k
        g2eta = c * c * z ** k / w ** (k + 2)
        return ((eta - g2eta) / 2, 1j * (eta + g2eta) / 2, c * (z2 - t * t) / (z2 - 1) ** 2)

    def X(z, base=1j, M=30):  # Re of the integral from i to z along a segment, finer near z
        s = [0j, 0j, 0j]
        nodes = [1 - (1 - m / M) ** 3 for m in range(M + 1)]
        for a, b in zip(nodes, nodes[1:]):
            p, q = base + (z - base) * a, base + (z - base) * b
            h, m = (q - p) / 2, (p + q) / 2
            for x, wt in gx:
                f = phi(m + h * x)
                for i in range(3):
                    s[i] += wt * h * f[i]
        return [v.real for v in s]

    th = math.pi / (k + 1)
    # translate so that z > 1 maps into the plane x2 = 0 and 0 < z < 1 into the vertical plane at angle -theta
    s1 = [X(complex(1.3 + 0.3 * i, 0)) for i in range(8)]
    s2 = [X(complex(0.1 + 0.1 * i, 0)) for i in range(8)]
    b2 = sum(p[1] for p in s1) / len(s1)
    b1 = sum(math.sin(th) * p[0] + math.cos(th) * (p[1] - b2) for p in s2) / len(s2) / math.sin(th)
    tr = lambda p: (p[0] - b1, p[1] - b2, p[2])
    d = tr(X(3j))                      # the imaginary axis maps to a straight line through the origin
    n = math.hypot(d[0], d[1])
    d = (d[0] / n, d[1] / n, 0)

    # bipolar coordinates on the first quadrant: tau -> infinity is the end z = 1; |z| <= R cuts the planar end
    R, tau_max, ns, nt = 6.0, 2.6, 20, 16
    bip = lambda sg, tu: 1j / cmath.tan((sg + 1j * tu) / 2)
    G = []
    for i in range(ns):
        sg = 1e-6 + (math.pi - 2e-6) * i / (ns - 1)
        row = []
        for j in range(nt):
            z = bip(sg, tau_max * j / (nt - 1))
            row.append(tr(X(z if abs(z) <= R else z * R / abs(z))))
        G.append(row)

    def refl(a):
        cc, ss = math.cos(2 * a), math.sin(2 * a)
        return ((cc, ss, 0), (ss, -cc, 0), (0, 0, 1))
    half = tuple(tuple(2 * d[i] * d[j] - (i == j) for j in range(3)) for i in range(3))
    mul = lambda A, B: tuple(tuple(sum(A[i][q] * B[q][j] for q in range(3)) for j in range(3)) for i in range(3))
    key = lambda A: tuple(round(x, 6) for r in A for x in r)
    I = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
    group, todo = {key(I): I}, [I]
    while todo:
        A = todo.pop()
        for g in (refl(0), refl(-th), half):
            B = mul(g, A)
            if key(B) not in group:
                group[key(B)] = B
                todo.append(B)

    v = View(rot=0.3, tilt=0.42, scale=90, cy=228)
    light = (-0.35, -0.55, 0.76)
    ln = math.sqrt(sum(x * x for x in light))
    light = [x / ln for x in light]

    def mix(c1, c2, a):
        h = lambda col: [int(col[i:i + 2], 16) for i in (1, 3, 5)]
        return "#" + "".join(f"{round(x + (y - x) * a):02x}" for x, y in zip(h(c1), h(c2)))

    polys = []
    for A in group.values():
        piece = A == I
        app = lambda p: tuple(sum(A[i][q] * p[q] for q in range(3)) for i in range(3))
        for i in range(ns - 1):
            for j in range(nt - 1):
                quad = [app(p) for p in (G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1])]
                P = [v.p(p) for p in quad]
                a = [quad[2][q] - quad[0][q] for q in range(3)]
                b = [quad[3][q] - quad[1][q] for q in range(3)]
                nr = (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
                sh = abs(sum(nr[q] * light[q] for q in range(3))) / (math.sqrt(sum(x * x for x in nr)) or 1)
                col = mix("#ffffff", RED, 0.30 + 0.55 * (1 - sh)) if piece else mix("#ffffff", NAVY, 0.12 + 0.62 * (1 - sh))
                polys.append((sum(p[2] for p in P) / 4, P, col))
    polys.sort(key=lambda x: -x[0])     # painter's algorithm: back to front
    body = "".join(f'<path d="M{P[0][0]:.0f} {P[0][1]:.0f}L{P[1][0]:.0f} {P[1][1]:.0f}L{P[2][0]:.0f} {P[2][1]:.0f}'
                   f'L{P[3][0]:.0f} {P[3][1]:.0f}Z" fill="{col}" stroke="{col}" stroke-width=".6"/>' for _, P, col in polys)
    save("chm-genus-two.svg", svg(body))


def biharmonic_parallel():
    """The surface of revolution N^2 with profile (a, 0, tan(a - pi/2)), 0 < a < pi: the parallel of
    radius a is never harmonic, and it is biharmonic when sin^4 a + 2 a cot a + 1 = 0 (in red)."""
    f = lambda a: math.sin(a) ** 4 + 2 * a / math.tan(a) + 1
    lo, hi = 1.6, 3.0
    for _ in range(80):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if f(m) > 0 else (lo, m)
    a0 = lo
    cx, cy = 372, 186
    v = View(rot=0.0, tilt=0.30, scale=66, cx=cx, cy=cy)
    P = lambda a, u: (a * math.cos(u), a * math.sin(u), -1 / math.tan(a))
    amin, amax = 0.27, 2.62
    zs = lin(-1 / math.tan(amin), -1 / math.tan(amax), 13)
    alphas = [math.atan2(1, -z) for z in zs]          # parallels equally spaced in height
    curves = [[P(a, u) for u in lin(0, 2 * math.pi, 90)] for a in alphas]
    curves += [[P(a, u) for a in lin(amin, amax, 60)] for u in lin(0, 2 * math.pi, 32)[:-1]]
    body, rng = wire(v, curves, NAVY, 1, 0.12, 0.85)
    # the biharmonic parallel: solid in front, dashed behind
    zc = v.p((0, 0, -1 / math.tan(a0)))[2]
    front, back = "", ""
    pts = [v.p(P(a0, u)) for u in lin(0, 2 * math.pi, 120)]
    for p1, p2 in zip(pts, pts[1:]):
        seg = f"M{p1[0]:.1f} {p1[1]:.1f}L{p2[0]:.1f} {p2[1]:.1f}"
        if (p1[2] + p2[2]) / 2 <= zc:
            front += seg
        else:
            back += seg
    body += (f'<path d="{back}" stroke="{RED}" stroke-width="2" fill="none" stroke-dasharray="5 5" stroke-opacity=".8"/>'
             f'<path d="{front}" stroke="{RED}" stroke-width="3" fill="none" stroke-linecap="round"/>')
    # the circle S^1 and the map
    ox, oy = 64, v.p(P(a0, math.pi))[1]
    body += f'<circle cx="{ox}" cy="{oy}" r="32" stroke="{NAVY}" stroke-width="2.2" fill="none"/>'
    body += text(ox, oy - 50, "𝕊¹", 32, NAVY, italic=False)
    left = v.p(P(a0, math.pi))
    x1, x2, ya = ox + 48, left[0] - 12, left[1]
    body += (f'<path d="M{x1} {ya:.1f}L{x2 - 4:.1f} {ya:.1f}" stroke="{RED}" stroke-width="2.2"/>'
             + arrow_head(x2, ya, 0, RED, 12))
    body += (f'<text x="{(x1 + x2) / 2:.1f}" y="{ya + 34:.1f}" font-size="30" fill="{RED}" text-anchor="middle" '
             f'font-style="italic">φ<tspan font-size="20" dy="7">α₀</tspan></text>')
    top = v.p(P(amax, 0))
    body += text(top[0] - 4, top[1] - 18, "N²", 32, NAVY, anchor="end")
    right = v.p(P(a0, 0))
    body += text(596, right[1] + 44, f"α₀ ≈ {a0:.2f}", 24, RED, anchor="end")
    save("biharmonic-parallel.svg", svg(body))


def closed_biconservative():
    """S. Montaldo, A. Pampano, Comm. Anal. Geom. 31 (2023): closed profile curves in S^2 of the closed
    non-CMC biconservative surfaces of S^3 (their Fig. 2, (m,n) = (3,2) and (5,3)), seen from the pole.
    With rho = 1 and u = kappa^(1/2):
    u_s^2 = (4/9) u^2 (16 d u^3 - 9 u^4 - 1), and d is fixed by the closure condition I(d) = 2 n pi / m."""
    def roots(d):
        Q = lambda u: 16 * d * u ** 3 - 9 * u ** 4 - 1
        def bis(a, b):
            fa = Q(a) > 0
            for _ in range(200):
                m = (a + b) / 2
                if (Q(m) > 0) == fa:
                    a = m
                else:
                    b = m
            return (a + b) / 2
        return bis(0, 4 * d / 3), bis(4 * d / 3, 4 * d)

    def period(d, N):  # u and the increments of psi over one period of the curvature
        b, a = roots(d)
        us, dps = [], []
        for i in range(N):
            th = 2 * math.pi * (i + 0.5) / N
            u = b + (a - b) * (1 - math.cos(th)) / 2
            P = (16 * d * u ** 3 - 9 * u ** 4 - 1) / ((u - b) * (a - u))
            us.append(u)
            dps.append(-18 * math.sqrt(d) * u ** 2.5 / ((16 * d * u ** 3 - 1) * math.sqrt(P)) * 2 * math.pi / N)
        return us, dps

    def solve(m, n):
        lo, hi = 27 ** 0.25 / 4 + 1e-9, 50
        for _ in range(60):
            mid = (lo + hi) / 2
            if -sum(period(mid, 2000)[1]) > 2 * n * math.pi / m:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    def curve(m, n, N):  # the profile curve in S^3: points (x1, x3, x4) (x2 = 0), one period after another
        d = solve(m, n)
        us, dps = period(d, N)
        pts, psi = [], 0.0
        for _ in range(m):
            for u, dp in zip(us, dps):
                psi += dp
                r = 1 / (4 * math.sqrt(d) * u ** 1.5)
                w = math.sqrt(16 * d * u ** 3 - 1) * r
                pts.append((r, w * math.sin(psi), w * math.cos(psi)))
        return pts + [pts[0]]

    body = ""
    # Fig. 2: the closed profile curves on S^2 (the axis of the rotation points up), one period in red
    for (m, n), (cx, cy) in (((3, 2), (152, 140)), ((5, 3), (448, 140))):
        v = View(rot=0.5, tilt=1.38, scale=128, cx=cx, cy=cy)
        g, rng = wire(v, sphere_grid((0, 0, 0), 1, 8, 16), GREY, 0.8, 0.10, 0.45)
        c = [(p[1], p[2], p[0]) for p in curve(m, n, 240)]
        per = len(c) // m
        rest, _ = wire(v, [c[per:]], NAVY, 2.2, 0.9, 0.9, rng)     # the curve lies in the visible hemisphere
        one, _ = wire(v, [c[:per + 1]], RED, 3.4, 1, 1, rng)
        body += f'<circle cx="{cx}" cy="{cy}" r="128" fill="none" stroke="{NAVY}" stroke-width="1"/>' + g + rest + one
        body += text(cx, cy + 165, f"m = {m}, n = {n}", 24, NAVY)

    save("closed-biconservative.svg", svg(body, h=330))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for fig in (harmonic_map, catenoid, contact_planes, reeb_component, fubini_study, hodge_diamond,
                double_complex, poincare_disc, loxodrome, enneper, hopf, nodal_square, nodal_disc,
                yang_baxter, biharmonic_torus, r_harmonic_parallels, chm_family, biharmonic_parallel, closed_biconservative):
        fig()
