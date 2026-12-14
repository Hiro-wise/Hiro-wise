"""Vector art: anime-styled ball fighters, weapons and projectiles (pycairo)."""
import math

import cairo

INK = (0.07, 0.06, 0.1)


def _rgb(ctx, c, a=1.0):
    ctx.set_source_rgba(c[0], c[1], c[2], a)


def _light(c, k):
    return tuple(min(1.0, x + (1 - x) * k) for x in c)


def _dark(c, k):
    return tuple(x * (1 - k) for x in c)


def _fill_stroke(ctx, fill, lw, outline=INK):
    _rgb(ctx, fill)
    ctx.fill_preserve()
    ctx.set_line_width(lw)
    _rgb(ctx, outline)
    ctx.stroke()


def _poly(ctx, pts):
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.close_path()


# ------------------------------------------------------------------ hair
def draw_hair_back(ctx, spec, R):
    st, hc = spec["hair_style"], spec["hair"]
    lw = R * 0.07
    if st == "long":
        ctx.save()
        ctx.scale(R, R)
        ctx.move_to(-1.05, -0.3)
        ctx.curve_to(-1.25, 0.4, -1.15, 1.0, -0.8, 1.2)
        ctx.line_to(0.8, 1.2)
        ctx.curve_to(1.15, 1.0, 1.25, 0.4, 1.05, -0.3)
        ctx.close_path()
        ctx.restore()
        _fill_stroke(ctx, _dark(hc, 0.08), lw)
    elif st == "twintails":
        for sx in (-1, 1):
            ctx.save()
            ctx.translate(sx * R * 1.08, R * 0.35)
            ctx.rotate(sx * -0.35)
            ctx.scale(R * 0.42, R * 0.85)
            ctx.arc(0, 0, 1, 0, math.tau)
            ctx.restore()
            _fill_stroke(ctx, hc, lw)
            # star tie
            _star(ctx, sx * R * 0.92, -R * 0.35, R * 0.2, spec["color2"], lw * 0.8)
    elif st == "hood":
        ctx.save()
        ctx.scale(R, R)
        ctx.move_to(-1.22, 0.75)
        ctx.curve_to(-1.35, -0.6, -0.6, -1.45, 0.25, -1.55)
        ctx.curve_to(0.45, -1.3, 0.9, -1.0, 1.22, -0.3)
        ctx.curve_to(1.35, 0.2, 1.3, 0.6, 1.2, 0.75)
        ctx.close_path()
        ctx.restore()
        _fill_stroke(ctx, spec["color"], lw)
    elif st == "horns":
        ctx.save()
        ctx.scale(R, R)
        ctx.move_to(-1.0, -0.2)
        ctx.curve_to(-1.2, 0.5, -1.0, 1.0, -0.7, 1.15)
        ctx.line_to(0.7, 1.15)
        ctx.curve_to(1.0, 1.0, 1.2, 0.5, 1.0, -0.2)
        ctx.close_path()
        ctx.restore()
        _fill_stroke(ctx, _dark(hc, 0.15), lw)
        for sx in (-1, 1):
            ctx.save()
            ctx.scale(R, R)
            ctx.move_to(sx * 0.45, -0.85)
            ctx.curve_to(sx * 0.6, -1.4, sx * 1.1, -1.5, sx * 1.25, -1.25)
            ctx.curve_to(sx * 0.95, -1.25, sx * 0.8, -1.05, sx * 0.75, -0.7)
            ctx.close_path()
            ctx.restore()
            _fill_stroke(ctx, (1.0, 0.82, 0.3), lw * 0.8)
    elif st == "foxears":
        for sx in (-1, 1):
            ctx.save()
            ctx.scale(R, R)
            _poly(ctx, [(sx * 0.25, -0.9), (sx * 0.85, -1.55), (sx * 0.95, -0.5)])
            ctx.restore()
            _fill_stroke(ctx, hc, lw)
            ctx.save()
            ctx.scale(R, R)
            _poly(ctx, [(sx * 0.42, -0.9), (sx * 0.8, -1.32), (sx * 0.84, -0.72)])
            ctx.restore()
            _rgb(ctx, (1.0, 0.92, 0.85))
            ctx.fill()


