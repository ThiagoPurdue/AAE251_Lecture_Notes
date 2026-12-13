"""Opening animation of Chapter 3, Aerodynamics (AAE251 Lecture Notes).

Three beats, as in common.py:
  0. Continuity in a wind tunnel, A_1 V_1 = A_2 V_2: side view of the front of a low-speed tunnel (settling
     chamber with screens, the contraction, the test section with an airfoil model, the start of the
     diffuser). White tracer streaks run along the streamlines; their speed is V2 A2 / A(x) everywhere.
  1. Induced drag, C_{D,i} = C_L^2 / (pi e AR): an airliner seen from behind, the two
     tip vortices rolling the wake up (left tip clockwise, right tip counterclockwise), and the downwash w
     between them.
  2. The drag polar, C_D = C_{D,0} + K C_L^2: the airliner polar of page 3.3 on C_D (horizontal) and C_L
     (vertical) axes; a marker climbs the polar while the line from the origin swings, and it stops where
     that line is tangent, at C_L* = sqrt(C_{D,0}/K), the maximum lift-to-drag ratio.
"""
import numpy as np
from manim import (DOWN, LEFT, RIGHT, UP, WHITE, Arrow, Dot, FadeIn, GrowArrow, MathTex, UpdateFromAlphaFunc,
                   VGroup, VMobject, linear, smooth)
from common import *

NUMBER = 3

# ------------------------------------------------------------------ slot 0: the wind tunnel
CR = 7.5                    # contraction ratio A1/A2 of the tunnel of page 3.1, worked example 1
H1 = 1.80                   # settling-chamber height on screen; square sections, so H2 = H1 / sqrt(CR)
X_LIP, X_SC0, X_SC1 = -1.70, -1.58, -1.00         # bellmouth lip, settling chamber
X_TS0, X_TS1, X_END = 0.45, 1.35, 1.70            # test section, start of the diffuser
DIFF_DEG = 2.5              # diffuser wall angle (page 3.1: less than about 3 deg)


def tunnel_height(x):
    """Full height of the duct at x: settling chamber, Bell and Mehta fifth-order contraction (page 3.1 figure
    code, tunnel.contraction_wall), test section, diffuser."""
    H2 = H1 / np.sqrt(CR)
    x = np.asarray(x, float)
    s = np.clip((x - X_SC1) / (X_TS0 - X_SC1), 0.0, 1.0)
    h = H1 - (H1 - H2) * (6 * s ** 5 - 15 * s ** 4 + 10 * s ** 3)
    return h + 2 * np.tan(np.radians(DIFF_DEG)) * np.clip(x - X_TS1, 0.0, None)


