"""Draw every section of the profile README as a paper-themed SVG."""
import base64
import datetime as dt
import json
import os
import pathlib
import re
import textwrap
import urllib.request
from html import escape

USER = "Ganath-Avinash"
LEETCODE = "Ganath"
NAME = "Ganath Avinash G R"
ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

# Edit these to change the words on the cards.
ABOUT = ("I am a third-year Computer Science student. I build web applications end to end, from "
         "real-time backends to the interface, and use language models where they solve an actual "
         "problem. I am also working on embedded and machine learning projects with the ESP32.")
ICONS = "py,js,ts,react,nextjs,nodejs,express,java,cpp,mysql,mongodb,html,css,tailwind"

# (file name, title, label, description, stack)
FEATURED = [
    ("p-aai", "AAI Asset Management", "AIRPORTS AUTHORITY OF INDIA",
     "Built with a team of six. It replaced manual tracking of the airport's IT equipment, now tracks about "
     "7,000 assets with search by asset, user or floor, and cleared the final review with the IT head.",
     "React · TypeScript · Tailwind CSS · MySQL · JWT"),
    ("p-qrious", "Qrious", "QUANTUM LEARNING",
     "Teaches quantum computing through simulations you can run. Its assistant answers from three reference "
     "books, not from memory. Team of four.",
     "React · FastAPI · MongoDB · LangChain · Docker"),
    ("p-cira", "CIRA", "PLACEMENT PLATFORM",
     "Our placement team uses it to track progress, run quizzes and share resources. I built the student "
     "dashboard, from the screens to the database. Team of six.",
     "React · MongoDB"),
    ("p-triage", "RAG Triage", "SUPPORT TICKETS · IN PROGRESS",
     "Sorts and prioritises customer support tickets. Every answer cites its source, and when it is unsure "
     "it hands the ticket to a person instead of guessing.",
     "Python · FastAPI · LangChain · RAG"),
    ("p-preplens", "PrepLens", "DSA AND DBMS VISUALISER",
     "Shows what your code really does. Step through a program line by line, or watch an SQL query run "
     "clause by clause, with an AI helper.",
     "React · TypeScript"),
]
MORE = [
    ("m-retro", "ESP32 Gaming Console", "Four games on a 0.96 inch OLED, all played with one button", "C++"),
    ("m-santa", "The Secret Santa", "Gift exchange that survives exclusions and late dropouts", "JavaScript"),
    ("m-portfolio", "Portfolio", "My work, experience and coding stats at ganathavinash.site", "Next.js"),
    ("m-deskfolio", "Deskfolio", "A notebook portfolio on a desk, with pages you can turn", "React"),
    ("m-sentryx", "SentryX", "Detects a two-wheeler crash and texts the rider's location", "ESP32"),
]

CERTIFICATIONS = [
    ("Front-End Course", "Meta, Coursera", ["meta/0467DF", "coursera/0056D2"]),
    ("SQL (Advanced)", "HackerRank", ["hackerrank/00753F"]),
    ("Version Control", "Meta, Coursera", ["meta/0467DF", "coursera/0056D2"]),
]

PAPER, INK, MUTED, RED = "#f3efe4", "#1a1916", "#6b6558", "#a12a20"
SERIF = "Georgia,'Times New Roman',serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
GREENS = ["#e4ddcb", "#b4c49b", "#7f9f68", "#4a7442", "#214a27"]
AMBERS = ["#e4ddcb", "#e5bf85", "#cc9043", "#a5621d", "#6f3b0c"]
FADE = ".c{animation:f .5s ease-out both}@keyframes f{from{opacity:0}}"


def fetch(url, payload=None, headers=None):
    head = {"User-Agent": "profile-cards", "Content-Type": "application/json"}
    head.update(headers or {})
    body = json.dumps(payload).encode() if payload else None
    with urllib.request.urlopen(urllib.request.Request(url, body, head), timeout=30) as r:
        return r.read()


def api(path):
    token = os.environ.get("GITHUB_TOKEN")
    auth = {"Authorization": f"Bearer {token}"} if token else {}
    return json.loads(fetch("https://api.github.com/" + path, headers=auth))


