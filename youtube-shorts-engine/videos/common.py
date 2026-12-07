"""Shared engine for the code-generated Shorts: text, flags, synth audio, ffmpeg export."""
import os, subprocess, math, wave, functools
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
import numpy as np
import pygame
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.signal import lfilter, butter

W, H, FPS = 1080, 1920, 30
SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
SCR = os.path.dirname(HERE)
FLAGS = os.path.join(SCR, "flags")
OUT = os.path.join(SCR, "out")
os.makedirs(OUT, exist_ok=True)

KUFI = "/usr/share/fonts/truetype/noto/NotoKufiArabic-Bold.ttf"
SANS = "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf"
INTER = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

pygame.init()
pygame.display.set_mode((1, 1))


# ---------------------------------------------------------------- images / text
def pil_to_surf(im):
    im = im.convert("RGBA")
    return pygame.image.frombytes(im.tobytes(), im.size, "RGBA").convert_alpha()


@functools.lru_cache(maxsize=None)
def font(path, size):
    return ImageFont.truetype(path, size)


@functools.lru_cache(maxsize=4096)
def text_img(text, size, color=(255, 255, 255), path=SANS, stroke=0,
             stroke_color=(0, 0, 0), glow=0, glow_color=None, shadow=0):
    f = font(path, size)
    tmp = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    bb = tmp.textbbox((0, 0), text, font=f, stroke_width=stroke)
    pad = stroke + glow * 3 + shadow + 6
    w, h = bb[2] - bb[0] + pad * 2, bb[3] - bb[1] + pad * 2
    org = (pad - bb[0], pad - bb[1])
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((org[0], org[1] + shadow), text, font=f, fill=(0, 0, 0, 200),
                                stroke_width=stroke, stroke_fill=(0, 0, 0, 200))
        out = Image.alpha_composite(out, sh.filter(ImageFilter.GaussianBlur(shadow * 0.6)))
    if glow:
        gc = glow_color or color
        g = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(g).text(org, text, font=f, fill=tuple(gc) + (255,), stroke_width=stroke + 2)
        g = g.filter(ImageFilter.GaussianBlur(glow))
        out = Image.alpha_composite(out, g)
        out = Image.alpha_composite(out, g)
    d = ImageDraw.Draw(out)
    d.text(org, text, font=f, fill=tuple(color) + (255,), stroke_width=stroke,
           stroke_fill=tuple(stroke_color) + (255,))
    return pil_to_surf(out)


@functools.lru_cache(maxsize=256)
def emoji_img(ch, size):
    f = font(EMOJI, 109)
    im = Image.new("RGBA", (180, 180), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((90, 90), ch, font=f, embedded_color=True, anchor="mm")
    im = im.crop(im.getbbox())
    s = size / max(im.size)
    im = im.resize((max(1, int(im.size[0] * s)), max(1, int(im.size[1] * s))), Image.LANCZOS)
    return pil_to_surf(im)


@functools.lru_cache(maxsize=None)
def flag_pil(code):
    return Image.open(os.path.join(FLAGS, code + ".png")).convert("RGBA")


@functools.lru_cache(maxsize=512)
def flag_rect(code, w, radius=0, border=0, border_color=(255, 255, 255)):
    im = flag_pil(code)
    h = int(w * im.size[1] / im.size[0])
    S = 3  # supersample for smooth corners
    big = im.resize((w * S, h * S), Image.LANCZOS)
    mask = Image.new("L", (w * S, h * S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w * S - 1, h * S - 1), radius * S, fill=255)
    big.putalpha(mask)
    if border:
        bd = ImageDraw.Draw(big)
        bd.rounded_rectangle((0, 0, w * S - 1, h * S - 1), radius * S,
                             outline=tuple(border_color) + (255,), width=border * S)
    return pil_to_surf(big.resize((w, h), Image.LANCZOS))


@functools.lru_cache(maxsize=512)
def flag_circle(code, d, border=0, border_color=(255, 255, 255)):
    im = flag_pil(code)
    S = 3
    side = min(im.size)
    x0 = (im.size[0] - side) // 2
    sq = im.crop((x0, 0, x0 + side, side)).resize((d * S, d * S), Image.LANCZOS)
    mask = Image.new("L", (d * S, d * S), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, d * S - 1, d * S - 1), fill=255)
    sq.putalpha(mask)
    if border:
        ImageDraw.Draw(sq).ellipse((0, 0, d * S - 1, d * S - 1),
                                   outline=tuple(border_color) + (255,), width=border * S)
    return pil_to_surf(sq.resize((d, d), Image.LANCZOS))


