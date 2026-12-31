"""Draw the closing card: a desk by a window, with Chennai's weather and my latest commits.

Usage: python scripts/room.py OUTPUT_FOLDER
Runs every half hour from .github/workflows/room.yml. If a source fails, the script stops
and the last good picture stays up.
"""
import datetime as dt
import json
import pathlib
import sys
import urllib.parse

import cards
from cards import INK, MONO, MUTED, PAPER, RED, USER, fetch, rect, sheet, text

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
WEATHER = ("https://api.open-meteo.com/v1/forecast?latitude=13.0827&longitude=80.2707"
           "&current=temperature_2m,weather_code,is_day&timezone=Asia%2FKolkata")

WALL, SHADE, WOOD, DARK_WOOD = "#e9e2d1", "#e4ddcb", "#a5621d", "#6f3b0c"
AMBER, SAND, LEAF, DEEP_LEAF = "#cc9043", "#e5bf85", "#7f9f68", "#4a7442"

# Shorter names, so more of each commit message fits on the screen.
NICKNAMES = {"RAG-based-Triage-solution-software-for-support-tickets": "RAG-Triage", "Quantum_CAPS": "Qrious",
             "The_Secret_Santa": "SecretSanta", "SentryX_EMB_IITM": "SentryX", "Retro_Games_Handled_ESP32": "RetroGames",
             "Ganath-Avinash": "profile"}


def sky_kind(code):
    """Open-Meteo's WMO weather code -> (what to draw, words for the caption)."""
    if code >= 95:
        return "storm", "thunderstorm"
    if code in (51, 53, 55, 56, 57):
        return "rain", "drizzle"
    if code in (61, 80):
        return "rain", "light rain"
    if code in (65, 67, 82):
        return "rain", "heavy rain"
    if code in (63, 66, 81):
        return "rain", "rain"
    if code in (45, 48):
        return "fog", "fog"
    if code == 3:
        return "overcast", "overcast"
    if code == 2:
        return "cloudy", "partly cloudy"
    if code == 1:
        return "cloudy", "mostly clear"
    return "clear", "clear sky"


def weather():
    now = json.loads(fetch(WEATHER))["current"]
    return {"temp": round(now["temperature_2m"]), "code": now["weather_code"], "day": bool(now["is_day"])}


def commits(limit=14):
    """My newest commits in public repositories, without merges."""
    query = urllib.parse.quote(f"author:{USER} is:public merge:false")
    found, seen = [], set()
    for item in cards.api(f"search/commits?q={query}&sort=author-date&order=desc&per_page=60")["items"]:
        message = item["commit"]["message"].splitlines()[0].strip()
        key = (item["repository"]["name"], message)
        if item["repository"]["private"] or not message or key in seen:
            continue
        seen.add(key)
        date = dt.datetime.fromisoformat(item["commit"]["author"]["date"].replace("Z", "+00:00"))
        found.append((date.astimezone(IST), *key))
    if len(found) < 8:
        raise SystemExit(f"Only found {len(found)} commits")
    return found[:limit]


def path(d, fill="none", stroke=INK, width=1.2, **attrs):
    extra = "".join(f' {k.replace("_", "-")}="{v}"' for k, v in attrs.items())
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"{extra}/>'


def box(x, y, w, h, fill, radius=0):
    return rect(x, y, w, h, fill, stroke=INK, stroke_width=1.2, rx=radius)


def circle(x, y, r, fill, stroke=INK, width=1.2, **attrs):
    extra = "".join(f' {k.replace("_", "-")}="{v}"' for k, v in attrs.items())
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"{extra}/>'


def clip(name, x, y, w, h, parts, radius=0):
    return (f'<clipPath id="{name}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}"/></clipPath>'
            f'<g clip-path="url(#{name})">{"".join(parts)}</g>')


# ---------- the room ----------

