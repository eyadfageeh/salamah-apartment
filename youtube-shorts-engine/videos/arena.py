"""Flag Arena: one rendering pipeline for many physics-Short mechanics.

Mechanics (each a Sim subclass):
  RingEscape  - balls inside rotating rings, first through the gap shatters the ring, last ring wins
  LastInside  - one rotating ring, every ball that falls out is eliminated, last one inside wins
  Battle      - zero-g battle royale, collisions deal damage, arena shrinks, last one alive wins
  Plinko      - marble race down a peg course with funnels, first across the finish line wins
"""
import math, random
from style import *

BALL_R = 34
TH, OW = 28, 6
HW = TH / 2 + OW
SUB = 10
DT = 1 / (FPS * SUB)
RS = 1.5  # ring sprite render scale (crisp zooms)


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def dip(s, a, b, low, ramp):
    if s < a - ramp or s > b + ramp:
        return 1.0
    if a <= s <= b:
        return low
    k = (a - s) / ramp if s < a else (s - b) / ramp
    k = k * k * (3 - 2 * k)
    return low + (1 - low) * k


# =================================================================== base simulation
class Sim:
    G = 1500.0
    VMIN = 650.0
    VMAX = 1700.0
    title = ""
    bg = ((126, 208, 255), (72, 146, 250))
    pick_text = "PICK YOUR FLAG!"
    music = dict(bpm=128, prog=((60, 64, 67), (57, 60, 64), (53, 57, 60), (55, 59, 62)))
    melody = [72, 76, 79, 76, 74, 72, 74, 76, 79, 81, 79, 76, 74, 76, 72, 67,
              69, 72, 76, 74, 72, 69, 67, 69, 72, 74, 76, 79, 84, 81, 79, 76]
    fade_out = 0.0      # seconds an eliminated ball stays visible
    shake_kinds = ("break", "out")
    final_other_gone = False   # final key's `other` is the ball eliminated at that moment

    def __init__(self, teams, seed):
        self.rng = random.Random(seed)
        self.teams = teams
        self.n = len(teams)
        self.r = BALL_R
        self.t = 0.0
        self.balls = []
        self.alive = [True] * self.n
        self.solid = [True] * self.n
        self.events = []
        self.keys = []
        self.done = False
        self.winner = None

    def name(self, i):
        return self.teams[i][1]

    def key(self, kind, idx, label, final=False, slow=False, other=None):
        self.keys.append(dict(t=self.t, kind=kind, idx=idx, label=label, final=final, slow=slow, other=other))
        if final:
            self.done = True
            self.winner = idx

    def place_in_circle(self, Rf, speed=(450, 750)):
        rng = self.rng
        tries = 0
        while len(self.balls) < self.n:
            tries += 1
            if tries > 50000:
                raise RuntimeError("placement")
            a = rng.uniform(0, 2 * math.pi)
            rr = Rf * math.sqrt(rng.uniform(0, 1))
            x, y = rr * math.cos(a), rr * math.sin(a)
            if all((x - b[0]) ** 2 + (y - b[1]) ** 2 > (2 * self.r + 4) ** 2 for b in self.balls):
                sp = rng.uniform(*speed)
                d = rng.uniform(0, 2 * math.pi)
                self.balls.append([x, y, sp * math.cos(d), sp * math.sin(d)])

    def integrate(self, g=None):
        g = self.G if g is None else g
        for b in self.balls:
            b[3] += g * DT
            b[0] += b[2] * DT
            b[1] += b[3] * DT

    def ball_collisions(self, on_hit=None):
        B, r = self.balls, self.r
        for i in range(self.n):
            if not self.solid[i]:
                continue
            bi = B[i]
            for j in range(i + 1, self.n):
                if not self.solid[j]:
                    continue
                bj = B[j]
                dx, dy = bj[0] - bi[0], bj[1] - bi[1]
                d2 = dx * dx + dy * dy
                if 1e-6 < d2 < (2 * r) ** 2:
                    d = math.sqrt(d2)
                    nx, ny = dx / d, dy / d
                    ov = 2 * r - d
                    bi[0] -= nx * ov / 2; bi[1] -= ny * ov / 2
                    bj[0] += nx * ov / 2; bj[1] += ny * ov / 2
                    ai = bi[2] * nx + bi[3] * ny          # i moving toward j
                    aj = -(bj[2] * nx + bj[3] * ny)       # j moving toward i
                    rv = (bj[2] - bi[2]) * nx + (bj[3] - bi[3]) * ny
                    if rv < 0:
                        bi[2] += rv * nx; bi[3] += rv * ny
                        bj[2] -= rv * nx; bj[3] -= rv * ny
                        if -rv > 200:
                            self.events.append((self.t, "bb", (i, j)))
                        if on_hit:
                            on_hit(i, j, ai, aj)

    def cap_speed(self, b):
        sp = math.hypot(b[2], b[3])
        if sp > self.VMAX:
            b[2] *= self.VMAX / sp; b[3] *= self.VMAX / sp

    def ring_contact(self, b, R, w, theta, alpha):
        """Collide ball b with a rotating ring (centreline R, gap half-angle alpha at theta).
        Returns 'out' if the ball fully passed through, a normal (nx, ny) on a bounce, else None."""
        r = self.r
        Rin = R - HW
        d = math.hypot(b[0], b[1])
        if d - r > R + HW:
            return "out"
        if d + r < Rin:
            return None
        phi = math.atan2(b[1], b[0])
        delta = wrap(phi - theta)
        if abs(delta) < alpha:
            hit = None
            for s in (-1, 1):
                a = theta + s * alpha
                ex, ey = R * math.cos(a), R * math.sin(a)
                evx, evy = -w * R * math.sin(a), w * R * math.cos(a)
                ddx, ddy = b[0] - ex, b[1] - ey
                dd = math.hypot(ddx, ddy)
                if 1e-6 < dd < r + HW:
                    nx, ny = ddx / dd, ddy / dd
                    b[0], b[1] = ex + nx * (r + HW), ey + ny * (r + HW)
                    rvx, rvy = b[2] - evx, b[3] - evy
                    vn = rvx * nx + rvy * ny
                    if vn < 0:
                        rvx -= 2 * vn * nx; rvy -= 2 * vn * ny
                        b[2], b[3] = rvx + evx, rvy + evy
                        hit = (-nx, -ny)
            return hit
        if d < R + HW:
            return self.wall_bounce(b, Rin, d)
        return None

    def wall_bounce(self, b, Rin, d=None):
        r = self.r
        d = math.hypot(b[0], b[1]) if d is None else d
        if d + r <= Rin or d < 1e-6:
            return None
        nx, ny = b[0] / d, b[1] / d
        b[0], b[1] = nx * (Rin - r), ny * (Rin - r)
        vn = b[2] * nx + b[3] * ny
        if vn > 0:
            b[2] -= 2 * vn * nx; b[3] -= 2 * vn * ny
            vn2 = b[2] * nx + b[3] * ny
            if -vn2 < self.VMIN:
                b[2] += nx * (-self.VMIN - vn2); b[3] += ny * (-self.VMIN - vn2)
            ang = self.rng.uniform(-0.06, 0.06)
            c, s_ = math.cos(ang), math.sin(ang)
            b[2], b[3] = b[2] * c - b[3] * s_, b[2] * s_ + b[3] * c
            return (nx, ny)
        return None

    # ---- hooks for the renderer
    def extra(self):
        return None

    def snap(self):
        return (tuple((b[0], b[1]) for b in self.balls), tuple(self.alive), self.extra())

    def hud(self, s, ex):
        return None

    def cam_base(self, s, pos, alive, ex):
        return 1.0, 0.0, 0.0

    def draw_world(self, f, s, ex, T, z):
        pass

    def on_key(self, k, pos, ex, rng):
        return []

    def overlay(self, i, ex):
        return None

    def draw_hud_extra(self, f, s, pos, alive, ex, T, z):
        pass

    def assets(self):
        pass


