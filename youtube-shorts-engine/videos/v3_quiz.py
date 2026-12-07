"""Video 3: flag quiz - 8 questions, each harder than the last."""
import math
from common import *

QS = [  # flag, options (4), correct index, difficulty, fact
    ("jp", ["الصين", "كوريا الجنوبية", "اليابان", "فيتنام"], 2, 0, "الدائرة الحمراء ترمز للشمس"),
    ("br", ["البرازيل", "البرتغال", "الأرجنتين", "كولومبيا"], 0, 0, "فيه 27 نجمة تمثل الولايات والعاصمة"),
    ("kw", ["الإمارات", "الأردن", "السودان", "الكويت"], 3, 1, "يشبه علم الإمارات لكن الأسود شبه منحرف"),
    ("bh", ["قطر", "البحرين", "تونس", "عمان"], 1, 1, "الرؤوس الخمسة ترمز لأركان الإسلام"),
    ("jo", ["فلسطين", "السودان", "الأردن", "الكويت"], 2, 1, "الفرق عن علم فلسطين: النجمة السباعية"),
    ("td", ["رومانيا", "تشاد", "أندورا", "مولدوفا"], 1, 2, "شبه مطابق لعلم رومانيا تماما"),
    ("mc", ["إندونيسيا", "بولندا", "سنغافورة", "موناكو"], 3, 2, "نفس ألوان إندونيسيا والفرق في المقاس فقط"),
    ("ci", ["أيرلندا", "ساحل العاج", "إيطاليا", "النيجر"], 1, 2, "مقلوب علم أيرلندا بالضبط"),
]
DIFF = [("سهل", (60, 200, 110)), ("متوسط", (255, 190, 50)), ("صعب جدا", (255, 70, 80))]
LETTERS = ["أ", "ب", "ج", "د"]

INTRO = 2.6
QDUR = 5.8
T_FLAG = 0.0
T_TIMER = 0.6
TIMER = 3.5
T_REVEAL = T_TIMER + TIMER
OUTRO = 5.0

FLAG_W = 660
FLAG_Y = 640
OPT_Y = [1130, 1275, 1420, 1565]
OPT_W, OPT_H = 900, 122