def window(kind, day):
    """Marina Beach: the lighthouse, a palm and the Bay of Bengal, under today's sky."""
    x, y, w, h = 56, 132, 188, 200
    grey = kind in ("rain", "storm", "overcast", "fog")
    sky = ("#b7bfbd" if grey else "#b5cdd1") if day else ("#30363b" if grey else "#26323f")
    sea = ("#8d9d9c" if grey else "#84a6aa") if day else "#1d262d"
    sand = "#d9c79f" if day else "#4b4638"
    p = [rect(x, y, w, h, sky)]
    if not day and not grey:
        for i, (sx, sy) in enumerate([(74, 150), (112, 172), (96, 212), (134, 144), (168, 190), (228, 200), (150, 226), (212, 152)]):
            p.append(circle(sx, sy, 1.2, PAPER, "none", **{"class": "star", "style": f"animation-delay:-{i * .7:.1f}s"}))
    if not grey:
        if day:
            rays = "".join(f'<path d="M0 -23V-30" transform="rotate({a})" stroke="{AMBER}" stroke-width="2"/>'
                           for a in range(0, 360, 30))
            p.append(f'<g transform="translate(200 168)"><g class="rays">{rays}</g>{circle(0, 0, 16, SAND)}</g>')
        else:
            p.append(path("M206 150a18 18 0 1 0 12 30a15 15 0 0 1 -12 -30z", SAND, width=1))

    # Clouds: more of them, and darker, as the weather turns.
    count = {"clear": 0, "cloudy": 2, "fog": 2}.get(kind, 5)
    tone = (PAPER if not grey else "#dcdad0") if day else "#59616a"
    if kind == "storm":
        tone = "#8f938f" if day else "#454c53"
    for i in range(count):
        cy, speed = 158 + (i * 23) % 52, 46 + i * 9
        shape = path("M4 20h48a9 9 0 0 0 0 -18a8 8 0 0 0 -9 0a14 14 0 0 0 -26 2a8 8 0 0 0 -13 16z", tone, width=1)
        p.append(f'<g class="cloud" style="animation-duration:{speed}s;animation-delay:-{speed * (i + .35) / count:.1f}s">'
                 f'<g transform="translate({x - 70} {cy - 12})">{shape}</g></g>')

    p += [rect(x, 278, w, 34, sea), rect(x, 278, w, .8, INK, opacity=.6)]
    waves = "".join(f"M{wx} {wy}q6 -4 12 0t12 0" for wx, wy in
                    [(40, 288), (92, 285), (140, 291), (196, 286), (64, 299), (118, 302), (172, 298), (222, 301)])
    p.append(f'<g class="waves">{path(waves, stroke=PAPER, width=1, opacity=.7)}</g>')
    p.append(rect(x, 312, w, 20, sand))
    # Lighthouse
    p += [path("M86 312L91 226H105L110 312Z", PAPER), path("M89.6 250H106.4L107.8 272H88.2Z", RED), path("M87 292H109L110 312H86Z", RED),
          rect(88, 220, 20, 6, INK), box(92, 208, 12, 12, SAND if not day else PAPER), path("M90 208L98 199L106 208Z", RED)]
    if not day:
        p.append(f'<g class="beam"><path d="M104 212L250 190V240Z" fill="{SAND}" opacity=".28"/></g>')
    # Palm
    p += [path("M214 332C210 300 212 280 204 256", stroke=DARK_WOOD if day else "#12171b", width=5, stroke_linecap="round"),
          f'<g class="palm">' + "".join(path(d, LEAF if day else "#1b2620", width=.9) for d in
          ("M204 256q-22 -16 -38 2q20 -6 38 -2z", "M204 256q-14 -28 -32 -22q20 4 32 22z", "M204 256q4 -30 24 -28q-16 8 -24 28z",
           "M204 256q22 -14 38 6q-20 -8 -38 -6z", "M204 256q-20 4 -22 24q10 -16 22 -24z", "M204 256q20 6 20 26q-8 -18 -20 -26z")) + "</g>"]

    if kind in ("rain", "storm"):
        drops = "".join(f"M{x + (i * 37) % 200} {y - 200 + (i * 53) % 200}l-3 11" for i in range(46))
        drops += "".join(f"M{x + (i * 37) % 200} {y + (i * 53) % 200}l-3 11" for i in range(46))
        p.append(f'<g class="rain">{path(drops, stroke=PAPER, width=1.3, opacity=.8)}</g>')
    if kind == "storm":
        p.append(f'<g class="flash">{rect(x, y, w, h, PAPER, opacity=.45)}'
                 f'{path("M150 170l-14 32h13l-9 30l26 -40h-14l10 -22z", SAND)}</g>')
    if kind == "fog":
        p.append(f'<g class="waves">{"".join(rect(x - 20, 200 + i * 24, w + 40, 12, PAPER, opacity=.5, rx=6) for i in range(5))}</g>')

    frame = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{INK}" stroke-width="11"/>',
             f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{WOOD}" stroke-width="8.6"/>',
             box(146, 136, 8, 192, WOOD), box(60, 226, 180, 7, WOOD), box(42, 336, 216, 9, WOOD)]
    return [clip("view", x, y, w, h, p)] + frame


