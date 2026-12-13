"""Opening animation of Chapter 1, Systems Engineering and Fundamental Thoughts.

Three equations of the chapter, each handed to a drawing that moves as the equation says:
  0. the temperature of a layer of the standard atmosphere; the profile of the layers, a marker climbs it;
  1. Bernoulli's equation; a pitot-static tube in a flow, joined to a U-tube manometer;
  2. the takeoff weight equation of the sizing method; a mission profile flown while a weight bar falls.
"""
import numpy as np
from manim import DOWN, LEFT, RIGHT, UP, Dot, FadeIn, Line, MathTex, Polygon, Rectangle, ShowPassingFlash, \
    UpdateFromAlphaFunc, VGroup, VMobject, rate_functions
from common import *

# ------------------------------------------------------------------ 0. standard atmosphere
# standard-atmosphere.md, "Layers of the standard atmosphere", definition def-p14-layers:
#   T = T_1 + a (h - h_1); layer bases and lapse rates of table tbl-p14-layers (sea level to the stratopause).
TEX_ATM = r"T = T_1 + a\,(h - h_1)"
LAYERS = [(0.0, -0.0065), (11000.0, 0.0), (25000.0, 0.003), (47000.0, 0.0)]   # base h_1 (m), lapse rate a (K/m)
H_TOP, T_SEA = 53000.0, 288.16                                # top of the stratopause, sea-level temperature


def layer_temperature(h):
    """T(h) from the layer equation, each layer starting at the temperature where the one below ends."""
    T1 = T_SEA
    for k, (h1, a) in enumerate(LAYERS):
        h2 = LAYERS[k + 1][0] if k + 1 < len(LAYERS) else H_TOP
        if h <= h2:
            return T1 + a * (h - h1)
        T1 = T1 + a * (h2 - h1)
    raise ValueError(h)


def atmosphere_profile():
    """Temperature against altitude on thin gray axes. Returns (axes, profile, labels, marker, climb function)."""
    assert abs(layer_temperature(11000) - 216.66) < 1e-9       # the bases of table tbl-p14-layers
    assert abs(layer_temperature(47000) - 282.66) < 1e-9
    T_lo, T_hi, x0, x1 = 205.0, 295.0, -1.10, 1.25             # temperature axis (K) to screen
    y0, y1 = -1.05, 0.95                                       # altitude 0 to H_TOP to screen
    X = lambda T: x0 + (T - T_lo) / (T_hi - T_lo) * (x1 - x0)
    Y = lambda h: y0 + h / H_TOP * (y1 - y0)
    ox, oy = -1.30, y0                                         # corner of the axes: the T axis is the line h = 0
    axes = VGroup(Line([ox, oy, 0], [1.42, oy, 0]), Line([ox, oy, 0], [ox, 1.08, 0]))
    axes.set_stroke(GRAY, W_SUB)
    hs = sorted({0.0, H_TOP, *[h1 for h1, _ in LAYERS]})
    profile = path([(X(layer_temperature(h)), Y(h)) for h in hs], GOLD, W_MAIN)
    assert abs(profile.get_start()[1] - axes[0].get_start()[1]) < 1e-9   # sea level lies on the T axis
    t_lab = MathTex("T", color=GRAY).scale(0.55).next_to(axes[0].get_end(), DOWN, buff=0.10).shift(LEFT * 0.06)
    h_lab = MathTex("h", color=GRAY).scale(0.55).next_to(axes[1].get_end(), LEFT, buff=0.10).shift(DOWN * 0.06)
    marker = Dot([X(T_SEA), Y(0.0), 0], radius=0.075, color=WHITE)

    def climb(alpha):                                          # a steady rate of climb: h grows linearly with time
        h = unit(alpha) * H_TOP
        return np.array([X(layer_temperature(h)), Y(h), 0.0])

    pts = np.vstack([profile.get_start_anchors(), profile.get_end_anchors()[-1:]])   # the drawn profile
    for alpha in np.linspace(0, 1, 41):                        # the marker is on the drawn profile at every moment
        p = climb(alpha)
        k = int(np.searchsorted(pts[:, 1], p[1], side="left"))
        k = min(max(k, 1), len(pts) - 1)
        a, b = pts[k - 1], pts[k]
        s = 0.0 if abs(b[1] - a[1]) < 1e-12 else (p[1] - a[1]) / (b[1] - a[1])
        assert abs(a[0] + s * (b[0] - a[0]) - p[0]) < 1e-6
    ys = [climb(a)[1] for a in np.linspace(0, 1, 11)]
    assert np.allclose(np.diff(ys), ys[1] - ys[0])             # equal steps of altitude in equal times
    return axes, profile, VGroup(t_lab, h_lab), marker, climb


