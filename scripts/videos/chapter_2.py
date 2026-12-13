"""Opening animation of Chapter 2, Introduction to Orbits (Manim Community 0.18).

Three beats, one conic section each:
  0. the orbit equation (orbit-properties.md, "The orbit equation", eq-p21-orbit) becomes an ellipse with the
     planet at a focus; a spacecraft goes most of the way around, timed by Kepler's equation.
  1. the total delta-V of a Hohmann transfer (orbit-transfers.md, "The Hohmann transfer", eq-p22-total)
     becomes two circular orbits and the transfer half-ellipse; the two tangential burn arrows grow, to scale
     with the two burns, as the spacecraft passes periapsis and apoapsis.
  2. the speed on a hyperbola (patched-conics.md, "Hyperbolic excess speed", eq-p24-hyperbola-speed) becomes a
     departure hyperbola from a parking orbit out to the sphere of influence; the spacecraft slows toward
     v_infinity as the energy equation says and stops at the sphere of influence.

Render (see BRIEF.md):
    PYTHONDONTWRITEBYTECODE=1 manim render -r 1920,1080 --fps 30 --media_dir ../media_2 -o final chapter_2.py Chapter2
"""
import numpy as np
from manim import (RIGHT, Arrow, Circle, DashedVMobject, Dot, GrowArrow, Line, UpdateFromAlphaFunc, VGroup, VMobject,
                   linear, smooth)
from common import *

MU = 1.0                                                       # gravitational parameter in drawing units
T_ACT = (0.8, 0.6, 0.5)                                        # the three actions, whole frames, T_ACTS together
assert abs(sum(T_ACT) - T_ACTS) < 1e-9
R_PLANET = 0.15
R_CRAFT = 0.085


def planet_at(center):
    outline = Circle(radius=R_PLANET, stroke_color=GOLD, stroke_width=W_SUB).move_to(center)
    disc = Circle(radius=R_PLANET, stroke_width=0, fill_color=GOLD, fill_opacity=0.20).move_to(center)
    return outline, disc


def kepler_E(M, e):
    """Eccentric anomaly from the mean anomaly (Kepler's equation M = E - e sin E, Newton's method)."""
    E = M if e < 0.8 else np.pi
    for _ in range(50):
        E -= (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return E


def true_anomaly(M, e):
    """True anomaly on an ellipse for the mean anomaly M (any real M; whole laps are kept)."""
    k = np.floor(M / (2 * np.pi))
    E = kepler_E(M - 2 * np.pi * k, e)
    return 2 * np.pi * k + 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))


def mean_anomaly(theta, e):
    E = 2 * np.arctan(np.sqrt((1 - e) / (1 + e)) * np.tan(theta / 2))
    return E - e * np.sin(E)


