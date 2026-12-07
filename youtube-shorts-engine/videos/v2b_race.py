"""Video 2 - new bright look: bar-chart race (Gapminder population, Arab countries 1952-2007)."""
import math, random
import plotly.express as px
from scipy.interpolate import PchipInterpolator
from style import *

C = {  # gapminder name: (flag, arabic, bar colour)
    "Egypt": ("eg", "مصر", CORAL),
    "Morocco": ("ma", "المغرب", ORANGE),
    "Algeria": ("dz", "الجزائر", MINT),
    "Sudan": ("sd", "السودان", SKY),
    "Iraq": ("iq", "العراق", GRAPE),
    "Yemen, Rep.": ("ye", "اليمن", SUN),
    "Saudi Arabia": ("sa", "السعودية", (0, 190, 140)),
    "Syria": ("sy", "سوريا", PINK),
    "Tunisia": ("tn", "تونس", (255, 130, 90)),
    "Somalia": ("so", "الصومال", (90, 200, 255)),
    "Libya": ("ly", "ليبيا", (120, 200, 90)),
    "Jordan": ("jo", "الأردن", (170, 120, 255)),
    "Lebanon": ("lb", "لبنان", (60, 210, 220)),
}

TOP = 7
TAG_R, TAG_W = 935, 200
RIGHT = TAG_R - TAG_W - 4
MAXL = 430
Y0, ROW = 470, 140
INTRO, RACE, HOLD, OUTRO, LOOPF = 2.6, 40.0, 1.4, 4.6, 0.45
Y_START, Y_END = 1952, 2007


