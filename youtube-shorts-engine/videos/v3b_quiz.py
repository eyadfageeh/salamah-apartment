"""Video 3 - new bright look: flag quiz, game-show style, everything on the beat (120 BPM)."""
import math, random
from style import *

QS = [  # flag, options (RTL order: top-right, top-left, bottom-right, bottom-left), correct, difficulty, fact
    ("jp", ["الصين", "كوريا الجنوبية", "اليابان", "فيتنام"], 2, 0, "الدائرة الحمراء ترمز للشمس"),
    ("br", ["البرازيل", "البرتغال", "الأرجنتين", "كولومبيا"], 0, 0, "فيه 27 نجمة تمثل الولايات والعاصمة"),
    ("kw", ["الإمارات", "الأردن", "السودان", "الكويت"], 3, 1, "يشبه علم الإمارات لكن الأسود شبه منحرف"),
    ("bh", ["قطر", "البحرين", "تونس", "عمان"], 1, 1, "الرؤوس الخمسة ترمز لأركان الإسلام"),
    ("jo", ["فلسطين", "السودان", "الأردن", "الكويت"], 2, 1, "الفرق عن علم فلسطين: النجمة السباعية"),
    ("td", ["رومانيا", "تشاد", "أندورا", "مولدوفا"], 1, 2, "شبه مطابق لعلم رومانيا تماما!"),
    ("mc", ["إندونيسيا", "بولندا", "سنغافورة", "موناكو"], 3, 2, "نفس ألوان إندونيسيا والفرق في المقاس فقط"),
    ("ci", ["أيرلندا", "ساحل العاج", "إيطاليا", "النيجر"], 1, 2, "مقلوب علم أيرلندا بالضبط"),
]
DIFF = [("سهل", MINT), ("متوسط", SUN), ("صعب جدا", CORAL)]
THEMES = [((118, 70, 255), (138, 96, 255), (255, 190, 255)),
          ((14, 160, 196), (36, 184, 218), (200, 255, 255)),
          ((255, 92, 108), (255, 118, 130), (255, 225, 205)),
          ((38, 112, 255), (66, 140, 255), (205, 230, 255))]
OPT_COL = [CORAL, SKY, SUN, MINT]
POS = [(745, 1170), (300, 1170), (745, 1350), (300, 1350)]
BEAT = 0.5
INTRO = 6 * BEAT
QDUR = 12 * BEAT
OUTRO = 10 * BEAT
LOOPF = 0.45
T_FLIP, T_OPT, T_TIMER, T_REVEAL, T_FACT = 0.25, 1 * BEAT, 2 * BEAT, 9 * BEAT, 9.5 * BEAT
TRANS = 0.35


def theme_bg(i, angle):
    c1, c2, g = THEMES[i % len(THEMES)]
    return sunburst_bg(c1, c2, angle, cy=640, glow=g)


