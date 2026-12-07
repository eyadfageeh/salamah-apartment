"""Video 2: bar-chart race - most populous Arab countries 1952 -> 2007 (Gapminder data)."""
import math
import plotly.express as px
from scipy.interpolate import PchipInterpolator
from common import *

C = {  # gapminder name: (flag, arabic, bar colour)
    "Egypt": ("eg", "مصر", (239, 83, 80)),
    "Morocco": ("ma", "المغرب", (255, 152, 0)),
    "Algeria": ("dz", "الجزائر", (102, 187, 106)),
    "Sudan": ("sd", "السودان", (41, 182, 246)),
    "Iraq": ("iq", "العراق", (171, 71, 188)),
    "Yemen, Rep.": ("ye", "اليمن", (255, 202, 40)),
    "Saudi Arabia": ("sa", "السعودية", (0, 200, 140)),
    "Syria": ("sy", "سوريا", (236, 64, 122)),
    "Tunisia": ("tn", "تونس", (255, 112, 67)),
    "Somalia": ("so", "الصومال", (79, 195, 247)),
    "Libya": ("ly", "ليبيا", (156, 204, 101)),
    "Jordan": ("jo", "الأردن", (149, 117, 205)),
    "Lebanon": ("lb", "لبنان", (77, 208, 225)),
    "Mauritania": ("mr", "موريتانيا", (174, 213, 129)),
    "Kuwait": ("kw", "الكويت", (100, 181, 246)),
    "Oman": ("om", "عُمان", (229, 115, 115)),
    "West Bank and Gaza": ("ps", "فلسطين", (129, 199, 132)),
    "Bahrain": ("bh", "البحرين", (240, 98, 146)),
}

TOP = 10
ROW = 118
Y0 = 420
INTRO = 2.6
RACE = 40.0
HOLD = 1.2
OUTRO = 5.0
Y_START, Y_END = 1952, 2007

