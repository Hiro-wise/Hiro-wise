"""Render a fight to a vertical 1080x1920 MP4 with sound."""
import math
import os
import random
import subprocess
import tempfile
from collections import deque

import cairo

from . import art, audio
from .roster import ROSTER
from .sim import ARENA, DT, Sim

W, H = 1080, 1920
FPS = 60
AX, AY, AS = 60, 450, 960          # arena on screen
SC = AS / ARENA
FONT = "Inter"


def _rgb(ctx, c, a=1.0):
    ctx.set_source_rgba(c[0], c[1], c[2], a)


def text(ctx, s, x, y, size, color=(1, 1, 1), align="c", stroke=0.0, alpha=1.0, bold=True):
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    xb, yb, tw, th, _, _ = ctx.text_extents(s)
    if align == "c":
        x -= tw / 2 + xb
    elif align == "r":
        x -= tw + xb
    y -= yb + th / 2  # vertically centre on y
    ctx.move_to(x, y)
    ctx.text_path(s)
    if stroke:
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_width(stroke)
        _rgb(ctx, (0.05, 0.04, 0.1), alpha)
        ctx.stroke_preserve()
    _rgb(ctx, color, alpha)
    ctx.fill()
    return tw


def wrap(ctx, s, size, width):
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    lines, cur = [], ""
    for wd in s.split():
        t = (cur + " " + wd).strip()
        if ctx.text_extents(t)[2] > width and cur:
            lines.append(cur)
            cur = wd
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def to_screen(x, y):
    return AX + x * SC, AY + y * SC


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max", "col", "size", "kind", "drag")

    def __init__(self, x, y, vx, vy, life, col, size, kind="dot", drag=3.0):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life = self.max = life
        self.col, self.size, self.kind, self.drag = col, size, kind, drag


