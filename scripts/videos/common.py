"""Shared code of the chapter opening animations of the AAE251 Lecture Notes (Manim Community 0.18).

One 10-second silent animation opens each chapter (chapter_1.py to chapter_5.py, one scene each). They follow
the course opening animation on the About page: three equations of the chapter are written one at a time, each
shrinks to a caption while its drawing draws itself above it, something in the drawing then moves as the
equation says, and the chapter title sets below the row. The chapter number and title come from
../standards.json (written by make_standards.py); never type them.

Every scene is a ChapterOpening and uses only play_for() and hold(), which count frames, so finish() can stop
the render when the animation is not exactly 300 frames (10.000 s at 30 frames per second).

Design rules (from the review of the course opening animation):
  - Every drawing is built in its final place at its final size. Nothing is scaled after it is drawn (Manim
    does not scale stroke widths), and no drawing crosses the equation on the stage or its neighbors.
  - Two line weights: W_MAIN (gold main lines) and W_SUB (gray secondary lines, thin gold details).
    Colors: GOLD, AGED and GRAY on black, and WHITE for the one thing the equation is about (a force arrow,
    the moving marker, a spacecraft).
  - An equation never morphs into a drawing: it becomes the caption (hand_off does this).
  - What moves obeys the equation on screen, and the script asserts it (see the asserts in the helpers below).
  - A fill is never added to the scene before its FadeIn and never gets a z index: in both cases Manim 0.18
    keeps it invisible until the play ends. Pass fills to hand_off; it puts them below the lines.
  - A rate function must stay within 0 and 1 (clamp it; a rounding error above 1 stops Manim).
  - Nothing moves once the title is set; the last two seconds are the poster.
  - No date, no semester, no assignment and nothing from a problem set on screen.

The drawing helpers airfoil_in_flow, aircraft, rocket and transfer_orbit are the ones of the course opening
animation of the About page (its script is kept with the lecture decks, outside this book).

Render (never inside OneDrive; see README.md in this folder):
    PYTHONDONTWRITEBYTECODE=1 manim render -r 1920,1080 --fps 30 --media_dir <folder outside OneDrive> \
        -o chapter_1 chapter_1.py Chapter1
"""
import json
from pathlib import Path

import numpy as np
from manim import (BLACK, BOLD, DOWN, RIGHT, UP, WHITE, AnimationGroup, Arrow, Circle, Create, Dot, FadeIn,
                   GrowFromCenter, LaggedStart, Line, MarkupText, MathTex, Polygon, Rectangle,
                   ReplacementTransform, Scene, Text, VGroup, VMobject, Write, config, rate_functions)

GOLD = "#CFB991"        # Purdue Boilermaker Gold
AGED = "#8E6F3E"        # Purdue Aged Gold
GRAY = "#9D9795"        # Purdue Railway Gray
config.background_color = BLACK
W_MAIN, W_SUB = 4.0, 2.0                                      # the two line weights

# ------------------------------------------------------------------ timing (seconds)
FPS = 30
FRAMES = 300                                                  # 10.000 s
T_LEAD = 0.2                                                  # clean black before the first stroke
T_WRITE, T_HOLD, T_HAND = 0.6, 0.5, 0.6                       # an equation is written, read, and handed to its drawing
T_TITLE, T_STILL = 0.8, 2.0                                   # the title sets, then all is still
T_ACTS = 10.0 - T_LEAD - 3 * (T_WRITE + T_HOLD + T_HAND) - T_TITLE - T_STILL   # 1.9 s for the three actions together

