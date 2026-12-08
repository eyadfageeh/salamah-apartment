"""Flag Arena channel branding: logo (800x800) and banner (2560x1440)."""
import math, random
from style import *

CH = os.path.join(SCR, "channels", "flag-arena")
os.makedirs(CH, exist_ok=True)


def beach_ball(d, ow=8):
    """Glossy brand ball: six coloured wedges with sphere shading."""
    S = 3
    D = d * S
    tex = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    dr = ImageDraw.Draw(tex)
    cols = [CORAL, SUN, MINT, SKY, GRAPE, PINK]
    for i, c in enumerate(cols):
        dr.pieslice((0, 0, D - 1, D - 1), -90 + i * 60, -30 + i * 60, fill=tuple(c) + (255,))
    dr.ellipse((D * 0.4, D * 0.4, D * 0.6, D * 0.6), fill=(255, 255, 255, 255))
    yy, xx = np.mgrid[0:D, 0:D]
    c = (D - 1) / 2
    rr = np.sqrt((xx - c) ** 2 + (yy - c) ** 2) / (D / 2)
    shade = np.clip(1.08 - 0.55 * rr ** 2.6, 0.35, 1.1)
    arr = np.asarray(tex).astype(np.float32)
    arr[..., :3] = np.clip(arr[..., :3] * shade[..., None], 0, 255)
    tex = Image.fromarray(arr.astype(np.uint8), "RGBA")
    out = Image.new("RGBA", (D + 2 * ow * S, D + 2 * ow * S), (0, 0, 0, 0))
    ImageDraw.Draw(out).ellipse((0, 0, out.size[0] - 1, out.size[1] - 1), fill=INK + (255,))
    m = Image.new("L", (D, D), 0)
    ImageDraw.Draw(m).ellipse((0, 0, D - 1, D - 1), fill=255)
    out.paste(tex, (ow * S, ow * S), m)
    hl = Image.new("RGBA", out.size, (0, 0, 0, 0))
    o = ow * S
    ImageDraw.Draw(hl).ellipse((o + D * 0.18, o + D * 0.12, o + D * 0.48, o + D * 0.32), fill=(255, 255, 255, 210))
    out = Image.alpha_composite(out, hl.filter(ImageFilter.GaussianBlur(D * 0.03)))
    return pil_to_surf(out.resize((out.size[0] // S, out.size[1] // S), Image.LANCZOS))


def logo(size=800):
    f = pygame.Surface((size, size))
    sb = pygame.transform.rotate(sunburst_layer((90, 180, 255), (115, 198, 255), rays=16, size=1800), 4)
    f.blit(sb, sb.get_rect(center=(size / 2, size / 2)))
    g = radial_glow(380, (255, 255, 255), 120)
    f.blit(g, g.get_rect(center=(size / 2, size / 2)))
    cx, cy = size / 2, size / 2 + 20
    ring = rot(candy_ring(230, CORAL, th=44, gap_deg=46, ow=9), 42)   # gap pointing up-right
    f.blit(ring, ring.get_rect(center=(cx, cy)))
    a = math.radians(-42)
    bx, by = cx + 250 * math.cos(a), cy + 250 * math.sin(a)
    bs = burst(150, 98, 12, SUN, ow=9, rot=6)
    f.blit(bs, bs.get_rect(center=(bx, by)))
    for side in (-44, 0, 44):  # speed lines
        nx, ny = -math.sin(a), math.cos(a)
        sx0, sy0 = bx - 120 * math.cos(a) + side * nx, by - 120 * math.sin(a) + side * ny
        ln = 120 - abs(side) * 1.0
        ex, ey = sx0 - ln * math.cos(a), sy0 - ln * math.sin(a)
        pygame.draw.line(f, INK, (sx0, sy0), (ex, ey), 22)
        pygame.draw.line(f, WHITE, (sx0, sy0), (ex, ey), 12)
    ball = beach_ball(190, ow=9)
    ball = rot(pygame.transform.smoothscale(ball, (int(ball.get_width() * 1.1), int(ball.get_height() * 0.92))), 42)
    f.blit(ball, ball.get_rect(center=(bx, by)))
    # two flag balls still inside the ring
    for code, (x, y) in (("sa", (cx - 70, cy + 95)), ("br", (cx + 60, cy + 120))):
        b = glossy_ball(code, 120, ow=7)
        f.blit(b, b.get_rect(center=(x, y)))
    return f


def banner():
    BW, BH = 2560, 1440
    f = pygame.Surface((BW, BH))
    top, bot = (126, 208, 255), (72, 146, 250)
    for y in range(BH):
        k = y / BH
        pygame.draw.line(f, tuple(int(top[i] * (1 - k) + bot[i] * k) for i in range(3)), (0, y), (BW, y))
    rng = random.Random(5)
    for _ in range(9):
        g = radial_glow(int(rng.uniform(200, 380)), (255, 255, 255), 55)
        f.blit(g, g.get_rect(center=(rng.uniform(0, BW), rng.uniform(0, BH))))
    # decorative rings + flag balls (outside the safe area, visible on TV / desktop)
    for (x, y, R, col, a) in ((180, 300, 330, SUN, 30), (2380, 1150, 360, MINT, 200), (2400, 260, 240, GRAPE, 120),
                              (170, 1180, 260, CORAL, 300)):
        r_ = rot(candy_ring(R, col, th=36, gap_deg=30, ow=8), a)
        f.blit(r_, r_.get_rect(center=(x, y)))
    codes = ["sa", "br", "jp", "eg", "fr", "us", "ma", "de", "kr", "ar", "ae", "mx", "it", "in", "qa", "es"]
    spots = [(420, 560), (330, 860), (560, 1010), (2140, 470), (2260, 760), (2130, 1010), (470, 250), (2150, 1110),
             (660, 300), (1950, 330), (240, 650), (2340, 560), (700, 1180), (1880, 1150), (900, 200), (1700, 230)]
    for code, (x, y) in zip(codes, spots):
        b = glossy_ball(code, rng.randint(90, 130), ow=6)
        f.blit(b, b.get_rect(center=(x, y)))
    # safe area content (1546 x 423 centred)
    lg = pygame.transform.smoothscale(logo(800), (330, 330))
    m = pygame.Surface((330, 330), pygame.SRCALPHA)
    pygame.draw.circle(m, (255, 255, 255, 255), (165, 165), 165)
    lgc = lg.convert_alpha()
    lgc.blit(m, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    pygame.draw.circle(f, INK, (BW // 2 - 560, BH // 2 + 8), 173)
    f.blit(lgc, lgc.get_rect(center=(BW // 2 - 560, BH // 2)))
    t = sticker_text("FLAG ARENA", 210, WHITE, ow=16, shadow=14)
    f.blit(t, t.get_rect(midleft=(BW // 2 - 360, BH // 2 - 70)))
    sub = card(820, 96, 40, INK, ow=0, depth=0, gloss=False).copy()
    st = text_img("Physics battles of world flags", 52, SUN, path=BALOO)
    sub.blit(st, st.get_rect(center=(sub.get_width() / 2, 46)))
    f.blit(sub, sub.get_rect(midleft=(BW // 2 - 340, BH // 2 + 78)))
    ar = sticker_text("ساحة الأعلام  |  معركة جديدة كل يوم", 54, WHITE, path=BALOO, ow=5, shadow=4)
    f.blit(ar, ar.get_rect(midleft=(BW // 2 - 340, BH // 2 + 170)))
    return f


def main():
    lg = logo()
    pygame.image.save(lg, os.path.join(CH, "logo_800.png"))
    # circular preview (how YouTube shows it)
    m = pygame.Surface((800, 800), pygame.SRCALPHA)
    pygame.draw.circle(m, (255, 255, 255, 255), (400, 400), 400)
    c = lg.convert_alpha()
    c.blit(m, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    prev = pygame.Surface((900, 900))
    prev.fill((245, 243, 252))
    prev.blit(c, (50, 50))
    pygame.image.save(prev, os.path.join(SCR, "check", "logo_round_preview.png"))
    bn = banner()
    pygame.image.save(bn, os.path.join(CH, "banner_2560x1440.png"))
    # banner preview with the safe areas marked
    pv = bn.copy()
    ov = pygame.Surface((2560, 1440), pygame.SRCALPHA)
    pygame.draw.rect(ov, (255, 0, 0, 255), ((2560 - 1546) // 2, (1440 - 423) // 2, 1546, 423), 6)
    pygame.draw.rect(ov, (255, 255, 0, 255), (0, (1440 - 423) // 2, 2560, 423), 4)
    pv.blit(ov, (0, 0))
    pygame.image.save(pygame.transform.smoothscale(pv, (1280, 720)), os.path.join(SCR, "check", "banner_preview.png"))
    print("saved")


if __name__ == "__main__":
    main()