def wind_tunnel():
    """Returns (walls, details, streamlines, model outline, model fill, the tracer streaks and their update,
    the rate of the tracer time)."""
    xs = np.linspace(X_SC0, X_END, 300)
    hs = tunnel_height(xs)
    u = np.linspace(0.0, 1.0, 16)
    lip = [(X_LIP + (X_SC0 - X_LIP) * t, H1 / 2 + 0.13 * (1 - t) ** 2) for t in u]     # rounded bellmouth lip
    top = lip[:-1] + list(zip(xs, hs / 2))
    walls = VGroup(path(top), path([(x, -y) for x, y in top]))
    tick = 0.10
    details = VGroup(*[path([(x, tunnel_height(x) / 2), (x, tunnel_height(x) / 2 + tick)], GOLD, W_SUB)
                       for x in (X_SC1, X_TS0, X_TS1)],
                     *[path([(x, -tunnel_height(x) / 2), (x, -tunnel_height(x) / 2 - tick)], GOLD, W_SUB)
                       for x in (X_SC1, X_TS0, X_TS1)],
                     *[path([(x, -H1 / 2), (x, H1 / 2)], AGED, W_SUB) for x in (-1.38, -1.18)])  # screens

    # streamlines: one-dimensional flow in a duct of square sections, so each stays at the same fraction
    # of the local half-height
    etas = (-0.70, -0.30, 0.30, 0.70)
    lines = []
    for eta in etas:
        ln = path(list(zip(xs[::4], eta * hs[::4] / 2)) + [(xs[-1], eta * hs[-1] / 2)], GRAY, W_SUB)
        ln.set_stroke(color=[BLACK, GRAY, GRAY, GRAY, GRAY, BLACK], width=W_SUB)
        ln.set_sheen_direction(RIGHT)
        lines.append(ln)

    # airfoil model: NACA 2412, spanning the test section wall to wall, at 4 deg, at the middle of the section
    chord, alpha = 0.34, np.radians(4.0)
    m, p, t = 0.02, 0.4, 0.12
    beta = np.linspace(0, np.pi, 60)
    xc = (1 - np.cos(beta)) / 2
    yt = 5 * t * (0.2969 * np.sqrt(xc) - 0.1260 * xc - 0.3516 * xc ** 2 + 0.2843 * xc ** 3 - 0.1036 * xc ** 4)
    yc = np.where(xc < p, m / p ** 2 * (2 * p * xc - xc ** 2), m / (1 - p) ** 2 * (1 - 2 * p + 2 * p * xc - xc ** 2))
    dyc = np.where(xc < p, 2 * m / p ** 2 * (p - xc), 2 * m / (1 - p) ** 2 * (p - xc))
    th = np.arctan(dyc)
    up = np.c_[xc - yt * np.sin(th), yc + yt * np.cos(th)]
    lo = np.c_[xc + yt * np.sin(th), yc - yt * np.cos(th)]
    pts = np.r_[up[::-1], lo[1:]] - [0.25, 0.0]
    ca, sa = np.cos(-alpha), np.sin(-alpha)                     # nose up: the nose is on the left
    pts = pts @ np.array([[ca, sa], [-sa, ca]]) * chord + [0.5 * (X_TS0 + X_TS1), 0.0]   # quarter chord at the middle
    model = path(pts, GOLD, W_SUB, close=True)
    model_fill = model.copy().set_stroke(width=0).set_fill(GOLD, opacity=0.35)
    gap = min(abs(eta) * tunnel_height(x) / 2 for eta in etas for x in pts[:, 0]) - np.abs(pts[:, 1]).max()
    assert gap > 0.03                                           # the streamlines pass clear of the model

    # tracer streaks: time along the duct with V2 = 1 (one unit of length per unit of time in the test
    # section). Continuity: V(x) = V2 A2 / A(x), A = h^2 for square sections, so dt = dx / V = (h / H2)^2 dx.
    H2 = H1 / np.sqrt(CR)
    xt = np.linspace(X_SC0, X_END, 3000)
    tt = np.concatenate([[0.0], np.cumsum(0.5 * ((tunnel_height(xt[1:]) / H2) ** 2
                                                  + (tunnel_height(xt[:-1]) / H2) ** 2) * np.diff(xt))])
    x_of_t = lambda T: np.interp(T, tt, xt)
    period, streak, advance = 1.10, 0.40, 2 * 1.10              # time between streaks, streak duration, time run
    n_per = int(np.ceil(tt[-1] / period)) + 3
    pool = VGroup(*[VMobject(stroke_color=WHITE, stroke_width=W_SUB + 0.5) for _ in range(len(etas) * n_per)])
    fade = 0.28

    def place(group, T_now, shown):
        k = 0
        for j, eta in enumerate(etas):
            phase = period * (0.0, 0.55, 0.20, 0.75)[j]
            for n in range(n_per):
                t0 = (T_now + phase + n * period) % (n_per * period) - period
                a, b = x_of_t(np.clip(t0, 0, tt[-1])), x_of_t(np.clip(t0 + streak, 0, tt[-1]))
                xx = np.linspace(a, b, 10) if b > a + 1e-4 else np.array([a, a + 1e-4])
                pts3 = [np.array([x, eta * tunnel_height(x) / 2, 0.0]) for x in xx]
                mid = 0.5 * (a + b)
                op = shown * unit((mid - X_SC0) / fade) * unit((X_END - mid) / fade)
                if b <= a + 1e-4:
                    op = 0.0
                group[k].set_points_as_corners(pts3).set_stroke(WHITE, opacity=op)
                k += 1

    def update(origin):
        def f(group, alpha):
            group.shift(-origin)
            place(group, alpha * advance, unit(alpha / 0.25))
            group.shift(origin)
        return f

    # assert continuity on the drawn duct and the motion: speed of a streak point (from the motion) times the
    # area (from the drawn wall, square section, A = h^2) is the same in the settling chamber, at the middle
    # of the contraction and in the test section, and the speed ratio V2/V1 equals the drawn area ratio
    wall = top[len(lip) - 1:]
    wx, wy = np.array([q[0] for q in wall]), np.array([q[1] for q in wall])
    h_drawn = lambda x: 2 * np.interp(x, wx, wy)

    def speed(x):                                               # from the motion x(t) of the streaks
        T = np.interp(x, xt, tt)
        dT = 1e-3
        return (x_of_t(T + dT) - x_of_t(T - dT)) / (2 * dT)
    stations = (-1.3, 0.5 * (X_SC1 + X_TS0), 0.5 * (X_TS0 + X_TS1))
    VA = [speed(x) * h_drawn(x) ** 2 for x in stations]
    assert max(VA) / min(VA) < 1.01, VA
    ratio_drawn = (h_drawn(stations[0]) / h_drawn(stations[2])) ** 2
    assert abs(speed(stations[2]) / speed(stations[0]) - ratio_drawn) < 0.01 * ratio_drawn
    assert abs(ratio_drawn - CR) < 0.01 * CR
    return walls, details, VGroup(*lines), model, model_fill, pool, place, update