@functools.lru_cache(maxsize=256)
def glow_dot(radius, color, blur):
    size = int(radius * 2 + blur * 6)
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    c = size / 2
    ImageDraw.Draw(im).ellipse((c - radius, c - radius, c + radius, c + radius), fill=tuple(color) + (255,))
    im = im.filter(ImageFilter.GaussianBlur(blur))
    return pil_to_surf(im)


@functools.lru_cache(maxsize=256)
def rounded_box(w, h, r, fill, outline=None, width=0, shadow=0):
    pad = shadow * 3
    S = 2
    im = Image.new("RGBA", ((w + pad * 2) * S, (h + pad * 2) * S), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle(((pad) * S, (pad + shadow) * S, (pad + w) * S, (pad + h + shadow) * S),
                                             r * S, fill=(0, 0, 0, 150))
        im = sh.filter(ImageFilter.GaussianBlur(shadow * S))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((pad * S, pad * S, (pad + w) * S - 1, (pad + h) * S - 1), r * S, fill=tuple(fill),
                        outline=tuple(outline) if outline else None, width=width * S)
    return pil_to_surf(im.resize((w + pad * 2, h + pad * 2), Image.LANCZOS))


def blit_center(dst, surf, x, y, alpha=None, scale=1.0):
    if scale != 1.0:
        w, h = surf.get_size()
        if scale <= 0.01:
            return
        surf = pygame.transform.smoothscale(surf, (max(1, int(w * scale)), max(1, int(h * scale))))
    if alpha is not None and alpha < 255:
        if alpha <= 0:
            return
        surf = surf.copy()
        surf.set_alpha(int(alpha))
    r = surf.get_rect(center=(int(x), int(y)))
    dst.blit(surf, r)
    return r


def vertical_gradient(top, bottom, vignette=0.55):
    y = np.linspace(0, 1, H)[:, None]
    x = np.linspace(-1, 1, W)[None, :]
    yy = np.linspace(-1, 1, H)[:, None]
    base = np.array(top)[None, None, :] * (1 - y[..., None]) + np.array(bottom)[None, None, :] * y[..., None]
    v = 1 - vignette * np.clip((x ** 2 * 0.8 + yy ** 2 * 0.5), 0, 1)
    img = np.clip(base * v[..., None], 0, 255).astype(np.uint8)
    img = np.ascontiguousarray(np.broadcast_to(img, (H, W, 3)))
    return pygame.image.frombytes(img.tobytes(), (W, H), "RGB").convert()


# ------------------------------------------------------------------ easing
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ease_out_cubic(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_in_out(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_out_back(t, s=1.70158):
    t = clamp(t) - 1
    return t * t * ((s + 1) * t + s) + 1


# ------------------------------------------------------------------ video
class Writer:
    def __init__(self, path):
        self.path = path
        self.p = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
             "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
             "-crf", "18", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
        self.frames = 0

    def write(self, surf):
        self.p.stdin.write(pygame.image.tobytes(surf, "RGB"))
        self.frames += 1

    def close(self):
        self.p.stdin.close()
        self.p.wait()


def mux(video, wav, out):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", wav, "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)


# ------------------------------------------------------------------ audio
def note(n):
    """MIDI note -> Hz"""
    return 440.0 * 2 ** ((n - 69) / 12)


def _t(dur):
    return np.arange(int(dur * SR)) / SR


def lowpass(x, cutoff, order=2):
    b, a = butter(order, min(cutoff / (SR / 2), 0.99))
    return lfilter(b, a, x)


def highpass(x, cutoff, order=2):
    b, a = butter(order, cutoff / (SR / 2), btype="high")
    return lfilter(b, a, x)


def bandpass(x, lo, hi, order=2):
    b, a = butter(order, [lo / (SR / 2), hi / (SR / 2)], btype="band")
    return lfilter(b, a, x)


def bell(freq, dur=0.9, bright=1.0):
    t = _t(dur)
    s = (np.sin(2 * np.pi * freq * t) * np.exp(-t * 5)
         + 0.45 * bright * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t * 8)
         + 0.25 * bright * np.sin(2 * np.pi * freq * 3.01 * t) * np.exp(-t * 12)
         + 0.12 * bright * np.sin(2 * np.pi * freq * 4.2 * t) * np.exp(-t * 18))
    att = np.minimum(1, t / 0.003)
    return s * att * 0.5


def pluck(freq, dur=0.5):
    t = _t(dur)
    s = sum((0.6 ** k) * np.sin(2 * np.pi * freq * (k + 1) * t) * np.exp(-t * (6 + 4 * k)) for k in range(5))
    return s * np.minimum(1, t / 0.002) * 0.5


def kick(dur=0.35):
    t = _t(dur)
    f = 45 + 110 * np.exp(-t * 30)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 9) * 0.9