# ------------------------------------------------------------------ slot 0: the ellipse
def ellipse_orbit(i=0, a=1.50, e=0.60, theta_start=195.0, theta_end=135.0):
    """Ellipse r = a(1 - e^2)/(1 + e cos theta) about the planet at the right focus, centred in slot i.
    Returns (orbit, major axis, planet, disc, radius line, craft, trail, update function)."""
    c = slot(i)
    focus = c + np.array([a * e, 0.0, 0.0])                    # the ellipse centre is the slot centre
    p = a * (1 - e ** 2)
    th = np.linspace(0, 2 * np.pi, 361)
    r = p / (1 + e * np.cos(th))
    orbit = path([(focus[0] + rk * np.cos(t), focus[1] + rk * np.sin(t)) for rk, t in zip(r, th)], GOLD, W_MAIN)
    rp, ra = a * (1 - e), a * (1 + e)
    axis = Line(focus + [-ra, 0, 0], focus + [rp, 0, 0], stroke_color=GRAY, stroke_width=W_SUB)
    planet, disc = planet_at(focus)

    # the drawn curve is an ellipse with the planet at a focus: the distances to the two foci add to 2a
    other = focus - np.array([2 * a * e, 0.0, 0.0])
    pts = orbit.get_anchors()
    sums = np.linalg.norm(pts - focus, axis=1) + np.linalg.norm(pts - other, axis=1)
    assert np.allclose(sums, 2 * a, atol=1e-6)
    assert abs(np.linalg.norm(pts - focus, axis=1).min() - rp) < 1e-6
    assert abs(np.linalg.norm(pts - focus, axis=1).max() - ra) < 1e-6

    M0 = mean_anomaly(np.radians(theta_start) - 2 * np.pi, e)  # just past apoapsis, below the axis
    M1 = mean_anomaly(np.radians(theta_end), e)                # through periapsis, then up to theta_end
    assert -np.pi < M0 < 0 < M1 < np.pi

    def where(M):
        t = true_anomaly(M, e)
        rr = p / (1 + e * np.cos(t))
        return focus + rr * np.array([np.cos(t), np.sin(t), 0.0])

    # Kepler timing: speed at periapsis / speed at apoapsis = r_a / r_p, measured on the motion itself
    h = 1e-5
    v_peri = np.linalg.norm(where(2 * np.pi + h) - where(2 * np.pi - h))
    v_apo = np.linalg.norm(where(np.pi + h) - where(np.pi - h))
    assert abs(v_peri / v_apo - ra / rp) < 1e-3 * ra / rp
    # and the equal-area law: area swept per unit of mean anomaly is the same everywhere
    def swept(M):
        q0, q1 = where(M - h) - focus, where(M + h) - focus
        return abs(q0[0] * q1[1] - q0[1] * q1[0]) / 2
    assert abs(swept(2 * np.pi) / swept(np.pi) - 1) < 1e-3

    craft = Dot(where(M0), radius=R_CRAFT, color=WHITE)
    radius = Line(focus, where(M0), stroke_color=WHITE, stroke_width=W_SUB)
    n_trail, trail_len = 10, 0.30                              # a short wake: the ground covered in 0.30 rad of M
    trail = VGroup(*[VMobject(stroke_color=WHITE, stroke_width=W_MAIN + 3.0,
                              stroke_opacity=0.8 * (k + 1) / n_trail) for k in range(n_trail)])

    def update(group, alpha):
        M = M0 + (M1 - M0) * alpha
        pos = where(M)
        craft.move_to(pos)
        radius.put_start_and_end_on(focus, pos)
        L = min(trail_len, M - M0) * unit((1 - alpha) / 0.08)  # the wake shrinks away in the last frames
        Ms = np.linspace(M - L, M, n_trail + 1)
        for k, seg in enumerate(trail):
            if L < 1e-6:
                seg.set_points_as_corners([pos, pos])
                seg.set_stroke(opacity=0)
                continue
            sub = np.linspace(Ms[k], Ms[k + 1], 4)
            seg.set_points_as_corners([where(m) for m in sub])
            seg.set_stroke(opacity=0.8 * (k + 1) / n_trail)
        return group

    return orbit, axis, planet, disc, radius, craft, trail, update, where, M1


