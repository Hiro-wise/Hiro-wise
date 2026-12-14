"""Deterministic 2D ball-fight physics and abilities.

Same seed + same fighters = the same fight, so a fight can be balanced
headlessly and then rendered frame-for-frame identically.

World units: the arena is ARENA x ARENA. Fixed step of 1/60 s.
"""
import math
import random

from .roster import ROSTER, POWER, GLOBAL_DMG

DT = 1.0 / 60.0
ARENA = 780.0
RADIUS = 55.0
SHRINK_START = 40.0      # s: arena walls start closing in
SHRINK_RATE = 14.0       # units/s per wall
SHRINK_MAX = 190.0
OVERTIME = 60.0          # s: damage ramps up after this
TIME_LIMIT = 120.0       # s: decision by HP % after this
HIT_COOLDOWN = 0.35      # s between hits from the same weapon
CLASH_COOLDOWN = 0.18


# ---------------------------------------------------------------- geometry
def _pt_seg_d2(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    t = 0.0 if l2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
    qx, qy = ax + t * dx - px, ay + t * dy - py
    return qx * qx + qy * qy


def _seg_seg_d2(a, b):
    (ax, ay, bx, by), (cx, cy, dx, dy) = a, b
    d1 = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
    d2 = (bx - ax) * (dy - ay) - (by - ay) * (dx - ax)
    d3 = (dx - cx) * (ay - cy) - (dy - cy) * (ax - cx)
    d4 = (dx - cx) * (by - cy) - (dy - cy) * (bx - cx)
    if d1 * d2 < 0 and d3 * d4 < 0:
        return 0.0
    return min(_pt_seg_d2(ax, ay, cx, cy, dx, dy), _pt_seg_d2(bx, by, cx, cy, dx, dy),
               _pt_seg_d2(cx, cy, ax, ay, bx, by), _pt_seg_d2(dx, dy, ax, ay, bx, by))


def _norm(x, y):
    d = math.hypot(x, y) or 1e-9
    return x / d, y / d


# ---------------------------------------------------------------- fighters
class Fighter:
    def __init__(self, sim, idx, key):
        s = ROSTER[key]
        self.sim, self.idx, self.key, self.spec = sim, idx, key, s
        self.r = RADIUS
        self.mass = s["mass"]
        self.hp = self.max_hp = 100.0
        self.speed = s["speed"]
        self.speed_mult = 1.0
        self.weapon = s["weapon"]
        self.wlen = s["wlen"]
        self.dmg = s["dmg"]
        self.spin = s["spin"] * sim.rng.choice((-1, 1))
        self.ang = sim.rng.uniform(0, math.tau)
        self.power = sim.power.get(key, 1.0)
        self.x = self.y = self.vx = self.vy = 0.0
        self.hitcd = self.clashcd = self.chill = 0.0
        self.poison = 0
        self.poison_from = None
        self._ptick = 0.0
        self.hits = 0
        self.aggro = 150.0
        self.timer = 0.0
        self.hurt = 0.0       # render: recently hit
        self.alive = True
        self.callout = None   # render: (text, t)

    @property
    def enemy(self):
        return self.sim.fighters[1 - self.idx]

    def dir_to_enemy(self):
        e = self.enemy
        return _norm(e.x - self.x, e.y - self.y)

    # weapon segment (x0, y0, x1, y1) or None
    def weapon_seg(self):
        if not self.weapon:
            return None
        c, s = math.cos(self.ang), math.sin(self.ang)
        r0, r1 = self.r * 0.55, self.r + self.wlen
        return (self.x + c * r0, self.y + s * r0, self.x + c * r1, self.y + s * r1)

    def is_shield(self):
        return False

    def weapon_hit_damage(self):
        return self.dmg

    def on_weapon_hit(self, target):
        pass

    def on_contact(self, other):
        pass

    def on_clash(self, other):
        pass

    def take_mult(self, kind):
        return 1.0

    def update(self, dt):
        pass

    def stat(self):
        return ""

    def call(self, text):
        self.callout = (text, self.sim.t)
        self.sim.emit("ability", self, text=text)


class Kaen(Fighter):
    def on_weapon_hit(self, target):
        self.dmg += 1.0

    def stat(self):
        return f"DMG {self.dmg * self.power * self.sim.global_dmg:.1f}"


class Raiko(Fighter):
    def __init__(self, *a):
        super().__init__(*a)
        self.timer = 2.0

    def on_weapon_hit(self, target):
        sgn = 1 if self.spin > 0 else -1
        self.spin = sgn * min(22.0, abs(self.spin) + 0.8)

    def update(self, dt):
        self.timer -= dt
        if self.timer <= 0:
            self.timer = 3.5
            dx, dy = self.dir_to_enemy()
            self.vx, self.vy = dx * 1050, dy * 1050
            self.call("THUNDER STEP!")

    def stat(self):
        return f"SPIN {abs(self.spin):.1f}"


class Yukina(Fighter):
    def __init__(self, *a):
        super().__init__(*a)
        self.timer = 2.5

    def on_weapon_hit(self, target):
        target.chill = max(target.chill, 1.5)

    def update(self, dt):
        self.timer -= dt
        if self.timer <= 0:
            self.timer = 4.5
            dx, dy = self.dir_to_enemy()
            base = math.atan2(dy, dx)
            for k in (-1, 0, 1):
                a = base + k * 0.26
                self.sim.spawn(Projectile(self, "shard", self.x, self.y, math.cos(a) * 800,
                                          math.sin(a) * 800, 10, 2.5))
            self.call("ICE SHARDS!")

    def stat(self):
        return "CHILL 1.5s"


class Goro(Fighter):
    def __init__(self, *a):
        super().__init__(*a)
        self.aggro = 260.0
        self.timer = 1.5
        self.ccd = 0.0

    def on_contact(self, other):
        if self.ccd > 0:
            return
        self.ccd = 0.3
        self.sim.damage(self, other, self.dmg, "body", (self.x + other.x) / 2, (self.y + other.y) / 2)
        self.dmg += 1.0
        self.speed_mult = min(1.6, self.speed_mult + 0.05)

    def update(self, dt):
        self.ccd -= dt
        self.timer -= dt
        if self.timer <= 0:
            self.timer = 2.5
            dx, dy = self.dir_to_enemy()
            self.vx, self.vy = dx * 950, dy * 950
            self.call("IRON STEP!")

    def stat(self):
        return f"SLAM {self.dmg * self.power * self.sim.global_dmg:.1f}"


class Yomi(Fighter):
    def on_weapon_hit(self, target):
        target.poison += 1
        target.poison_from = self

    def stat(self):
        return f"POISON x{self.enemy.poison}"


class Hoshi(Fighter):
    def __init__(self, *a):
        super().__init__(*a)
        self.aggro = -110.0
        self.timer = 0.8
        self.arrow_hits = 0

    def weapon_hit_damage(self):
        return 0.0

    def volley(self):
        return min(9, 1 + self.arrow_hits // 3)

    def update(self, dt):
        self.timer -= dt
        if self.timer <= 0:
            self.timer = 1.0
            dx, dy = self.dir_to_enemy()
            base = math.atan2(dy, dx)
            n = self.volley()
            self.ang = base
            for k in range(n):
                a = base + (k - (n - 1) / 2) * 0.12
                self.sim.spawn(Projectile(self, "arrow", self.x, self.y, math.cos(a) * 1000,
                                          math.sin(a) * 1000, 8, self.dmg))
            self.sim.emit("shoot", self)

    def stat(self):
        return f"ARROWS {self.volley()}"


class Tetsuo(Fighter):
    def __init__(self, *a):
        super().__init__(*a)
        self.halfw = 45.0
        self.blocks = 0

    def is_shield(self):
        return True

    def weapon_seg(self):
        c, s = math.cos(self.ang), math.sin(self.ang)
        d = self.r + 16
        cx, cy = self.x + c * d, self.y + s * d
        return (cx - s * self.halfw, cy + c * self.halfw, cx + s * self.halfw, cy - c * self.halfw)

    def block(self, grow=True):
        self.blocks += 1
        if grow:  # only blade clashes grow it; otherwise archers are hard-countered
            self.halfw = min(95.0, self.halfw + 4.0)
            self.dmg += 0.5

    def on_clash(self, other):
        self.block()

    def stat(self):
        return f"SHIELD {int(self.halfw * 2)}"


class Kohaku(Fighter):
    def __init__(self, *a):
        super().__init__(*a)
        self.timer = 2.4

    def update(self, dt):
        self.timer -= dt
        if self.timer <= 0:
            self.timer = 3.2
            e = self.enemy
            bx, by = _norm(e.vx, e.vy)
            d = e.r + self.r + 25
            lo, hi = self.sim.inset + self.r, ARENA - self.sim.inset - self.r
            nx = min(hi, max(lo, e.x - bx * d))
            ny = min(hi, max(lo, e.y - by * d))
            self.sim.emit("blink", self, x0=self.x, y0=self.y, x1=nx, y1=ny)
            self.x, self.y = nx, ny
            dx, dy = self.dir_to_enemy()
            self.vx, self.vy = -dx * self.speed, -dy * self.speed
            self.ang = math.atan2(dy, dx)
            self.call("FOX BLINK!")
            self.sim.damage(self, e, 6.0, "blink", e.x - dx * e.r, e.y - dy * e.r)

    def stat(self):
        return f"BLINK {max(0.0, self.timer):.1f}s"


class Ryujin(Fighter):
    def __init__(self, *a):
        super().__init__(*a)
        self.aggro = -60.0
        self.timer = 1.6

    def update(self, dt):
        self.timer -= dt
        if self.timer <= 0:
            self.timer = 3.2
            dx, dy = self.dir_to_enemy()
            self.sim.spawn(Projectile(self, "fire", self.x + dx * self.r, self.y + dy * self.r,
                                      dx * 520, dy * 520, 22, 9.0))
            self.call("DRAGON FLAME!")

    def stat(self):
        return f"FLAME {max(0.0, self.timer):.1f}s"


class Kaizen(Fighter):
    KINDS = {"blade": "BLADE", "arrow": "ARROW", "fire": "FIRE", "poison": "POISON",
             "body": "BODY", "shard": "ICE", "blink": "BLINK"}

    def __init__(self, *a):
        super().__init__(*a)
        self.adapt = {}
        self.wheel = 0.0

    def take_mult(self, kind):
        a = self.adapt.get(kind, 0.0)
        step = 0.02 if kind == "poison" else 0.05
        na = min(0.5, a + step)
        self.adapt[kind] = na
        if int(na * 10) > int(a * 10):
            self.wheel += math.pi / 4
            self.sim.emit("adapt", self, text=f"ADAPTED: {self.KINDS.get(kind, kind.upper())} {int(na * 100)}%")
        return 1.0 - a

    def stat(self):
        if not self.adapt:
            return "ADAPT 0%"
        k = max(self.adapt, key=self.adapt.get)
        return f"{self.KINDS.get(k, k)} -{int(self.adapt[k] * 100)}%"


CLASSES = dict(kaen=Kaen, raiko=Raiko, yukina=Yukina, goro=Goro, yomi=Yomi, hoshi=Hoshi,
               tetsuo=Tetsuo, kohaku=Kohaku, ryujin=Ryujin, kaizen=Kaizen)


class Projectile:
    def __init__(self, owner, kind, x, y, vx, vy, r, dmg):
        self.owner, self.kind = owner, kind
        self.x, self.y, self.vx, self.vy, self.r, self.dmg = x, y, vx, vy, r, dmg
        self.alive = True
        self.age = 0.0


# ---------------------------------------------------------------- simulation
class Sim:
    def __init__(self, a, b, seed=0, power=None, global_dmg=None):
        self.rng = random.Random(seed)
        self.power = power if power is not None else POWER
        self.global_dmg = GLOBAL_DMG if global_dmg is None else global_dmg
        self.t = 0.0
        self.inset = 0.0
        self.events = []
        self.projectiles = []
        self.winner = None
        self.done = False
        self.fighters = [CLASSES[a](self, 0, a), CLASSES[b](self, 1, b)]
        rng = self.rng
        side = seed % 2  # alternate spawn corners for fairness
        spots = [(ARENA * 0.26, ARENA * 0.74), (ARENA * 0.74, ARENA * 0.26)]
        if side:
            spots.reverse()
        for f, (x, y) in zip(self.fighters, spots):
            f.x, f.y = x + rng.uniform(-45, 45), y + rng.uniform(-45, 45)
            a_ = rng.uniform(0, math.tau)
            f.vx, f.vy = math.cos(a_) * f.speed, math.sin(a_) * f.speed

    def emit(self, kind, who=None, **kw):
        kw["kind"] = kind
        kw["who"] = who
        self.events.append(kw)

    def spawn(self, p):
        self.projectiles.append(p)

    def dmg_mult(self):
        m = self.global_dmg
        if self.t > OVERTIME:
            m *= 1.0 + (self.t - OVERTIME) / 15.0
        return m

    def damage(self, src, tgt, amount, kind, x, y):
        if not tgt.alive or self.done:
            return 0.0
        amt = amount * (src.power if src else 1.0) * self.dmg_mult() * tgt.take_mult(kind)
        if amt <= 0:
            return 0.0
        tgt.hp -= amt
        tgt.hurt = 0.25
        self.emit("hit", tgt, src=src, amount=amt, dmg_kind=kind, x=x, y=y)
        return amt

    def _knock(self, src_x, src_y, tgt, power):
        nx, ny = _norm(tgt.x - src_x, tgt.y - src_y)
        k = power / tgt.mass
        tgt.vx += nx * k
        tgt.vy += ny * k

    def step(self):
        if self.done:
            return
        dt = DT
        self.t += dt
        self.events = []
        if self.t > SHRINK_START:
            self.inset = min(SHRINK_MAX, self.inset + SHRINK_RATE * dt)
        lo, hi = self.inset, ARENA - self.inset
        fs = self.fighters

        # --- movement, statuses, abilities
        for f in fs:
            f.hurt = max(0.0, f.hurt - dt)
            f.hitcd -= dt
            f.clashcd -= dt
            chill = 1.0
            if f.chill > 0:
                f.chill -= dt
                chill = 0.55
            if f.poison:
                f._ptick += dt
                if f._ptick >= 0.5:
                    f._ptick = 0.0
                    self.damage(f.poison_from, f, 0.25 * f.poison, "poison", f.x, f.y - f.r)
            f.update(dt)
            # steering toward / away from the enemy
            ex, ey = f.dir_to_enemy()
            f.vx += ex * f.aggro * dt
            f.vy += ey * f.aggro * dt
            sp = math.hypot(f.vx, f.vy) or 1e-6
            target = f.speed * f.speed_mult * chill
            nsp = sp + (target - sp) * (1 - math.exp(-1.6 * dt))
            f.vx *= nsp / sp
            f.vy *= nsp / sp
            f.x += f.vx * dt
            f.y += f.vy * dt
            f.ang += f.spin * (0.5 if chill < 1 else 1.0) * dt
            bounced = False
            if f.x < lo + f.r:
                f.x, f.vx, bounced = lo + f.r, abs(f.vx), True
            elif f.x > hi - f.r:
                f.x, f.vx, bounced = hi - f.r, -abs(f.vx), True
            if f.y < lo + f.r:
                f.y, f.vy, bounced = lo + f.r, abs(f.vy), True
            elif f.y > hi - f.r:
                f.y, f.vy, bounced = hi - f.r, -abs(f.vy), True
            if bounced:
                # small random deflection so fights never loop forever
                a = math.atan2(f.vy, f.vx) + self.rng.uniform(-0.12, 0.12)
                s = math.hypot(f.vx, f.vy)
                f.vx, f.vy = math.cos(a) * s, math.sin(a) * s
                self.emit("wall", f, x=f.x, y=f.y)

        a, b = fs
        # --- body collision (elastic, mass-weighted)
        dx, dy = b.x - a.x, b.y - a.y
        dist = math.hypot(dx, dy) or 1e-6
        if dist < a.r + b.r:
            nx, ny = dx / dist, dy / dist
            ov = a.r + b.r - dist
            tm = a.mass + b.mass
            a.x -= nx * ov * b.mass / tm
            a.y -= ny * ov * b.mass / tm
            b.x += nx * ov * a.mass / tm
            b.y += ny * ov * a.mass / tm
            rv = (b.vx - a.vx) * nx + (b.vy - a.vy) * ny
            if rv < 0:
                j = -2 * rv / (1 / a.mass + 1 / b.mass)
                a.vx -= j * nx / a.mass
                a.vy -= j * ny / a.mass
                b.vx += j * nx / b.mass
                b.vy += j * ny / b.mass
                self.emit("bump", None, x=(a.x + b.x) / 2, y=(a.y + b.y) / 2)
                a.on_contact(b)
                b.on_contact(a)

        # --- weapon vs weapon (clash / block)
        sa, sb = a.weapon_seg(), b.weapon_seg()
        clashed = False
        if sa and sb and a.clashcd <= 0 and b.clashcd <= 0:
            if _seg_seg_d2(sa, sb) < 10 * 10:
                clashed = True
                a.spin, b.spin = -a.spin, -b.spin
                a.clashcd = b.clashcd = CLASH_COOLDOWN
                a.hitcd = max(a.hitcd, 0.12)
                b.hitcd = max(b.hitcd, 0.12)
                self._knock(b.x, b.y, a, 120)
                self._knock(a.x, a.y, b, 120)
                a.on_clash(b)
                b.on_clash(a)
                self.emit("clash", None, x=(sa[2] + sb[2]) / 2, y=(sa[3] + sb[3]) / 2,
                          block=a.is_shield() or b.is_shield())

        # --- weapon vs body
        if not clashed:
            for f, seg in ((a, sa), (b, sb)):
                if not seg or f.hitcd > 0:
                    continue
                e = f.enemy
                if _pt_seg_d2(e.x, e.y, *seg) < e.r * e.r:
                    f.hitcd = HIT_COOLDOWN
                    dmg = f.weapon_hit_damage()
                    kind = "body" if f.is_shield() else "blade"
                    if dmg > 0:
                        self.damage(f, e, dmg, kind, seg[2], seg[3])
                        f.hits += 1
                        f.on_weapon_hit(e)
                    self._knock(f.x, f.y, e, 260 if f.is_shield() else 160)

        # --- projectiles
        for p in self.projectiles:
            if not p.alive:
                continue
            p.age += dt
            e = p.owner.enemy
            if p.kind == "fire":
                # gentle homing
                want = math.atan2(e.y - p.y, e.x - p.x)
                cur = math.atan2(p.vy, p.vx)
                d = (want - cur + math.pi) % math.tau - math.pi
                cur += max(-1.4 * dt, min(1.4 * dt, d))
                s = math.hypot(p.vx, p.vy)
                p.vx, p.vy = math.cos(cur) * s, math.sin(cur) * s
            p.x += p.vx * dt
            p.y += p.vy * dt
            es = e.weapon_seg()
            if es and _pt_seg_d2(p.x, p.y, *es) < (p.r + 6) ** 2:
                if e.is_shield():
                    e.block(grow=False)
                    self.emit("clash", None, x=p.x, y=p.y, block=True)
                    p.alive = False
                elif p.kind != "fire":
                    self.emit("clash", None, x=p.x, y=p.y, block=False)
                    p.alive = False
                else:
                    self._explode(p)
                continue
            if math.hypot(e.x - p.x, e.y - p.y) < e.r + p.r:
                if p.kind == "fire":
                    self._explode(p)
                else:
                    p.alive = False
                    if self.damage(p.owner, e, p.dmg, p.kind, p.x, p.y) > 0:
                        if p.kind == "arrow":
                            p.owner.arrow_hits += 1
                        if p.kind == "shard":
                            e.chill = max(e.chill, 0.8)
                        self._knock(p.x - p.vx, p.y - p.vy, e, 60)
                continue
            if not (lo < p.x < hi and lo < p.y < hi) or p.age > 4.0:
                if p.kind == "fire":
                    self._explode(p)
                p.alive = False
        self.projectiles = [p for p in self.projectiles if p.alive]

        # --- deaths / time limit
        for f in fs:
            if f.hp <= 0 and f.alive:
                f.hp = 0.0
                f.alive = False
        dead = [f for f in fs if not f.alive]
        if dead:
            self.done = True
            alive = [f for f in fs if f.alive]
            self.winner = alive[0].idx if alive else None
            self.emit("ko", dead[0])
        elif self.t >= TIME_LIMIT:
            self.done = True
            if a.hp != b.hp:
                self.winner = 0 if a.hp > b.hp else 1
                self.emit("ko", fs[1 - self.winner])

    def _explode(self, p):
        p.alive = False
        R = 140.0
        e = p.owner.enemy
        self.emit("explode", p.owner, x=p.x, y=p.y, radius=R)
        d = math.hypot(e.x - p.x, e.y - p.y)
        if d < R + e.r:
            falloff = 1.0 - 0.5 * min(1.0, d / (R + e.r))
            self.damage(p.owner, e, p.dmg * falloff, "fire", e.x, e.y)
            self._knock(p.x, p.y, e, 380)


def run_match(a, b, seed, power=None, global_dmg=None):
    """Headless match. Returns (winner_key or None, duration_s, winner_hp)."""
    sim = Sim(a, b, seed, power, global_dmg)
    while not sim.done:
        sim.step()
    if sim.winner is None:
        return None, sim.t, 0.0
    w = sim.fighters[sim.winner]
    return w.key, sim.t, w.hp