def _star(ctx, x, y, r, col, lw):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
    _poly(ctx, pts)
    _fill_stroke(ctx, col, lw)


def draw_hair_front(ctx, spec, R, wheel=0.0):
    st, hc = spec["hair_style"], spec["hair"]
    lw = R * 0.07

    def cap(pts):
        ctx.save()
        ctx.scale(R, R)
        _poly(ctx, pts)
        ctx.restore()
        _fill_stroke(ctx, hc, lw)
        # shine
        ctx.save()
        ctx.scale(R, R)
        ctx.arc(-0.3, -0.62, 0.22, math.pi * 1.1, math.pi * 1.7)
        ctx.restore()
        ctx.set_line_width(R * 0.08)
        _rgb(ctx, (1, 1, 1), 0.45)
        ctx.stroke()

    def arc_cap(a0=190, a1=350, bang_y=-0.28, teeth=4, depth=0.18, part=False):
        pts = []
        for i in range(25):
            a = math.radians(a0 + (a1 - a0) * i / 24)
            pts.append((math.cos(a) * 1.04, math.sin(a) * 1.04))
        xr = math.cos(math.radians(a1)) * 1.04
        for i in range(teeth * 2 + 1):
            x = xr - 2 * xr * i / (teeth * 2)
            y = bang_y + (depth if i % 2 else 0.0)
            if part and i == teeth:
                y = bang_y - 0.25
            pts.append((x, y))
        return pts

    if st == "spiky":
        pts = []
        n = 7
        for i in range(n * 2 + 1):
            a = math.radians(185 + 170 * i / (n * 2))
            rr = 1.55 if i % 2 else 1.0
            pts.append((math.cos(a) * rr, math.sin(a) * rr - (0.1 if i % 2 else 0)))
        pts += [(0.98, -0.1), (0.6, -0.38), (0.45, -0.05), (0.15, -0.4), (-0.05, -0.02),
                (-0.3, -0.38), (-0.55, -0.06), (-0.7, -0.36), (-0.98, -0.1)]
        cap(pts)
    elif st == "messy":
        pts = []
        n = 6
        for i in range(n * 2 + 1):
            a = math.radians(190 + 165 * i / (n * 2))
            rr = 1.45 if i % 2 else 1.0
            pts.append((math.cos(a + (0.35 if i % 2 else 0)) * rr, math.sin(a + (0.35 if i % 2 else 0)) * rr))
        pts += [(0.97, -0.05), (0.7, -0.3), (0.35, 0.02), (0.1, -0.33), (-0.25, -0.05),
                (-0.5, -0.35), (-0.97, -0.15)]
        cap(pts)
        # headband
        ctx.save()
        ctx.scale(R, R)
        ctx.rectangle(-1.0, -0.5, 2.0, 0.14)
        ctx.restore()
        _fill_stroke(ctx, spec["color2"], lw * 0.7)
    elif st == "long":
        cap(arc_cap(bang_y=-0.3, teeth=3, depth=0.22, part=True))
        # ice hair ornament
        ctx.save()
        ctx.scale(R, R)
        _poly(ctx, [(0.72, -0.75), (0.85, -0.55), (0.72, -0.35), (0.59, -0.55)])
        ctx.restore()
        _fill_stroke(ctx, (0.55, 0.88, 1.0), lw * 0.6)
    elif st == "bald":
        ctx.save()
        ctx.arc(0, 0, R, 0, math.tau)
        ctx.clip()
        ctx.rectangle(-R, -R * 0.62, 2 * R, R * 0.2)
        _rgb(ctx, (0.85, 0.12, 0.12))
        ctx.fill()
        ctx.restore()
        ctx.move_to(-R, -R * 0.62)
        ctx.line_to(R, -R * 0.62)
        ctx.move_to(-R, -R * 0.42)
        ctx.line_to(R, -R * 0.42)
        ctx.set_line_width(lw * 0.6)
        _rgb(ctx, INK)
        ctx.stroke()
        # knot tails
        ctx.save()
        ctx.scale(R, R)
        _poly(ctx, [(0.92, -0.55), (1.35, -0.8), (1.3, -0.55)])
        ctx.restore()
        _fill_stroke(ctx, (0.85, 0.12, 0.12), lw * 0.6)
        ctx.save()
        ctx.scale(R, R)
        _poly(ctx, [(0.92, -0.5), (1.4, -0.35), (1.25, -0.2)])
        ctx.restore()
        _fill_stroke(ctx, (0.85, 0.12, 0.12), lw * 0.6)
    elif st == "hood":
        pts = arc_cap(a0=195, a1=345, bang_y=-0.25, teeth=3, depth=0.25)
        cap(pts)
        ctx.save()
        ctx.scale(R, R)
        ctx.arc(0, 0.05, 1.12, math.radians(170), math.radians(370))
        ctx.restore()
        ctx.set_line_width(R * 0.16)
        _rgb(ctx, _dark(spec["color"], 0.25))
        ctx.stroke()
    elif st == "twintails":
        cap(arc_cap(bang_y=-0.28, teeth=4, depth=0.2))
    elif st == "flattop":
        cap([(-1.0, -0.2), (-0.95, -1.25), (0.95, -1.25), (1.0, -0.2), (0.6, -0.42), (0.2, -0.32),
             (-0.2, -0.42), (-0.6, -0.32)])
    elif st == "foxears":
        cap(arc_cap(bang_y=-0.3, teeth=4, depth=0.24))
    elif st == "horns":
        cap(arc_cap(bang_y=-0.25, teeth=3, depth=0.3, part=True))
    elif st == "wheel":
        cap(arc_cap(bang_y=-0.3, teeth=5, depth=0.16))
        ctx.save()
        ctx.translate(0, -R * 1.55)
        ctx.rotate(wheel)
        ctx.set_line_width(R * 0.08)
        _rgb(ctx, (1.0, 0.82, 0.25))
        ctx.arc(0, 0, R * 0.38, 0, math.tau)
        ctx.stroke()
        for i in range(8):
            a = i * math.pi / 4
            ctx.move_to(math.cos(a) * R * 0.1, math.sin(a) * R * 0.1)
            ctx.line_to(math.cos(a) * R * 0.55, math.sin(a) * R * 0.55)
        ctx.stroke()
        ctx.arc(0, 0, R * 0.1, 0, math.tau)
        ctx.fill()
        ctx.restore()


