"""Opening animation of Chapter 4, Rocket Design (AAE251 Lecture Notes).

Three beats:
  0. The thrust equation becomes a rocket thrust chamber in section, exit down: the exhaust leaves the bell and
     the thrust arrow grows upward.
  1. The rocket equation becomes a graph of delta-V against the mass ratio: a marker runs along the curve as the
     mass ratio grows at a steady rate, while a tank beside the graph shows the mass that is left.
  2. The staging sum becomes a two-stage rocket: stage 1 drops away and stage 2 lights its engine and climbs.

Render: see ../BRIEF.md. Draft:
    PYTHONDONTWRITEBYTECODE=1 manim render -r 960,540 --fps 30 --media_dir ../media_4 -o draft chapter_4.py Chapter4
"""
import math

import numpy as np
from manim import (DOWN, LEFT, RIGHT, UP, Arrow, FadeIn, GrowArrow, Rectangle,
                   ShowPassingFlash, UpdateFromAlphaFunc, VGroup, linear, smooth)
from common import *

# ------------------------------------------------------------------ the equations, as the pages print them
# Page 4.1, Thrust and Specific Impulse, section "The thrust equation" (eq-p41-thrust)
EQ_THRUST = r"F = \dot m V_e + (p_e - p_a)A_e"
# Page 4.2, The Rocket Equation, section "Deriving the rocket equation" (eq-p42-rocket, first line)
EQ_ROCKET = r"\Delta V = c\ln\frac{m_i}{m_f}"
# Page 4.3, Multistage Rockets, section "How a staged vehicle is described" (eq-p43-sum)
EQ_STAGES = r"\Delta V = \sum_k \Delta V_k"

T_ACT = (0.5, 0.7, 0.7)                                       # the three actions, whole frames, T_ACTS together
assert abs(sum(T_ACT) - T_ACTS) < 1e-9


# ================================================================== slot 0: the thrust chamber
# NASA SP-125 (Huzel and Huang), Figure 4-14: initial and final angles (deg) of the 80-percent parabolic bell
# against area ratio, as in the book's scripts/chapter_4/nozzle.py.
BELL_80_ANGLES = [(5.0, 21.5, 14.0), (10.0, 25.5, 11.0), (14.0, 27.4, 9.8), (20.0, 29.0, 9.0), (30.0, 31.0, 8.5),
                  (40.0, 32.0, 8.0), (50.0, 33.0, 7.5)]