# ------------------------------------------------------------------ 1. pitot-static tube and manometer
# bernoulli-and-pitot-static.md, "Bernoulli's equation", eq-p15-bernoulli. The manometer is eq-p15-manometer,
# Delta p = rho_l g Delta h, and the pitot-static tube reads p_0 - p = q ("The pitot-static tube").
TEX_BERN = r"p_1 + \tfrac12 \rho V_1^2 = p_2 + \tfrac12 \rho V_2^2"
RHO_AIR, RHO_WATER, G0 = 1.2250, 1000.0, 9.81                 # sea-level air, water manometer, g (m/s^2)
K_SPEED = 0.12                                                # screen units per second for each m/s of flow
K_HEIGHT = 2.5                                                # screen units per meter of water column
T_PITOT = 0.6                                                 # seconds of the action


def pitot_manometer(center):
    """Ideal flow past a round-nosed probe (a Rankine half-body: a source in a uniform stream), the probe and a
    U-tube water manometer between its nose (total pressure) and its static chamber.
    Returns (lines, fills, streamlines, particle, particle motion, pulse rates, manometer update, labels)."""
    cx, cy = center[0], center[1]
    ax_y, half = 0.30, 0.13                                    # probe axis (relative) and half-width far behind the nose
    m = 2 * half                                               # source strength for U = 1: half-width = m / (2 U)
    b = m / (2 * np.pi)                                        # nose to source distance
    x_nose, x_back = -0.55, 1.25
    xs_src = x_nose + b                                        # the source, on the axis
    x_in, x_out = -1.72, 0.62                                  # the streamlines run between these x
    P = lambda x, y: np.array([cx + x, cy + y, 0.0])

    def velocity(x, y):                                        # relative to the source, U = 1
        r2 = x * x + y * y
        return 1 + m / (2 * np.pi) * x / r2, m / (2 * np.pi) * y / r2

    # the probe: the dividing streamline psi = m / 2, closed at its back
    th = np.linspace(np.pi - 1e-4, 0.02, 3000)
    yb = m * (np.pi - th) / (2 * np.pi)
    xb = yb / np.tan(th)
    keep = xb + xs_src <= x_back
    upper = [(x + xs_src, y) for x, y in zip(xb[keep], yb[keep])][::20]
    upper.append((x_back, upper[-1][1]))
    assert abs(upper[0][0] - x_nose) < 1e-3 and abs(upper[-1][1] - half) < 0.01
    probe = path([(x, ax_y + y) for x, y in upper[::-1]] + [(x, ax_y - y) for x, y in upper[1:]], GOLD, W_MAIN)
    probe.shift([cx, cy, 0])
    probe_fill = probe.copy().set_stroke(width=0).set_fill(GOLD, opacity=0.18)
    total_tube = path([(x_nose + 0.02, ax_y), (x_back, ax_y), (1.45, ax_y), (1.45, -0.15)], GOLD, W_SUB).shift([cx, cy, 0])
    static_tube = path([(0.85, ax_y - half), (0.85, -0.15)], GOLD, W_SUB).shift([cx, cy, 0])
    port_x = x_nose + 3 * 2 * half                             # static ports three diameters behind the nose
    ports = VGroup(*[path([(port_x, ax_y + s * (half - 0.05)), (port_x, ax_y + s * (half + 0.0))], GOLD, W_SUB)
                     for s in (1, -1)]).shift([cx, cy, 0])

    # streamlines of equal steps of the stream function above and below the probe
    lines, transit = [], []
    for k in (0.15, 0.32, 0.52):
        for side in (1, -1):
            th = np.linspace(np.pi - 1e-3, 1e-3, 20000)
            y = (k + m * (np.pi - th) / (2 * np.pi))           # psi = m/2 + k, U = 1
            x = y / np.tan(th)
            sel = (x + xs_src >= x_in) & (x + xs_src <= x_out)
            x, y = x[sel], y[sel]
            assert np.all(np.hypot(x, y) > b)                  # a streamline never enters the probe
            u, v = velocity(x, y)
            ds = np.hypot(np.diff(x), np.diff(y))
            t = np.concatenate([[0.0], np.cumsum(ds / np.hypot(u[:-1] + u[1:], v[:-1] + v[1:]) * 2)])
            idx = np.unique(np.concatenate([np.arange(0, len(x), 150), [len(x) - 1]]))
            pts = [(xx + xs_src, ax_y + side * yy) for xx, yy in zip(x[idx], y[idx])]
            line = path(pts, GRAY, W_SUB).shift([cx, cy, 0])
            line.set_stroke(color=[BLACK, GRAY, GRAY, GRAY, BLACK], width=W_SUB)
            line.set_sheen_direction(RIGHT)
            lines.append(line)
            transit.append(t[idx])
    stag = path([(x_in, ax_y), (x_nose, ax_y)], GRAY, W_SUB).shift([cx, cy, 0])
    stag.set_stroke(color=[BLACK, GRAY, GRAY, GRAY], width=W_SUB).set_sheen_direction(RIGHT)

    # the particle on the stagnation streamline: dx/dt = u(x) = U (1 - b / |x|), it comes to rest at the nose
    r_dot = 0.065
    x_stop = x_nose - r_dot                                    # the particle touches the nose
    xx = np.linspace(x_in + 0.08, x_stop, 4000) - xs_src
    uu = 1 - b / np.abs(xx)
    tt = np.concatenate([[0.0], np.cumsum(np.diff(xx) * 2 / (uu[:-1] + uu[1:]))])

    tw = 0.45                                                  # time width of a pulse (fraction of its line)
    ends = [(tk[-1], (1.0 / (len(tk) - 1)) / (tk[-1] - tk[-2])) for tk in transit]
    t_all = max(t_end + tw / slope for t_end, slope in ends)   # every pulse leaves its line before the end
    assert tt[-1] < t_all

    def make(tk, t_end, slope):
        f = np.linspace(0, 1, len(tk))
        def rate(a):
            T = unit(a) * t_all
            F = float(np.interp(T, tk, f)) if T <= t_end else 1 + (T - t_end) * slope
            return unit(F / (1 + tw))
        return rate
    rates = [make(tk, *e) for tk, e in zip(transit, ends)]

    particle = Dot(P(xx[0] + xs_src, ax_y), radius=r_dot, color=WHITE)

    def particle_at(a):
        return P(float(np.interp(unit(a) * t_all, tt, xx)) + xs_src, ax_y)

    # the flow speed of the pulses, measured from the particle while it is far from the probe
    U_screen = t_all / T_PITOT                                 # screen units per second for U = 1
    a1, a2 = 0.01, 0.03
    x1, x2 = particle_at(a1)[0] - cx - xs_src, particle_at(a2)[0] - cx - xs_src
    u_mid = 1 - b / abs(0.5 * (x1 + x2))
    speed = (x2 - x1) / ((a2 - a1) * T_PITOT) / u_mid          # free-stream speed of the drawing, units per second
    assert abs(speed - U_screen) < 0.01 * U_screen
    p_end = particle_at(1.0)
    assert abs(p_end[0] - (cx + x_stop)) < 1e-3                # at rest against the nose, at the stagnation point
    v_end = (particle_at(1.0)[0] - particle_at(0.98)[0]) / (0.02 * T_PITOT)
    assert v_end < 0.01 * U_screen
    V_inf = speed / K_SPEED                                    # m/s
    q = 0.5 * RHO_AIR * V_inf ** 2                             # p_0 - p, Pa
    dh = q / (RHO_WATER * G0) * K_HEIGHT                       # the column difference on screen

    # the U-tube: legs at x = 0.85 (static) and 1.45 (total), bend below
    xl, xr, bore, y_top, y_bend, rest = 0.85, 1.45, 0.09, -0.15, -0.88, -0.56
    rc = (xr - xl) / 2
    xm = (xl + xr) / 2
    arc = lambda r, n=40: [(xm - r * np.cos(t), y_bend - r * np.sin(t)) for t in np.linspace(0, np.pi, n)]
    ro, ri = rc + bore / 2, rc - bore / 2
    walls = VGroup(path([(xm - ro, y_top)] + arc(ro) + [(xm + ro, y_top)], GOLD, W_SUB),
                   path([(xm - ri, y_top)] + arc(ri) + [(xm + ri, y_top)], GOLD, W_SUB)).shift([cx, cy, 0])
    wf = bore - 0.02                                           # the water sits inside the walls
    bend = Polygon(*[P(x, y) for x, y in arc(rc + wf / 2)], *[P(x, y) for x, y in arc(rc - wf / 2)[::-1]],
                   stroke_width=0, fill_color=GOLD, fill_opacity=0.50)

    def column(x, level):
        r = Rectangle(width=wf, height=level - y_bend, stroke_width=0, fill_color=GOLD, fill_opacity=0.50)
        return r.move_to(P(x, 0.5 * (level + y_bend)))
    left, right = column(xl, rest), column(xr, rest)

    def levels(a):                                             # static leg rises, total leg falls, by dh / 2 each
        s = rate_functions.smooth(unit(a))
        return rest + 0.5 * dh * s, rest - 0.5 * dh * s

    marks = VGroup(Line(P(xl + bore / 2, rest), P(xr - bore / 2, rest)),
                   Line(P(xl + bore / 2, rest), P(xr - bore / 2, rest))).set_stroke(GRAY, W_SUB, opacity=0.0)
    label = MathTex(r"\Delta h", color=GRAY).scale(0.5)

    def update_manometer(group, a):
        hl, hr = levels(a)
        left.become(column(xl, hl))
        right.become(column(xr, hr))
        s = unit((a - 0.25) / 0.5)
        marks[0].put_start_and_end_on(P(xl + bore / 2 + 0.03, hl), P(xr - bore / 2 - 0.03, hl)).set_stroke(opacity=s)
        marks[1].put_start_and_end_on(P(xl + bore / 2 + 0.03, hr), P(xr - bore / 2 - 0.03, hr)).set_stroke(opacity=s)
        return group

    hl, hr = levels(1.0)
    label.move_to(P(xm, 0.5 * (hl + hr)))
    assert label.height < (hl - hr) - 0.12 and label.width < 2 * ri - 0.1

    def check_manometer():                                     # measure the drawn columns after the move
        drawn = left.get_top()[1] - right.get_top()[1]
        assert abs(drawn - q / (RHO_WATER * G0) * K_HEIGHT) < 1e-3
        assert left.get_top()[1] < cy + y_top - 0.05 and right.get_top()[1] > cy + y_bend
        return drawn / K_HEIGHT, V_inf, q

    lines_main = [stag, *lines, probe, ports, total_tube, static_tube, walls]
    fills = [probe_fill, bend, left, right]
    return (lines_main, fills, VGroup(*lines), particle, particle_at, rates, (VGroup(left, right, marks),
            update_manometer, check_manometer), VGroup(marks, label), tw)