# ------------------------------------------------------------------ face
def draw_face(ctx, spec, R, look, mood):
    lx, ly = look
    eye_y = R * 0.02
    for sx in (-1, 1):
        ex = sx * R * 0.36
        if mood == "ko":
            ctx.set_line_width(R * 0.1)
            _rgb(ctx, INK)
            d = R * 0.13
            ctx.move_to(ex - d, eye_y - d)
            ctx.line_to(ex + d, eye_y + d)
            ctx.move_to(ex + d, eye_y - d)
            ctx.line_to(ex - d, eye_y + d)
            ctx.stroke()
            continue
        if mood == "hurt":
            ctx.set_line_width(R * 0.1)
            _rgb(ctx, INK)
            d = R * 0.14
            ctx.move_to(ex - sx * d, eye_y - d)
            ctx.line_to(ex + sx * d * 0.6, eye_y)
            ctx.line_to(ex - sx * d, eye_y + d)
            ctx.stroke()
            continue
        ctx.save()
        ctx.translate(ex, eye_y)
        ctx.scale(R * 0.16, R * 0.22)
        ctx.arc(0, 0, 1, 0, math.tau)
        ctx.restore()
        _fill_stroke(ctx, (1, 1, 1), R * 0.05)
        ix, iy = ex + lx * R * 0.05, eye_y + ly * R * 0.06
        ctx.save()
        ctx.translate(ix, iy)
        ctx.scale(R * 0.12, R * 0.17)
        ctx.arc(0, 0, 1, 0, math.tau)
        ctx.restore()
        g = cairo.LinearGradient(0, iy - R * 0.17, 0, iy + R * 0.17)
        g.add_color_stop_rgb(0, *_dark(spec["eye"], 0.45))
        g.add_color_stop_rgb(1, *_light(spec["eye"], 0.25))
        ctx.set_source(g)
        ctx.fill()
        ctx.arc(ix, iy, R * 0.065, 0, math.tau)
        _rgb(ctx, INK)
        ctx.fill()
        ctx.arc(ix - R * 0.04, iy - R * 0.07, R * 0.045, 0, math.tau)
        ctx.arc(ix + R * 0.045, iy + R * 0.06, R * 0.022, 0, math.tau)
        _rgb(ctx, (1, 1, 1))
        ctx.fill()
        # determined brow
        ctx.set_line_width(R * 0.07)
        _rgb(ctx, INK)
        ctx.move_to(ex - sx * R * 0.16, eye_y - R * 0.3)
        ctx.line_to(ex + sx * R * 0.14, eye_y - R * 0.22)
        ctx.stroke()
    # mouth
    ctx.set_line_width(R * 0.06)
    _rgb(ctx, INK)
    my = R * 0.36
    if mood in ("hurt", "ko"):
        ctx.save()
        ctx.translate(0, my)
        ctx.scale(R * 0.1, R * 0.08)
        ctx.arc(0, 0, 1, 0, math.tau)
        ctx.restore()
        _fill_stroke(ctx, (0.45, 0.08, 0.12), R * 0.05)
    else:
        ctx.move_to(-R * 0.12, my - R * 0.02)
        ctx.curve_to(-R * 0.04, my + R * 0.06, R * 0.06, my + R * 0.04, R * 0.12, my - R * 0.04)
        ctx.stroke()
    # blush
    for sx in (-1, 1):
        ctx.save()
        ctx.translate(sx * R * 0.62, R * 0.24)
        ctx.scale(R * 0.13, R * 0.06)
        ctx.arc(0, 0, 1, 0, math.tau)
        ctx.restore()
        _rgb(ctx, (1.0, 0.45, 0.5), 0.45)
        ctx.fill()
    if spec["hair_style"] == "flattop" and mood != "ko":
        # tactical visor
        ctx.save()
        ctx.scale(R, R)
        ctx.move_to(-0.95, -0.2)
        ctx.line_to(0.95, -0.2)
        ctx.line_to(0.85, 0.2)
        ctx.line_to(-0.85, 0.2)
        ctx.close_path()
        ctx.restore()
        _rgb(ctx, spec["color2"], 0.45)
        ctx.fill_preserve()
        ctx.set_line_width(R * 0.05)
        _rgb(ctx, INK)
        ctx.stroke()