def laptop(log):
    """The screen scrolls through the log and loops without a jump."""
    x, y, w, h, line = 304, 162, 312, 190, 19
    rows = [("$ git log --oneline --all", None, None)] + [
        (f"{when:%d %b}", repo, message) for when, repo, message in log]

    def short(value, size):
        value = " ".join(value.split())
        return value if len(value) <= size else value[:size - 1].rstrip() + "\u2026"

    def block(top):
        out = []
        for i, (left, repo, message) in enumerate(rows):
            base = top + i * line
            if repo is None:
                out.append(text(x + 10, base, left, 10.5, PAPER, MONO, font_weight=700))
            else:
                out += [text(x + 10, base, left, 10.5, "#8f897b", MONO),
                        text(x + 54, base, short(NICKNAMES.get(repo, repo), 11), 10.5, SAND, MONO),
                        text(x + 128, base, short(message, 28), 10.5, "#b4c49b", MONO)]
        return out

    length = len(rows) * line
    scroll = f'<g class="log">{"".join(block(y + 20) + block(y + 20 + length))}</g>'
    css = (f".log{{animation:log {len(rows) * 2.8:.0f}s linear infinite}}"
           f"@keyframes log{{to{{transform:translateY(-{length}px)}}}}")
    return [box(x - 10, y - 10, w + 20, h + 20, "#4a463d", 8), clip("screen", x, y, w, h, [rect(x, y, w, h, INK), scroll], 2),
            path("M302 362H618L638 384H290Z", "#c9c2b1"), path("M424 362H496L500 368H420Z", MUTED, width=.8),
            path("M314 373H612", stroke=MUTED, width=3, stroke_dasharray="11 3")], css