def snare(dur=0.2):
    t = _t(dur)
    n = np.random.default_rng(1).standard_normal(len(t))
    return (bandpass(n, 1500, 7000) * np.exp(-t * 22) * 0.5 + np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30) * 0.3)


def hat(dur=0.06, seed=2):
    t = _t(dur)
    n = np.random.default_rng(seed).standard_normal(len(t))
    return highpass(n, 7000) * np.exp(-t * 70) * 0.25


def tick(freq=2200, dur=0.03):
    t = _t(dur)
    return np.sin(2 * np.pi * freq * t) * np.exp(-t * 160) * 0.6


def boom(dur=1.4):
    t = _t(dur)
    n = np.random.default_rng(3).standard_normal(len(t))
    low = np.sin(2 * np.pi * (40 + 60 * np.exp(-t * 6)) * t) * np.exp(-t * 3.5)
    crunch = lowpass(n, 2500) * np.exp(-t * 6) * 0.9
    return (low * 1.0 + crunch * 0.6)


def whoosh(dur=0.6, up=True):
    t = _t(dur)
    n = np.random.default_rng(4).standard_normal(len(t))
    env = np.sin(np.pi * t / dur) ** 2
    seg = 8
    out = np.zeros_like(n)
    L = len(n) // seg
    for i in range(seg):
        k = i / (seg - 1)
        fc = 400 + (3500 * k if up else 3500 * (1 - k))
        out[i * L:(i + 1) * L] = bandpass(n, max(150, fc * 0.6), min(15000, fc * 1.6))[i * L:(i + 1) * L]
    return out * env * 0.6


def riser(dur=1.0):
    t = _t(dur)
    f = 300 * (2 ** (t / dur * 2))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * (t / dur) ** 2 * 0.25


def chord_stab(notes, dur=0.8):
    return sum(bell(note(n), dur, 0.6) for n in notes) / len(notes) * 1.4


def fanfare(root=72):
    seq = [(0, root), (0.11, root + 4), (0.22, root + 7), (0.33, root + 12)]
    out = np.zeros(int(1.8 * SR))
    for t0, n in seq:
        s = bell(note(n), 1.4, 1.0)
        i = int(t0 * SR)
        out[i:i + len(s)] += s[:len(out) - i]
    return out