# ------------------------------------------------------------------ slot 1: the Hohmann transfer and its burns
def hohmann_burns(i=1, r2=1.17, ratio=0.38, arrow_long=0.86, gap=0.13, dx=-0.10):
    """Two circular orbits and the Hohmann transfer between them, periapsis on the left, motion counterclockwise
    along the lower half. Returns (planet, disc, inner, outer, transfer arc, craft, arrows, update function)."""
    centre = slot(i) + np.array([dx, 0.0, 0.0])
    r1 = ratio * r2
    planet, disc = planet_at(centre)
    inner = Circle(radius=r1, stroke_color=GRAY, stroke_width=W_SUB).move_to(centre)
    outer = Circle(radius=r2, stroke_color=GRAY, stroke_width=W_SUB).move_to(centre)
    a, e = (r1 + r2) / 2, (r2 - r1) / (r2 + r1)                # eq-p22-transfer-a and eq-p22-transfer-e
    u_p = np.array([-1.0, 0.0, 0.0])                           # periapsis direction (left)
    u_q = np.array([0.0, -1.0, 0.0])                           # direction of motion at periapsis (down)
    th = np.linspace(0, np.pi, 181)
    r = a * (1 - e ** 2) / (1 + e * np.cos(th))
    pts = [centre + rk * (np.cos(t) * u_p + np.sin(t) * u_q) for rk, t in zip(r, th)]
    arc = path([(q[0], q[1]) for q in pts], GOLD, W_MAIN)
    anchors = arc.get_anchors()
    dist = np.linalg.norm(anchors - centre, axis=1)
    assert abs(dist[0] - r1) < 1e-9 and abs(dist[-1] - r2) < 1e-9   # the half-ellipse touches both circles

    # the two burns from vis-viva (eq-p22-dv1 and eq-p22-dv2) for the radii drawn
    dv1 = np.sqrt(MU * (2 / r1 - 1 / a)) - np.sqrt(MU / r1)
    dv2 = np.sqrt(MU / r2) - np.sqrt(MU * (2 / r2 - 1 / a))
    p1 = centre + (r1 + gap) * u_p                             # each arrow just outside its orbit, from the burn
    p2 = centre - (r2 + gap) * u_p                             # point along the motion
    t1 = anchors[1] - anchors[0]
    t2 = anchors[-1] - anchors[-2]
    t1, t2 = t1 / np.linalg.norm(t1), t2 / np.linalg.norm(t2)
    assert abs(np.dot(t1, u_p)) < 0.02 and abs(np.dot(t2, u_p)) < 0.02    # both burns are tangential
    arrows = VGroup(*[Arrow(q, q + dv / dv1 * arrow_long * tk, buff=0, color=WHITE, stroke_width=W_MAIN,
                            max_tip_length_to_length_ratio=0.32, max_stroke_width_to_length_ratio=20)
                      for q, dv, tk in ((p1, dv1, t1), (p2, dv2, t2))])
    lengths = [np.linalg.norm(ar.get_end() - ar.get_start()) for ar in arrows]
    assert abs(lengths[0] / lengths[1] - dv1 / dv2) < 1e-6     # the arrows are drawn to scale with the burns
    assert lengths[0] > lengths[1]

    seg = np.linalg.norm(np.diff(anchors, axis=0), axis=1)
    cum = np.concatenate([[0.0], np.cumsum(seg)]) / seg.sum()

    def along(M):                                              # fraction of the arc length at mean anomaly M
        return float(np.interp(true_anomaly(M, e), th, cum))

    def where(M):
        t = true_anomaly(M, e)
        rr = a * (1 - e ** 2) / (1 + e * np.cos(t))
        return centre + rr * (np.cos(t) * u_p + np.sin(t) * u_q)

    h = 1e-5
    v_ratio = np.linalg.norm(where(h) - where(-h)) / np.linalg.norm(where(np.pi + h) - where(np.pi - h))
    assert abs(v_ratio - r2 / r1) < 1e-3 * r2 / r1             # speed at periapsis / speed at apoapsis = r2 / r1

    craft = Dot(where(0.0), radius=R_CRAFT, color=WHITE)

    def update(mob, alpha):
        mob.move_to(where(np.pi * alpha))
        return mob

    return planet, disc, inner, outer, arc, craft, arrows, update, where