# ------------------------------------------------------------------ layout (the frame is 14.22 wide and 8 high)
SLOT_X = 4.1
XS = (-SLOT_X, 0.0, SLOT_X)                                   # the three drawings sit at these x
ICON_Y, CAP_Y = 1.85, 0.15                                    # row of drawings, row of small equations under it
BOX_W, BOX_H = 3.5, 2.6                                       # a drawing stays inside this box, centred on (x, ICON_Y)
STAGE_Y = -1.60                                               # where each equation is written
NUMBER_Y, RULE_Y, NAME_Y, SCHOOL_Y = -1.05, -1.78, -2.30, -3.02   # the title block
EQ_SCALE, CAP_SCALE = 1.6, 0.60                               # EQ_MAX_W and CAP_MAX_W shrink a wide equation
EQ_MAX_W, CAP_MAX_W = 9.0, 3.6
NAME_MAX_W = 9.6                                              # width of the longest chapter title; all use its text size
COURSE = "AAE 25100 Introduction to Aerospace Design"
FOIL_W, ROCKET_H, ORBIT_D = 3.1, 2.4, 2.3                     # default size of the drawings of the course animation
PLANE_L, PLANE_PITCH, WING_SET = 3.0, 3.0, 3.0                # aircraft length; pitch and wing setting in degrees

CHAPTERS = {c["number"]: c for c in
            json.loads((Path(__file__).resolve().parent.parent / "standards.json").read_text(encoding="utf-8"))["chapters"]}


def slot(i):
    """Centre of drawing i (0, 1, 2) as a point."""
    return np.array([XS[i], ICON_Y, 0.0])


def in_box(mobject, i, margin=0.0):
    """True when the mobject is inside the box of slot i. Assert it for every drawing, in every state it takes."""
    c = slot(i)
    return (mobject.get_left()[0] >= c[0] - BOX_W / 2 - margin and mobject.get_right()[0] <= c[0] + BOX_W / 2 + margin
            and mobject.get_bottom()[1] >= c[1] - BOX_H / 2 - margin and mobject.get_top()[1] <= c[1] + BOX_H / 2 + margin)


def unit(value):
    """Clamp a rate to 0..1."""
    return float(min(max(value, 0.0), 1.0))


# ------------------------------------------------------------------ geometry
def path(points, color=GOLD, width=W_MAIN, close=False):
    m = VMobject(stroke_color=color, stroke_width=width)
    pts = [np.array([p[0], p[1], 0.0]) for p in points]
    if close:
        pts.append(pts[0])
    m.set_points_as_corners(pts)
    return m


