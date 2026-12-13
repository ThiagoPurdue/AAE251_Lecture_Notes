"""Opening animation of Chapter 5, Aircraft Performance and Propulsion.

Three equations of the chapter, each with a drawing that obeys it:
  0. Thrust required (page 5.1, Thrust and power, section "Thrust required", eq-p51-TR-LD): the thrust required
     against speed of the executive jet of the page, a white marker slides down the curve and stops at its
     minimum, the speed of the greatest L/D.
  1. Breguet range of a propeller aircraft (page 5.2, Range and endurance, section "Propeller range",
     eq-p52-prop-R): an aircraft flies along a distance line while its fuel bar drains; the white line is the
     range flown, proportional to ln(m_1/m) for the mass m the fuel bar shows.
  2. Rate of climb from excess power (page 5.3, Climb and ceiling, section "Excess thrust and excess power",
     def-p53-excess): power available and power required of the same jet; a white arrow, the excess power,
     sweeps in speed and stops where the gap is greatest, the speed of the fastest climb.
"""
import numpy as np
from manim import (DOWN, FadeIn, LEFT, RIGHT, UP, DashedVMobject, DoubleArrow, Dot, Line, MathTex, Polygon, Rectangle,
                   UpdateFromAlphaFunc, VGroup, rate_functions)
from common import *

# ------------------------------------------------------------------ the executive jet of page 5.1, sea level
# (scripts/chapter_5/vehicles.py: m = 33,100 kg, S = 88.2 m^2, C_D,0 = 0.015, K = 0.050, T_A = 55,620 N,
#  clean C_L,max = 1.6)
G, RHO = 9.81, 1.2250
MASS, S_REF, CD0, K_IND, T_AVAIL, CL_MAX = 33100.0, 88.2, 0.015, 0.050, 55620.0, 1.6
W = MASS * G
V_STALL = np.sqrt(2 * W / (RHO * S_REF * CL_MAX))                          # 61.3 m/s


def thrust_required(v):
    """T_R = 1/2 rho V^2 S C_D,0 + 2 K (mg)^2 / (rho S V^2), eq-p51-TR, the same as mg / (L/D)."""
    return 0.5 * RHO * v ** 2 * S_REF * CD0 + 2 * K_IND * W ** 2 / (RHO * S_REF * v ** 2)


def lift_to_drag(v):
    cl = 2 * W / (RHO * v ** 2 * S_REF)
    return cl / (CD0 + K_IND * cl ** 2)


V_TR_MIN = np.sqrt(2 * W / (RHO * S_REF)) * (K_IND / CD0) ** 0.25           # eq-p51-min-thrust, 104.8 m/s
V_MAX = np.sqrt((T_AVAIL + np.sqrt(T_AVAIL ** 2 - 4 * CD0 * K_IND * W ** 2)) / (RHO * S_REF * CD0))   # 258.5 m/s
# fastest climb of a jet: d/dV (T_A V - P_R) = 0 gives 3/2 rho S C_D,0 V^4 - T_A V^2 - 2 K (mg)^2 / (rho S) = 0
_a, _b, _c = 1.5 * RHO * S_REF * CD0, -T_AVAIL, -2 * K_IND * W ** 2 / (RHO * S_REF)
V_RC_MAX = np.sqrt((-_b + np.sqrt(_b ** 2 - 4 * _a * _c)) / (2 * _a))       # 156.6 m/s
assert abs(V_TR_MIN - 104.8) < 0.1 and abs(V_MAX - 258.5) < 0.1 and abs(V_RC_MAX - 156.6) < 0.1   # the page's values
assert abs(thrust_required(V_MAX) - T_AVAIL) < 1e-6 * T_AVAIL

# ------------------------------------------------------------------ plot frame, shared by slots 0 and 2
AX_W, AX_H = 3.05, 2.25                     # axis lengths
AX_DX, AX_DY = -1.50, -1.02                 # origin, from the centre of the slot
V_AXIS = 280.0                              # m/s at the end of the speed axis


def axes(i):
    o = slot(i) + np.array([AX_DX, AX_DY, 0.0])
    return o, VGroup(Line(o, o + RIGHT * AX_W, stroke_color=GRAY, stroke_width=W_SUB),
                     Line(o, o + UP * AX_H, stroke_color=GRAY, stroke_width=W_SUB))