# ------------------------------------------------------------------ slot 2: the departure hyperbola
def departure_hyperbola(i=2, rp=0.38, e=1.60, r_soi=1.22, asym_deg=62.0):
    """Departure hyperbola from a circular parking orbit of radius rp to the sphere of influence, planet at the
    focus at the slot centre, outgoing asymptote at asym_deg. Returns (planet, disc, parking orbit, sphere of
    influence, asymptote, hyperbola, craft, update function, position function, time to the sphere)."""
    focus = slot(i)
    A = rp / (e - 1)                                           # |a|; a = -mu / v_inf^2 is negative
    v_inf = np.sqrt(MU / A)
    th_inf = np.arccos(-1 / e)                                 # true anomaly of the asymptote
    phi = np.radians(asym_deg) - th_inf                        # direction of periapsis
    u_p = np.array([np.cos(phi), np.sin(phi), 0.0])
    u_q = np.array([-np.sin(phi), np.cos(phi), 0.0])           # motion counterclockwise
    p = A * (e ** 2 - 1)
    th_soi = np.arccos((p / r_soi - 1) / e)
    th = np.linspace(0, th_soi, 241)
    r = p / (1 + e * np.cos(th))
    pts = [focus + rk * (np.cos(t) * u_p + np.sin(t) * u_q) for rk, t in zip(r, th)]
    hyper = path([(q[0], q[1]) for q in pts], GOLD, W_MAIN)
    planet, disc = planet_at(focus)
    parking = Circle(radius=rp, stroke_color=GRAY, stroke_width=W_SUB).move_to(focus)
    soi = DashedVMobject(Circle(radius=r_soi, stroke_color=GRAY, stroke_width=W_SUB).move_to(focus),
                         num_dashes=44, dashed_ratio=0.5)

    centre = focus + A * e * u_p                               # centre of the hyperbola
    d = np.cos(th_inf) * u_p + np.sin(th_inf) * u_q            # direction of the outgoing asymptote
    # the asymptote: the chord of the sphere of influence along the line through the centre with direction d
    s = np.dot(centre - focus, d)
    disc_ = s ** 2 - (np.linalg.norm(centre - focus) ** 2 - r_soi ** 2)
    s_out, s_in = -s + np.sqrt(disc_), -s - np.sqrt(disc_)
    asym = Line(centre + s_in * d, centre + (s_out + 0.24) * d, stroke_color=GRAY, stroke_width=W_SUB)
    label = MathTex(r"v_\infty", color=GRAY).scale(0.55).next_to(asym.get_end(), RIGHT, buff=0.06)

    # geometry measured on the drawn curve
    anchors = hyper.get_anchors()
    other = focus + 2 * A * e * u_p                            # the second focus
    diff = np.linalg.norm(anchors - other, axis=1) - np.linalg.norm(anchors - focus, axis=1)
    assert np.allclose(diff, 2 * A, atol=1e-6)                 # a hyperbola with the planet at a focus
    dist = np.linalg.norm(anchors - focus, axis=1)
    assert abs(dist.min() - rp) < 1e-9 and abs(dist[0] - rp) < 1e-9   # periapsis on the parking orbit
    assert abs(dist[-1] - r_soi) < 1e-9                        # ends on the sphere of influence
    da = asym.get_end() - asym.get_start()
    turn = np.degrees(np.arccos(np.dot(da / np.linalg.norm(da), u_p)))
    assert abs(turn - np.degrees(np.arccos(-1 / e))) < 1e-6    # the asymptote turns arccos(-1/e) from periapsis
    offs = [abs(np.cross(q - centre, d)[2]) for q in anchors]  # distance of the path from the asymptote
    assert all(o2 <= o1 + 1e-12 for o1, o2 in zip(offs, offs[1:])) and offs[-1] < offs[0] / 3   # the path
                                                               # closes in on the asymptote all the way
    t_end = anchors[-1] - anchors[-2]
    assert np.dot(t_end / np.linalg.norm(t_end), d) > 0.97     # and is nearly along it at the sphere

    # motion: hyperbolic Kepler equation, M = e sinh F - F, t = M sqrt(|a|^3 / mu)
    F_soi = np.arccosh((r_soi / A + 1) / e)
    t_soi = np.sqrt(A ** 3 / MU) * (e * np.sinh(F_soi) - F_soi)

    def F_of_t(t):
        M = t / np.sqrt(A ** 3 / MU)
        F = np.arcsinh(M / e)
        for _ in range(60):
            F -= (e * np.sinh(F) - F - M) / (e * np.cosh(F) - 1)
        return F

    def where(t):
        F = F_of_t(t)
        rr = A * (e * np.cosh(F) - 1)
        nu = 2 * np.arctan(np.sqrt((e + 1) / (e - 1)) * np.tanh(F / 2))
        return focus + rr * (np.cos(nu) * u_p + np.sin(nu) * u_q)

    # the speed law v^2 = v_inf^2 + 2 mu / r, measured on the motion
    h = 1e-6 * t_soi
    for t in np.linspace(h, t_soi - h, 9):
        v = np.linalg.norm(where(t + h) - where(t - h)) / (2 * h)
        rr = np.linalg.norm(where(t) - focus)
        assert abs(v - np.sqrt(v_inf ** 2 + 2 * MU / rr)) < 1e-4 * v
    assert np.linalg.norm(where(t_soi) - pts[-1]) < 1e-6       # it stops on the sphere of influence

    craft = Dot(pts[0], radius=R_CRAFT, color=WHITE)

    def update(mob, alpha):
        mob.move_to(where(t_soi * alpha))
        return mob

    return planet, disc, parking, soi, asym, label, hyper, craft, update, where, t_soi