def github_data():
    page = fetch(f"https://github.com/users/{USER}/contributions").decode()
    counts = dict(
        (m[0], 0 if m[1] == "No" else int(m[1].replace(",", "")))
        for m in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>\s*(No|[\d,]+) contribution', page)
    )
    days = []
    for cell in re.findall(r"<td[^>]*?ContributionCalendar-day[^>]*>", page):
        date = re.search(r'data-date="([\d-]+)"', cell)
        if date:
            ident = re.search(r'id="([^"]+)"', cell)[1]
            level = int(re.search(r'data-level="(\d)"', cell)[1])
            days.append((dt.date.fromisoformat(date[1]), level, counts[ident]))
    days.sort()
    # Fail rather than overwrite good images if GitHub changes its markup.
    if len(days) < 300:
        raise SystemExit(f"Only found {len(days)} days")

    languages = {}
    for repo in api(f"users/{USER}/repos?per_page=100"):
        if repo["language"] not in (None, "HTML", "CSS", "Jupyter Notebook") and not repo["fork"]:
            languages[repo["language"]] = languages.get(repo["language"], 0) + 1
    return {
        "days": days,
        "repos": api(f"users/{USER}")["public_repos"],
        "prs": api(f"search/issues?q=author:{USER}+type:pr")["total_count"],
        "language": max(languages, key=languages.get),
    }


def leetcode_data():
    query = """query($u:String!){
      matchedUser(username:$u){submitStatsGlobal{acSubmissionNum{difficulty count}}
        userCalendar{submissionCalendar}}
      userContestRanking(username:$u){rating topPercentage attendedContestsCount}
      userContestRankingHistory(username:$u){attended rating}}"""
    data = json.loads(fetch("https://leetcode.com/graphql",
                            {"query": query, "variables": {"u": LEETCODE}},
                            {"Referer": "https://leetcode.com"}))["data"]
    user = data["matchedUser"]
    return {
        "solved": {s["difficulty"]: s["count"] for s in user["submitStatsGlobal"]["acSubmissionNum"]},
        "calendar": {
            dt.datetime.fromtimestamp(int(k), dt.timezone.utc).date(): v
            for k, v in json.loads(user["userCalendar"]["submissionCalendar"]).items()
        },
        "contest": data["userContestRanking"],
        "history": [h["rating"] for h in data["userContestRankingHistory"] if h["attended"]],
    }


# ---------- drawing helpers ----------

def text(x, y, value, size=13, fill=INK, font=SERIF, **attrs):
    extra = "".join(f' {k.replace("_", "-")}="{v}"' for k, v in attrs.items())
    return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" '
            f'fill="{fill}"{extra}>{escape(str(value))}</text>')


def rect(x, y, w, h, fill=INK, **attrs):
    extra = "".join(f' {k.replace("_", "-")}="{v}"' for k, v in attrs.items())
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"{extra}/>'


def paragraph(x, y, value, chars, size=13, leading=18, **attrs):
    return "".join(text(x, y + i * leading, line, size, **attrs)
                   for i, line in enumerate(textwrap.wrap(value, chars)))


def sheet(width, height):
    """The paper every card is printed on."""
    return [rect(0, 0, width, height, PAPER),
            rect(7.5, 7.5, width - 15, height - 15, "none", stroke=INK, stroke_width=1)]


def heading(title, note="", width=840):
    return [text(28, 39, title.upper(), 14, font_weight=700, letter_spacing=2),
            text(width - 28, 39, note, 12, MUTED, text_anchor="end", font_style="italic"),
            rect(28, 50, width - 56, 2), rect(28, 54, width - 56, .7)]


def save(name, width, height, label, parts, css=""):
    style = f"<style>{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>"
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" '
           f'aria-label="{escape(label)}">{style}{"".join(parts)}</svg>')
    (ASSETS / f"{name}.svg").write_text(svg, encoding="utf-8")


def embed(x, y, w, h, data, mime):
    return (f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid meet" '
            f'href="data:{mime};base64,{base64.b64encode(data).decode()}"/>')


