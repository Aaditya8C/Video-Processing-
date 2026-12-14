"""Two-Phase Commit (2PC) - one continuous Manim simulation.

Story: a supermarket order touches three independent services (Warehouse A,
Warehouse B, Payment).  A Transaction Coordinator runs 2PC so they all end in
the same state.  Three orders are played on ONE canvas:

    order 1  everyone votes READY  -> COMMIT  -> ORDER CONFIRMED
    order 2  Warehouse B votes ABORT -> ABORT -> ORDER CANCELLED
    order 3  everyone is PREPARED, then the coordinator dies -> participants BLOCK

No voice-over, no captions.  State is shown with colour:
    orange = prepared / locked, green = committed, red = aborted.

Render:  manim -qm -r 1920,1080 --fps 30 two_phase_commit.py TwoPhaseCommit
"""
from manim import *
import numpy as np

# --------------------------------------------------------------------------
# Theme
# --------------------------------------------------------------------------
FONT = "DejaVu Sans"
C_BG = "#0b0b0d"
C_PANEL = "#16161a"
C_EDGE = "#3a3a42"
C_DIM = "#5b5b66"
C_ORANGE = "#ff7a1a"
C_GREEN = "#34c26b"
C_RED = "#ef4444"
C_TEXT = "#f4f4f5"
C_GREY = "#a1a1aa"
C_LIGHT = "#d4d4d8"

# --------------------------------------------------------------------------
# Layout (scene units; the default frame is 14.22 wide x 8 high)
# --------------------------------------------------------------------------
FRAME_HALF_W, FRAME_HALF_H = 7.111, 4.0

CUST_X, CUST_W, CUST_H = -6.0, 1.7, 1.7
CUST_R = CUST_X + CUST_W / 2                      # -5.15

COORD_X, COORD_W, COORD_H = -2.45, 2.3, 6.3
COORD_L = COORD_X - COORD_W / 2                   # -3.60
COORD_R = COORD_X + COORD_W / 2                   # -1.30

PART_X, PART_W, PART_H = 4.9, 3.2, 1.9
PART_L = PART_X - PART_W / 2                      #  3.30
PART_R = PART_X + PART_W / 2                      #  6.50

LANE_YS = [2.2, 0.0, -2.2]                        # one lane per participant
REQ_DY, RESP_DY = 0.28, -0.28                     # request lane above, response lane below

ENC_L, ENC_R = COORD_L - 0.25, PART_R + 0.25      # transaction boundary
ENC_T, ENC_B = COORD_H / 2 + 0.35, -COORD_H / 2 - 0.35

UNIT, UGAP, NUNITS = 0.28, 0.10, 6
ROW_W = NUNITS * UNIT + (NUNITS - 1) * UGAP       # 2.18


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------
def pt(x, y):
    return np.array([x, y, 0.0])


def txt(s, size, color=C_TEXT, bold=False):
    return Text(s, font=FONT, font_size=size, color=color,
                weight=BOLD if bold else NORMAL)


def fit(m, max_w=None, max_h=None):
    """Shrink (never enlarge) a mobject so it fits inside max_w x max_h."""
    if max_w is not None and m.width > max_w:
        m.scale_to_fit_width(max_w)
    if max_h is not None and m.height > max_h:
        m.scale_to_fit_height(max_h)
    return m


def polyline(*points):
    """Open polyline through the given points (a plain VMobject, no extra imports)."""
    return VMobject().set_points_as_corners([np.array(p, dtype=float) for p in points])


def pill(w, h, stroke, fill=None, fill_op=0.0, sw=2.5):
    r = RoundedRectangle(width=w, height=h, corner_radius=h / 2,
                         stroke_color=stroke, stroke_width=sw)
    r.set_fill(fill if fill else stroke, opacity=fill_op)
    return r


# kind -> (fill, stroke, text colour)
PACKET_STYLE = {
    "task":    (C_PANEL,  C_ORANGE, C_TEXT),
    "prepare": (C_ORANGE, C_ORANGE, C_BG),
    "ready":   (C_GREEN,  C_GREEN,  C_BG),
    "commit":  (C_GREEN,  C_GREEN,  C_BG),
    "abort":   (C_RED,    C_RED,    C_TEXT),
    "done":    (C_LIGHT,  C_LIGHT,  C_BG),
}


def make_packet(label, kind):
    """A message travelling between coordinator and participant."""
    fill, stroke, tcol = PACKET_STYLE[kind]
    t = fit(txt(label, 17, tcol, True), 1.7)
    bg = pill(t.width + 0.4, 0.4, stroke, fill, 1.0, sw=2)
    t.move_to(bg)
    return VGroup(bg, t)


