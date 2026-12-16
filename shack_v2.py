"""
SHack v2.0 — Offline Aim & Edit Trainer
Safe standalone practice app. It does NOT connect to Fortnite, read game memory,
inspect other players, automate mouse/keyboard input, or bypass anti-cheat.
Requires Python 3.10+ and Tkinter (included with most Windows Python installs).
"""

import math
import random
import tkinter as tk
from tkinter import ttk


BG = "#0a0a14"
PANEL = "#141428"
PANEL_ALT = "#1a1a30"
GREEN = "#00ff9d"
MUTED = "#777799"
RED = "#ff4d6d"


class ShackTrainer:
    def __init__(self, root):
        self.root = root
        self.root.title("⚡ SHack v2.0 — Training Edition")
        self.root.geometry("920x620")
        self.root.minsize(820, 560)
        self.root.configure(bg=BG)

        self.running = False
        self.show_fov = True
        self.show_markers = True
        self.headshot_mode = False
        self.fov = tk.IntVar(value=120)
        self.smooth = tk.IntVar(value=5)
        self.score = 0
        self.hits = 0
        self.shots = 0
        self.target_x = 560
        self.target_y = 280
        self.target_dx = 2.4
        self.target_dy = 1.7
        self.cross_x = 430
        self.cross_y = 280
        self.edit_step = 0
        self.edit_steps = ["BUILD", "EDIT", "SELECT", "CONFIRM"]

        self._build_ui()
        self._draw()
        self.root.bind("<F1>", lambda _e: self.toggle_training())
        self.root.bind("<F2>", lambda _e: self.reset())
        self.root.bind("<F3>", lambda _e: self.toggle_fov())
        self.root.bind("<F4>", lambda _e: self.toggle_markers())
        self.root.bind("<space>", lambda _e: self.next_edit_step())
        self.canvas.bind("<Button-1>", self.shoot)
        self.canvas.bind("<Motion>", self.move_crosshair)
        self.root.after(16, self.tick)

    def _build_ui(self):
        header = tk.Frame(self.root, bg=PANEL, height=48)
        header.pack(fill="x")
        tk.Label(header, text="⚡ SHACK v2.0", bg=PANEL, fg=GREEN,
                 font=("Consolas", 17, "bold")).pack(side="left", padx=18, pady=10)
        tk.Label(header, text="OFFLINE TRAINING EDITION", bg=PANEL, fg=MUTED,
                 font=("Consolas", 9, "bold")).pack(side="right", padx=18)

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=14, pady=14)

        side = tk.Frame(body, bg=BG, width=245)
        side.pack(side="left", fill="y", padx=(0, 14))
        side.pack_propagate(False)

        self._section(side, "TRAINING CONTROLS")
        self.start_btn = self._button(side, "▶  START TRAINING", self.toggle_training)
        self._button(side, "↻  RESET SESSION", self.reset)
        self._section(side, "VISUAL GUIDES")
        self._button(side, "FOV CIRCLE  [F3]", self.toggle_fov)
        self._button(side, "TARGET MARKERS  [F4]", self.toggle_markers)
        self._button(side, "PRECISION MODE", self.toggle_precision)

        self._section(side, "SETTINGS")
        tk.Label(side, text="FOV SIZE", bg=BG, fg=GREEN,
                 font=("Consolas", 9, "bold")).pack(anchor="w", pady=(5, 0))
        ttk.Scale(side, from_=40, to=300, variable=self.fov,
                  orient="horizontal").pack(fill="x", pady=(2, 8))
        tk.Label(side, text="AIM GUIDE SMOOTHNESS", bg=BG, fg=GREEN,
                 font=("Consolas", 9, "bold")).pack(anchor="w")
        ttk.Scale(side, from_=1, to=20, variable=self.smooth,
                  orient="horizontal").pack(fill="x", pady=(2, 8))

        self._section(side, "EDIT COMBO PRACTICE")
        self.edit_label = tk.Label(side, text="BUILD  →  EDIT  →  SELECT  →  CONFIRM",
                                   bg=BG, fg="#c7c7e8", wraplength=225,
                                   justify="left", font=("Consolas", 9))
        self.edit_label.pack(anchor="w", pady=5)
        self._button(side, "NEXT STEP  [SPACE]", self.next_edit_step)

        tk.Label(side, text="F1 Start/Pause   F2 Reset\nF3 FOV   F4 Markers",
                 bg=BG, fg=MUTED, font=("Consolas", 8),
                 justify="left").pack(side="bottom", anchor="w", pady=8)

        main = tk.Frame(body, bg=PANEL, highlightthickness=1,
                        highlightbackground="#292945")
        main.pack(side="right", fill="both", expand=True)
        top = tk.Frame(main, bg=PANEL)
        top.pack(fill="x", padx=14, pady=10)
        tk.Label(top, text="AIM TRAINING RANGE", bg=PANEL, fg=GREEN,
                 font=("Consolas", 12, "bold")).pack(side="left")
        self.status = tk.Label(top, text="● READY", bg=PANEL, fg=RED,
                               font=("Consolas", 9, "bold"))
        self.status.pack(side="right")

        self.canvas = tk.Canvas(main, bg="#080812", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        stats = tk.Frame(main, bg=PANEL)
        stats.pack(fill="x", padx=12, pady=(0, 12))
        self.score_label = tk.Label(stats, text="SCORE  0", bg=PANEL, fg=GREEN,
                                    font=("Consolas", 10, "bold"))
        self.score_label.pack(side="left", padx=8)
        self.hit_label = tk.Label(stats, text="HITS  0", bg=PANEL, fg="#c7c7e8",
                                  font=("Consolas", 10, "bold"))
        self.hit_label.pack(side="left", padx=8)
        self.accuracy_label = tk.Label(stats, text="ACCURACY  0%",
                                       bg=PANEL, fg="#c7c7e8",
                                       font=("Consolas", 10, "bold"))
        self.accuracy_label.pack(side="right", padx=8)

    def _section(self, parent, text):
        tk.Label(parent, text=f"— {text} —", bg=BG, fg="#7777bb",
                 font=("Consolas", 9, "bold")).pack(anchor="w", pady=(13, 5))

    def _button(self, parent, text, command):
        btn = tk.Button(parent, text=text, command=command, bg=PANEL,
                        fg=GREEN, activebackground=GREEN,
                        activeforeground=BG, bd=0, relief="flat",
                        font=("Consolas", 9, "bold"), anchor="w",
                        padx=10, pady=9, cursor="hand2")
        btn.pack(fill="x", pady=3)
        return btn

    def toggle_training(self):
        self.running = not self.running
        self.start_btn.config(text="Ⅱ  PAUSE TRAINING" if self.running
                              else "▶  START TRAINING")
        self.status.config(text="● TRAINING" if self.running else "● PAUSED",
                           fg=GREEN if self.running else RED)

    def reset(self):
        self.score = self.hits = self.shots = 0
        self.cross_x, self.cross_y = 430, 280
        self._update_stats()
        self._draw()

    def toggle_fov(self):
        self.show_fov = not self.show_fov
        self._draw()

    def toggle_markers(self):
        self.show_markers = not self.show_markers
        self._draw()

    def toggle_precision(self):
        self.headshot_mode = not self.headshot_mode
        self._draw()

    def next_edit_step(self):
        self.edit_step = (self.edit_step + 1) % len(self.edit_steps)
        step = self.edit_steps[self.edit_step]
        self.edit_label.config(text=f"CURRENT STEP: {step}\nPress SPACE or tap NEXT STEP to practise the sequence.")

    def move_crosshair(self, event):
        self.cross_x, self.cross_y = event.x, event.y
        self._draw()

    def shoot(self, event):
        self.shots += 1
        radius = 13 if self.headshot_mode else 25
        if math.hypot(event.x - self.target_x, event.y - self.target_y) <= radius:
            self.hits += 1
            self.score += 2 if self.headshot_mode else 1
            self.target_x = random.randint(70, max(80, self.canvas.winfo_width() - 70))
            self.target_y = random.randint(70, max(80, self.canvas.winfo_height() - 70))
        self._update_stats()
        self._draw()

    def _update_stats(self):
        accuracy = round((self.hits / self.shots) * 100) if self.shots else 0
        self.score_label.config(text=f"SCORE  {self.score}")
        self.hit_label.config(text=f"HITS  {self.hits}")
        self.accuracy_label.config(text=f"ACCURACY  {accuracy}%")

    def tick(self):
        if self.running:
            w, h = max(200, self.canvas.winfo_width()), max(200, self.canvas.winfo_height())
            self.target_x += self.target_dx
            self.target_y += self.target_dy
            if self.target_x < 35 or self.target_x > w - 35:
                self.target_dx *= -1
            if self.target_y < 35 or self.target_y > h - 35:
                self.target_dy *= -1
            self._draw()
        self.root.after(16, self.tick)

    def _draw(self):
        self.canvas.delete("all")
        w, h = max(1, self.canvas.winfo_width()), max(1, self.canvas.winfo_height())
        for x in range(0, w, 40):
            self.canvas.create_line(x, 0, x, h, fill="#111126")
        for y in range(0, h, 40):
            self.canvas.create_line(0, y, w, y, fill="#111126")

        if self.show_fov:
            radius = self.fov.get()
            self.canvas.create_oval(self.cross_x-radius, self.cross_y-radius,
                                    self.cross_x+radius, self.cross_y+radius,
                                    outline="#245c4b", dash=(4, 4), width=1)

        if self.show_markers:
            self.canvas.create_rectangle(self.target_x-25, self.target_y-25,
                                         self.target_x+25, self.target_y+25,
                                         outline=GREEN, width=2)
            self.canvas.create_oval(self.target_x-9, self.target_y-9,
                                    self.target_x+9, self.target_y+9,
                                    outline=RED, width=2)
            self.canvas.create_text(self.target_x, self.target_y+38,
                                    text="PRACTICE TARGET", fill=GREEN,
                                    font=("Consolas", 8, "bold"))

        # Local visual crosshair only; it never moves the system mouse.
        self.canvas.create_line(self.cross_x-12, self.cross_y,
                                self.cross_x+12, self.cross_y,
                                fill="#ffffff", width=1)
        self.canvas.create_line(self.cross_x, self.cross_y-12,
                                self.cross_x, self.cross_y+12,
                                fill="#ffffff", width=1)
        mode = "PRECISION MODE" if self.headshot_mode else "STANDARD MODE"
        self.canvas.create_text(12, 12, anchor="nw", text=mode,
                                fill="#777799", font=("Consolas", 8))


if __name__ == "__main__":
    root = tk.Tk()
    app = ShackTrainer(root)
    root.mainloop()