# ------------------------------------------------------------------ slot 1: finite wing and tip vortices
# Seen from behind, as on page 3.2 (figure of the tip vortices): the higher pressure below the wing drives air
# around each tip, under it, outboard, up and over the top inward, into a vortex just inboard of and above the
# tip; the left vortex turns clockwise, the right one counterclockwise; downwash between them.
SEMI, Y_ROOT, DIHEDRAL = 1.28, -0.10, 5.0                 # semispan, wing at the root, dihedral (deg)
FUS_C, FUS_R = np.array([0.0, 0.06]), 0.23                 # fuselage cross-section
X_CORE, Y_CORE = 1.10, 0.32                                # vortex centres: just inboard of and above each tip
X_ROOT = np.sqrt(FUS_R ** 2 - (Y_ROOT - FUS_C[1]) ** 2)    # the wing root meets the fuselage
Y_TIP = Y_ROOT + np.tan(np.radians(DIHEDRAL)) * (SEMI - X_ROOT)   # height of the tip
R_OUT = np.hypot(SEMI - X_CORE, Y_CORE - Y_TIP) - 0.05     # the spiral leaves the sheet just off the tip
START = np.arctan2(Y_TIP - Y_CORE, -(SEMI - X_CORE))       # angle from the left vortex centre to the left tip
R_CORE = 0.14                                              # vortex core


def omega(r):
    """Angular speed of a Lamb-Oseen vortex at radius r, in units of Gamma / (2 pi)."""
    r = np.maximum(r, 1e-6)
    return (1 - np.exp(-(r / R_CORE) ** 2)) / r ** 2


def spiral_points(center, sense, t):
    """A material line of the wake that left the trailing edge at the tip, wound by the
    vortex for a time t. sense = -1 clockwise (left tip seen from behind), +1 counterclockwise (right tip).
    The outer end stays where it leaves the sheet."""
    r = np.linspace(R_OUT, 0.004, 260)
    base = START if sense < 0 else np.pi - START               # mirror image for the right tip
    phi = base + sense * (omega(r) - omega(R_OUT)) * t
    return [np.array([center[0] + rr * np.cos(p), center[1] + rr * np.sin(p), 0.0]) for rr, p in zip(r, phi)]