def chamber_contour(r_t, area_ratio, contraction_ratio, L_star=45 * 0.0254, conv_angle=30.0, bell_fraction=0.8):
    """Inner contour (x, r) of a thrust chamber, flow in +x, throat at x = 0 (the construction of the book's
    scripts/chapter_4/drawing4.py, SP-125 Section 4.3): cylindrical chamber whose volume up to the throat is
    L_star A_t, converging cone with a fillet and a throat arc of 1.5 r_t, then an arc of 0.382 r_t and the
    80-percent parabolic bell to the exit radius r_t sqrt(area_ratio). r_t in metres."""
    Rt, Rc, Re = r_t, r_t * math.sqrt(contraction_ratio), r_t * math.sqrt(area_ratio)
    b = math.radians(conv_angle)
    phi = np.linspace(0.0, b, 16)
    up = np.c_[-1.5 * Rt * np.sin(phi), Rt + 1.5 * Rt * (1.0 - np.cos(phi))]
    xA, rA = up[-1]
    R2 = min(Rc, 0.8 * (Rc - rA) / (1.0 - math.cos(b)))
    rP = Rc - R2 * (1.0 - math.cos(b))
    xP = xA - (rP - rA) / math.tan(b)
    xc = xP - R2 * math.sin(b)
    a = np.radians(np.linspace(90.0, 90.0 - math.degrees(b), 12))
    fil = np.c_[xc + R2 * np.cos(a), Rc - R2 + R2 * np.sin(a)]
    xs = np.r_[fil[:, 0], up[::-1, 0]]
    rs = np.r_[fil[:, 1], up[::-1, 1]]
    v_conv = float(np.sum(0.5 * (rs[1:] ** 2 + rs[:-1] ** 2) * np.diff(xs)) * math.pi)
    L_cyl = max((L_star * math.pi * Rt ** 2 - v_conv) / (math.pi * Rc ** 2), 0.35 * Rc)
    e, tn_t, te_t = np.array(BELL_80_ANGLES).T
    tn, te = float(np.interp(area_ratio, e, tn_t)), float(np.interp(area_ratio, e, te_t))
    Ln = bell_fraction * (Rt * (math.sqrt(area_ratio) - 1.0) + 0.382 * Rt * (1.0 / math.cos(math.radians(15.0)) - 1.0)) \
        / math.tan(math.radians(15.0))
    ph = np.radians(np.linspace(0.0, tn, 12))
    down = np.c_[0.382 * Rt * np.sin(ph), Rt + 0.382 * Rt * (1.0 - np.cos(ph))]
    N, E = down[-1], np.array([Ln, Re])
    m1, m2 = math.tan(math.radians(tn)), math.tan(math.radians(te))
    qx = (E[1] - N[1] + m1 * N[0] - m2 * E[0]) / (m1 - m2)
    Q = np.array([qx, N[1] + m1 * (qx - N[0])])
    t = np.linspace(0.0, 1.0, 40)[:, None]
    bell = (1 - t) ** 2 * N + 2 * (1 - t) * t * Q + t ** 2 * E
    pts = np.r_[[(xc - L_cyl, Rc)], fil, up[::-1], down[1:], bell[1:]]
    return pts[:, 0], pts[:, 1], dict(r_t=Rt, r_c=Rc, r_e=Re, x_inj=xc - L_cyl, x_exit=Ln)


