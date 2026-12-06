"""Generate the contribution graph (light and dark) from the GitHub API.

    GH_TOKEN=... python scripts/build_contributions.py

Writes assets/contributions-light.svg and assets/contributions-dark.svg.
Runs daily in .github/workflows/contributions.yml; locally, use
`GH_TOKEN=$(gh auth token)`.

Squares are monochrome, so the graph matches the banner rather than GitHub's
green. On load the weeks fill in left to right (CSS only; reduced-motion users
get a still image).
"""

import json
import os
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USER = "asaiyume"

CELL, GAP = 12, 3
STEP = CELL + GAP
LEFT, TOP = 0, 44
WEEKS = 53
W = LEFT + WEEKS * STEP - GAP
H = TOP + 7 * STEP - GAP + 2

# Opacity of the ink for each GitHub contribution level.
LEVELS = {
    "NONE": None,
    "FIRST_QUARTILE": 0.28,
    "SECOND_QUARTILE": 0.5,
    "THIRD_QUARTILE": 0.74,
    "FOURTH_QUARTILE": 1.0,
}

THEMES = {
    "light": {"ink": "#1f2328", "muted": "#59636e", "empty": "#1f2328", "empty_op": 0.07},
    "dark": {"ink": "#f0f6fc", "muted": "#9198a1", "empty": "#f0f6fc", "empty_op": 0.08},
}

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays { date contributionCount contributionLevel }
        }
      }
    }
  }
}
"""

MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def fetch() -> dict:
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("Set GH_TOKEN (locally: GH_TOKEN=$(gh auth token)).")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if "errors" in body:
        raise SystemExit(f"GitHub API error: {body['errors']}")
    return body["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def svg(cal: dict, t: dict) -> str:
    weeks = cal["weeks"][-WEEKS:]
    total = cal["totalContributions"]
    cells, labels = [], []
    last_month = None

    for wi, week in enumerate(weeks):
        x = LEFT + wi * STEP
        first = week["contributionDays"][0]["date"]
        month = int(first[5:7])
        if month != last_month and wi < WEEKS - 2:
            if last_month is not None:
                labels.append(f'<text class="m" x="{x}" y="{TOP - 8}">{MONTHS[month - 1]}</text>')
            last_month = month
        # Shrinking-gap wave: early weeks start quickly, the tail catches up.
        delay = round(140 + (wi ** 0.85) * 14)
        for day in week["contributionDays"]:
            dow = int(_weekday(day["date"]))
            y = TOP + dow * STEP
            op = LEVELS[day["contributionLevel"]]
            fill, opacity = (t["empty"], t["empty_op"]) if op is None else (t["ink"], op)
            n = day["contributionCount"]
            tip = f'{n} contribution{"" if n == 1 else "s"} on {day["date"]}'
            cells.append(
                f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2.5" fill="{fill}" '
                f'fill-opacity="{opacity}" style="animation-delay:{delay}ms"><title>{tip}</title></rect>'
            )

    legend_x = W - (5 * STEP) - 34
    legend = [f'<text class="m" x="{legend_x - 6}" y="18" text-anchor="end">Less</text>']
    for i, op in enumerate([t["empty_op"], 0.28, 0.5, 0.74, 1.0]):
        fill = t["empty"] if i == 0 else t["ink"]
        legend.append(
            f'<rect x="{legend_x + i * STEP}" y="8" width="{CELL}" height="{CELL}" rx="2.5" fill="{fill}" fill-opacity="{op}" />'
        )
    legend.append(f'<text class="m" x="{legend_x + 5 * STEP + 3}" y="18">More</text>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{total} contributions in the last year">
  <style>
    .cap {{ font: 13px ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif; fill: {t['muted']}; }}
    .cap b {{ fill: {t['ink']}; font-weight: 600; }}
    .m {{ font: 11px ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif; fill: {t['muted']}; }}
    .cells rect {{ animation: pop 0.6s cubic-bezier(0.23, 1, 0.32, 1) both; transform-box: fill-box; transform-origin: center; }}
    @keyframes pop {{ from {{ opacity: 0; transform: scale(0.6); }} }}
    @media (prefers-reduced-motion: reduce) {{ .cells rect {{ animation: none; }} }}
  </style>
  <text class="cap" x="0" y="18"><tspan font-weight="600" fill="{t['ink']}">{total:,}</tspan> contributions in the last year</text>
  {''.join(legend)}
  {''.join(labels)}
  <g class="cells">{''.join(cells)}</g>
</svg>
"""


def _weekday(date: str) -> int:
    from datetime import date as d

    return (d.fromisoformat(date).weekday() + 1) % 7  # Sunday = 0, like GitHub


def main() -> None:
    cal = fetch()
    for mode, theme in THEMES.items():
        out = ROOT / f"assets/contributions-{mode}.svg"
        out.write_text(svg(cal, theme), encoding="utf-8", newline="\n")
        print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB, {cal['totalContributions']} contributions)")


if __name__ == "__main__":
    main()