def main():
    df = px.data.gapminder()
    df = df[df.country.isin(C)]
    interp = {}
    for c, g in df.groupby("country"):
        g = g.sort_values("year")
        interp[c] = PchipInterpolator(g.year.values, g["pop"].values)
    names = list(interp)

    dur = INTRO + RACE + HOLD + OUTRO
    nframes = int(dur * FPS)
    bg = bright_bg((255, 244, 214), (255, 204, 108), seed=4)

    title = sticker_text("أكثر الدول العربية سكانا", 104, WHITE)
    sub_pill = card(300, 70, 35, INK, ow=0, depth=0, gloss=False).copy()
    st = text_img("بالمليون نسمة", 40, SUN, path=BALOO)
    sub_pill.blit(st, st.get_rect(center=(sub_pill.get_width() / 2, sub_pill.get_height() / 2 - 2)))
    tags = {}
    for n in names:
        tg = card(TAG_W, 96, 26, WHITE, ow=6, depth=10, gloss=False).copy()
        nm = text_img(C[n][1], 46 if len(C[n][1]) < 8 else 40, INK, path=BALOO)
        tg.blit(nm, nm.get_rect(center=(tg.get_width() / 2, 6 + 48 - 2)))
        tags[n] = tg
    balls = {n: glossy_ball(C[n][0], 108) for n in names}
    year_card = card(390, 170, 44, GRAPE, ow=7, depth=14, rot=3)
    hook1 = sticker_text("مصر الأولى بفارق كبير", 74, WHITE, ow=8, shadow=6)
    hook2 = sticker_text("لكن مين بيصير الثاني؟", 84, SUN, ow=9, shadow=7)
    star = burst(96, 64, 10, SUN, ow=6)
    tj = sticker_text("تجاوز!", 44, INK, ow=0, shadow=0)
    cta1 = sticker_text("مين الثاني في 2050؟", 84, SUN, ow=9, shadow=7)
    cta_t = text_img("اكتب توقعك بالتعليقات", 46, INK, path=BALOO)
    cta2 = card(cta_t.get_width() + 140, 104, 34, WHITE, ow=6, depth=10).copy()
    cta2.blit(cta_t, cta_t.get_rect(center=(cta2.get_width() / 2 + 30, 52 + 4)))
    cta2.blit(emoji_img("👇", 56), (30, 22))
    s1 = plain_text("1952", 34, INK, CAIRO)
    s2 = plain_text("2007", 34, INK, CAIRO)

    ypos, alpha, grow = {}, {}, {}
    vmax_s = None
    prev_order = None
    over = []        # (t, name)
    last_over = -10
    year_pulse = -10
    last_year = None
    events = []
    first = None

    w = Writer(os.path.join(OUT, "_v2b.mp4"))
    for fr in range(nframes):
        t = fr / FPS
        p = clamp((t - INTRO) / RACE)
        year_f = Y_START + (Y_END - Y_START) * p
        vals = {n: float(interp[n](year_f)) for n in names}
        order = sorted(names, key=lambda n: -vals[n])
        rank = {n: i for i, n in enumerate(order)}
        vmax = vals[order[0]]
        vmax_s = vmax if vmax_s is None else vmax_s + (vmax - vmax_s) * 0.25

        if prev_order is not None and INTRO < t < INTRO + RACE:
            for n in order[:TOP]:
                if rank[n] < prev_order.index(n) and t - last_over > 1.3 and vals[n] > 3e6:
                    over.append((t, n))
                    last_over = t
                    events.append((t, "over"))
        prev_order = order
        yi = int(year_f)
        if yi != last_year and INTRO <= t <= INTRO + RACE:
            if last_year is not None:
                year_pulse = t
                events.append((t, "year"))
            last_year = yi

        f = pygame.Surface((W, H))
        f.blit(bg, (0, 0))
        drift_blobs(f, t, seed=8, n=5, alpha=60)

        chart = pygame.Surface((W, H), pygame.SRCALPHA)
        for n in sorted(names, key=lambda n: -rank[n]):
            target = Y0 + rank[n] * ROW
            ypos.setdefault(n, target)
            ypos[n] += (target - ypos[n]) * 0.18
            vis = 1.0 if rank[n] < TOP else 0.0
            alpha[n] = alpha.get(n, vis) + (vis - alpha.get(n, vis)) * 0.2
            y = ypos[n]
            if alpha[n] < 0.03 or y > Y0 + TOP * ROW + 60:
                continue
            gk = ease_out_back((t - 0.15 - rank[n] * 0.09) / 0.5)
            a = int(255 * alpha[n])
            L = MAXL * vals[n] / vmax_s * clamp(gk, 0, 1.2)
            bar = bar3(L + 30, 88, C[n][2])
            bar.set_alpha(a)
            chart.blit(bar, bar.get_rect(midright=(RIGHT + 30, y + 5)))
            tg = tags[n]
            if a < 255:
                tg = tg.copy(); tg.set_alpha(a)
            chart.blit(tg, tg.get_rect(midright=(TAG_R + 6, y + 5)))
            tip = RIGHT - L
            bs = 1.0
            for t0, on in over[-2:]:
                if on == n and t - t0 < 0.6:
                    bs = 1 + 0.25 * (1 - ease_out_cubic((t - t0) / 0.6))
            b = balls[n]
            if bs != 1 or a < 255:
                b = pygame.transform.smoothscale(b, (int(b.get_width() * bs), int(b.get_height() * bs)))
                b.set_alpha(a)
            chart.blit(b, b.get_rect(center=(tip, y)))
            if gk > 0.3:
                val = text_img(f"{vals[n] / 1e6:.1f}", 54, INK, path=CAIRO)
                un = text_img("مليون", 28, darken(C[n][2], 0.35), path=BALOO)
                if a < 255:
                    val = val.copy(); val.set_alpha(a); un = un.copy(); un.set_alpha(a)
                chart.blit(val, val.get_rect(midright=(tip - 64 * bs, y - 12)))
                chart.blit(un, un.get_rect(midright=(tip - 66 * bs, y + 30)))
            if rank[n] < 3 and t > INTRO + RACE:
                medal = "🥇🥈🥉"[rank[n]]
                k = ease_out_back((t - INTRO - RACE - 0.2 - rank[n] * 0.18) / 0.4)
                blit_center(chart, emoji_img(medal, 80), TAG_R + 26, y - 30, scale=k)

        # overtake sticker + camera punch-in on the chart
        zoom, anchor = 1.0, (W / 2, H / 2)
        if over and t < INTRO + RACE + 0.6:
            t0, n = over[-1]
            age = t - t0
            if age < 1.2:
                y = ypos[n]
                tip = RIGHT - MAXL * vals[n] / vmax_s
                k = ease_out_back(age / 0.25) * clamp((1.2 - age) / 0.25)
                spr = pygame.transform.rotozoom(star, -8 + age * 20, max(0.01, k))
                chart.blit(spr, spr.get_rect(center=(tip - 150, y - 70)))
                if k > 0.3:
                    tt = pygame.transform.rotozoom(tj, -8, k)
                    chart.blit(tt, tt.get_rect(center=(tip - 150, y - 74)))
                zoom = 1 + 0.045 * math.sin(math.pi * clamp(age / 0.7))
                anchor = (tip, y)
        if zoom != 1.0:
            zw, zh = int(W * zoom), int(H * zoom)
            zc = pygame.transform.smoothscale(chart, (zw, zh))
            f.blit(zc, (anchor[0] - anchor[0] * zoom, anchor[1] - anchor[1] * zoom))
        else:
            f.blit(chart, (0, 0))

        # header
        blit_center(f, title, W / 2, 200 + 5 * math.sin(t * 2.0), scale=ease_out_back(t / 0.45))
        blit_center(f, sub_pill, W / 2, 330, scale=ease_out_back((t - 0.15) / 0.4))

        # intro hook
        if t < INTRO:
            a = 255 * clamp((INTRO - t) / 0.25)
            blit_center(f, hook1, W / 2, 1440, scale=ease_out_back((t - 0.3) / 0.35), alpha=a)
            blit_center(f, hook2, W / 2, 1555, scale=ease_out_back((t - 0.9) / 0.35), alpha=a)
            if 0.3 <= t < 0.3 + 1 / FPS:
                events.append((t, "pop"))
            if 0.9 <= t < 0.9 + 1 / FPS:
                events.append((t, "pop"))

        # year card + progress (slides in after intro, out at outro)
        out_t = t - (INTRO + RACE + HOLD)
        if t >= INTRO - 0.3:
            slide = ease_out_back((t - INTRO + 0.3) / 0.45)
            x_off = (1 - slide) * -500 - (ease_in_out(out_t / 0.35) * 800 if out_t > 0 else 0)
            yp = 1 + 0.12 * (1 - ease_out_cubic((t - year_pulse) / 0.25)) if t - year_pulse < 0.25 else 1
            blit_center(f, year_card, 300 + x_off, 1480)
            yr = sticker_text(str(int(year_f)), 150, WHITE, path=CAIRO, ow=7, shadow=6, rot=3)
            blit_center(f, yr, 300 + x_off, 1466, scale=yp)
            px_ = 540 - x_off * -0.0
            if out_t <= 0:
                pa = 255 * clamp((t - INTRO + 0.3) / 0.3)
                pygame.draw.rect(f, INK, (540, 1468, 380, 26), border_radius=13)
                pygame.draw.rect(f, CORAL, (540 + 380 * (1 - p) + 4, 1472, max(0, 380 * p - 8), 18), border_radius=9)
                f.blit(s1, s1.get_rect(center=(890, 1525)))
                f.blit(s2, s2.get_rect(center=(570, 1525)))

        # outro CTA
        if out_t > 0:
            blit_center(f, cta1, W / 2, 1430, scale=ease_out_back((out_t - 0.2) / 0.4))
            blit_center(f, cta2, W / 2, 1555, scale=ease_out_back((out_t - 0.55) / 0.4))
            if out_t > OUTRO - LOOPF:
                ff = first.copy()
                ff.set_alpha(int(255 * ease_in_out((out_t - (OUTRO - LOOPF)) / LOOPF)))
                f.blit(ff, (0, 0))
        if fr == 0:
            first = f.copy()
        w.write(f)
        if fr % 300 == 0:
            print("frame", fr, "/", nframes, flush=True)
    w.close()

    au = Audio(dur)
    au.add(0.0, whoosh(0.6), 0.5)
    au.add(0.05, pop_sfx(), 0.5)
    for i in range(TOP):
        au.add(0.15 + i * 0.09, pluck(note(72 + [0, 2, 4, 7, 9, 12, 14][i]), 0.3), 0.3)
    mus = music_loop(dur - INTRO + 0.5, bpm=120, prog=((53, 57, 60), (50, 53, 57), (46, 50, 53), (48, 52, 55)),
                     four_floor=True, pad_vol=0.16, bass_vol=0.3)
    au.add_music(mus, vol=0.42, start=INTRO - 0.5, fade_out=1.5)
    au.add(INTRO - 0.9, riser(0.9), 0.35)
    for tt, kind in events:
        if kind == "pop":
            au.add(tt, pop_sfx(), 0.6)
            au.add(tt, bell(note(84), 0.5), 0.3)
        elif kind == "year":
            au.add(tt, tick(2600, 0.02), 0.13)
        elif kind == "over":
            au.add(tt, whoosh(0.4), 0.4)
            au.add(tt + 0.03, pop_sfx(1100, 350), 0.55)
            au.add(tt + 0.06, bell(note(88), 0.6), 0.35)
    end = INTRO + RACE
    au.add(end, boom(1.1), 0.5)
    au.add(end, fanfare(74), 0.7)
    for i in range(3):
        au.add(end + 0.2 + i * 0.18, pop_sfx(900 + i * 200, 300), 0.5)
    o0 = INTRO + RACE + HOLD
    au.add(o0, whoosh(0.5), 0.45)
    au.add(o0 + 0.2, pop_sfx(), 0.55)
    au.add(o0 + 0.55, pop_sfx(1000, 320), 0.55)
    au.add(o0 + 0.2, chord_stab([65, 69, 72, 77], 1.6), 0.45)
    wav = os.path.join(OUT, "_v2b.wav")
    au.save(wav)
    mux(os.path.join(OUT, "_v2b.mp4"), wav, os.path.join(OUT, "2_سباق_البيانات_نسخة2.mp4"))
    print("done", dur, "overtakes", sum(1 for e in events if e[1] == "over"))


if __name__ == "__main__":
    main()