def thrust_chamber(i, height=1.22, area_ratio=12.0, contraction_ratio=4.0, r_t=0.06, top=0.77):
    """A thrust chamber in section, exit down, on the axis of slot i, with its injector face `top` above the
    centre of the box. Returns (walls, gas fill, plume, exhaust streaks, thrust arrow, label, exit centre)."""
    x, r, d = chamber_contour(r_t, area_ratio, contraction_ratio)
    s = height / (d["x_exit"] - d["x_inj"])                   # metres to screen units
    cx, y0 = XS[i], ICON_Y + top

    def P(xx, rr):
        return np.array([cx + rr * s, y0 - (xx - d["x_inj"]) * s, 0.0])

    wall = 0.028                                              # wall thickness on screen
    right = [P(a, b) for a, b in zip(x, r)]
    left = [P(a, -b) for a, b in zip(x, r)]
    inner_r = path([(p[0], p[1]) for p in right], GOLD, W_MAIN)
    inner_l = path([(p[0], p[1]) for p in left], GOLD, W_MAIN)
    # outer face of the wall: the inner contour pushed out along its normal, closed at the exit lip
    def outer(pts, sign):
        q = np.array([(p[0], p[1]) for p in pts])
        tng = np.gradient(q, axis=0)
        tng /= np.linalg.norm(tng, axis=1)[:, None]
        nrm = sign * np.c_[tng[:, 1], -tng[:, 0]]
        o = q + wall * nrm
        return [tuple(q[0])] + [tuple(p) for p in o] + [tuple(q[-1])]
    outer_r, outer_l = path(outer(right, -1), GOLD, W_SUB), path(outer(left, 1), GOLD, W_SUB)
    assert outer_r.get_right()[0] > inner_r.get_right()[0]    # the wall lies outside the gas
    injector = path([(left[0][0] - wall, left[0][1]), (right[0][0] + wall, right[0][1])], GOLD, W_MAIN)
    walls = VGroup(injector, inner_l, inner_r, outer_l, outer_r)
    gas = Polygon(*right, *left[::-1], stroke_width=0, fill_color=GOLD, fill_opacity=0.22)

    # the drawing keeps the geometry: measured exit and throat widths give the area ratio, exit wider than chamber
    xs_r = np.array([p[0] for p in right]) - cx
    exit_y = right[-1][1]
    assert abs((xs_r[-1] / xs_r.min()) ** 2 - area_ratio) < 1e-6
    assert xs_r[-1] > xs_r[0] * 1.5

    # exhaust: a plume with the gradient of common.rocket, slightly wider than the exit, and streaks in it
    burn, re = 0.80, xs_r[-1]
    u = np.linspace(0, 1, 24)
    edge = [(re * (1 - u_) ** 0.5 * (1 + 0.45 * u_), exit_y - burn * u_) for u_ in u]
    plume = Polygon(*[np.array([cx + a, b, 0]) for a, b in edge] + [np.array([cx - a, b, 0]) for a, b in edge[::-1]],
                    stroke_width=0)
    plume.set_fill(color=[WHITE, GOLD, AGED, BLACK], opacity=1.0).set_sheen_direction(DOWN)
    throat_y = P(0.0, 0.0)[1]
    streaks = VGroup(*[path([(cx + f * re * 0.25, throat_y), (cx + f * re * 0.62, exit_y), (cx + f * re * 0.50, exit_y - 0.55)],
                            GOLD, W_SUB) for f in (-1.0, 0.0, 1.0)])
    exit_pt = np.array([cx, exit_y, 0.0])

    # thrust: up, on the axis, from the injector face; the exhaust goes down
    base = np.array([cx, y0 + wall + 0.02, 0.0])
    arrow = Arrow(base, base + UP * 0.45, buff=0, color=WHITE, stroke_width=W_MAIN, max_tip_length_to_length_ratio=0.34)
    label = MathTex("F", color=WHITE).scale(0.62).next_to(arrow, RIGHT, buff=0.16)
    a_dir = arrow.get_end() - arrow.get_start()
    p_dir = plume.get_bottom() - exit_pt
    assert abs(a_dir[0]) < 1e-9 and a_dir[1] > 0 and abs(p_dir[0]) < 1e-9 and p_dir[1] < 0   # opposite, on one axis
    assert abs(arrow.get_start()[0] - plume.get_center()[0]) < 1e-9
    return walls, gas, plume, streaks, arrow, label, exit_pt


# ================================================================== slot 1: delta-V against mass ratio
MR_MAX = 10.0                                                 # the mass ratio at burnout