def draw_fighter(ctx, spec, x, y, R, look=(0.0, 0.0), mood="ok", wheel=0.0, flash=0.0,
                 chill=False, poison=False):
    ctx.save()
    ctx.translate(x, y)
    draw_hair_back(ctx, spec, R)
    # head / body
    ctx.arc(0, 0, R, 0, math.tau)
    g = cairo.RadialGradient(-R * 0.35, -R * 0.4, R * 0.1, 0, 0, R * 1.05)
    g.add_color_stop_rgb(0, *_light(spec["skin"], 0.4))
    g.add_color_stop_rgb(1, *_dark(spec["skin"], 0.12))
    ctx.set_source(g)
    ctx.fill_preserve()
    ctx.save()
    ctx.clip()
    # outfit collar
    ctx.move_to(-R, R * 0.55)
    ctx.curve_to(-R * 0.4, R * 0.5, -R * 0.2, R * 0.62, 0, R * 0.8)
    ctx.curve_to(R * 0.2, R * 0.62, R * 0.4, R * 0.5, R, R * 0.55)
    ctx.line_to(R, R)
    ctx.line_to(-R, R)
    ctx.close_path()
    _rgb(ctx, spec["color"])
    ctx.fill_preserve()
    ctx.set_line_width(R * 0.05)
    _rgb(ctx, INK)
    ctx.stroke()
    ctx.restore()
    ctx.set_line_width(R * 0.09)
    _rgb(ctx, INK)
    ctx.stroke()
    draw_face(ctx, spec, R, look, mood)
    draw_hair_front(ctx, spec, R, wheel)
    if chill:
        ctx.arc(0, 0, R * 1.08, 0, math.tau)
        _rgb(ctx, (0.6, 0.9, 1.0), 0.35)
        ctx.fill()
    if poison:
        ctx.arc(0, 0, R * 1.02, 0, math.tau)
        _rgb(ctx, (0.3, 1.0, 0.45), 0.18)
        ctx.fill()
    if flash > 0:
        ctx.arc(0, 0, R * 1.02, 0, math.tau)
        _rgb(ctx, (1, 1, 1), min(1.0, flash))
        ctx.fill()
    ctx.restore()