# ---------- cards ----------

def header():
    p = sheet(840, 190)
    p += [text(420, 62, NAME, 42, text_anchor="middle", font_weight=700, font_style="italic"),
          rect(28, 78, 784, .7),
          text(420, 96, "B.TECH CSE · AMRITA VISHWA VIDYAPEETHAM, CHENNAI · FULL-STACK AND APPLIED AI",
               11, text_anchor="middle", font_weight=700, letter_spacing=1),
          rect(28, 105, 784, 2), paragraph(420, 130, ABOUT, 100, 14, 20, text_anchor="middle")]
    save("header", 840, 190, f"{NAME}. {ABOUT}", p)


def newspaper(gh, lc):
    days = gh["days"]
    year = sum(d[2] for d in days)
    month = sum(d[2] for d in days[-30:])
    active = sum(1 for d in days if d[2])
    longest = run = 0
    for d in days:
        run = run + 1 if d[2] else 0
        longest = max(longest, run)
    weeks = [sum(d[2] for d in days[i - 7:i]) for i in range(len(days), len(days) - 182, -7)][::-1]

    p = sheet(840, 590)
    p += [text(420, 70, "The Commit Times", 56, text_anchor="middle", font_weight=700, font_style="italic"),
          text(760, 46, "EST.", 14, text_anchor="middle", font_weight=700),
          text(760, 70, 2024, 22, text_anchor="middle", font_weight=700),
          rect(32, 90, 776, 1),
          text(32, 109, f"{days[-1][0]:%d %B %Y}".upper(), 11),
          text(420, 109, "THE OPEN SOURCE EDITION", 12, text_anchor="middle", font_weight=700),
          text(808, 109, "CHENNAI", 11, text_anchor="end"),
          rect(32, 119, 776, 1), rect(32, 123, 776, 1),
          text(420, 172, f"{year} contributions in a year of code", 42, text_anchor="middle",
               font_weight=700, textLength=760, lengthAdjust="spacingAndGlyphs"),
          text(420, 198, f"By @{USER}", 15, text_anchor="middle", font_style="italic"),
          rect(32, 212, 776, 1)]

    # Engraving-style wave: one smooth ridge of the last 26 weeks, repeated downwards.
    top = max(weeks) ** .5 or 1  # square root keeps quiet weeks visible
    pts = [(32 + i * 508 / 25, 360 - w ** .5 / top * 105) for i, w in enumerate(weeks)]
    ridge = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        mid = (x1 + x2) / 2
        ridge += f" C{mid:.1f} {y1:.1f} {mid:.1f} {y2:.1f} {x2:.1f} {y2:.1f}"
    p.append('<clipPath id="art"><rect x="32" y="228" width="508" height="180"/></clipPath><g clip-path="url(#art)">')
    p += [rect(32, 228 + i * 6, 508, .6, opacity=.45) for i in range(22)]
    p.append(f'<circle cx="420" cy="276" r="34" fill="{PAPER}"/>')
    p += [f'<path transform="translate(0 {i * 4.6:.1f})" d="{ridge} L540 520 L32 520Z" fill="{PAPER}" '
          f'stroke="{INK}" stroke-width="{.8 + i * .07:.2f}"/>' for i in range(26)]
    p.append("</g>")
    p.append(text(32, 426, "Weekly contributions over the past 26 weeks.", 12, font_style="italic"))

    p += [rect(556, 228, 1, 320), text(574, 248, "IN THE LAST 30 DAYS", 11, font_weight=700),
          text(574, 290, month, 40, font_weight=700),
          text(808, 290, "contributions", 14, text_anchor="end", font_style="italic"),
          rect(574, 302, 234, 1), rect(574, 306, 234, 1)]
    rows = [("Public repositories", gh["repos"]), ("Pull requests", gh["prs"]),
            ("LeetCode solved", lc["solved"]["All"]),
            ("Contest rating", round(lc["contest"]["rating"])),
            ("Contests attended", lc["contest"]["attendedContestsCount"])]
    for i, (key, value) in enumerate(rows):
        y = 330 + i * 30
        p += [text(574, y, key, 15), text(808, y, value, 16, text_anchor="end", font_weight=700),
              rect(574, y + 9, 234, .5, opacity=.4)]
    p += [text(574, 502, "TOP LANGUAGE", 11, font_weight=700),
          text(574, 536, gh["language"], 26, font_weight=700),
          rect(32, 440, 508, 1), rect(286, 454, 1, 94),
          text(159, 470, "A year in review", 19, text_anchor="middle", font_weight=700),
          text(413, 470, "At the workbench", 19, text_anchor="middle", font_weight=700),
          paragraph(32, 494, f"The calendar recorded {active} days of activity. The longest stretch "
                    f"lasted {longest} days without a break.", 34, 13, 17),
          paragraph(300, 494, "On the desk: ticket triage that cites its sources, a quantum lab, and crash "
                    "detection on an ESP32.", 34, 13, 17),
          rect(32, 558, 776, 1),
          text(420, 574, "Printed daily by GitHub Actions", 11, text_anchor="middle", font_weight=700)]
    save("newspaper", 840, 590, f"The Commit Times: {year} contributions in the last year", p)