def rocket_graph(i):
    """Thin axes, the curve Delta V = c ln(m_i/m_f) computed from the equation, a marker, and a tank whose filled
    height is the mass left. Returns (axes, curve, labels, tank outline, dry fill, propellant fill, marker,
    function that sets the marker and propellant for a mass ratio, asserts)."""
    c0 = slot(i)
    ox, oy = c0[0] - 1.18, c0[1] - 1.05                       # origin of the graph
    kx = 2.05 / MR_MAX                                        # screen units per unit of mass ratio
    ky = 1.98 / math.log(MR_MAX)                              # screen units per c of delta-V

    def G(mr, dv_over_c):
        return np.array([ox + kx * mr, oy + ky * dv_over_c, 0.0])

    axes = VGroup(path([(ox, oy + 2.15), (ox, oy), (ox + 2.20, oy)], GRAY, W_SUB))
    mr = np.linspace(1.0, MR_MAX, 120)
    curve = path([G(m, math.log(m))[:2] for m in mr], GOLD, W_MAIN)
    dv = MathTex(r"\Delta V", color=GRAY).scale(0.55).next_to(G(0, math.log(MR_MAX)), LEFT, buff=0.10)
    ratio = MathTex(r"m_i/m_f", color=GRAY).scale(0.52).next_to(G(MR_MAX, 0), UP, buff=0.14).shift(LEFT * 0.30)

    # tank: full height is the initial mass m_i; the aged-gold part at the bottom is m_f (empty stage and payload)
    tx, tw, inset = c0[0] + 1.40, 0.36, 0.045
    tb, tt = oy, oy + 2.02
    dome = np.linspace(0, np.pi, 25)                          # straight walls with shallow elliptical domes
    tank = path([(tx + tw / 2 * math.cos(a), tt + 0.09 * math.sin(a)) for a in dome]
                + [(tx - tw / 2 * math.cos(a), tb - 0.09 * math.sin(a)) for a in dome], GOLD, W_SUB, close=True)
    fb, H = tb + inset, (tt - tb) - 2 * inset                 # bottom and full height of the contents
    dry = Rectangle(width=tw - 2 * inset, height=H / MR_MAX, stroke_width=0, fill_color=AGED, fill_opacity=0.85)
    dry.move_to([tx, fb + H / MR_MAX / 2, 0])

    def prop_at(m):                                           # propellant left when the mass ratio so far is m
        h = H / m - H / MR_MAX                                # mass left m_i/m, minus the dry part
        rect = Rectangle(width=tw - 2 * inset, height=max(h, 1e-4), stroke_width=0, fill_color=GOLD, fill_opacity=0.55)
        return rect.move_to([tx, fb + H / MR_MAX + max(h, 1e-4) / 2, 0])

    prop = prop_at(1.0)
    marker = Dot(G(1.0, 0.0), radius=0.075, color=WHITE)

    def mr_of(alpha):                                         # the mass ratio grows at a steady rate
        return 1.0 + (MR_MAX - 1.0) * alpha

    def update(alpha):
        m = mr_of(alpha)
        marker.move_to(G(m, math.log(m)))
        prop.become(prop_at(m))

    # asserts on the drawn geometry: the curve is c ln(m_i/m_f); the marker height is c ln of the mass ratio the
    # tank shows (full height over filled height) at the start, the middle and the end
    for p in curve.get_anchors()[::7]:
        m = (p[0] - ox) / kx
        assert abs((p[1] - oy) / ky - math.log(m)) < 1e-9
    heights = []
    for alpha in (0.0, 0.5, 1.0):
        update(alpha)
        shown = H / (prop.get_top()[1] - fb) if alpha < 1 else H / (dry.get_top()[1] - fb)
        heights.append(marker.get_center()[1] - oy)
        assert abs(heights[-1] - ky * math.log(shown)) < 1e-3, (alpha, heights[-1], ky * math.log(shown))
        assert in_box(VGroup(axes, curve, dv, ratio, tank, marker), i)
    # diminishing return: the second half of the steady growth in mass ratio adds less than half as much delta-V
    assert heights[2] - heights[1] < 0.5 * (heights[1] - heights[0])
    update(0.0)
    return axes, curve, dv, ratio, tank, dry, prop, marker, update