def airfoil_in_flow(width=FOIL_W, alpha_deg=PLANE_PITCH + WING_SET, eps=0.085, delta=0.09, reach=3.3, step=0.60):
    """Joukowski airfoil at angle of attack with potential-flow streamlines.
    Returns (outline, fill, streamlines, lift arrow, its label, function that gives the pulse rates)."""
    scale = width / (2 * reach)
    b, c = 1.0, complex(-eps, delta)
    R = abs(b - c)
    beta, al = np.arcsin(delta / R), np.radians(alpha_deg)
    gamma = 4 * np.pi * R * np.sin(al + beta)                  # Kutta condition, U = 1

    def w(z):                                                  # dW/dzeta = u - i v in the circle plane
        zp = z - c
        return np.exp(-1j * al) - R ** 2 * np.exp(1j * al) / zp ** 2 + 1j * gamma / (2 * np.pi * zp)

    def psi(z):                                                # stream function, zero on the airfoil (branch cut downstream)
        zp = z - c
        W = np.exp(-1j * al) * zp + R ** 2 * np.exp(1j * al) / zp + 1j * gamma / (2 * np.pi) * np.log(-zp)
        return W.imag - gamma / (2 * np.pi) * np.log(R)

    assert abs(w(complex(b, 0))) < 1e-9                        # the trailing edge is a stagnation point
    assert abs(psi(c + R * np.exp(2.0j))) < 1e-9

    def to_screen(z):                                          # map to the airfoil plane, freestream horizontal
        p = (z + b ** 2 / z) * np.exp(-1j * al) * scale
        return (p.real, p.imag)

    def seed(y0):                                              # point of the circle plane for a point far upstream
        z0 = complex(-reach, y0) * np.exp(1j * al)
        z = (z0 + np.sqrt(z0 ** 2 - 4 * b ** 2)) / 2
        return z if abs(z) >= 1 else (z0 - np.sqrt(z0 ** 2 - 4 * b ** 2)) / 2

    th = np.linspace(-beta, 2 * np.pi - beta, 241)
    outline = path([to_screen(c + R * np.exp(1j * t)) for t in th], GOLD, W_MAIN)
    fill = outline.copy().set_stroke(width=0).set_fill(GOLD, opacity=0.18)

    lines, transit = [], []
    for level in (-2.5, -1.5, -0.5, 0.5, 1.5, 2.5):            # equal steps of the stream function: where the lines
        lo, hi = -5.0, 5.0                                     # are close together the flow is fast
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if psi(seed(mid)) < level * step else (lo, mid)
        z = seed(0.5 * (lo + hi))
        pts, ts, t, ds = [to_screen(z)], [0.0], 0.0, 0.03
        for _ in range(4000):
            v1 = np.conj(w(z)); v1 /= abs(v1)
            zm = z + 0.5 * ds * v1
            v2 = np.conj(w(zm)); v2 /= abs(v2)
            z = z + ds * v2
            assert abs(z - c) > R                              # a streamline never enters the airfoil
            t += abs(1 - b ** 2 / zm ** 2) ** 2 * ds / abs(w(zm))   # dt = ds / V in the airfoil plane
            pts.append(to_screen(z)); ts.append(t)
            if pts[-1][0] > reach * scale:
                break
        line = path(pts[::3] + [pts[-1]], GRAY, W_SUB)
        line.set_stroke(color=[BLACK, GRAY, GRAY, GRAY, BLACK], width=W_SUB)      # the ends fade out
        line.set_sheen_direction(RIGHT)
        lines.append(line)
        transit.append(np.array(ts[::3] + [ts[-1]]))
    assert transit[3][-1] < transit[2][-1]                     # the flow just above the airfoil gets there first

    def pulse_rates(time_width):
        """Rate functions for ShowPassingFlash: each pulse moves at the local speed of its streamline."""
        ends = [(tk[-1], (1.0 / (len(tk) - 1)) / (tk[-1] - tk[-2])) for tk in transit]
        t_all = max(t_end + time_width / slope for t_end, slope in ends)

        def make(tk, t_end, slope):
            f = np.linspace(0, 1, len(tk))
            def rate(a):
                T = a * t_all
                F = float(np.interp(T, tk, f)) if T <= t_end else 1 + (T - t_end) * slope
                return min(F / (1 + time_width), 1.0)
            return rate
        return [make(tk, *e) for tk, e in zip(transit, ends)]

    q = to_screen(c + R * np.exp(1j * 2.2))                    # a point on the upper surface near the quarter chord
    top = max(p[1] for p in lines[-1].get_all_points())
    lift = Arrow([q[0], q[1], 0], [q[0], top + 0.34, 0], buff=0, color=WHITE, stroke_width=W_MAIN,
                 max_tip_length_to_length_ratio=0.30)
    label = MathTex("L", color=WHITE).scale(0.62).next_to(lift.get_end(), RIGHT, buff=0.20).shift(DOWN * 0.10)
    return outline, fill, VGroup(*lines), lift, label, pulse_rates


