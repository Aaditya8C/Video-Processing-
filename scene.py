from manim import *

# Standalone visual lesson: Two-Phase Locking (2PL)
# Render at 1920x1080 / 60 fps for smooth motion.

BG = "#08111F"
PANEL = "#111F33"
PANEL_2 = "#162840"
WHITE_ = "#F4F7FB"
MUTED = "#91A4BC"
BLUE = "#45B7F7"       # Transaction T1
ORANGE = "#FFAA5C"     # Transaction T2
GREEN = "#54D69A"      # Granted / growing
RED = "#FF657A"        # Waiting / invalid
YELLOW = "#FFD166"     # Lock point / important
PURPLE = "#B69CFF"


class TwoPhaseLocking(Scene):
    def construct(self):
        self.camera.background_color = BG
        self.title = None
        self.intro_visual()
        self.phase_map()
        self.lock_simulation()
        self.lock_point_and_rule()
        self.strict_2pl()
        self.summary_visual()

    # ---------- reusable visual helpers ----------
    def top_title(self, text):
        new = Text(text, font_size=38, weight=BOLD, color=WHITE_)
        new.to_edge(UP, buff=0.35)
        if self.title is None:
            self.play(FadeIn(new, shift=DOWN * 0.15), run_time=0.55)
        else:
            self.play(Transform(self.title, new), run_time=0.45)
            return self.title
        self.title = new
        return new

    def panel(self, width, height, color=PANEL, radius=0.18):
        return RoundedRectangle(
            width=width, height=height, corner_radius=radius,
            stroke_color="#2A405C", stroke_width=1.6,
            fill_color=color, fill_opacity=0.96
        )

    def pill(self, label, color, width=1.55, height=0.48, font=21):
        r = RoundedRectangle(width=width, height=height, corner_radius=0.16,
                             stroke_color=color, stroke_width=2,
                             fill_color=color, fill_opacity=0.16)
        t = Text(label, font_size=font, weight=BOLD, color=color)
        t.move_to(r)
        return VGroup(r, t)

    def transaction(self, name, color):
        body = self.panel(2.25, 0.92, PANEL_2)
        stripe = RoundedRectangle(width=0.12, height=0.72, corner_radius=0.05,
                                  stroke_width=0, fill_color=color, fill_opacity=1)
        stripe.move_to(body.get_left() + RIGHT * 0.14)
        name_t = Text(name, font_size=29, weight=BOLD, color=color)
        name_t.move_to(body.get_center() + RIGHT * 0.12)
        return VGroup(body, stripe, name_t)

    def resource(self, name, value, color=YELLOW):
        body = self.panel(2.15, 1.12, PANEL_2)
        label = Text(name, font_size=22, weight=BOLD, color=YELLOW)
        val = Text(value, font_size=29, weight=BOLD, color=WHITE_)
        label.move_to(body.get_center() + UP * 0.22)
        val.move_to(body.get_center() + DOWN * 0.22)
        return VGroup(body, label, val)

    def status(self, text, color, width=2.0):
        return self.pill(text, color, width=width, height=0.48, font=19)

    def phase_bar(self, x1, x2, y, label, color, sublabel):
        line = Line([x1, y, 0], [x2, y, 0], color=color, stroke_width=10)
        dot1 = Dot([x1, y, 0], radius=0.075, color=color)
        dot2 = Dot([x2, y, 0], radius=0.075, color=color)
        title = Text(label, font_size=26, weight=BOLD, color=color)
        title.move_to([(x1 + x2) / 2, y + 0.48, 0])
        sub = Text(sublabel, font_size=19, color=WHITE_)
        sub.move_to([(x1 + x2) / 2, y - 0.48, 0])
        return VGroup(line, dot1, dot2, title, sub)

    def step_card(self, number, operation, detail, color):
        card = self.panel(4.0, 0.92)
        n = self.pill(str(number), color, width=0.52, height=0.52, font=20)
        op = Text(operation, font_size=23, weight=BOLD, color=color)
        desc = Text(detail, font_size=17, color=WHITE_)
        n.move_to(card.get_left() + RIGHT * 0.42)
        op.move_to(card.get_center() + LEFT * 0.38 + UP * 0.15)
        desc.move_to(card.get_center() + RIGHT * 0.45 + DOWN * 0.2)
        if desc.width > 2.75:
            desc.scale_to_fit_width(2.75)
        return VGroup(card, n, op, desc)

    def fade_scene(self):
        mobs = [m for m in self.mobjects if m is not self.title]
        if mobs:
            self.play(*[FadeOut(m) for m in mobs], run_time=0.45)

    # ---------- scenes ----------
    def intro_visual(self):
        title = Text("TWO-PHASE LOCKING", font_size=58, weight=BOLD, color=WHITE_)
        title.move_to(UP * 1.15)
        subtitle = Text("2PL  ·  A rule for acquiring and releasing database locks",
                        font_size=24, color=MUTED)
        subtitle.next_to(title, DOWN, buff=0.35)

        growing = self.panel(3.3, 1.35)
        growing.set_stroke(GREEN, 2.5)
        g1 = Text("GROWING", font_size=28, weight=BOLD, color=GREEN)
        g2 = Text("Acquire locks", font_size=21, color=WHITE_)
        VGroup(g1, g2).arrange(DOWN, buff=0.12).move_to(growing)

        shrinking = self.panel(3.3, 1.35)
        shrinking.set_stroke(RED, 2.5)
        s1 = Text("SHRINKING", font_size=28, weight=BOLD, color=RED)
        s2 = Text("Release locks", font_size=21, color=WHITE_)
        VGroup(s1, s2).arrange(DOWN, buff=0.12).move_to(shrinking)

        growing.move_to(LEFT * 2.15 + DOWN * 1.05)
        shrinking.move_to(RIGHT * 2.15 + DOWN * 1.05)
        arrow = Arrow(growing.get_right() + RIGHT * 0.15,
                      shrinking.get_left() + LEFT * 0.15,
                      color=YELLOW, stroke_width=5, buff=0.05)
        self.play(Write(title), FadeIn(subtitle, shift=UP * 0.12), run_time=1.0)
        self.play(FadeIn(growing, shift=UP * 0.25), GrowArrow(arrow),
                  FadeIn(shrinking, shift=UP * 0.25), run_time=1.0)
        self.play(Indicate(growing, color=GREEN), Indicate(shrinking, color=RED), run_time=0.8)
        self.wait(0.8)
        self.play(FadeOut(VGroup(title, subtitle, growing, shrinking, arrow)), run_time=0.5)
        self.title = None

    def phase_map(self):
        self.top_title("The two phases of one transaction")
        # horizontal time axis
        y = -0.45
        x0, x1, x2, x3 = -5.5, -0.25, 0.25, 5.5
        axis = Arrow([-5.8, y - 0.75, 0], [5.8, y - 0.75, 0],
                     color=MUTED, buff=0, stroke_width=2.5)
        grow = self.phase_bar(x0, x1, y, "GROWING PHASE", GREEN,
                              "Lock / upgrade allowed  ·  Unlock forbidden")
        shrink = self.phase_bar(x2, x3, y, "SHRINKING PHASE", RED,
                                "Unlock allowed  ·  New lock forbidden")
        lock_point = Dot([0, y, 0], radius=0.16, color=YELLOW)
        lp_label = Text("LOCK POINT", font_size=20, weight=BOLD, color=YELLOW)
        lp_label.next_to(lock_point, UP, buff=0.55)
        divider = DashedLine([0, 1.45, 0], [0, -1.55, 0], color=YELLOW, dash_length=0.12)
        time_label = Text("TIME  →", font_size=18, color=MUTED).next_to(axis, RIGHT, buff=0.1)

        rule = self.panel(9.8, 0.78)
        rule_text = Text("Once a transaction releases its first lock, it can never acquire another lock.",
                         font_size=23, weight=BOLD, color=WHITE_)
        rule.move_to(DOWN * 2.55)
        rule_text.move_to(rule)

        self.play(Create(axis), FadeIn(time_label), run_time=0.6)
        self.play(Create(grow), run_time=1.1)
        self.play(Create(shrink), run_time=1.1)
        self.play(Create(divider), FadeIn(lock_point, scale=1.4), FadeIn(lp_label), run_time=0.65)
        self.play(FadeIn(rule), FadeIn(rule_text, shift=UP * 0.1), run_time=0.6)
        self.play(Indicate(lp_label, color=YELLOW), run_time=0.7)
        self.wait(1.2)
        self.fade_scene()

    def lock_simulation(self):
        self.top_title("Watch a transaction follow 2PL")
        # Layout: transaction on left, lock table on right, operations along bottom.
        t1 = self.transaction("T1", BLUE).move_to(LEFT * 4.6 + UP * 1.15)
        t2 = self.transaction("T2", ORANGE).move_to(LEFT * 4.6 + DOWN * 0.45)
        db = self.resource("DATA ITEM A", "Balance = 100").move_to(RIGHT * 3.8 + UP * 1.15)
        db_b = self.resource("DATA ITEM B", "Status = Open").move_to(RIGHT * 3.8 + DOWN * 0.65)
        self.play(FadeIn(t1, shift=RIGHT * 0.2), FadeIn(t2, shift=RIGHT * 0.2),
                  FadeIn(db, shift=LEFT * 0.2), FadeIn(db_b, shift=LEFT * 0.2), run_time=0.8)

        # Lock table panel
        table = self.panel(4.1, 1.55)
        table.move_to(UP * 2.0 + RIGHT * 0.3)
        table_title = Text("LOCK TABLE", font_size=20, weight=BOLD, color=MUTED)
        table_title.next_to(table, UP, buff=0.12)
        headers = VGroup(Text("Item", font_size=17, color=MUTED),
                         Text("Lock", font_size=17, color=MUTED),
                         Text("Owner", font_size=17, color=MUTED)).arrange(RIGHT, buff=0.8)
        headers.move_to(table.get_top() + DOWN * 0.3)
        row_a = VGroup(Text("A", font_size=20, color=WHITE_), Text("—", font_size=20, color=MUTED),
                       Text("—", font_size=20, color=MUTED)).arrange(RIGHT, buff=0.95)
        row_a.move_to(table.get_center() + DOWN * 0.12)
        row_b = VGroup(Text("B", font_size=20, color=WHITE_), Text("—", font_size=20, color=MUTED),
                       Text("—", font_size=20, color=MUTED)).arrange(RIGHT, buff=0.95)
        row_b.move_to(table.get_center() + DOWN * 0.52)
        self.play(FadeIn(table), FadeIn(table_title), FadeIn(headers), FadeIn(row_a), FadeIn(row_b), run_time=0.6)

        # phase indicator and operation strip
        phase = self.status("GROWING", GREEN, 1.8).move_to(LEFT * 4.5 + DOWN * 1.85)
        op_panel = self.panel(8.5, 0.72).move_to(DOWN * 2.75 + RIGHT * 0.65)
        op_text = Text("T1: lock-S(A)  →  read(A)", font_size=23, weight=BOLD, color=GREEN)
        op_text.move_to(op_panel)
        self.play(FadeIn(phase), FadeIn(op_panel), FadeIn(op_text), run_time=0.6)

        # T1 gets S(A)
        req_a = Arrow(t1.get_right(), db.get_left(), color=GREEN, buff=0.12, stroke_width=5)
        lock_a = self.status("S  ·  T1", GREEN, 1.45).move_to(db.get_bottom() + DOWN * 0.42)
        self.play(GrowArrow(req_a), run_time=0.55)
        self.play(Transform(row_a[1], Text("S", font_size=20, color=GREEN).move_to(row_a[1])),
                  Transform(row_a[2], Text("T1", font_size=20, color=GREEN).move_to(row_a[2])),
                  FadeIn(lock_a), run_time=0.55)
        self.play(Transform(op_text, Text("T1 reads A while holding S(A)", font_size=23,
                                          weight=BOLD, color=GREEN).move_to(op_panel)), run_time=0.5)
        self.play(Indicate(db, color=GREEN), run_time=0.6)

        # T1 obtains X(B) before any unlock
        req_b = Arrow(t1.get_right() + DOWN * 0.12, db_b.get_left(), color=GREEN, buff=0.12, stroke_width=5)
        lock_b = self.status("X  ·  T1", GREEN, 1.45).move_to(db_b.get_bottom() + DOWN * 0.42)
        self.play(GrowArrow(req_b), run_time=0.55)
        self.play(Transform(row_b[1], Text("X", font_size=20, color=GREEN).move_to(row_b[1])),
                  Transform(row_b[2], Text("T1", font_size=20, color=GREEN).move_to(row_b[2])),
                  FadeIn(lock_b), run_time=0.55)
        self.play(Transform(op_text, Text("T1 obtains X(B), then writes B", font_size=23,
                                          weight=BOLD, color=GREEN).move_to(op_panel)), run_time=0.5)
        self.play(Indicate(db_b, color=GREEN), run_time=0.6)

        # T2 requests X(A) and waits while T1 owns S(A) -- incompatible.
        wait_arrow = Arrow(t2.get_right(), db.get_left() + DOWN * 0.22,
                           color=RED, buff=0.12, stroke_width=5)
        wait = self.status("WAITING", RED, 1.45).move_to(t2.get_bottom() + DOWN * 0.28)
        self.play(GrowArrow(wait_arrow), FadeIn(wait), run_time=0.65)
        self.play(Transform(op_text, Text("T2 requests X(A)  ·  WAIT", font_size=23,
                                          weight=BOLD, color=RED).move_to(op_panel)), run_time=0.5)
        self.play(Indicate(lock_a, color=YELLOW), run_time=0.6)

        # T1 releases its first lock -> shrinking starts. T2 gets lock.
        self.play(Transform(phase, self.status("SHRINKING", RED, 1.95).move_to(phase)), run_time=0.45)
        self.play(Transform(op_text, Text("T1 unlocks A  ·  shrinking phase begins", font_size=22,
                                          weight=BOLD, color=RED).move_to(op_panel)), run_time=0.5)
        self.play(FadeOut(lock_a), Transform(row_a[1], Text("—", font_size=20, color=MUTED).move_to(row_a[1])),
                  Transform(row_a[2], Text("—", font_size=20, color=MUTED).move_to(row_a[2])),
                  FadeOut(wait_arrow), FadeOut(wait), run_time=0.65)
        grant = self.status("X  ·  T2", ORANGE, 1.45).move_to(db.get_bottom() + DOWN * 0.42)
        self.play(FadeIn(grant), Transform(row_a[1], Text("X", font_size=20, color=ORANGE).move_to(row_a[1])),
                  Transform(row_a[2], Text("T2", font_size=20, color=ORANGE).move_to(row_a[2])), run_time=0.55)
        self.play(Transform(op_text, Text("T2 is granted X(A) after T1 releases A", font_size=21,
                                          weight=BOLD, color=ORANGE).move_to(op_panel)), run_time=0.5)
        self.play(Indicate(db, color=ORANGE), run_time=0.6)

        self.play(Transform(op_text, Text("T1 releases its remaining lock(s)  ·  COMMIT", font_size=21,
                                          weight=BOLD, color=WHITE_).move_to(op_panel)), run_time=0.5)
        self.play(FadeOut(lock_b), Transform(row_b[1], Text("—", font_size=20, color=MUTED).move_to(row_b[1])),
                  Transform(row_b[2], Text("—", font_size=20, color=MUTED).move_to(row_b[2])), run_time=0.55)
        self.play(Indicate(phase, color=RED), run_time=0.6)
        self.wait(1.0)
        self.fade_scene()

    def lock_point_and_rule(self):
        self.top_title("The lock point: the turning point")
        # Visualize a transaction's lock count over time.
        axes = Axes(x_range=[0, 10, 1], y_range=[0, 4, 1],
                    x_length=10.2, y_length=3.5,
                    axis_config={"color": MUTED, "stroke_width": 2,
                                 "include_numbers": False},
                    tips=False).move_to(DOWN * 0.45)
        xlab = Text("TIME", font_size=18, color=MUTED).next_to(axes.x_axis, RIGHT, buff=0.12)
        ylab = Text("LOCKS HELD", font_size=18, color=MUTED).rotate(PI / 2)
        ylab.next_to(axes.y_axis, LEFT, buff=0.22)
        pts = [axes.c2p(0, 0), axes.c2p(2, 1), axes.c2p(4, 2), axes.c2p(6, 3),
               axes.c2p(8, 2), axes.c2p(10, 0)]
        growing = VMobject().set_points_as_corners(pts[:4]).set_stroke(GREEN, 7)
        shrinking = VMobject().set_points_as_corners(pts[3:]).set_stroke(RED, 7)
        lock_dot = Dot(pts[3], radius=0.14, color=YELLOW)
        lock_label = Text("LOCK POINT", font_size=21, weight=BOLD, color=YELLOW)
        lock_label.next_to(lock_dot, UP, buff=0.35)
        g_label = Text("GROWING\nAcquire only", font_size=22, weight=BOLD, color=GREEN)
        g_label.move_to(axes.c2p(2.0, 3.15))
        s_label = Text("SHRINKING\nRelease only", font_size=22, weight=BOLD, color=RED)
        s_label.move_to(axes.c2p(8.0, 3.15))
        self.play(Create(axes), FadeIn(xlab), FadeIn(ylab), run_time=0.7)
        self.play(Create(growing), FadeIn(g_label), run_time=1.2)
        self.play(FadeIn(lock_dot, scale=1.5), FadeIn(lock_label), run_time=0.6)
        self.play(Create(shrinking), FadeIn(s_label), run_time=1.2)

        forbidden = self.panel(8.8, 0.78)
        forbidden.set_stroke(RED, 2)
        forbidden.move_to(DOWN * 2.65)
        cross = Text("✕", font_size=32, weight=BOLD, color=RED)
        rule = Text("After the first UNLOCK, a new LOCK request is NOT allowed.",
                    font_size=23, weight=BOLD, color=WHITE_)
        cross.move_to(forbidden.get_left() + RIGHT * 0.42)
        rule.move_to(forbidden.get_center() + RIGHT * 0.22)
        self.play(FadeIn(forbidden), FadeIn(cross), FadeIn(rule), run_time=0.6)
        self.wait(1.1)
        self.fade_scene()

    def strict_2pl(self):
        self.top_title("Strict 2PL: a commonly used variation")
        # Compare basic 2PL unlock point with strict 2PL commit boundary.
        basic = self.panel(5.0, 2.15)
        basic.move_to(LEFT * 2.8 + UP * 0.55)
        basic.set_stroke(PURPLE, 2)
        btitle = Text("BASIC 2PL", font_size=27, weight=BOLD, color=PURPLE)
        btitle.move_to(basic.get_top() + DOWN * 0.38)
        bline = Line(basic.get_left() + RIGHT * 0.45 + DOWN * 0.35,
                     basic.get_right() + LEFT * 0.45 + DOWN * 0.35,
                     color=PURPLE, stroke_width=5)
        bmark = Dot(basic.get_center() + DOWN * 0.35, color=YELLOW, radius=0.11)
        btxt = Text("Exclusive locks may be\nreleased before COMMIT",
                    font_size=20, color=WHITE_, line_spacing=0.9)
        btxt.move_to(basic.get_center() + DOWN * 0.70)

        strict = self.panel(5.0, 2.15)
        strict.move_to(RIGHT * 2.8 + UP * 0.55)
        strict.set_stroke(GREEN, 2)
        stitle = Text("STRICT 2PL", font_size=27, weight=BOLD, color=GREEN)
        stitle.move_to(strict.get_top() + DOWN * 0.38)
        sline = Line(strict.get_left() + RIGHT * 0.45 + DOWN * 0.35,
                     strict.get_right() + LEFT * 0.45 + DOWN * 0.35,
                     color=GREEN, stroke_width=5)
        commit = Line(strict.get_right() + LEFT * 0.45 + UP * 0.05,
                      strict.get_right() + LEFT * 0.45 + DOWN * 0.72,
                      color=YELLOW, stroke_width=4)
        ctxt = Text("Hold every X-lock\nuntil COMMIT / ABORT",
                    font_size=20, color=WHITE_, line_spacing=0.9)
        ctxt.move_to(strict.get_center() + DOWN * 0.70)
        self.play(FadeIn(basic), FadeIn(strict), run_time=0.65)
        self.play(FadeIn(btitle), Create(bline), FadeIn(bmark), FadeIn(btxt),
                  FadeIn(stitle), Create(sline), Create(commit), FadeIn(ctxt), run_time=1.1)

        note = self.panel(9.8, 0.88)
        note.move_to(DOWN * 2.35)
        nt = Text("Strict 2PL delays releasing write locks until the transaction finishes.",
                  font_size=22, weight=BOLD, color=YELLOW)
        nt.move_to(note)
        self.play(FadeIn(note), FadeIn(nt), run_time=0.6)
        self.wait(1.3)
        self.fade_scene()

    def summary_visual(self):
        self.top_title("Remember the 2PL rule")
        cards = VGroup(
            self.panel(3.3, 1.45).set_stroke(GREEN, 2),
            self.panel(3.3, 1.45).set_stroke(YELLOW, 2),
            self.panel(3.3, 1.45).set_stroke(RED, 2),
        ).arrange(RIGHT, buff=0.38).move_to(UP * 0.35)
        texts = VGroup(
            VGroup(Text("1", font_size=30, weight=BOLD, color=GREEN),
                   Text("GROW", font_size=25, weight=BOLD, color=GREEN),
                   Text("Acquire locks", font_size=19, color=WHITE_)).arrange(DOWN, buff=0.1),
            VGroup(Text("2", font_size=30, weight=BOLD, color=YELLOW),
                   Text("LOCK POINT", font_size=24, weight=BOLD, color=YELLOW),
                   Text("Last lock acquired", font_size=19, color=WHITE_)).arrange(DOWN, buff=0.1),
            VGroup(Text("3", font_size=30, weight=BOLD, color=RED),
                   Text("SHRINK", font_size=25, weight=BOLD, color=RED),
                   Text("Release locks", font_size=19, color=WHITE_)).arrange(DOWN, buff=0.1),
        )
        for text, card in zip(texts, cards):
            text.move_to(card)
        ban = self.panel(8.7, 0.9)
        ban.set_stroke(RED, 2)
        ban.move_to(DOWN * 1.65)
        ban_text = Text("NO NEW LOCKS AFTER THE FIRST UNLOCK", font_size=25,
                        weight=BOLD, color=RED)
        ban_text.move_to(ban)
        self.play(LaggedStart(*[FadeIn(c, shift=UP * 0.2) for c in cards], lag_ratio=0.18), run_time=1.0)
        self.play(LaggedStart(*[FadeIn(t, scale=0.96) for t in texts], lag_ratio=0.18), run_time=0.8)
        self.play(FadeIn(ban), FadeIn(ban_text), run_time=0.6)
        self.play(Indicate(ban_text, color=RED), run_time=0.7)
        self.wait(2)