def furniture(day):
    p = []
    # Desk
    p += [box(262, 396, 14, 66, WOOD), box(676, 396, 14, 66, WOOD), box(246, 384, 460, 13, WOOD),
          path("M262 390.5h150M440 390.5h230", stroke=DARK_WOOD, width=.8, opacity=.7)]
    # Filter coffee, in a tumbler and davara
    p += [f'<g class="steam">{path("M266 348q-5 -7 0 -13t0 -13M274 348q-5 -7 0 -13t0 -13", stroke=MUTED, width=1.6, stroke_linecap="round")}</g>',
          path("M260 352H280L277 378H263Z", "#d6d1c4"), rect(260.6, 353, 18.8, 4, DARK_WOOD), path("M254 372H286L282 384H258Z", "#c9c2b1")]
    # Desk lamp, lit after sunset
    if not day:
        p.append(f'<path class="glow" d="M645 312L612 384H704L685 312Z" fill="{SAND}" opacity=".5"/>')
    p += [box(652, 379, 34, 5, INK), path("M669 379L684 336L668 300", width=3.4, stroke_linejoin="round"),
          path("M642 314L654 292H680L690 314Z", RED), circle(684, 336, 3, PAPER)]
    # Shelf: a book for each language, and the ESP32 console
    books = [("PYTHON", LEAF, 60, 17), ("C++", RED, 52, 15), ("JAVA", AMBER, 57, 15), ("JS", SAND, 48, 14), ("SQL", DEEP_LEAF, 54, 14)]
    bx = 712
    for name, tone, tall, wide in books:
        p.append(box(bx, 216 - tall, wide, tall, tone))
        ink = INK if tone in (SAND, AMBER, LEAF) else PAPER
        p.append(text(0, 0, name, 9, ink, font_weight=700, letter_spacing=.6, text_anchor="middle",
                      transform=f"translate({bx + wide / 2 + 3} {216 - tall / 2}) rotate(-90)"))
        bx += wide
    p += [box(702, 216, 100, 8, WOOD), box(702, 302, 100, 8, WOOD),
          box(712, 268, 50, 34, INK, 6), box(720, 274, 34, 17, "#33413a"),
          f'<g class="ball">{rect(724, 281, 3, 3, PAPER)}</g>', rect(747, 278, 2, 9, PAPER), circle(737, 296.5, 2.6, RED, width=.8),
          path("M774 276H792V284q0 9 -9 9q-9 0 -9 -9zM774 279q-6 0 -5 5q1 4 6 4M792 279q6 0 5 5q-1 4 -6 4", AMBER), rect(781, 293, 4, 5), box(776, 297, 14, 5, DARK_WOOD)]
    # Plant
    p += [f'<g class="leaves">' + "".join(path(d, tone) for d, tone in [
              ("M106 428q-34 -14 -30 -46q30 8 30 46z", LEAF), ("M106 428q32 -16 28 -50q-30 10 -28 50z", DEEP_LEAF),
              ("M106 428q-14 -34 2 -66q16 32 -2 66z", LEAF), ("M106 428q-30 0 -42 -20q26 -4 42 20z", DEEP_LEAF),
              ("M106 428q28 2 40 -18q-26 -6 -40 18z", LEAF)]) + "</g>",
          path("M84 428H128L122 466H90Z", RED), box(80, 422, 52, 9, RED)]
    # A cat, asleep on a rug
    p += [f'<ellipse cx="744" cy="466" rx="58" ry="8" fill="{RED}" stroke="{INK}" stroke-width="1.2"/>',
          f'<g class="cat">{path("M704 464c-6 -26 16 -38 38 -36c26 1 42 14 40 36z", AMBER)}'
          f'{path("M722 430q-3 9 0 16M736 427q-3 9 0 17M750 428q-2 9 1 16", stroke=DARK_WOOD, width=2)}</g>',
          path("M702 464c-2 -12 4 -21 12 -23l-1 -9l9 6h8l9 -6l-1 11c6 5 7 15 3 21z", AMBER),
          path("M712 453q3 3 6 0M726 453q3 3 6 0", stroke_linecap="round"), path("M720.5 457h3l-1.500 2z", RED, width=.6),
          path("M782 463c10 2 8 -14 -2 -10", width=6, stroke_linecap="round"), path("M782 463c10 2 8 -14 -2 -10", stroke=AMBER, width=3.8, stroke_linecap="round")]
    p += [text(746 + i * 9, 418 - i * 12, "z", 12 + i * 3, MUTED, font_style="italic", font_weight=700,
               **{"class": "z", "style": f"animation-delay:{i * .9}s"}) for i in range(3)]
    return p