def main():
    dur = INTRO + QDUR * len(QS) + OUTRO
    nframes = int(dur * FPS)
    rng = random.Random(4)

    # assets
    t1 = sticker_text("خمن الدولة", 160, WHITE, ow=14, shadow=12, rot=-3)
    t2 = sticker_text("من العلم", 160, SUN, ow=14, shadow=12, rot=2)
    sub_t = text_img("8 أعلام وكل سؤال أصعب من اللي قبله", 44, INK, path=BALOO)
    sub_c = card(sub_t.get_width() + 70, 96, 32, WHITE, ow=6, depth=10).copy()
    sub_c.blit(sub_t, sub_t.get_rect(center=(sub_c.get_width() / 2, 54)))
    howmany = sticker_text("كم بتجيب؟", 110, WHITE, ow=10, shadow=8)
    ask = sticker_text("وش هذي الدولة؟", 92, WHITE, rot=1)
    flags = {q[0]: flag_card(q[0], 700, rot=-3) for q in QS}
    diff_c = {}
    for i, (nm, col) in enumerate(DIFF):
        c = card(200, 70, 35, col, ow=5, depth=8).copy()
        tt = text_img(nm, 40, INK, path=BALOO)
        c.blit(tt, tt.get_rect(center=(c.get_width() / 2, 40)))
        diff_c[i] = rot(c, -6)
    btn = {}
    for qi, q in enumerate(QS):
        for i, name in enumerate(q[1]):
            for state, col in (("n", OPT_COL[i]), ("ok", MINT), ("bad", (160, 152, 205))):
                b = card(400, 140, 36, col, ow=6, depth=12).copy()
                tx = sticker_text(name, 54 if len(name) < 10 else 46, WHITE, path=BALOO, ow=4, shadow=3)
                b.blit(tx, tx.get_rect(center=(b.get_width() / 2, 6 + 70 - 4)))
                if state == "bad":
                    b.set_alpha(190)
                btn[(qi, i, state)] = b
    facts = {}
    for qi, q in enumerate(QS):
        ft = text_img(q[4], 38, INK, path=BALOO)
        c = card(ft.get_width() + 120, 96, 30, WHITE, ow=5, depth=8).copy()
        c.blit(ft, ft.get_rect(center=(c.get_width() / 2 - 25, 53)))
        e = emoji_img("💡", 50)
        c.blit(e, e.get_rect(center=(c.get_width() - 50, 53)))
        facts[qi] = c
    check = burst(64, 52, 14, SUN, ow=6, rot=5)
    head = {}
    for qi in range(len(QS)):
        c = card(250, 74, 37, WHITE, ow=5, depth=8).copy()
        tt = text_img(f"سؤال {qi + 1} من {len(QS)}", 40, INK, path=BALOO)
        c.blit(tt, tt.get_rect(center=(c.get_width() / 2, 40)))
        head[qi] = c

    # outro assets
    o_title = sticker_text("كم جبت من 8؟", 130, WHITE, ow=12, shadow=10)
    rows = [("8 من 8", "عبقري جغرافيا", "🧠", SUN), ("5 إلى 7", "ممتاز", "🔥", MINT),
            ("2 إلى 4", "تحتاج تذاكر", "📚", SKY), ("0 إلى 1", "أكيد كنت تجرب", "😅", CORAL)]
    row_s = []
    for sc, lb, em, col in rows:
        c = card(820, 130, 36, WHITE, ow=6, depth=12).copy()
        pill = card(230, 86, 30, col, ow=5, depth=6, gloss=False)
        c.blit(pill, pill.get_rect(midright=(c.get_width() - 22, 66)))
        st = sticker_text(sc, 46, WHITE, path=BALOO, ow=4, shadow=0)
        c.blit(st, st.get_rect(center=(c.get_width() - 22 - pill.get_width() / 2 + 6, 62)))
        lt_ = text_img(lb, 52, INK, path=BALOO)
        c.blit(lt_, lt_.get_rect(center=(c.get_width() / 2 - 40, 62)))
        e = emoji_img(em, 70)
        c.blit(e, e.get_rect(center=(80, 66)))
        row_s.append(c)
    cta_t = text_img("اكتب نتيجتك بالتعليقات", 48, INK, path=BALOO)
    cta = card(cta_t.get_width() + 150, 110, 36, SUN, ow=6, depth=10).copy()
    cta.blit(cta_t, cta_t.get_rect(center=(cta.get_width() / 2 + 30, 58)))
    cta.blit(emoji_img("👇", 58), (32, 24))
    follow = sticker_text("وتابع عشان التحدي الجاي أصعب", 60, WHITE, ow=6, shadow=5)

    def draw_intro(f, t, xoff=0.0):
        blit_center(f, emoji_img("🌍", 220), W / 2 + xoff, 440 + 10 * math.sin(t * 4), scale=ease_out_back(t / 0.4))
        blit_center(f, t1, W / 2 + xoff, 740, scale=ease_out_back((t - BEAT) / 0.35))
        blit_center(f, t2, W / 2 + xoff, 920, scale=ease_out_back((t - 2 * BEAT) / 0.35))
        blit_center(f, sub_c, W / 2 + xoff, 1110, scale=ease_out_back((t - 3 * BEAT) / 0.35))
        blit_center(f, howmany, W / 2 + xoff, 1300, scale=ease_out_back((t - 4 * BEAT) / 0.35) * (1 + 0.04 * math.sin(t * 9)))

    def draw_q(f, qi, lt, xoff=0.0):
        code, opts, ans, diff, fact = QS[qi]
        blit_center(f, diff_c[diff], 170 + xoff, 150, scale=ease_out_back((lt - 0.1) / 0.35))
        # flag flip-in
        fk = ease_out_back((lt - T_FLIP) / 0.4)
        if fk > 0.01:
            fs = flags[code]
            fs = pygame.transform.smoothscale(fs, (max(2, int(fs.get_width() * fk)), fs.get_height()))
            bob = 6 * math.sin(lt * 2.5)
            f.blit(fs, fs.get_rect(center=(W / 2 + xoff, 600 + bob)))
        # timer badge
        if lt >= T_TIMER - 0.25:
            rem = clamp(1 - (lt - T_TIMER) / (T_REVEAL - T_TIMER))
            col = MINT if rem > 0.55 else SUN if rem > 0.25 else CORAL
            secs = max(0, math.ceil((T_REVEAL - lt) - 1e-6))
            beat_ph = ((lt - T_TIMER) % BEAT) / BEAT if lt < T_REVEAL else 1
            pb = pie_badge(rem, col, 140, min(secs, 4) if lt < T_REVEAL else 0)
            blit_center(f, pb, 905 + xoff, 330, scale=ease_out_back((lt - T_TIMER + 0.25) / 0.3) * (1 + 0.08 * (1 - beat_ph)))
        blit_center(f, ask, W / 2 + xoff, 1000, scale=ease_out_back((lt - 0.35) / 0.35))
        # answers
        for i in range(4):
            x, y = POS[i]
            k = ease_out_back((lt - T_OPT - i * BEAT / 2) / 0.3)
            if k <= 0.01:
                continue
            if lt >= T_REVEAL:
                st = "ok" if i == ans else "bad"
            else:
                st = "n"
            b = btn[(qi, i, st)]
            sc = k
            dx = 0
            if lt >= T_REVEAL:
                r = lt - T_REVEAL
                if i == ans:
                    sc *= 1 + 0.12 * (1 - ease_out_cubic(r / 0.4)) + 0.05
                    blit_center(f, radial_glow(300, (255, 255, 170), 170), x + xoff, y, scale=ease_out_back(r / 0.3))
                elif r < 0.35:
                    dx = math.sin(r * 70) * 14 * (1 - r / 0.35)
            blit_center(f, b, x + dx + xoff, y + 4, scale=sc)
            if lt >= T_REVEAL and i == ans:
                r = lt - T_REVEAL
                ck = ease_out_back((r - 0.1) / 0.3)
                cx_, cy_ = x - 205 + xoff, y - 62
                if ck > 0.01:
                    spr = pygame.transform.rotozoom(check, r * 30, ck)
                    f.blit(spr, spr.get_rect(center=(cx_, cy_)))
                    if ck > 0.6:
                        pts = [(cx_ - 24, cy_ + 2), (cx_ - 6, cy_ + 20), (cx_ + 26, cy_ - 18)]
                        pygame.draw.lines(f, INK, False, pts, 18)
                        pygame.draw.lines(f, WHITE, False, pts, 9)
        if lt >= T_FACT:
            blit_center(f, facts[qi], W / 2 + xoff, 1545, scale=ease_out_back((lt - T_FACT) / 0.35))

    def draw_outro(f, ot):
        blit_center(f, o_title, W / 2, 300, scale=ease_out_back(ot / 0.4))
        for i, r in enumerate(row_s):
            blit_center(f, r, W / 2, 560 + i * 170, scale=ease_out_back((ot - (1 + i) * BEAT / 2 - 0.2) / 0.35))
        blit_center(f, cta, W / 2, 1290, scale=ease_out_back((ot - 3.5 * BEAT) / 0.35) * (1 + 0.03 * math.sin(ot * 8)))
        blit_center(f, follow, W / 2, 1440, scale=ease_out_back((ot - 4.5 * BEAT) / 0.35))

    confetti = Confetti(0, rng)
    first = None
    events = []
    w = Writer(os.path.join(OUT, "_v3b.mp4"))
    for fr in range(nframes):
        t = fr / FPS
        ang = t * 10
        if t < INTRO:
            f = theme_bg(0, ang)
            draw_intro(f, t)
        elif t < INTRO + QDUR * len(QS):
            qi = int((t - INTRO) / QDUR)
            lt = t - INTRO - qi * QDUR
            if lt < TRANS:  # slide transition (old content out left, new in from right)
                k = ease_in_out(lt / TRANS)
                f = theme_bg(qi, ang)
                prev = theme_bg(qi - 1, ang) if qi > 0 else theme_bg(0, ang)
                prev.set_alpha(int(255 * (1 - k)))
                f.blit(prev, (0, 0))
                if qi == 0:
                    draw_intro(f, INTRO + lt, -W * k)
                else:
                    draw_q(f, qi - 1, QDUR + lt, -W * k)
                draw_q(f, qi, lt, W * (1 - k))
                # ink wipe band for punch
                bx = W * (1 - k) - 40
                pygame.draw.polygon(f, INK, [(bx, 0), (bx + 60, 0), (bx - 40, H), (bx - 100, H)])
            else:
                f = theme_bg(qi, ang)
                draw_q(f, qi, lt)
            if T_REVEAL <= lt < T_REVEAL + 1 / FPS:
                x, y = POS[QS[qi][2]]
                confetti.burst(rng, x, y, 45)
            # header (static, over everything)
            blit_center(f, head[qi], W / 2, 130)
            for i in range(len(QS)):
                x = W / 2 + (len(QS) - 1) / 2 * 40 - i * 40
                done = i < qi or (i == qi and lt >= T_REVEAL)
                col = SUN if done else WHITE if i == qi else (255, 255, 255)
                r = 13 if i == qi else 10
                if done or i == qi:
                    pygame.draw.circle(f, INK, (int(x), 215), r + 4)
                    pygame.draw.circle(f, col, (int(x), 215), r)
                else:
                    pygame.draw.circle(f, WHITE, (int(x), 215), r, 3)
            confetti.draw(f, 1 / FPS)
        else:
            ot = t - INTRO - QDUR * len(QS)
            f = sunburst_bg((255, 186, 40), (255, 206, 84), ang, cy=640, glow=(255, 255, 230))
            if ot < TRANS:
                k = ease_in_out(ot / TRANS)
                draw_q(f, len(QS) - 1, QDUR + ot, -W * k)
                draw_outro_x = W * (1 - k)
                tmp = pygame.Surface((W, H), pygame.SRCALPHA)
                draw_outro(tmp, ot)
                f.blit(tmp, (draw_outro_x, 0))
            else:
                draw_outro(f, ot)
            if ot < 1 / FPS:
                confetti.burst(rng, W / 2, 700, 90)
            confetti.draw(f, 1 / FPS)
            if ot > OUTRO - LOOPF:
                ff = first.copy()
                ff.set_alpha(int(255 * ease_in_out((ot - (OUTRO - LOOPF)) / LOOPF)))
                f.blit(ff, (0, 0))
        if fr == 0:
            first = f.copy()
        w.write(f)
        if fr % 300 == 0:
            print("frame", fr, "/", nframes, flush=True)
    w.close()

    # ---------- audio (everything lands on the 120 BPM grid)
    au = Audio(dur)
    mus = music_loop(dur, bpm=120, prog=((55, 59, 62), (52, 55, 59), (48, 52, 55), (50, 54, 57)),
                     pad_vol=0.18, bass_vol=0.28)
    au.add_music(mus, vol=0.33, fade_out=1.2)
    for i in range(5):
        au.add(i * BEAT, pop_sfx(800 + i * 120, 300), 0.55)
        au.add(i * BEAT, pluck(note(72 + [0, 4, 7, 12, 16][i]), 0.4), 0.3)
    scale_notes = [72, 76, 79, 84]
    for qi, q in enumerate(QS):
        t0 = INTRO + qi * QDUR
        au.add(t0 - 0.05, whoosh(0.4), 0.45)
        au.add(t0 + T_FLIP, pop_sfx(600, 200, 0.12), 0.5)
        for i in range(4):
            au.add(t0 + T_OPT + i * BEAT / 2, pluck(note(scale_notes[i]), 0.35), 0.35)
            au.add(t0 + T_OPT + i * BEAT / 2, pop_sfx(900, 400, 0.06), 0.3)
        tt = T_TIMER
        while tt < T_REVEAL - 1e-6:
            last = (T_REVEAL - tt) <= 1.0
            au.add(t0 + tt, tick(2400 if int(tt / (BEAT / 2)) % 2 == 0 else 1800, 0.03), 0.5)
            tt += BEAT / 2 if last else BEAT
        au.add(t0 + T_REVEAL, bell(note(84), 0.8), 0.55)
        au.add(t0 + T_REVEAL + 0.11, bell(note(91), 1.0), 0.55)
        au.add(t0 + T_REVEAL, pop_sfx(1100, 350), 0.5)
        au.add(t0 + T_REVEAL, boom(0.6), 0.25)
        au.add(t0 + T_FACT, pop_sfx(700, 300, 0.08), 0.4)
    o0 = INTRO + QDUR * len(QS)
    au.add(o0 - 0.05, whoosh(0.5), 0.5)
    au.add(o0, fanfare(67), 0.75)
    for i in range(4):
        au.add(o0 + (1 + i) * BEAT / 2 + 0.2, pop_sfx(800 + i * 150, 300), 0.5)
    au.add(o0 + 3.5 * BEAT, chord_stab([67, 71, 74, 79], 1.6), 0.45)
    wav = os.path.join(OUT, "_v3b.wav")
    au.save(wav)
    mux(os.path.join(OUT, "_v3b.mp4"), wav, os.path.join(OUT, "3_تحدي_الأعلام_نسخة2.mp4"))
    print("done", dur)


if __name__ == "__main__":
    main()