def main():
    dur = INTRO + QDUR * len(QS) + OUTRO
    nframes = int(dur * FPS)
    bg = vertical_gradient((30, 16, 64), (8, 6, 22), 0.55)

    title1 = text_img("خمن الدولة", 120, path=KUFI, glow=14, glow_color=(120, 90, 255), shadow=5)
    title2 = text_img("من العلم", 120, (255, 215, 80), path=KUFI, glow=14, glow_color=(255, 140, 40), shadow=5)
    intro_sub = text_img("8 أعلام وكل سؤال أصعب من اللي قبله", 52, (220, 220, 255))
    intro_q = text_img("كم بتجيب؟", 72, (255, 255, 255), stroke=4, stroke_color=(30, 10, 60))
    ask = text_img("وش هذي الدولة؟", 64, (255, 255, 255), shadow=3)
    opt_txt = [[text_img(o, 56, (255, 255, 255)) for o in q[1]] for q in QS]
    letters = [text_img(l, 46, (255, 255, 255)) for l in LETTERS]
    box_n = rounded_box(OPT_W, OPT_H, 34, (38, 30, 80, 240), (120, 100, 220, 160), 3, shadow=6)
    box_ok = rounded_box(OPT_W, OPT_H, 34, (34, 160, 90, 255), (140, 255, 180, 255), 5, shadow=6)
    box_bad = rounded_box(OPT_W, OPT_H, 34, (30, 24, 60, 200), (80, 70, 130, 120), 3, shadow=6)
    circle = glow_dot(32, (255, 255, 255), 0)
    num_cache = {k: text_img(str(k), 78, (255, 255, 255), path=INTER) for k in range(0, 5)}

    events = []
    w = Writer(os.path.join(OUT, "_v3_video.mp4"))
    for fr in range(nframes):
        t = fr / FPS
        f = pygame.Surface((W, H))
        f.blit(bg, (0, 0))
        # floating background dots
        for i in range(24):
            x = (i * 137 + t * (20 + i % 5 * 8)) % (W + 100) - 50
            y = (i * 263) % H
            pygame.draw.circle(f, (45, 34, 92), (int(x), int(y)), 4 + i % 4 * 3)

        if t < INTRO:
            k = t / INTRO
            blit_center(f, emoji_img("🌍", 230), W / 2, 520, scale=ease_out_back(t / 0.5),
                        alpha=255 * clamp((INTRO - t) / 0.3))
            a = 255 * clamp((INTRO - t) / 0.3)
            blit_center(f, title1, W / 2, 820, scale=ease_out_back((t - 0.1) / 0.45), alpha=a)
            blit_center(f, title2, W / 2, 980, scale=ease_out_back((t - 0.25) / 0.45), alpha=a)
            blit_center(f, intro_sub, W / 2, 1160, alpha=a * clamp((t - 0.5) / 0.3))
            blit_center(f, intro_q, W / 2, 1320, alpha=a * clamp((t - 0.9) / 0.3),
                        scale=1 + 0.05 * math.sin(t * 9))
            if fr == 0:
                events.append((0.0, "intro"))
        elif t < INTRO + QDUR * len(QS):
            qi = int((t - INTRO) / QDUR)
            lt = t - INTRO - qi * QDUR
            code, opts, ans, diff, fact = QS[qi]
            if lt < 1 / FPS:
                events.append((t, "q"))
            exit_a = 255 * clamp((QDUR - lt) / 0.25)

            # header: progress
            hdr = text_img(f"السؤال {qi + 1} من {len(QS)}", 50, (200, 195, 255))
            blit_center(f, hdr, W / 2, 120)
            n = len(QS)
            for i in range(n):
                x = W / 2 + (n - 1) / 2 * 46 - i * 46
                col = (255, 215, 80) if i < qi else (255, 255, 255) if i == qi else (70, 60, 120)
                pygame.draw.circle(f, col, (int(x), 190), 13 if i == qi else 10)
            dname, dcol = DIFF[diff]
            pill = rounded_box(250, 64, 32, tuple(dcol) + (255,))
            blit_center(f, pill, W / 2, 275, scale=ease_out_back(lt / 0.35))
            blit_center(f, text_img(dname, 40, (20, 10, 30)), W / 2, 273, scale=ease_out_back(lt / 0.35))
            blit_center(f, ask, W / 2, 365, alpha=exit_a)

            # flag card
            fl = flag_rect(code, FLAG_W, 26, 5, (255, 255, 255))
            sc = ease_out_back(lt / 0.45)
            shadow = rounded_box(FLAG_W, int(FLAG_W * 0.75), 26, (0, 0, 0, 0), shadow=14)
            blit_center(f, shadow, W / 2, FLAG_Y + 10, scale=sc, alpha=exit_a)
            wob = 0.015 * math.sin(lt * 3)
            blit_center(f, fl, W / 2, FLAG_Y, scale=sc * (1 + wob), alpha=exit_a)

            # timer
            if T_TIMER <= lt < T_REVEAL + 0.4:
                rem = clamp(1 - (lt - T_TIMER) / TIMER)
                c = (int(255 * (1 - rem) + 60 * rem), int(180 * rem + 60), 90)
                bw = 860 * rem
                pygame.draw.rect(f, (40, 32, 84), (W / 2 - 430, 1010, 860, 18), border_radius=9)
                pygame.draw.rect(f, c, (W / 2 - bw / 2, 1010, bw, 18), border_radius=9)
                secs = max(0, math.ceil((T_REVEAL - lt) - 1e-6)) if lt < T_REVEAL else 0
                blit_center(f, glow_dot(60, c, 0), W / 2, 935)
                blit_center(f, glow_dot(52, (20, 14, 44), 0), W / 2, 935)
                pulse = 1 + 0.18 * (1 - ((T_REVEAL - lt) % 1.0)) if lt < T_REVEAL else 1
                blit_center(f, num_cache[min(secs, 4)], W / 2, 931, scale=pulse)

            # options
            for i in range(4):
                y = OPT_Y[i]
                oa = ease_out_back((lt - 0.2 - i * 0.08) / 0.4)
                box = box_n
                if lt >= T_REVEAL:
                    box = box_ok if i == ans else box_bad
                pop = 1.0
                if lt >= T_REVEAL and i == ans:
                    pop = 1 + 0.06 * (1 - ease_out_cubic((lt - T_REVEAL) / 0.4))
                a = exit_a if not (lt >= T_REVEAL and i != ans) else exit_a * 0.55
                blit_center(f, box, W / 2, y, scale=oa * pop, alpha=a)
                if oa > 0.5:
                    xr = W / 2 + OPT_W / 2 - 65
                    blit_center(f, circle, xr, y, alpha=a * 0.18)
                    blit_center(f, letters[i], xr, y - 3, alpha=a)
                    tx = opt_txt[qi][i]
                    blit_center(f, tx, xr - 60 - tx.get_width() / 2, y - 3, alpha=a)
                    if lt >= T_REVEAL and i == ans:
                        blit_center(f, emoji_img("✅", 62), W / 2 - OPT_W / 2 + 70, y,
                                    scale=ease_out_back((lt - T_REVEAL) / 0.35), alpha=a)

            # fact after reveal
            if lt >= T_REVEAL + 0.15:
                ft = lt - T_REVEAL - 0.15
                fx = text_img(fact, 44, (255, 230, 140))
                fbw = fx.get_width() + 140
                fb = rounded_box(fbw, 100, 30, (18, 12, 44, 240), (255, 210, 90, 180), 3)
                blit_center(f, fb, W / 2, 1745, scale=ease_out_back(ft / 0.35), alpha=exit_a)
                blit_center(f, emoji_img("💡", 50), W / 2 + fbw / 2 - 50, 1745, alpha=exit_a,
                            scale=ease_out_back(ft / 0.35))
                blit_center(f, fx, W / 2 - 25, 1742, alpha=exit_a, scale=ease_out_back(ft / 0.35))
            else:
                hint = text_img("اكتب إجابتك قبل ما يخلص الوقت", 42, (170, 160, 230))
                blit_center(f, hint, W / 2, 1745, alpha=exit_a * clamp((lt - 0.6) / 0.3))
        else:
            ot = t - INTRO - QDUR * len(QS)
            if ot < 1 / FPS:
                events.append((t, "outro"))
            blit_center(f, text_img("كم جبت من 8؟", 110, (255, 255, 255), path=SANS, glow=12,
                                    glow_color=(130, 100, 255), shadow=5), W / 2, 420,
                        scale=ease_out_back(ot / 0.5))
            rows = [("8 من 8", "عبقري جغرافيا", "🧠", (255, 215, 80)),
                    ("5 إلى 7", "ممتاز", "🔥", (90, 220, 140)),
                    ("2 إلى 4", "تحتاج تذاكر", "📚", (110, 180, 255)),
                    ("0 إلى 1", "أكيد كنت تجرب", "😅", (255, 110, 120))]
            for i, (score, lbl, em, col) in enumerate(rows):
                y = 700 + i * 170
                k = ease_out_back((ot - 0.3 - i * 0.15) / 0.4)
                box = rounded_box(880, 140, 36, (30, 24, 70, 240), tuple(col) + (200,), 4, shadow=6)
                blit_center(f, box, W / 2, y, scale=k)
                if k > 0.5:
                    blit_center(f, text_img(score, 56, col), W / 2 + 270, y - 3, scale=k)
                    blit_center(f, text_img(lbl, 56, (255, 255, 255)), W / 2 - 80, y - 3, scale=k)
                    blit_center(f, emoji_img(em, 72), W / 2 - 360, y, scale=k)
            a = 255 * clamp((ot - 1.2) / 0.4)
            blit_center(f, text_img("اكتب نتيجتك في التعليقات", 64, (255, 215, 80), stroke=4,
                                    stroke_color=(20, 10, 40)), W / 2 + 40, 1480, alpha=a)
            blit_center(f, emoji_img("👇", 72), W / 2 - 450, 1480 + 8 * math.sin(ot * 8), alpha=a)
            blit_center(f, text_img("وتابع عشان التحدي الجاي أصعب", 50, (210, 205, 255)), W / 2, 1600, alpha=a)

        w.write(f)
        if fr % 300 == 0:
            print("frame", fr, flush=True)
    w.close()

    au = Audio(dur)
    mus = music_loop(dur, bpm=100, prog=((55, 59, 62), (52, 55, 59), (48, 52, 55), (50, 54, 57)),
                     pad_vol=0.2, bass_vol=0.28)
    au.add_music(mus, vol=0.33, fade_out=2.5)
    for t, kind in events:
        if kind == "intro":
            au.add(0.0, whoosh(0.6), 0.5)
            au.add(0.2, chord_stab([67, 71, 74, 79], 1.4), 0.6)
        elif kind == "q":
            au.add(t, whoosh(0.45), 0.35)
            au.add(t + 0.05, pluck(note(79), 0.4), 0.3)
            # clock ticks during the timer, faster in the final second
            tt = T_TIMER
            while tt < T_REVEAL - 1e-6:
                last = (T_REVEAL - tt) <= 1.0
                au.add(t + tt, tick(2400 if int(tt * 2) % 2 == 0 else 1800, 0.03), 0.5)
                tt += 0.25 if last else 0.5
            au.add(t + T_REVEAL, bell(note(84), 0.8), 0.55)
            au.add(t + T_REVEAL + 0.11, bell(note(91), 1.0), 0.55)
        elif kind == "outro":
            au.add(t, fanfare(67), 0.7)
            au.add(t + 0.4, chord_stab([55, 59, 62, 67, 71], 2.0), 0.4)
    wav = os.path.join(OUT, "_v3_audio.wav")
    au.save(wav)
    mux(os.path.join(OUT, "_v3_video.mp4"), wav, os.path.join(OUT, "3_تحدي_الأعلام.mp4"))
    print("done", dur)


if __name__ == "__main__":
    main()