# ------------------------------------------------------------------ 2. aircraft sizing
# aircraft-sizing.md, "Solving for the takeoff weight", eq-p16-w0 (written with W_f/W_0 and W_e/W_0 inline).
# The segments and their numbering are those of "Segments and weight fractions" (fig-p16-mission-profile):
# warm-up and takeoff, climb, cruise (with the first descent), loiter, landing (with the second descent).
TEX_SIZE = r"W_0 = \frac{W_\text{crew} + W_\text{payload}}{1 - W_f/W_0 - W_e/W_0}"
# Historical fractions of table tbl-p16-segments for takeoff, climb and landing; typical cruise and loiter
# fractions for a medium-range transport (Raymer computes them from the range and endurance equations).
FRACTIONS = (0.970, 0.985, 0.82, 0.98, 0.995)
H_BAR = 1.35                                                  # height of the weight bar at W_0
PITCH_MAX = np.radians(30.0)                                  # largest attitude of the aircraft marker


def plane_marker(pos, angle, length=0.38):
    """Small white side view of an aircraft, the middle of its belly on the point pos, nose along angle."""
    shape = np.array([(0.50, 0.03), (0.46, 0.07), (0.36, 0.10), (0.25, 0.11), (-0.30, 0.09), (-0.40, 0.30),
                      (-0.50, 0.30), (-0.50, 0.06), (-0.44, 0.0), (-0.30, -0.03), (0.30, -0.05), (0.44, -0.03)])
    shape = shape * length + np.array([0.0, 0.05 * length + 0.03])   # middle of the belly on the line
    c, s = np.cos(angle), np.sin(angle)
    pts = [pos + np.array([c * x - s * y, s * x + c * y, 0.0]) for x, y in shape]
    return Polygon(*pts, stroke_width=0, fill_color=WHITE, fill_opacity=1.0)


