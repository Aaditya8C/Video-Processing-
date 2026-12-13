from manim import *


BG = "#0f172a"
T1 = "#38bdf8"
T2 = "#fb923c"
GREEN = "#4ade80"
RED = "#f87171"
YELLOW = "#facc15"
GREY = "#94a3b8"
PURPLE = "#c084fc"


class ConcurrencyControl(Scene):
    def construct(self):
        self.camera.background_color = BG
        self.title("Concurrency Control\n& Locking Mechanisms")
        self.problem()
        self.anomalies()
        self.serializability()
        self.locks()
        self.two_phase()
        self.deadlock()
        self.other_methods()
        self.isolation()
        self.summary()

    def title(self, text):
        title = Text(text, font_size=54, weight=BOLD, color=YELLOW)
        subtitle = Text("DBMS | Diploma course", font_size=28, color=GREY)
        subtitle.next_to(title, DOWN, buff=0.5)
        self.play(Write(title), run_time=1.2)
        self.play(FadeIn(subtitle), run_time=0.6)
        self.wait(1)
        self.play(FadeOut(VGroup(title, subtitle)))

    def heading(self, text):
        heading = Text(text, font_size=38, weight=BOLD, color=YELLOW)
        heading.to_edge(UP, buff=0.35)
        self.play(FadeIn(heading), run_time=0.4)
        self.heading_mob = heading

    def caption(self, text):
        caption = Text(text, font_size=25, color=WHITE)
        if caption.width > 12.5:
            caption.scale_to_fit_width(12.5)
        caption.to_edge(DOWN, buff=0.3)
        old = getattr(self, "caption_mob", None)
        if old is None:
            self.play(FadeIn(caption), run_time=0.3)
        else:
            self.play(FadeOut(old), FadeIn(caption), run_time=0.3)
        self.caption_mob = caption

    def clear_scene(self):
        self.play(*[FadeOut(m) for m in list(self.mobjects)], run_time=0.4)
        self.caption_mob = None
        self.heading_mob = None

    def problem(self):
        self.heading("The Problem: Concurrent Transactions")
        balance = RoundedRectangle(width=2.7, height=1.5, color=GREEN, stroke_width=4)
        balance.move_to([4, 0, 0])
        value = Text("100", font_size=48).move_to(balance)
        label = Text("Balance A", font_size=25, color=GREEN).next_to(balance, UP)
        t1 = Text("T1: deposit +50", font_size=26, color=T1).move_to([-3.8, 1.4, 0])
        t2 = Text("T2: withdraw -30", font_size=26, color=T2).move_to([-3.8, -1.3, 0])
        self.caption("Two transactions read the same bank balance at the same time.")
        self.play(FadeIn(VGroup(balance, value, label, t1, t2)))
        self.wait(1)
        for text, pos, narration in [
            ("read(A) = 100", [-3.8, 0.6, 0], "T1 reads 100."),
            ("read(A) = 100", [-3.8, -0.5, 0], "T2 also reads 100 before T1 writes."),
            ("write(A = 150)", [-3.8, 0.0, 0], "T1 writes 150."),
        ]:
            self.caption(narration)
            operation = Text(text, font_size=24, color=T1 if "T1" in narration else T2)
            operation.move_to(pos)
            self.play(FadeIn(operation))
            self.wait(0.7)
        self.caption("T2 writes 70, overwriting T1's update: the Lost Update problem.")
        self.play(Transform(value, Text("70", font_size=48, color=RED).move_to(balance)))
        lost = Text("Expected 120, got 70", font_size=32, color=RED, weight=BOLD)
        lost.move_to([0, -2.0, 0])
        self.play(FadeIn(lost), run_time=0.5)
        self.wait(1.5)
        self.clear_scene()

    def card(self, title, body, color, x):
        box = RoundedRectangle(width=3.8, height=2.8, color=color, stroke_width=3)
        box.set_fill(color, opacity=0.12)
        box.move_to([x, 0.15, 0])
        heading = Text(title, font_size=25, weight=BOLD, color=color)
        body_text = Text(body, font_size=21, color=WHITE, line_spacing=0.9)
        heading.move_to(box.get_top() + DOWN * 0.55)
        body_text.next_to(heading, DOWN, buff=0.35)
        if body_text.width > 3.4:
            body_text.scale_to_fit_width(3.4)
        return VGroup(box, heading, body_text)

    def anomalies(self):
        self.heading("Other Concurrency Problems")
        cards = VGroup(
            self.card("Dirty Read", "Reads uncommitted data\nthat may roll back", RED, -4.3),
            self.card("Non-repeatable Read", "The same row returns\ndifferent values", T2, 0),
            self.card("Phantom Read", "New rows appear when\na query is repeated", PURPLE, 4.3),
        )
        self.caption("Concurrency control prevents inconsistent observations.")
        self.play(FadeIn(cards), run_time=0.8)
        self.wait(2)
        self.clear_scene()

    def serializability(self):
        self.heading("The Goal: Serializability")
        concurrent = Text("Concurrent:  T1  T2  T1  T2", font_size=34, color=T1)
        serial = Text("Serial:          T1  T1  T2  T2", font_size=34, color=GREEN)
        concurrent.move_to([0, 0.8, 0])
        serial.move_to([0, -0.8, 0])
        self.caption("A schedule is correct when its result matches some serial schedule.")
        self.play(FadeIn(concurrent), GrowArrow(Arrow([0, 0.3, 0], [0, -0.3, 0], color=GREEN)))
        self.play(FadeIn(serial))
        self.wait(2)
        self.clear_scene()

    def locks(self):
        self.heading("Locks: Shared (S) and Exclusive (X)")
        shared = self.card("Shared (S)", "Read lock\nMultiple readers allowed", T1, -3)
        exclusive = self.card("Exclusive (X)", "Write lock\nOnly one transaction", RED, 3)
        self.caption("Transactions request a lock before accessing data.")
        self.play(FadeIn(shared), FadeIn(exclusive))
        self.wait(1.5)
        table = VGroup(
            Text("Held / Asked       S       X", font_size=31, color=YELLOW),
            Text("S                         YES     NO", font_size=30, color=GREEN),
            Text("X                         NO      NO", font_size=30, color=RED),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.35).move_to([0, -0.1, 0])
        self.caption("Only read + read is compatible; any write conflict must wait.")
        self.play(FadeOut(shared), FadeOut(exclusive), FadeIn(table))
        self.wait(2)
        self.clear_scene()

    def two_phase(self):
        self.heading("Two-Phase Locking (2PL)")
        axis = Arrow([-5.2, -1.7, 0], [5.2, -1.7, 0], color=GREY)
        grow = Line([-4.4, -1.4, 0], [0, 1.2, 0], color=GREEN, stroke_width=6)
        shrink = Line([0, 1.2, 0], [4.4, -1.4, 0], color=RED, stroke_width=6)
        growing = Text("GROWING\nAcquire locks", font_size=26, color=GREEN).move_to([-2.8, 0.8, 0])
        shrinking = Text("SHRINKING\nRelease only", font_size=26, color=RED).move_to([2.8, 0.8, 0])
        self.caption("Acquire all needed locks first; after releasing one, acquire no more.")
        self.play(Create(axis), Create(grow), Create(shrink), FadeIn(growing), FadeIn(shrinking))
        self.wait(1.5)
        strict = Text("Strict 2PL: hold write locks until COMMIT", font_size=30, color=YELLOW)
        strict.move_to([0, -0.5, 0])
        self.caption("2PL guarantees serializability. Strict 2PL also prevents cascading rollbacks.")
        self.play(FadeIn(strict))
        self.wait(2)
        self.clear_scene()

    def deadlock(self):
        self.heading("The Catch: Deadlock")
        a = Square(side_length=1.2, color=GREEN).move_to([-2, -0.7, 0])
        b = Square(side_length=1.2, color=GREEN).move_to([2, -0.7, 0])
        a_label = Text("A", font_size=30).move_to(a)
        b_label = Text("B", font_size=30).move_to(b)
        t1 = Text("T1", font_size=32, color=T1).move_to([-2, 1.5, 0])
        t2 = Text("T2", font_size=32, color=T2).move_to([2, 1.5, 0])
        self.caption("T1 holds A and waits for B; T2 holds B and waits for A.")
        self.play(FadeIn(VGroup(a, b, a_label, b_label, t1, t2)))
        self.play(GrowArrow(Arrow(a.get_top(), t1.get_bottom(), color=GREEN)),
                  GrowArrow(Arrow(b.get_top(), t2.get_bottom(), color=GREEN)),
                  GrowArrow(Arrow(t1.get_right(), b.get_left(), color=RED)),
                  GrowArrow(Arrow(t2.get_left(), a.get_right(), color=RED)))
        deadlock = Text("DEADLOCK", font_size=48, weight=BOLD, color=RED).move_to([0, -2.1, 0])
        self.play(FadeIn(deadlock))
        self.wait(1.5)
        self.clear_scene()
        self.heading("Handling Deadlocks")
        ways = Text("Detect cycles and abort a victim\nPrevent with wait-die / wound-wait\nUse a timeout for long waits",
                    font_size=30, line_spacing=1.2, color=WHITE)
        ways.move_to([0, 0, 0])
        self.caption("Databases detect, prevent, or time out deadlocks.")
        self.play(FadeIn(ways))
        self.wait(2)
        self.clear_scene()

    def other_methods(self):
        self.heading("Other Concurrency Control Methods")
        cards = VGroup(
            self.card("Timestamps", "Order transactions\nby age", GREEN, -4.3),
            self.card("Optimistic (OCC)", "Validate at commit;\nretry conflicts", T1, 0),
            self.card("MVCC", "Multiple versions;\nreaders avoid blocking", PURPLE, 4.3),
        )
        self.caption("Timestamps, optimistic control, and MVCC are alternatives to locking.")
        self.play(FadeIn(cards))
        self.wait(2)
        self.clear_scene()

    def isolation(self):
        self.heading("SQL Isolation Levels")
        table = VGroup(
            Text("Level                 Dirty   Non-repeat   Phantom", font_size=25, color=YELLOW),
            Text("Read Uncommitted   Yes       Yes          Yes", font_size=24, color=RED),
            Text("Read Committed       No       Yes          Yes", font_size=24, color=WHITE),
            Text("Repeatable Read       No        No          Yes", font_size=24, color=WHITE),
            Text("Serializable                No        No           No", font_size=24, color=GREEN),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.35).move_to([0, 0, 0])
        self.caption("Higher isolation prevents more anomalies, usually with less concurrency.")
        self.play(FadeIn(table))
        self.wait(2)
        self.clear_scene()

    def summary(self):
        self.heading("Summary")
        lines = Text(
            "Problems: lost updates and inconsistent reads\n"
            "Goal: serializable schedules\n"
            "Tools: S / X locks and Two-Phase Locking\n"
            "Risk: deadlocks\n"
            "Alternatives: timestamps, OCC, and MVCC",
            font_size=28, line_spacing=1.25, color=WHITE,
        )
        lines.move_to([0, 0, 0])
        self.caption("Concurrency control keeps concurrent transactions correct.")
        self.play(FadeIn(lines))
        self.wait(3)
