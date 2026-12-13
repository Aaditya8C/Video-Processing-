from manim import *

# Two-Phase Commit: one continuous supermarket transaction simulation.
# Manim Community Edition 0.22.1 | 1920x1080 | 30 FPS
config.pixel_width = 1920
config.pixel_height = 1080
config.frame_rate = 30

BG = "#090A0D"
PANEL = "#15171C"
PANEL_EDGE = "#343943"
ORANGE = "#FF8A24"
WHITE = "#F5F5F2"
MUTED = "#AEB4BE"
GREEN = "#55D6A0"
RED = "#FF6262"
BLUE = "#7EB8FF"
FONT = "DejaVu Sans"


class TwoPhaseCommit(Scene):
    def construct(self):
        self.camera.background_color = BG
        self.build_stage()
        self.successful_transaction()
        self.failure_transaction()
        self.finish()

    # ---------- layout primitives ----------
    def fit_text(self, text, max_width, max_height, size=24, color=WHITE, bold=False):
        mob = Text(text, font=FONT, font_size=size, color=color,
                   weight=BOLD if bold else NORMAL, line_spacing=0.9)
        mob.scale(min(1, max_width / max(mob.width, 0.01),
                      max_height / max(mob.height, 0.01)))
        return mob

    def card(self, title, subtitle, width, height, accent=ORANGE):
        box = RoundedRectangle(corner_radius=0.16, width=width, height=height,
                               stroke_color=accent, stroke_width=2,
                               fill_color=PANEL, fill_opacity=1)
        heading = self.fit_text(title, width - 0.32, 0.36, 21, accent, True)
        detail = self.fit_text(subtitle, width - 0.34, height - 0.78, 18, WHITE)
        heading.move_to(box.get_top() + DOWN * 0.31)
        detail.move_to(box.get_center() + DOWN * 0.17)
        return VGroup(box, heading, detail)

    def pill(self, text, color=ORANGE, width=1.55):
        box = RoundedRectangle(corner_radius=0.12, width=width, height=0.43,
                               stroke_color=color, stroke_width=1.5,
                               fill_color="#20242B", fill_opacity=1)
        label = self.fit_text(text, width - 0.14, 0.27, 16, WHITE, True)
        label.move_to(box.get_center())
        return VGroup(box, label)

    def status(self, card, text, color):
        new = self.pill(text, color, 1.55)
        new.next_to(card, DOWN, buff=0.16)
        return new

    def send(self, start, end, label, color=ORANGE, run_time=1.0):
        """Animate a labelled message travelling along a line."""
        line = DashedLine(start, end, color=color, stroke_width=2.2,
                          dash_length=0.12, dashed_ratio=0.65)
        packet = Dot(start, radius=0.085, color=color)
        tag = self.fit_text(label, 1.7, 0.28, 15, color, True)
        tag.move_to((start + end) / 2 + UP * 0.22)
        self.play(Create(line), FadeIn(tag), run_time=0.25)
        self.play(MoveAlongPath(packet, Line(start, end)), run_time=run_time,
                  rate_func=linear)
        self.play(FadeOut(packet), FadeOut(tag), FadeOut(line), run_time=0.2)

    def set_status(self, old, card, text, color):
        new = self.status(card, text, color)
        self.play(Transform(old, new), run_time=0.35)
        return old

    # ---------- one persistent visual canvas ----------
    def build_stage(self):
        self.order = self.card("CUSTOMER ORDER", "1 hand sanitiser\n2 packets of rice", 2.55, 1.35, ORANGE)
        self.coord = self.card("TRANSACTION COORDINATOR", "Order T-204\nCollects votes • decides", 3.65, 1.35, ORANGE)
        self.a = self.card("WAREHOUSE A", "Sanitiser\nStock: 12", 2.55, 1.35, BLUE)
        self.b = self.card("WAREHOUSE B", "Rice packets\nStock: 28", 2.55, 1.35, BLUE)
        self.pay = self.card("PAYMENT SERVICE", "Card payment\n₹640", 2.55, 1.35, BLUE)

        self.order.move_to(LEFT * 4.65 + UP * 2.65)
        self.coord.move_to(RIGHT * 0.65 + UP * 2.65)
        participants = VGroup(self.a, self.b, self.pay).arrange(RIGHT, buff=0.78)
        participants.move_to(DOWN * 1.05)
        self.cards = [self.a, self.b, self.pay]

        self.title = self.fit_text("ONE ORDER. THREE SYSTEMS. ONE DECISION.", 11.8, 0.48, 29, WHITE, True)
        self.title.to_edge(UP, buff=0.28)
        self.phase = self.fit_text("ORDER RECEIVED", 4.5, 0.38, 22, ORANGE, True)
        self.phase.move_to(UP * 1.48)
        self.rule = self.fit_text("All participants must commit — or all must abort.",
                                  9.5, 0.35, 18, MUTED)
        self.rule.to_edge(DOWN, buff=0.32)

        self.add(self.title, self.order, self.coord, self.a, self.b, self.pay,
                 self.phase, self.rule)
        self.play(FadeIn(self.order, shift=UP * 0.12), run_time=0.5)
        self.send(self.order.get_right(), self.coord.get_left(), "NEW ORDER", ORANGE, 0.8)
        self.play(Indicate(self.coord, color=ORANGE), run_time=0.6)
        self.wait(0.7)

    def successful_transaction(self):
        self.phase.become(self.fit_text("PHASE 1  /  PREPARE", 4.5, 0.38, 22, ORANGE, True).move_to(self.phase))
        self.wait(0.35)
        self.ready = []
        for card, label in zip(self.cards, ["SANITISER RESERVED", "RICE RESERVED", "PAYMENT AUTHORISED"]):
            self.send(self.coord.get_bottom(), card.get_top(), "PREPARE", ORANGE, 0.8)
            self.play(Indicate(card, color=ORANGE), run_time=0.45)
            self.ready.append(self.status(card, "READY", GREEN))
            self.play(FadeIn(self.ready[-1], shift=UP * 0.08), run_time=0.35)
        for card in self.cards:
            self.send(card.get_top(), self.coord.get_bottom(), "VOTE: YES", GREEN, 0.7)
        all_ready = self.fit_text("3 / 3 READY", 2.8, 0.4, 24, GREEN, True)
        all_ready.next_to(self.coord, DOWN, buff=0.16)
        self.play(FadeIn(all_ready), run_time=0.4)
        self.wait(1.0)

        note = self.fit_text("READY ≠ COMMITTED  •  Each system waits for the final decision.",
                             9.6, 0.34, 18, ORANGE, True)
        note.move_to(DOWN * 2.55)
        self.play(FadeIn(note), run_time=0.45)
        self.wait(1.4)
        self.play(FadeOut(note), FadeOut(all_ready), run_time=0.35)

        self.phase.become(self.fit_text("PHASE 2  /  COMMIT", 4.5, 0.38, 22, GREEN, True).move_to(self.phase))
        for card in self.cards:
            self.send(self.coord.get_bottom(), card.get_top(), "COMMIT", GREEN, 0.8)
            self.play(Indicate(card, color=GREEN), run_time=0.4)
        # Update local state only after COMMIT arrives.
        for card, detail in zip(self.cards, ["Sanitiser deducted\nStock: 11", "Rice deducted\nStock: 26", "₹640 captured\nPayment complete"]):
            replacement = self.card(card[1].text, detail, 2.55, 1.35, GREEN)
            replacement.move_to(card.get_center())
            self.play(Transform(card, replacement), run_time=0.45)
        for st in self.ready:
            self.play(FadeOut(st), run_time=0.15)
        self.success = self.pill("ORDER CONFIRMED", GREEN, 2.65)
        self.success.move_to(DOWN * 2.45)
        self.play(FadeIn(self.success, scale=0.9), run_time=0.55)
        self.wait(1.8)

    def failure_transaction(self):
        # Replay the same transaction on the same canvas; no slide transition.
        self.play(FadeOut(self.success), run_time=0.25)
        # Restore the pre-transaction values for the alternate run.
        for card, title, detail in zip(self.cards,
                ["WAREHOUSE A", "WAREHOUSE B", "PAYMENT SERVICE"],
                ["Sanitiser\nStock: 12", "Rice packets\nStock: 28", "Card payment\n₹640"]):
            original = self.card(title, detail, 2.55, 1.35, BLUE)
            original.move_to(card.get_center())
            self.play(Transform(card, original), run_time=0.35)
        self.phase.become(self.fit_text("REPLAY  /  ONE PARTICIPANT CANNOT PREPARE", 8.0, 0.38,
                                        21, RED, True).move_to(self.phase))
        # The first participant can prepare; the second cannot; payment has not committed.
        for card, vote, color in [(self.a, "READY", GREEN), (self.b, "NO", RED)]:
            self.send(self.coord.get_bottom(), card.get_top(), "PREPARE", ORANGE, 0.7)
            vote_pill = self.status(card, vote, color)
            self.play(FadeIn(vote_pill), run_time=0.3)
            if card is self.a:
                self.a_vote = vote_pill
            else:
                self.b_vote = vote_pill
            self.send(card.get_top(), self.coord.get_bottom(), "VOTE: " + ("YES" if vote == "READY" else "NO"), color, 0.7)
        self.send(self.coord.get_bottom(), self.pay.get_top(), "PREPARE", ORANGE, 0.7)
        pay_wait = self.status(self.pay, "WAITING", MUTED)
        self.play(FadeIn(pay_wait), run_time=0.3)
        self.phase.become(self.fit_text("PHASE 2  /  ABORT", 4.5, 0.38, 22, RED, True).move_to(self.phase))
        for card in self.cards:
            self.send(self.coord.get_bottom(), card.get_top(), "ABORT", RED, 0.75)
        for card, detail in zip(self.cards,
                ["Reservation released\nStock: 12", "No stock change\nStock: 28", "Payment not captured\n₹0 charged"]):
            replacement = self.card(card[1].text, detail, 2.55, 1.35, RED)
            replacement.move_to(card.get_center())
            self.play(Transform(card, replacement), run_time=0.4)
        for st in [self.a_vote, self.b_vote, pay_wait]:
            self.play(FadeOut(st), run_time=0.15)
        self.cancelled = self.pill("ORDER CANCELLED", RED, 2.65)
        self.cancelled.move_to(DOWN * 2.45)
        self.play(FadeIn(self.cancelled, scale=0.9), run_time=0.5)
        self.wait(1.8)

    def finish(self):
        takeaway = self.fit_text("2PC coordinates a single all-or-nothing outcome.",
                                 10.5, 0.48, 27, ORANGE, True)
        takeaway.move_to(DOWN * 2.45)
        self.play(FadeOut(self.cancelled), FadeIn(takeaway), run_time=0.7)
        self.wait(2.0)