def mission_profile(center):
    """Mission profile over a ground line, segment ends 0 to 5, and a weight bar.
    Returns (lines, dots, fills, marker, label, flight update, check)."""
    cx, cy = center[0], center[1]
    g = -0.85                                                  # ground line (relative)
    cru, loi = 0.15, -0.33                                     # cruise and loiter altitudes
    corners = [(-1.48, g), (-1.22, g), (-0.62, cru), (0.30, cru), (0.50, loi), (0.76, loi), (0.94, g), (1.18, g)]
    ends = [0, 1, 2, 4, 5, 7]                                  # corners that end segments 0 to 5 (3 and 6 are descents)
    P = lambda x, y: np.array([cx + x, cy + y, 0.0])
    route = path(corners, GOLD, W_MAIN).shift([cx, cy, 0])
    ground = Line(P(-1.74, g), P(1.74, g)).set_stroke(GRAY, W_SUB)
    dots = VGroup(*[Dot(P(*corners[k]), radius=0.045, color=GOLD) for k in ends])

    pts = np.array([P(*c) for c in corners])
    seg = np.hypot(*np.diff(pts[:, :2], axis=0).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    s_end = cum[ends] / cum[-1]                                # fraction of the route at the end of each segment

    W_end = np.cumprod((1.0,) + FRACTIONS)                     # W_i / W_0 at the end of segment i

    def weight(s):                                             # W / W_0 along the route: each segment multiplies
        i = int(np.clip(np.searchsorted(s_end, s, side="right"), 1, 5))     # the weight by its fraction
        f = (s - s_end[i - 1]) / (s_end[i] - s_end[i - 1])
        return W_end[i - 1] * FRACTIONS[i - 1] ** unit(f)

    def where(s):                                              # point and heading at the fraction s of the route
        d = unit(s) * cum[-1]
        k = int(np.clip(np.searchsorted(cum, d, side="right") - 1, 0, len(seg) - 1))
        f = (d - cum[k]) / seg[k]
        p = pts[k] + f * (pts[k + 1] - pts[k])
        return p, np.arctan2(*(pts[k + 1] - pts[k])[1::-1])

    bx, bw, H0 = 1.56, 0.20, H_BAR                              # weight bar: centre x, width, height of W_0
    def bar(w):
        r = Rectangle(width=bw, height=H0 * w, stroke_color=GOLD, stroke_width=W_SUB, fill_color=GOLD,
                      fill_opacity=0.40)
        return r.move_to(P(bx, g + H0 * w / 2))
    weight_bar = bar(1.0)
    tick = Line(P(bx - bw / 2 - 0.04, g + H0), P(bx + bw / 2 + 0.04, g + H0)).set_stroke(GRAY, W_SUB)
    label = MathTex("W_0", color=GRAY).scale(0.55).next_to(tick, UP, buff=0.08)
    marker = plane_marker(where(0.0)[0], 0.0)

    def fly(group, a):
        p, ang = where(a)                                      # the profile is not to scale: the attitude of
        marker.become(plane_marker(p, float(np.clip(ang, -PITCH_MAX, PITCH_MAX))))   # the marker is limited
        weight_bar.become(bar(weight(unit(a))))
        return group

    def check():
        for i, s in enumerate(s_end):                          # the drawn bar at each segment end is the product
            fly(VGroup(), s)                                   # of the segment fractions up to that segment
            assert abs(weight_bar.height / H0 - np.prod(FRACTIONS[:i])) < 1e-9
            assert np.linalg.norm(where(s)[0] - P(*corners[ends[i]])) < 1e-9
            assert in_box(VGroup(marker, weight_bar), 2)
        fly(VGroup(), 0.0)
        return W_end[-1]

    lines = [ground, route, tick]
    return lines, dots, weight_bar, marker, label, fly, check


class Chapter1(ChapterOpening):
    NUMBER = 1

    def construct(self):
        self.lead()

        # ---- 0. the standard atmosphere: a marker climbs the temperature profile at a steady rate
        axes, profile, labels, marker, climb = atmosphere_profile()
        d0 = slot(0) - VGroup(axes, labels).get_center()
        for mob in (axes, profile, labels, marker):
            mob.shift(d0)
        assert in_box(VGroup(axes, profile, labels, marker), 0)
        start = marker.get_center()
        self.beat(0, TEX_ATM, [axes, profile], [labels, marker])
        self.play_for(0.6, UpdateFromAlphaFunc(marker, lambda mob, a: mob.move_to(climb(a) + d0)),
                      rate_func=rate_functions.linear)
        assert abs(marker.get_center()[1] - (climb(1.0) + d0)[1]) < 1e-9 and marker.get_center()[1] > start[1]
        assert in_box(VGroup(axes, profile, labels, marker), 0)

        # ---- 1. Bernoulli: flow pulses past a pitot-static tube, the particle on the axis stops at the nose,
        #         and the manometer columns move apart by the dynamic pressure
        lines, fills, streams, particle, particle_at, rates, mano, dims, tw = pitot_manometer(slot(1) + UP * 0.10)
        group1 = VGroup(*lines, *fills, particle)
        assert in_box(group1, 1)
        self.beat(1, TEX_BERN, lines, [*fills, particle])
        self.add(dims[0])
        manom, update_manometer, check_manometer = mano
        self.play_for(0.6, *[ShowPassingFlash(s.copy().set_stroke(GOLD, 3.0), time_width=tw, rate_func=r)
                             for s, r in zip(streams, rates)],
                      UpdateFromAlphaFunc(particle, lambda mob, a: mob.move_to(particle_at(a)),
                                          rate_func=rate_functions.linear),
                      UpdateFromAlphaFunc(manom, update_manometer, rate_func=rate_functions.linear),
                      FadeIn(dims[1], rate_func=lambda a: unit((a - 0.55) / 0.45)))
        dh_m, V_inf, q = check_manometer()
        assert in_box(VGroup(*lines, *fills, particle, dims), 1)

        # ---- 2. sizing: the aircraft flies the mission and its weight falls by each segment's fraction
        lines2, dots, weight_bar, plane, w_label, fly, check = mission_profile(slot(2))
        w5 = check()
        assert in_box(VGroup(*lines2, dots, weight_bar, plane, w_label), 2)
        self.beat(2, TEX_SIZE, lines2, [dots, weight_bar, plane, w_label])
        group2 = VGroup(plane, weight_bar)
        self.play_for(0.7, UpdateFromAlphaFunc(group2, fly), rate_func=rate_functions.linear)
        assert abs(weight_bar.height / H_BAR - w5) < 1e-9
        assert in_box(VGroup(*lines2, dots, weight_bar, plane, w_label), 2)

        self.title()