# ------------------------------------------------------------------ weapons
def draw_weapon(ctx, f, sx, sy, scale, glow):
    """Draw fighter f's weapon. sx, sy: screen pos of the ball."""
    w = f.weapon
    if not w:
        return
    R = f.r * scale
    L = f.wlen * scale
    col, col2 = f.spec["color"], f.spec["color2"]
    lw = R * 0.07
    ctx.save()
    ctx.translate(sx, sy)
    ctx.rotate(f.ang)
    if w != "shield":
        ctx.scale(1.0, 1.5)  # chunkier silhouettes read better on a phone
    r0 = R * 0.55
    if w == "katana":
        heat = min(1.0, glow)
        ctx.set_line_width(R * 0.18)
        _rgb(ctx, INK)
        ctx.move_to(r0, 0)
        ctx.line_to(R + 6, 0)
        ctx.stroke()
        ctx.set_line_width(R * 0.11)
        _rgb(ctx, (0.6, 0.1, 0.1))
        ctx.move_to(r0, 0)
        ctx.line_to(R + 6, 0)
        ctx.stroke()
        ctx.save()
        ctx.translate(R + 8, 0)
        ctx.scale(R * 0.08, R * 0.22)
        ctx.arc(0, 0, 1, 0, math.tau)
        ctx.restore()
        _fill_stroke(ctx, (1.0, 0.8, 0.25), lw * 0.7)
        tip = R + L
        if heat > 0:
            ctx.set_line_width(R * 0.45)
            _rgb(ctx, (1.0, 0.45, 0.1), 0.25 * heat)
            ctx.move_to(R + 12, 0)
            ctx.curve_to((R + tip) / 2, -R * 0.08, (R + tip) / 2, -R * 0.1, tip, -R * 0.12)
            ctx.stroke()
        _poly(ctx, [(R + 11, -R * 0.09), (tip * 0.97, -R * 0.16), (tip, -R * 0.1), (tip * 0.97, -R * 0.02),
                    (R + 11, R * 0.09)])
        blade = _light((0.8, 0.85, 0.95), 0.2)
        blade = tuple(b * (1 - heat * 0.5) + c * heat * 0.5 for b, c in zip(blade, (1.0, 0.5, 0.2)))
        _fill_stroke(ctx, blade, lw * 0.8)
        ctx.move_to(R + 14, -R * 0.04)
        ctx.line_to(tip * 0.95, -R * 0.11)
        ctx.set_line_width(R * 0.03)
        _rgb(ctx, (1, 1, 1), 0.9)
        ctx.stroke()
    elif w == "kunai":
        tip = R + L
        ctx.set_line_width(R * 0.13)
        _rgb(ctx, INK)
        ctx.move_to(r0, 0)
        ctx.line_to(R + 10, 0)
        ctx.stroke()
        ctx.arc(r0 - R * 0.02, 0, R * 0.12, 0, math.tau)
        ctx.set_line_width(R * 0.06)
        ctx.stroke()
        _poly(ctx, [(R + 8, 0), (R + 18, -R * 0.22), (tip, 0), (R + 18, R * 0.22)])
        _fill_stroke(ctx, (0.35, 0.38, 0.5), lw * 0.8)
        if glow > 0:
            ctx.set_line_width(R * 0.05)
            _rgb(ctx, col2, min(1, glow))
            _poly(ctx, [(R + 8, 0), (R + 18, -R * 0.22), (tip, 0), (R + 18, R * 0.22)])
            ctx.stroke()
    elif w == "staff":
        tip = R + L
        ctx.set_line_width(R * 0.14)
        _rgb(ctx, INK)
        ctx.move_to(r0, 0)
        ctx.line_to(tip - R * 0.2, 0)
        ctx.stroke()
        ctx.set_line_width(R * 0.07)
        _rgb(ctx, (0.55, 0.36, 0.2))
        ctx.move_to(r0, 0)
        ctx.line_to(tip - R * 0.2, 0)
        ctx.stroke()
        ctx.arc(tip - R * 0.05, 0, R * 0.42, 0, math.tau)
        _rgb(ctx, (0.6, 0.9, 1.0), 0.25)
        ctx.fill()
        _poly(ctx, [(tip - R * 0.3, 0), (tip - R * 0.05, -R * 0.24), (tip + R * 0.25, 0), (tip - R * 0.05, R * 0.24)])
        _fill_stroke(ctx, (0.7, 0.95, 1.0), lw * 0.7)
    elif w == "scythe":
        tip = R + L
        ctx.set_line_width(R * 0.14)
        _rgb(ctx, INK)
        ctx.move_to(r0, 0)
        ctx.line_to(tip, 0)
        ctx.stroke()
        ctx.set_line_width(R * 0.07)
        _rgb(ctx, (0.3, 0.2, 0.35))
        ctx.move_to(r0, 0)
        ctx.line_to(tip, 0)
        ctx.stroke()
        ctx.move_to(tip, -R * 0.05)
        ctx.curve_to(tip - R * 0.1, -R * 0.9, tip - R * 0.9, -R * 1.15, tip - R * 1.4, -R * 0.75)
        ctx.curve_to(tip - R * 0.8, -R * 0.85, tip - R * 0.4, -R * 0.6, tip + R * 0.1, R * 0.05)
        ctx.close_path()
        _fill_stroke(ctx, (0.75, 0.7, 0.85), lw * 0.8)
        ctx.move_to(tip - R * 0.15, -R * 0.4)
        ctx.curve_to(tip - R * 0.4, -R * 0.85, tip - R * 0.9, -R * 0.95, tip - R * 1.25, -R * 0.78)
        ctx.set_line_width(R * 0.06)
        _rgb(ctx, col2, 0.8)
        ctx.stroke()
    elif w == "bow":
        tip = R + L
        ctx.save()
        ctx.translate(R * 0.9, 0)
        ctx.move_to(0, -R * 1.0)
        ctx.curve_to(L * 1.4, -R * 0.7, L * 1.4, R * 0.7, 0, R * 1.0)
        ctx.set_line_width(R * 0.16)
        _rgb(ctx, INK)
        ctx.stroke_preserve()
        ctx.set_line_width(R * 0.09)
        _rgb(ctx, col)
        ctx.stroke()
        ctx.move_to(0, -R * 1.0)
        ctx.line_to(0, R * 1.0)
        ctx.set_line_width(R * 0.03)
        _rgb(ctx, (1, 1, 1), 0.9)
        ctx.stroke()
        _star(ctx, L * 1.05, 0, R * 0.16, col2, lw * 0.6)
        ctx.restore()
    elif w == "shield":
        d = R + 16 * scale
        hw = f.halfw * scale
        ctx.move_to(d - R * 0.12, -hw)
        ctx.curve_to(d + R * 0.28, -hw * 0.5, d + R * 0.28, hw * 0.5, d - R * 0.12, hw)
        ctx.line_to(d - R * 0.3, hw)
        ctx.curve_to(d + R * 0.05, hw * 0.5, d + R * 0.05, -hw * 0.5, d - R * 0.3, -hw)
        ctx.close_path()
        g = cairo.LinearGradient(d - R * 0.3, 0, d + R * 0.3, 0)
        g.add_color_stop_rgb(0, 0.45, 0.5, 0.6)
        g.add_color_stop_rgb(1, 0.85, 0.9, 0.97)
        ctx.set_source(g)
        ctx.fill_preserve()
        ctx.set_line_width(lw)
        _rgb(ctx, INK)
        ctx.stroke()
        ctx.move_to(d + R * 0.12, -hw * 0.7)
        ctx.curve_to(d + R * 0.2, -hw * 0.2, d + R * 0.2, hw * 0.2, d + R * 0.12, hw * 0.7)
        ctx.set_line_width(R * 0.05)
        _rgb(ctx, col2, 0.9)
        ctx.stroke()
    elif w == "fan":
        tip = R + L
        ctx.set_line_width(R * 0.1)
        _rgb(ctx, INK)
        ctx.move_to(r0, 0)
        ctx.line_to(R + 4, 0)
        ctx.stroke()
        ctx.move_to(R + 2, 0)
        ctx.arc(R + 2, 0, tip - R, -0.6, 0.6)
        ctx.close_path()
        _fill_stroke(ctx, (0.98, 0.95, 0.88), lw * 0.7)
        for k in range(-3, 4):
            a = k * 0.18
            ctx.move_to(R + 2, 0)
            ctx.line_to(R + 2 + math.cos(a) * (tip - R), math.sin(a) * (tip - R))
        ctx.set_line_width(R * 0.03)
        _rgb(ctx, (0.85, 0.2, 0.15))
        ctx.stroke()
    elif w == "claw":
        tip = R + L
        for k in (-1, 0, 1):
            ctx.move_to(R * 0.9, k * R * 0.22)
            ctx.curve_to(tip * 0.9, k * R * 0.3, tip, k * R * 0.2 - R * 0.15, tip, k * R * 0.25 - R * 0.25)
            ctx.set_line_width(R * 0.12)
            _rgb(ctx, INK)
            ctx.stroke_preserve()
            ctx.set_line_width(R * 0.06)
            _rgb(ctx, (1.0, 0.85, 0.45))
            ctx.stroke()
    elif w == "hammer":
        tip = R + L
        ctx.set_line_width(R * 0.16)
        _rgb(ctx, INK)
        ctx.move_to(r0, 0)
        ctx.line_to(tip - R * 0.3, 0)
        ctx.stroke()
        ctx.set_line_width(R * 0.08)
        _rgb(ctx, (0.55, 0.4, 0.25))
        ctx.move_to(r0, 0)
        ctx.line_to(tip - R * 0.3, 0)
        ctx.stroke()
        ctx.rectangle(tip - R * 0.55, -R * 0.42, R * 0.6, R * 0.84)
        _fill_stroke(ctx, (0.9, 0.9, 0.95), lw)
        ctx.rectangle(tip - R * 0.55, -R * 0.12, R * 0.6, R * 0.24)
        _rgb(ctx, col2)
        ctx.fill()
    ctx.restore()