def unit_style(state, pay=False):
    """(fill colour, fill opacity, stroke colour, stroke opacity) of one stock unit."""
    if state == "free":
        return (C_PANEL, 0.0, C_PANEL, 0.0) if pay else (C_PANEL, 0.0, C_DIM, 1.0)
    if state == "held":                       # reserved / locked by a PREPARED participant
        return (C_ORANGE, 1.0, C_ORANGE, 1.0)
    if state == "done":                       # committed
        return (C_GREEN, 1.0, C_GREEN, 1.0)
    if state == "gone":                       # sold - slot is empty
        return (C_PANEL, 0.0, C_DIM, 0.22)
    return (C_RED, 0.35, C_RED, 1.0)          # "fail": cannot be reserved


def set_unit(m, state, pay=False):
    fc, fo, sc, so = unit_style(state, pay)
    return m.set_fill(fc, opacity=fo).set_stroke(color=sc, width=2.5, opacity=so)


def unit_anim(m, state, pay=False):
    fc, fo, sc, so = unit_style(state, pay)
    return m.animate.set_fill(fc, opacity=fo).set_stroke(color=sc, width=2.5, opacity=so)


# state -> (badge colour, card border colour)
BADGE = {
    "IDLE":      (C_GREY,   C_EDGE),
    "WORKING":   (C_TEXT,   "#8a8a94"),
    "PREPARED":  (C_ORANGE, C_ORANGE),
    "COMMITTED": (C_GREEN,  C_GREEN),
    "ABORTED":   (C_RED,    C_RED),
}


# --------------------------------------------------------------------------
# Custom animation: a packet inflates at one end of a lane, glides to the
# other end and is absorbed there.  One object -> one smooth journey.
# --------------------------------------------------------------------------
class Flight(Animation):
    def __init__(self, mobject, start, end, grow=0.16, shrink=0.16, **kwargs):
        self.start_pt = np.array(start, dtype=float)
        self.end_pt = np.array(end, dtype=float)
        self.grow, self.shrink = grow, shrink
        kwargs.setdefault("rate_func", linear)
        super().__init__(mobject, introducer=True, remover=True, **kwargs)

    def interpolate_mobject(self, alpha):
        a = self.rate_func(alpha)
        a = min(max(a, 0.0), 1.0)
        u = a * a * (3 - 2 * a)                                  # ease in-out
        pos = self.start_pt + (self.end_pt - self.start_pt) * u
        scale, opacity = 1.0, 1.0
        if a < self.grow:
            scale = max(a / self.grow, 0.02)
        elif a > 1 - self.shrink:
            k = (a - (1 - self.shrink)) / self.shrink
            scale, opacity = max(1 - 0.6 * k, 0.02), 1 - k
        self.mobject.become(self.starting_mobject)
        self.mobject.scale(scale).move_to(pos)
        if opacity < 1.0:
            self.mobject.set_opacity(max(opacity, 0.0))


