"""
HeroScript IDE — RPG Compiler GUI  v3.1
Epic dark-fantasy: animated particle header, spinning rune badge,
resizable paned layout, debounced highlighting, language-reference tab,
token categories, and full HeroScript 2.0 keyword support.
"""

import tkinter as tk
from tkinter import ttk, scrolledtext
import sys, os, re, math, random
import winsound
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from non_recursive_descent.scanner import (Scanner,
                    TT_NUMBER, TT_STRING, TT_ID,
                    TT_ASSIGN, TT_SEMI, TT_PLUS, TT_MINUS,
                    TT_STAR, TT_SLASH, TT_GT, TT_GTE,
                    TT_LT, TT_LTE, TT_EQ, TT_NEQ,
                    TT_LPAREN, TT_RPAREN, TT_LBRACE, TT_RBRACE,
                    TT_LBRACKET, TT_RBRACKET, TT_COMMA, TT_DOT,
                    TT_SUMMON, TT_CAST, TT_BATTLE, TT_QUEST,
                    TT_OTHERWISE, TT_LOOT, TT_SLAY,
                    TT_BESTOW, TT_FORGE_SPELL, TT_GUILD,
                    TT_RECRUIT, TT_INVENTORY, TT_EOF,
                    TT_TRUE, TT_FALSE)
from non_recursive_descent.parser import (Parser, PRODUCTIONS,
                    compute_first, compute_follow,
                    build_table, EPSILON)
from interpreter import Interpreter

# ── Palette ──────────────────────────────────────────────────────
BG          = "#080814"
BG2         = "#0e0e22"
PANEL       = "#12122e"
PANEL2      = "#1a1a3a"
PANEL3      = "#222248"
GOLD        = "#f5c542"
GOLD_DIM    = "#a88a28"
GOLD_BRIGHT = "#ffe97a"
RED         = "#ff4d6d"
RED_DARK    = "#8b1a2e"
GREEN       = "#39ff8f"
GREEN_DIM   = "#1e8a4e"
CYAN        = "#00e5ff"
CYAN_DIM    = "#0088a8"
PURPLE      = "#b86fff"
PURPLE_DIM  = "#6a2fa8"
MAGENTA     = "#ff38c8"
ORANGE      = "#ff9f43"
TEAL        = "#00f5d4"
BORDER      = "#2e2e6e"
BORDER2     = "#4a4aaa"
TEXT        = "#e8eeff"
SUBTEXT     = "#6a74a8"
SUBTEXT2    = "#9098c8"
MONO        = "Courier New"
SERIF       = "Georgia"
SANS        = "Segoe UI"

# ── Token colours ────────────────────────────────────────────────
TOKEN_COLORS = {
    TT_SUMMON:     GOLD,
    TT_CAST:       GOLD,
    TT_BATTLE:     RED,
    TT_QUEST:      PURPLE,
    TT_OTHERWISE:  PURPLE,
    TT_LOOT:       CYAN,
    TT_SLAY:       RED,
    TT_BESTOW:     TEAL,
    TT_FORGE_SPELL:MAGENTA,
    TT_GUILD:      MAGENTA,
    TT_RECRUIT:    ORANGE,
    TT_INVENTORY:  ORANGE,
    TT_NUMBER:     ORANGE,
    TT_STRING:     GREEN,
    TT_TRUE:       TEAL,
    TT_FALSE:      TEAL,
    TT_ID:         TEXT,
    TT_ASSIGN:     GOLD_DIM,
    TT_PLUS:       SUBTEXT2,
    TT_MINUS:      SUBTEXT2,
    TT_STAR:       SUBTEXT2,
    TT_SLASH:      SUBTEXT2,
    TT_GT:         CYAN_DIM,
    TT_GTE:        CYAN_DIM,
    TT_LT:         CYAN_DIM,
    TT_LTE:        CYAN_DIM,
    TT_EQ:         CYAN_DIM,
    TT_NEQ:        CYAN_DIM,
    TT_SEMI:       SUBTEXT,
    TT_COMMA:      SUBTEXT,
    TT_DOT:        SUBTEXT,
    TT_LPAREN:     SUBTEXT2,
    TT_RPAREN:     SUBTEXT2,
    TT_LBRACE:     GOLD_DIM,
    TT_RBRACE:     GOLD_DIM,
    TT_LBRACKET:   ORANGE,
    TT_RBRACKET:   ORANGE,
    TT_EOF:        SUBTEXT,
}

# ── Token categories (for Tokens tab column) ─────────────────────
TOKEN_CATEGORIES = {
    TT_SUMMON:"Keyword",     TT_CAST:"Keyword",
    TT_BATTLE:"Keyword",     TT_QUEST:"Keyword",
    TT_OTHERWISE:"Keyword",  TT_LOOT:"Keyword",
    TT_SLAY:"Keyword",       TT_BESTOW:"Keyword",
    TT_FORGE_SPELL:"Keyword",TT_GUILD:"Keyword",
    TT_RECRUIT:"Keyword",    TT_INVENTORY:"Keyword",
    TT_ID:"Identifier",
    TT_NUMBER:"Literal",     TT_STRING:"Literal",
    TT_TRUE:"Literal",       TT_FALSE:"Literal",
    TT_ASSIGN:"Operator",    TT_PLUS:"Operator",
    TT_MINUS:"Operator",     TT_STAR:"Operator",
    TT_SLASH:"Operator",     TT_GT:"Operator",
    TT_GTE:"Operator",       TT_LT:"Operator",
    TT_LTE:"Operator",       TT_EQ:"Operator",
    TT_NEQ:"Operator",
    TT_SEMI:"Punctuation",   TT_COMMA:"Punctuation",
    TT_DOT:"Punctuation",    TT_LPAREN:"Punctuation",
    TT_RPAREN:"Punctuation", TT_LBRACE:"Punctuation",
    TT_RBRACE:"Punctuation", TT_LBRACKET:"Punctuation",
    TT_RBRACKET:"Punctuation",
    TT_EOF:"EOF",
}