# =================================================================== mechanics
class RingEscape(Sim):
    RINGS = [(230, 1.15, CORAL), (370, -0.95, SUN), (510, 0.8, MINT), (650, -0.65, GRAPE)]
    title = "WHICH FLAG ESCAPES FIRST?"

    def __init__(self, teams, seed):
        super().__init__(teams, seed)
        open_ = 2 * self.r + 30
        self.alpha = [math.asin((open_ / 2 + HW) / R) for R, _, _ in self.RINGS]
        self.th0 = [self.rng.uniform(-math.pi, math.pi) for _ in self.RINGS]
        self.cur = 0
        self.place_in_circle(self.RINGS[0][0] - HW - self.r - 4)

    def ang(self, k, s):
        return self.th0[k] + self.RINGS[k][1] * s

    def step(self):
        self.t += DT
        self.integrate()
        self.ball_collisions()
        if self.cur >= len(self.RINGS):
            return
        k = self.cur
        R, w, _ = self.RINGS[k]
        for i, b in enumerate(self.balls):
            res = self.ring_contact(b, R, w, self.ang(k, self.t), self.alpha[k])
            if res == "out":
                final = k == len(self.RINGS) - 1
                self.cur += 1
                lbl = f"{self.name(i)} ESCAPES!" if final else f"{self.name(i)} BREAKS RING {k + 1}!"
                self.key("break", i, lbl, final=final, slow=True, other=k)
                return
            if res:
                self.events.append((self.t, "wall", (i, res[0], res[1])))
            self.cap_speed(b)

    def extra(self):
        return self.cur

    def hud(self, s, cur):
        if cur >= len(self.RINGS):
            return None
        if cur == len(self.RINGS) - 1:
            return "FINAL RING", self.RINGS[cur][2]
        return f"RING {cur + 1} / {len(self.RINGS)}", self.RINGS[cur][2]

    def assets(self):
        self.ring_spr = [candy_ring(R, col, th=TH, gap_deg=2 * math.degrees(self.alpha[k]), ow=OW, scale=RS)
                         for k, (R, _, col) in enumerate(self.RINGS)]
        self.pieces = {k: [card(w_, 30, 12, col, ow=5, depth=6) for w_ in (60, 80, 100)]
                       for k, (_, _, col) in enumerate(self.RINGS)}

    def cam_base(self, s, pos, alive, cur):
        k = min(cur, len(self.RINGS) - 1)
        R = self.RINGS[k][0]
        fit = 500 / (R + HW + 30)
        z = min(1.5, max(1.08, fit))
        cx = cy = 0.0
        if fit < 1.08:
            inside = [p for p in pos if math.hypot(*p) < R]
            if inside:
                mx = sum(p[0] for p in inside) / len(inside)
                my = sum(p[1] for p in inside) / len(inside)
                lx = max(0.0, R + HW + 40 - 540 / z)
                ly = max(0.0, R + HW + 40 - 760 / z)
                cx, cy = clamp(mx * 0.85, -lx, lx), clamp(my * 0.6, -ly, ly)
        return z, cx, cy

    def draw_world(self, f, s, cur, T, z):
        for k in range(cur, len(self.RINGS)):
            spr = pygame.transform.rotozoom(self.ring_spr[k], -math.degrees(self.ang(k, s)), z / RS)
            f.blit(spr, spr.get_rect(center=T(0, 0)))

    def on_key(self, kd, pos, ex, rng):
        k = kd["other"]
        R, wv, col = self.RINGS[k]
        th = self.ang(k, kd["t"])
        al = self.alpha[k]
        parts = []
        for i in range(18):
            a = th + al + (2 * math.pi - 2 * al) * (i + rng.uniform(0.2, 0.8)) / 18
            sp = rng.uniform(350, 900)
            parts.append(dict(kind="shard", x=R * math.cos(a), y=R * math.sin(a),
                              vx=math.cos(a) * sp - wv * R * math.sin(a) * 0.6,
                              vy=math.sin(a) * sp + wv * R * math.cos(a) * 0.6 - 250,
                              ang=rng.uniform(0, 360), va=rng.uniform(-400, 400),
                              surf=rng.choice(self.pieces[k]), life=2.0))
        for i in range(26):
            a = rng.uniform(0, 2 * math.pi)
            sp = rng.uniform(200, 900)
            parts.append(dict(kind="dot", x=R * math.cos(a), y=R * math.sin(a), vx=math.cos(a) * sp,
                              vy=math.sin(a) * sp - 300, r=rng.uniform(6, 12),
                              col=col if i % 3 else WHITE, life=1.6))
        return parts