def draw_projectile(ctx, p, x, y, scale):
    ang = math.atan2(p.vy, p.vx)
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang)
    s = scale
    if p.kind == "arrow":
        ctx.move_to(-40 * s, 0)
        ctx.line_to(8 * s, 0)
        ctx.set_line_width(5 * s)
        _rgb(ctx, INK)
        ctx.stroke()
        _poly(ctx, [(18 * s, 0), (4 * s, -8 * s), (4 * s, 8 * s)])
        _fill_stroke(ctx, (1.0, 0.85, 0.95), 2.5 * s)
        _poly(ctx, [(-40 * s, 0), (-48 * s, -8 * s), (-30 * s, 0), (-48 * s, 8 * s)])
        _rgb(ctx, p.owner.spec["color"])
        ctx.fill()
    elif p.kind == "shard":
        ctx.arc(0, 0, 18 * s, 0, math.tau)
        _rgb(ctx, (0.6, 0.9, 1.0), 0.25)
        ctx.fill()
        _poly(ctx, [(18 * s, 0), (0, -8 * s), (-14 * s, 0), (0, 8 * s)])
        _fill_stroke(ctx, (0.8, 0.97, 1.0), 2.5 * s)
    elif p.kind == "fire":
        for rr, a, c in ((44, 0.2, (1.0, 0.3, 0.05)), (32, 0.45, (1.0, 0.55, 0.1)), (22, 1.0, (1.0, 0.85, 0.3))):
            ctx.arc(0, 0, rr * s, 0, math.tau)
            _rgb(ctx, c, a)
            ctx.fill()
        ctx.arc(0, 0, 22 * s, 0, math.tau)
        ctx.set_line_width(3 * s)
        _rgb(ctx, INK)
        ctx.stroke()
        # dragon eyes
        for k in (-1, 1):
            ctx.arc(8 * s, k * 7 * s, 3.5 * s, 0, math.tau)
            _rgb(ctx, INK)
            ctx.fill()
    ctx.restore()
