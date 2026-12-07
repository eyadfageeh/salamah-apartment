"""Video 1 - new bright look: escape race with camera moves, slow-mo, squash & stretch."""
import sys, math, random
from multiprocessing import Pool
from style import *

BALL_R = 34
TH, OW = 28, 6
HW = TH / 2 + OW
RINGS = [(230, 1.15, CORAL), (370, -0.95, SUN), (510, 0.8, MINT), (650, -0.65, GRAPE)]
OPEN = 2 * BALL_R + 30
ALPHA = [math.asin((OPEN / 2 + HW) / R) for R, _, _ in RINGS]
G, VMIN, VMAX = 1500.0, 650.0, 1700.0
SUB = 10
DT = 1 / (FPS * SUB)
SCX, SCY = 540, 1010
RS = 1.5  # ring sprite render scale

COUNTRIES = [("sa", "السعودية"), ("eg", "مصر"), ("ae", "الإمارات"), ("ma", "المغرب"),
             ("kw", "الكويت"), ("qa", "قطر"), ("jo", "الأردن"), ("iq", "العراق")]


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


class Sim:
    def __init__(self, seed):
        self.rng = rng = random.Random(seed)
        self.t = 0.0
        self.th0 = [rng.uniform(-math.pi, math.pi) for _ in RINGS]
        self.cur = 0
        self.done = False
        self.winner = None
        self.events = []
        self.breakers = []
        self.balls = []
        Rf = RINGS[0][0] - HW - BALL_R - 4
        tries = 0
        while len(self.balls) < len(COUNTRIES):
            tries += 1
            a = rng.uniform(0, 2 * math.pi)
            rr = Rf * math.sqrt(rng.uniform(0, 1))
            x, y = rr * math.cos(a), rr * math.sin(a)
            if all((x - b[0]) ** 2 + (y - b[1]) ** 2 > (2 * BALL_R + 4) ** 2 for b in self.balls):
                sp = rng.uniform(450, 750)
                d = rng.uniform(0, 2 * math.pi)
                self.balls.append([x, y, sp * math.cos(d), sp * math.sin(d)])
            if tries > 20000:
                raise RuntimeError("placement")

    def ring_angle(self, k, t=None):
        return self.th0[k] + RINGS[k][1] * (self.t if t is None else t)

    def step(self):
        rng = self.rng
        dt = DT
        self.t += dt
        B = self.balls
        for b in B:
            b[3] += G * dt
            b[0] += b[2] * dt
            b[1] += b[3] * dt
        n = len(B)
        for i in range(n):
            bi = B[i]
            for j in range(i + 1, n):
                bj = B[j]
                dx, dy = bj[0] - bi[0], bj[1] - bi[1]
                d2 = dx * dx + dy * dy
                if 1e-6 < d2 < (2 * BALL_R) ** 2:
                    d = math.sqrt(d2)
                    nx, ny = dx / d, dy / d
                    ov = 2 * BALL_R - d
                    bi[0] -= nx * ov / 2; bi[1] -= ny * ov / 2
                    bj[0] += nx * ov / 2; bj[1] += ny * ov / 2
                    rv = (bj[2] - bi[2]) * nx + (bj[3] - bi[3]) * ny
                    if rv < 0:
                        bi[2] += rv * nx; bi[3] += rv * ny
                        bj[2] -= rv * nx; bj[3] -= rv * ny
                        if -rv > 200:
                            self.events.append((self.t, "bb", (i, j)))
        if self.cur >= len(RINGS):
            return
        k = self.cur
        R, w, _ = RINGS[k]
        theta = self.ring_angle(k)
        alpha = ALPHA[k]
        Rin = R - HW
        ends = []
        for s in (-1, 1):
            a = theta + s * alpha
            ends.append((R * math.cos(a), R * math.sin(a), -w * R * math.sin(a), w * R * math.cos(a)))
        for idx, b in enumerate(B):
            d = math.hypot(b[0], b[1])
            if d - BALL_R > R + HW:
                self.events.append((self.t, "break", (k, idx)))
                self.breakers.append(idx)
                self.cur += 1
                if self.cur >= len(RINGS):
                    self.done = True
                    self.winner = idx
                return
            if d + BALL_R < Rin:
                continue
            phi = math.atan2(b[1], b[0])
            delta = wrap(phi - theta)
            hit = None
            if abs(delta) < alpha:
                for ex, ey, evx, evy in ends:
                    ddx, ddy = b[0] - ex, b[1] - ey
                    dd = math.hypot(ddx, ddy)
                    if 1e-6 < dd < BALL_R + HW:
                        nx, ny = ddx / dd, ddy / dd
                        b[0], b[1] = ex + nx * (BALL_R + HW), ey + ny * (BALL_R + HW)
                        rvx, rvy = b[2] - evx, b[3] - evy
                        vn = rvx * nx + rvy * ny
                        if vn < 0:
                            rvx -= 2 * vn * nx; rvy -= 2 * vn * ny
                            b[2], b[3] = rvx + evx, rvy + evy
                            hit = (-nx, -ny)
            elif d < R + HW:
                nx, ny = b[0] / d, b[1] / d
                b[0], b[1] = nx * (Rin - BALL_R), ny * (Rin - BALL_R)
                vn = b[2] * nx + b[3] * ny
                if vn > 0:
                    b[2] -= 2 * vn * nx; b[3] -= 2 * vn * ny
                    vn2 = b[2] * nx + b[3] * ny
                    if -vn2 < VMIN:
                        b[2] += nx * (-VMIN - vn2); b[3] += ny * (-VMIN - vn2)
                    ang = rng.uniform(-0.06, 0.06)
                    c, s_ = math.cos(ang), math.sin(ang)
                    b[2], b[3] = b[2] * c - b[3] * s_, b[2] * s_ + b[3] * c
                    hit = (nx, ny)
            if hit:
                self.events.append((self.t, "wall", (idx, hit[0], hit[1])))
            sp = math.hypot(b[2], b[3])
            if sp > VMAX:
                b[2] *= VMAX / sp; b[3] *= VMAX / sp