def aircraft(length=PLANE_L, pitch_deg=PLANE_PITCH):
    """Side view of a light single-engine trainer with a fixed nose-wheel gear, nose to the left (into the flow),
    pitched nose up. The coordinates are fractions of the length, from the spinner tip, before the pitch.
    Returns (outline, thin lines, propeller disc, tailplane, wing centre, wing chord, lift point, top of the canopy)."""
    c, s = np.cos(np.radians(pitch_deg)), np.sin(np.radians(pitch_deg))

    def at(x, y):                                              # pitch nose up about the wing, then scale
        dx, dy = x - 0.40, y
        return np.array([(0.40 + c * dx + s * dy - 0.5) * length, (-s * dx + c * dy) * length, 0.0])

    def curve(segments, color=GOLD, width=W_MAIN):             # smooth pieces and straight pieces, joined at corners
        m = VMobject(stroke_color=color, stroke_width=width)
        for smooth_piece, pts in segments:
            piece = VMobject()
            pts = [at(x, y) for x, y in pts]
            piece.set_points_smoothly(pts) if smooth_piece else piece.set_points_as_corners(pts)
            m.append_points(piece.points)
        return m

    outline = curve([
        (True, [(0.000, 0.000), (0.015, 0.016), (0.045, 0.026)]),                                   # spinner
        (False, [(0.045, 0.026), (0.048, 0.046)]),                                                   # front of the cowl
        (True, [(0.048, 0.046), (0.100, 0.056), (0.170, 0.062), (0.245, 0.066)]),                    # cowl
        (True, [(0.245, 0.066), (0.290, 0.108), (0.345, 0.132), (0.415, 0.134), (0.490, 0.114),      # canopy and
                (0.560, 0.088), (0.650, 0.068), (0.740, 0.056), (0.800, 0.050)]),                    # rear fuselage
        (False, [(0.800, 0.050), (0.905, 0.205), (0.975, 0.212), (1.000, 0.040), (1.000, 0.014)]),   # fin and rudder
        (True, [(1.000, 0.014), (0.900, 0.000), (0.780, -0.018), (0.640, -0.040), (0.500, -0.056),   # belly
                (0.360, -0.064), (0.220, -0.064), (0.120, -0.058), (0.048, -0.046)]),
        (False, [(0.048, -0.046), (0.045, -0.026)]),
        (True, [(0.045, -0.026), (0.015, -0.016), (0.000, 0.000)])])

    def wheel(x, y, r):
        return Circle(radius=r * length, stroke_color=GOLD, stroke_width=W_SUB).move_to(at(x, y))

    thin = VGroup(
        curve([(True, [(0.245, 0.066), (0.330, 0.066), (0.430, 0.072), (0.510, 0.086), (0.560, 0.088)])], GOLD, W_SUB),  # canopy sill
        curve([(False, [(0.318, 0.066), (0.332, 0.127)])], GOLD, W_SUB),                             # windshield bow
        curve([(False, [(0.425, -0.066), (0.436, -0.118)])], GOLD, W_SUB), wheel(0.438, -0.139, 0.021),   # main gear
        curve([(False, [(0.118, -0.058), (0.106, -0.122)])], GOLD, W_SUB), wheel(0.104, -0.141, 0.019))   # nose gear
    prop = curve([(False, [(0.045, -0.130), (0.045, 0.130)])], GRAY, W_SUB)
    t = np.linspace(0, 2 * np.pi, 40)
    tail = Polygon(*[at(0.925 + 0.065 * np.cos(a), 0.046 + 0.009 * np.sin(a)) for a in t[:-1]],
                   stroke_width=0, fill_color=GOLD, fill_opacity=1.0)
    return outline, thin, prop, tail, at(0.400, -0.056), 0.26 * length, at(0.335, -0.042), at(0.400, 0.134)