def to_plot(o, v, y, y_axis):
    return o + np.array([v / V_AXIS * AX_W, y / y_axis * AX_H, 0.0])


# ------------------------------------------------------------------ slot 0: thrust required against speed
T_AXIS = 60e3                               # N at the top of the thrust axis


def thrust_curve():
    """Thrust required of the jet from the stall speed to the maximum speed, with a marker that slides from the
    maximum speed down to the minimum. Returns (axes, curve, labels, marker, rate of the marker)."""
    o, ax = axes(0)
    vs = np.linspace(V_STALL, V_MAX, 161)
    pts = [to_plot(o, v, thrust_required(v), T_AXIS) for v in vs]
    curve = path(pts, GOLD, W_MAIN)
    label_t = MathTex("T_R", color=GRAY).scale(0.55).next_to(o + UP * AX_H, RIGHT, buff=0.14).shift(DOWN * 0.10)
    label_v = MathTex("V", color=GRAY).scale(0.55).next_to(o + RIGHT * AX_W, UP, buff=0.12).shift(LEFT * 0.08)

    def point(v):
        return to_plot(o, v, thrust_required(v), T_AXIS)

    marker = Dot(point(V_MAX), radius=0.085, color=WHITE)

    def slide(m, alpha):                    # the speed falls from V_max to V_TR,min along the curve
        a = rate_functions.ease_in_out_sine(unit(alpha))
        m.move_to(point(V_MAX + (V_TR_MIN - V_MAX) * a))
        m.set_opacity(unit(alpha / 0.15))   # it appears in the first frames

    drawn = curve.get_points()
    low = drawn[np.argmin(drawn[:, 1])]     # the lowest point of the drawn curve
    end = point(V_TR_MIN)
    assert np.linalg.norm(low[:2] - end[:2]) < 0.02, "the marker must stop at the minimum of the drawn curve"
    assert abs(lift_to_drag(V_TR_MIN) - 1 / (2 * np.sqrt(K_IND * CD0))) < 1e-9   # where L/D is greatest
    for v in (V_STALL, V_MAX):              # the ends of the curve are higher than its stop
        assert point(v)[1] > end[1] + 0.3
    return ax, curve, VGroup(label_t, label_v), marker, slide, end


# ------------------------------------------------------------------ slot 1: Breguet range
PLANE_LEN = 1.30
M1_M2 = 1.5                                 # start mass over end mass (fuel a third of the start mass)
CELLS = 4                                   # the fuel bar in four equal parts
LINE_Y = 0.66                               # height of the distance line, from the bottom of the box
FLY_Y = 0.70                                # height of the wing above the distance line
X0, X1 = -0.86, 1.12                        # start and end ticks, from the centre of the slot
BAR_W, BAR_H = 0.92, 0.19


