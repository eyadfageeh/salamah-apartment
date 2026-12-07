"""Style frames for the new look (one still per video) + before/after comparisons."""
import math, random, subprocess
from style import *

CHECK = os.path.join(SCR, "check")
os.makedirs(CHECK, exist_ok=True)


def save(surf, name):
    p = os.path.join(CHECK, name)
    pygame.image.save(surf, p)
    return p


# ============================================================ 1. escape race
def still_escape():
    f = bright_bg((120, 205, 255), (70, 140, 250))
    C = (540, 1010)
    rng = random.Random(3)
    # outer rings (zoomed camera: the outer one is partly cut by the frame)
    for R, col, ang in ((500, MINT, 130), (395, SUN, -35)):
        s = rot(candy_ring(R, col), ang)
        f.blit(s, s.get_rect(center=C))
    # inner ring shattering: chunky shards flying outwards
    R0 = 290
    gap_a = -52
    for i in range(16):
        a = math.radians(gap_a + 25 + i * (360 - 50) / 16 + rng.uniform(-6, 6))
        dist = R0 + rng.uniform(-10, 150)
        x, y = C[0] + dist * math.cos(a), C[1] + dist * math.sin(a)
        seg = card(rng.randint(70, 115), 36, 14, CORAL, ow=6, depth=7, gloss=True)
        s = rot(seg, -math.degrees(a) - 90 + rng.uniform(-55, 55))
        f.blit(s, s.get_rect(center=(x, y)))
    for i in range(22):  # small debris
        a = rng.uniform(0, 2 * math.pi)
        dist = R0 + rng.uniform(40, 220)
        x, y = C[0] + dist * math.cos(a), C[1] + dist * math.sin(a)
        r = rng.randint(7, 13)
        pygame.draw.circle(f, INK, (int(x), int(y)), r + 4)
        pygame.draw.circle(f, CORAL if i % 3 else WHITE, (int(x), int(y)), r)
    # balls still inside
    pos = [(470, 1130), (600, 1180), (380, 1010), (700, 1050), (520, 960), (430, 1240), (340, 1130)]
    codes = ["eg", "ae", "ma", "kw", "qa", "jo", "iq"]
    for (x, y), cd in zip(pos, codes):
        f.blit(radial_glow(60, (20, 40, 120), 60), (x - 60, y - 40))
        b = glossy_ball(cd, 104)
        f.blit(b, b.get_rect(center=(x, y)))
    # escaping ball with speed lines + impact burst + squash
    a = math.radians(gap_a)
    bx, by = C[0] + (R0 + 40) * math.cos(a), C[1] + (R0 + 40) * math.sin(a)
    bs = burst(120, 78, 12, SUN, rot=8)
    f.blit(bs, bs.get_rect(center=(bx, by)))
    for k, side in enumerate((-34, 0, 34)):
        nx, ny = -math.sin(a), math.cos(a)
        sx0, sy0 = bx - 80 * math.cos(a) + side * nx, by - 80 * math.sin(a) + side * ny
        ln = 120 - abs(side) * 1.2
        ex, ey = sx0 - ln * math.cos(a), sy0 - ln * math.sin(a)
        pygame.draw.line(f, INK, (sx0, sy0), (ex, ey), 16)
        pygame.draw.line(f, WHITE, (sx0, sy0), (ex, ey), 9)
    ball = glossy_ball("sa", 120)
    ball = pygame.transform.smoothscale(ball, (int(ball.get_width() * 1.12), int(ball.get_height() * 0.9)))
    ball = rot(ball, -math.degrees(a))
    f.blit(ball, ball.get_rect(center=(bx, by)))
    # HUD
    t = sticker_text("أي دولة تهرب أول؟", 128, WHITE, rot=-2)
    f.blit(t, t.get_rect(center=(540, 215)))
    pill = card(330, 78, 39, CORAL, ow=5, depth=8)
    f.blit(pill, pill.get_rect(center=(540, 360)))
    lb = sticker_text("الحلقة 2 من 4", 46, WHITE, path=BALOO, ow=4, shadow=0)
    f.blit(lb, lb.get_rect(center=(540, 356)))
    call = card(420, 96, 30, WHITE, ow=6, depth=10, rot=4)
    f.blit(call, call.get_rect(center=(830, 560)))
    ct = sticker_text("السعودية كسرتها", 50, INK, path=BALOO, ow=0, shadow=0, rot=4)
    f.blit(ct, ct.get_rect(center=(830, 552)))
    return f