def rocket(height=ROCKET_H, burn=0.95):
    """Line drawing of a rocket. Returns (hull parts, propellant fill, plume, nozzle exit point)."""
    hw, base, shoulder, tip = 0.29, -1.30, 1.05, 1.90
    ln = tip - shoulder
    rho = (hw ** 2 + ln ** 2) / (2 * hw)                       # tangent ogive nose
    right = [(np.sqrt(rho ** 2 - s ** 2) + hw - rho, shoulder + s) for s in np.linspace(0, ln, 30)]
    body = [(-hw, base), (hw, base)] + right + [(-x, y) for x, y in right[::-1]]
    fin_r = [(hw, -0.70), (hw + 0.30, -1.14), (hw + 0.30, base), (hw, base)]
    fin_l = [(-x, y) for x, y in fin_r]
    exit_y = base - 0.28
    nozzle = [(-0.11, base), (-0.20, exit_y), (0.20, exit_y), (0.11, base)]
    hull = VGroup(path(body, close=True), path(fin_r), path(fin_l), path(nozzle))
    lo, hi = base + 0.09, shoulder - 0.05
    fuel = Rectangle(width=2 * (hw - 0.09), height=hi - lo, stroke_width=0, fill_color=GOLD, fill_opacity=0.75)
    fuel.move_to([0, (lo + hi) / 2, 0])
    u = np.linspace(0, 1, 24)
    edge = [(0.20 * (1 - s) ** 0.55 * (1 + 0.8 * s), exit_y - burn * s) for s in u]
    plume = Polygon(*[np.array([x, y, 0]) for x, y in edge] + [np.array([-x, y, 0]) for x, y in edge[::-1]],
                    stroke_width=0)
    plume.set_fill(color=[WHITE, GOLD, AGED, BLACK], opacity=1.0).set_sheen_direction(DOWN)   # bright at the nozzle
    scale = height / (tip - exit_y + burn)
    VGroup(hull, fuel, plume).scale(scale, about_point=np.zeros(3))
    return hull, fuel, plume, np.array([0.0, exit_y * scale, 0.0])


def transfer_orbit(diameter=ORBIT_D, ratio=0.45):
    """Hohmann transfer between two circular orbits.
    Returns (planet outline, planet fill, inner orbit, outer orbit, burn points, transfer arc, spacecraft dot,
    rate for drawing the arc, rate for moving the spacecraft)."""
    r2 = diameter / 2
    r1 = ratio * r2
    planet = Circle(radius=0.15, stroke_color=GOLD, stroke_width=W_SUB)
    disc = Circle(radius=0.15, stroke_width=0, fill_color=GOLD, fill_opacity=0.20)
    inner = Circle(radius=r1, stroke_color=GRAY, stroke_width=W_SUB)
    outer = Circle(radius=r2, stroke_color=GRAY, stroke_width=W_SUB)
    a, e = (r1 + r2) / 2, (r2 - r1) / (r2 + r1)
    th = np.linspace(0, np.pi, 90)
    r = a * (1 - e ** 2) / (1 + e * np.cos(th))                # planet at the focus, periapsis on the right
    assert abs(r[0] - r1) < 1e-9 and abs(r[-1] - r2) < 1e-9
    x, y = r * np.cos(th), r * np.sin(th)
    arc = path(list(zip(x, y)), GOLD, W_MAIN)
    burns = VGroup(Dot([r1, 0, 0], radius=0.065, color=GOLD), Dot([-r2, 0, 0], radius=0.065, color=GOLD))
    craft = Dot([r1, 0, 0], radius=0.085, color=WHITE)

    def anomaly(tau):                                          # true anomaly at the fraction tau of the transfer time
        M = np.pi * min(max(tau, 0.0), 1.0)
        E = M
        for _ in range(40):                                    # Kepler's equation, Newton's method
            E -= (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
        return 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))

    seg = np.hypot(np.diff(x), np.diff(y))
    cum = np.concatenate([[0.0], np.cumsum(seg)]) / seg.sum()
    unit = lambda v: float(min(max(v, 0.0), 1.0))              # a rounding error above 1 stops Manim
    draw = lambda tau: unit(anomaly(tau) / np.pi)              # Create goes by segment, and the segments are equal in angle
    move = lambda tau: unit(np.interp(anomaly(tau), th, cum))  # MoveAlongPath goes by arc length
    v_ratio = (move(0.002) / 0.002) / ((1 - move(0.998)) / 0.002)
    assert abs(v_ratio - r2 / r1) < 0.05 * r2 / r1             # speed at periapsis / speed at apoapsis = r2 / r1
    return planet, disc, inner, outer, burns, arc, craft, draw, move