def range_flight():
    """Aircraft above a distance line, with a fuel bar that rides above it. The white line is the range flown.
    Returns (lines, fills, the update for the flight, function that gives (x of the wing, fuel left) at alpha)."""
    c = slot(1)
    base_y = c[1] - BOX_H / 2 + LINE_Y
    outline, thin, prop, tail, wing, _, _, canopy = aircraft(PLANE_LEN, pitch_deg=0.0)
    plane = VGroup(outline, thin, prop, tail)
    plane.flip(UP, about_point=wing)        # a half turn about the vertical: nose to the right, the way it flies
    lift_by = np.array([c[0] + X0, base_y + FLY_Y, 0.0]) - wing
    plane.shift(lift_by)
    canopy = np.array([2 * wing[0] - canopy[0], canopy[1], 0.0]) + lift_by   # mirrored with the aircraft
    start, end = c[0] + X0, c[0] + X1

    def distance(m):                        # x of the wing when the mass has fallen to m (m_1 = 1, m_2 = 1/M1_M2)
        return start + (end - start) * np.log(1.0 / m) / np.log(M1_M2)

    masses = 1.0 - np.linspace(0, 1, CELLS + 1) * (1.0 - 1.0 / M1_M2)        # equal parts of the fuel
    ground = Line([start - 0.30, base_y, 0], [end + 0.30, base_y, 0], stroke_color=GRAY, stroke_width=W_SUB)
    ticks = VGroup(*[Line([distance(m), base_y - (0.13 if k in (0, CELLS) else 0.07), 0],
                          [distance(m), base_y + (0.13 if k in (0, CELLS) else 0.07), 0],
                          stroke_color=GRAY, stroke_width=W_SUB) for k, m in enumerate(masses)])
    gaps = np.diff([distance(m) for m in masses])
    assert np.all(np.diff(gaps) > 0) and gaps[-1] / gaps[0] > 1.3     # each part of the fuel carries it further

    bar_left = canopy[0] - BAR_W / 2 + 0.02
    bar_y = canopy[1] + 0.30
    bar = Rectangle(width=BAR_W, height=BAR_H, stroke_color=GRAY, stroke_width=W_SUB).move_to([canopy[0] + 0.02, bar_y, 0])
    dividers = VGroup(*[Line([bar_left + k * BAR_W / CELLS, bar_y - BAR_H / 2, 0],
                             [bar_left + k * BAR_W / CELLS, bar_y + BAR_H / 2, 0], stroke_color=GRAY, stroke_width=1.0)
                        for k in range(1, CELLS)])

    def fuel_rect(left_frac, x_shift):
        w = max(left_frac, 1e-3) * (BAR_W - 0.06)
        r = Rectangle(width=w, height=BAR_H - 0.06, stroke_width=0, fill_color=GOLD, fill_opacity=0.75)
        return r.move_to([bar_left + 0.03 + w / 2 + x_shift, bar_y, 0])

    fuel = fuel_rect(1.0, 0.0)
    flown = Line([start, base_y, 0], [start + 1e-3, base_y, 0], stroke_color=WHITE, stroke_width=W_MAIN)
    rider = VGroup(plane, bar, dividers)    # everything that flies
    home = rider.get_center()

    def state(alpha):
        f = rate_functions.ease_in_out_sine(unit(alpha))           # fraction of the fuel burned
        m = 1.0 - f * (1.0 - 1.0 / M1_M2)
        return distance(m), 1.0 - f, m

    def fly(group, alpha):
        x, left, _ = state(alpha)
        dx = x - start
        rider.move_to(home + RIGHT * dx)
        fuel.become(fuel_rect(left, dx))
        if left <= 1e-6:
            fuel.set_fill(opacity=0.0)
        flown.put_start_and_end_on(np.array([start, base_y, 0]), np.array([max(x, start + 1e-3), base_y, 0]))

    # the distance flown is proportional to ln(m_1/m) for the mass the fuel bar shows: start, middle, end
    for alpha in (0.0, 0.5, 1.0):
        x, left, m = state(alpha)
        m_bar = 1.0 - (1.0 - left) * (1.0 - 1.0 / M1_M2)
        assert abs((x - start) / (end - start) - np.log(1.0 / m_bar) / np.log(M1_M2)) < 1e-9
    return plane, tail, ground, ticks, bar, dividers, fuel, flown, rider, fly, state, start, end


# ------------------------------------------------------------------ slot 2: power available and power required
P_AXIS = 16e6                               # W at the top of the power axis