# ── Keyword colours for syntax highlighting ──────────────────────
# (longest keys first so FORGE_SPELL matches before FORGE etc.)
KEYWORD_COLORS = {
    "FORGE_SPELL": MAGENTA, "forge_spell": MAGENTA,
    "OTHERWISE":   PURPLE,  "otherwise":   PURPLE,
    "INVENTORY":   ORANGE,  "inventory":   ORANGE,
    "RECRUIT":     ORANGE,  "recruit":     ORANGE,
    "SUMMON":      GOLD,    "summon":      GOLD,
    "BATTLE":      RED,     "battle":      RED,
    "BESTOW":      TEAL,    "bestow":      TEAL,
    "GUILD":       MAGENTA, "guild":       MAGENTA,
    "FALSE":       TEAL,    "false":       TEAL,
    "QUEST":       PURPLE,  "quest":       PURPLE,
    "CAST":        GOLD,    "cast":        GOLD,
    "LOOT":        CYAN,    "loot":        CYAN,
    "SLAY":        RED,     "slay":        RED,
    "TRUE":        TEAL,    "true":        TEAL,
}

SAMPLE = """\
# ⚔️  HeroScript 2.0 — The Dragon's Gauntlet
# Hero stats
SUMMON hp := 100;
SUMMON attack := 25;
SUMMON gold := 0;
SUMMON bossHp := 300;

# Inventory array
SUMMON items[] := INVENTORY[10, 20, 30];

# Fight the boss while alive
BATTLE (hp > 0) {
    CAST bossHp := bossHp - attack;
    CAST gold := gold + 10;
    LOOT(gold);
    QUEST (bossHp <= 0) {
        SLAY(bossHp);
    } OTHERWISE {
        LOOT(hp);
    }
    CAST hp := hp - 15;
}

# Victory check
QUEST (hp > 0) {
    BESTOW gold;
} OTHERWISE {
    SLAY(hp);
}

# Spell definition
FORGE_SPELL fireball(target, power) {
    CAST target := target - power;
    LOOT(target);
    BESTOW target;
}

# Guild (class) definition
GUILD Dragon {
    SUMMON health := 500;
    FORGE_SPELL breathFire(damage) {
        CAST health := health - damage;
        LOOT(health);
    }
}
"""

CHEATSHEET = """\
╔══════════════════════════════════════════════╗
║        HeroScript 2.0  Cheat Sheet           ║
╠══════════════════════════════════════════════╣
║  SUMMON x := 10;          → declare var      ║
║  SUMMON x[] := INV[…];    → declare array    ║
║  CAST   x := x + 5;       → re-assign        ║
║  CAST   x[i] := v;        → array write      ║
║  CAST   obj.field := v;   → member write     ║
╠══════════════════════════════════════════════╣
║  BATTLE (cond) {…}        → while loop       ║
║  QUEST  (cond) {…}        → if statement     ║
║  OTHERWISE {…}            → else clause      ║
╠══════════════════════════════════════════════╣
║  LOOT(expr);              → print value      ║
║  SLAY(expr);              → dramatic print   ║
║  BESTOW expr;             → return value     ║
╠══════════════════════════════════════════════╣
║  FORGE_SPELL f(a,b){…}    → function def     ║
║  GUILD Name { members }   → class def        ║
║  RECRUIT obj := Guild();  → instantiate      ║
╠══════════════════════════════════════════════╣
║  Math:  +  -  *  /                           ║
║  Relop: >  >=  <  <=  ==  !=                 ║
║  Bool:  TRUE  FALSE                          ║
║  # this is a comment                         ║
╚══════════════════════════════════════════════╝"""


# ═══════════════════════════════════════════════════════════════
#  PARTICLE SYSTEM
# ═══════════════════════════════════════════════════════════════
class Particle:
    def __init__(self, w, h, color=None):
        self.reset(w, h, color)

    def reset(self, w, h, color=None):
        self.x = random.uniform(0, w)
        self.y = random.uniform(0, h)
        self.vx = random.uniform(-0.4, 0.4)
        self.vy = random.uniform(-0.6, -0.15)
        self.life = random.uniform(0.5, 1.0)
        self.max_life = self.life
        self.size = random.uniform(1.5, 4.5)
        self.color = color or random.choice(
            [GOLD, CYAN, PURPLE, MAGENTA, GREEN, TEAL])

    def update(self, w, h):
        self.x += self.vx
        self.y += self.vy
        self.life -= 0.008
        if self.life <= 0 or self.x < 0 or self.x > w or self.y < 0:
            self.reset(w, h)

    @property
    def alpha_ratio(self):
        return max(0, self.life / self.max_life)


# ═══════════════════════════════════════════════════════════════
#  ANIMATED COMPILE BUTTON
# ═══════════════════════════════════════════════════════════════
class GlowButton(tk.Canvas):
    """Canvas-drawn button with glowing hover animation."""
    def __init__(self, parent, text, command, color=GOLD, **kw):
        super().__init__(parent, bg=BG, highlightthickness=0,
                         cursor="hand2", **kw)
        self._text    = text
        self._cmd     = command
        self._base    = color
        self._glow    = 0
        self._growing = True
        self._hovering = False
        self.bind("<Configure>", self._redraw)
        self.bind("<Enter>",     self._on_enter)
        self.bind("<Leave>",     self._on_leave)
        self.bind("<Button-1>",  self._on_click)

    def _redraw(self, e=None):
        self.delete("all")
        w = self.winfo_width()  or int(self["width"])
        h = self.winfo_height() or int(self["height"])
        pad = 4
        if self._glow > 0:
            for i in range(6, 0, -1):
                spread = i * self._glow // 4
                self.create_rectangle(
                    pad - spread, pad - spread,
                    w - pad + spread, h - pad + spread,
                    outline=self._base, width=1)
        self.create_rectangle(pad, pad, w - pad, h - pad,
                               fill=PANEL3, outline=self._base, width=2)
        self.create_text(w // 2, h // 2,
                          text=self._text, fill=self._base,
                          font=(MONO, 10, "bold"))

    def _on_enter(self, e):
        self._hovering = True
        self._glow = 8
        self._animate_glow()

    def _on_leave(self, e):
        self._hovering = False
        self._glow = 0
        self._redraw()

    def _animate_glow(self):
        if not self._hovering:
            return
        if self._growing:
            self._glow = min(12, self._glow + 1)
            if self._glow >= 12: self._growing = False
        else:
            self._glow = max(6, self._glow - 1)
            if self._glow <= 6:  self._growing = True
        self._redraw()
        self.after(60, self._animate_glow)

    def _on_click(self, e):
        self._glow = 20
        self._redraw()
        self.after(120, self._cmd)
        self.after(200, lambda: self._on_enter(None))


