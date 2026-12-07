"""Video 1: physics escape race - 8 Arab countries inside 4 rotating rings."""
import sys, math, random
from common import *

CX, CY = 540, 1010
BALL_R = 27
RINGS = [  # radius, angular speed (rad/s), color
    (205, 1.25, (255, 70, 130)),
    (290, -1.05, (255, 185, 50)),
    (375, 0.9, (60, 225, 255)),
    (460, -0.75, (165, 110, 255)),
]
TH = 14            # ring thickness
GAP_HALF = 46      # half gap length along the arc (px)
G = 1400.0
VMIN = 600.0
VMAX = 1500.0
SUB = 10

COUNTRIES = [  # code, arabic name, trail colour
    ("sa", "السعودية", (40, 215, 120)),
    ("eg", "مصر", (240, 60, 70)),
    ("ae", "الإمارات", (255, 195, 60)),
    ("ma", "المغرب", (255, 115, 60)),
    ("kw", "الكويت", (60, 200, 255)),
    ("qa", "قطر", (225, 90, 170)),
    ("jo", "الأردن", (180, 125, 255)),
    ("iq", "العراق", (245, 245, 245)),
]


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


class Sim:
    def __init__(self, seed):
        self.rng = random.Random(seed)
        rng = self.rng
        self.t = 0.0
        self.th0 = [rng.uniform(-math.pi, math.pi) for _ in RINGS]
        self.cur = 0
        self.done = False
        self.events = []  # (t, kind, data)
        self.breakers = []
        self.balls = []
        R0 = RINGS[0][0] - TH / 2 - BALL_R - 6
        while len(self.balls) < len(COUNTRIES):
            a = rng.uniform(0, 2 * math.pi)
            rr = R0 * math.sqrt(rng.uniform(0, 1))
            x, y = CX + rr * math.cos(a), CY + rr * math.sin(a)
            if all((x - b[0]) ** 2 + (y - b[1]) ** 2 > (2 * BALL_R + 6) ** 2 for b in self.balls):
                sp = rng.uniform(450, 750)
                d = rng.uniform(0, 2 * math.pi)
                self.balls.append([x, y, sp * math.cos(d), sp * math.sin(d)])

    def ring_angle(self, k):
        return self.th0[k] + RINGS[k][1] * self.t

    def step(self, dt):
        rng = self.rng
        self.t += dt
        B = self.balls
        for b in B:
            b[3] += G * dt
            b[0] += b[2] * dt
            b[1] += b[3] * dt
        # ball-ball
        n = len(B)
        for i in range(n):
            bi = B[i]
            for j in range(i + 1, n):
                bj = B[j]
                dx, dy = bj[0] - bi[0], bj[1] - bi[1]
                d2 = dx * dx + dy * dy
                if d2 < (2 * BALL_R) ** 2 and d2 > 1e-6:
                    d = math.sqrt(d2)
                    nx, ny = dx / d, dy / d
                    ov = 2 * BALL_R - d
                    bi[0] -= nx * ov / 2; bi[1] -= ny * ov / 2
                    bj[0] += nx * ov / 2; bj[1] += ny * ov / 2
                    rv = (bj[2] - bi[2]) * nx + (bj[3] - bi[3]) * ny
                    if rv < 0:
                        bi[2] += rv * nx; bi[3] += rv * ny
                        bj[2] -= rv * nx; bj[3] -= rv * ny
                        if -rv > 150:
                            self.events.append((self.t, "bb", (bi[0] + bj[0]) / 2))
        if self.cur >= len(RINGS):
            return
        R, w, _ = RINGS[self.cur]
        theta = self.ring_angle(self.cur)
        alpha = GAP_HALF / R
        Rin = R - TH / 2
        ends = []
        for s in (-1, 1):
            a = theta + s * alpha
            ex, ey = CX + R * math.cos(a), CY + R * math.sin(a)
            ends.append((ex, ey, -w * R * math.sin(a), w * R * math.cos(a)))
        for idx, b in enumerate(B):
            dx, dy = b[0] - CX, b[1] - CY
            d = math.hypot(dx, dy)
            if d - BALL_R > R + TH / 2:
                # escaped through the gap -> ring shatters
                self.events.append((self.t, "break", (self.cur, idx)))
                self.breakers.append(idx)
                self.cur += 1
                if self.cur >= len(RINGS):
                    self.done = True
                    self.winner = idx
                return
            if d + BALL_R < Rin:
                continue
            phi = math.atan2(dy, dx)
            delta = wrap(phi - theta)
            hit = False
            if abs(delta) < alpha:
                for ex, ey, evx, evy in ends:
                    ddx, ddy = b[0] - ex, b[1] - ey
                    dd = math.hypot(ddx, ddy)
                    if dd < BALL_R + TH / 2 and dd > 1e-6:
                        nx, ny = ddx / dd, ddy / dd
                        b[0], b[1] = ex + nx * (BALL_R + TH / 2), ey + ny * (BALL_R + TH / 2)
                        rvx, rvy = b[2] - evx, b[3] - evy
                        vn = rvx * nx + rvy * ny
                        if vn < 0:
                            rvx -= 2 * vn * nx; rvy -= 2 * vn * ny
                            b[2], b[3] = rvx + evx, rvy + evy
                            hit = True
            elif d < R + TH / 2:
                nx, ny = dx / d, dy / d
                target = Rin - BALL_R
                b[0], b[1] = CX + nx * target, CY + ny * target
                vn = b[2] * nx + b[3] * ny
                if vn > 0:
                    b[2] -= 2 * vn * nx; b[3] -= 2 * vn * ny
                    vn2 = b[2] * nx + b[3] * ny
                    if -vn2 < VMIN:
                        b[2] += nx * (-VMIN - vn2); b[3] += ny * (-VMIN - vn2)
                    # small random deflection so orbits never repeat
                    ang = rng.uniform(-0.06, 0.06)
                    c, s = math.cos(ang), math.sin(ang)
                    b[2], b[3] = b[2] * c - b[3] * s, b[2] * s + b[3] * c
                    hit = True
            if hit:
                self.events.append((self.t, "wall", (idx, b[0])))
            sp = math.hypot(b[2], b[3])
            if sp > VMAX:
                b[2] *= VMAX / sp; b[3] *= VMAX / sp