# --------------------------------------------------------------------------
# Participant (warehouse / payment service)
# --------------------------------------------------------------------------
class Participant:
    def __init__(self, lane, title, item, counter, qty, pay=False):
        self.lane, self.qty, self.pay = lane, qty, pay
        cx, cy = PART_X, LANE_YS[lane]
        self.cx, self.cy = cx, cy
        self.state_name = "IDLE"

        self.card = (RoundedRectangle(width=PART_W, height=PART_H, corner_radius=0.18,
                                      stroke_color=C_EDGE, stroke_width=3)
                     .set_fill(C_PANEL, opacity=1).move_to(pt(cx, cy)))
        self.title = fit(txt(title, 20, C_TEXT, True), 2.0).move_to(pt(cx, cy + 0.66))
        self.item = fit(txt(item, 16, C_GREY), 1.45)
        self.item.move_to(pt(cx - PART_W / 2 + 0.3 + self.item.width / 2, cy + 0.24))
        self.counter = self._make_counter(counter, C_TEXT)

        row_y = cy - 0.2
        if pay:
            self.bar = (RoundedRectangle(width=ROW_W, height=UNIT, corner_radius=0.08,
                                         stroke_color=C_DIM, stroke_width=2.5)
                        .set_fill(C_PANEL, opacity=0).move_to(pt(cx, row_y)))
            fw = ROW_W * 0.45
            self.units = [Rectangle(width=fw, height=UNIT - 0.08)
                          .move_to(pt(cx - ROW_W / 2 + 0.04 + fw / 2, row_y))]
        else:
            self.bar = None
            x0 = cx - ROW_W / 2 + UNIT / 2
            self.units = [Square(side_length=UNIT).move_to(pt(x0 + k * (UNIT + UGAP), row_y))
                          for k in range(NUNITS)]
        self.states = ["free"] * len(self.units)
        for u in self.units:
            set_unit(u, "free", pay)

        self.badge = self._make_badge("IDLE")

        # "?" shown while the participant waits for a decision that never comes
        qc = Circle(radius=0.17, stroke_color=C_ORANGE, stroke_width=3).set_fill(C_PANEL, opacity=1)
        qt = fit(txt("?", 16, C_ORANGE, True), 0.2)
        qc.move_to(pt(cx + 1.3, cy + 0.66))
        qt.move_to(qc)
        self.qmark = VGroup(qc, qt)

        parts = [self.card, self.title, self.item, self.counter]
        if self.bar is not None:
            parts.append(self.bar)
        parts += self.units + [self.badge]
        self.group = VGroup(*parts)

    # -- builders ---------------------------------------------------------
    def _make_counter(self, value, color):
        t = fit(txt(value, 16, color, True), 0.85)
        t.move_to(pt(self.cx + PART_W / 2 - 0.3 - t.width / 2, self.cy + 0.24))
        return t

    def _make_badge(self, name):
        col, _ = BADGE[name]
        t = fit(txt(name, 14, col, True), 1.3)
        bg = pill(1.5, 0.3, col, col, 0.16, sw=2).move_to(pt(self.cx, self.cy - 0.68))
        t.move_to(bg)
        return VGroup(bg, t)

    # -- bookkeeping ------------------------------------------------------
    def stock(self):
        return sum(1 for s in self.states if s in ("free", "held"))

    def idx(self, *names):
        return [k for k, s in enumerate(self.states) if s in names]

    def _set(self, idxs, state):
        anims = []
        for k in idxs:
            self.states[k] = state
            anims.append(unit_anim(self.units[k], state, self.pay))
        return anims

    def state_anims(self, name):
        _, border = BADGE[name]
        self.state_name = name
        return [Transform(self.badge, self._make_badge(name)),
                self.card.animate.set_stroke(color=border)]

    def counter_anim(self, color=C_TEXT):
        return Transform(self.counter, self._make_counter(f"x{self.stock()}", color))

    def glow(self, color):
        ring = (RoundedRectangle(width=PART_W, height=PART_H, corner_radius=0.18)
                .set_stroke(color=color, width=7, opacity=1).set_fill(opacity=0)
                .move_to(pt(self.cx, self.cy)))
        return ShowPassingFlash(ring, time_width=0.7)

    # -- animation groups used by the scene ------------------------------
    def prepare_group(self):
        """Local checks pass: reserve the goods / authorise the card, become PREPARED."""
        idx = self.idx("free")[:self.qty]
        return AnimationGroup(self.glow(C_ORANGE), *self._set(idx, "held"),
                              *self.state_anims("PREPARED"), run_time=1.4)

    def fail_group(self):
        """Not enough stock: the reservation fails, the participant aborts on its own."""
        idx = self.idx("free")
        return AnimationGroup(self.glow(C_RED), *self._set(idx, "fail"),
                              *self.state_anims("ABORTED"), run_time=1.4)

    def commit_group(self):
        idx = self.idx("held")
        return AnimationGroup(self.glow(C_GREEN), *self._set(idx, "done"),
                              *self.state_anims("COMMITTED"), run_time=1.2)

    def consume_group(self):
        """After COMMIT: stock really decreases / the payment is captured."""
        if self.pay:
            return AnimationGroup(Transform(self.counter, self._make_counter("PAID", C_GREEN)),
                                  run_time=1.0)
        anims = self._set(self.idx("done"), "gone")
        anims.append(self.counter_anim())
        return AnimationGroup(*anims, run_time=1.2)

    def abort_group(self):
        """After ABORT: release everything that was reserved."""
        idx = self.idx("held", "fail")
        if self.state_name == "ABORTED":                       # already aborted by itself
            return AnimationGroup(Indicate(self.badge, color=C_RED, scale_factor=1.15),
                                  *self._set(idx, "free"), run_time=1.2)
        return AnimationGroup(self.glow(C_RED), *self._set(idx, "free"),
                              *self.state_anims("ABORTED"), run_time=1.2)

    def reset_anims(self):
        anims = self.state_anims("IDLE")
        anims += self._set(self.idx("held", "done", "fail"), "free")
        if self.pay:
            anims.append(Transform(self.counter, self._make_counter("Rs 330", C_TEXT)))
        return anims

    def drain_group(self, k):
        """Other customers buy stock: only the last unit stays free."""
        idx = self.idx("free")[-k:]
        sold = self._set(idx, "gone")
        low = self.stock() <= 1
        return AnimationGroup(LaggedStart(*sold, lag_ratio=0.35),
                              self.counter_anim(C_RED if low else C_TEXT), run_time=2.0)

    def restock_group(self):
        idx = self.idx("gone")
        back = self._set(idx, "free")
        return AnimationGroup(LaggedStart(*back, lag_ratio=0.12),
                              self.counter_anim(C_TEXT), run_time=1.6)