# ═══════════════════════════════════════════════════════════════
#  RESULT ANIMATION CANVAS
# ═══════════════════════════════════════════════════════════════
class ResultCanvas(tk.Canvas):
    """Animates a victory/defeat result screen with rings and slide-in text."""
    def __init__(self, parent, **kw):
        super().__init__(parent, bg=BG, highlightthickness=0, **kw)
        self._last_result = None
        self._frame       = 0
        self._animating   = False
        self.bind("<Configure>", self._on_configure)

    def _on_configure(self, e=None):
        if self._last_result:
            self._draw(*self._last_result)

    def show(self, success, msg):
        self._last_result = (success, msg)
        self._frame       = 0
        self._animating   = True
        self._animate(success, msg)

    def _animate(self, success, msg):
        if not self._animating:
            return
        self._frame += 1
        self._draw(success, msg)
        if self._frame < 60:
            self.after(16, lambda: self._animate(success, msg))
        else:
            self._animating = False

    def _draw(self, success, msg):
        self.delete("all")
        w = self.winfo_width()  or 700
        h = self.winfo_height() or 400
        cx, cy = w // 2, h // 2
        prog = min(1.0, self._frame / 40.0)

        col     = GREEN if success else RED
        col_dim = GREEN_DIM if success else RED_DARK
        icon    = "⚔️  VICTORY  ⚔️" if success else "💀  DEFEAT  💀"
        flavour = ("Your code compiles and the realm is safe! 🏰"
                   if success else
                   "The compiler dragons have blocked your path! 🐉")

        t = self._frame * 0.05
        for i in range(5):
            r = int((60 + i * 40) * prog * (1 + 0.04 * math.sin(t + i)))
            self.create_oval(cx - r, cy - r * 0.65,
                             cx + r, cy + r * 0.65,
                             outline=col_dim, width=1)

        for i in range(8):
            y = cy - 160 + i * 40
            alpha = int(40 * prog * abs(math.sin(t + i * 0.7)))
            self.create_rectangle(cx - 260, y, cx + 260, y + 35,
                                   fill=col_dim if alpha > 20 else BG,
                                   outline="")

        rule_w = int(260 * prog)
        self.create_line(cx - rule_w, cy - 30, cx + rule_w, cy - 30,
                          fill=col, width=2)
        self.create_line(cx - rule_w, cy + 90, cx + rule_w, cy + 90,
                          fill=col_dim, width=1)

        icon_y = int(cy - 90 + 30 * (1 - prog))
        self.create_text(cx, icon_y, text=icon, fill=col,
                          font=(SERIF, 28, "bold italic"), anchor="center")
        self.create_text(cx, cy + 30, text=msg, fill=TEXT,
                          font=(MONO, 11), width=w - 120,
                          justify="center", anchor="center")
        self.create_text(cx, cy + 130, text=flavour, fill=SUBTEXT2,
                          font=(SERIF, 10, "italic"), anchor="center")

        for dx, dy in [(-1, -1), (1, -1), (-1, 1), (1, 1)]:
            self.create_text(
                cx + dx * (w // 2 - 30),
                cy + dy * (h // 2 - 20),
                text="✦", fill=col_dim, font=(SANS, 14))


# ═══════════════════════════════════════════════════════════════
#  MAIN IDE
# ═══════════════════════════════════════════════════════════════
class HeroScriptIDE(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("HeroScript IDE  ⚔️  RPG Compiler v2.0")
        self.configure(bg=BG)
        self.geometry("1240x860")
        self.minsize(960, 660)
        # Particle state
        self._particles    = []
        self._p_running    = True
        # Badge animation state
        self._badge_angle  = 0
        self._badge_text   = "🏰 Awaiting your quest..."
        self._badge_color  = GOLD_DIM
        # Debounced highlight job
        self._hl_job       = None
        self._build_ui()
        self.code_area.insert("1.0", SAMPLE)
        self._schedule_highlight()
        # Animations start only after window is fully mapped
        self.bind("<Map>", self._on_map, add="+")

    # ═══════════════════════════════════════════════════════════
    def _build_ui(self):
        # ── Particle background header ────────────────────────
        self._particle_header = tk.Canvas(
            self, bg=BG2, height=68, highlightthickness=0)
        self._particle_header.pack(fill="x")

        self._particle_header.create_text(
            24, 34, text="⚔️", fill=GOLD,
            font=("Segoe UI Emoji", 22), anchor="w", tags="hdr")
        self._particle_header.create_text(
            72, 22, text="HeroScript", fill=GOLD,
            font=(SERIF, 18, "bold italic"), anchor="w", tags="hdr")
        self._particle_header.create_text(
            72, 48, text="RPG Compiler  •  LL(1) Parser  •  v2.0",
            fill=SUBTEXT, font=(MONO, 8), anchor="w", tags="hdr")

        # Spinning rune badge (replaces static pulsing label) ──
        self._badge_canvas = tk.Canvas(
            self._particle_header,
            bg=BG2, width=230, height=52, highlightthickness=0)
        self._badge_canvas.place(relx=1.0, rely=0.5, anchor="e", x=-12)

        # gold divider
        tk.Frame(self, bg=GOLD, height=2).pack(fill="x")
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")

        # ── Resizable body (PanedWindow) ─────────────────────
        body = tk.PanedWindow(self, orient="horizontal",
                               bg=BG, sashwidth=6,
                               sashrelief="flat", sashpad=0)
        body.pack(fill="both", expand=True)

        left = tk.Frame(body, bg=BG)
        body.add(left, minsize=400, width=520)

        right = tk.Frame(body, bg=BG)
        body.add(right, minsize=560, width=670)

        self._build_editor(left)
        self._build_notebook(right)

        # ── Bottom status bar ─────────────────────────────────
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")
        tk.Frame(self, bg=GOLD,   height=2).pack(fill="x")
        bar = tk.Frame(self, bg=BG2)
        bar.pack(fill="x", side="bottom")
        self.status_var = tk.StringVar(
            value="Ready. Write your HeroScript and cast compile!")
        tk.Label(bar, textvariable=self.status_var,
                 bg=BG2, fg=SUBTEXT2, font=(MONO, 9),
                 anchor="w", padx=14, pady=4).pack(side="left", fill="x", expand=True)
        self.lineinfo_var = tk.StringVar(value="Ln 1  Col 1")
        tk.Label(bar, textvariable=self.lineinfo_var,
                 bg=BG2, fg=GOLD_DIM, font=(MONO, 9), padx=14).pack(side="right")

    # ── Badge animation ──────────────────────────────────────
    def _draw_badge(self):
        c = self._badge_canvas
        c.delete("badge")
        w, h = 230, 52
        cx, cy, r = 26, 26, 18
        for i in range(8):
            a = math.radians(self._badge_angle + i * 45)
            x = cx + r * math.cos(a)
            y = cy + r * math.sin(a)
            size = 3 if i % 2 == 0 else 2
            col  = GOLD if i % 2 == 0 else GOLD_DIM
            c.create_oval(x - size, y - size, x + size, y + size,
                          fill=col, outline="", tags="badge")
        c.create_text(cx, cy, text="⚔", fill=GOLD,
                      font=(MONO, 9, "bold"), tags="badge")
        c.create_text(w // 2 + 16, h // 2,
                      text=self._badge_text,
                      fill=self._badge_color,
                      font=(MONO, 9, "bold"),
                      tags="badge", anchor="center", width=148)

    def _animate_badge(self):
        self._badge_angle = (self._badge_angle + 3) % 360
        self._draw_badge()
        self.after(50, self._animate_badge)

    def set_badge(self, text, color=GOLD_DIM):
        self._badge_text  = text
        self._badge_color = color

    def play_success_sound(self):
        def _play():
            try:
                winsound.Beep(523, 100)
                winsound.Beep(659, 100)
                winsound.Beep(784, 100)
                winsound.Beep(1046, 200)
            except Exception:
                pass
        import threading
        threading.Thread(target=_play, daemon=True).start()

    def play_error_sound(self):
        def _play():
            try:
                winsound.Beep(150, 200)
                winsound.Beep(100, 400)
            except Exception:
                pass
        import threading
        threading.Thread(target=_play, daemon=True).start()

    # ── Window-map handler ────────────────────────────────────
    def _on_map(self, event=None):
        self.unbind("<Map>")
        w = self._particle_header.winfo_width()
        h = self._particle_header.winfo_height() or 68
        if not self._particles:
            self._particles = [Particle(max(w, 400), h) for _ in range(55)]
        self._tick_particles()
        self._animate_badge()

    # ── Particle animation ────────────────────────────────────
    def _tick_particles(self):
        if not self._p_running:
            return
        c = self._particle_header
        c.delete("particle")
        w = c.winfo_width()  or 400
        h = c.winfo_height() or 68
        for p in self._particles:
            p.update(w, h)
            r = int(p.size * p.alpha_ratio)
            if r < 1:
                continue
            c.create_oval(p.x - r, p.y - r, p.x + r, p.y + r,
                          fill=p.color, outline="", tags="particle")
        c.tag_raise("hdr")
        self.after(33, self._tick_particles)

    # ── Button factory ────────────────────────────────────────
    def _make_btn(self, parent, text, cmd, color):
        b = tk.Button(
            parent, text=text, command=cmd,
            bg=PANEL3, fg=color,
            activebackground=color, activeforeground=BG,
            font=(MONO, 9, "bold"),
            relief="flat", padx=10, pady=6,
            cursor="hand2", bd=0, highlightthickness=0)
        b.bind("<Enter>", lambda e: b.configure(bg=color, fg=BG))
        b.bind("<Leave>", lambda e: b.configure(bg=PANEL3, fg=color))
        return b

    # ═══════════════════════════════════════════════════════════
    #  EDITOR
    # ═══════════════════════════════════════════════════════════
    def _build_editor(self, parent):
        # label row
        lbl_row = tk.Frame(parent, bg=BG)
        lbl_row.pack(fill="x", padx=8, pady=(8, 4))
        tk.Label(lbl_row, text="📜", bg=BG, fg=GOLD,
                 font=("Segoe UI Emoji", 14)).pack(side="left")
        tk.Label(lbl_row, text=" Spell Editor",
                 bg=BG, fg=GOLD,
                 font=(SERIF, 12, "bold")).pack(side="left")
        tk.Label(lbl_row, text="  HeroScript source",
                 bg=BG, fg=SUBTEXT, font=(MONO, 8)).pack(side="left")
        self.stats_var = tk.StringVar(value="Lines: 0 | Tokens: — | Status: —")
        tk.Label(lbl_row, textvariable=self.stats_var,
                 bg=BG, fg=CYAN_DIM, font=(MONO, 8)).pack(side="right")

        # editor container
        editor_frame = tk.Frame(
            parent, bg=PANEL,
            highlightbackground=BORDER2, highlightthickness=1)
        editor_frame.pack(fill="both", expand=True, padx=6)

        # line numbers
        self.line_numbers = tk.Text(
            editor_frame, width=4, bg=BG2, fg=GOLD_DIM,
            font=(MONO, 11), state="disabled", relief="flat",
            bd=0, padx=6, pady=6, cursor="arrow")
        self.line_numbers.pack(side="left", fill="y")
        tk.Frame(editor_frame, bg=BORDER2, width=1).pack(side="left", fill="y")

        # code area
        self.code_area = tk.Text(
            editor_frame, bg=PANEL, fg=TEXT,
            insertbackground=GOLD, font=(MONO, 11),
            relief="flat", bd=0, padx=10, pady=6,
            selectbackground=PURPLE_DIM, selectforeground="white",
            undo=True, wrap="none")
        self.code_area.pack(side="left", fill="both", expand=True)

        scroll_y = tk.Scrollbar(editor_frame, orient="vertical",
                                command=self._sync_scroll,
                                bg=PANEL2, troughcolor=BG2)
        scroll_y.pack(side="right", fill="y")
        self.code_area.configure(yscrollcommand=scroll_y.set)
        self.code_area.bind("<KeyRelease>",    self._on_key)
        self.code_area.bind("<MouseWheel>",    self._on_scroll)
        self.code_area.bind("<ButtonRelease>", self._update_lineinfo)

        # button row
        btn_row = tk.Frame(parent, bg=BG)
        btn_row.pack(fill="x", padx=6, pady=(8, 0))
        self._make_btn(btn_row, "⚔️  CAST COMPILE",
                       self._compile, GOLD).pack(side="left", padx=(0, 4))
        self._make_btn(btn_row, "🗑  Banish",
                       self._clear, RED).pack(side="left", padx=2)
        self._make_btn(btn_row, "📜 Sample Quest",
                       self._load_sample, CYAN).pack(side="left", padx=2)
        self._make_btn(btn_row, "🧙 Full Demo",
                       self._load_full_demo, MAGENTA).pack(side="left", padx=2)

        # cheatsheet
        cs_frame = tk.Frame(parent, bg=PANEL2,
                             highlightbackground=BORDER, highlightthickness=1)
        cs_frame.pack(fill="x", padx=6, pady=(8, 6))
        tk.Label(cs_frame, text=CHEATSHEET,
                 bg=PANEL2, fg=SUBTEXT2,
                 font=(MONO, 7), justify="left",
                 padx=6, pady=3).pack(anchor="w")

    # ═══════════════════════════════════════════════════════════
    #  NOTEBOOK
    # ═══════════════════════════════════════════════════════════
    def _build_notebook(self, parent):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("RPG.TNotebook",
                         background=BG, borderwidth=0,
                         tabmargins=[0, 0, 0, 0])
        style.configure("RPG.TNotebook.Tab",
                         background=PANEL2, foreground=SUBTEXT2,
                         padding=[14, 8],
                         font=(MONO, 9, "bold"), borderwidth=0)
        style.map("RPG.TNotebook.Tab",
                  background=[("selected", PANEL3)],
                  foreground=[("selected", GOLD)])

        self.nb = ttk.Notebook(parent, style="RPG.TNotebook")
        self.nb.pack(fill="both", expand=True, padx=4, pady=4)

        self.tab_result  = self._tab("🏆 Result")
        self.tab_output  = self._tab("🖥️ Output")
        self.tab_tokens  = self._tab("⚗️ Tokens")
        self.tab_parse   = self._tab("📊 Parse Log")
        self.tab_table   = self._tab("🗺 Parse Table")
        self.tab_grammar = self._tab("📖 Grammar")
        self.tab_info    = self._tab("🗡 Language")

        self._build_result_tab()
        self._build_output_tab()
        self._build_token_tab()
        self._build_parse_tab()
        self._build_table_tab()
        self._build_grammar_tab()
        self._build_info_tab()

    def _tab(self, label):
        f = tk.Frame(self.nb, bg=BG)
        self.nb.add(f, text=label)
        return f

    # ── Treeview style helper ─────────────────────────────────
    def _tree_style(self):
        style = ttk.Style()
        style.configure("RPG.Treeview",
                         background=PANEL, foreground=TEXT,
                         fieldbackground=PANEL, rowheight=26,
                         font=(MONO, 10), borderwidth=0)
        style.configure("RPG.Treeview.Heading",
                         background=BG2, foreground=GOLD,
                         font=(MONO, 10, "bold"), relief="flat")
        style.map("RPG.Treeview",
                  background=[("selected", PURPLE_DIM)],
                  foreground=[("selected", "white")])

    # ── Output Tab ────────────────────────────────────────────
    def _build_output_tab(self):
        hdr = tk.Frame(self.tab_output, bg=BG2)
        hdr.pack(fill="x")
        tk.Label(hdr, text="  🖥️  Execution Output  — LOOT / SLAY results",
                 bg=BG2, fg=GOLD, font=(MONO, 9, "bold"), pady=5).pack(side="left")
        self.out_lines_label = tk.Label(hdr, text="", bg=BG2, fg=CYAN_DIM,
                                         font=(MONO, 8))
        self.out_lines_label.pack(side="right", padx=10)

        self.output_text = tk.Text(
            self.tab_output, bg=PANEL, fg=TEXT,
            font=(MONO, 11), relief="flat", bd=0,
            insertbackground=GOLD, padx=14, pady=10,
            state="disabled", wrap="word")
        self.output_text.pack(fill="both", expand=True, padx=6, pady=6)

        sb = tk.Scrollbar(self.tab_output, orient="vertical",
                          command=self.output_text.yview,
                          bg=PANEL2, troughcolor=BG2)
        self.output_text.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")

        # colour tags for output lines
        self.output_text.tag_configure("loot",   foreground=CYAN)
        self.output_text.tag_configure("slay",   foreground=RED)
        self.output_text.tag_configure("warn",   foreground=ORANGE)
        self.output_text.tag_configure("header", foreground=GOLD,
                                        font=(MONO, 9, "bold"))
        self.output_text.tag_configure("footer", foreground=SUBTEXT,
                                        font=(MONO, 9, "italic"))
        self.output_text.tag_configure("error",  foreground=RED,
                                        font=(MONO, 10, "bold"))

    def _populate_output(self, source, run_ok, run_output):
        """Fill the Output tab with interpreter results."""
        t = self.output_text
        t.configure(state="normal")
        t.delete("1.0", "end")

        # ── header bar ────────────────────────────────────────
        t.insert("end", "═" * 58 + "\n", "header")
        t.insert("end", "  HeroScript 2.0  —  Execution Output\n", "header")
        t.insert("end", "═" * 58 + "\n\n", "header")

        if not run_output:
            t.insert("end", "  (no output — no LOOT or SLAY statements reached)\n",
                     "footer")
        else:
            for kind, line in run_output:
                t.insert("end", "  " + line + "\n", kind)

        # ── footer ────────────────────────────────────────────
        n_lines = len(run_output)
        t.insert("end", "\n" + "─" * 58 + "\n", "footer")
        status = "✅ Run completed" if run_ok else "❌ Runtime error"
        t.insert("end",
                 f"  {status}  •  {n_lines} output line(s)\n",
                 "header" if run_ok else "error")

        t.configure(state="disabled")
        self.out_lines_label.configure(text=f"{n_lines} lines")

    # ── Token Tab ────────────────────────────────────────────
    def _build_token_tab(self):
        self._tree_style()
        hdr = tk.Frame(self.tab_tokens, bg=BG2)
        hdr.pack(fill="x")
        tk.Label(hdr, text="  ⚗️  Lexical Analysis — Token Stream",
                 bg=BG2, fg=GOLD, font=(MONO, 9, "bold"), pady=5).pack(side="left")
        self.tok_count_label = tk.Label(hdr, text="", bg=BG2, fg=CYAN_DIM,
                                         font=(MONO, 8))
        self.tok_count_label.pack(side="right", padx=10)

        container = tk.Frame(self.tab_tokens, bg=BG)
        container.pack(fill="both", expand=True, padx=6, pady=6)

        cols = ("Lexeme", "Token Type", "Position", "Category")
        self.tok_tree = ttk.Treeview(
            container, columns=cols, show="headings", style="RPG.Treeview")
        for col, w in zip(cols, [150, 190, 70, 110]):
            self.tok_tree.heading(col, text=col)
            self.tok_tree.column(col, width=w, anchor="w")

        sb = tk.Scrollbar(container, orient="vertical",
                          command=self.tok_tree.yview,
                          bg=PANEL2, troughcolor=BG2)
        self.tok_tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tok_tree.pack(fill="both", expand=True)

        self.lex_err = tk.Label(self.tab_tokens, text="", bg=BG,
                                 fg=RED, font=(MONO, 9),
                                 wraplength=700, justify="left")
        self.lex_err.pack(anchor="w", padx=10, pady=4)

    # ── Parse Log Tab ─────────────────────────────────────────
    def _build_parse_tab(self):
        hdr = tk.Frame(self.tab_parse, bg=BG2)
        hdr.pack(fill="x")
        tk.Label(hdr, text="  📊 LL(1) Parse Log — Step-by-step derivation",
                 bg=BG2, fg=GOLD, font=(MONO, 9, "bold"), pady=5).pack(side="left")
        self.parse_steps_label = tk.Label(hdr, text="", bg=BG2, fg=CYAN_DIM,
                                           font=(MONO, 8))
        self.parse_steps_label.pack(side="right", padx=10)

        cols = ("Stack (top→right)", "Lookahead", "Token Type", "Action")
        container = tk.Frame(self.tab_parse, bg=BG)
        container.pack(fill="both", expand=True, padx=6, pady=6)

        self.parse_tree = ttk.Treeview(
            container, columns=cols, show="headings", style="RPG.Treeview")
        for col, w in zip(cols, [240, 110, 110, 430]):
            self.parse_tree.heading(col, text=col)
            self.parse_tree.column(col, width=w, anchor="w")

        sb = tk.Scrollbar(container, orient="vertical",
                          command=self.parse_tree.yview,
                          bg=PANEL2, troughcolor=BG2)
        self.parse_tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.parse_tree.pack(fill="both", expand=True)

        self.parse_tree.tag_configure("defeat",  foreground=RED)
        self.parse_tree.tag_configure("victory", foreground=GREEN)
        self.parse_tree.tag_configure("match",   foreground=CYAN)
        self.parse_tree.tag_configure("rule",    foreground=GOLD_DIM)
        self.parse_tree.tag_configure("eps",     foreground=SUBTEXT)

    # ── Result Tab ────────────────────────────────────────────
    def _build_result_tab(self):
        self.result_canvas = ResultCanvas(self.tab_result)
        self.result_canvas.pack(fill="both", expand=True)

    # ── Parse Table Tab ───────────────────────────────────────
    def _build_table_tab(self):
        hdr = tk.Frame(self.tab_table, bg=BG2)
        hdr.pack(fill="x")
        tk.Label(hdr, text="  🗺  LL(1) Parse Table  (Non-terminal, Terminal) → Production",
                 bg=BG2, fg=GOLD, font=(MONO, 9, "bold"), pady=5).pack(side="left")

        cols = ("Non-terminal", "Terminal", "Production")
        container = tk.Frame(self.tab_table, bg=BG)
        container.pack(fill="both", expand=True, padx=6, pady=6)

        tv = ttk.Treeview(container, columns=cols,
                          show="headings", style="RPG.Treeview")
        for col, w in zip(cols, [180, 160, 600]):
            tv.heading(col, text=col)
            tv.column(col, width=w, anchor="w")

        sb_y = tk.Scrollbar(container, orient="vertical",
                             command=tv.yview, bg=PANEL2, troughcolor=BG2)
        sb_x = tk.Scrollbar(container, orient="horizontal",
                             command=tv.xview, bg=PANEL2, troughcolor=BG2)
        tv.configure(yscrollcommand=sb_y.set, xscrollcommand=sb_x.set)
        sb_y.pack(side="right", fill="y")
        sb_x.pack(side="bottom", fill="x")
        tv.pack(fill="both", expand=True)

        first  = compute_first(PRODUCTIONS)
        follow = compute_follow(PRODUCTIONS, first)
        table  = build_table(PRODUCTIONS, first, follow)

        tv.tag_configure("even", background=PANEL)
        tv.tag_configure("odd",  background=PANEL2)
        for i, ((nt, terminal), prod) in enumerate(
                sorted(table.items(), key=lambda x: (x[0][0], x[0][1]))):
            prod_str = " ".join(prod) if prod != [EPSILON] else "ε"
            tv.insert("", "end",
                       values=(nt, terminal, prod_str),
                       tags=("even" if i % 2 == 0 else "odd",))

    # ── Grammar Tab ───────────────────────────────────────────
    def _build_grammar_tab(self):
        hdr = tk.Frame(self.tab_grammar, bg=BG2)
        hdr.pack(fill="x")
        tk.Label(hdr, text="  📖 HeroScript Grammar + FIRST & FOLLOW sets",
                 bg=BG2, fg=GOLD, font=(MONO, 9, "bold"), pady=5).pack(side="left")

        txt = scrolledtext.ScrolledText(
            self.tab_grammar, bg=PANEL, fg=TEXT,
            font=(MONO, 9), relief="flat", bd=0,
            insertbackground=GOLD, padx=14, pady=10)
        txt.pack(fill="both", expand=True, padx=6, pady=6)

        body = "╔══ HeroScript 2.0 Grammar (LL(1) form) ════════════════════════╗\n\n"
        for lhs, prods in PRODUCTIONS.items():
            for i, prod in enumerate(prods):
                arrow = f"  {lhs:<16} →  " if i == 0 else f"  {'':16}  |  "
                body += arrow + (" ".join(prod) if prod != [EPSILON] else "ε") + "\n"
            body += "\n"

        first  = compute_first(PRODUCTIONS)
        follow = compute_follow(PRODUCTIONS, first)

        body += "\n╠══ FIRST Sets ════════════════════════════════════════════════╣\n\n"
        for nt in PRODUCTIONS:
            body += f"  FIRST({nt:<16}) = {{ {', '.join(sorted(first[nt]))} }}\n"
        body += "\n╠══ FOLLOW Sets ═══════════════════════════════════════════════╣\n\n"
        for nt in PRODUCTIONS:
            body += f"  FOLLOW({nt:<15}) = {{ {', '.join(sorted(follow[nt]))} }}\n"
        body += "\n╚══════════════════════════════════════════════════════════════╝\n"

        txt.insert("1.0", body)
        txt.configure(state="disabled")

    # ── Language Info Tab ─────────────────────────────────────
    def _build_info_tab(self):
        hdr = tk.Frame(self.tab_info, bg=BG2)
        hdr.pack(fill="x")
        tk.Label(hdr, text="  🗡  HeroScript 2.0 — Full Language Reference",
                 bg=BG2, fg=GOLD, font=(MONO, 9, "bold"), pady=5).pack(side="left")

        txt = scrolledtext.ScrolledText(
            self.tab_info, bg=PANEL, fg=TEXT,
            font=(MONO, 10), relief="flat", bd=0,
            insertbackground=GOLD, padx=14, pady=10)
        txt.pack(fill="both", expand=True, padx=6, pady=6)

        info = """\
⚔️  HeroScript 2.0  — Language Reference
═══════════════════════════════════════════════════════════

VARIABLES
  SUMMON x := 42;               → declare & assign integer
  SUMMON name := "Gandalf";     → declare & assign string
  SUMMON alive := TRUE;         → declare & assign boolean
  CAST x := x + 1;              → re-assign variable
  CAST obj.field := value;      → assign member field

ARRAYS  (INVENTORY)
  SUMMON items[] := INVENTORY[10, 20, 30];
  CAST items[0] := 99;          → modify element

CONTROL FLOW
  QUEST (hp > 0) {              → if statement
      LOOT(hp);
  } OTHERWISE {                 → else clause
      SLAY(hp);
  }

  BATTLE (rounds < 10) {        → while loop
      CAST rounds := rounds + 1;
  }

FUNCTIONS  (FORGE_SPELL)
  FORGE_SPELL heal(hp, amount) {
      CAST hp := hp + amount;
      BESTOW hp;                → return value
  }
  SUMMON result := heal(100, 50);   → call function

OOP — GUILDS  (Classes)
  GUILD Warrior {
      SUMMON hp    := 300;          → member variable
      SUMMON sword := "Excalibur";
      FORGE_SPELL attack(enemy) {   → method
          CAST enemy := enemy - 40;
          BESTOW enemy;
      }
  }

OUTPUT
  LOOT(expr);                   → print value
  SLAY(expr);                   → dramatic print

OPERATORS
  Math:    +  -  *  /
  Compare: >  >=  <  <=  ==  !=
  Assign:  :=

COMMENTS
  # This is a single-line comment

RESERVED KEYWORDS  (case-insensitive — cannot be used as identifiers)
  SUMMON  CAST  BATTLE  QUEST  OTHERWISE  LOOT  SLAY
  BESTOW  FORGE_SPELL  GUILD  RECRUIT  INVENTORY  TRUE  FALSE

TYPES SUPPORTED
  Integer:  42   100   -5
  Float:    3.14   2.718
  String:   "hello"   'world'
  Boolean:  TRUE   FALSE
"""
        txt.insert("1.0", info)
        txt.configure(state="disabled")

    # ═══════════════════════════════════════════════════════════
    #  COMPILE
    # ═══════════════════════════════════════════════════════════
    def _compile(self):
        source = self.code_area.get("1.0", "end-1c").strip()
        if not source:
            self.status_var.set("✋ No spell to cast!")
            return

        self.set_badge("⚙️  Compiling...", CYAN_DIM)
        self.status_var.set("🔍 Scanning tokens...")
        self.update_idletasks()

        # ── Phase 1: Lexer ──────────────────────────────────
        scanner = Scanner(source)
        tokens  = scanner.tokenize()

        for row in self.tok_tree.get_children():
            self.tok_tree.delete(row)

        for tok in tokens:
            colour = TOKEN_COLORS.get(tok.ttype, TEXT)
            cat    = TOKEN_CATEGORIES.get(tok.ttype, "Other")
            tag    = f"col_{tok.ttype}"
            self.tok_tree.insert("", "end",
                values=(tok.value, tok.ttype, tok.position, cat),
                tags=(tag,))
            self.tok_tree.tag_configure(tag, foreground=colour)

        self.tok_count_label.configure(text=f"{len(tokens)} tokens")
        self.stats_var.set(
            f"Lines: {source.count(chr(10)) + 1} | "
            f"Tokens: {len(tokens)} | "
            f"Lex: {'✅ OK' if not scanner.errors else '❌ Errors'}")

        if scanner.errors:
            msg = "\n".join(f"  ⚠  {e}" for e in scanner.errors)
            self.lex_err.configure(text="Lexical Errors:\n" + msg)
            self.result_canvas.show(
                False,
                "Lexical error — the scanner failed!\n\n" + scanner.errors[0])
            self.status_var.set("💀 Lexical errors found. Check Tokens tab.")
            self.set_badge("💀 Lex Error!", RED)
            self.nb.select(self.tab_result)
            self.play_error_sound()
            return
        else:
            self.lex_err.configure(text="✅ No lexical errors!")

        # ── Phase 2: Parser ─────────────────────────────────
        self.status_var.set("⚙️  Parsing grammar...")
        self.update_idletasks()

        parser = Parser(tokens)
        ok     = parser.parse()

        for row in self.parse_tree.get_children():
            self.parse_tree.delete(row)

        for step in parser.log:
            action = step["action"]
            if "DEFEAT"  in action: tag = "defeat"
            elif "VICTORY" in action: tag = "victory"
            elif "Match"   in action: tag = "match"
            elif "ε"       in action: tag = "eps"
            else:                     tag = "rule"
            self.parse_tree.insert("", "end",
                values=(step["stack"], step["input"],
                        step["token_type"], action),
                tags=(tag,))

        self.parse_steps_label.configure(text=f"{len(parser.log)} steps")

        if ok:
            self.result_canvas.show(
                True,
                "Parsing Successful!\n\n"
                "All grammar rules satisfied ✓\n"
                "Your HeroScript is syntactically valid!")
            self.status_var.set("⚔️  VICTORY — Compilation successful!")
            self.set_badge("⚔️  Quest Complete!", GOLD)
            self.play_success_sound()
            self.stats_var.set(
                self.stats_var.get().rsplit("|", 1)[0] +
                f"| Parse: ✅ OK ({len(parser.log)} steps)")

            # ── Phase 3: Interpreter ────────────────────────
            self.status_var.set("🖥️  Running interpreter...")
            self.update_idletasks()
            try:
                scanner2 = Scanner(source)
                tokens2  = scanner2.tokenize()
                interp   = Interpreter(tokens2)
                run_ok, run_output = interp.run()
                self._populate_output(source, run_ok, run_output)
                if run_ok:
                    self.status_var.set(
                        f"⚔️  VICTORY — {len(run_output)} output line(s) produced.")
                else:
                    self.status_var.set("⚠  Runtime error during execution — see Output tab.")
            except Exception as ex:
                self._populate_output(source, False,
                    [("error", f"Interpreter crashed: {ex}")])

            self.nb.select(self.tab_output)
        else:
            self.result_canvas.show(
                False, f"Syntax Error:\n\n{parser.error}")
            self.status_var.set(f"💀 Syntax error: {parser.error}")
            self.set_badge("💀 Parse Failed!", RED)
            self.nb.select(self.tab_result)
            self.play_error_sound()

    # ═══════════════════════════════════════════════════════════
    #  SYNTAX HIGHLIGHTING  (debounced)
    # ═══════════════════════════════════════════════════════════
    def _schedule_highlight(self):
        if self._hl_job:
            self.after_cancel(self._hl_job)
        self._hl_job = self.after(180, self._highlight)

    def _highlight(self):
        ca = self.code_area
        # delete all non-selection tags
        for tag in list(ca.tag_names()):
            if tag != "sel":
                ca.tag_delete(tag)

        content = ca.get("1.0", "end-1c")
        lines   = content.split("\n")

        for ln, line in enumerate(lines):
            row = ln + 1

            # comments — apply first, then clip line
            m = re.search(r'#.*$', line)
            if m:
                ca.tag_add(f"_cmt{row}", f"{row}.{m.start()}", f"{row}.{m.end()}")
                ca.tag_configure(f"_cmt{row}",
                                  foreground=SUBTEXT, font=(MONO, 11, "italic"))
                line = line[:m.start()]

            # strings
            for m in re.finditer(r'(["\'])(?:\\.|[^\\])*?\1', line):
                ca.tag_add(f"_str{row}_{m.start()}", f"{row}.{m.start()}", f"{row}.{m.end()}")
                ca.tag_configure(f"_str{row}_{m.start()}", foreground=GREEN)

            # numbers
            for m in re.finditer(r'\b\d+\.?\d*\b', line):
                ca.tag_add(f"_num{row}_{m.start()}", f"{row}.{m.start()}", f"{row}.{m.end()}")
                ca.tag_configure(f"_num{row}_{m.start()}", foreground=ORANGE)

            # keywords — dict already sorted longest-first at module level
            for kw, col in KEYWORD_COLORS.items():
                for m in re.finditer(rf'\b{re.escape(kw)}\b', line):
                    tag = f"kw_{kw}"
                    ca.tag_add(tag, f"{row}.{m.start()}", f"{row}.{m.end()}")
                    ca.tag_configure(tag, foreground=col,
                                      font=(MONO, 11, "bold"))

            # := operator
            for m in re.finditer(r':=', line):
                ca.tag_add(f"_asgn{row}_{m.start()}", f"{row}.{m.start()}", f"{row}.{m.end()}")
                ca.tag_configure(f"_asgn{row}_{m.start()}", foreground=GOLD_DIM)

            # braces / brackets
            for m in re.finditer(r'[{}]', line):
                ca.tag_add(f"_brc{row}_{m.start()}", f"{row}.{m.start()}", f"{row}.{m.end()}")
                ca.tag_configure(f"_brc{row}_{m.start()}",
                                  foreground=GOLD_DIM, font=(MONO, 11, "bold"))

            for m in re.finditer(r'[\[\]]', line):
                ca.tag_add(f"_brk{row}_{m.start()}", f"{row}.{m.start()}", f"{row}.{m.end()}")
                ca.tag_configure(f"_brk{row}_{m.start()}", foreground=ORANGE)

        self._update_line_numbers()

    def _update_line_numbers(self):
        self.line_numbers.configure(state="normal")
        self.line_numbers.delete("1.0", "end")
        lines = int(self.code_area.index("end-1c").split(".")[0])
        self.line_numbers.insert("1.0", "\n".join(str(i) for i in range(1, lines + 1)))
        self.line_numbers.configure(state="disabled")
        content = self.code_area.get("1.0", "end-1c")
        self.stats_var.set(f"Lines: {lines} | Chars: {len(content)} | Status: Ready")

    def _update_lineinfo(self, _=None):
        try:
            idx = self.code_area.index("insert")
            ln, col = idx.split(".")
            self.lineinfo_var.set(f"Ln {ln}  Col {int(col) + 1}")
        except Exception:
            pass

    def _on_key(self, event=None):
        self._schedule_highlight()
        self._update_lineinfo()

    def _on_scroll(self, event=None):
        self._update_line_numbers()

    def _sync_scroll(self, *args):
        self.code_area.yview(*args)
        self.line_numbers.yview(*args)

    # ── Actions ───────────────────────────────────────────────
    def _clear(self):
        self.code_area.delete("1.0", "end")
        for row in self.tok_tree.get_children():
            self.tok_tree.delete(row)
        for row in self.parse_tree.get_children():
            self.parse_tree.delete(row)
        self.result_canvas.delete("all")
        self.result_canvas._last_result = None
        self.lex_err.configure(text="")
        self.set_badge("🏰 Awaiting your quest...", GOLD_DIM)
        self.status_var.set("Cleared. The slate is wiped clean.")
        self._update_line_numbers()

    def _load_sample(self):
        self.code_area.delete("1.0", "end")
        self.code_area.insert("1.0", SAMPLE)
        self._highlight()
        self.status_var.set("Sample quest loaded! Press ⚔️ CAST COMPILE.")

    def _load_full_demo(self):
        demo = """\
# ⚔️  Full HeroScript 2.0 Demo
# Guild (class) definition
GUILD Warrior {
    SUMMON health := 200;
    SUMMON stamina := 100;
    FORGE_SPELL strike(target, damage) {
        CAST target := target - damage;
        LOOT(target);
        BESTOW target;
    }
    FORGE_SPELL rest() {
        CAST stamina := stamina + 20;
        LOOT(stamina);
    }
}

# Spell definitions
FORGE_SPELL computeDamage(base, multiplier) {
    SUMMON result := base * multiplier;
    BESTOW result;
}

# Inventory array
SUMMON items[] := INVENTORY[50, 100, 150, 200];

# Main battle sequence
SUMMON rounds := 0;
SUMMON playerHp := 150;
SUMMON enemyHp := 250;

BATTLE (playerHp > 0) {
    CAST rounds := rounds + 1;
    CAST enemyHp := enemyHp - 30;
    QUEST (enemyHp <= 0) {
        LOOT(rounds);
        SLAY(enemyHp);
    } OTHERWISE {
        CAST playerHp := playerHp - 20;
        LOOT(playerHp);
    }
}

QUEST (playerHp > 0) {
    BESTOW rounds;
} OTHERWISE {
    SLAY(playerHp);
}
"""
        self.code_area.delete("1.0", "end")
        self.code_area.insert("1.0", demo)
        self._highlight()
        self.status_var.set("Full demo loaded! Press ⚔️ CAST COMPILE.")


if __name__ == "__main__":
    app = HeroScriptIDE()
    app.mainloop()