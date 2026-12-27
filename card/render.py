"""Draws the profile card. Runs every night so the GitHub numbers stay current.

The portrait is a hex dump: read the digits left to right and they spell MESSAGE.
"""
import datetime
import json
import os
import pathlib
import urllib.request
from html import escape
from itertools import cycle, groupby

HERE = pathlib.Path(__file__).parent
LOGIN = "shawrhit"
MESSAGE = "The closer the code sits to the hardware, the fewer places there are left to hide. "
THEMES = {
    "dark": dict(bg="#0f1216", line="#2a3038", ink="#e4e8ed", two="#99a2ad", fade=".45", mute="#69727d", hot="#ff7a59",
                 tones=["#20262e", "#2c343e", "#414b57", "#5f6b78", "#84909c", "#a9b3bd", "#cdd4da", "#f4f6f8"]),
    "light": dict(bg="#fbfbfa", line="#dcdfe3", ink="#1d2228", two="#59626d", fade=".6", mute="#6b7580", hot="#c2401c",
                  tones=["#0b0e12", "#1a2027", "#323a44", "#4d5661", "#6b7580", "#8a949e", "#aab2ba", "#ccd2d7"]),
}
QUERY = """query($login: String!) { user(login: $login) { createdAt followers { totalCount }
  repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) { totalCount nodes { stargazerCount } }
  contributionsCollection { contributionCalendar { totalContributions } } } }"""


def stats():
    body = json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode()
    call = urllib.request.Request("https://api.github.com/graphql", body, {"Authorization": f"bearer {os.environ['GH_TOKEN']}"})
    user = json.load(urllib.request.urlopen(call, timeout=30))["data"]["user"]
    since = datetime.date.fromisoformat(user["createdAt"][:10])
    today = datetime.date.today()
    years = today.year - since.year - ((today.month, today.day) < (since.month, since.day))
    repos = user["repositories"]
    return dict(
        uptime=f"{years} years on GitHub",
        repos=f"{repos['totalCount']} repos, {sum(r['stargazerCount'] for r in repos['nodes'])} stars",
        commits=f"{user['contributionsCollection']['contributionCalendar']['totalContributions']} contributions in a year",
    )


def log(s):
    return [
        ("boot", "Rohit Kumar Shaw"), ("role", "Firmware engineer, Ahmedabad"), ("task", "Low-level stack at anedya.io"), None,
        ("chips", "BK7258, ESP32, PSoC 5LP, PIC"), ("os", "FreeRTOS, bare metal, Linux"), ("bus", "MQTT, WebRTC, Modbus, I2C"), ("lang", "C, C++, Python"), None,
        ("webrtc", "720p video on the BK7258"), ("vecc", "Cyclotron control firmware"), ("kryos", "Medical cold-chain gateway"), ("simlab", "8085 and 8051 in the browser"), None,
        ("uptime", s["uptime"]), ("flash", s["repos"]), ("irq", s["commits"]),
    ]


def portrait(x, y, c, width):
    rows = (HERE / "portrait.txt").read_text().split()
    wide = width / len(rows[0])
    high = wide * 1.75
    digits = cycle(MESSAGE.encode().hex().upper())
    back, front = [], []
    for r, row in enumerate(rows):
        col = 0
        for tone, run in groupby(row):
            n = len(list(run))
            if tone != ".":
                left, fill = f"{x + col * wide:.1f}", c["tones"][int(tone)]
                back.append(f'<path d="M{left} {y + r * high:.2f}h{n * wide:.2f}v{high:.2f}h-{n * wide:.2f}z" fill="{fill}"/>')
                text = "".join(next(digits) for _ in range(n))
                front.append(f'<text x="{left}" y="{y + (r + 0.82) * high:.1f}" fill="{fill}" textLength="{n * wide:.1f}">{text}</text>')
            col += n
    return (f'<g opacity="{c["fade"]}" shape-rendering="crispEdges">{"".join(back)}</g>'
            f'<g font-size="{wide / 0.6:.2f}" font-weight="700">{"".join(front)}</g>')


def card(theme, phone, s):
    c = THEMES[theme]
    lines = log(s)
    size, step = (15, 25) if phone else (15, 23)
    px, py, ps = (46, 20, 354) if phone else (24, 40, 376)
    lx, ly = (20, 430) if phone else (430, 48)
    width = 446 if phone else 860
    height = ly + step * len(lines) + 34 if phone else 452
    tag = lx + (0 if phone else 78)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{escape("; ".join(f"{k}: {v}" for k, v in filter(None, lines)))}">',
        "<style>text{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace;white-space:pre}"
        ".l{animation:a .01s both}.c{animation:b 1.2s steps(1) infinite}@keyframes a{from{opacity:0}}@keyframes b{50%{opacity:0}}"
        "@media (prefers-reduced-motion:reduce){.l,.c{animation:none}}</style>",
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="12" fill="{c["bg"]}" stroke="{c["line"]}"/>',
        portrait(px, py, c, ps), f'<g font-size="{size}">',
    ]
    clock = 0.0
    y = ly
    for i, item in enumerate(lines):
        if item:
            clock += 0.004 + (i * 37 % 11) / 1000
            stamp = "" if phone else f'<text x="{lx}" y="{y}" fill="{c["mute"]}">[{clock:.3f}]</text>'
            strong = ' font-weight="600"' if i == 0 else ""
            out.append(f'<g class="l" style="animation-delay:{0.3 + i * 0.09:.2f}s">{stamp}<text x="{tag}" y="{y}" fill="{c["hot"]}">{item[0]}</text>'
                       f'<text x="{tag + 72}" y="{y}" fill="{c["ink"]}"{strong}>{escape(item[1])}</text></g>')
            y += step
        else:
            y += step * 0.6
    out.append(f'<text x="{tag}" y="{y + 6}" fill="{c["two"]}">ready&gt;</text><rect class="c" x="{tag + 63}" y="{y - 7}" width="9" height="16" fill="{c["hot"]}"/></g></svg>')
    if phone:
        out[0] = out[0].replace(f" {height}\"", f" {y + 26:.0f}\"").replace(f'height="{height}"', f'height="{y + 26:.0f}"')
        out[2] = out[2].replace(f'height="{height - 1}"', f'height="{y + 25:.0f}"')
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    numbers = stats()
    for theme in THEMES:
        for phone in (False, True):
            (HERE / f"{theme}{'-phone' if phone else ''}.svg").write_text(card(theme, phone, numbers))