def music_loop(dur, bpm=112, prog=((57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)),
               drums=True, four_floor=False, pad_vol=0.18, bass_vol=0.35, seed=0):
    """Original simple synth backing track (pad + bass + drums)."""
    beat = 60 / bpm
    bar = beat * 4
    n = int(dur * SR) + SR
    L = np.zeros(n)
    R = np.zeros(n)
    t_all = np.arange(n) / SR
    bars = int(dur / bar) + 2
    for b in range(bars):
        ch = prog[b % len(prog)]
        t0 = b * bar
        i0 = int(t0 * SR)
        seg = int(bar * SR)
        if i0 >= n:
            break
        tt = np.arange(min(seg, n - i0)) / SR
        env = np.minimum(1, tt / 0.25) * np.minimum(1, (bar - tt) / 0.2)
        for k, m in enumerate(ch):
            f = note(m)
            for det, side in ((0.997, 0), (1.003, 1)):
                wv = (np.sin(2 * np.pi * f * det * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * det * tt)
                      + 0.15 * np.sin(2 * np.pi * 3 * f * det * tt))
                (L if side == 0 else R)[i0:i0 + len(tt)] += wv * env * pad_vol / len(ch)
        # bass: root on eighths
        root = note(ch[0] - 12)
        for e in range(8):
            j = i0 + int(e * beat / 2 * SR)
            bl = int(beat / 2 * SR * 0.9)
            if j + bl > n:
                break
            tb = np.arange(bl) / SR
            s = np.sin(2 * np.pi * root * tb) + 0.25 * np.sin(2 * np.pi * root * 2 * tb)
            s *= np.exp(-tb * 5) * np.minimum(1, tb / 0.005)
            L[j:j + bl] += s * bass_vol * (1.0 if e % 2 == 0 else 0.7)
            R[j:j + bl] += s * bass_vol * (1.0 if e % 2 == 0 else 0.7)
        if drums:
            for q in range(4):
                j = i0 + int(q * beat * SR)
                if four_floor or q in (0, 2):
                    k_ = kick()
                    m_ = min(len(k_), n - j)
                    if m_ > 0:
                        L[j:j + m_] += k_[:m_] * 0.55
                        R[j:j + m_] += k_[:m_] * 0.55
                if q in (1, 3):
                    s_ = snare()
                    m_ = min(len(s_), n - j)
                    if m_ > 0:
                        L[j:j + m_] += s_[:m_] * 0.35
                        R[j:j + m_] += s_[:m_] * 0.35
                for hh in (0, 0.5):
                    jj = j + int(hh * beat * SR)
                    h_ = hat(seed=q + int(hh * 2))
                    m_ = min(len(h_), n - jj)
                    if m_ > 0:
                        L[jj:jj + m_] += h_[:m_] * 0.7
                        R[jj:jj + m_] += h_[:m_] * 0.5
    L = lowpass(L, 9000)
    R = lowpass(R, 9000)
    return np.stack([L, R], 1)[: int(dur * SR)]


class Audio:
    def __init__(self, dur):
        self.dur = dur
        self.buf = np.zeros((int(dur * SR) + SR * 2, 2))

    def add(self, t, sig, vol=1.0, pan=0.0):
        i = int(max(0, t) * SR)
        if sig.ndim == 1:
            sig = np.stack([sig * min(1, 1 - pan), sig * min(1, 1 + pan)], 1)
        n = min(len(sig), len(self.buf) - i)
        if n > 0:
            self.buf[i:i + n] += sig[:n] * vol

    def add_music(self, mus, vol=0.5, fade_in=0.3, fade_out=1.5, start=0.0, duck=None):
        m = mus.copy()
        nfi = int(fade_in * SR)
        m[:nfi] *= np.linspace(0, 1, nfi)[:, None]
        nfo = int(fade_out * SR)
        m[-nfo:] *= np.linspace(1, 0, nfo)[:, None]
        if duck is not None:
            m *= duck(np.arange(len(m)) / SR + start)[:, None]
        self.add(start, m, vol)

    def save(self, path):
        b = self.buf[: int(self.dur * SR)]
        peak = np.max(np.abs(b)) + 1e-9
        b = np.tanh(b / peak * 1.25) / np.tanh(1.25) * 0.92
        data = (b * 32767).astype(np.int16)
        with wave.open(path, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(data.tobytes())