def finite_wing(o):
    """Built in place in slot o. Returns (outlines, fills, spirals, their update, downwash arrow, its label)."""
    o = np.asarray(o, float)
    P = lambda x, y: (o[0] + x, o[1] + y)
    tan_d = np.tan(np.radians(DIHEDRAL))
    x0 = X_ROOT
    th = lambda x: 0.085 + (0.035 - 0.085) * (x - x0) / (SEMI - x0)   # thickness tapers to the tip
    surf = lambda x, side: Y_ROOT + tan_d * (x - x0) + side * th(x) / 2  # upper (+1) and lower (-1) surface

    def from_fuselage(side):                                  # each surface starts on the fuselage circle
        x = x0
        for _ in range(30):
            x = np.sqrt(FUS_R ** 2 - (surf(x, side) - FUS_C[1]) ** 2)
        return np.linspace(x, SEMI, 40)
    xu, xl = from_fuselage(1), from_fuselage(-1)
    tip = [(SEMI + 0.018 * np.sin(a), surf(SEMI, 0) + th(SEMI) / 2 * np.cos(a)) for a in np.linspace(0, np.pi, 9)]
    right = list(zip(xu, surf(xu, 1)))[:-1] + tip + list(zip(xl[::-1], surf(xl[::-1], -1)))[1:]
    halves = [[P(s * x, y) for x, y in right] for s in (-1, 1)]
    fus = Circle(radius=FUS_R, stroke_color=GOLD, stroke_width=W_MAIN).move_to([*P(*FUS_C), 0])
    fin_base = FUS_C[1] + FUS_R - 0.01
    fin = path([P(-0.035, fin_base), P(-0.013, 0.84), P(0.013, 0.84), P(0.035, fin_base)], GOLD, W_SUB)
    tails = [path([P(s * 0.03, 0.385), P(s * 0.50, 0.405), P(s * 0.50, 0.385), P(s * 0.03, 0.360)], GOLD, W_SUB)
             for s in (-1, 1)]
    wings = [path(h, GOLD, W_MAIN) for h in halves]           # open at the root, where the fuselage hides it
    outlines = VGroup(*wings, fus, fin, *tails)
    fills = [path(h, close=True).set_stroke(width=0).set_fill(GOLD, opacity=0.22) for h in halves]
    fills.append(fus.copy().set_stroke(width=0).set_fill(GOLD, opacity=0.22))

    full = omega(1e-4) - omega(R_OUT)                          # winding of the whole line per unit time
    t0, t1 = 0.8 * 2 * np.pi / full, 2.3 * 2 * np.pi / full   # 0.8 turn when drawn, 2.3 turns after
    cores = [o + np.array([s * X_CORE, Y_CORE, 0.0]) for s in (-1, 1)]
    spirals = VGroup(*[path([q[:2] for q in spiral_points(c, s, t0)], GOLD, W_SUB) for c, s in zip(cores, (-1, 1))])

    def update(group, alpha):
        t = t0 + (t1 - t0) * alpha
        for m, c, s in zip(group, cores, (-1, 1)):
            m.set_points_as_corners(spiral_points(c, s, t))

    # the spirals never touch the wing, drawn or wound
    wing_pts = np.array([p for h in halves for p in h])
    for t in (t0, t1):
        for c, s in zip(cores, (-1, 1)):
            q = np.array(spiral_points(c, s, t))[:, :2]
            assert np.min(np.linalg.norm(q[:, None, :] - wing_pts[None, :, :], axis=2)) > 0.025
    # the sense of the motion, measured on the drawn spirals: the same point of each spiral at two instants.
    # Left tip clockwise, right tip counterclockwise, seen from behind.
    senses = []
    for c, s in zip(cores, (-1, 1)):
        k = 150
        a, b = spiral_points(c, s, 0.2)[k] - c, spiral_points(c, s, 0.2005)[k] - c
        senses.append(np.sign(np.cross(a, b - a)[2]))
    assert senses == [-1, 1]

    def induced(p):                                            # velocity of the two drawn vortices at p
        v = np.zeros(3)
        for c, sg in zip(cores, senses):
            d = p - c
            v += sg * omega(np.linalg.norm(d)) * np.array([-d[1], d[0], 0.0])
        return v
    # with these senses the air goes up outboard of each tip (from the high pressure below the wing to the low
    # pressure above, page 3.2) and down between the vortices, where the arrow points
    assert all(induced(c + np.array([s * 0.5, 0.0, 0.0]))[1] > 0 for c, s in zip(cores, (-1, 1)))
    arrow = Arrow([*P(0, -0.32), 0], [*P(0, -1.02), 0], buff=0, color=WHITE, stroke_width=W_MAIN,
                  max_tip_length_to_length_ratio=0.25)
    assert induced(arrow.get_center())[1] < 0 and arrow.get_end()[1] < arrow.get_start()[1]
    label = MathTex("w", color=WHITE).scale(0.62).next_to(arrow, RIGHT, buff=0.12)
    return outlines, fills, spirals, update, arrow, label


# ------------------------------------------------------------------ slot 2: the drag polar
CD0, E, SPAN, AREA = 0.017, 0.85, 54.0, 300.0             # airliner of page 3.3, worked example 1
K = 1 / (np.pi * E * SPAN ** 2 / AREA)
CD_MAX, CL_MAX = 0.11, 1.5                                 # axis ranges of the page's tangent figure
AX_W, AX_H = 3.0, 2.2                                      # screen size of those ranges
ORIGIN2 = np.array([-1.50, -1.08, 0.0])                    # origin of the axes in the box


