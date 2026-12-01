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
        bg_top="#090d14",
        bg_bot="#0e141f",
        border="#212a36",
        dot="#1d2837",
        glow="#22c55e",
        glow_op="0.20",
        shadow="#020408",
        shadow_op="0.65",
        ink="#e6edf3",
        mute="#7d8998",
        pill_bg="#141d29",
        pill_border="#2a384a",
        plinth_top="#151d28",
        plinth_left="#0f1620",
        plinth_right="#090e15",
        plinth_rim="#283546",
        plinth_edge="#1f2a38",
        levels=["#1b2431", "#145333", "#118244", "#27b34c", "#47e66a"],
        rims=["#263244", "#247d4e", "#26ad60", "#52d973", "#98ffb0"],
        left_top=0.80, left_bot=0.46,
        right_top=0.60, right_bot=0.30,
        peak_accent="#47e66a",
    ),
    "light": dict(
        bg_top="#ffffff",
        bg_bot="#f3f6fa",
        border="#d8e0e8",
        dot="#cbd5e1",
        glow="#22c55e",
        glow_op="0.10",
        shadow="#64748b",
        shadow_op="0.18",
        ink="#1f2328",
        mute="#64748b",
        pill_bg="#ffffff",
        pill_border="#cbd5e1",
        plinth_top="#f1f5f9",
        plinth_left="#dfe7f0",
        plinth_right="#cbd5e1",
        plinth_rim="#ffffff",
        plinth_edge="#cbd5e1",
        levels=["#e2e8f0", "#86efac", "#4ade80", "#22c55e", "#15803d"],
        rims=["#f1f5f9", "#bbf7d0", "#86efac", "#4ade80", "#22c55e"],
        left_top=0.90, left_bot=0.72,
        right_top=0.78, right_bot=0.58,
        peak_accent="#15803d",
    ),
}


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def shade(hex_color, factor):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"#{min(255, int(r * factor)):02x}{min(255, int(g * factor)):02x}{min(255, int(b * factor)):02x}"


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


def poly(pts, fill, stroke=None, sw=0.5, extra=""):
    p = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    s = f' stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"' if stroke else ""
    return f'<polygon points="{p}" fill="{fill}"{s}{extra}/>'