class Renderer:
    def __init__(self, a, b, seed, title="ANIME BALL CLASH", subtitle=None, sound=True):
        self.sim = Sim(a, b, seed)
        self.title = title
        self.subtitle = subtitle or f"{ROSTER[a]['name']} vs {ROSTER[b]['name']}"
        self.sound = sound
        self.rng = random.Random(seed * 7 + 1)
        self.parts = []
        self.popups = []       # [text, x, y, age, life, color, size]
        self.rings = []        # [x, y, r, age, life, color]
        self.ghosts = []       # blink afterimages [fighter, x, y, age]
        self.trails = [deque(maxlen=10), deque(maxlen=10)]
        self.flash = [0.0, 0.0]
        self.chip = [100.0, 100.0]  # delayed HP bar
        self.shake = 0.0
        self.hitstop = 0
        self.frame = 0
        self.cues = []
        self.screen_flash = 0.0
        self.stars = [(self.rng.uniform(0, W), self.rng.uniform(0, H), self.rng.uniform(1, 3)) for _ in range(90)]

    # ---------------------------------------------------------------- events
    def cue(self, kind, intensity=1.0, x=None):
        pan = 0.0 if x is None else max(-1.0, min(1.0, (x - W / 2) / (W / 2)))
        self.cues.append((self.frame / FPS, kind, intensity, pan))

    def burst(self, x, y, n, col, speed=600, life=0.5, size=6, kind="dot"):
        for _ in range(n):
            a = self.rng.uniform(0, math.tau)
            s = self.rng.uniform(0.3, 1.0) * speed
            self.parts.append(Particle(x, y, math.cos(a) * s, math.sin(a) * s,
                                       life * self.rng.uniform(0.6, 1.2), col, size * self.rng.uniform(0.6, 1.3), kind))

    def handle(self, ev):
        k = ev["kind"]
        who = ev.get("who")
        if k == "hit":
            x, y = to_screen(ev["x"], ev["y"])
            amt = ev["amount"]
            dk = ev["dmg_kind"]
            col = {"poison": (0.4, 1.0, 0.45), "shard": (0.6, 0.9, 1.0), "fire": (1.0, 0.55, 0.1)}.get(dk, (1.0, 0.2, 0.2))
            txt = f"-{amt:.1f}" if amt < 10 else f"-{amt:.0f}"
            if dk == "poison":
                self.popups.append([txt, x + self.rng.uniform(-30, 30), y, 0.0, 0.6, col, 30])
                return
            size = min(84, 40 + amt * 3.2)
            self.popups.append([txt, x + self.rng.uniform(-20, 20), y - 20, 0.0, 0.9, col, size])
            src = ev.get("src")
            pc = src.spec["color2"] if src else (1, 1, 1)
            self.burst(x, y, int(10 + amt * 2), pc, 500 + amt * 40, 0.45, 7)
            self.burst(x, y, 6, (1, 1, 1), 900, 0.25, 4, "spark")
            self.rings.append([x, y, 10, 0.0, 0.3, (1, 1, 1)])
            self.flash[who.idx] = 0.9
            self.shake = min(26, self.shake + 4 + amt * 1.4)
            if amt >= 5:
                self.hitstop = min(6, int(2 + amt / 3))
            self.cue("hit", amt / 6, x)
        elif k == "clash":
            x, y = to_screen(ev["x"], ev["y"])
            self.burst(x, y, 16, (1.0, 0.9, 0.4), 800, 0.3, 4, "spark")
            self.rings.append([x, y, 8, 0.0, 0.25, (1.0, 0.95, 0.6)])
            self.shake = min(20, self.shake + 6)
            self.hitstop = max(self.hitstop, 2)
            self.cue("block" if ev.get("block") else "clash", 1, x)
        elif k == "wall":
            x, y = to_screen(ev["x"], ev["y"])
            self.burst(x, y, 4, who.spec["color"], 250, 0.3, 5)
            self.cue("wall", 1, x)
        elif k == "bump":
            x, y = to_screen(ev["x"], ev["y"])
            self.burst(x, y, 8, (1, 1, 1), 400, 0.3, 5)
            self.cue("bump", 1, x)
        elif k == "ability":
            x, y = to_screen(who.x, who.y)
            snd = {"raiko": "zap", "kohaku": "whoosh", "goro": "whoosh", "ryujin": "whoosh"}.get(who.key, "whoosh")
            self.cue(snd, 1, x)
            if who.key == "raiko":
                self.bolt(x, y, *to_screen(who.enemy.x, who.enemy.y))
        elif k == "blink":
            x0, y0 = to_screen(ev["x0"], ev["y0"])
            x1, y1 = to_screen(ev["x1"], ev["y1"])
            self.ghosts.append([who, x0, y0, 0.0])
            self.burst(x0, y0, 18, (1.0, 0.6, 0.2), 300, 0.5, 8)
            self.burst(x1, y1, 18, (1.0, 0.85, 0.4), 300, 0.5, 8)
        elif k == "shoot":
            self.cue("shoot", 1, to_screen(who.x, who.y)[0])
        elif k == "explode":
            x, y = to_screen(ev["x"], ev["y"])
            self.rings.append([x, y, ev["radius"] * SC, 0.0, 0.45, (1.0, 0.6, 0.1)])
            self.burst(x, y, 40, (1.0, 0.55, 0.1), 700, 0.6, 12)
            self.burst(x, y, 20, (1.0, 0.9, 0.3), 400, 0.5, 9)
            self.shake = min(30, self.shake + 14)
            self.cue("explode", 1, x)
        elif k == "adapt":
            x, y = to_screen(who.x, who.y)
            self.popups.append([ev["text"], x, y - 120, 0.0, 1.3, (1.0, 0.85, 0.3), 30])
            self.cue("adapt", 1, x)
        elif k == "ko":
            x, y = to_screen(who.x, who.y)
            self.burst(x, y, 90, who.spec["color"], 1100, 1.2, 12)
            self.burst(x, y, 40, (1, 1, 1), 1400, 0.8, 6, "spark")
            self.rings.append([x, y, 30, 0.0, 0.8, (1, 1, 1)])
            self.shake = 40
            self.screen_flash = 1.0
            self.cue("ko", 1, x)

    def bolt(self, x0, y0, x1, y1):
        pts = [(x0, y0)]
        for i in range(1, 8):
            t = i / 8
            pts.append((x0 + (x1 - x0) * t + self.rng.uniform(-25, 25), y0 + (y1 - y0) * t + self.rng.uniform(-25, 25)))
        pts.append((x1, y1))
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            self.parts.append(Particle(ax, ay, bx - ax, by - ay, 0.22, (0.75, 0.6, 1.0), 6, "bolt", 0))

    # ---------------------------------------------------------------- update
    def tick_fx(self, dt):
        for p in self.parts:
            p.life -= dt
            if p.kind != "bolt":
                p.x += p.vx * dt
                p.y += p.vy * dt
                f = math.exp(-p.drag * dt)
                p.vx *= f
                p.vy *= f
        self.parts = [p for p in self.parts if p.life > 0]
        for q in self.popups:
            q[3] += dt
            q[2] -= 60 * dt
        self.popups = [q for q in self.popups if q[3] < q[4]]
        for r in self.rings:
            r[3] += dt
        self.rings = [r for r in self.rings if r[3] < r[4]]
        for g in self.ghosts:
            g[3] += dt
        self.ghosts = [g for g in self.ghosts if g[3] < 0.45]
        self.flash = [max(0.0, f - dt * 5) for f in self.flash]
        self.shake *= math.exp(-9 * dt)
        self.screen_flash = max(0.0, self.screen_flash - dt * 2.5)
        for i, f in enumerate(self.sim.fighters):
            if self.chip[i] > f.hp:
                self.chip[i] = max(f.hp, self.chip[i] - 45 * dt)
            else:
                self.chip[i] = f.hp

    # ---------------------------------------------------------------- draw
    def draw_bg(self, ctx):
        g = cairo.LinearGradient(0, 0, 0, H)
        g.add_color_stop_rgb(0, 0.07, 0.05, 0.2)
        g.add_color_stop_rgb(0.5, 0.1, 0.07, 0.28)
        g.add_color_stop_rgb(1, 0.03, 0.03, 0.1)
        ctx.set_source(g)
        ctx.paint()
        t = self.frame / FPS
        for i, (x, y, s) in enumerate(self.stars):
            a = 0.3 + 0.3 * math.sin(t * 2 + i)
            ctx.arc(x, (y + t * 12 * s) % H, s, 0, math.tau)
            _rgb(ctx, (0.8, 0.8, 1.0), a)
            ctx.fill()

    def draw_header(self, ctx):
        # title banner
        ctx.save()
        rrect(ctx, 40, 36, W - 80, 96, 24)
        g = cairo.LinearGradient(0, 36, 0, 132)
        g.add_color_stop_rgb(0, 0.95, 0.25, 0.4)
        g.add_color_stop_rgb(1, 0.55, 0.1, 0.55)
        ctx.set_source(g)
        ctx.fill_preserve()
        ctx.set_line_width(5)
        _rgb(ctx, (1, 1, 1), 0.9)
        ctx.stroke()
        ctx.restore()
        text(ctx, self.title, W / 2, 84, 58, (1, 1, 1), stroke=9)
        fs = self.sim.fighters
        for i, f in enumerate(fs):
            left = i == 0
            px = 40 if left else W / 2 + 20
            pw = W / 2 - 60
            py, ph = 160, 250
            rrect(ctx, px, py, pw, ph, 26)
            _rgb(ctx, (0.05, 0.04, 0.12), 0.75)
            ctx.fill_preserve()
            ctx.set_line_width(5)
            _rgb(ctx, f.spec["color"])
            ctx.stroke()
            # portrait
            cx = px + 85 if left else px + pw - 85
            art.draw_fighter(ctx, f.spec, cx, py + 100, 58, look=(1 if left else -1, 0),
                             mood="ko" if not f.alive else ("hurt" if f.hurt > 0 else "ok"),
                             wheel=getattr(f, "wheel", 0.0))
            tx = px + 172 if left else px + pw - 172
            al = "l" if left else "r"
            text(ctx, f.spec["name"], tx, py + 62, 50, (1, 1, 1), al, stroke=8)
            text(ctx, f.spec["title"], tx, py + 112, 23, art._light(f.spec["color"], 0.3), al, stroke=5)
            # hp bar
            bx, by, bw, bh = px + 22, py + 180, pw - 44, 44
            rrect(ctx, bx, by, bw, bh, 14)
            _rgb(ctx, (0.15, 0.1, 0.2))
            ctx.fill()
            frac = max(0.0, f.hp / f.max_hp)
            chip = max(0.0, self.chip[i] / f.max_hp)
            if chip > 0:
                cw = bw * chip
                rrect(ctx, bx if left else bx + bw - cw, by, max(cw, 28), bh, 14)
                _rgb(ctx, (1, 1, 1), 0.85)
                ctx.fill()
            if frac > 0:
                fw = bw * frac
                rrect(ctx, bx if left else bx + bw - fw, by, max(fw, 28), bh, 14)
                col = (0.2, 0.9, 0.4) if frac > 0.5 else ((1.0, 0.8, 0.1) if frac > 0.25 else (1.0, 0.2, 0.2))
                gg = cairo.LinearGradient(0, by, 0, by + bh)
                gg.add_color_stop_rgb(0, *art._light(col, 0.35))
                gg.add_color_stop_rgb(1, *col)
                ctx.set_source(gg)
                ctx.fill()
            rrect(ctx, bx, by, bw, bh, 14)
            ctx.set_line_width(4)
            _rgb(ctx, (0.02, 0.02, 0.05))
            ctx.stroke()
            text(ctx, f"{math.ceil(f.hp)}", bx + bw / 2, by + bh / 2, 34, (1, 1, 1), stroke=7)
        # VS badge
        ctx.arc(W / 2, 285, 50, 0, math.tau)
        _rgb(ctx, (1.0, 0.8, 0.15))
        ctx.fill_preserve()
        ctx.set_line_width(6)
        _rgb(ctx, (0.05, 0.04, 0.1))
        ctx.stroke()
        text(ctx, "VS", W / 2, 285, 46, (0.95, 0.15, 0.25), stroke=6)

    def draw_footer(self, ctx):
        fs = self.sim.fighters
        y0 = AY + AS + 30
        for i, f in enumerate(fs):
            left = i == 0
            px = 40 if left else W / 2 + 20
            pw = W / 2 - 60
            rrect(ctx, px, y0, pw, 200, 22)
            _rgb(ctx, (0.05, 0.04, 0.12), 0.7)
            ctx.fill_preserve()
            ctx.set_line_width(4)
            _rgb(ctx, f.spec["color"], 0.9)
            ctx.stroke()
            text(ctx, f.stat(), px + pw / 2, y0 + 50, 50, art._light(f.spec["color"], 0.2), stroke=8)
            for j, line in enumerate(wrap(ctx, f.spec["ability"], 25, pw - 40)[:3]):
                text(ctx, line, px + pw / 2, y0 + 105 + j * 33, 25, (0.92, 0.92, 1.0), stroke=4)
        t = self.sim.t
        # timer / overtime
        lab = f"{int(t // 60)}:{int(t % 60):02d}"
        rrect(ctx, W / 2 - 80, y0 + 225, 160, 56, 18)
        _rgb(ctx, (0.05, 0.04, 0.12), 0.75)
        ctx.fill()
        text(ctx, lab, W / 2, y0 + 253, 38, (1, 1, 1), stroke=6)
        if self.sim.inset > 0:
            text(ctx, "ARENA CLOSING!", W / 2, y0 + 320, 40, (1.0, 0.35, 0.3), stroke=7,
                 alpha=0.6 + 0.4 * math.sin(self.frame / 6))

    def draw_arena(self, ctx):
        sim = self.sim
        ctx.save()
        rrect(ctx, AX - 14, AY - 14, AS + 28, AS + 28, 26)
        _rgb(ctx, (0.02, 0.02, 0.06))
        ctx.fill()
        g = cairo.RadialGradient(AX + AS / 2, AY + AS / 2, 60, AX + AS / 2, AY + AS / 2, AS * 0.75)
        g.add_color_stop_rgb(0, 0.16, 0.17, 0.42)
        g.add_color_stop_rgb(1, 0.07, 0.07, 0.2)
        ctx.rectangle(AX, AY, AS, AS)
        ctx.set_source(g)
        ctx.fill()
        # grid
        ctx.set_line_width(1.5)
        _rgb(ctx, (0.5, 0.55, 1.0), 0.08)
        for i in range(1, 12):
            v = AS * i / 12
            ctx.move_to(AX + v, AY)
            ctx.line_to(AX + v, AY + AS)
            ctx.move_to(AX, AY + v)
            ctx.line_to(AX + AS, AY + v)
        ctx.stroke()
        # danger zone when shrinking
        ins = sim.inset * SC
        if ins > 0:
            ctx.rectangle(AX, AY, AS, AS)
            ctx.rectangle(AX + ins, AY + ins, AS - 2 * ins, AS - 2 * ins)
            ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
            _rgb(ctx, (0.9, 0.1, 0.2), 0.28)
            ctx.fill()
            ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
        # neon border
        for lw, a in ((22, 0.12), (12, 0.25), (5, 1.0)):
            ctx.rectangle(AX + ins, AY + ins, AS - 2 * ins, AS - 2 * ins)
            ctx.set_line_width(lw)
            _rgb(ctx, (1.0, 0.35, 0.45) if ins > 0 else (0.45, 0.75, 1.0), a)
            ctx.stroke()
        ctx.restore()

    def draw_world(self, ctx):
        sim = self.sim
        R = sim.fighters[0].r * SC
        # trails
        for i, f in enumerate(sim.fighters):
            pts = list(self.trails[i])
            for j, (x, y) in enumerate(pts):
                a = (j + 1) / len(pts) * 0.22
                ctx.arc(x, y, R * (0.4 + 0.6 * (j + 1) / len(pts)), 0, math.tau)
                _rgb(ctx, f.spec["color"], a)
                ctx.fill()
        for g in self.ghosts:
            f = g[0]
            ctx.push_group()
            art.draw_fighter(ctx, f.spec, g[1], g[2], R, mood="ok")
            ctx.pop_group_to_source()
            ctx.paint_with_alpha(0.5 * (1 - g[3] / 0.45))
        for r in self.rings:
            t = r[3] / r[4]
            ctx.arc(r[0], r[1], r[2] + 120 * t if r[2] < 50 else r[2] * (0.4 + 0.6 * t), 0, math.tau)
            ctx.set_line_width(10 * (1 - t) + 1)
            _rgb(ctx, r[5], 1 - t)
            ctx.stroke()
        for p in sim.projectiles:
            x, y = to_screen(p.x, p.y)
            art.draw_projectile(ctx, p, x, y, SC)
        for f in sim.fighters:
            if not f.alive:
                continue
            x, y = to_screen(f.x, f.y)
            glow = 0.0
            if f.key == "kaen":
                glow = min(1.0, (f.dmg - f.spec["dmg"]) / 8)
            elif f.key == "raiko":
                glow = min(1.0, (abs(f.spin) - f.spec["spin"]) / 8)
            # shadow
            ctx.save()
            ctx.translate(x + 6, y + R * 0.95)
            ctx.scale(R * 0.9, R * 0.25)
            ctx.arc(0, 0, 1, 0, math.tau)
            ctx.restore()
            _rgb(ctx, (0, 0, 0), 0.25)
            ctx.fill()
            art.draw_weapon(ctx, f, x, y, SC, glow)
            e = f.enemy
            lx, ly = e.x - f.x, e.y - f.y
            d = math.hypot(lx, ly) or 1
            art.draw_fighter(ctx, f.spec, x, y, R, look=(lx / d, ly / d),
                             mood="hurt" if f.hurt > 0.08 else "ok", wheel=getattr(f, "wheel", 0.0),
                             flash=self.flash[f.idx], chill=f.chill > 0, poison=f.poison > 0)
            # HP number badge under the ball
            text(ctx, f"{math.ceil(f.hp)}", x, y + R * 0.78, 30, (1, 1, 1), stroke=6)
        for f in sim.fighters:
            if f.alive and f.callout and sim.t - f.callout[1] < 0.8:
                x, y = to_screen(f.x, f.y)
                age = sim.t - f.callout[1]
                sc = 1.0 + 0.4 * max(0.0, 0.15 - age) / 0.15
                ty = y - R * 1.9 if y - R * 1.9 > AY + 30 else y + R * 1.9
                text(ctx, f.callout[0], min(AX + AS - 150, max(AX + 150, x)), ty, 34 * sc,
                     art._light(f.spec["color"], 0.25), stroke=7, alpha=min(1.0, (0.8 - age) * 4))
        for p in self.parts:
            a = max(0.0, p.life / p.max)
            if p.kind == "bolt":
                ctx.move_to(p.x, p.y)
                ctx.line_to(p.x + p.vx, p.y + p.vy)
                ctx.set_line_width(14 * a)
                _rgb(ctx, p.col, 0.4 * a)
                ctx.stroke_preserve()
                ctx.set_line_width(5 * a)
                _rgb(ctx, (1, 1, 1), a)
                ctx.stroke()
            elif p.kind == "spark":
                ctx.move_to(p.x, p.y)
                ctx.line_to(p.x - p.vx * 0.03, p.y - p.vy * 0.03)
                ctx.set_line_width(p.size * a)
                _rgb(ctx, p.col, a)
                ctx.stroke()
            else:
                ctx.arc(p.x, p.y, p.size * (0.4 + 0.6 * a), 0, math.tau)
                _rgb(ctx, p.col, a)
                ctx.fill()
        for q in self.popups:
            t = q[3] / q[4]
            pop = 1.0 + 0.5 * max(0.0, 0.12 - q[3]) / 0.12
            text(ctx, q[0], q[1], q[2], q[6] * pop, q[5], stroke=max(4, q[6] / 7), alpha=min(1.0, (1 - t) * 3))

    def draw_frame(self, ctx, overlay=None):
        self.draw_bg(ctx)
        self.draw_header(ctx)
        self.draw_footer(ctx)
        ctx.save()
        sx = self.rng.uniform(-1, 1) * self.shake
        sy = self.rng.uniform(-1, 1) * self.shake
        ctx.translate(sx, sy)
        self.draw_arena(ctx)
        ctx.rectangle(AX - 10, AY - 10, AS + 20, AS + 20)
        ctx.clip()
        self.draw_world(ctx)
        ctx.restore()
        if overlay:
            overlay(ctx)
        if self.screen_flash > 0:
            ctx.rectangle(0, 0, W, H)
            _rgb(ctx, (1, 1, 1), self.screen_flash * 0.7)
            ctx.fill()

    # ---------------------------------------------------------------- main
    def render(self, out_path, max_seconds=150):
        surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
        ctx = cairo.Context(surf)
        ctx.set_antialias(cairo.ANTIALIAS_GOOD)
        tmpdir = tempfile.mkdtemp()
        vid = os.path.join(tmpdir, "v.mp4")
        ff = subprocess.Popen(
            ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr0", "-s", f"{W}x{H}",
             "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
             "-pix_fmt", "yuv420p", "-movflags", "+faststart", vid],
            stdin=subprocess.PIPE)

        def emit(overlay=None):
            self.draw_frame(ctx, overlay)
            surf.flush()
            ff.stdin.write(bytes(surf.get_data()))
            self.frame += 1

        sim = self.sim
        # intro: VS slam then FIGHT!
        intro = int(1.4 * FPS)
        for i in range(intro):
            t = i / FPS

            def ov(c, t=t):
                if t < 0.9:
                    s = 1.6 - min(1.0, t / 0.15) * 0.6
                    text(c, self.subtitle, W / 2, AY + AS / 2, 84 * s, (1.0, 0.85, 0.2), stroke=12)
                else:
                    s = 1.5 - min(1.0, (t - 0.9) / 0.12) * 0.5
                    text(c, "FIGHT!", W / 2, AY + AS / 2, 150 * s, (1.0, 0.3, 0.3), stroke=16)
            if i == int(0.9 * FPS):
                self.cue("fight")
                self.shake = 18
            self.tick_fx(1 / FPS)
            emit(ov)

        while not sim.done and sim.t < max_seconds:
            if self.hitstop > 0:
                self.hitstop -= 1
                self.shake *= 0.95
                emit()
                continue
            sim.step()
            for ev in sim.events:
                self.handle(ev)
            for i, f in enumerate(sim.fighters):
                self.trails[i].append(to_screen(f.x, f.y))
            self.tick_fx(DT)
            emit()

        # KO + winner card
        win = sim.fighters[sim.winner] if sim.winner is not None else None
        outro = int(3.2 * FPS)
        for i in range(outro):
            t = i / FPS
            if i == int(0.9 * FPS):
                self.cue("win")

            def ov(c, t=t):
                if t < 1.0:
                    s = 1.8 - min(1.0, t / 0.12) * 0.8
                    text(c, "K.O.!", W / 2, AY + AS / 2, 200 * s, (1.0, 0.25, 0.3), stroke=18)
                elif win:
                    a = min(1.0, (t - 1.0) * 4)
                    c.rectangle(0, AY + AS / 2 - 260, W, 520)
                    _rgb(c, (0.03, 0.02, 0.08), 0.8 * a)
                    c.fill()
                    art.draw_fighter(c, win.spec, W / 2, AY + AS / 2 - 80, 120 * (0.8 + 0.2 * a), look=(0, 0.3))
                    text(c, f"{win.spec['name']} WINS!", W / 2, AY + AS / 2 + 110, 96, art._light(win.spec["color"], 0.2),
                         stroke=14, alpha=a)
                    text(c, f"{math.ceil(win.hp)} HP left  -  {sim.t:.1f}s", W / 2, AY + AS / 2 + 195, 40,
                         (1, 1, 1), stroke=7, alpha=a)
                else:
                    text(c, "DRAW!", W / 2, AY + AS / 2, 150, (1, 1, 1), stroke=14)
            self.tick_fx(1 / FPS)
            emit(ov)

        ff.stdin.close()
        ff.wait()
        duration = self.frame / FPS
        if self.sound:
            wav = os.path.join(tmpdir, "a.wav")
            audio.mix(self.cues, duration, wav)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", vid, "-i", wav, "-c:v", "copy", "-c:a", "aac",
                            "-b:a", "192k", "-shortest", "-movflags", "+faststart", out_path], check=True)
        else:
            os.replace(vid, out_path)
        return dict(winner=win.key if win else None, fight_seconds=round(sim.t, 2), video_seconds=round(duration, 2))