class LastInside(Sim):
    R0, W0 = 440, 0.85
    COL = CORAL
    title = "LAST ONE INSIDE WINS!"
    final_other_gone = True
    bg = ((255, 196, 120), (255, 120, 120))
    fade_out = 1.4
    music = dict(bpm=124, prog=((57, 60, 64), (55, 59, 62), (53, 57, 60), (52, 55, 59)))

    def __init__(self, teams, seed):
        super().__init__(teams, seed)
        self.alpha = math.asin((self.r + 30 + HW) / self.R0)
        self.th0 = self.rng.uniform(-math.pi, math.pi)
        self.place_in_circle(self.R0 - HW - self.r - 10)

    def ang(self, s):
        return self.th0 + self.W0 * s

    def step(self):
        self.t += DT
        self.integrate()
        self.ball_collisions()
        if self.done:
            return
        for i, b in enumerate(self.balls):
            if not self.alive[i]:
                continue
            res = self.ring_contact(b, self.R0, self.W0, self.ang(self.t), self.alpha)
            if res == "out":
                self.alive[i] = False
                self.solid[i] = False
                left = [j for j in range(self.n) if self.alive[j]]
                if len(left) == 1:
                    self.key("final", left[0], f"{self.name(left[0])} WINS!", final=True, slow=True, other=i)
                    return
                self.key("out", i, f"{self.name(i)} IS OUT!", other=len(left))
                continue
            if res:
                self.events.append((self.t, "wall", (i, res[0], res[1])))
            self.cap_speed(b)

    def extra(self):
        return sum(self.alive)

    def hud(self, s, left):
        return (f"{left} LEFT", self.COL) if left > 1 else None

    def assets(self):
        self.ring_spr = candy_ring(self.R0, self.COL, th=TH, gap_deg=2 * math.degrees(self.alpha), ow=OW, scale=RS)

    def cam_base(self, s, pos, alive, ex):
        return min(1.3, 500 / (self.R0 + HW + 30)), 0.0, 0.0

    def draw_world(self, f, s, ex, T, z):
        spr = pygame.transform.rotozoom(self.ring_spr, -math.degrees(self.ang(s)), z / RS)
        f.blit(spr, spr.get_rect(center=T(0, 0)))

    def on_key(self, kd, pos, ex, rng):
        i = kd["idx"] if kd["kind"] == "out" else kd["other"]
        x, y = pos[i]
        return [dict(kind="dot", x=x, y=y, vx=math.cos(a) * sp, vy=math.sin(a) * sp - 200,
                     r=rng.uniform(5, 10), col=rng.choice([WHITE, SUN, self.COL]), life=1.0)
                for a, sp in ((rng.uniform(0, 6.28), rng.uniform(200, 700)) for _ in range(22))]


class Battle(Sim):
    HP = 18
    SPEED = 560.0
    title = "LAST FLAG STANDING!"
    final_other_gone = True
    bg = ((150, 110, 255), (255, 120, 200))
    COL = SKY
    music = dict(bpm=132, prog=((50, 53, 57), (46, 50, 53), (48, 52, 55), (45, 48, 52)))
    shake_kinds = ("out",)

    def __init__(self, teams, seed):
        super().__init__(teams, seed)
        self.r = 44
        self.R = 470.0
        self.hp = [self.HP] * self.n
        self.cool = {}
        self.place_in_circle(self.R - HW - self.r - 20, speed=(self.SPEED, self.SPEED))

    def target_R(self):
        a = sum(self.alive)
        return 250 + 220 * (a - 1) / (self.n - 1)

    def on_hit(self, i, j, ai, aj):
        pair = (i, j)
        if self.t - self.cool.get(pair, -1) < 0.3:
            return
        self.cool[pair] = self.t
        att, dfn = (i, j) if ai >= aj else (j, i)
        if not (self.alive[att] and self.alive[dfn]):
            return
        self.hp[dfn] -= 1
        self.events.append((self.t, "hit", (dfn, att)))
        if self.hp[dfn] <= 0:
            self.alive[dfn] = False
            self.solid[dfn] = False
            left = [k for k in range(self.n) if self.alive[k]]
            if len(left) == 1:
                self.key("final", left[0], f"{self.name(left[0])} WINS!", final=True, slow=True, other=dfn)
            else:
                self.key("out", dfn, f"{self.name(att)} KNOCKS OUT {self.name(dfn)}!", other=att)

    def step(self):
        self.t += DT
        tr = self.target_R()
        if self.R > tr:
            self.R -= min(45 * DT, self.R - tr)
        self.integrate(g=0.0)
        if not self.done:
            self.ball_collisions(self.on_hit)
        else:
            self.ball_collisions()
        for i, b in enumerate(self.balls):
            if not self.solid[i]:
                continue
            res = self.wall_bounce(b, self.R - HW)
            if res:
                self.events.append((self.t, "wall", (i, res[0], res[1])))
            sp = math.hypot(b[2], b[3])
            if sp > 1e-6:
                b[2] *= self.SPEED / sp; b[3] *= self.SPEED / sp

    def extra(self):
        return (self.R, tuple(self.hp))

    def hud(self, s, ex):
        left = sum(1 for h in ex[1] if h > 0)
        return (f"{left} LEFT", GRAPE) if left > 1 else None

    def assets(self):
        self.ring_base = 470
        self.ring_spr = candy_ring(self.ring_base, self.COL, th=TH, gap_deg=0.001, ow=OW, scale=RS)
        self.badges = {}
        for h in range(0, self.HP + 1):
            col = MINT if h >= 10 else SUN if h >= 5 else CORAL
            c = card(44, 44, 22, col, ow=4, depth=4, gloss=False).copy()
            tt = text_img(str(h), 30, WHITE, path=CAIRO)
            c.blit(tt, tt.get_rect(center=(c.get_width() / 2, 4 + 22)))
            self.badges[h] = c

    def cam_base(self, s, pos, alive, ex):
        R = ex[0]
        return min(1.45, 500 / (R + HW + 30)), 0.0, 0.0

    def draw_world(self, f, s, ex, T, z):
        R = ex[0]
        spr = pygame.transform.rotozoom(self.ring_spr, s * 8, z / RS * R / self.ring_base)
        f.blit(spr, spr.get_rect(center=T(0, 0)))

    def overlay(self, i, ex):
        h = ex[1][i]
        return self.badges[max(0, h)]

    def on_key(self, kd, pos, ex, rng):
        i = kd["idx"] if kd["kind"] == "out" else kd["other"]
        x, y = pos[i]
        return [dict(kind="dot", x=x, y=y, vx=math.cos(a) * sp, vy=math.sin(a) * sp,
                     r=rng.uniform(6, 12), col=rng.choice([WHITE, SUN, CORAL, MINT, SKY]), life=1.1)
                for a, sp in ((rng.uniform(0, 6.28), rng.uniform(250, 900)) for _ in range(30))]


