"""Flag Arena - first batch of 5 daily Shorts (seed search + render + upload sheet data)."""
import json, sys
from arena import *

FOOTBALL = [("br", "Brazil"), ("ar", "Argentina"), ("fr", "France"), ("es", "Spain"),
            ("gb-eng", "England"), ("de", "Germany"), ("pt", "Portugal"), ("sa", "Saudi Arabia")]
ARAB = [("sa", "Saudi Arabia"), ("eg", "Egypt"), ("ae", "UAE"), ("ma", "Morocco"),
        ("kw", "Kuwait"), ("qa", "Qatar"), ("jo", "Jordan"), ("iq", "Iraq")]
WORLD = [("us", "USA"), ("br", "Brazil"), ("jp", "Japan"), ("de", "Germany"), ("sa", "Saudi Arabia"),
         ("eg", "Egypt"), ("in", "India"), ("mx", "Mexico"), ("ng", "Nigeria"), ("it", "Italy")]
EUROPE = [("fr", "France"), ("it", "Italy"), ("es", "Spain"), ("de", "Germany"),
          ("nl", "Netherlands"), ("pt", "Portugal"), ("se", "Sweden"), ("gr", "Greece")]
ASIA = [("jp", "Japan"), ("kr", "South Korea"), ("cn", "China"), ("in", "India"),
        ("sa", "Saudi Arabia"), ("id", "Indonesia"), ("tr", "Turkey"), ("vn", "Vietnam")]


class RingEscapeSunset(RingEscape):
    """Day-5 variant: own ring colours, speeds and sky so it never looks like a re-skin of day 1."""
    RINGS = [(220, -1.3, SKY), (350, 1.05, PINK), (480, -0.9, ORANGE), (620, 0.72, GRAPE)]
    bg = ((214, 246, 150), (104, 204, 138))


def gaps(ts):
    return [ts[0]] + [ts[i] - ts[i - 1] for i in range(1, len(ts))]


def ok_escape(ks):
    ts = [k[0] for k in ks]
    g = gaps(ts)[1:]          # the first ring always pops within ~1s; space the later breaks
    if not (21 <= ts[-1] <= 34) or min(g) < 2.5 or g[-1] > 14:
        return None
    return len(set(k[2] for k in ks)) * 10 + min(g) * 1.5 + min(g[-1], 8) - abs(ts[-1] - 27) * 0.5


def ok_elim(lo, hi, first_min, spacing):
    def f(ks):
        ts = [k[0] for k in ks]
        if not (lo <= ts[-1] <= hi) or ts[0] < first_min:
            return None
        g = gaps(ts)[1:]
        if min(g) < spacing:
            return None
        return min(g) * 3 + g[-1] - abs(ts[-1] - (lo + hi) / 2) * 0.3
    return f


def ok_plinko(ks):
    t = ks[-1][0]
    leads = sum(1 for k in ks if k[1] == "lead")
    if not (27 <= t <= 34) or leads < 3:
        return None
    return leads * 3 - abs(t - 30)


JOBS = [
    ("day1", RingEscape, FOOTBALL, ok_escape, {}, "WHICH NATION ESCAPES FIRST?"),
    ("day2", Battle, ARAB, ok_elim(24, 34, 5.0, 0.8), {}, "ARAB FLAG BATTLE!"),
    ("day3", Plinko, WORLD, ok_plinko, {}, "FLAG MARBLE RACE"),
    ("day4", LastInside, EUROPE, ok_elim(22, 34, 1.5, 0.7), {}, "LAST ONE INSIDE WINS!"),
    ("day5", RingEscapeSunset, ASIA, ok_escape, {}, "ASIA: WHO ESCAPES FIRST?"),
]

def rerender(day):
    """Render again with the seed already chosen (after a visual-only change)."""
    job = next(j for j in JOBS if j[0] == day)
    _, cls, teams, _, kw, title = job
    with open(os.path.join(OUT, f"flag_arena_{day}.json")) as fh:
        seed = json.load(fh)["seed"]
    r = render(cls, teams, seed, f"flag_arena_{day}.mp4", title=title, **kw)
    r["seed"], r["title"] = seed, title
    with open(os.path.join(OUT, f"flag_arena_{day}.json"), "w") as fh:
        json.dump(r, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--rerender"]:
        for d in sys.argv[2:]:
            rerender(d)
        sys.exit()
    only = sys.argv[1:]
    results = {}
    for day, cls, teams, ok, kw, title in JOBS:
        if only and day not in only:
            continue
        best = find_seed(cls, teams, ok, n=800, kw=kw)
        if best is None:
            print(day, "NO SEED FOUND", flush=True)
            continue
        print(day, "seed", best[1], flush=True)
        r = render(cls, teams, best[1], f"flag_arena_{day}.mp4", title=title, **kw)
        r["seed"] = best[1]
        r["title"] = title
        results[day] = r
        with open(os.path.join(OUT, f"flag_arena_{day}.json"), "w") as fh:
            json.dump(r, fh, ensure_ascii=False, indent=1)
    print(json.dumps(results, ensure_ascii=False, indent=1))