def boarding_pass(gh):
    year = sum(d[2] for d in gh["days"])

    def field(x, y, key, value, size=22):
        return (text(x, y, key, 11, MUTED, font_weight=700, letter_spacing=1) +
                text(x, y + 25, value, size, INK, MONO, font_weight=700))

    p = sheet(840, 240)
    p += [rect(8, 8, 824, 38), text(28, 33, "Open Source Airways", 18, PAPER, font_weight=700, font_style="italic"),
          text(578, 33, "BOARDING PASS", 13, PAPER, font_weight=700, text_anchor="end"),
          text(622, 33, "BOARDING PASS", 13, PAPER, font_weight=700),
          f'<path d="M600 8V232" stroke="{INK}" stroke-width="1.5" stroke-dasharray="3 6"/>',
          field(28, 68, "NAME OF PASSENGER", USER.upper(), 20), field(430, 68, "FLIGHT", f"GH{gh['repos']:03}", 20),
          field(528, 68, "CLASS", "Y", 20), rect(28, 108, 550, .7),
          text(28, 158, "LCL", 46, INK, MONO, font_weight=700), text(122, 152, "LOCALHOST", 11, MUTED),
          text(372, 158, "PRD", 46, INK, MONO, font_weight=700), text(468, 152, "PRODUCTION", 11, MUTED),
          f'<path d="M212 143H350" stroke="{MUTED}" stroke-width="2" stroke-dasharray="3 5"/>',
          f'<g class="plane"><path d="M236 139h22l-12-18h9l20 18h14q8 4 0 8h-14l-20 18h-9l12-18h-22l-7 8h-6l4-12-4-12h6z" fill="{RED}"/></g>',
          rect(28, 172, 550, .7), field(28, 190, "GATE", "TY3"), field(130, 190, "SEAT", "20A"),
          field(240, 190, "SEQ NO.", f"{year:05}", 18),
          field(622, 68, "PASSENGER", USER.upper(), 16), field(622, 116, "FROM / TO", "LCL PRD", 16),
          field(622, 164, "FLIGHT", f"GH{gh['repos']:03}", 16), field(744, 164, "GATE", "TY3", 16),
          rect(622, 196, 196, 28), text(636, 215, "SEAT", 12, PAPER, font_weight=700),
          text(804, 218, "20A", 20, PAPER, MONO, font_weight=700, text_anchor="end")]
    x = 372
    for byte in (USER * 3).encode():
        w = 2 + byte % 3
        if x + w > 578:
            break
        p.append(rect(x, 184, w, 40))
        x += w + 2 + (byte >> 3) % 2
    save("boarding-pass", 840, 240, f"Boarding pass for {USER}, localhost to production", p,
         ".plane{animation:fly 3s ease-in-out infinite alternate}@keyframes fly{from{transform:translateX(-18px)}to{transform:translateX(42px)}}")