class Chapter2(ChapterOpening):
    NUMBER = 2

    def construct(self):
        self.lead()

        # 0. orbit-properties.md, "The orbit equation" (eq-p21-orbit)
        orbit, axis, planet0, disc0, radius, craft0, trail, upd0, where0, M_end = ellipse_orbit(0)
        assert in_box(VGroup(orbit, axis, planet0, radius, craft0), 0)
        self.beat(0, r"r = \frac{a\,(1 - e^2)}{1 + e\cos\theta}", [orbit, axis, planet0, radius], [disc0, craft0])
        self.add(trail)
        self.bring_to_front(radius, craft0)
        self.play_for(T_ACT[0], UpdateFromAlphaFunc(VGroup(craft0, radius, trail), upd0, rate_func=linear))
        assert np.linalg.norm(craft0.get_center() - where0(M_end)) < 1e-9
        assert in_box(VGroup(orbit, radius, craft0), 0)

        # 1. orbit-transfers.md, "The Hohmann transfer" (eq-p22-total, the delta-V part)
        planet1, disc1, inner, outer, arc, craft1, arrows, upd1, where1 = hohmann_burns(1)
        assert in_box(VGroup(planet1, inner, outer, arc, craft1, arrows), 1)
        self.beat(1, r"\Delta V_{\text{total}} = |\Delta V_1| + |\Delta V_2|", [outer, inner, arc, planet1],
                  [disc1, craft1])
        burn1 = lambda t: smooth(unit(t / 0.30))               # the first burn as the craft leaves periapsis,
        burn2 = lambda t: smooth(unit((t - 0.62) / 0.38))      # the second as it closes on apoapsis
        self.play_for(T_ACT[1], UpdateFromAlphaFunc(craft1, upd1, rate_func=linear),
                      GrowArrow(arrows[0], rate_func=burn1), GrowArrow(arrows[1], rate_func=burn2))
        assert np.linalg.norm(craft1.get_center() - where1(np.pi)) < 1e-9
        assert in_box(VGroup(arc, craft1, arrows), 1)

        # 2. patched-conics.md, "Hyperbolic excess speed" (eq-p24-hyperbola-speed)
        planet2, disc2, parking, soi, asym, label2, hyper, craft2, upd2, where2, t_soi = departure_hyperbola(2)
        assert in_box(VGroup(planet2, parking, soi, asym, label2, hyper, craft2), 2)
        self.beat(2, r"v^2 = v_\infty^2 + \frac{2\mu}{r}", [soi, asym, parking, hyper, planet2], [disc2, craft2, label2])
        self.play_for(T_ACT[2], UpdateFromAlphaFunc(craft2, upd2, rate_func=linear))
        assert np.linalg.norm(craft2.get_center() - where2(t_soi)) < 1e-9
        assert in_box(VGroup(soi, asym, hyper, craft2), 2)

        self.title()