# --------------------------------------------------------------------------
# One vote lamp per participant, inside the coordinator
# --------------------------------------------------------------------------
class VoteDot:
    def __init__(self, lane):
        cx, cy = COORD_R - 0.4, LANE_YS[lane]
        self.circle = (Circle(radius=0.2, stroke_color=C_DIM, stroke_width=3)
                       .set_fill(C_PANEL, opacity=1).move_to(pt(cx, cy)))
        self.check = (polyline(pt(-0.09, 0.0), pt(-0.02, -0.08), pt(0.10, 0.09))
                      .set_stroke(color=C_BG, width=4, opacity=0).shift(pt(cx, cy)))
        self.cross = (VGroup(Line(pt(-0.08, -0.08), pt(0.08, 0.08)),
                             Line(pt(-0.08, 0.08), pt(0.08, -0.08)))
                      .set_stroke(color=C_BG, width=4, opacity=0).shift(pt(cx, cy)))
        self.group = VGroup(self.circle, self.check, self.cross)

    def pop(self, ok):
        col = C_GREEN if ok else C_RED
        mark = self.check if ok else self.cross
        return AnimationGroup(
            self.circle.animate.set_fill(col, opacity=1).set_stroke(color=col, width=3),
            mark.animate.set_stroke(color=C_BG, width=4, opacity=1),
            run_time=0.45)

    def reset(self):
        return AnimationGroup(
            self.circle.animate.set_fill(C_PANEL, opacity=1).set_stroke(color=C_DIM, width=3),
            self.check.animate.set_stroke(opacity=0),
            self.cross.animate.set_stroke(opacity=0),
            run_time=0.5)