class Plinko(Sim):
    title = "FLAG MARBLE RACE"
    bg = ((150, 236, 210), (60, 190, 220))
    music = dict(bpm=126, prog=((55, 59, 62), (52, 55, 59), (48, 52, 55), (50, 54, 57)))
    PEG_R = 14
    ROW_H = 120
    COLS = 135
    shake_kinds = ()

    def __init__(self, teams, seed, length=10000):
        super().__init__(teams, seed)
        self.r = 30
        self.L = length
        rng = self.rng
        self.segs = [((45, -400), (45, self.L + 600)), ((1035, -400), (1035, self.L + 600))]
        self.funnels = list(range(1500, self.L - 600, 1900))
        for y in self.funnels:
            self.segs += [((45, y), (465, y + 330)), ((1035, y), (615, y + 330))]
        self.rows = {}
        y = 520
        ri = 0
        while y < self.L - 250:
            if not any(fy - 120 < y < fy + 470 for fy in self.funnels):
                off = (self.COLS / 2) if ri % 2 else 0
                xs = []
                x = 90 + off
                while x < 1000:
                    xs.append(x + rng.uniform(-6, 6))
                    x += self.COLS
                self.rows[ri] = (y, xs)
            ri += 1
            y += self.ROW_H
        self.pegs_by_row = self.rows
        xs = [120 + i * (840 / (self.n - 1)) for i in range(self.n)]
        rng.shuffle(xs)
        self.balls = [[x + rng.uniform(-8, 8), 230 + rng.uniform(-20, 20), rng.uniform(-60, 60), 0.0] for x in xs]
        self.lead = None
        self.cand = None
        self.cand_t = 0
        self.last_lead_key = -10

    def step(self):
        self.t += DT
        self.integrate()
        self.ball_collisions()
        r = self.r
        rng = self.rng
        for i, b in enumerate(self.balls):
            hit = None
            ri = int((b[1] - 520) // self.ROW_H)
            for rr in (ri, ri + 1):
                row = self.rows.get(rr)
                if not row:
                    continue
                py, xs = row
                if abs(b[1] - py) > r + self.PEG_R:
                    continue
                for px in xs:
                    dx, dy = b[0] - px, b[1] - py
                    d2 = dx * dx + dy * dy
                    if d2 < (r + self.PEG_R) ** 2 and d2 > 1e-6:
                        d = math.sqrt(d2)
                        nx, ny = dx / d, dy / d
                        b[0], b[1] = px + nx * (r + self.PEG_R), py + ny * (r + self.PEG_R)
                        vn = b[2] * nx + b[3] * ny
                        if vn < 0:
                            b[2] -= 1.55 * vn * nx; b[3] -= 1.55 * vn * ny
                            b[2] += rng.uniform(-60, 60)
                            hit = (-nx, -ny)
            for (x1, y1), (x2, y2) in self.segs:
                ex, ey = x2 - x1, y2 - y1
                L2 = ex * ex + ey * ey
                k = clamp(((b[0] - x1) * ex + (b[1] - y1) * ey) / L2)
                cx, cy = x1 + ex * k, y1 + ey * k
                dx, dy = b[0] - cx, b[1] - cy
                d2 = dx * dx + dy * dy
                lim = r + 9
                if d2 < lim * lim and d2 > 1e-6:
                    d = math.sqrt(d2)
                    nx, ny = dx / d, dy / d
                    b[0], b[1] = cx + nx * lim, cy + ny * lim
                    vn = b[2] * nx + b[3] * ny
                    if vn < 0:
                        b[2] -= 1.4 * vn * nx; b[3] -= 1.4 * vn * ny
                        if -vn > 150:
                            hit = (-nx, -ny)
            if hit:
                self.events.append((self.t, "wall", (i, hit[0], hit[1])))
            sp = math.hypot(b[2], b[3])
            if sp > 1000:
                b[2] *= 1000 / sp; b[3] *= 1000 / sp
            if not self.done and b[1] - r > self.L:
                self.key("final", i, f"{self.name(i)} WINS THE RACE!", final=True, slow=True)
        if not self.done and self.t > 2.0:
            lead = max(range(self.n), key=lambda j: self.balls[j][1])
            if lead != self.lead:
                if lead != self.cand:
                    self.cand, self.cand_t = lead, self.t
                elif self.t - self.cand_t > 0.4:
                    if (self.lead is not None and self.t - self.last_lead_key > 2.6
                            and lead != getattr(self, "announced", None)):
                        self.key("lead", lead, f"{self.name(lead)} TAKES THE LEAD!")
                        self.last_lead_key = self.t
                        self.announced = lead
                    self.lead = lead

    def extra(self):
        return None

    def hud(self, s, ex):
        return None

    def assets(self):
        cols = [CORAL, SUN, SKY, GRAPE, PINK, MINT]
        self.peg_spr = {}
        for c in cols:
            S = 3
            d = (self.PEG_R + 4) * 2
            im = Image.new("RGBA", (d * S, d * S), (0, 0, 0, 0))
            dr = ImageDraw.Draw(im)
            dr.ellipse((0, 0, d * S - 1, d * S - 1), fill=INK + (255,))
            dr.ellipse((4 * S, 4 * S, d * S - 4 * S - 1, d * S - 4 * S - 1), fill=tuple(c) + (255,))
            dr.ellipse((9 * S, 8 * S, 17 * S, 14 * S), fill=(255, 255, 255, 200))
            self.peg_spr[c] = pil_to_surf(im.resize((d, d), Image.LANCZOS))
        self.peg_cols = cols
        self.finish = sticker_text("FINISH", 90, WHITE, ow=8, shadow=6)

    def cam_base(self, s, pos, alive, ex):
        lead_y = max(p[1] for p in pos)
        cy = clamp(lead_y + 180, 760, self.L + 200)
        return 1.0, 540.0, cy

    def draw_world(self, f, s, ex, T, z):
        top_y = T.inv_y(0)
        bot_y = T.inv_y(H)
        for ri, (py, xs) in self.rows.items():
            if py < top_y - 40 or py > bot_y + 40:
                continue
            col = self.peg_cols[(ri // 6) % len(self.peg_cols)]
            spr = self.peg_spr[col]
            for px in xs:
                sx, sy = T(px, py)
                f.blit(spr, spr.get_rect(center=(sx, sy)))
        for (x1, y1), (x2, y2) in self.segs:
            if max(y1, y2) < top_y - 50 or min(y1, y2) > bot_y + 50:
                continue
            p1, p2 = T(x1, y1), T(x2, y2)
            pygame.draw.line(f, INK, p1, p2, 30)
            pygame.draw.line(f, WHITE, p1, p2, 18)
            for p in (p1, p2):
                pygame.draw.circle(f, INK, (int(p[0]), int(p[1])), 15)
                pygame.draw.circle(f, WHITE, (int(p[0]), int(p[1])), 9)
        # finish line: checkered band
        fy = self.L
        if top_y - 80 < fy < bot_y + 80:
            _, sy = T(0, fy)
            sq = 36
            for i in range(int(1080 / sq) + 1):
                for j in range(2):
                    c = INK if (i + j) % 2 == 0 else WHITE
                    x0, _ = T(45 + i * sq, fy)
                    pygame.draw.rect(f, c, (x0, sy + j * sq, sq + 1, sq + 1))
            blit_center(f, self.finish, W / 2, sy - 70)

    def draw_hud_extra(self, f, s, pos, alive, ex, T, z):
        # race map on the left: track + mini flags by progress
        x0, y0, y1 = 50, 430, 1420
        pygame.draw.line(f, INK, (x0, y0), (x0, y1), 14)
        pygame.draw.line(f, WHITE, (x0, y0), (x0, y1), 6)
        order = sorted(range(self.n), key=lambda j: pos[j][1])
        for j in order:
            p = clamp(pos[j][1] / self.L)
            blit_center(f, self.minis[j], x0, y0 + (y1 - y0) * p)
        pygame.draw.circle(f, INK, (x0, y1 + 18), 16)
        pygame.draw.circle(f, SUN, (x0, y1 + 18), 10)


# =================================================================== renderer
class Cam:
    def __init__(self):
        self.x = self.y = 0.0
        self.z = 1.0
        self.ox = self.oy = 0.0
        self.sx, self.sy = 540, 1010

    def __call__(self, x, y):
        return self.sx + (x - self.x) * self.z + self.ox, self.sy + (y - self.y) * self.z + self.oy

    def inv_y(self, py):
        return (py - self.sy - self.oy) / self.z + self.y


def render(sim_cls, teams, seed, out_name, title=None, scy=1010, **kw):
    sim = sim_cls(teams, seed, **kw)
    if title:
        sim.title = title
    snaps = [sim.snap()]
    t_end = None
    while True:
        sim.step()
        snaps.append(sim.snap())
        if sim.done and t_end is None:
            t_end = sim.t
        if t_end is not None and sim.t > t_end + 2.5:
            break
        if sim.t > 120:
            raise RuntimeError("no winner")
    keys = sim.keys
    fk = [k for k in keys if k["final"]][0]
    tf = fk["t"]
    winner = sim.winner
    print(sim_cls.__name__, "seed", seed, "keys", [(round(k["t"], 1), k["kind"], teams[k["idx"]][0]) for k in keys], flush=True)

    def speed(s):
        v = 1.0
        for k in keys:
            if k["slow"] and not k["final"]:
                v = min(v, dip(s, k["t"] - 0.3, k["t"] + 0.22, 0.32, 0.15))
        return min(v, dip(s, tf - 0.5, tf + 0.35, 0.28, 0.25))

    def snap_at(s):
        return snaps[min(len(snaps) - 1, int(round(s / DT)))]

    INTRO, OUTRO, LOOPF = 1.8, 5.2, 0.45
    S_END = tf + 0.5
    frame_s = []
    t = s = 0.0
    while True:
        if t < INTRO:
            frame_s.append(0.0)
        else:
            frame_s.append(s)
            if s >= S_END:
                break
            s += speed(s) / FPS
        t += 1 / FPS
    play = len(frame_s)
    total = play + int(OUTRO * FPS)
    dur = total / FPS
    s_arr = np.array(frame_s)

    def s2v(ts):
        i = int(np.searchsorted(s_arr, ts))
        i = max(1, min(i, play - 1))
        a, b = s_arr[i - 1], s_arr[i]
        return (i - 1 + (0 if b == a else (ts - a) / (b - a))) / FPS

    # ---- assets
    sim.assets()
    bg = bright_bg(sim.bg[0], sim.bg[1], seed=seed % 7)
    BIG = sim.r * 4
    ball_big = [glossy_ball(c, BIG, ow=10) for c, _ in teams]
    sim.minis = [glossy_ball(c, 40, ow=3) for c, _ in teams]
    shadow_dot = glow_dot(sim.r, (20, 30, 100), 8)
    trail_dot = glow_dot(sim.r, (255, 255, 255), 3)
    title_s = sticker_text(sim.title, 104 if len(sim.title) < 22 else 88, WHITE)
    if title_s.get_width() > 1000:  # long titles: shrink to stay inside the frame
        k = 1000 / title_s.get_width()
        title_s = pygame.transform.smoothscale(title_s, (1000, int(title_s.get_height() * k)))
    nums = {k: sticker_text(str(k), 300, WHITE, path=CAIRO, ow=14, shadow=12) for k in (1, 2, 3)}
    go_s = sticker_text("GO!", 220, SUN, ow=14, shadow=12)
    pick = sticker_text(sim.pick_text, 92, SUN, ow=9, shadow=7)
    star = burst(120, 78, 12, SUN, ow=7)
    pill_cache = {}

    def pill(text, col):
        if (text, col) not in pill_cache:
            tx = sticker_text(text, 48, WHITE, path=BALOO, ow=4, shadow=0)
            pc = card(tx.get_width() + 64, 76, 38, col, ow=5, depth=8).copy()
            pc.blit(tx, tx.get_rect(center=(pc.get_width() / 2, pc.get_height() / 2 - 8)))
            pill_cache[(text, col)] = pc
        return pill_cache[(text, col)]

    def callout(kd):
        code, _ = teams[kd["idx"]]
        txt = text_img(kd["label"], 50 if len(kd["label"]) < 26 else 42, INK, path=BALOO)
        ball = glossy_ball(code, 68, ow=4)
        cw = txt.get_width() + ball.get_width() + 70
        c = card(cw, 100, 34, SUN if kd["final"] else WHITE, ow=6, depth=10).copy()
        c.blit(ball, ball.get_rect(midleft=(24, 56)))
        c.blit(txt, txt.get_rect(midleft=(24 + ball.get_width() + 16, 54)))
        return rot(c, 3)

    wcode, wname = teams[winner]
    o_title = sticker_text("WINNER", 160, WHITE, ow=12, shadow=10)
    o_flag = flag_card(wcode, 620, rot=-3)
    o_name = sticker_text(wname.upper(), 130 if len(wname) < 10 else 100, WHITE, ow=12, shadow=10)
    cta_t = text_img("Comment your flag for the next battle", 44, INK, path=BALOO)
    cta = card(cta_t.get_width() + 140, 108, 36, WHITE, ow=6, depth=10).copy()
    cta.blit(cta_t, cta_t.get_rect(center=(cta.get_width() / 2 + 30, 58)))
    cta.blit(emoji_img("👇", 58), (30, 22))
    daily = sticker_text("NEW BATTLE EVERY DAY", 64, SUN, ow=7, shadow=5)

    # ---- render loop
    rng = random.Random(seed + 99)
    cam = Cam()
    cam.sy = scy
    p0 = snaps[0]
    cam.z, cam.x, cam.y = sim.cam_base(0, p0[0], p0[1], p0[2])
    trails = [[] for _ in teams]
    last_hit = {}
    hit_flash = {}
    floaters = []
    parts = []
    wall_ev = [e for e in sim.events if e[1] in ("wall", "hit")]
    ep = 0
    kp = 0
    out_t = {}
    callouts = []
    stars = []
    shake_t = flash_t = pill_pop = -10.0
    prev_s = 0.0
    confetti = None
    first = None
    w = Writer(os.path.join(OUT, "_arena.mp4"))
    for fr in range(total):
        vt = fr / FPS
        s = frame_s[min(fr, play - 1)]
        ds = s - prev_s
        prev_s = s
        pos, alive, ex = snap_at(s)
        while ep < len(wall_ev) and wall_ev[ep][0] <= s:
            e = wall_ev[ep]
            if e[1] == "wall":
                last_hit[e[2][0]] = (e[0], e[2][1], e[2][2])
            else:
                hit_flash[e[2][0]] = e[0]
                x, y = pos[e[2][0]]
                floaters.append([vt, x, y])
            ep += 1
        while kp < len(keys) and keys[kp]["t"] <= s and fr < play:
            kd = keys[kp]
            kp += 1
            parts += [dict(p, t0=s) for p in sim.on_key(kd, pos, ex, rng)]
            gone = None
            if kd["kind"] == "out":
                gone = kd["idx"]
            elif kd["kind"] == "final" and sim.final_other_gone:
                gone = kd["other"]
            if gone is not None:
                out_t[gone] = s
            x, y = pos[gone if gone is not None else kd["idx"]]
            if kd["kind"] != "lead":
                stars.append((vt, x, y))
            callouts.append((vt, callout(kd)))
            if kd["kind"] in sim.shake_kinds or kd["final"]:
                shake_t = vt
                flash_t = vt
            pill_pop = vt

        # camera
        if fr < play:
            tz, tx, ty = sim.cam_base(s, pos, alive, ex)
            if s > tf - 0.5:
                wx, wy = pos[winner]
                tz = max(tz * 1.3, 1.3)
                tx, ty = tx + (wx - tx) * 0.85, ty + (wy - ty) * 0.85
            else:
                near = [k for k in keys if abs(k["t"] - s) < 0.5 and k["kind"] != "lead"]
                if near:
                    bx, by = pos[near[0]["idx"]]
                    tz *= 1.15
                    tx, ty = tx + (bx - tx) * 0.4, ty + (by - ty) * 0.4
            kz = 0.14 if s > tf - 0.5 else 0.11
            cam.z += (tz - cam.z) * kz
            cam.x += (tx - cam.x) * kz
            cam.y += (ty - cam.y) * kz
        cam.ox = cam.oy = 0.0
        if vt - shake_t < 0.35:
            amp = 18 * (1 - (vt - shake_t) / 0.35)
            cam.ox, cam.oy = rng.uniform(-amp, amp), rng.uniform(-amp, amp)

        f = pygame.Surface((W, H))
        f.blit(bg, (0, 0))
        drift_blobs(f, vt, seed=seed % 5 + 1, n=5, alpha=50)
        sim.draw_world(f, s, ex, cam, cam.z)

        alive_parts = []
        for p in parts:
            if s - p["t0"] > p["life"]:
                continue
            p["vy"] += (1600 if p["kind"] == "shard" else 1400) * ds
            p["x"] += p["vx"] * ds
            p["y"] += p["vy"] * ds
            sx, sy = cam(p["x"], p["y"])
            if p["kind"] == "shard":
                p["ang"] += p["va"] * ds
                if -150 < sx < W + 150 and -150 < sy < H + 150:
                    spr = pygame.transform.rotozoom(p["surf"], p["ang"], cam.z)
                    f.blit(spr, spr.get_rect(center=(sx, sy)))
            else:
                rr = p["r"] * cam.z
                pygame.draw.circle(f, INK, (int(sx), int(sy)), int(rr + 4))
                pygame.draw.circle(f, p["col"], (int(sx), int(sy)), int(rr))
            alive_parts.append(p)
        parts = alive_parts

        bsz = max(4, int(ball_big[0].get_width() * cam.z / 2))
        for i, (x, y) in enumerate(pos):
            vis_a = 255
            if not alive[i] and i != winner:
                if i not in out_t:
                    out_t[i] = s
                age = s - out_t[i]
                if age > sim.fade_out:
                    trails[i] = []
                    continue
                vis_a = int(255 * (1 - age / max(sim.fade_out, 1e-3)))
            sx, sy = cam(x, y)
            tr = trails[i]
            if fr < play and vt >= INTRO:
                tr.insert(0, (x, y))
                del tr[7:]
            for j in range(len(tr) - 1, 0, -1):
                a_, b_ = cam(*tr[j])
                blit_center(f, trail_dot, a_, b_, alpha=int(70 * (1 - j / 7) * vis_a / 255), scale=cam.z * (1 - j * 0.1))
            if sy > H + 200 or sy < -200 or sx < -200 or sx > W + 200:
                continue
            blit_center(f, shadow_dot, sx, sy + 10 * cam.z, alpha=int(80 * vis_a / 255), scale=cam.z)
            spr = pygame.transform.smoothscale(ball_big[i], (bsz, bsz))
            lh = last_hit.get(i)
            if lh and s - lh[0] < 0.12:
                q = 1 - (s - lh[0]) / 0.12
                a = math.degrees(math.atan2(lh[2], lh[1]))
                r1 = pygame.transform.rotate(spr, a)
                r1 = pygame.transform.smoothscale(r1, (max(2, int(r1.get_width() * (1 - 0.28 * q))),
                                                       max(2, int(r1.get_height() * (1 + 0.16 * q)))))
                spr = pygame.transform.rotate(r1, -a)
            hf = hit_flash.get(i)
            if hf is not None and s - hf < 0.15:
                spr = spr.copy()
                spr.fill((255, 110, 110), special_flags=pygame.BLEND_RGB_MULT)  # red damage tint
            if winner == i and s > tf - 0.5:
                blit_center(f, radial_glow(120, (255, 255, 200), 160), sx, sy, scale=cam.z)
            if vis_a < 255:
                spr = spr.copy()
                spr.set_alpha(vis_a)
            f.blit(spr, spr.get_rect(center=(sx, sy)))
            ov = sim.overlay(i, ex) if alive[i] else None
            if ov is not None:
                blit_center(f, ov, sx + sim.r * 0.8 * cam.z, sy - sim.r * 0.8 * cam.z, scale=min(1.3, cam.z))

        for fl in floaters:
            age = vt - fl[0]
            if age < 0.7:
                sx, sy = cam(fl[1], fl[2])
                blit_center(f, sticker_text("-1", 56, CORAL, path=CAIRO, ow=6, shadow=0), sx, sy - 60 - age * 120,
                            alpha=255 * clamp((0.7 - age) / 0.25), scale=ease_out_back(age / 0.2))
        floaters = [fl for fl in floaters if vt - fl[0] < 0.7]

        for st in stars:
            age = vt - st[0]
            if age < 0.8:
                sx, sy = cam(st[1], st[2])
                spr = pygame.transform.rotozoom(star, age * 60, max(0.01, ease_out_back(age / 0.22) * cam.z * 0.9))
                spr.set_alpha(int(255 * clamp((0.8 - age) / 0.3)))
                f.blit(spr, spr.get_rect(center=(sx, sy)))

        # HUD
        if fr < play:
            sim.draw_hud_extra(f, s, pos, alive, ex, cam, cam.z)
            blit_center(f, title_s, W / 2, 190 + 6 * math.sin(vt * 2.2))
            h = sim.hud(s, ex)
            if h:
                pp = 1 + 0.25 * (1 - ease_out_cubic((vt - pill_pop) / 0.35)) if vt - pill_pop < 0.35 else 1
                blit_center(f, pill(*h), W / 2, 330, scale=pp)
            if callouts:
                t0, cs = callouts[-1]
                age = vt - t0
                if age < 1.9:
                    x = W / 2 + (1 - ease_out_back(age / 0.3)) * 900
                    if age >= 1.6:
                        x = W / 2 - ease_out_cubic((age - 1.6) / 0.3) * 1100
                    blit_center(f, cs, x, 470)
            if vt < INTRO:
                kk = 3 - int(vt / 0.6)
                lt = (vt % 0.6) / 0.6
                spr = pygame.transform.rotozoom(nums[kk], (-6 if kk % 2 else 6) * (1 - lt), 0.4 + 0.6 * ease_out_back(lt / 0.5))
                f.blit(spr, spr.get_rect(center=(W / 2, 1000)))
                blit_center(f, pick, W / 2, 1460, scale=1 + 0.05 * math.sin(vt * 9))
            elif vt < INTRO + 0.6:
                lt = vt - INTRO
                blit_center(f, go_s, W / 2, 1000, scale=ease_out_back(lt / 0.2), alpha=255 * clamp((0.6 - lt) / 0.2))
        if vt - flash_t < 0.18:
            fl_s = pygame.Surface((W, H))
            fl_s.fill(WHITE)
            fl_s.set_alpha(int(110 * (1 - (vt - flash_t) / 0.18)))
            f.blit(fl_s, (0, 0))

        # outro
        if fr >= play:
            ot = (fr - play) / FPS
            o = sunburst_bg((255, 186, 40), (255, 206, 84), ot * 12, cy=900, glow=(255, 255, 230))
            if confetti is None:
                confetti = Confetti(120, rng)
            if 0.9 <= ot < 0.9 + 1 / FPS:
                confetti.burst(rng, W / 2, 950, 60)
            confetti.draw(o, 1 / FPS)
            blit_center(o, emoji_img("🏆", 200), W / 2, 330, scale=ease_out_back((ot - 0.25) / 0.4))
            blit_center(o, o_title, W / 2, 560, scale=ease_out_back((ot - 0.4) / 0.4))
            fk_ = ease_out_back((ot - 0.6) / 0.45)
            if fk_ > 0.01:
                fs = pygame.transform.smoothscale(o_flag, (max(2, int(o_flag.get_width() * fk_)),
                                                           int(o_flag.get_height() * (0.85 + 0.15 * fk_))))
                o.blit(fs, fs.get_rect(center=(W / 2, 900)))
            blit_center(o, o_name, W / 2, 1230, scale=ease_out_back((ot - 0.9) / 0.4))
            blit_center(o, cta, W / 2, 1420, scale=ease_out_back((ot - 1.5) / 0.4))
            blit_center(o, daily, W / 2, 1545, scale=ease_out_back((ot - 1.9) / 0.4))
            if ot < 0.5:
                wx, wy = snap_at(S_END)[0][winner]
                iris(f, o, cam(wx, wy), 2300 * ease_in_out(ot / 0.5))
            else:
                f = o
            if ot > OUTRO - LOOPF:
                ff = first.copy()
                ff.set_alpha(int(255 * ease_in_out((ot - (OUTRO - LOOPF)) / LOOPF)))
                f.blit(ff, (0, 0))
        if fr == 0:
            first = f.copy()
        w.write(f)
        if fr % 300 == 0:
            print("  frame", fr, "/", total, flush=True)
    w.close()

    # ---- audio
    au = Audio(dur)
    for i in range(3):
        au.add(i * 0.6, pop_sfx(), 0.6)
        au.add(i * 0.6, bell(note(79), 0.5, 0.6), 0.45)
    au.add(INTRO, chord_stab([72, 76, 79, 84], 1.0), 0.6)
    au.add(INTRO - 0.25, whoosh(0.5), 0.5)
    slow = [(s2v(k["t"] - 0.35), s2v(k["t"] + 0.3)) for k in keys if k["slow"] and not k["final"]]
    slow.append((s2v(tf - 0.6), play / FPS))

    def duck(tt):
        g = np.ones_like(tt)
        for a, b in slow:
            g = np.where((tt > a) & (tt < b), 0.3, g)
        g = np.where(tt > play / FPS, 0.55, g)
        k = int(0.08 * SR)
        return np.convolve(g, np.ones(k) / k, mode="same")

    mus = music_loop(dur - INTRO, bpm=sim.music["bpm"], prog=sim.music["prog"], four_floor=True,
                     pad_vol=0.14, bass_vol=0.3)
    au.add_music(mus, vol=0.33, start=INTRO, fade_out=1.0, duck=duck)
    mel = sim.melody
    mi, last, last_bb = 0, -1, -1
    gap = 0.11 if sim_cls is Plinko else 0.09
    for te, kind, data in sim.events:
        if te > S_END:
            break
        v = s2v(te)
        if kind == "wall" and v - last > gap:
            x = snap_at(te)[0][data[0]][0]
            pan = clamp((x - (540 if sim_cls is Plinko else 0)) / 700, -0.6, 0.6)
            au.add(v, bell(note(mel[mi % len(mel)]), 0.6), 0.4, pan)
            mi += 1
            last = v
        elif kind == "bb" and v - last_bb > 0.07:
            au.add(v, pop_sfx(700, 300, 0.05), 0.18)
            last_bb = v
        elif kind == "hit":
            au.add(v, pop_sfx(500, 140, 0.12), 0.55)
            au.add(v, boom(0.3), 0.2)
    for k in keys:
        v = s2v(k["t"])
        if k["kind"] == "lead":
            au.add(v, whoosh(0.4), 0.4)
            au.add(v + 0.05, bell(note(88), 0.6), 0.35)
            au.add(v + 0.05, pop_sfx(1100, 400), 0.4)
        elif not k["final"]:
            au.add(v, boom(1.2), 0.8)
            if k["kind"] == "break":
                au.add(v, crash_sfx(), 0.6)
            au.add(v, chord_stab([62, 66, 69, 74], 1.2), 0.5)
            au.add(v + 0.05, whoosh(0.4), 0.4)
            au.add(v + 0.08, pop_sfx(1100, 400), 0.5)
        else:
            au.add(v, boom(1.3), 0.85)
            if k["kind"] == "break":
                au.add(v, crash_sfx(), 0.6)
            au.add(v - 1.4, riser(1.4), 0.45)
    o0 = play / FPS
    au.add(o0 - 0.1, whoosh(0.6), 0.6)
    au.add(o0 + 0.3, fanfare(72), 0.8)
    for dt_ in (0.4, 0.6, 1.5, 1.9):
        au.add(o0 + dt_, pop_sfx(), 0.5)
    au.add(o0 + 0.9, boom(0.8), 0.4)
    au.add(o0 + 0.9, chord_stab([60, 64, 67, 72, 76], 2.0), 0.5)
    wav = os.path.join(OUT, "_arena.wav")
    au.save(wav)
    final = os.path.join(OUT, out_name)
    mux(os.path.join(OUT, "_arena.mp4"), wav, final)
    for p in ("_arena.mp4", "_arena.wav"):
        os.remove(os.path.join(OUT, p))
    print("done", out_name, round(dur, 1), "winner", teams[winner][1], flush=True)
    return dict(file=out_name, duration=round(dur, 1), winner=teams[winner][1],
                keys=[(k["kind"], teams[k["idx"]][1]) for k in keys])


# =================================================================== seed search
def evaluate(args):
    cls, teams, seed, kw = args
    try:
        s = cls(teams, seed, **kw)
    except RuntimeError:
        return seed, None
    while not s.done and s.t < 70:
        s.step()
    if not s.done:
        return seed, None
    return seed, [(k["t"], k["kind"], k["idx"]) for k in s.keys]


def find_seed(cls, teams, ok, n=400, kw=None, workers=4):
    from multiprocessing import Pool
    kw = kw or {}
    best = None
    with Pool(workers) as pool:
        for seed, ks in pool.imap_unordered(evaluate, [(cls, teams, s, kw) for s in range(1, n)], chunksize=4):
            if ks is None:
                continue
            sc = ok(ks)
            if sc is None:
                continue
            if best is None or sc > best[0]:
                best = (sc, seed, ks)
    return best