def render(theme, data):
    c = THEMES[theme]
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    nw = len(weeks)
    all_days = [d for w in weeks for d in w["contributionDays"]]
    total = cal["totalContributions"]
    mx = max((d["contributionCount"] for d in all_days), default=0)

    # Isometric projection: week runs down-right, day-of-week runs down-left
    wx, wy = 13.4, 3.8
    rx, ry = -11.6, 6.4
    gap = 0.84
    gwx, gwy = wx * gap, wy * gap
    grx, gry = rx * gap, ry * gap
    pad = (1 - gap) / 2
    max_h = 178.0
    m = 0.65
    thick = 18.0

    def height_of(count):
        if count <= 0 or mx <= 0:
            return 2.6
        return 6.0 + (max_h - 6.0) * (math.log1p(count) / math.log1p(mx))

    # Locate peak day for callout and compute exact vertical bounds
    peak = None
    min_rel_y = (-m) * wy + (-m) * ry
    for w_idx, week in enumerate(weeks):
        for d in week["contributionDays"]:
            r_idx = (date.fromisoformat(d["date"]).weekday() + 1) % 7
            h = height_of(d["contributionCount"])
            top_y = (w_idx + pad) * wy + (r_idx + pad) * ry - h
            if top_y < min_rel_y:
                min_rel_y = top_y
            if d["contributionCount"] > 0 and (peak is None or d["contributionCount"] >= peak[2]["contributionCount"]):
                peak = (w_idx, r_idx, d, h)

    peak_extra = 52.0 if peak else 0.0
    if peak:
        pw, pr, _, ph = peak
        peak_top = (pw + pad) * wy + (pr + pad) * ry - ph - peak_extra
        min_rel_y = min(min_rel_y, peak_top)

    ox = (W - (nw * wx + 7 * rx)) / 2
    oy = 36.0 - min_rel_y
    plinth_bottom = oy + (nw + m) * wy + (7 + m) * ry + thick
    H = math.ceil(plinth_bottom + 54.0)

    def pt(w, r, z=0.0):
        return ox + w * wx + r * rx, oy + w * wy + r * ry - z

    # Center ambient glow around the weighted center of contributions
    glow_cx, glow_cy = 58.0, 56.0
    if total > 0:
        sx_w = sy_w = 0.0
        for w_idx, week in enumerate(weeks):
            for d in week["contributionDays"]:
                n = d["contributionCount"]
                if n > 0:
                    r_idx = (date.fromisoformat(d["date"]).weekday() + 1) % 7
                    gx, gy = pt(w_idx + 0.5, r_idx + 0.5, height_of(n) * 0.45)
                    sx_w += gx * n
                    sy_w += gy * n
        glow_cx = max(15.0, min(85.0, (sx_w / total) / W * 100))
        glow_cy = max(15.0, min(85.0, (sy_w / total) / H * 100))

    # Defs: card gradient, ambient glow, dot texture, shadow blur, and per-level side face gradients
    defs = [
        f'<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{c["bg_top"]}"/>'
        f'<stop offset="100%" stop-color="{c["bg_bot"]}"/></linearGradient>',
        f'<radialGradient id="glow" cx="{glow_cx:.1f}%" cy="{glow_cy:.1f}%" r="48%">'
        f'<stop offset="0%" stop-color="{c["glow"]}" stop-opacity="{c["glow_op"]}"/>'
        f'<stop offset="100%" stop-color="{c["glow"]}" stop-opacity="0"/></radialGradient>',
        f'<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">'
        f'<circle cx="1.5" cy="1.5" r="1" fill="{c["dot"]}" opacity="0.5"/></pattern>',
        '<filter id="sh" x="-15%" y="-25%" width="130%" height="160%">'
        '<feGaussianBlur stdDeviation="10"/></filter>',
        '<filter id="pglow" x="-40%" y="-40%" width="180%" height="180%">'
        '<feGaussianBlur stdDeviation="4" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>',
    ]
    for i, col in enumerate(c["levels"]):
        defs.append(
            f'<linearGradient id="l{i}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0%" stop-color="{shade(col, c["left_top"])}"/>'
            f'<stop offset="100%" stop-color="{shade(col, c["left_bot"])}"/></linearGradient>'
        )
        defs.append(
            f'<linearGradient id="r{i}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0%" stop-color="{shade(col, c["right_top"])}"/>'
            f'<stop offset="100%" stop-color="{shade(col, c["right_bot"])}"/></linearGradient>'
        )

    o = [
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="14" fill="url(#bg)" stroke="{c["border"]}"/>',
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="13.5" fill="url(#dots)"/>',
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="13.5" fill="url(#glow)"/>',
    ]

    # Soft cast shadow under the 3D plinth
    p00 = pt(-m, -m)
    p10 = pt(nw + m, -m)
    p11 = pt(nw + m, 7 + m)
    p01 = pt(-m, 7 + m)
    sy = thick + 12.0
    o.append(
        poly([(x, y + sy) for x, y in (p00, p10, p11, p01)], c["shadow"],
             extra=f' opacity="{c["shadow_op"]}" filter="url(#sh)"')
    )

    # Two-face beveled 3D plinth
    b10 = (p10[0], p10[1] + thick)
    b11 = (p11[0], p11[1] + thick)
    b01 = (p01[0], p01[1] + thick)
    o += [
        poly([p01, p11, b11, b01], c["plinth_left"], c["plinth_edge"], 0.8),
        poly([p10, p11, b11, b10], c["plinth_right"], c["plinth_edge"], 0.8),
        poly([p00, p10, p11, p01], c["plinth_top"], c["plinth_edge"], 0.8),
        # Subtle specular top-front rim catching overhead light
        f'<polyline points="{p01[0]:.1f},{p01[1]:.1f} {p11[0]:.1f},{p11[1]:.1f} {p10[0]:.1f},{p10[1]:.1f}" '
        f'fill="none" stroke="{c["plinth_rim"]}" stroke-width="1" opacity="0.75"/>',
    ]

    # Month labels along the front-left edge (skip partial leading sliver to prevent overlap)
    last_month = None
    last_label_w = -4
    for w_idx, week in enumerate(weeks):
        if not week["contributionDays"]:
            continue
        d0 = date.fromisoformat(week["contributionDays"][0]["date"])
        if d0.month != last_month and w_idx < nw - 1:
            last_month = d0.month
            if w_idx == 0 and d0.day > 20:
                continue
            if w_idx - last_label_w < 3:
                continue
            last_label_w = w_idx
            lx, ly = pt(w_idx + 0.5, 7 + m + 0.95)
            o.append(
                f'<text x="{lx:.1f}" y="{ly + thick + 2:.1f}" font-family="{MONO}" font-size="10" '
                f'fill="{c["mute"]}" text-anchor="middle" opacity="0.85">{d0.strftime("%b")}</text>'
            )

    # Contribution columns in strict painter's order (back to front)
    for w_idx, week in enumerate(weeks):
        for day in week["contributionDays"]:
            r_idx = (date.fromisoformat(day["date"]).weekday() + 1) % 7
            count = day["contributionCount"]
            lvl = level_of(day, mx)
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

            o += [
                poly([t3, t2, c2, c3], f"url(#l{lvl})"),
                poly([t1, t2, c2, c1], f"url(#r{lvl})"),
                poly([t0, t1, t2, t3], c["levels"][lvl], c["rims"][lvl], 0.55 if count > 0 else 0.35),
            ]

    # Peak day callout pin
    if peak:
        pw, pr, pd, ph = peak
        px0, py0 = pt(pw + pad, pr + pad)
        cx = px0 + (gwx + grx) / 2
        cy = py0 + (gwy + gry) / 2 - ph
        label = f'{pd["contributionCount"]} · {date.fromisoformat(pd["date"]).strftime("%b %d")}'
        pill_w = len(label) * 7.0 + 20
        bx = max(24.0 + pill_w / 2, min(W - 24.0 - pill_w / 2, cx))
        by = cy - 34.0
        o += [
            f'<line x1="{cx:.1f}" y1="{cy - 2:.1f}" x2="{cx:.1f}" y2="{by + 11:.1f}" '
            f'stroke="{c["peak_accent"]}" stroke-width="1.2" stroke-dasharray="2.5 2.5" opacity="0.85"/>',
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="2.6" fill="{c["peak_accent"]}" filter="url(#pglow)"/>',
            f'<rect x="{bx - pill_w / 2:.1f}" y="{by - 11:.1f}" width="{pill_w:.1f}" height="22" rx="11" '
            f'fill="{c["pill_bg"]}" stroke="{c["pill_border"]}" stroke-width="1"/>',
            f'<text x="{bx:.1f}" y="{by + 3.5:.1f}" font-family="{MONO}" font-size="11" font-weight="600" '
            f'fill="{c["ink"]}" text-anchor="middle">{esc(label)}</text>',
        ]

    # Subtle bottom telemetry & level legend (no top title)
    fy = H - 18
    start = date.fromisoformat(all_days[0]["date"]).strftime("%b %Y") if all_days else ""
    end = date.fromisoformat(all_days[-1]["date"]).strftime("%b %Y") if all_days else ""
    span = f"{start} – {end}" if start and end else ""
    o.append(
        f'<text x="24" y="{fy}" font-family="{MONO}" font-size="11" fill="{c["mute"]}">'
        f'<tspan fill="{c["ink"]}" font-weight="600">{total:,}</tspan> contributions · {esc(span)}</text>'
    )

    lx = W - 24
    o.append(f'<text x="{lx}" y="{fy}" font-family="{MONO}" font-size="10.5" fill="{c["mute"]}" text-anchor="end">More</text>')
    sx = lx - 31
    for col in reversed(c["levels"]):
        sx -= 13
        o.append(f'<rect x="{sx}" y="{fy - 9}" width="10" height="10" rx="2.5" fill="{col}" stroke="{c["border"]}" stroke-width="0.5"/>')
    o.append(f'<text x="{sx - 6}" y="{fy}" font-family="{MONO}" font-size="10.5" fill="{c["mute"]}" text-anchor="end">Less</text>')

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        f'aria-label="{esc(USER)}: 3D isometric contribution skyline ({total:,} contributions, {esc(span)}).">\n'
        f"<defs>\n" + "\n".join(defs) + "\n</defs>\n"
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
