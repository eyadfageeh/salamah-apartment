"""Bright 'sticker / candy 3D' visual system for the channel."""
import math, functools, random
from common import *

FD = os.path.join(SCR, "fonts")
LALEZAR = os.path.join(FD, "Lalezar_400Regular.ttf")
BALOO = os.path.join(FD, "BalooBhaijaan2_800ExtraBold.ttf")
CAIRO = os.path.join(FD, "Cairo_900Black.ttf")

# brand palette
INK = (30, 26, 72)
WHITE = (255, 255, 255)
SUN = (255, 207, 51)
CORAL = (255, 99, 112)
MINT = (38, 214, 150)
SKY = (64, 170, 255)
GRAPE = (128, 90, 255)
ORANGE = (255, 150, 50)
PINK = (255, 120, 200)
GRAY = (178, 176, 200)


def lighten(c, k):
    return tuple(int(v + (255 - v) * k) for v in c[:3])


def darken(c, k):
    return tuple(int(v * (1 - k)) for v in c[:3])


# ------------------------------------------------------------------ text
@functools.lru_cache(maxsize=2048)
def sticker_text(text, size, fill=WHITE, path=LALEZAR, ow=None, shadow=None, ink=INK, rot=0.0):
    """Text with a thick ink outline and a hard offset drop shadow (cartoon sticker look)."""
    ow = max(3, size // 10) if ow is None else ow
    shadow = max(3, size // 14) if shadow is None else shadow
    S = 2
    f = font(path, size * S)
    tmp = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    bb = tmp.textbbox((0, 0), text, font=f, stroke_width=ow * S)
    pad = 8 * S
    w, h = bb[2] - bb[0] + pad * 2, bb[3] - bb[1] + pad * 2 + shadow * S
    org = (pad - bb[0], pad - bb[1])
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if shadow:
        d.text((org[0], org[1] + shadow * S), text, font=f, fill=ink + (255,), stroke_width=ow * S,
               stroke_fill=ink + (255,))
    d.text(org, text, font=f, fill=tuple(fill) + (255,), stroke_width=ow * S, stroke_fill=ink + (255,))
    im = im.resize((w // S, h // S), Image.LANCZOS)
    if rot:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    return pil_to_surf(im)


@functools.lru_cache(maxsize=2048)
def plain_text(text, size, fill=INK, path=BALOO):
    return text_img(text, size, tuple(fill), path=path)


# ------------------------------------------------------------------ shapes
@functools.lru_cache(maxsize=512)
def card(w, h, r, fill, ow=6, depth=12, ink=INK, gloss=True, rot=0.0, border=0, border_fill=WHITE):
    """Chunky 3D card/button: ink outline, solid 'thickness' underneath, soft top gloss."""
    S = 2
    W_, H_ = (w + ow * 2) * S, (h + ow * 2 + depth) * S
    im = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    o = ow * S
    # thickness / hard shadow
    d.rounded_rectangle((0, depth * S, W_ - 1, H_ - 1), (r + ow) * S, fill=ink + (255,))
    # outline
    d.rounded_rectangle((0, 0, W_ - 1, (h + ow * 2) * S - 1), (r + ow) * S, fill=ink + (255,))
    if border:
        d.rounded_rectangle((o, o, o + w * S - 1, o + h * S - 1), r * S, fill=tuple(border_fill) + (255,))
        b = border * S
        d.rounded_rectangle((o + b, o + b, o + w * S - 1 - b, o + h * S - 1 - b), max(2, r - border) * S,
                            fill=tuple(fill) + (255,))
    else:
        d.rounded_rectangle((o, o, o + w * S - 1, o + h * S - 1), r * S, fill=tuple(fill) + (255,))
    if gloss:
        g = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(g).rounded_rectangle((o + 10 * S, o + 6 * S, o + w * S - 10 * S, o + int(h * 0.42) * S),
                                            int(r * 0.8) * S, fill=(255, 255, 255, 55))
        im = Image.alpha_composite(im, g)
    im = im.resize((W_ // S, H_ // S), Image.LANCZOS)
    if rot:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    return pil_to_surf(im)


@functools.lru_cache(maxsize=256)
def flag_card(code, w, rot=0.0, border=16, ow=7, depth=16, r=28):
    """Flag printed on a white-bordered sticker card."""
    fl = flag_pil(code)
    h = int(w * fl.size[1] / fl.size[0])
    S = 2
    tw, th = w + 2 * border + 2 * ow, h + 2 * border + 2 * ow
    im = Image.new("RGBA", (tw * S, (th + depth) * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, depth * S, tw * S - 1, (th + depth) * S - 1), (r + ow) * S, fill=INK + (255,))
    d.rounded_rectangle((0, 0, tw * S - 1, th * S - 1), (r + ow) * S, fill=INK + (255,))
    d.rounded_rectangle((ow * S, ow * S, (tw - ow) * S - 1, (th - ow) * S - 1), r * S, fill=(255, 255, 255, 255))
    inner = fl.resize((w * S, h * S), Image.LANCZOS)
    m = Image.new("L", inner.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * S - 1, h * S - 1), max(4, r - border) * S, fill=255)
    im.paste(inner, ((ow + border) * S, (ow + border) * S), m)
    # thin ink line around the flag itself
    ImageDraw.Draw(im).rounded_rectangle(((ow + border) * S, (ow + border) * S, (ow + border + w) * S - 1,
                                          (ow + border + h) * S - 1), max(4, r - border) * S,
                                         outline=INK + (90,), width=2 * S)
    im = im.resize((tw, th + depth), Image.LANCZOS)
    if rot:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    return pil_to_surf(im)


@functools.lru_cache(maxsize=256)
def glossy_ball(code, d, ow=5):
    """Flag wrapped on a shiny sphere: rim shading + specular highlight + ink outline."""
    S = 3
    D = d * S
    fl = flag_pil(code)
    side = min(fl.size)
    x0 = (fl.size[0] - side) // 2
    tex = fl.crop((x0, 0, x0 + side, side)).resize((D, D), Image.LANCZOS)
    # sphere shading
    yy, xx = np.mgrid[0:D, 0:D]
    cx = cy = (D - 1) / 2
    rr = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / (D / 2)
    lx, ly = xx - D * 0.36, yy - D * 0.32
    ld = np.sqrt(lx ** 2 + ly ** 2) / D
    shade = np.clip(1.08 - 0.55 * rr ** 2.6 - 0.25 * np.clip(ld - 0.2, 0, 1), 0.35, 1.1)
    arr = np.asarray(tex).astype(np.float32)
    arr[..., :3] = np.clip(arr[..., :3] * shade[..., None], 0, 255)
    tex = Image.fromarray(arr.astype(np.uint8), "RGBA")
    out = Image.new("RGBA", (D + 2 * ow * S, D + 2 * ow * S), (0, 0, 0, 0))
    od = ImageDraw.Draw(out)
    od.ellipse((0, 0, out.size[0] - 1, out.size[1] - 1), fill=INK + (255,))
    m = Image.new("L", (D, D), 0)
    ImageDraw.Draw(m).ellipse((0, 0, D - 1, D - 1), fill=255)
    out.paste(tex, (ow * S, ow * S), m)
    hl = Image.new("RGBA", out.size, (0, 0, 0, 0))
    hd = ImageDraw.Draw(hl)
    o = ow * S
    hd.ellipse((o + D * 0.18, o + D * 0.12, o + D * 0.48, o + D * 0.32), fill=(255, 255, 255, 200))
    hl = hl.filter(ImageFilter.GaussianBlur(D * 0.03))
    out = Image.alpha_composite(out, hl)
    return pil_to_surf(out.resize((out.size[0] // S, out.size[1] // S), Image.LANCZOS))


@functools.lru_cache(maxsize=64)
def burst(r_out, r_in, n, fill=SUN, ow=6, rot=0.0):
    S = 2
    size = int((r_out + ow) * 2 + 4) * S
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    c = size / 2
    pts = []
    for i in range(n * 2):
        a = math.radians(rot) + math.pi * i / n
        r = (r_out if i % 2 == 0 else r_in) * S
        pts.append((c + r * math.cos(a), c + r * math.sin(a)))
    d = ImageDraw.Draw(im)
    d.polygon(pts, fill=INK + (255,))
    # inset fill
    pts2 = []
    for i in range(n * 2):
        a = math.radians(rot) + math.pi * i / n
        r = ((r_out if i % 2 == 0 else r_in) - ow * 1.2) * S
        pts2.append((c + r * math.cos(a), c + r * math.sin(a)))
    d.polygon(pts2, fill=tuple(fill) + (255,))
    return pil_to_surf(im.resize((size // S, size // S), Image.LANCZOS))


@functools.lru_cache(maxsize=32)
def candy_ring(R, color, th=34, gap_deg=24.0, ow=6, stripes=True, scale=1.0):
    """Thick candy tube ring (centreline radius R) with ink outline, highlight and soft shadow.
    Gap centred on angle 0. `scale` renders it bigger for crisp camera zooms."""
    R, th, ow = R * scale, th * scale, ow * scale
    S = 2
    size = int(2 * (R + th + 30 * scale))
    D = size * S
    c = D / 2
    im = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    a0, a1 = gap_deg / 2, 360 - gap_deg / 2

    def arc(img, rad, width, fill, dy=0, a_0=a0, a_1=a1):
        dd = ImageDraw.Draw(img)
        box = (c - rad * S, c - rad * S + dy * S, c + rad * S, c + rad * S + dy * S)
        dd.arc(box, a_0, a_1, fill=fill, width=int(width * S))
        for a in (a_0, a_1):  # round caps
            ar = math.radians(a)
            rm = (rad - width / 2) * S
            ex, ey = c + rm * math.cos(ar), c + rm * math.sin(ar) + dy * S
            rw = width * S / 2
            dd.ellipse((ex - rw, ey - rw, ex + rw, ey + rw), fill=fill)

    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    arc(sh, R + th / 2 + ow, th + 2 * ow, (20, 30, 90, 70), dy=14 * scale)
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(6 * S)))
    arc(im, R + th / 2 + ow, th + 2 * ow, INK + (255,))
    arc(im, R + th / 2, th, tuple(color) + (255,))
    # shading: darker outer band
    sd = Image.new("RGBA", im.size, (0, 0, 0, 0))
    arc(sd, R + th / 2, th * 0.32, darken(color, 0.2) + (255,), a_0=a0 + 1.5, a_1=a1 - 1.5)
    im = Image.alpha_composite(im, sd)
    # highlight line
    hl = Image.new("RGBA", im.size, (0, 0, 0, 0))
    arc(hl, R - th * 0.08, th * 0.2, (255, 255, 255, 170), a_0=a0 + 3, a_1=a1 - 3)
    im = Image.alpha_composite(im, hl.filter(ImageFilter.GaussianBlur(1.5 * S)))
    return pil_to_surf(im.resize((size, size), Image.LANCZOS))


# ------------------------------------------------------------------ backgrounds
@functools.lru_cache(maxsize=16)
def bright_bg(top, bottom, dots=True, blobs=True, seed=1):
    y = np.linspace(0, 1, H)[:, None, None]
    img = (np.array(top)[None, None, :] * (1 - y) + np.array(bottom)[None, None, :] * y)
    img = np.broadcast_to(img, (H, W, 3)).astype(np.float32).copy()
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    if blobs:
        rng = np.random.default_rng(seed)
        bl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bl)
        for _ in range(7):
            x, yy = rng.uniform(-100, W + 100), rng.uniform(0, H)
            r = rng.uniform(160, 340)
            bd.ellipse((x - r, yy - r * 0.6, x + r, yy + r * 0.6), fill=(255, 255, 255, 60))
        im = Image.alpha_composite(im, bl.filter(ImageFilter.GaussianBlur(50)))
    if dots:
        dl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dd = ImageDraw.Draw(dl)
        for j in range(0, H + 60, 60):
            for i in range(0, W + 60, 60):
                x = i + (30 if (j // 60) % 2 else 0)
                dd.ellipse((x - 4, j - 4, x + 4, j + 4), fill=(255, 255, 255, 38))
        im = Image.alpha_composite(im, dl)
    return pil_to_surf(im).convert()


@functools.lru_cache(maxsize=8)
def sunburst_layer(c1, c2, rays=18, size=2300):
    im = Image.new("RGB", (size, size), tuple(c1))
    d = ImageDraw.Draw(im)
    c = size / 2
    for i in range(rays):
        a0 = 2 * math.pi * i / rays
        a1 = a0 + math.pi / rays
        d.polygon([(c, c), (c + size * math.cos(a0), c + size * math.sin(a0)),
                   (c + size * math.cos(a1), c + size * math.sin(a1))], fill=tuple(c2))
    return pil_to_surf(im).convert()


@functools.lru_cache(maxsize=8)
def radial_glow(r, color, alpha=150):
    size = r * 2
    yy, xx = np.mgrid[0:size, 0:size]
    d = np.sqrt((xx - r) ** 2 + (yy - r) ** 2) / r
    a = np.clip(1 - d, 0, 1) ** 1.6 * alpha
    arr = np.zeros((size, size, 4), np.uint8)
    arr[..., :3] = color
    arr[..., 3] = a.astype(np.uint8)
    return pil_to_surf(Image.fromarray(arr, "RGBA"))


def sunburst_bg(c1, c2, angle, cx=W / 2, cy=700, glow=(255, 255, 255)):
    f = pygame.Surface((W, H))
    layer = pygame.transform.rotate(sunburst_layer(c1, c2), angle)
    f.blit(layer, layer.get_rect(center=(cx, cy)))
    g = radial_glow(620, glow, 120)
    f.blit(g, g.get_rect(center=(cx, cy)))
    return f


def rot(surf, deg):
    return pygame.transform.rotozoom(surf, deg, 1.0)


# ------------------------------------------------------------------ dynamic pieces
@functools.lru_cache(maxsize=64)
def _bar_src(h, color, r):
    return card(240, h, r, color, ow=6, depth=10)


def bar3(w, h, color, r=28):
    """Fast variable-width 3D bar: slice a cached card into caps + stretched middle."""
    src = _bar_src(h, color, r)
    sw, sh = src.get_size()
    cap = r + 10
    w = max(int(w), 2 * cap + 2)
    out = pygame.Surface((w, sh), pygame.SRCALPHA)
    out.blit(src, (0, 0), (0, 0, cap, sh))
    mid = src.subsurface((cap, 0, 4, sh))
    out.blit(pygame.transform.scale(mid, (w - 2 * cap, sh)), (cap, 0))
    out.blit(src, (w - cap, 0), (sw - cap, 0, cap, sh))
    return out


def pie_badge(frac, color, d=140, num=None):
    """Circular countdown badge: white disc, coloured wedge shrinking clockwise, number on top."""
    S = 2
    D = d * S
    im = Image.new("RGBA", (D, D + 10 * S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    dr.ellipse((0, 10 * S, D - 1, D - 1 + 10 * S), fill=INK + (255,))
    dr.ellipse((0, 0, D - 1, D - 1), fill=INK + (255,))
    o = 6 * S
    dr.ellipse((o, o, D - 1 - o, D - 1 - o), fill=(255, 255, 255, 255))
    if frac > 0:
        o2 = 16 * S
        dr.pieslice((o2, o2, D - 1 - o2, D - 1 - o2), -90, -90 + 360 * frac, fill=tuple(color) + (255,))
    o3 = int(D * 0.27)
    dr.ellipse((o3, o3, D - 1 - o3, D - 1 - o3), fill=(255, 255, 255, 255))
    surf = pil_to_surf(im.resize((d, d + 10), Image.LANCZOS))
    if num is not None:
        t = text_img(str(num), int(d * 0.36), INK, path=CAIRO)
        surf.blit(t, t.get_rect(center=(d / 2, d / 2 - 2)))
    return surf


def iris(dst, src, center, radius, ring=14):
    """Reveal `src` inside a growing circle (iris wipe) with an ink edge."""
    if radius <= 0:
        return
    m = pygame.Surface((W, H), pygame.SRCALPHA)
    m.fill((0, 0, 0, 0))
    pygame.draw.circle(m, (255, 255, 255, 255), (int(center[0]), int(center[1])), int(radius))
    o = src.convert_alpha()
    o.blit(m, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    dst.blit(o, (0, 0))
    if ring and radius < 2300:
        pygame.draw.circle(dst, INK, (int(center[0]), int(center[1])), int(radius) + ring // 2, ring)


class Confetti:
    COLS = [CORAL, SUN, MINT, SKY, GRAPE, PINK, ORANGE]

    def __init__(self, n, rng, x0=0, x1=W, y0=-900, y1=-20):
        self.p = [[rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(-80, 80), rng.uniform(300, 650),
                   rng.choice(self.COLS), rng.uniform(0, 6.28), rng.uniform(4, 9), rng.uniform(14, 24)]
                  for _ in range(n)]

    def burst(self, rng, x, y, n=40):
        for _ in range(n):
            a = rng.uniform(0, 2 * math.pi)
            sp = rng.uniform(400, 1100)
            self.p.append([x, y, math.cos(a) * sp, math.sin(a) * sp - 400, rng.choice(self.COLS),
                           rng.uniform(0, 6.28), rng.uniform(5, 10), rng.uniform(14, 22)])

    def draw(self, f, dt):
        for c in self.p:
            c[3] += 900 * dt * (0.35 if c[3] > 300 else 1)
            c[2] *= 0.99
            c[0] += c[2] * dt
            c[1] += c[3] * dt
            c[5] += c[6] * dt
            w, h = c[7], c[7] * 0.55
            ca, sa = math.cos(c[5]), math.sin(c[5])
            sx = abs(math.cos(c[5] * 1.7)) * 0.8 + 0.2
            pts = [(c[0] + (dx * sx) * ca - dy * sa, c[1] + (dx * sx) * sa + dy * ca)
                   for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
            if -50 < c[1] < H + 50:
                pygame.draw.polygon(f, c[4], pts)
                pygame.draw.polygon(f, INK, pts, 3)


def drift_blobs(f, t, seed=5, n=6, alpha=55):
    """Slow drifting soft white clouds for a living background."""
    rng = random.Random(seed)
    for i in range(n):
        r = rng.uniform(160, 300)
        y = rng.uniform(100, H - 100)
        sp = rng.uniform(12, 30)
        x = (rng.uniform(0, W) + t * sp) % (W + 2 * r) - r
        g = radial_glow(int(r), (255, 255, 255), alpha)
        f.blit(g, g.get_rect(center=(x, y)))


# ------------------------------------------------------------------ extra sounds
def pop_sfx(f0=900, f1=260, dur=0.09):
    t = np.arange(int(dur * SR)) / SR
    f = f1 + (f0 - f1) * np.exp(-t * 40)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 30) * 0.7


def crash_sfx(dur=0.9, seed=9):
    t = np.arange(int(dur * SR)) / SR
    n = np.random.default_rng(seed).standard_normal(len(t))
    hi = highpass(n, 3000) * np.exp(-t * 7) * 0.5
    sp = np.zeros_like(t)
    rng = np.random.default_rng(seed + 1)
    for _ in range(14):  # glassy tinkles
        t0 = rng.uniform(0, dur * 0.6)
        fr = rng.uniform(2500, 6000)
        i = int(t0 * SR)
        tt = t[: len(t) - i]
        sp[i:] += np.sin(2 * np.pi * fr * tt) * np.exp(-tt * 25) * 0.15
    return hi + sp


def swoosh_sfx(dur=0.35):
    return whoosh(dur, up=True)
