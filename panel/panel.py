"""Draws the switch panel in the profile README.

Each port is one of my public repos. Its light shows how long ago the last push
was. A daily GitHub Action runs this; it needs nothing outside Python itself.

    python panel/panel.py                  ask GitHub, write wide.svg and narrow.svg
    python panel/panel.py --data repos.json    use saved API output instead
"""

import argparse
import base64
import json
import os
import urllib.request
from datetime import datetime, timezone
from html import escape
from pathlib import Path

HERE = Path(__file__).parent
USER = "H4ch1Net"

# repo name, label on the port, cable color (the same colors as on h4ch1.net)
PORTS = [
    ("sentryd", "sentryd", "#e23d28"),
    ("lunar-landing-site-navigator", "lunar-nav", "#f7c412"),
    ("Recurse", "Recurse", "#f47b20"),
    ("argus", "Argus", "#17a39b"),
    ("switch-vis-v2", "switch-vis", "#1f66e5"),
    ("ks-led-controller", "KS Light", "#7b5bd1"),
    ("bagley-assistant", "Bagley", "#a9b0b2"),
    ("Nexus", "Nexus", "#eceae2"),
]

WEEK, SEASON, YEAR = 7, 90, 365  # days


def fetch():
    """The user's public repos, as the GitHub API returns them."""
    request = urllib.request.Request(
        f"https://api.github.com/users/{USER}/repos?per_page=100&sort=pushed",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-panel"},
    )
    if token := os.environ.get("GITHUB_TOKEN"):
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def last_pushes(repos):
    """Map each repo in PORTS to the time of its last push."""
    public = {r["name"]: r["pushed_at"] for r in repos if not r["private"]}
    missing = [name for name, _, _ in PORTS if name not in public]
    if missing:
        # Fail loudly: the old panel stays up and the Action shows the error.
        raise SystemExit(f"not a public repo of {USER}: {', '.join(missing)}")
    return {name: datetime.fromisoformat(public[name].replace("Z", "+00:00")) for name, _, _ in PORTS}


def light(pushed, now):
    """blink: this week. green: last three months. amber: last year. off: older."""
    days = (now - pushed).days
    if days < WEEK:
        return "blink"
    if days < SEASON:
        return "green"
    return "amber" if days < YEAR else "off"


def when(pushed, now):
    """"Oct 12", or "Oct 2024" once it is most of a year old."""
    if (now - pushed).days < 300:
        return f"{pushed:%b} {pushed.day}"
    return f"{pushed:%b %Y}"


# Drawing ---------------------------------------------------------------------

STYLE = """
@font-face{font-family:B;src:url(data:font/woff2;base64,FONT)}
text{font:600 14.5px B,'Arial Narrow',Arial,sans-serif}
.name{fill:#14181a;text-anchor:middle}
.date{fill:#c3cbcc;font-size:13px}
.plate{fill:#e6ebe9;font-size:21px}
.sub{fill:#aeb8b9;font-size:13px}
.led{fill:#3a4447}
.green,.blink{fill:#35e27f}
.amber{fill:#ffab1f}
.blink{animation:b 1.3s steps(1) infinite}
@keyframes b{0%,18%,46%,72%{fill:#35e27f}9%,34%,60%{fill:#1d6b41}}
@media(prefers-reduced-motion:reduce){.blink{animation:none}}
"""

UNIT = 116  # height of one switch
LANE = 8  # space between cables in a bundle
JACK_W, JACK_H = 38, 32