# --------------------------------------------------------------------------
# The scene
# --------------------------------------------------------------------------
class TwoPhaseCommit(Scene):

    # ---------------------------------------------------------------- setup
    def construct(self):
        self.camera.background_color = C_BG
        self.pairs = []            # (label, text, container) checked by the layout audit
        self.violations = []
        self.dots_on = False
        self.decision = None
        self.outcome = None

        self.build_world()
        self.opening()
        self.run_order(1041, "commit", first=True)
        self.prepare_failure_case()
        self.run_order(1042, "abort")
        self.prepare_blocking_case()
        self.run_order(1043, "crash")
        self.closing()
        self.finish_audit()

    def reg(self, label, text, container):
        self.pairs.append((label, text, container))

    def build_world(self):
        # participants -----------------------------------------------------
        self.parts = [
            Participant(0, "WAREHOUSE A", "Sanitiser", "x6", qty=1),
            Participant(1, "WAREHOUSE B", "Rice packets", "x6", qty=2),
            Participant(2, "PAYMENT SERVICE", "Card payment", "Rs 330", qty=1, pay=True),
        ]
        for p in self.parts:
            n = f"part{p.lane}"
            self.reg(n + " title", p.title, p.card)
            self.reg(n + " item", p.item, p.card)
            self.reg(n + " counter", p.counter, p.card)
            self.reg(n + " badge", p.badge[1], p.badge[0])
            self.reg(n + " qmark", p.qmark[1], p.qmark[0])

        # coordinator ------------------------------------------------------
        self.coord_box = (RoundedRectangle(width=COORD_W, height=COORD_H, corner_radius=0.2,
                                           stroke_color=C_ORANGE, stroke_width=3.5)
                          .set_fill(C_PANEL, opacity=1).move_to(pt(COORD_X, 0)))
        self.coord_title = fit(txt("COORDINATOR", 20, C_ORANGE, True), COORD_W - 0.5)
        self.coord_title.move_to(pt(COORD_X, 2.72))
        self.votes = [VoteDot(i) for i in range(3)]
        self.coord = VGroup(self.coord_box, self.coord_title, *[v.group for v in self.votes])
        self.reg("coordinator title", self.coord_title, self.coord_box)

        # customer ---------------------------------------------------------
        self.cust_box = (RoundedRectangle(width=CUST_W, height=CUST_H, corner_radius=0.2,
                                          stroke_color=C_EDGE, stroke_width=3)
                         .set_fill(C_PANEL, opacity=1).move_to(pt(CUST_X, 0)))
        head = Circle(radius=0.2, stroke_color=C_TEXT, stroke_width=3).move_to(pt(CUST_X, 0.34))
        body = Arc(radius=0.38, start_angle=0, angle=PI, stroke_color=C_TEXT,
                   stroke_width=3).move_to(pt(CUST_X, -0.1))
        cust_label = fit(txt("CUSTOMER", 15, C_GREY, True), CUST_W - 0.3).move_to(pt(CUST_X, -0.6))
        self.customer = VGroup(self.cust_box, head, body, cust_label)
        self.reg("customer label", cust_label, self.cust_box)
        self.cust_dots = VGroup(*[Dot(pt(CUST_X + dx, -1.75), radius=0.07, color=C_ORANGE)
                                  for dx in (-0.3, 0.0, 0.3)])

        # transaction boundary --------------------------------------------
        self.enc_rect = RoundedRectangle(width=ENC_R - ENC_L, height=ENC_T - ENC_B,
                                         corner_radius=0.3).move_to(pt((ENC_L + ENC_R) / 2, 0))
        self.enclosure = (DashedVMobject(self.enc_rect.copy().set_stroke(color=C_ORANGE, width=2.5),
                                         num_dashes=110, dashed_ratio=0.55)
                          .set_stroke(color=C_ORANGE, width=2.5, opacity=0.9))
        self.tag_bg = pill(1.7, 0.36, C_ORANGE, C_BG, 1.0, sw=2).move_to(pt(ENC_L + 1.1, ENC_T))
        self.tag_text = fit(txt("TXN #1041", 15, C_ORANGE, True), 1.45).move_to(self.tag_bg)
        self.tag = VGroup(self.tag_bg, self.tag_text)
        self.reg("txn tag", self.tag_text, self.tag_bg)

        # lanes ------------------------------------------------------------
        self.lanes = []
        for y in LANE_YS:
            req = Line(pt(COORD_R, y + REQ_DY), pt(PART_L, y + REQ_DY),
                       stroke_color=C_DIM, stroke_width=2).set_stroke(opacity=0.6)
            resp = Line(pt(PART_L, y + RESP_DY), pt(COORD_R, y + RESP_DY),
                        stroke_color=C_DIM, stroke_width=2).set_stroke(opacity=0.6)
            tip_r = (Triangle(fill_opacity=1, color=C_DIM, stroke_width=0).scale(0.07)
                     .rotate(-PI / 2).move_to(pt(PART_L - 0.06, y + REQ_DY)))
            tip_l = (Triangle(fill_opacity=1, color=C_DIM, stroke_width=0).scale(0.07)
                     .rotate(PI / 2).move_to(pt(COORD_R + 0.06, y + RESP_DY)))
            self.lanes.append(VGroup(req, resp, tip_r, tip_l))
        self.lane_group = VGroup(*self.lanes)

    # ------------------------------------------------------------ utilities
    def beat(self, t):
        """Wait t seconds; the customer's 'waiting' dots keep pulsing."""
        if not self.dots_on:
            self.wait(t)
            return
        for _ in range(max(1, round(t / 1.2))):
            self.play(LaggedStart(*[Indicate(d, scale_factor=1.7, color=C_ORANGE)
                                    for d in self.cust_dots], lag_ratio=0.3),
                      run_time=1.2)

    def request_wave(self, labels, kind, lag=0.28, run_time=2.2):
        flights = []
        for i, label in enumerate(labels):
            pk = make_packet(label, kind)
            w, y = pk.width, LANE_YS[i] + REQ_DY
            flights.append(Flight(pk, pt(COORD_R + 0.12 + w / 2, y),
                                  pt(PART_L - 0.12 - w / 2, y), run_time=run_time))
        self.play(LaggedStart(*flights, lag_ratio=lag))

    def response_wave(self, specs, lag=0.3, run_time=2.2):
        """specs: (lane, label, kind, vote) with vote 'ok' | 'no' | None."""
        anims = []
        for lane, label, kind, vote in specs:
            pk = make_packet(label, kind)
            w, y = pk.width, LANE_YS[lane] + RESP_DY
            flight = Flight(pk, pt(PART_L - 0.12 - w / 2, y),
                            pt(COORD_R + 0.12 + w / 2, y), run_time=run_time)
            dot = self.votes[lane]
            if vote:
                after = dot.pop(vote == "ok")
            else:
                after = Indicate(dot.circle, scale_factor=1.4, color=C_LIGHT, run_time=0.6)
            anims.append(AnimationGroup(flight, Succession(Wait(run_time * 0.86), after)))
        self.play(LaggedStart(*anims, lag_ratio=lag))

    def set_txn(self, txn):
        new = fit(txt(f"TXN #{txn}", 15, C_ORANGE, True), 1.45).move_to(self.tag_bg)
        self.play(Transform(self.tag_text, new), run_time=0.6)

    def make_ticket(self):
        body = (RoundedRectangle(width=0.5, height=0.64, corner_radius=0.08,
                                 stroke_color=C_ORANGE, stroke_width=3)
                .set_fill(C_PANEL, opacity=1))
        lines = VGroup(*[Line(pt(-0.14, dy), pt(0.14, dy), stroke_color=C_ORANGE, stroke_width=3)
                         for dy in (0.15, 0.0, -0.15)])
        return VGroup(body, lines)

    def send_ticket(self, with_flash=True):
        t = self.make_ticket()
        w = t.width
        self.play(Flight(t, pt(CUST_R + 0.12 + w / 2, 0), pt(COORD_L - 0.12 - w / 2, 0),
                         run_time=1.5))
        if with_flash:
            self.play(Flash(pt(COORD_L, 0), color=C_ORANGE, flash_radius=0.35,
                            line_length=0.1, num_lines=10), run_time=0.5)
        self.play(FadeIn(self.cust_dots), run_time=0.4)
        self.dots_on = True

    # ------------------------------------------------------------- stage 1
    def opening(self):
        # three independent services
        self.play(LaggedStart(*[FadeIn(p.group, shift=LEFT * 0.4) for p in self.parts],
                              lag_ratio=0.35), run_time=2.0)
        self.wait(0.8)
        # the customer places an order
        self.play(FadeIn(self.customer, shift=RIGHT * 0.4), run_time=0.8)
        self.wait(0.3)
        t = self.make_ticket()
        w = t.width
        self.play(Flight(t, pt(CUST_R + 0.12 + w / 2, 0), pt(COORD_L - 0.12 - w / 2, 0),
                         run_time=1.5))
        # ...and a coordinator takes it over
        self.play(FadeIn(self.coord, scale=0.9), run_time=0.9)
        self.play(FadeIn(self.cust_dots), run_time=0.4)
        self.dots_on = True
        # connections to every participant
        self.play(LaggedStart(*[AnimationGroup(Create(l[0]), Create(l[1]), FadeIn(l[2]), FadeIn(l[3]))
                                for l in self.lanes], lag_ratio=0.3), run_time=1.8)
        # one transaction boundary around everything
        self.play(FadeIn(self.enclosure), FadeIn(self.tag), run_time=1.0)
        self.play(Indicate(self.tag, color=C_ORANGE, scale_factor=1.15), run_time=0.8)
        self.audit("setup")

    def dispatch_tasks(self):
        self.request_wave(["SANITISER x1", "RICE x2", "PAY Rs 330"], "task")
        self.play(LaggedStart(*[AnimationGroup(*p.state_anims("WORKING"), run_time=0.6)
                                for p in self.parts], lag_ratio=0.2))
        self.beat(0.8)

    # ------------------------------------------------------------- stage 2
    def phase1(self, fail_lane=None):
        self.request_wave(["PREPARE"] * 3, "prepare")
        self.beat(0.5)
        groups = [p.fail_group() if i == fail_lane else p.prepare_group()
                  for i, p in enumerate(self.parts)]
        self.play(LaggedStart(*groups, lag_ratio=0.35))
        self.beat(0.7)
        specs = []
        for i in range(3):
            if i == fail_lane:
                specs.append((i, "ABORT", "abort", "no"))
            else:
                specs.append((i, "READY", "ready", "ok"))
        self.response_wave(specs)
        if fail_lane is None:
            # READY is not COMMITTED: everyone is locked and waiting for the verdict
            self.play(*[Indicate(p.badge, color=C_ORANGE, scale_factor=1.12) for p in self.parts],
                      run_time=1.2)
        self.beat(0.6)
        self.audit("after votes")

    # ------------------------------------------------------------- stage 3
    def show_decision(self, decision):
        ok = decision == "COMMIT"
        col = C_GREEN if ok else C_RED
        t = fit(txt(decision, 19, C_BG if ok else C_TEXT, True), 1.2)
        bg = pill(1.5, 0.46, col, col, 1.0).move_to(pt(COORD_X - 0.2, 1.1))
        t.move_to(bg)
        self.decision = VGroup(bg, t)
        self.reg("decision", t, bg)
        self.play(FadeIn(self.decision, scale=0.6),
                  Flash(self.decision.get_center(), color=col, flash_radius=0.6,
                        line_length=0.1, num_lines=10),
                  run_time=0.9)

    def phase2(self, decision):
        ok = decision == "COMMIT"
        self.show_decision(decision)
        self.beat(0.6)
        self.request_wave([decision] * 3, "commit" if ok else "abort")
        self.beat(0.4)
        if ok:
            self.play(LaggedStart(*[p.commit_group() for p in self.parts], lag_ratio=0.3))
            self.beat(0.5)
            self.play(LaggedStart(*[p.consume_group() for p in self.parts], lag_ratio=0.3))
        else:
            self.play(LaggedStart(*[p.abort_group() for p in self.parts], lag_ratio=0.3))
        self.beat(0.6)
        self.audit("after decision applied")
        self.response_wave([(i, "DONE", "done", None) for i in range(3)])
        self.beat(0.5)
        col = C_GREEN if ok else C_RED
        ring = (self.enc_rect.copy().set_stroke(color=col, width=7, opacity=1).set_fill(opacity=0))
        self.play(FadeOut(self.decision, run_time=0.8),
                  *[v.reset() for v in self.votes],
                  ShowPassingFlash(ring, time_width=0.5, run_time=1.6))
        self.decision = None

    def deliver_outcome(self, ok):
        col = C_GREEN if ok else C_RED
        icon = VGroup(Circle(radius=0.22, stroke_color=col, stroke_width=3).set_fill(col, opacity=1))
        if ok:
            icon.add(polyline(pt(-0.1, 0.0), pt(-0.03, -0.08), pt(0.11, 0.1))
                     .set_stroke(color=C_BG, width=4))
        else:
            icon.add(Line(pt(-0.08, -0.08), pt(0.08, 0.08)).set_stroke(color=C_BG, width=4),
                     Line(pt(-0.08, 0.08), pt(0.08, -0.08)).set_stroke(color=C_BG, width=4))
        w, y = icon.width, -0.55
        self.play(Flight(icon, pt(COORD_L - 0.12 - w / 2, y), pt(CUST_R + 0.12 + w / 2, y),
                         run_time=1.6))
        bg = (RoundedRectangle(width=1.6, height=0.9, corner_radius=0.15,
                               stroke_color=col, stroke_width=3).set_fill(col, opacity=0.15)
              .move_to(pt(CUST_X, -1.75)))
        label = fit(txt("ORDER\nCONFIRMED" if ok else "ORDER\nCANCELLED", 17, col, True),
                    bg.width - 0.3, bg.height - 0.2).move_to(bg)
        self.outcome = VGroup(bg, label)
        self.reg("outcome", label, bg)
        self.play(FadeOut(self.cust_dots), FadeIn(self.outcome, shift=DOWN * 0.2),
                  self.cust_box.animate.set_stroke(color=col), run_time=0.8)
        self.dots_on = False
        self.audit("outcome")
        self.wait(2.2)

    # ---------------------------------------------------------- one full order
    def run_order(self, txn, scenario, first=False):
        if not first:
            self.set_txn(txn)
            self.send_ticket()
        self.dispatch_tasks()
        self.phase1(fail_lane=1 if scenario == "abort" else None)
        if scenario == "crash":
            self.coordinator_crash()
            return
        decision = "ABORT" if scenario == "abort" else "COMMIT"
        self.phase2(decision)
        self.deliver_outcome(decision == "COMMIT")

    # --------------------------------------------------- between the orders
    def _reset_for_next_order(self):
        anims = [FadeOut(self.outcome), self.cust_box.animate.set_stroke(color=C_EDGE)]
        for p in self.parts:
            anims += p.reset_anims()
        self.play(*anims, run_time=1.0)
        self.outcome = None

    def prepare_failure_case(self):
        self._reset_for_next_order()
        # other customers have bought most of Warehouse B's rice
        self.play(self.parts[1].drain_group(3))
        self.wait(0.6)
        self.audit("before order 2")

    def prepare_blocking_case(self):
        self._reset_for_next_order()
        self.play(self.parts[1].restock_group())
        self.wait(0.6)
        self.audit("before order 3")

    # ----------------------------------------------- coordinator failure case
    def coordinator_crash(self):
        self.beat(0.4)
        x = VGroup(Circle(radius=0.32, stroke_color=C_RED, stroke_width=4).set_fill(C_RED, opacity=0.2),
                   Line(pt(-0.14, -0.14), pt(0.14, 0.14), stroke_color=C_RED, stroke_width=5),
                   Line(pt(-0.14, 0.14), pt(0.14, -0.14), stroke_color=C_RED, stroke_width=5))
        x.move_to(pt(COORD_X, -0.95))
        down = fit(txt("DOWN", 16, C_RED, True), 1.2).move_to(pt(COORD_X, -1.55))
        self.crash_icon = VGroup(x, down)
        self.reg("crash label", down, self.coord_box)
        self.play(FadeIn(self.crash_icon, scale=0.6),
                  Flash(x.get_center(), color=C_RED, flash_radius=0.6, line_length=0.1, num_lines=10),
                  self.coord_box.animate.set_stroke(color=C_RED),
                  self.coord_title.animate.set_opacity(0.3),
                  *[v.circle.animate.set_opacity(0.35) for v in self.votes],
                  *[v.check.animate.set_stroke(opacity=0.35) for v in self.votes],
                  self.lane_group.animate.set_opacity(0.15),
                  run_time=1.2)
        self.play(*[FadeIn(p.qmark, scale=0.6) for p in self.parts], run_time=0.8)
        self.beat(0.6)
        for _ in range(5):                      # they just sit there - locked and waiting
            pulses = []
            for p in self.parts:
                held = [p.units[k] for k in p.idx("held")]
                pulses.append(Indicate(VGroup(*held), color=C_ORANGE, scale_factor=1.15))
                pulses.append(Indicate(p.qmark, color=C_ORANGE, scale_factor=1.35))
            pulses += [Indicate(d, scale_factor=1.7, color=C_ORANGE) for d in self.cust_dots]
            self.play(*pulses, run_time=1.5)
        self.audit("blocked")
        self.wait(1.0)

    def closing(self):
        self.play(*[FadeOut(m) for m in self.mobjects], run_time=1.5)
        self.wait(0.5)

    # ---------------------------------------------------------- layout audit
    @staticmethod
    def _box(m):
        return m.get_left()[0], m.get_right()[0], m.get_bottom()[1], m.get_top()[1]

    def audit(self, name):
        """Fail-soft layout check: every text inside its container, everything inside
        the frame, no two texts overlapping.  Violations are written to layout_report.txt."""
        issues = []
        family = [m for top in self.mobjects for m in top.get_family()]
        present = {id(m) for m in family}
        for label, t, c in self.pairs:
            if id(t) not in present or id(c) not in present:
                continue
            tl, tr, tb, tt = self._box(t)
            cl, cr, cb, ct = self._box(c)
            if tl < cl + 0.05 or tr > cr - 0.05 or tb < cb + 0.03 or tt > ct - 0.03:
                issues.append(f"[{name}] text '{label}' is not inside its container")
        for top in self.mobjects:
            try:
                l, r, b, t = self._box(top)
            except Exception:
                continue
            if l < -FRAME_HALF_W + 0.05 or r > FRAME_HALF_W - 0.05 \
                    or b < -FRAME_HALF_H + 0.05 or t > FRAME_HALF_H - 0.05:
                issues.append(f"[{name}] {type(top).__name__} leaves the frame "
                              f"(x {l:.2f}..{r:.2f}, y {b:.2f}..{t:.2f})")
        texts = [m for m in family if isinstance(m, Text)]
        for i in range(len(texts)):
            for j in range(i + 1, len(texts)):
                a, b = self._box(texts[i]), self._box(texts[j])
                if min(a[1], b[1]) - max(a[0], b[0]) > 0.02 and min(a[3], b[3]) - max(a[2], b[2]) > 0.02:
                    issues.append(f"[{name}] two texts overlap near x={a[0]:.2f}, y={a[2]:.2f}")
        self.violations += issues
        print(f"[layout audit] {name}: " + ("OK" if not issues else f"{len(issues)} issue(s)"))
        for s in issues:
            print("   ", s)

    def finish_audit(self):
        with open("layout_report.txt", "w") as f:
            f.write("\n".join(self.violations))
        print(f"[layout audit] total issues: {len(self.violations)}")