# ================================================================== slot 2: two stages
def stage_parts(i, hw=0.19, bottom=None):
    """A two-stage rocket standing on the axis of slot i. Stage 2 (ogive nose, body, engine) sits on the
    interstage, which stays with stage 1 and is drawn open so the stage 2 engine shows inside it.
    Returns (stage 1, stage 2, stage 2 plume builder, joint y)."""
    cx = XS[i]
    y = bottom                                               # exit of the stage 1 nozzle
    n1_h, n1_e, n1_t = 0.12, 0.12, 0.06                        # stage 1 nozzle: height, exit and throat half widths
    tank1, inter = 0.72, 0.16                                  # stage 1 tank and interstage heights
    body2, nose = 0.40, 0.38                                   # stage 2 body and nose heights
    n2_h, n2_e, n2_t = 0.11, 0.085, 0.04                       # stage 2 nozzle (inside the interstage)
    b1 = y + n1_h                                              # base of stage 1
    j = b1 + tank1 + inter                                     # the joint: top of the interstage, base of stage 2
    tip = j + body2 + nose

    # stage 1: body with the interstage on top, fins, engine
    s1_body = path([(cx - hw, j), (cx - hw, b1), (cx + hw, b1), (cx + hw, j)], GOLD, W_MAIN)
    s1_tank_top = path([(cx - hw, b1 + tank1), (cx + hw, b1 + tank1)], GOLD, W_SUB)
    fin_r = path([(cx + hw, b1 + 0.32), (cx + hw + 0.22, b1 + 0.03), (cx + hw + 0.22, b1 - 0.06), (cx + hw, b1)], GOLD, W_MAIN)
    fin_l = path([(cx - hw, b1 + 0.32), (cx - hw - 0.22, b1 + 0.03), (cx - hw - 0.22, b1 - 0.06), (cx - hw, b1)], GOLD, W_MAIN)
    noz1 = path([(cx - n1_t, b1), (cx - n1_e, y), (cx + n1_e, y), (cx + n1_t, b1)], GOLD, W_MAIN)
    stage1 = VGroup(s1_body, s1_tank_top, fin_r, fin_l, noz1)

    # stage 2: tangent ogive nose, body, base line (the joint), engine below the base
    ln = nose
    rho = (hw ** 2 + ln ** 2) / (2 * hw)
    right = [(cx + math.sqrt(rho ** 2 - s ** 2) + hw - rho, j + body2 + s) for s in np.linspace(0, ln, 24)]
    left = [(2 * cx - x_, y_) for x_, y_ in right[::-1]]
    s2_body = path([(cx - hw, j), (cx + hw, j)] + right + left, GOLD, W_MAIN, close=True)
    noz2 = path([(cx - n2_t, j), (cx - n2_e, j - n2_h), (cx + n2_e, j - n2_h), (cx + n2_t, j)], GOLD, W_SUB)
    stage2 = VGroup(s2_body, noz2)

    def plume2(exit_y, length=0.28):
        u = np.linspace(0, 1, 24)
        edge = [(n2_e * (1 - u_) ** 0.55 * (1 + 0.8 * u_), exit_y - length * u_) for u_ in u]
        p = Polygon(*[np.array([cx + a, b, 0]) for a, b in edge] + [np.array([cx - a, b, 0]) for a, b in edge[::-1]],
                    stroke_width=0)
        return p.set_fill(color=[WHITE, GOLD, AGED, BLACK], opacity=1.0).set_sheen_direction(DOWN)

    return stage1, stage2, plume2, j, n2_h, tip