def evaluate(seed, tmax=45):
    try:
        s = Sim(seed)
    except RuntimeError:
        return seed, None
    while not s.done and s.t < tmax:
        s.step()
    if not s.done:
        return seed, None
    return seed, ([e[0] for e in s.events if e[1] == "break"], s.breakers)


def find_seed():
    best = None
    with Pool(4) as pool:
        for seed, r in pool.imap_unordered(evaluate, range(1, 600), chunksize=4):
            if not r:
                continue
            times, br = r
            gaps = [times[0]] + [times[i] - times[i - 1] for i in range(1, len(times))]
            total = times[-1]
            if not (22 <= total <= 32) or min(gaps) < 3.5:
                continue
            distinct = len(set(br))
            score = distinct * 10 + min(gaps[-1], 8) - abs(total - 27) * 0.5
            print("seed", seed, [round(t, 1) for t in times], br, round(score, 1), flush=True)
            if best is None or score > best[0]:
                best = (score, seed)
    return best[1]


# ------------------------------------------------------------------ timing helpers
def dip(s, a, b, low, ramp):
    if s < a - ramp or s > b + ramp:
        return 1.0
    if a <= s <= b:
        return low
    k = (a - s) / ramp if s < a else (s - b) / ramp
    k = k * k * (3 - 2 * k)
    return low + (1 - low) * k


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else find_seed()
    print("seed", seed, flush=True)

    # ---------- pass 1: simulate & record every sub-step
    sim = Sim(seed)
    states = [[(b[0], b[1]) for b in sim.balls]]
    curs = [0]
    while True:
        sim.step()
        states.append([(b[0], b[1]) for b in sim.balls])
        curs.append(sim.cur)
        if sim.done and not hasattr(sim, "t_end"):
            sim.t_end = sim.t
        if sim.done and sim.t > sim.t_end + 2.5:
            break
    breaks = [(e[0], e[2][0], e[2][1]) for e in sim.events if e[1] == "break"]
    tb_final = breaks[-1][0]
    winner = sim.winner
    print("breaks", [(round(t, 2), k, COUNTRIES[i][0]) for t, k, i in breaks], flush=True)

    def speed(s):
        v = 1.0
        for tb, _, _ in breaks[:-1]:
            v = min(v, dip(s, tb - 0.3, tb + 0.22, 0.3, 0.15))
        v = min(v, dip(s, tb_final - 0.5, tb_final + 0.35, 0.28, 0.25))
        return v

    def state_at(s):
        i = min(len(states) - 1, int(round(s / DT)))
        return states[i], curs[i]

    INTRO = 1.8
    S_END = tb_final + 0.5
    OUTRO = 5.2
    LOOPF = 0.45

    # ---------- build frame -> sim-time table
    frame_s = []
    t = 0.0
    s = 0.0
    while True:
        if t < INTRO:
            frame_s.append(0.0)
        else:
            frame_s.append(s)
            if s >= S_END:
                break
            s += speed(s) / FPS
        t += 1 / FPS
    play_frames = len(frame_s)
    n_out = int(OUTRO * FPS)
    total_frames = play_frames + n_out
    dur = total_frames / FPS
    print("duration", round(dur, 1), flush=True)
    vt_arr = np.arange(play_frames) / FPS
    s_arr = np.array(frame_s)

    def sim_to_video(ts):
        i = int(np.searchsorted(s_arr, ts))
        i = max(1, min(i, play_frames - 1))
        s0, s1 = s_arr[i - 1], s_arr[i]
        k = 0 if s1 == s0 else (ts - s0) / (s1 - s0)
        return (i - 1 + k) / FPS

    # ---------- assets
    bg = bright_bg((126, 208, 255), (72, 146, 250), seed=2)
    ring_spr = [candy_ring(R, col, th=TH, gap_deg=2 * math.degrees(ALPHA[k]), ow=OW, scale=RS)
                for k, (R, _, col) in enumerate(RINGS)]
    BIGD = 2 * BALL_R * 2
    ball_big = [glossy_ball(c, BIGD, ow=10) for c, _ in COUNTRIES]
    shadow_dot = glow_dot(BALL_R, (20, 30, 100), 8)
    trail_dot = glow_dot(BALL_R, (255, 255, 255), 3)
    pieces = {k: [card(w_, 30, 12, col, ow=5, depth=6) for w_ in (60, 80, 100)] for k, (_, _, col) in enumerate(RINGS)}
    title = sticker_text("أي دولة تهرب أول؟", 124, WHITE)
    pills = []
    for k, (_, _, col) in enumerate(RINGS):
        lbl = "الحلقة الأخيرة" if k == len(RINGS) - 1 else f"الحلقة {k + 1} من {len(RINGS)}"
        txt = sticker_text(lbl, 46, WHITE, path=BALOO, ow=4, shadow=0)
        pc = card(txt.get_width() + 60, 76, 38, col, ow=5, depth=8)
        pc = pc.copy()
        pc.blit(txt, txt.get_rect(center=(pc.get_width() / 2, pc.get_height() / 2 - 8)))
        pills.append(pc)
    nums = {k: sticker_text(str(k), 300, WHITE, path=CAIRO, ow=14, shadow=12) for k in (1, 2, 3)}
    go_s = sticker_text("انطلق!", 190, SUN, ow=14, shadow=12)
    pick = sticker_text("اختار دولتك!", 90, SUN, ow=9, shadow=7)
    star = burst(120, 78, 12, SUN, ow=7)

    def callout(idx, k):
        code, name = COUNTRIES[idx]
        final = k == len(RINGS) - 1
        msg = f"{name} هربت!" if final else f"{name} كسرت الحلقة!"
        txt = text_img(msg, 54, INK, path=BALOO)
        ball = glossy_ball(code, 70, ow=4)
        cw = txt.get_width() + ball.get_width() + 80
        c = card(cw, 104, 34, SUN if final else WHITE, ow=6, depth=10).copy()
        c.blit(ball, ball.get_rect(midright=(cw - 18 + 6, 52 + 6)))
        c.blit(txt, txt.get_rect(midright=(cw - 30 - ball.get_width() + 6, 50 + 6)))
        return rot(c, 3)

    # outro assets
    wcode, wname = COUNTRIES[winner]
    o_title = sticker_text("الفائز", 150, WHITE, ow=12, shadow=10)
    o_flag = flag_card(wcode, 620, rot=-3)
    o_name = sticker_text(wname, 140, WHITE, ow=12, shadow=10)
    cta_t = text_img("توقعك للجولة الجاية؟ اكتبه بالتعليقات", 46, INK, path=BALOO)
    cta = card(cta_t.get_width() + 140, 110, 36, WHITE, ow=6, depth=10).copy()
    cta.blit(cta_t, cta_t.get_rect(center=(cta.get_width() / 2 + 30, 55 + 4)))
    cta.blit(emoji_img("👇", 58), (30, 22))

    # ---------- render
    rng = random.Random(11)
    cam_x = cam_y = 0.0
    cam_z = 1.5
    trails = [[] for _ in COUNTRIES]
    last_hit = {}
    shards = []      # [x, y, vx, vy, ang, vang, surf, life0, born]
    debris = []      # [x, y, vx, vy, r, col, born]
    fx_events = []   # (video_t, kind, data)
    hit_ptr = 0
    wall_events = [e for e in sim.events if e[1] == "wall"]
    break_ptr = 0
    callouts = []    # (vt, surf)
    stars = []       # (vt, wx, wy)
    shake_t = -10.0
    flash_t = -10.0
    pill_pop = 0.0
    confetti = None
    first_frame = None
    w = Writer(os.path.join(OUT, "_v1b.mp4"))
    prev_s = 0.0

    def to_screen(x, y):
        return SCX + (x - cam_x) * cam_z + ox, SCY + (y - cam_y) * cam_z + oy

    for fr in range(total_frames):
        vt = fr / FPS
        s = frame_s[min(fr, play_frames - 1)]
        ds = s - prev_s
        prev_s = s
        balls, cur = state_at(s)

        # new wall hits (for squash)
        while hit_ptr < len(wall_events) and wall_events[hit_ptr][0] <= s:
            e = wall_events[hit_ptr]
            last_hit[e[2][0]] = (e[0], e[2][1], e[2][2])
            hit_ptr += 1
        # new breaks
        while break_ptr < len(breaks) and breaks[break_ptr][0] <= s and fr < play_frames:
            tb, k, idx = breaks[break_ptr]
            break_ptr += 1
            R, wv, col = RINGS[k]
            th = sim.th0[k] + wv * tb
            for i in range(18):
                a = th + ALPHA[k] + (2 * math.pi - 2 * ALPHA[k]) * (i + rng.uniform(0.2, 0.8)) / 18
                sp = rng.uniform(350, 900)
                shards.append([R * math.cos(a), R * math.sin(a),
                               math.cos(a) * sp - wv * R * math.sin(a) * 0.6,
                               math.sin(a) * sp + wv * R * math.cos(a) * 0.6 - 250,
                               rng.uniform(0, 360), rng.uniform(-400, 400), rng.choice(pieces[k]), s])
            for i in range(26):
                a = rng.uniform(0, 2 * math.pi)
                sp = rng.uniform(200, 900)
                debris.append([R * math.cos(a), R * math.sin(a), math.cos(a) * sp, math.sin(a) * sp - 300,
                               rng.uniform(6, 12), col if i % 3 else WHITE, s])
            bx, by = balls[idx]
            stars.append((vt, bx, by))
            callouts.append((vt, callout(idx, k)))
            shake_t = vt
            flash_t = vt
            pill_pop = vt
            fx_events.append((vt, "break", k))

        # ---------- camera
        if fr < play_frames:
            k_act = min(cur, len(RINGS) - 1)
            R_act = RINGS[k_act][0]
            fit = 500 / (R_act + HW + 30)
            tz = min(1.5, max(1.08, fit))
            tx = ty = 0.0
            if fit < 1.08:  # ring bigger than the view: follow the pack, stay inside the arena
                inside = [(x, y) for x, y in balls if math.hypot(x, y) < R_act]
                if inside:
                    mx = sum(p[0] for p in inside) / len(inside)
                    my = sum(p[1] for p in inside) / len(inside)
                    limx = max(0.0, R_act + HW + 40 - 540 / tz)
                    limy = max(0.0, R_act + HW + 40 - 760 / tz)
                    tx = clamp(mx * 0.85, -limx, limx)
                    ty = clamp(my * 0.6, -limy, limy)
            spd = speed(s) if vt >= INTRO else 1
            if s > tb_final - 0.5:
                wx, wy = balls[winner]
                tz, tx, ty = 1.45, wx * 0.85, wy * 0.85
            elif spd < 0.97 and cur < len(RINGS):
                nb = [b for b in breaks if abs(b[0] - s) < 0.6]
                if nb:
                    bx, by = balls[nb[0][2]]
                    tz *= 1.2
                    tx, ty = tx + (bx - tx) * 0.4, ty + (by - ty) * 0.4
            kz = 0.14 if s > tb_final - 0.5 else 0.11
            cam_z += (tz - cam_z) * kz
            cam_x += (tx - cam_x) * kz
            cam_y += (ty - cam_y) * kz
        ox = oy = 0.0
        if vt - shake_t < 0.35:
            amp = 18 * (1 - (vt - shake_t) / 0.35)
            ox, oy = rng.uniform(-amp, amp), rng.uniform(-amp, amp)

        f = pygame.Surface((W, H))
        f.blit(bg, (0, 0))
        drift_blobs(f, vt, seed=3, n=5, alpha=50)

        # rings
        for k in range(cur, len(RINGS)):
            ang = sim.ring_angle(k, s)
            spr = pygame.transform.rotozoom(ring_spr[k], -math.degrees(ang), cam_z / RS)
            f.blit(spr, spr.get_rect(center=to_screen(0, 0)))

        # shards & debris (simulated in sim-time so they slow down in slow-mo)
        alive = []
        for p in shards:
            age = s - p[7]
            if age > 2.0:
                continue
            p[3] += 1600 * ds
            p[0] += p[2] * ds
            p[1] += p[3] * ds
            p[4] += p[5] * ds
            sx, sy = to_screen(p[0], p[1])
            if -150 < sx < W + 150 and -150 < sy < H + 150:
                spr = pygame.transform.rotozoom(p[6], p[4], cam_z)
                f.blit(spr, spr.get_rect(center=(sx, sy)))
            alive.append(p)
        shards = alive
        alive = []
        for d in debris:
            if s - d[6] > 1.6:
                continue
            d[3] += 1400 * ds
            d[0] += d[2] * ds
            d[1] += d[3] * ds
            sx, sy = to_screen(d[0], d[1])
            r = d[4] * cam_z
            pygame.draw.circle(f, INK, (int(sx), int(sy)), int(r + 4))
            pygame.draw.circle(f, d[5], (int(sx), int(sy)), int(r))
            alive.append(d)
        debris = alive

        # balls
        bsz = int(ball_big[0].get_width() * cam_z / 2)
        for i, (x, y) in enumerate(balls):
            sx, sy = to_screen(x, y)
            tr = trails[i]
            if fr < play_frames and vt >= INTRO:
                tr.insert(0, (x, y))
                del tr[7:]
            for j in range(len(tr) - 1, 0, -1):
                tx_, ty_ = to_screen(*tr[j])
                blit_center(f, trail_dot, tx_, ty_, alpha=int(70 * (1 - j / 7)), scale=cam_z * (1 - j * 0.1))
            if sy > H + 200 or sy < -200 or sx < -200 or sx > W + 200:
                continue
            blit_center(f, shadow_dot, sx, sy + 10 * cam_z, alpha=80, scale=cam_z)
            spr = pygame.transform.smoothscale(ball_big[i], (bsz, bsz))
            lh = last_hit.get(i)
            if lh and s - lh[0] < 0.12:
                q = 1 - (s - lh[0]) / 0.12
                a = math.degrees(math.atan2(lh[2], lh[1]))
                r1 = pygame.transform.rotate(spr, a)
                r1 = pygame.transform.smoothscale(r1, (max(2, int(r1.get_width() * (1 - 0.28 * q))),
                                                       max(2, int(r1.get_height() * (1 + 0.16 * q)))))
                spr = pygame.transform.rotate(r1, -a)
            if winner == i and s > tb_final - 0.5:
                blit_center(f, radial_glow(120, (255, 255, 200), 160), sx, sy, scale=cam_z)
            f.blit(spr, spr.get_rect(center=(sx, sy)))

        # break stars (world anchored)
        for st in stars:
            age = vt - st[0]
            if age < 0.8:
                sx, sy = to_screen(st[1], st[2])
                sc = ease_out_back(age / 0.22) * cam_z * 0.9
                a = 255 * clamp((0.8 - age) / 0.3)
                spr = pygame.transform.rotozoom(star, age * 60, max(0.01, sc))
                spr.set_alpha(int(a))
                f.blit(spr, spr.get_rect(center=(sx, sy)), special_flags=0)

        # ---------- HUD
        if fr < play_frames:
            blit_center(f, title, W / 2, 190 + 6 * math.sin(vt * 2.2))
            if cur < len(RINGS):
                pp = 1 + 0.25 * (1 - ease_out_cubic((vt - pill_pop) / 0.35)) if vt - pill_pop < 0.35 else 1
                blit_center(f, pills[cur], W / 2, 330, scale=pp)
            if callouts:
                t0, cs = callouts[-1]
                age = vt - t0
                if age < 1.9:
                    x_in = W / 2 + (1 - ease_out_back(age / 0.3)) * 900
                    x = x_in if age < 1.6 else W / 2 - ease_out_cubic((age - 1.6) / 0.3) * 1100
                    blit_center(f, cs, x, 470)
            if vt < INTRO:
                kk = 3 - int(vt / 0.6)
                lt = (vt % 0.6) / 0.6
                spr = pygame.transform.rotozoom(nums[kk], (-6 if kk % 2 else 6) * (1 - lt),
                                                0.4 + 0.6 * ease_out_back(lt / 0.5))
                f.blit(spr, spr.get_rect(center=(W / 2, SCY)))
                blit_center(f, pick, W / 2, 1460, scale=1 + 0.05 * math.sin(vt * 9))
            elif vt < INTRO + 0.6:
                lt = (vt - INTRO) / 0.6
                blit_center(f, go_s, W / 2, SCY, scale=ease_out_back(lt / 0.35), alpha=255 * clamp((0.6 - (vt - INTRO)) / 0.2))
        if vt - flash_t < 0.18:
            fl = pygame.Surface((W, H))
            fl.fill(WHITE)
            fl.set_alpha(int(110 * (1 - (vt - flash_t) / 0.18)))
            f.blit(fl, (0, 0))

        # ---------- outro (iris wipe into winner screen)
        if fr >= play_frames:
            ot = (fr - play_frames) / FPS
            o = sunburst_bg((255, 186, 40), (255, 206, 84), ot * 12, cy=900, glow=(255, 255, 230))
            if confetti is None:
                confetti = Confetti(120, rng)
            if 0.9 <= ot < 0.9 + 1 / FPS:
                confetti.burst(rng, W / 2, 950, 60)
            confetti.draw(o, 1 / FPS)
            blit_center(o, emoji_img("🏆", 200), W / 2, 330, scale=ease_out_back((ot - 0.25) / 0.4))
            blit_center(o, o_title, W / 2, 560, scale=ease_out_back((ot - 0.4) / 0.4))
            fk = ease_out_back((ot - 0.6) / 0.45)
            if fk > 0.01:
                fs = pygame.transform.smoothscale(o_flag, (max(2, int(o_flag.get_width() * fk)),
                                                           int(o_flag.get_height() * (0.85 + 0.15 * fk))))
                o.blit(fs, fs.get_rect(center=(W / 2, 900)))
            blit_center(o, o_name, W / 2, 1230, scale=ease_out_back((ot - 0.9) / 0.4))
            blit_center(o, cta, W / 2, 1440, scale=ease_out_back((ot - 1.5) / 0.4))
            wx, wy = state_at(S_END)[0][winner]
            wsx, wsy = to_screen(wx, wy)
            rad = 2300 * ease_in_out(ot / 0.5)
            if ot < 0.5:
                iris(f, o, (wsx, wsy), rad)
            else:
                f = o
            # seamless loop: cross-fade back into the very first frame
            if ot > OUTRO - LOOPF:
                ff = first_frame.copy()
                ff.set_alpha(int(255 * ease_in_out((ot - (OUTRO - LOOPF)) / LOOPF)))
                f.blit(ff, (0, 0))
        if fr == 0:
            first_frame = f.copy()
        w.write(f)
        if fr % 150 == 0:
            print("frame", fr, "/", total_frames, flush=True)
    w.close()

    # ---------- audio
    au = Audio(dur)
    for i in range(3):
        au.add(i * 0.6, pop_sfx(), 0.6)
        au.add(i * 0.6, bell(note(79), 0.5, 0.6), 0.45)
    au.add(INTRO, chord_stab([72, 76, 79, 84], 1.0), 0.6)
    au.add(INTRO - 0.25, whoosh(0.5), 0.5)
    slow_windows = []
    for tb, _, _ in breaks[:-1]:
        slow_windows.append((sim_to_video(tb - 0.35), sim_to_video(tb + 0.3)))
    slow_windows.append((sim_to_video(tb_final - 0.6), play_frames / FPS))

    def duck(tt):
        g = np.ones_like(tt)
        for a, b in slow_windows:
            g = np.where((tt > a) & (tt < b), 0.3, g)
        g = np.where(tt > play_frames / FPS, 0.55, g)
        # smooth the gain changes
        k = int(0.08 * SR)
        return np.convolve(g, np.ones(k) / k, mode="same")

    mus = music_loop(dur - INTRO, bpm=128, prog=((60, 64, 67), (57, 60, 64), (53, 57, 60), (55, 59, 62)),
                     four_floor=True, pad_vol=0.14, bass_vol=0.3)
    au.add_music(mus, vol=0.33, start=INTRO, fade_out=1.0, duck=duck)
    melody = [72, 76, 79, 76, 74, 72, 74, 76, 79, 81, 79, 76, 74, 76, 72, 67,
              69, 72, 76, 74, 72, 69, 67, 69, 72, 74, 76, 79, 84, 81, 79, 76]
    mi = 0
    last = -1
    last_bb = -1
    for te, kind, data in sim.events:
        if te > S_END:
            break
        vtt = sim_to_video(te)
        if kind == "wall" and vtt - last > 0.09:
            x = states[min(len(states) - 1, int(te / DT))][data[0]][0]
            au.add(vtt, bell(note(melody[mi % len(melody)]), 0.6), 0.4, clamp(x / 700, -0.6, 0.6))
            mi += 1
            last = vtt
        elif kind == "bb" and vtt - last_bb > 0.07:
            au.add(vtt, pop_sfx(700, 300, 0.05), 0.18)
            last_bb = vtt
        elif kind == "break":
            k = data[0]
            au.add(vtt, boom(1.3), 0.85)
            au.add(vtt, crash_sfx(), 0.6)
            au.add(vtt, chord_stab([60 + 2 * k, 64 + 2 * k, 67 + 2 * k, 72 + 2 * k], 1.3), 0.6)
            au.add(vtt + 0.05, whoosh(0.4), 0.4)
            au.add(vtt + 0.08, pop_sfx(1100, 400), 0.5)
    t_fin = sim_to_video(tb_final)
    au.add(t_fin - 1.4, riser(1.4), 0.45)
    out0 = play_frames / FPS
    au.add(out0 - 0.1, whoosh(0.6), 0.6)
    au.add(out0 + 0.3, fanfare(72), 0.8)
    au.add(out0 + 0.4, pop_sfx(), 0.5)
    au.add(out0 + 0.6, pop_sfx(1000, 300), 0.5)
    au.add(out0 + 0.9, boom(0.8), 0.4)
    au.add(out0 + 0.9, chord_stab([60, 64, 67, 72, 76], 2.0), 0.5)
    au.add(out0 + 1.5, pop_sfx(), 0.5)
    wav = os.path.join(OUT, "_v1b.wav")
    au.save(wav)
    mux(os.path.join(OUT, "_v1b.mp4"), wav, os.path.join(OUT, "1_سباق_الهروب_نسخة2.mp4"))
    print("done", dur)


if __name__ == "__main__":
    main()