FLAG_X = 985
NAME_R = 915
BAR_R = 700
BAR_MAX = 470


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
    bg = vertical_gradient((16, 20, 44), (6, 8, 18), 0.5)

    title = text_img("أكثر الدول العربية سكانا", 76, path=KUFI, glow=10, glow_color=(80, 160, 255), shadow=4)
    sub = text_img("من 1952 إلى 2007، بالمليون نسمة", 44, (170, 200, 255))
    source = text_img("المصدر: بيانات جاب مايندر", 32, (150, 160, 190))
    hook1 = text_img("مصر الأولى", 64, (255, 255, 255), stroke=4, stroke_color=(10, 10, 30))
    hook2 = text_img("لكن مين بيصير الثاني؟", 64, (255, 220, 90), stroke=4, stroke_color=(10, 10, 30))
    flags = {n: flag_rect(C[n][0], 104, 12, 2) for n in names}
    labels = {n: text_img(C[n][1], 46, (255, 255, 255)) for n in names}

    ypos = {}
    alpha = {}
    vmax_s = None
    prev_order = None
    toasts = []          # (t, surf)
    last_toast = -10
    events = []
    year_ticks = []
    last_year = None

    w = Writer(os.path.join(OUT, "_v2_video.mp4"))
    for fr in range(nframes):
        t = fr / FPS
        p = clamp((t - INTRO) / RACE)
        year_f = Y_START + (Y_END - Y_START) * p
        vals = {n: float(interp[n](year_f)) for n in names}
        order = sorted(names, key=lambda n: -vals[n])
        rank = {n: i for i, n in enumerate(order)}
        vmax = vals[order[0]]
        vmax_s = vmax if vmax_s is None else vmax_s + (vmax - vmax_s) * 0.25

        # overtakes within the visible top 8
        if prev_order is not None and INTRO < t < INTRO + RACE:
            for n in order[:8]:
                if rank[n] < prev_order.index(n):
                    passed = prev_order[rank[n]]
                    if t - last_toast > 1.4 and vals[n] > 3e6:
                        msg = f"{C[n][1]} تتجاوز {C[passed][1]}"
                        toasts.append((t, n, passed, text_img(msg, 54, (255, 255, 255))))
                        last_toast = t
                        events.append((t, "over"))
        prev_order = order

        yi = int(year_f)
        if INTRO <= t <= INTRO + RACE and yi != last_year:
            year_ticks.append(t)
            last_year = yi

        f = pygame.Surface((W, H))
        f.blit(bg, (0, 0))

        # grid lines (every 10 or 20 million)
        step = 10e6 if vmax_s < 60e6 else 20e6
        g = step
        while g < vmax_s * 1.02:
            x = BAR_R - BAR_MAX * g / vmax_s
            pygame.draw.line(f, (40, 48, 80), (x, Y0 - 70), (x, Y0 + TOP * ROW - 30), 2)
            lbl = text_img(f"{int(g / 1e6)}", 30, (120, 130, 175), path=INTER)
            blit_center(f, lbl, x, Y0 - 88)
            g += step

        # bars (draw lower ranks first so climbers pass on top)
        for n in sorted(names, key=lambda n: -rank[n]):
            target = Y0 + rank[n] * ROW
            if n not in ypos:
                ypos[n] = target
            ypos[n] += (target - ypos[n]) * 0.18
            y = ypos[n]
            vis = 1.0 if rank[n] < TOP else 0.0
            alpha[n] = alpha.get(n, vis) + (vis - alpha.get(n, vis)) * 0.2
            if alpha[n] < 0.02 or y > Y0 + TOP * ROW + 40:
                continue
            intro_k = ease_out_cubic((t - 0.15 - rank[n] * 0.07) / 0.6)
            a = 255 * alpha[n] * intro_k
            L = BAR_MAX * vals[n] / vmax_s * intro_k
            col = C[n][2]
            bar = pygame.Surface((max(4, int(L)), 88), pygame.SRCALPHA)
            # vertical gradient bar
            for k in range(88):
                m = 1.15 - 0.35 * k / 88
                pygame.draw.line(bar, tuple(min(255, int(v * m)) for v in col) + (255,), (0, k), (bar.get_width(), k))
            pygame.draw.rect(bar, (255, 255, 255, 50), (0, 0, bar.get_width(), 6))
            bar.set_alpha(int(a))
            f.blit(bar, (BAR_R - L, y - 44))
            blit_center(f, flags[n], FLAG_X, y, alpha=a)
            lb = labels[n]
            blit_center(f, lb, NAME_R - lb.get_width() / 2, y, alpha=a)
            val = text_img(f"{vals[n] / 1e6:.1f} مليون", 38, (235, 240, 255))
            blit_center(f, val, BAR_R - L - 16 - val.get_width() / 2, y, alpha=a)
            if rank[n] < 3 and t > INTRO + RACE:
                medal = "🥇🥈🥉"[rank[n]]
                blit_center(f, emoji_img(medal, 54), FLAG_X - 58, y + 22,
                            scale=ease_out_back((t - INTRO - RACE - rank[n] * 0.15) / 0.4))

        # header
        blit_center(f, title, W / 2, 150)
        blit_center(f, sub, W / 2, 250)

        # big year
        yr = text_img(str(int(year_f)), 210, (255, 255, 255), path=INTER, glow=12, glow_color=(70, 130, 255))
        ya = 230 * clamp((t - INTRO + 0.3) / 0.4) * (1 - clamp((t - INTRO - RACE - HOLD + 0.2) / 0.4))
        blit_center(f, yr, 300, 1700, alpha=ya)
        # progress bar
        pygame.draw.rect(f, (40, 46, 80), (90, 1830, 900, 12), border_radius=6)
        pygame.draw.rect(f, (90, 160, 255), (990 - 900 * p, 1830, 900 * p, 12), border_radius=6)
        blit_center(f, source, 800, 1885)

        # intro hook
        if t < INTRO:
            a = 255 * clamp((INTRO - t) / 0.3) * clamp(t / 0.25)
            box = rounded_box(820, 220, 40, (10, 14, 40, 235), (90, 160, 255, 160), 4, shadow=8)
            blit_center(f, box, W / 2, 1720, alpha=a, scale=ease_out_back(t / 0.4))
            blit_center(f, hook1, W / 2, 1670, alpha=a)
            blit_center(f, hook2, W / 2, 1775, alpha=a)

        # overtake toast
        if toasts and t < INTRO + RACE + 0.8:
            t0, n, passed, tx = toasts[-1]
            age = t - t0
            if age < 1.6:
                a = 255 * clamp((1.6 - age) / 0.3)
                sc = ease_out_back(age / 0.3)
                bw = tx.get_width() + 170
                box = rounded_box(bw, 110, 30, (20, 24, 56, 235), C[n][2], 3)
                blit_center(f, box, 640, 1560, alpha=a, scale=sc)
                fl = flag_rect(C[n][0], 80, 8, 2)
                blit_center(f, fl, 640 + bw / 2 * sc - 60, 1560, alpha=a, scale=sc)
                blit_center(f, tx, 640 + bw / 2 * sc - 120 - tx.get_width() / 2 * sc, 1560, alpha=a, scale=sc)

        # outro CTA
        ot = t - (INTRO + RACE + HOLD)
        if ot > 0:
            a = 255 * clamp(ot / 0.4)
            box = rounded_box(940, 250, 44, (12, 16, 44, 240), (255, 210, 80, 200), 4, shadow=10)
            blit_center(f, box, W / 2, 1640, alpha=a, scale=ease_out_back(ot / 0.5))
            blit_center(f, text_img("تتوقع مين الثاني في 2050؟", 62, (255, 220, 90), stroke=3,
                                    stroke_color=(10, 10, 30)), W / 2, 1585, alpha=a)
            blit_center(f, text_img("اكتب توقعك في التعليقات", 54, (255, 255, 255)), W / 2 + 35, 1690, alpha=a)
            blit_center(f, emoji_img("👇", 64), W / 2 - 330, 1690 + 6 * math.sin(ot * 8), alpha=a)

        w.write(f)
        if fr % 300 == 0:
            print("frame", fr, flush=True)
    w.close()

    au = Audio(dur)
    au.add(0.0, whoosh(0.7), 0.5)
    au.add(0.25, chord_stab([57, 60, 64, 69], 1.2), 0.5)
    mus = music_loop(dur - INTRO + 0.4, bpm=120, prog=((50, 53, 57), (46, 50, 53), (53, 57, 60), (48, 52, 55)),
                     four_floor=True, pad_vol=0.16, bass_vol=0.32)
    au.add_music(mus, vol=0.45, start=INTRO - 0.4, fade_out=2.5)
    au.add(INTRO - 0.8, riser(0.8), 0.4)
    for tt in year_ticks:
        au.add(tt, tick(2600, 0.02), 0.12)
    for tt, kind in events:
        au.add(tt, whoosh(0.45), 0.35)
        au.add(tt + 0.05, bell(note(84), 0.6), 0.35)
    end = INTRO + RACE
    au.add(end, boom(1.2), 0.5)
    au.add(end, fanfare(74), 0.7)
    au.add(end + HOLD, chord_stab([62, 66, 69, 74], 1.5), 0.5)
    wav = os.path.join(OUT, "_v2_audio.wav")
    au.save(wav)
    mux(os.path.join(OUT, "_v2_video.mp4"), wav, os.path.join(OUT, "2_سباق_البيانات_السكان.mp4"))
    print("done", dur, "overtakes", len(events))


if __name__ == "__main__":
    main()