# ============================================================ 2. data race
def still_race():
    f = bright_bg((255, 243, 210), (255, 206, 110), seed=4)
    rows = [("eg", "مصر", 37.8, CORAL), ("ma", "المغرب", 18.0, ORANGE), ("sd", "السودان", 16.6, SKY),
            ("dz", "الجزائر", 16.5, MINT), ("iq", "العراق", 11.5, GRAPE), ("ye", "اليمن", 8.2, SUN),
            ("sa", "السعودية", 7.7, (0, 190, 140))]
    TAG_R, TAG_W, MAXL, Y0, ROW = 935, 200, 430, 470, 140
    RIGHT = TAG_R - TAG_W - 4
    ypos = [Y0 + i * ROW for i in range(7)]
    ypos[2] -= 62  # Sudan mid-overtake (climbing over Algeria)
    order = [0, 1, 3, 2, 4, 5, 6]
    for i in order:
        code, name, v, col = rows[i]
        L = int(MAXL * v / 37.8)
        y = ypos[i]
        big = i == 2
        bar = card(L + 30, 88, 28, col, ow=6, depth=10)
        f.blit(bar, bar.get_rect(midright=(RIGHT + 30, y + 5)))
        tag = card(TAG_W, 96, 26, WHITE, ow=6, depth=10, gloss=False)
        f.blit(tag, tag.get_rect(midright=(TAG_R, y + 5)))
        nm = text_img(name, 46, INK, path=BALOO)
        f.blit(nm, nm.get_rect(center=(TAG_R - TAG_W / 2 - 6, y - 2)))
        tip = RIGHT - L
        b = glossy_ball(code, 124 if big else 108)
        f.blit(b, b.get_rect(center=(tip, y)))
        val = sticker_text(f"{v:.1f}", 56, INK, path=CAIRO, ow=0, shadow=0)
        f.blit(val, val.get_rect(midright=(tip - 70, y - 12)))
        un = plain_text("مليون", 30, darken(col, 0.35))
        f.blit(un, un.get_rect(midright=(tip - 72, y + 30)))
    bs = burst(92, 62, 10, SUN, rot=-6)
    sx, sy = RIGHT - int(MAXL * 16.6 / 37.8) - 200, ypos[2] - 30
    f.blit(bs, bs.get_rect(center=(sx - 80, sy - 40)))
    tj = sticker_text("تجاوز", 46, INK, path=LALEZAR, ow=0, shadow=0, rot=-8)
    f.blit(tj, tj.get_rect(center=(sx - 80, sy - 46)))
    # header
    t = sticker_text("أكثر الدول العربية سكانا", 104, WHITE, rot=-1.5)
    f.blit(t, t.get_rect(center=(540, 200)))
    pill = card(300, 70, 35, INK, ow=0, depth=0, gloss=False)
    f.blit(pill, pill.get_rect(center=(540, 330)))
    sub = text_img("بالمليون نسمة", 40, SUN, path=BALOO)
    f.blit(sub, sub.get_rect(center=(540, 326)))
    # year sticker (inside the safe zone, bottom-left)
    yc = card(390, 170, 44, GRAPE, ow=7, depth=14, rot=3)
    f.blit(yc, yc.get_rect(center=(300, 1480)))
    yr = sticker_text("1975", 150, WHITE, path=CAIRO, ow=7, shadow=6, rot=3)
    f.blit(yr, yr.get_rect(center=(300, 1466)))
    # progress
    pygame.draw.rect(f, INK, (540, 1468, 380, 26), border_radius=13)
    pygame.draw.rect(f, CORAL, (540 + 380 * 0.58, 1472, 380 * 0.42 - 4, 18), border_radius=9)
    s1 = plain_text("1952", 34, INK, CAIRO)
    s2 = plain_text("2007", 34, INK, CAIRO)
    f.blit(s1, s1.get_rect(center=(890, 1525)))
    f.blit(s2, s2.get_rect(center=(570, 1525)))
    return f