def calendar_grid(days, colors):
    """days: (date, level) pairs in date order. Returns SVG parts for a week grid."""
    start = days[0][0] - dt.timedelta(days=(days[0][0].weekday() + 1) % 7)
    p, last = [], -3
    for date, level in days:
        week, row = divmod((date - start).days, 7)
        x = 58 + week * 14.3
        if date.day == 1 and week - last >= 3 and week < 51:
            p.append(text(x, 76, f"{date:%b}", 11, MUTED))
            last = week
        p.append(rect(f"{x:.1f}", 86 + row * 14.3, 11, 11, colors[level],
                      **{"class": "c", "style": f"animation-delay:{week * .02:.2f}s"}))
    p += [text(28, 110 + i * 28.6, d, 10, MUTED) for i, d in enumerate(("Mon", "Wed", "Fri"))]
    return p


def github_heatmap(gh):
    days = gh["days"]
    total = sum(d[2] for d in days)
    p = sheet(840, 232) + heading("GitHub contributions", f"{days[0][0]:%b %Y} to {days[-1][0]:%b %Y}")
    p += calendar_grid([(d[0], d[1]) for d in days], GREENS)
    p += [rect(28, 194, 784, .7), text(28, 215, f"{total} contributions in the last year", 14, font_weight=700)]
    save("heatmap", 840, 232, f"{total} GitHub contributions in the last year", p, FADE)


def leetcode_heatmap(gh, lc):
    end = gh["days"][-1][0]
    days = []
    for i in range(363, -1, -1):
        date = end - dt.timedelta(days=i)
        count = lc["calendar"].get(date, 0)
        days.append((date, 0 if not count else 1 if count < 3 else 2 if count < 5 else 3 if count < 9 else 4))
    s = lc["solved"]
    p = sheet(840, 232) + heading("LeetCode submissions", f"@{LEETCODE}")
    p += calendar_grid(days, AMBERS)
    p += [rect(28, 194, 784, .7), text(28, 215, f"{s['All']} problems solved", 14, font_weight=700),
          text(812, 215, f"Easy {s['Easy']}  ·  Medium {s['Medium']}  ·  Hard {s['Hard']}", 13, text_anchor="end")]
    save("leetcode-heatmap", 840, 232, f"LeetCode: {s['All']} problems solved", p, FADE)