def shade(color, amount):
    """Mix a #rrggbb color toward black (amount < 0) or white (amount > 0)."""
    target = 255 if amount > 0 else 0
    parts = [int(color[i : i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(c + (target - c) * abs(amount)):02x}" for c in parts)


def unit(top, width, left, ports):
    """One switch with its cables. `left` is the space kept for the name plate."""
    out = [
        f'<rect x="1" y="{top + 1}" width="{width - 2}" height="{UNIT - 2}" rx="4" fill="#262c2e" stroke="#4b5558"/>'
    ]
    for x in (11, width - 11):
        for y in (top + 14, top + UNIT - 14):
            out.append(f'<circle cx="{x}" cy="{y}" r="4" fill="#7f8a8d"/><path d="M{x - 2.5} {y}h5" stroke="#2b3234"/>')

    pitch = (width - left - 24) / len(ports)
    cables, plugs = [], []
    for i, (label, color, state, date) in enumerate(ports):
        cx = round(left + pitch * (i + 0.5), 1)
        x, y = cx - JACK_W / 2, top + 66
        tape = pitch - 8
        out.append(
            f'<rect x="{cx - tape / 2:.1f}" y="{top + 14}" width="{tape:.1f}" height="23" rx="1.5" fill="#f3efdf"/>'
            f'<text x="{cx}" y="{top + 30.5}" class="name">{escape(label)}</text>'
            f'<rect x="{x}" y="{top + 47}" width="11" height="6" rx="1" class="led {state}"/>'
            f'<text x="{x + 15}" y="{top + 55}" class="date">{date}</text>'
            f'<rect x="{x - 2}" y="{y - 2}" width="{JACK_W + 4}" height="{JACK_H + 4}" rx="2" fill="#3a4346"/>'
            f'<path d="M{x} {y + 6}h10v-6h18v6h10v26h-38z" fill="#050607"/>'
        )
        # Down from the plug, then right along the bundle. The leftmost cable takes
        # the lowest lane, so none of them cross.
        lane = top + UNIT + 14 + LANE * (len(ports) - 1 - i)
        path = f"M{cx} {y + 24}V{lane - 12}q0 12 12 12H{width}"
        dark = shade(color, -0.38)
        cables.append(
            f'<g fill="none"><path d="{path}" stroke="{dark}" stroke-width="7.5"/>'
            f'<path d="{path}" stroke="{color}" stroke-width="5.2"/>'
            f'<path d="{path}" stroke="{shade(color, 0.45)}" stroke-width="1.2" transform="translate(-1 -1.2)" opacity=".8"/></g>'
        )
        plugs.append(
            f'<path d="M{cx - 11} {y + 9}h22l-2 18q-1 5 -4 6h-10q-3 -1 -4 -6z" fill="{color}" stroke="{dark}"/>'
            f'<path d="M{cx - 6} {y + 17}h12M{cx - 5} {y + 22}h10" stroke="{dark}"/>'
        )
    return "".join(out + cables + plugs)


def svg(width, rows, left, ports):
    """The whole picture: `rows` switches stacked, each with its share of ports."""
    share = len(ports) // rows
    pitch = UNIT + 14 + LANE * (share - 1) + 18
    height = pitch * rows - 8
    body = "".join(unit(r * pitch, width, left, ports[r * share : (r + 1) * share]) for r in range(rows))
    if left > 60:
        body += (
            f'<text x="26" y="36" class="plate">H4CH1.NET</text>'
            f'<text x="26" y="58" class="sub">Last push to</text><text x="26" y="74" class="sub">each repo</text>'
        )
    font = base64.b64encode((HERE / "font.woff2").read_bytes()).decode()
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">'
        f'<style>{STYLE.replace("FONT", font).replace(chr(10), "")}</style>{body}</svg>\n'
    )


def draw(pushes, now):
    ports = [(label, color, light(pushes[n], now), when(pushes[n], now)) for n, label, color in PORTS]
    return {"wide.svg": svg(840, 1, 134, ports), "narrow.svg": svg(400, 2, 24, ports)}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, help="JSON file with the repos API output")
    args = parser.parse_args()
    repos = json.loads(args.data.read_text()) if args.data else fetch()
    for name, picture in draw(last_pushes(repos), datetime.now(timezone.utc)).items():
        (HERE / name).write_text(picture)


if __name__ == "__main__":
    main()