# ============================================================ 3. quiz
def still_quiz():
    f = sunburst_bg((118, 70, 255), (138, 96, 255), 8, cy=650, glow=(255, 190, 255))
    # top bar: progress + difficulty
    prog = card(250, 74, 37, WHITE, ow=5, depth=8)
    f.blit(prog, prog.get_rect(center=(540, 140)))
    pt = text_img("سؤال 3 من 8", 40, INK, path=BALOO)
    f.blit(pt, pt.get_rect(center=(540, 136)))
    df = card(190, 70, 35, SUN, ow=5, depth=8, rot=-6)
    f.blit(df, df.get_rect(center=(170, 150)))
    dt = sticker_text("متوسط", 40, INK, path=BALOO, ow=0, shadow=0, rot=-6)
    f.blit(dt, dt.get_rect(center=(170, 144)))
    # flag card
    fc = flag_card("kw", 700, rot=-3)
    f.blit(fc, fc.get_rect(center=(540, 600)))
    # timer pie (finished)
    tm = card(130, 130, 65, WHITE, ow=6, depth=10, gloss=False)
    f.blit(tm, tm.get_rect(center=(905, 330)))
    tt = sticker_text("0", 76, CORAL, path=CAIRO, ow=0, shadow=0)
    f.blit(tt, tt.get_rect(center=(905, 322)))
    q = sticker_text("وش هذي الدولة؟", 92, WHITE, rot=1)
    f.blit(q, q.get_rect(center=(540, 1000)))
    # answers 2x2 (kept left of the Shorts button rail)
    opts = [("الإمارات", CORAL), ("الأردن", SKY), ("السودان", SUN), ("الكويت", MINT)]
    pos = [(745, 1170), (300, 1170), (745, 1350), (300, 1350)]
    for i, ((name, col), (x, y)) in enumerate(zip(opts, pos)):
        correct = i == 3
        c = col if correct else (150, 140, 200)
        sc = 1.08 if correct else 1.0
        b = card(400, 140, 36, c, ow=6, depth=12)
        if correct:
            f.blit(radial_glow(300, (255, 255, 160), 170), (x - 300, y - 300))
            b = pygame.transform.smoothscale(b, (int(b.get_width() * sc), int(b.get_height() * sc)))
        else:
            b.set_alpha(200)
        f.blit(b, b.get_rect(center=(x, y + 4)))
        txt = sticker_text(name, 56 if correct else 52, WHITE, path=BALOO, ow=4, shadow=3)
        if not correct:
            txt.set_alpha(210)
        f.blit(txt, txt.get_rect(center=(x, y - 4)))
    cx_, cy_ = 300 - 205, 1350 - 62
    ck = burst(64, 52, 14, SUN, ow=6, rot=5)
    f.blit(ck, ck.get_rect(center=(cx_, cy_)))
    pts = [(cx_ - 24, cy_ + 2), (cx_ - 6, cy_ + 20), (cx_ + 26, cy_ - 18)]
    pygame.draw.lines(f, INK, False, pts, 18)
    pygame.draw.lines(f, WHITE, False, pts, 9)
    # fact
    fa = card(800, 96, 30, WHITE, ow=5, depth=8)
    f.blit(fa, fa.get_rect(center=(520, 1545)))
    ft = text_img("يشبه علم الإمارات لكن الأسود شبه منحرف", 38, INK, path=BALOO)
    f.blit(ft, ft.get_rect(center=(540, 1540)))
    f.blit(emoji_img("💡", 54), (140, 1512))
    return f


def safe_overlay(surf):
    """Debug copy with the YouTube Shorts UI zones shaded."""
    s = surf.copy()
    ov = pygame.Surface((W, H), pygame.SRCALPHA)
    ov.fill((255, 0, 0, 70), (0, 1600, W, 320))       # title / channel / caption
    ov.fill((255, 0, 0, 70), (960, 980, 120, 620))    # like / comment / share rail
    ov.fill((255, 0, 0, 40), (0, 0, W, 90))           # top bar
    s.blit(ov, (0, 0))
    return s


def main():
    outs = []
    for name, fn, old_vid, old_t in (
            ("escape", still_escape, "1_سباق_الهروب_فيزياء.mp4", 13.2),
            ("race", still_race, "2_سباق_البيانات_السكان.mp4", 19.0),
            ("quiz", still_quiz, "3_تحدي_الأعلام.mp4", 13.5)):
        s = fn()
        p_new = save(s, f"new_{name}.png")
        save(safe_overlay(s), f"safe_{name}.png")
        p_old = os.path.join(CHECK, f"old_{name}.png")
        if not os.path.exists(os.path.join(OUT, old_vid)):
            continue  # old dark-style videos not present: skip the before/after board
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(old_t), "-i", os.path.join(OUT, old_vid),
                        "-frames:v", "1", p_old], check=True)
        # before / after board
        board = pygame.Surface((1140, 1080))
        board.fill((245, 243, 252))
        old = pygame.transform.smoothscale(pygame.image.load(p_old), (540, 960))
        new = pygame.transform.smoothscale(s, (540, 960))
        board.blit(old, (20, 100))
        board.blit(new, (580, 100))
        l1 = sticker_text("قبل", 64, GRAY, ow=5, shadow=4)
        l2 = sticker_text("بعد", 64, MINT, ow=5, shadow=4)
        board.blit(l1, l1.get_rect(center=(290, 52)))
        board.blit(l2, l2.get_rect(center=(850, 52)))
        outs.append(save(board, f"compare_{name}.png"))
    print("\n".join(outs))


if __name__ == "__main__":
    main()
