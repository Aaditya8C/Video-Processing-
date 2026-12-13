from manim import *
import textwrap

# Two-Phase Commit Protocol — educational Manim lesson
# Tested for Python syntax; render with Manim Community 0.22.x.

config.pixel_width = 1920
config.pixel_height = 1080
config.frame_rate = 30

BG = "#090A0D"
PANEL = "#15171C"
PANEL2 = "#1D2027"
ORANGE = "#FF8A24"
ORANGE2 = "#FFB15C"
WHITE = "#F5F5F2"
MUTED = "#B7BBC4"
GREEN = "#55D6A0"
RED = "#FF6262"
BLUE = "#7EB8FF"
FONT = "DejaVu Sans"


def wrapped_lines(text, width_chars):
    return "\n".join(textwrap.wrap(text, width=width_chars, break_long_words=False))


class TwoPhaseCommit(Scene):
    def construct(self):
        self.camera.background_color = BG
        self.opening()
        self.grocery_story()
        self.problem_and_goal()
        self.system_model()
        self.phase_one()
        self.phase_two_commit()
        self.phase_two_abort()
        self.failure_and_recovery()
        self.takeaways()

    # ---------- reusable, box-first layout helpers ----------
    def heading(self, kicker, title, subtitle=None):
        k = Text(kicker.upper(), font=FONT, weight=BOLD, font_size=19, color=ORANGE)
        t = Text(title, font=FONT, weight=BOLD, font_size=38, color=WHITE)
        group = VGroup(k, t).arrange(DOWN, aligned_edge=LEFT, buff=0.12)
        if subtitle:
            s = Text(subtitle, font=FONT, font_size=19, color=MUTED)
            group.add(s)
            s.next_to(t, DOWN, aligned_edge=LEFT, buff=0.13)
        group.to_edge(UP, buff=0.42).to_edge(LEFT, buff=0.62)
        return group

    def panel(self, title, body, width=4.2, height=2.0, accent=ORANGE,
              body_size=20, title_size=23, body_color=WHITE):
        rect = RoundedRectangle(corner_radius=0.16, width=width, height=height,
                                stroke_color=accent, stroke_width=2,
                                fill_color=PANEL, fill_opacity=1)
        tag = Text(title, font=FONT, weight=BOLD, font_size=title_size, color=accent)
        tag.move_to(rect.get_top() + DOWN * 0.34)
        max_chars = max(16, int(width * 8.2))
        body_text = Text(wrapped_lines(body, max_chars), font=FONT,
                         font_size=body_size, color=body_color,
                         line_spacing=0.9, should_center=True)
        body_text.move_to(rect.get_center() + DOWN * 0.16)
        # Fit body strictly inside panel's content region.
        body_text.scale(min(1, (width - 0.42) / max(body_text.width, 0.01),
                            (height - 0.82) / max(body_text.height, 0.01)))
        return VGroup(rect, tag, body_text)

    def label_box(self, text, color=ORANGE, width=2.2, height=0.56, size=19):
        r = RoundedRectangle(corner_radius=0.12, width=width, height=height,
                             stroke_color=color, stroke_width=1.7,
                             fill_color=PANEL2, fill_opacity=1)
        t = Text(text, font=FONT, weight=BOLD, font_size=size, color=WHITE)
        t.scale(min(1, (width - 0.18) / max(t.width, 0.01),
                    (height - 0.12) / max(t.height, 0.01)))
        t.move_to(r.get_center())
        return VGroup(r, t)

    def arrow(self, start, end, color=ORANGE, buff=0.12):
        return Arrow(start, end, buff=buff, color=color, stroke_width=3,
                     max_tip_length_to_length_ratio=0.13)

    def clear_scene(self):
        if self.mobjects:
            self.play(*[FadeOut(m) for m in list(self.mobjects)], run_time=0.7)

    def footer(self, text="TWO-PHASE COMMIT  •  DISTRIBUTED TRANSACTIONS"):
        f = Text(text, font=FONT, font_size=13, color="#777D87")
        f.to_edge(DOWN, buff=0.18)
        return f

    # ---------- lesson ----------
    def opening(self):
        eyebrow = Text("DISTRIBUTED DATABASES", font=FONT, weight=BOLD,
                       font_size=20, color=ORANGE)
        title = Text("Two-Phase Commit", font=FONT, weight=BOLD,
                     font_size=64, color=WHITE)
        sub = Text("How multiple databases make one shared decision", font=FONT,
                   font_size=25, color=MUTED)
        line = Line(LEFT * 2.5, RIGHT * 2.5, color=ORANGE, stroke_width=5)
        group = VGroup(eyebrow, title, line, sub).arrange(DOWN, buff=0.28)
        self.play(FadeIn(eyebrow, shift=UP * 0.2), run_time=0.8)
        self.play(Write(title), run_time=1.5)
        self.play(GrowFromCenter(line), FadeIn(sub), run_time=1.0)
        self.wait(2.0)
        self.clear_scene()

    def grocery_story(self):
        h = self.heading("01 · The scenario", "One inventory operation, many stores",
                         "The head office wants to rebalance sanitizer stock across branches.")
        # Three store cards and a coordinator card, all within safe margins.
        coord = self.panel("HEAD OFFICE", "Coordinator\nStarts transaction T", 3.5, 2.05,
                           accent=ORANGE, body_size=21)
        s1 = self.panel("STORE A", "Local database\nSub-transaction T1", 3.15, 1.8,
                        accent=BLUE, body_size=19)
        s2 = self.panel("STORE B", "Local database\nSub-transaction T2", 3.15, 1.8,
                        accent=BLUE, body_size=19)
        s3 = self.panel("STORE C", "Local database\nSub-transaction T3", 3.15, 1.8,
                        accent=BLUE, body_size=19)
        coord.move_to(UP * 0.65)
        stores = VGroup(s1, s2, s3).arrange(RIGHT, buff=0.48).move_to(DOWN * 1.65)
        self.play(FadeIn(h), run_time=0.7)
        self.play(FadeIn(coord, shift=DOWN * 0.2), run_time=0.8)
        self.play(LaggedStart(*[FadeIn(s, shift=UP * 0.15) for s in stores], lag_ratio=0.25), run_time=1.2)
        for store in stores:
            self.play(Create(self.arrow(coord.get_bottom(), store.get_top(), ORANGE)), run_time=0.45)
        note = Text("Each store reads its stock and may later update or ship inventory.",
                    font=FONT, font_size=19, color=MUTED)
        note.to_edge(DOWN, buff=0.48)
        self.play(FadeIn(note), run_time=0.6)
        self.wait(3)
        self.clear_scene()

    def problem_and_goal(self):
        h = self.heading("02 · Why coordination matters", "The danger: partial success",
                         "A network failure can leave different stores with different outcomes.")
        left = self.panel("WITHOUT ATOMIC COMMIT", "Store A updates stock.\nStore B never receives the instruction.\nStore C ships inventory.",
                          5.1, 2.65, accent=RED, body_size=21)
        right = self.panel("WHAT WE NEED", "Either every participant commits,\nor every participant aborts.\nNo mixed final result.",
                           5.1, 2.65, accent=GREEN, body_size=22)
        left.move_to(LEFT * 3.0 + DOWN * 0.25)
        right.move_to(RIGHT * 3.0 + DOWN * 0.25)
        self.play(FadeIn(h), run_time=0.6)
        self.play(FadeIn(left), FadeIn(right), run_time=1.0)
        self.play(Indicate(left, color=RED), run_time=0.8)
        self.play(Indicate(right, color=GREEN), run_time=0.8)
        footer = self.footer("ATOMICITY ACROSS MULTIPLE SITES")
        self.add(footer)
        self.wait(3)
        self.clear_scene()

    def system_model(self):
        h = self.heading("03 · The system model", "Who takes part in 2PC?",
                         "One coordinator manages the decision; each site manages its own local transaction.")
        c = self.panel("COORDINATOR", "Coordinates the protocol\nCollects votes\nRecords the final decision", 4.0, 2.4,
                       accent=ORANGE, body_size=19)
        p1 = self.panel("PARTICIPANT S1", "Runs T1\nKeeps a local log", 3.15, 1.8,
                        accent=BLUE, body_size=18)
        p2 = self.panel("PARTICIPANT S2", "Runs T2\nKeeps a local log", 3.15, 1.8,
                        accent=BLUE, body_size=18)
        p3 = self.panel("PARTICIPANT S3", "Runs T3\nKeeps a local log", 3.15, 1.8,
                        accent=BLUE, body_size=18)
        c.move_to(UP * 0.8)
        participants = VGroup(p1, p2, p3).arrange(RIGHT, buff=0.5).move_to(DOWN * 1.55)
        self.play(FadeIn(h), run_time=0.6)
        self.play(FadeIn(c), run_time=0.8)
        self.play(LaggedStart(*[FadeIn(p) for p in participants], lag_ratio=0.2), run_time=1.0)
        for p in participants:
            self.play(Create(self.arrow(c.get_bottom(), p.get_top(), ORANGE)), run_time=0.35)
        log = self.panel("LOCAL LOGS", "Each site records its own actions and decisions.\nThere is no single global log.",
                         7.5, 1.1, accent=ORANGE2, body_size=17, title_size=18)
        log.move_to(DOWN * 3.0)
        self.play(FadeIn(log), run_time=0.8)
        self.wait(3)
        self.clear_scene()

    def phase_one(self):
        h = self.heading("04 · Phase 1", "Prepare: can everyone commit?",
                         "The coordinator asks every participant to prepare, not to commit yet.")
        coord = self.label_box("COORDINATOR", ORANGE, 2.6)
        p1 = self.label_box("SITE S1", BLUE, 1.8)
        p2 = self.label_box("SITE S2", BLUE, 1.8)
        p3 = self.label_box("SITE S3", BLUE, 1.8)
        coord.move_to(UP * 1.0)
        parts = VGroup(p1, p2, p3).arrange(RIGHT, buff=1.05).move_to(DOWN * 1.2)
        self.play(FadeIn(h), FadeIn(coord), run_time=0.7)
        self.play(LaggedStart(*[FadeIn(p) for p in parts], lag_ratio=0.2), run_time=0.8)
        for p in parts:
            a = self.arrow(coord.get_bottom(), p.get_top(), ORANGE)
            self.play(GrowArrow(a), run_time=0.45)
        msg = self.panel("MESSAGE 1", "PREPARE T\n“Can you safely commit your part?”", 4.8, 1.35,
                         accent=ORANGE, body_size=19, title_size=18)
        msg.move_to(LEFT * 3.65 + UP * 0.05)
        self.play(FadeIn(msg), run_time=0.7)
        self.wait(2.2)
        self.clear_scene()

        h = self.heading("04 · Phase 1", "Each participant votes", "The vote depends on the local transaction's state.")
        yes = self.panel("YES · READY T", "Local work is complete.\nWrite <ready T> to the log.\nPromise not to commit or abort alone.",
                         5.2, 2.55, accent=GREEN, body_size=20)
        no = self.panel("NO · ABORT T", "The local work cannot commit.\nWrite <no T> to the log.\nSend an abort vote.",
                        5.2, 2.55, accent=RED, body_size=20)
        yes.move_to(LEFT * 3.0 + DOWN * 0.35)
        no.move_to(RIGHT * 3.0 + DOWN * 0.35)
        self.play(FadeIn(h), FadeIn(yes), FadeIn(no), run_time=1.0)
        self.wait(2.5)
        self.clear_scene()

        h = self.heading("04 · Phase 1", "The READY vote is a promise", "This is the key rule that makes the protocol work.")
        promise = self.panel("AFTER VOTING READY", "The participant has prepared its changes.\nIt must keep enough information to finish later.\nIt waits for the coordinator's final decision.",
                             8.6, 2.65, accent=ORANGE, body_size=23)
        promise.move_to(DOWN * 0.35)
        self.play(FadeIn(h), FadeIn(promise), run_time=1.0)
        self.play(Indicate(promise, color=ORANGE), run_time=0.8)
        self.wait(3)
        self.clear_scene()

    def phase_two_commit(self):
        h = self.heading("05 · Phase 2A", "All votes are READY → COMMIT", "The coordinator can commit only after every participant votes yes.")
        steps = [
            ("1", "Coordinator receives READY from S1, S2 and S3."),
            ("2", "Coordinator writes <commit T> in its log."),
            ("3", "Coordinator sends COMMIT T to every site."),
            ("4", "Each site commits locally and logs <commit T>."),
        ]
        cards = VGroup()
        for n, txt in steps:
            num = self.label_box(n, ORANGE, 0.62, 0.62, 20)
            body = Text(wrapped_lines(txt, 57), font=FONT, font_size=21, color=WHITE,
                        line_spacing=0.9)
            body.scale(min(1, 8.6 / max(body.width, 0.01)))
            row = VGroup(num, body).arrange(RIGHT, buff=0.28, aligned_edge=ORIGIN)
            row_box = RoundedRectangle(corner_radius=0.12, width=10.2, height=0.92,
                                       stroke_color="#343943", stroke_width=1.2,
                                       fill_color=PANEL, fill_opacity=1)
            row.move_to(row_box.get_center())
            cards.add(VGroup(row_box, row))
        cards.arrange(DOWN, buff=0.22).move_to(DOWN * 0.55)
        self.play(FadeIn(h), run_time=0.6)
        for card in cards:
            self.play(FadeIn(card, shift=UP * 0.08), run_time=0.7)
            self.wait(0.8)
        self.play(Indicate(cards[-1], color=GREEN), run_time=0.8)
        self.wait(2.5)
        self.clear_scene()

    def phase_two_abort(self):
        h = self.heading("05 · Phase 2B", "Any NO vote → ABORT", "One participant's NO is enough to reject the whole transaction.")
        no = self.label_box("S2 VOTES NO", RED, 2.5, 0.68, 20)
        decision = self.panel("COORDINATOR DECISION", "Write <abort T> in the coordinator log.\nSend ABORT T to all participants.",
                              5.3, 1.8, accent=RED, body_size=20)
        outcomes = self.panel("ALL SITES ABORT", "Each participant rolls back its local work.\nEach site records <abort T>.",
                              5.3, 1.8, accent=RED, body_size=20)
        no.move_to(UP * 1.45)
        decision.move_to(UP * 0.0)
        outcomes.move_to(DOWN * 1.8)
        self.play(FadeIn(h), FadeIn(no), run_time=0.7)
        self.play(FadeIn(decision), GrowArrow(self.arrow(no.get_bottom(), decision.get_top(), RED)), run_time=0.8)
        self.play(FadeIn(outcomes), GrowArrow(self.arrow(decision.get_bottom(), outcomes.get_top(), RED)), run_time=0.8)
        self.wait(3)
        self.clear_scene()

    def failure_and_recovery(self):
        h = self.heading("06 · Failures and recovery", "What if a message or server fails?",
                         "Logs help a restarted process recover the protocol's decision.")
        a = self.panel("CASE A · NO REPLY", "A participant does not vote before the coordinator's decision.\nThe coordinator cannot safely commit without every READY vote, so it aborts.",
                       5.3, 2.5, accent=RED, body_size=18)
        b = self.panel("CASE B · COORDINATOR CRASHES", "A participant already voted READY.\nIt is in the prepared state and must wait.\nAfter recovery, the coordinator checks its log and retransmits the decision.",
                       5.3, 2.5, accent=ORANGE, body_size=18)
        a.move_to(LEFT * 3.0 + DOWN * 0.2)
        b.move_to(RIGHT * 3.0 + DOWN * 0.2)
        self.play(FadeIn(h), FadeIn(a), FadeIn(b), run_time=1.0)
        self.wait(4)
        self.clear_scene()

        h = self.heading("06 · The important limitation", "Two-Phase Commit can block",
                         "A READY participant cannot guess the final outcome.")
        block = self.panel("WHY IT BLOCKS", "The participant has promised to wait for the coordinator.\nIf the coordinator is unreachable, the participant may be unable to finish.\nThis preserves consistency, but can reduce availability.",
                           9.0, 2.8, accent=ORANGE, body_size=22)
        block.move_to(DOWN * 0.35)
        self.play(FadeIn(h), FadeIn(block), run_time=1.0)
        self.play(Indicate(block, color=ORANGE), run_time=0.8)
        self.wait(3.5)
        self.clear_scene()

    def takeaways(self):
        h = self.heading("07 · Recap", "Remember the two phases", "The protocol separates preparation from the final decision.")
        p1 = self.panel("PHASE 1 · PREPARE", "Coordinator asks every site to prepare.\nEach site votes READY or NO.",
                        5.2, 2.2, accent=ORANGE, body_size=21)
        p2 = self.panel("PHASE 2 · DECIDE", "All READY → COMMIT everywhere.\nAny NO / missing vote → ABORT everywhere.",
                        5.2, 2.2, accent=GREEN, body_size=21)
        p1.move_to(LEFT * 3.0 + UP * 0.05)
        p2.move_to(RIGHT * 3.0 + UP * 0.05)
        key = self.panel("THE CORE IDEA", "One distributed transaction.\nOne shared outcome.\nLocal logs support recovery.",
                         7.0, 1.55, accent=ORANGE2, body_size=20, title_size=19)
        key.move_to(DOWN * 2.0)
        self.play(FadeIn(h), FadeIn(p1), FadeIn(p2), run_time=1.0)
        self.play(FadeIn(key), run_time=0.8)
        self.wait(4)
        end = Text("END OF LESSON", font=FONT, weight=BOLD, font_size=22, color=ORANGE)
        end.to_edge(DOWN, buff=0.25)
        self.play(FadeIn(end), run_time=0.7)
        self.wait(2)