def contest(lc):
    history, info = lc["history"], lc["contest"]
    low, high = min(history) - 20, max(history) + 20
    step = 560 / max(len(history) - 1, 1)
    pts = [(250 + i * step, 210 - (r - low) / (high - low) * 130) for i, r in enumerate(history)]
    line = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    p = sheet(840, 240) + heading("LeetCode contest rating", f"{info['attendedContestsCount']} contests")
    p += [text(28, 80, "CURRENT RATING", 11, MUTED, font_weight=700),
          text(26, 122, round(info["rating"]), 44, font_weight=700),
          text(28, 162, "TOP", 11, MUTED, font_weight=700), text(28, 186, f"{info['topPercentage']}%", 20, font_weight=700),
          text(130, 162, "PEAK", 11, MUTED, font_weight=700), text(130, 186, round(max(history)), 20, font_weight=700)]
    p += [rect(250, y, 560, .5, opacity=.3) for y in (80, 123, 166, 210)]
    p.append(f'<path d="{line} L{pts[-1][0]:.1f} 210 L250 210Z" fill="{RED}" opacity=".08"/>')
    p.append(f'<path class="l" pathLength="1" d="{line}" fill="none" stroke="{RED}" stroke-width="2.5"/>')
    p += [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{PAPER}" stroke="{RED}" stroke-width="1.8"/>' for x, y in pts]
    save("leetcode-contest", 840, 240, f"LeetCode contest rating {round(info['rating'])}", p,
         ".l{stroke-dasharray:1;animation:d 2s ease-out both}@keyframes d{from{stroke-dashoffset:1}}")


def tech_stack():
    count = ICONS.count(",") + 1
    icons = fetch(f"https://skillicons.dev/icons?i={ICONS}&theme=light&perline={count}")
    p = sheet(840, 140) + heading("Tech stack")
    p.append(embed(28, 70, 784, 48, icons, "image/svg+xml"))
    save("tech-stack", 840, 140, "Tech stack: Python, JavaScript, TypeScript, React, Next.js, Node.js, "
         "Express, Java, C++, MySQL, MongoDB, HTML, CSS, Tailwind CSS", p)


def projects():
    name, title, label, about, stack = FEATURED[0]
    p = sheet(840, 190) + heading("Best projects", "the lead story")
    p += [text(28, 88, title, 28, font_weight=700), text(812, 86, label, 11, RED, text_anchor="end", font_weight=700),
          paragraph(28, 114, about, 112, 14, 20), rect(28, 156, 784, .7), text(28, 174, stack, 12, MUTED, MONO)]
    save(name, 840, 190, f"{title}: {about}", p)
    for name, title, label, about, stack in FEATURED[1:]:
        p = sheet(420, 210)
        p += [text(24, 34, label, 10, RED, font_weight=700, letter_spacing=1),
              text(24, 66, title, 26, font_weight=700), rect(24, 80, 372, 2), rect(24, 84, 372, .7),
              paragraph(24, 106, about, 53, 13, 18), rect(24, 176, 372, .7), text(24, 193, stack, 11, MUTED, MONO)]
        save(name, 420, 210, f"{title}: {about}", p)


def strip(height, top=False, bottom=False):
    """One slice of a single long sheet. Slices stack with no gap in the README."""
    y1, y2 = 7.5 if top else 0, height - 7.5 if bottom else height
    p = [rect(0, 0, 840, height, PAPER), f'<path d="M7.5 {y1}V{y2}M832.5 {y1}V{y2}" stroke="{INK}"/>']
    if top or bottom:
        p.append(f'<path d="M7.5 {y1 if top else y2}H832.5" stroke="{INK}"/>')
    return p


def back_page():
    save("more-heading", 840, 66, "Also in print",
         strip(66, top=True) + heading("Also in print", "more projects"))
    for name, title, about, stack in MORE:
        p = strip(42) + [text(28, 26, title, 15, font_weight=700), text(232, 26, about, 13, font_style="italic"),
                         text(812, 26, f"{stack}  \u2192", 12, MUTED, MONO, text_anchor="end"),
                         rect(28, 41, 784, .5, opacity=.35)]
        save(name, 840, 42, f"{title}: {about}", p)

    p = strip(204) + [rect(28, 24, 784, 2), rect(28, 28, 784, .7),
                      text(28, 54, "CERTIFICATIONS COMPLETED", 14, font_weight=700, letter_spacing=2)]
    for i, (title, issuer, logos) in enumerate(CERTIFICATIONS):
        x = 28 + i * 270
        for j, logo in enumerate(logos):
            icon = fetch(f"https://cdn.simpleicons.org/{logo}")
            p.append(embed(x + j * 40, 74, 30, 30, icon, "image/svg+xml"))
        p += [text(x, 130, title, 17, font_weight=700),
              text(x, 149, issuer, 12, MUTED, font_style="italic")]
    p.append(text(420, 184, "and many more", 13, MUTED, text_anchor="middle", font_style="italic"))
    names = ", ".join(f"{t} ({i})" for t, i, _ in CERTIFICATIONS)
    save("certifications", 840, 204, f"Certifications completed: {names}, and many more", p)


def contact():
    p = strip(112, bottom=True) + [rect(28, 8, 784, 2), rect(28, 12, 784, .7),
        text(28, 58, "Letters to the editor", 24, font_weight=700, font_style="italic"),
        text(28, 84, "Internships, projects, or a problem worth solving.", 14),
        rect(564, 40, 248, 46), text(688, 69, "ganathavinash.site \u2192", 16, PAPER,
                                     text_anchor="middle", font_weight=700)]
    save("contact", 840, 112, "Contact me at ganathavinash.site", p)


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    gh, lc = github_data(), leetcode_data()
    header()
    newspaper(gh, lc)
    boarding_pass(gh)
    github_heatmap(gh)
    leetcode_heatmap(gh, lc)
    contest(lc)
    tech_stack()
    projects()
    back_page()
    contact()
