#!/usr/bin/env python3
"""Builds assets/profile-dark.svg and assets/profile-light.svg: a 3D isometric contribution skyline.

The README picks one per visitor with <picture> + prefers-color-scheme, matching their GitHub theme.
Needs: gh CLI + GH_TOKEN, and PROFILE_USER (defaults to inferism). Set PROFILE_FAKE=<json file> to test offline.
"""
import json
import math
import os
import subprocess
from datetime import date

USER = os.environ.get("PROFILE_USER", "inferism")  # not USERNAME: that's the OS account on Windows
W = 960

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            contributionLevel
          }
        }
      }
    }
  }
}"""

FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,'SF Mono',Menlo,Consolas,monospace"

LEVEL_INDEX = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}

THEMES = {
    "dark": dict(
        bg="#0d1117",
        border="#30363d",
        ink="#e6edf3",
        mute="#8b949e",
        plinth_top="#161b22",
        plinth_left="#11161d",
        plinth_right="#0b0f14",
        plinth_stroke="#21262d",
        levels=["#1b222c", "#0e4429", "#006d32", "#26a641", "#39d353"],
    ),
    "light": dict(
        bg="#ffffff",
        border="#d0d7de",
        ink="#1f2328",
        mute="#656d76",
        plinth_top="#f6f8fa",
        plinth_left="#e8edf2",
        plinth_right="#d8dee4",
        plinth_stroke="#d0d7de",
        levels=["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
    ),
}


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def shade(hex_color, factor):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"#{int(r * factor):02x}{int(g * factor):02x}{int(b * factor):02x}"


def fetch():
    fake = os.environ.get("PROFILE_FAKE")
    if fake:
        with open(fake, encoding="utf8") as f:
            return json.load(f)
    out = subprocess.run(
        ["gh", "api", "graphql", "-f", f"login={USER}", "-f", f"query={QUERY}"],
        check=True, capture_output=True, text=True,
    ).stdout
    return json.loads(out)


def level_of(day, mx):
    lvl = day.get("contributionLevel")
    if lvl in LEVEL_INDEX:
        return LEVEL_INDEX[lvl]
    n = day["contributionCount"]
    if n <= 0 or mx <= 0:
        return 0
    return min(4, max(1, math.ceil(4 * n / mx)))


def poly(pts, fill, stroke=None, sw=0.5):
    p = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    s = f' stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"' if stroke else ""
    return f'<polygon points="{p}" fill="{fill}"{s}/>'


def render(theme, data):
    c = THEMES[theme]
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    nw = len(weeks)
    all_days = [d for w in weeks for d in w["contributionDays"]]
    total = cal["totalContributions"]
    mx = max((d["contributionCount"] for d in all_days), default=0)

    # Isometric basis: week goes down-right, day-of-week goes down-left
    wx, wy = 13.4, 3.6
    rx, ry = -11.4, 6.2
    gap = 0.84
    gwx, gwy = wx * gap, wy * gap
    grx, gry = rx * gap, ry * gap
    pad = (1 - gap) / 2

    # Center the 53x7 baseplate horizontally and fit vertical bounds to the actual peaks
    ox = (W - (nw * wx + 7 * rx)) / 2
    max_h = 155.0
    m = 0.55
    thick = 16.0

    def height_of(count):
        return 4.0 + (max_h - 4.0) * (math.log1p(count) / math.log1p(mx)) if count > 0 and mx > 0 else 2.2

    min_rel_y = min(
        [(-m) * wy + (-m) * ry] + [
            (w_idx + pad) * wy + ((date.fromisoformat(d["date"]).weekday() + 1) % 7 + pad) * ry - height_of(d["contributionCount"])
            for w_idx, week in enumerate(weeks) for d in week["contributionDays"]
        ]
    )
    oy = 74.0 - min_rel_y
    max_y = oy + (nw + m) * wy + (7 + m + 1.15) * ry + thick + 24.0
    H = math.ceil(max_y)

    def pt(w, r, z=0.0):
        return ox + w * wx + r * rx, oy + w * wy + r * ry - z

    o = [f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{c["bg"]}" stroke="{c["border"]}"/>']

    # Minimal header
    start = date.fromisoformat(all_days[0]["date"]).strftime("%b %Y") if all_days else ""
    end = date.fromisoformat(all_days[-1]["date"]).strftime("%b %Y") if all_days else ""
    span = f"{start} – {end}" if start and end else ""
    o += [
        f'<text x="28" y="38" font-family="{FONT}" font-size="15" font-weight="600" fill="{c["ink"]}">'
        f'{esc(USER)} <tspan fill="{c["mute"]}" font-weight="400">· 3D contribution skyline</tspan></text>',
        f'<text x="{W - 28}" y="38" font-family="{MONO}" font-size="12" fill="{c["mute"]}" text-anchor="end">'
        f'{total:,} contributions · {esc(span)}</text>',
    ]

    # 3D plinth beneath the calendar grid
    p00 = pt(-m, -m)
    p10 = pt(nw + m, -m)
    p11 = pt(nw + m, 7 + m)
    p01 = pt(-m, 7 + m)
    b10 = (p10[0], p10[1] + thick)
    b11 = (p11[0], p11[1] + thick)
    b01 = (p01[0], p01[1] + thick)
    o += [
        poly([p01, p11, b11, b01], c["plinth_left"], c["plinth_stroke"], 0.8),
        poly([p10, p11, b11, b10], c["plinth_right"], c["plinth_stroke"], 0.8),
        poly([p00, p10, p11, p01], c["plinth_top"], c["plinth_stroke"], 0.8),
    ]

    # Month labels along the front-left edge
    last_month = None
    for w_idx, week in enumerate(weeks):
        if not week["contributionDays"]:
            continue
        d0 = date.fromisoformat(week["contributionDays"][0]["date"])
        if d0.month != last_month and w_idx < nw - 1:
            last_month = d0.month
            lx, ly = pt(w_idx + 0.5, 7 + m + 1.15)
            o.append(
                f'<text x="{lx:.1f}" y="{ly + thick:.1f}" font-family="{MONO}" font-size="10.5" '
                f'fill="{c["mute"]}" text-anchor="middle">{d0.strftime("%b")}</text>'
            )

    # Contribution columns in strict painter's order (back to front)
    for w_idx, week in enumerate(weeks):
        for day in week["contributionDays"]:
            d = date.fromisoformat(day["date"])
            r_idx = (d.weekday() + 1) % 7  # GitHub weeks start on Sunday = 0
            count = day["contributionCount"]
            lvl = level_of(day, mx)
            top_col = c["levels"][lvl]
            h = height_of(count)

            x0, y0 = pt(w_idx + pad, r_idx + pad)
            c0 = (x0, y0)
            c1 = (x0 + gwx, y0 + gwy)
            c2 = (x0 + gwx + grx, y0 + gwy + gry)
            c3 = (x0 + grx, y0 + gry)

            t0 = (c0[0], c0[1] - h)
            t1 = (c1[0], c1[1] - h)
            t2 = (c2[0], c2[1] - h)
            t3 = (c3[0], c3[1] - h)

            left_col = shade(top_col, 0.78 if theme == "dark" else 0.86)
            right_col = shade(top_col, 0.56 if theme == "dark" else 0.72)

            if count > 0:
                o += [
                    poly([t3, t2, c2, c3], left_col),
                    poly([t1, t2, c2, c1], right_col),
                    poly([t0, t1, t2, t3], top_col),
                ]
            else:
                o.append(poly([t0, t1, t2, t3], top_col))

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        f'aria-label="{esc(USER)}: 3D isometric contribution skyline ({total:,} contributions, {esc(span)}).">\n'
        + "\n".join(o)
        + "\n</svg>\n"
    )


def main():
    data = fetch()
    os.makedirs("assets", exist_ok=True)
    for theme in THEMES:
        with open(f"assets/profile-{theme}.svg", "w", encoding="utf8", newline="\n") as f:
            f.write(render(theme, data))


if __name__ == "__main__":
    main()