# ------------------------------------------------------------------ the scene
class ChapterOpening(Scene):
    """Base of the five chapter scenes. A scene sets NUMBER and writes construct() as:

        self.lead()
        self.beat(0, tex, lines, fills)        # equation written, held, handed to its drawing in slot 0
        self.play_for(0.6, ...)                # the action of drawing 0 (whole frames)
        ... beats 1 and 2, with their actions; the three actions take T_ACTS seconds together ...
        self.title()                           # the chapter title sets and the poster holds; checks 300 frames
    """
    NUMBER = None

    def setup(self):
        self.frames = 0

    def _frames(self, seconds):
        n = round(seconds * FPS)
        assert n > 0 and abs(seconds * FPS - n) < 1e-9, f"{seconds} s is not a whole number of frames"
        self.frames += n
        return n

    def play_for(self, seconds, *animations, **kwargs):
        """self.play for exactly seconds * FPS frames (Manim counts the frames of a play by rounding up)."""
        self.play(*animations, run_time=self._frames(seconds) / FPS - 1e-4, **kwargs)

    def hold(self, seconds):
        """A still for exactly seconds * FPS frames (Manim counts the frames of a wait by rounding down)."""
        self.wait(self._frames(seconds) / FPS + 1e-4)

    def lead(self):
        self.hold(T_LEAD)

    def equation(self, tex):
        """The large equation, written on the stage."""
        eq = MathTex(tex, color=WHITE).scale(EQ_SCALE).set_stroke(WHITE, 1.2)
        if eq.width > EQ_MAX_W:
            eq.scale_to_fit_width(EQ_MAX_W)
        return eq.move_to([0, STAGE_Y, 0])

    def caption(self, tex, i):
        """The small equation under drawing i."""
        cap = MathTex(tex, color=GRAY).scale(CAP_SCALE)
        if cap.width > CAP_MAX_W:
            cap.scale_to_fit_width(CAP_MAX_W)
        return cap.move_to([XS[i], CAP_Y, 0])

    def beat(self, i, tex, lines, fills=()):
        """Write the equation, hold it, then shrink it to the caption of slot i while the drawing draws itself.
        lines are drawn in order (Create); fills fade in below them. Returns the caption."""
        eq, cap = self.equation(tex), self.caption(tex, i)
        self.play_for(T_WRITE, Write(eq))
        self.hold(T_HOLD)
        self.play_for(T_HAND, AnimationGroup(
            ReplacementTransform(eq, cap, rate_func=rate_functions.ease_in_out_cubic),
            AnimationGroup(*[FadeIn(m) for m in fills], LaggedStart(*[Create(m) for m in lines], lag_ratio=0.15)),
            lag_ratio=0.25))
        return cap

    def title(self):
        """The chapter title below the row, then the poster. Stops the render if the scene is not 300 frames."""
        chapter = CHAPTERS[self.NUMBER]
        ease_out = rate_functions.ease_out_cubic
        number = MarkupText(f'<span letter_spacing="1800">CHAPTER {self.NUMBER}</span>', font="Arial", weight=BOLD, color=WHITE)
        number.scale_to_fit_height(0.60).move_to([0, NUMBER_Y, 0])
        rule = Line(np.array([-0.7, RULE_Y, 0]), np.array([0.7, RULE_Y, 0]), stroke_color=GOLD, stroke_width=W_SUB)
        longest = max((c["topic"] for c in CHAPTERS.values()), key=len)
        size = NAME_MAX_W / Text(longest, font="Arial").width      # one text size for the five titles
        name = Text(chapter["topic"], font="Arial", color=GOLD).scale(size).move_to([0, NAME_Y, 0])
        assert name.width <= NAME_MAX_W + 0.6
        course = Text(COURSE, font="Arial", color=GRAY).scale_to_fit_width(4.6).move_to([0, SCHOOL_Y, 0])
        self.play_for(T_TITLE, LaggedStart(FadeIn(number, shift=UP * 0.15, rate_func=ease_out),
                                           GrowFromCenter(rule, rate_func=ease_out),
                                           FadeIn(name, shift=UP * 0.10, rate_func=ease_out),
                                           FadeIn(course, rate_func=ease_out), lag_ratio=0.30))
        self.hold(T_STILL)
        assert self.frames == FRAMES, f"the scene has {self.frames} frames, not {FRAMES}"