MOTION = """
.cloud{animation:drift 60s linear infinite}@keyframes drift{to{transform:translateX(270px)}}
.rain{animation:rain .9s linear infinite}@keyframes rain{to{transform:translateY(200px)}}
.waves{animation:sway 5s ease-in-out infinite alternate}@keyframes sway{to{transform:translateX(14px)}}
.rays{animation:turn 60s linear infinite}@keyframes turn{to{transform:rotate(360deg)}}
.star{animation:blink 4s ease-in-out infinite}@keyframes blink{50%{opacity:.25}}
.beam{animation:blink 6s ease-in-out infinite}
.palm{transform-origin:204px 256px;animation:rock 4s ease-in-out infinite alternate}
.leaves{transform-origin:106px 428px;animation:rock 6s ease-in-out infinite alternate}
@keyframes rock{from{transform:rotate(-2deg)}to{transform:rotate(2.500deg)}}
.flash{opacity:0;animation:flash 7s linear infinite}@keyframes flash{0%,90%,94%,100%{opacity:0}91%,93%,96%{opacity:1}}
.steam{animation:steam 3s ease-in-out infinite}@keyframes steam{0%{opacity:0;transform:translateY(4px)}50%{opacity:.8}100%{opacity:0;transform:translateY(-6px)}}
.glow{animation:glow 5s ease-in-out infinite}@keyframes glow{50%{opacity:.38}}
.ball{animation:ball 1.600s linear infinite alternate}@keyframes ball{to{transform:translate(19px,4px)}}
.cat{transform-origin:744px 464px;animation:breathe 3.600s ease-in-out infinite}@keyframes breathe{50%{transform:scaleY(1.040)}}
.z{animation:zzz 3.600s ease-in-out infinite both}@keyframes zzz{0%,100%{opacity:0}40%{opacity:.9}}
""".replace("\n", "")


def room(now, log, when):
    kind, words = sky_kind(now["code"])
    screen, css = laptop(log)
    scene = [rect(28, 104, 784, 336, WALL)]
    scene += [rect(x, 104, .8, 336, INK, opacity=.1) for x in range(40, 812, 14)]
    scene += [rect(28, 440, 784, 50, "#c9a878"), rect(28, 432, 784, 8, SHADE), rect(28, 431.5, 784, .8), rect(28, 440, 784, 1.2)]
    scene += [path("M28 456H812M28 473H812M120 440v16M330 440v16M560 440v16M210 456v17M450 456v17M660 456v17M90 473v17M370 473v17M600 473v17",
                   stroke=DARK_WOOD, width=.8, opacity=.55)]
    scene += window(kind, now["day"]) + screen + furniture(now["day"])

    clock = f"{when:%I:%M %p}".lstrip("0").lower()
    report = f"{now['temp']}\u00b0C, {words}"
    p = sheet(840, 548)
    p += [text(420, 64, "Thanks for visiting!", 42, text_anchor="middle", font_weight=700, font_style="italic"),
          rect(28, 84, 784, 2), rect(28, 88, 784, .7),
          clip("room", 28, 104, 784, 386, scene),
          f'<rect x="28" y="104" width="784" height="386" fill="none" stroke="{INK}" stroke-width="1.2"/>',
          text(28, 514, f"Outside the window: Chennai, {report}.", 14, font_weight=700),
          text(812, 514, f"Weather at {clock} IST, {when:%d %B %Y}", 12, MUTED, text_anchor="end", font_style="italic"),
          text(28, 532, "On the laptop: my latest commits.", 12, MUTED, font_style="italic")]
    cards.save("room", 840, 548, f"Thanks for visiting! A desk by a window in Chennai, where it is {report}. "
               "The laptop scrolls through my latest commits.", p, MOTION + css)


if __name__ == "__main__":
    cards.ASSETS = pathlib.Path(sys.argv[1])
    cards.ASSETS.mkdir(parents=True, exist_ok=True)
    room(weather(), commits(), dt.datetime.now(IST))
