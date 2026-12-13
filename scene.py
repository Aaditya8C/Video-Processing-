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