def evaluate(seed, tmax=60):
    s = Sim(seed)
    dt = 1 / (FPS * SUB)
    while not s.done and s.t < tmax:
        s.step(dt)
    if not s.done:
        return None
    times = [e[0] for e in s.events if e[1] == "break"]
    return times, s.breakers


def find_seed():
    best = None
    for seed in range(1, 400):
        r = evaluate(seed)
        if not r:
            continue
        times, br = r
        gaps = [times[0]] + [times[i] - times[i - 1] for i in range(1, len(times))]
        total = times[-1]
        if not (27 <= total <= 38):
            continue
        if min(gaps) < 4.0:
            continue
        distinct = len(set(br))
        score = distinct * 10 - abs(total - 32)
        print("seed", seed, "times", [round(t, 1) for t in times], "breakers", br, "score", score, flush=True)
        if best is None or score > best[0]:
            best = (score, seed)
        if distinct == 4:
            break
    return best[1]


# ------------------------------------------------------------------ rendering assets
def ring_sprite(R, color):
    S = int(2 * (R + 40))
    c = S / 2
    alpha = math.degrees(GAP_HALF / R)
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    box = (c - R, c - R, c + R, c + R)
    d.arc(box, alpha, 360 - alpha, fill=tuple(color) + (255,), width=TH)
    for s in (-1, 1):  # round caps
        a = math.radians(s * alpha)
        ex, ey = c + (R - TH / 2 + 0.5) * math.cos(a), c + (R - TH / 2 + 0.5) * math.sin(a)
        ex, ey = c + R * math.cos(a) - (TH / 2) * math.cos(a) * 0, c + R * math.sin(a)
        d.ellipse((ex - TH / 2, ey - TH / 2, ex + TH / 2, ey + TH / 2), fill=tuple(color) + (255,))
    glow = base.filter(ImageFilter.GaussianBlur(12))
    core = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(core).arc((c - R, c - R, c + R, c + R), alpha + 0.3, 360 - alpha - 0.3,
                             fill=(255, 255, 255, 170), width=4)
    out = Image.alpha_composite(Image.alpha_composite(glow, glow), base)
    out = Image.alpha_composite(out, core.filter(ImageFilter.GaussianBlur(1)))
    return pil_to_surf(out)


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "age", "col", "size")


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else find_seed()
    print("using seed", seed)
    sim = Sim(seed)
    dt = 1 / (FPS * SUB)

    INTRO = 1.8
    SLOWMO = 1.6
    OUTRO = 5.0

    bg = vertical_gradient((18, 10, 40), (4, 4, 12), 0.6)
    ring_spr = [ring_sprite(R, col) for R, _, col in RINGS]
    balls_spr = [flag_circle(c, BALL_R * 2, 3) for c, _, _ in COUNTRIES]
    glow_spr = [glow_dot(BALL_R + 4, col, 14) for _, _, col in COUNTRIES]
    trail_spr = [[glow_dot(max(3, int(BALL_R * (0.85 - i * 0.06))), col, 3) for i in range(12)]
                 for _, _, col in COUNTRIES]
    mini = [flag_circle(c, 72, 3) for c, _, _ in COUNTRIES]

    title = text_img("أي دولة تهرب أول؟", 84, path=KUFI, glow=10, glow_color=(255, 70, 160), shadow=4)
    pick = text_img("اختار دولتك قبل البداية", 54, (255, 230, 120), stroke=3, stroke_color=(30, 10, 40))
    go_txt = text_img("انطلق", 150, (255, 255, 255), path=KUFI, glow=14, glow_color=(255, 200, 60))
    ring_lbl = [text_img(f"الحلقة {i + 1} من {len(RINGS)}", 50, col, glow=6, glow_color=col)
                for i, (_, _, col) in enumerate(RINGS)]
    final_lbl = text_img("الحلقة الأخيرة", 50, RINGS[-1][2], glow=6, glow_color=RINGS[-1][2])
    nums = {k: text_img(str(k), 280, (255, 255, 255), path=INTER, glow=18, glow_color=(255, 80, 160))
            for k in (1, 2, 3)}

    trails = [[] for _ in COUNTRIES]
    particles = []
    tallies = [0] * len(COUNTRIES)
    tally_pop = [-10.0] * len(COUNTRIES)
    banners = []   # (t_video, surf)
    shake_t = -10
    flash_t = -10
    break_seen = 0
    timeline_events = []  # audio events in video time

    w = Writer(os.path.join(OUT, "_v1_video.mp4"))
    frame = 0
    vt = 0.0
    sim_end_vt = None
    winner_flag = None
    rng = random.Random(7)
    confetti = []

    while True:
        vt = frame / FPS
        # ---------------- advance simulation
        if vt >= INTRO:
            if not sim.done:
                ev_before = len(sim.events)
                for _ in range(SUB):
                    sim.step(dt)
                    if sim.done:
                        break
                for e in sim.events[ev_before:]:
                    timeline_events.append((vt, e[1], e[2]))
                if sim.done:
                    sim_end_vt = vt
            elif sim_end_vt is not None and vt < sim_end_vt + SLOWMO:
                for _ in range(SUB // 4):
                    sim.step(dt)
            elif sim_end_vt is not None and vt < sim_end_vt + SLOWMO + OUTRO:
                for _ in range(SUB):
                    sim.step(dt)
            else:
                break

        # new ring breaks -> particles, banner, shake
        breaks = [e for e in sim.events if e[1] == "break"]
        while break_seen < len(breaks):
            _, _, (k, idx) = breaks[break_seen]
            break_seen += 1
            R, wv, col = RINGS[k]
            th = sim.th0[k] + wv * breaks[break_seen - 1][0]
            alpha = GAP_HALF / R
            for i in range(200):
                a = th + alpha + (2 * math.pi - 2 * alpha) * i / 200
                p = Particle()
                p.x, p.y = CX + R * math.cos(a), CY + R * math.sin(a)
                sp = rng.uniform(150, 650)
                p.vx = math.cos(a) * sp - wv * R * math.sin(a) * 0.5 + rng.uniform(-80, 80)
                p.vy = math.sin(a) * sp + wv * R * math.cos(a) * 0.5 + rng.uniform(-200, 50)
                p.life = rng.uniform(0.8, 1.6)
                p.age = 0
                p.col = col if rng.random() < 0.8 else (255, 255, 255)
                p.size = rng.choice((3, 4, 5, 6))
                particles.append(p)
            tallies[idx] += 1
            tally_pop[idx] = vt
            shake_t = vt
            flash_t = vt
            code, name, tcol = COUNTRIES[idx]
            msg = f"{name} كسرت الحلقة {k + 1}" if k < len(RINGS) - 1 else f"{name} هربت"
            banners.append((vt, flag_rect(code, 96, 10, 3), text_img(msg, 60, (255, 255, 255), stroke=4,
                                                                     stroke_color=(20, 10, 30))))
            if k == len(RINGS) - 1:
                winner_flag = idx

        # ---------------- draw
        f = pygame.Surface((W, H))
        f.blit(bg, (0, 0))
        ox = oy = 0
        if vt - shake_t < 0.35:
            amp = 16 * (1 - (vt - shake_t) / 0.35)
            ox, oy = rng.uniform(-amp, amp), rng.uniform(-amp, amp)

        # rings
        for k in range(sim.cur, len(RINGS)):
            ang = sim.ring_angle(k) if vt >= INTRO else sim.th0[k]
            spr = pygame.transform.rotozoom(ring_spr[k], -math.degrees(ang), 1.0)
            # pulse on the active ring
            if k == sim.cur and not sim.done:
                spr.set_alpha(255)
            else:
                spr.set_alpha(150)
            f.blit(spr, spr.get_rect(center=(CX + ox, CY + oy)))

        # particles
        pdt = 1 / FPS if not (sim_end_vt and vt < sim_end_vt + SLOWMO) else 1 / FPS * 0.4
        alive = []
        for p in particles:
            p.age += pdt
            if p.age > p.life:
                continue
            p.vy += 900 * pdt
            p.x += p.vx * pdt
            p.y += p.vy * pdt
            a = 1 - p.age / p.life
            c = tuple(int(v * a + 0 * (1 - a)) for v in p.col)
            pygame.draw.rect(f, c, (p.x + ox - p.size / 2, p.y + oy - p.size / 2, p.size, p.size))
            alive.append(p)
        particles = alive

        # trails + balls
        for i, b in enumerate(sim.balls):
            tr = trails[i]
            tr.insert(0, (b[0], b[1]))
            del tr[12:]
            for j in range(len(tr) - 1, 0, -1):
                s = trail_spr[i][j]
                blit_center(f, s, tr[j][0] + ox, tr[j][1] + oy, alpha=int(110 * (1 - j / 12)))
        for i, b in enumerate(sim.balls):
            if b[1] > H + 100:
                continue
            ga = 150
            sc = 1.0
            if sim.done and i == sim.winner:
                ga = 255
                sc = 1.0 + 0.25 * ease_out_cubic((vt - sim_end_vt) / 0.4)
            blit_center(f, glow_spr[i], b[0] + ox, b[1] + oy, alpha=ga, scale=sc)
            blit_center(f, balls_spr[i], b[0] + ox, b[1] + oy, scale=sc)

        # HUD -----------------------------------------------------------
        blit_center(f, title, W / 2, 175)
        if sim.cur < len(RINGS):
            lbl = final_lbl if sim.cur == len(RINGS) - 1 else ring_lbl[sim.cur]
            pulse = 1 + 0.08 * ease_out_back(1 - clamp((vt - shake_t) / 0.4)) if shake_t > 0 else 1
            blit_center(f, lbl, W / 2, 290, scale=pulse)

        # countdown intro
        if vt < INTRO:
            k = 3 - int(vt / 0.6)
            local = (vt % 0.6) / 0.6
            blit_center(f, nums[k], CX, CY, alpha=255 * (1 - local ** 3), scale=1.5 - 0.5 * ease_out_cubic(local))
            blit_center(f, pick, W / 2, 1590, scale=1 + 0.04 * math.sin(vt * 10))
        elif vt < INTRO + 0.6:
            local = (vt - INTRO) / 0.6
            blit_center(f, go_txt, CX, CY, alpha=255 * (1 - local), scale=0.8 + 0.6 * ease_out_cubic(local))

        # banners
        if banners and not (sim_end_vt and vt > sim_end_vt + SLOWMO):
            t0, fl, tx = banners[-1]
            age = vt - t0
            if age < 2.2:
                sc = ease_out_back(age / 0.35)
                a = 255 * clamp((2.2 - age) / 0.3)
                bw = tx.get_width() + fl.get_width() + 70
                box = rounded_box(bw, 130, 34, (20, 14, 40, 230), (255, 255, 255, 60), 3)
                cy = 1585
                blit_center(f, box, W / 2, cy, alpha=a, scale=sc)
                if sc > 0.6:
                    x_right = W / 2 + bw / 2 * sc - 25
                    blit_center(f, fl, x_right - fl.get_width() / 2, cy, alpha=a, scale=sc)
                    blit_center(f, tx, x_right - fl.get_width() - 20 - tx.get_width() / 2 * sc, cy, alpha=a, scale=sc)

        # tally row
        n = len(COUNTRIES)
        sp = 124
        x0 = W / 2 + sp * (n - 1) / 2
        for i in range(n):
            x = x0 - i * sp  # right-to-left like Arabic reading order
            pop = 1 + 0.35 * (1 - ease_out_cubic((vt - tally_pop[i]) / 0.5)) if vt - tally_pop[i] < 0.5 else 1
            blit_center(f, mini[i], x, 1760, scale=pop)
            num = text_img(str(tallies[i]), 40, (255, 255, 255) if tallies[i] else (120, 120, 150), path=INTER)
            blit_center(f, num, x, 1835, scale=pop)

        # flash
        if vt - flash_t < 0.25:
            fl_s = pygame.Surface((W, H))
            fl_s.fill((255, 255, 255))
            fl_s.set_alpha(int(70 * (1 - (vt - flash_t) / 0.25)))
            f.blit(fl_s, (0, 0))

        # outro -----------------------------------------------------------
        if sim_end_vt is not None and vt >= sim_end_vt + SLOWMO:
            ot = vt - sim_end_vt - SLOWMO
            dark = pygame.Surface((W, H))
            dark.fill((8, 4, 20))
            dark.set_alpha(int(215 * ease_out_cubic(ot / 0.4)))
            f.blit(dark, (0, 0))
            code, name, col = COUNTRIES[winner_flag]
            if not confetti:
                for i in range(160):
                    confetti.append([rng.uniform(0, W), rng.uniform(-900, -20), rng.uniform(-60, 60),
                                     rng.uniform(250, 520), rng.choice([(255, 80, 120), (255, 200, 60),
                                                                         (70, 220, 255), (160, 110, 255),
                                                                         (90, 230, 140)]),
                                     rng.uniform(0, 6.28), rng.uniform(8, 16)])
            for c in confetti:
                c[0] += c[2] / FPS + math.sin(c[5] + ot * 4) * 1.5
                c[1] += c[3] / FPS
                wd = abs(math.cos(c[5] + ot * 6)) * c[6] + 2
                pygame.draw.rect(f, c[4], (c[0], c[1], wd, c[6] * 0.6))
            blit_center(f, emoji_img("🏆", 190), W / 2, 470, scale=ease_out_back(ot / 0.5))
            blit_center(f, text_img("الفائز", 96, (255, 210, 80), path=KUFI, glow=12,
                                    glow_color=(255, 160, 40)), W / 2, 680, scale=ease_out_back((ot - 0.15) / 0.5))
            blit_center(f, flag_rect(code, 560, 30, 6), W / 2, 1000, scale=ease_out_back((ot - 0.3) / 0.6))
            blit_center(f, text_img(name, 130, (255, 255, 255), path=SANS, glow=10, glow_color=col, shadow=4),
                        W / 2, 1330, scale=ease_out_back((ot - 0.5) / 0.5))
            if ot > 1.3:
                a = 255 * clamp((ot - 1.3) / 0.4)
                blit_center(f, text_img("مين تتوقع يفوز الجولة الجاية؟", 58, (255, 255, 255), stroke=3,
                                        stroke_color=(20, 10, 30)), W / 2, 1560, alpha=a)
                blit_center(f, text_img("اكتبها في التعليقات", 58, (255, 230, 120), stroke=3,
                                        stroke_color=(20, 10, 30)), W / 2 + 40, 1660, alpha=a)
                blit_center(f, emoji_img("👇", 70), W / 2 - 270, 1660 + 6 * math.sin(ot * 8), alpha=a)

        w.write(f)
        frame += 1
        if frame % 150 == 0:
            print(f"frame {frame} ({vt:.1f}s)", flush=True)

    w.close()
    dur = frame / FPS
    print("video duration", dur)

    # ---------------- audio
    au = Audio(dur)
    for i in range(3):
        au.add(i * 0.6, bell(note(76), 0.5, 0.6), 0.55)
    au.add(INTRO, bell(note(88), 0.9), 0.6)
    au.add(INTRO - 0.3, whoosh(0.6), 0.5)
    mus = music_loop(dur - INTRO, bpm=124, prog=((57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)),
                     pad_vol=0.12, bass_vol=0.3)
    au.add_music(mus, vol=0.32, start=INTRO, fade_out=2.0)
    melody = [69, 72, 76, 74, 72, 69, 67, 69, 72, 74, 76, 79, 76, 74, 72, 74,
              81, 79, 76, 74, 76, 72, 69, 72, 74, 76, 74, 72, 69, 67, 64, 67]
    mi = 0
    last = -1
    last_bb = -1
    for t, kind, data in timeline_events:
        if kind == "wall" and t - last > 0.085:
            pan = (data[1] - W / 2) / (W / 2) * 0.6
            au.add(t, bell(note(melody[mi % len(melody)]), 0.7), 0.42, pan)
            mi += 1
            last = t
        elif kind == "bb" and t - last_bb > 0.06:
            au.add(t, tick(1600, 0.025), 0.15)
            last_bb = t
        elif kind == "break":
            k = data[0]
            au.add(t, boom(), 0.9)
            au.add(t, chord_stab([60 + k * 2, 64 + k * 2, 67 + k * 2, 72 + k * 2], 1.2), 0.7)
            au.add(t + 0.02, whoosh(0.5), 0.35)
    if sim_end_vt:
        au.add(sim_end_vt + SLOWMO - 0.1, riser(0.2), 0.3)
        au.add(sim_end_vt + SLOWMO, fanfare(72), 0.8)
        au.add(sim_end_vt + SLOWMO + 0.3, chord_stab([60, 64, 67, 72, 76], 2.0), 0.5)
    wav = os.path.join(OUT, "_v1_audio.wav")
    au.save(wav)
    mux(os.path.join(OUT, "_v1_video.mp4"), wav, os.path.join(OUT, "1_سباق_الهروب_فيزياء.mp4"))
    print("done")


if __name__ == "__main__":
    main()