def drag_polar(o):
    """Built in place in slot o. Returns (axes, labels, polar, marker, ray, update of the marker, update of
    the ray)."""
    assert abs(K - 0.038527) < 1e-5                            # the page's K
    ORIGIN = ORIGIN2 + o

    def to_screen(CD, CL):
        return ORIGIN + np.array([CD / CD_MAX * AX_W, CL / CL_MAX * AX_H, 0.0])
    axes = VGroup(path([ORIGIN[:2], (ORIGIN + [AX_W + 0.12, 0, 0])[:2]], GRAY, W_SUB),
                  path([ORIGIN[:2], (ORIGIN + [0, AX_H + 0.12, 0])[:2]], GRAY, W_SUB))
    lab_d = MathTex("C_D", color=GRAY).scale(0.55).next_to(ORIGIN + [AX_W + 0.12, 0, 0], UP, buff=0.10).shift(LEFT * 0.12)
    lab_l = MathTex("C_L", color=GRAY).scale(0.55).next_to(ORIGIN + [0, AX_H + 0.12, 0], RIGHT, buff=0.12).shift(DOWN * 0.10)
    CL = np.linspace(0.0, CL_MAX, 301)
    pts = [to_screen(CD0 + K * c ** 2, c) for c in CL]       # computed from the equation on screen
    polar = path([p[:2] for p in pts], GOLD, W_MAIN)
    CL_star = np.sqrt(CD0 / K)
    reach = 1.55                                               # the line runs on past the marker

    def state(c):
        p = to_screen(CD0 + K * c ** 2, c)
        return p, ORIGIN + reach * (p - ORIGIN)
    p0, e0 = state(0.0)
    marker = Dot(p0, radius=0.075, color=WHITE)
    ray = Line(ORIGIN, e0, stroke_color=WHITE, stroke_width=W_SUB)

    def update_marker(m, a):
        m.move_to(state(CL_star * a)[0])

    def update_ray(m, a):
        m.put_start_and_end_on(ORIGIN, state(CL_star * a)[1] + 1e-6 * UP)

    # at the stop: C_L read back from the marker's screen position is sqrt(C_D0/K); the line from the origin
    # has the slope of the drawn polar at the marker (tangent) and no drawn point of the polar lies above it
    p_end, e_end = state(CL_star)
    CL_read = (p_end[1] - ORIGIN[1]) / AX_H * CL_MAX
    assert abs(CL_read - np.sqrt(CD0 / K)) < 1e-9 and abs(CL_read - 0.6643) < 5e-4
    P = np.array(pts)
    i = int(np.argmin(np.abs(P[:, 1] - p_end[1])))
    slope_polar = (P[i + 1, 1] - P[i - 1, 1]) / (P[i + 1, 0] - P[i - 1, 0])
    slope_ray = (e_end[1] - ORIGIN[1]) / (e_end[0] - ORIGIN[0])
    assert abs(slope_polar - slope_ray) < 0.01 * slope_ray
    rel = P - ORIGIN
    assert np.max(rel[1:, 1] / rel[1:, 0]) <= slope_ray * (1 + 1e-4)
    return axes, VGroup(lab_d, lab_l), polar, marker, ray, update_marker, update_ray


# ------------------------------------------------------------------ the scene
class Chapter3(ChapterOpening):
    NUMBER = NUMBER

    def construct(self):
        self.lead()

        # 0. wind-tunnels.md, "Test-section speed from a manometer" (Continuity): A_1 V_1 = A_2 V_2
        walls, details, lines, model, model_fill, pool, place, upd0 = wind_tunnel()
        o0 = slot(0)
        tunnel = VGroup(walls, details, lines, model, model_fill, pool)
        place(pool, 0.0, 0.0)
        tunnel.shift(o0)
        assert in_box(VGroup(walls, details, lines, model), 0)
        self.beat(0, r"A_1 V_1 = A_2 V_2", [*walls, *lines, *details, model], [model_fill])
        self.add(pool)
        self.play_for(0.7, UpdateFromAlphaFunc(pool, upd0(o0), rate_func=linear))
        assert in_box(VGroup(walls, lines, pool), 0)

        # 1. airfoil-and-finite-wing.md, "Induced drag" (eq-p32-cdi): C_{D,i} = C_L^2 / (pi e AR)
        outlines, wfills, spirals, upd1, arrow, label = finite_wing(slot(1))
        assert in_box(VGroup(outlines, spirals, arrow, label), 1)
        self.beat(1, r"C_{D,i} = \frac{C_L^2}{\pi e\,\textit{AR}}", [*outlines, *spirals], wfills)
        self.play_for(0.6, UpdateFromAlphaFunc(spirals, upd1, rate_func=smooth),
                      GrowArrow(arrow, rate_func=smooth), FadeIn(label, rate_func=lambda a: unit(2 * a - 1)))
        assert in_box(VGroup(outlines, spirals, arrow, label), 1)

        # 2. drag-polar.md, "The drag polar" (eq-p33-polar): C_D = C_{D,0} + K C_L^2
        axes, labels, polar, marker, ray, upd_m, upd_r = drag_polar(slot(2))
        assert in_box(VGroup(axes, labels, polar), 2)
        self.beat(2, r"C_D = C_{D,0} + K C_L^2", [*axes, polar, ray, marker], [labels])
        self.play_for(0.6, UpdateFromAlphaFunc(marker, upd_m, rate_func=smooth),
                      UpdateFromAlphaFunc(ray, upd_r, rate_func=smooth))
        assert in_box(VGroup(axes, labels, polar, marker, ray), 2)

        self.title()