def climb_power():
    """Power required (gold) and power available T_A V (gray, dashed) of the jet, the excess power between them
    (light gold) and a white arrow that sweeps to the widest gap. Returns the parts and the sweep."""
    o, ax = axes(2)
    vr = np.linspace(V_STALL, 266.0, 161)
    p_req = path([to_plot(o, v, thrust_required(v) * v, P_AXIS) for v in vr], GOLD, W_MAIN)
    p_av_line = Line(o, to_plot(o, V_AXIS, T_AVAIL * V_AXIS, P_AXIS), stroke_color=GRAY, stroke_width=W_SUB)
    p_av = DashedVMobject(p_av_line, num_dashes=26, dashed_ratio=0.6)
    ve = np.linspace(V_STALL, V_MAX, 120)
    region = [to_plot(o, v, T_AVAIL * v, P_AXIS) for v in ve] + [to_plot(o, v, thrust_required(v) * v, P_AXIS) for v in ve[::-1]]
    excess = Polygon(*region, stroke_width=0, fill_color=GOLD, fill_opacity=0.22)
    label_a = MathTex("P_A", color=GRAY).scale(0.55).move_to(to_plot(o, 82, T_AVAIL * 82, P_AXIS) + np.array([-0.08, 0.36, 0]))
    label_r = MathTex("P_R", color=GOLD).scale(0.55).move_to(to_plot(o, 212, thrust_required(212) * 212, P_AXIS) + np.array([0.36, -0.20, 0]))

    def arrow(v):
        top = to_plot(o, v, T_AVAIL * v, P_AXIS)
        bottom = to_plot(o, v, thrust_required(v) * v, P_AXIS)
        return DoubleArrow(bottom, top, buff=0, color=WHITE, stroke_width=W_MAIN, tip_length=0.13,
                           max_tip_length_to_length_ratio=0.5, max_stroke_width_to_length_ratio=20)

    v_start = 88.0
    gap = arrow(v_start)

    def speed(alpha):
        return v_start + (V_RC_MAX - v_start) * rate_functions.ease_out_cubic(unit(alpha))

    def sweep(m, alpha):
        m.become(arrow(speed(alpha)))
        m.set_opacity(unit(alpha / 0.15))

    # the stop is the widest gap between the curves as drawn (P_A line and P_R curve, measured on screen)
    drawn = p_req.get_points()
    ax_line = p_av_line.get_start(), p_av_line.get_end()
    slope = (ax_line[1][1] - ax_line[0][1]) / (ax_line[1][0] - ax_line[0][0])
    gaps = ax_line[0][1] + slope * (drawn[:, 0] - ax_line[0][0]) - drawn[:, 1]
    widest = drawn[np.argmax(gaps), 0]
    stop_x = to_plot(o, speed(1.0), 0, P_AXIS)[0]
    assert abs(widest - stop_x) < 0.5 * AX_W * (vr[1] - vr[0]) / V_AXIS + 1e-3, "the arrow must stop at the widest gap"
    assert abs(speed(1.0) - V_RC_MAX) < 1e-9 and V_RC_MAX > V_TR_MIN * 3 ** -0.25   # right of the minimum of P_R
    return ax, p_req, p_av, excess, VGroup(label_a, label_r), gap, sweep, arrow


class Chapter5(ChapterOpening):
    NUMBER = 5

    def construct(self):
        self.lead()

        # 0. thrust required: page 5.1, section "Thrust required", eq-p51-TR-LD
        ax0, curve, labels0, marker, slide, stop0 = thrust_curve()
        assert in_box(VGroup(ax0, curve, labels0, marker), 0)
        self.beat(0, r"T_R = \frac{mg}{L/D}", [*ax0, curve], list(labels0))
        self.play_for(0.6, UpdateFromAlphaFunc(marker, slide))
        assert np.linalg.norm(marker.get_center()[:2] - stop0[:2]) < 1e-6 and in_box(marker, 0)

        # 1. Breguet range of a propeller aircraft: page 5.2, section "Propeller range", eq-p52-prop-R
        plane, tail, ground, ticks, bar, dividers, fuel, flown, rider, fly, state, x_start, x_end = range_flight()
        outline, thin, prop, _ = plane
        assert in_box(VGroup(rider, ground, ticks, fuel), 1)
        self.beat(1, r"R = \frac{\eta}{c}\,\frac{C_L}{C_D}\,\ln\frac{m_1}{m_2}",
                  [outline, VGroup(prop, *thin), VGroup(bar, dividers), ground, ticks], [tail, fuel])
        self.add(flown)
        self.play_for(0.7, UpdateFromAlphaFunc(VGroup(rider, fuel, flown), fly))
        assert in_box(VGroup(rider, ground, ticks, flown), 1)
        assert abs(flown.get_end()[0] - x_end) < 1e-6 and abs(flown.get_start()[0] - x_start) < 1e-6

        # 2. rate of climb from excess power: page 5.3, section "Excess thrust and excess power", def-p53-excess
        ax2, p_req, p_av, excess, labels2, gap, sweep, arrow = climb_power()
        assert in_box(VGroup(ax2, p_req, p_av, labels2, gap), 2)
        self.beat(2, r"R/C = \frac{P_A - P_R}{mg}", [*ax2, p_av, p_req], list(labels2))
        self.play_for(0.6, FadeIn(excess), UpdateFromAlphaFunc(gap, sweep))   # the excess power fills in as the arrow sweeps
        assert in_box(gap, 2)

        self.title()