# ================================================================== the scene
class Chapter4(ChapterOpening):
    NUMBER = 4

    def construct(self):
        self.lead()

        # ---------------- 0: thrust
        walls, gas, plume, streaks, arrow, f_label, exit_pt = thrust_chamber(0)
        assert in_box(VGroup(walls, gas), 0)
        assert in_box(VGroup(walls, plume, streaks, arrow, f_label), 0)
        self.beat(0, EQ_THRUST, list(walls), [gas])
        plume_0 = plume.copy()                                # the jet leaves the exit plane and lengthens

        def jet(mob, alpha):
            mob.become(plume_0.copy().stretch(max(smooth(unit(alpha)), 1e-3), 1, about_edge=UP))

        self.play_for(T_ACT[0], UpdateFromAlphaFunc(plume, jet, rate_func=linear),
                      *[ShowPassingFlash(s.copy().set_stroke(WHITE, W_SUB), time_width=0.6, rate_func=linear) for s in streaks],
                      GrowArrow(arrow, rate_func=smooth), FadeIn(f_label, rate_func=smooth))

        # ---------------- 1: the rocket equation
        axes, curve, dv, ratio, tank, dry, prop, marker, update = rocket_graph(1)
        self.beat(1, EQ_ROCKET, [*axes, tank, curve], [dry, prop, dv, ratio, marker])
        self.play_for(T_ACT[1], UpdateFromAlphaFunc(VGroup(marker, prop), lambda m, a: update(unit(a)), rate_func=linear))

        # ---------------- 2: staging
        d1, d2, gap = 0.14, 0.38, 0.41                         # stage 1 falls d1, stage 2 climbs d2
        tilt, clear = math.radians(7.0), 0.27                  # stage 1 ends at least `clear` above its caption
        cap_top = self.caption(EQ_STAGES, 2).get_top()[1]
        trial, _, _, j0, _, _ = stage_parts(2, bottom=0.0)     # lowest point of stage 1 at the end, for bottom = 0
        low0 = trial.copy().shift(DOWN * d1).rotate(-tilt, about_point=np.array([XS[2], j0 - d1, 0.0])).get_bottom()[1]
        bottom = cap_top + clear - low0
        stage1, stage2, plume2, j, n2_h, tip = stage_parts(2, bottom=bottom)
        assert abs((d1 + d2) - n2_h - gap) < 1e-9              # the gap from the stage 2 exit to the interstage top
        before = VGroup(stage1, stage2)
        assert in_box(before, 2)
        lab1 = MathTex(r"\Delta V_1", color=GRAY).scale(0.52)
        lab2 = MathTex(r"\Delta V_2", color=GRAY).scale(0.52)
        self.beat(2, EQ_STAGES, [*stage2, *stage1])

        g1, g2 = stage1, stage2
        g1_0, g2_0 = g1.copy(), g2.copy()
        pivot = np.array([XS[2], j, 0.0])
        exit0 = j - n2_h
        flame = plume2(exit0)
        flame_0 = flame.copy()
        ignite = 0.30                                         # stage 2 lights after a short coast

        def place(alpha):
            """Stage positions at the fraction alpha of the action: uniform acceleration apart from rest."""
            s1 = g1_0.copy().shift(DOWN * d1 * alpha ** 2).rotate(-tilt * alpha ** 2, about_point=pivot + DOWN * d1 * alpha ** 2)
            s1.set_stroke(opacity=1.0 - 0.40 * alpha)       # fades to 60 percent
            rise = d2 * alpha ** 2
            s2 = g2_0.copy().shift(UP * rise)
            k = unit((alpha - ignite) / (1.0 - ignite))
            fl = flame_0.copy().stretch(max(k, 1e-3), 1, about_edge=UP).shift(UP * rise)
            return s1, s2, fl

        s1_end, s2_end, fl_end = place(1.0)
        lab1.next_to(s1_end, RIGHT, buff=0.14).align_to(s1_end[0], DOWN).shift(UP * 0.30)
        lab2.next_to(s2_end, RIGHT, buff=0.22).shift(DOWN * 0.05)
        # the asserts: both stages in the box at the end, the gap is the one intended, the plume clears stage 1
        assert in_box(VGroup(s1_end, s2_end, fl_end, lab1, lab2), 2)
        measured = s2_end[1].get_bottom()[1] - (j - d1)          # stage 1 top falls with it (tilt is about it)
        assert abs(measured - gap) < 1e-6, measured
        top1 = s1_end.get_top()[1]
        assert fl_end.get_bottom()[1] > top1 + 0.08, (fl_end.get_bottom()[1], top1)
        assert s1_end.get_bottom()[1] - cap_top >= 0.25 - 1e-9, (s1_end.get_bottom()[1], cap_top)
        for lab, hull in ((lab1, s1_end), (lab2, s2_end)):     # the labels sit clear of both hulls
            for h in (s1_end, s2_end):
                assert lab.get_left()[0] > h.get_right()[0] + 0.08 or lab.get_bottom()[1] > h.get_top()[1] \
                    or lab.get_top()[1] < h.get_bottom()[1], (lab, h)
        for a in np.linspace(0, 1, 11):
            assert in_box(VGroup(*place(a)), 2)

        def step(mob, alpha):
            s1, s2, fl = place(unit(alpha))
            g1.become(s1)
            g2.become(s2)
            flame.become(fl)

        self.play_for(T_ACT[2], UpdateFromAlphaFunc(VGroup(g1, g2, flame), step, rate_func=linear),
                      FadeIn(lab1, rate_func=smooth), FadeIn(lab2, rate_func=smooth))
        self.title()
