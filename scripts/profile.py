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
        bg_top="#060b14",
        bg_bot="#0d1726",
        border="#223144",
        dot="#22354c",
        glow="#22e37d",
        glow_op="0.34",
        glow2="#0ea5e9",
        glow2_op="0.14",
        ground_glow="#34f585",
        ground_glow_op="0.30",
        sheen="#7ef7b8",
        sheen_op="0.09",
        rim_pulse="#5ef791",
        shadow="#020408",
        shadow_op="0.72",
        ink="#f0f6fc",
        mute="#8697ad",
        pill_bg="#0e1a26",
        pill_border="#2f5c4e",
        plinth_top="#162130",
        plinth_left="#0e1724",
        plinth_right="#09101a",
        plinth_rim="#364e69",
        plinth_edge="#213042",
        levels=["#192434", "#0f7455", "#15b365", "#2ce073", "#6eff96"],
        top_hi=["#223044", "#1d9c74", "#36db87", "#70f79f", "#ccffdf"],
        rims=["#28384e", "#2ab284", "#4ef09c", "#8cffb7", "#e2ffec"],
        shadow_tint="#04101a",
        l0_left=(0.80, 0.48), l0_right=(0.62, 0.32),
        left_mix=(0.14, 0.54), right_mix=(0.36, 0.72),
        ridge="#dcffe8",
        ridge_op="0.58",
        peak_accent="#64ff98",
        sparks=["#96ffbb", "#3ef090", "#38e0ff"],
    ),
    "light": dict(
        bg_top="#ffffff",
        bg_bot="#eaf4fa",
        border="#cfe0ec",
        dot="#bfd0df",
        glow="#10b981",
        glow_op="0.20",
        glow2="#38bdf8",
        glow2_op="0.13",
        ground_glow="#10b981",
        ground_glow_op="0.20",
        sheen="#ffffff",
        sheen_op="0.44",
        rim_pulse="#10b981",
        shadow="#64748b",
        shadow_op="0.20",
        ink="#141e28",
        mute="#586b7f",
        pill_bg="#ffffff",
        pill_border="#86e5bc",
        plinth_top="#eef5fb",
        plinth_left="#dbe6f2",
        plinth_right="#c4d3e3",
        plinth_rim="#ffffff",
        plinth_edge="#c5d4e4",
        levels=["#e4edf6", "#78ebb0", "#2ad47e", "#0eb566", "#05824c"],
        top_hi=["#f5f9fd", "#aaf7cc", "#5ef0a2", "#2cd682", "#12ad6a"],
        rims=["#ffffff", "#ccfbe2", "#94f7c2", "#5ceda2", "#34d88f"],
        shadow_tint="#074236",
        l0_left=(0.91, 0.78), l0_right=(0.82, 0.66),
        left_mix=(0.11, 0.34), right_mix=(0.26, 0.52),
        ridge="#ffffff",
        ridge_op="0.72",
        peak_accent="#059669",
        sparks=["#10b981", "#22c55e", "#0ea5e9"],
    ),
}


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def rgb(hex_color):
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def shade(hex_color, factor):
    r, g, b = rgb(hex_color)
    return f"#{min(255, int(r * factor)):02x}{min(255, int(g * factor)):02x}{min(255, int(b * factor)):02x}"


def mix(hex_a, hex_b, t):
    a, b = rgb(hex_a), rgb(hex_b)
    return "#{:02x}{:02x}{:02x}".format(*(int(x + (y - x) * t) for x, y in zip(a, b)))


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
    g_px, g_py = pt(nw * 0.72, 3.5)
    if total > 0:
        sx_w = sy_w = gx_w = gy_w = 0.0
        for w_idx, week in enumerate(weeks):
            for d in week["contributionDays"]:
                n = d["contributionCount"]
                if n > 0:
                    r_idx = (date.fromisoformat(d["date"]).weekday() + 1) % 7
                    gx, gy = pt(w_idx + 0.5, r_idx + 0.5, height_of(n) * 0.45)
                    bx0, by0 = pt(w_idx + 0.5, r_idx + 0.5)
                    sx_w += gx * n
                    sy_w += gy * n
                    gx_w += bx0 * n
                    gy_w += by0 * n
        glow_cx = max(15.0, min(85.0, (sx_w / total) / W * 100))
        glow_cy = max(15.0, min(85.0, (sy_w / total) / H * 100))
        g_px, g_py = gx_w / total, gy_w / total

    p00 = pt(-m, -m)
    p10 = pt(nw + m, -m)
    p11 = pt(nw + m, 7 + m)
    p01 = pt(-m, 7 + m)
    plinth_pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in (p00, p10, p11, p01))

    # CSS animations (pure SVG + CSS works in GitHub <img> tags; disabled under reduced-motion)
    rim_len = math.hypot(p11[0] - p01[0], p11[1] - p01[1]) + math.hypot(p10[0] - p11[0], p10[1] - p11[1])
    rim_gap = rim_len + 160.0
    style = (
        "<style>"
        "@keyframes aurora{0%,100%{opacity:.76}50%{opacity:1}}"
        "@keyframes sweep{0%{transform:translateX(-260px)}100%{transform:translateX(1220px)}}"
        f"@keyframes rimflow{{0%{{stroke-dashoffset:160}}100%{{stroke-dashoffset:-{rim_len:.0f}}}}}"
        "@keyframes breathe{0%,100%{transform:scaleY(1)}50%{transform:scaleY(1.06)}}"
        "@keyframes glint{0%,100%{opacity:.08}50%{opacity:.52}}"
        "@keyframes rise{0%{transform:translate(0,0) scale(.45);opacity:0}"
        "18%{opacity:.95}75%{opacity:.75}100%{transform:translate(var(--dx,0px),-56px) scale(.2);opacity:0}}"
        "@keyframes ring{0%{transform:scale(1);opacity:.9}100%{transform:scale(4.2);opacity:0}}"
        "@keyframes dash{to{stroke-dashoffset:-15}}"
        "@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-3.5px)}}"
        "@keyframes live{0%,100%{opacity:1}50%{opacity:.35}}"
        ".aurora{animation:aurora 6s ease-in-out infinite}"
        ".aurora2{animation:aurora 8.2s ease-in-out -3s infinite}"
        ".sheen{animation:sweep 8.5s cubic-bezier(.4,0,.2,1) -2.2s infinite}"
        ".rimpulse{animation:rimflow 6.5s cubic-bezier(.4,0,.2,1) -1.5s infinite}"
        ".bar{animation:breathe 4.2s ease-in-out infinite}"
        ".glint{animation:glint 3.4s ease-in-out infinite}"
        ".spark{animation:rise var(--dur,4.6s) ease-out infinite}"
        ".ring{animation:ring 2.6s ease-out infinite}"
        ".tether{animation:dash 1.8s linear infinite}"
        ".bob{animation:bob 3.6s ease-in-out infinite}"
        ".live{animation:live 2.2s ease-in-out infinite}"
        "@media (prefers-reduced-motion:reduce){"
        ".aurora,.aurora2,.sheen,.rimpulse,.bar,.glint,.spark,.ring,.tether,.bob,.live{animation:none}"
        ".sheen,.rimpulse,.ring{opacity:0}.spark{opacity:.65}}"
        "</style>"
    )

    # Defs: card gradients, dual ambient aurora, plinth bounce glow, light sheen, filters, faceted bar gradients
    glow2_cx = max(14.0, min(86.0, 100.0 - glow_cx * 0.85))
    defs = [
        f'<linearGradient id="bg" x1="0" y1="0" x2="0.2" y2="1">'
        f'<stop offset="0%" stop-color="{c["bg_top"]}"/>'
        f'<stop offset="100%" stop-color="{c["bg_bot"]}"/></linearGradient>',
        f'<radialGradient id="glow" cx="{glow_cx:.1f}%" cy="{glow_cy:.1f}%" r="50%">'
        f'<stop offset="0%" stop-color="{c["glow"]}" stop-opacity="{c["glow_op"]}"/>'
        f'<stop offset="55%" stop-color="{c["glow"]}" stop-opacity="{float(c["glow_op"]) * 0.35:.3f}"/>'
        f'<stop offset="100%" stop-color="{c["glow"]}" stop-opacity="0"/></radialGradient>',
        f'<radialGradient id="glow2" cx="{glow2_cx:.1f}%" cy="32%" r="44%">'
        f'<stop offset="0%" stop-color="{c["glow2"]}" stop-opacity="{c["glow2_op"]}"/>'
        f'<stop offset="100%" stop-color="{c["glow2"]}" stop-opacity="0"/></radialGradient>',
        f'<radialGradient id="gglow" cx="{g_px:.1f}" cy="{g_py:.1f}" r="170" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0%" stop-color="{c["ground_glow"]}" stop-opacity="{c["ground_glow_op"]}"/>'
        f'<stop offset="100%" stop-color="{c["ground_glow"]}" stop-opacity="0"/></radialGradient>',
        f'<linearGradient id="sheen-g" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0%" stop-color="{c["sheen"]}" stop-opacity="0"/>'
        f'<stop offset="28%" stop-color="{c["sheen"]}" stop-opacity="{float(c["sheen_op"]) * 0.32:.3f}"/>'
        f'<stop offset="50%" stop-color="{c["sheen"]}" stop-opacity="{c["sheen_op"]}"/>'
        f'<stop offset="72%" stop-color="{c["sheen"]}" stop-opacity="{float(c["sheen_op"]) * 0.32:.3f}"/>'
        f'<stop offset="100%" stop-color="{c["sheen"]}" stop-opacity="0"/></linearGradient>',
        f'<linearGradient id="rg" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{c["ridge"]}" stop-opacity="{c["ridge_op"]}"/>'
        f'<stop offset="100%" stop-color="{c["ridge"]}" stop-opacity="0"/></linearGradient>',
        f'<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">'
        f'<circle cx="1.5" cy="1.5" r="1" fill="{c["dot"]}" opacity="0.55"/></pattern>',
        f'<clipPath id="card-clip"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="13.5"/></clipPath>',
        f'<clipPath id="plinth-clip"><polygon points="{plinth_pts}"/></clipPath>',
        '<filter id="sh" x="-15%" y="-25%" width="130%" height="160%">'
        '<feGaussianBlur stdDeviation="10"/></filter>',
        '<filter id="pglow" x="-60%" y="-60%" width="220%" height="220%">'
        '<feGaussianBlur stdDeviation="3.5" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>',
    ]
    for i, col in enumerate(c["levels"]):
        if i == 0:
            lt, lb = shade(col, c["l0_left"][0]), shade(col, c["l0_left"][1])
            rt, rb = shade(col, c["l0_right"][0]), shade(col, c["l0_right"][1])
        else:
            lt, lb = mix(col, c["shadow_tint"], c["left_mix"][0]), mix(col, c["shadow_tint"], c["left_mix"][1])
            rt, rb = mix(col, c["shadow_tint"], c["right_mix"][0]), mix(col, c["shadow_tint"], c["right_mix"][1])
        defs += [
            f'<linearGradient id="t{i}" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0%" stop-color="{c["top_hi"][i]}"/>'
            f'<stop offset="100%" stop-color="{col}"/></linearGradient>',
            f'<linearGradient id="l{i}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0%" stop-color="{lt}"/><stop offset="100%" stop-color="{lb}"/></linearGradient>',
            f'<linearGradient id="r{i}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0%" stop-color="{rt}"/><stop offset="100%" stop-color="{rb}"/></linearGradient>',
        ]

    o = [
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="14" fill="url(#bg)" stroke="{c["border"]}"/>',
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="13.5" fill="url(#dots)"/>',
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="13.5" fill="url(#glow2)" class="aurora2"/>',
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="13.5" fill="url(#glow)" class="aurora"/>',
    ]

    # Soft cast shadow under the 3D plinth
    sy = thick + 12.0
    o.append(
        poly([(x, y + sy) for x, y in (p00, p10, p11, p01)], c["shadow"],
             extra=f' opacity="{c["shadow_op"]}" filter="url(#sh)"')
    )

    # Two-face beveled 3D plinth + ambient bounce glow on deck + travelling rim energy pulse
    b10 = (p10[0], p10[1] + thick)
    b11 = (p11[0], p11[1] + thick)
    b01 = (p01[0], p01[1] + thick)
    rim_pts = f"{p01[0]:.1f},{p01[1]:.1f} {p11[0]:.1f},{p11[1]:.1f} {p10[0]:.1f},{p10[1]:.1f}"
    o += [
        poly([p01, p11, b11, b01], c["plinth_left"], c["plinth_edge"], 0.8),
        poly([p10, p11, b11, b10], c["plinth_right"], c["plinth_edge"], 0.8),
        poly([p00, p10, p11, p01], c["plinth_top"], c["plinth_edge"], 0.8),
        f'<rect x="0" y="0" width="{W}" height="{H}" fill="url(#gglow)" clip-path="url(#plinth-clip)"/>' if total > 0 else "",
        f'<polyline points="{rim_pts}" fill="none" stroke="{c["plinth_rim"]}" stroke-width="1" opacity="0.8"/>',
        f'<polyline points="{rim_pts}" fill="none" stroke="{c["rim_pulse"]}" stroke-width="1.6" '
        f'stroke-linecap="round" stroke-dasharray="95 {rim_gap:.0f}" opacity="0.85" filter="url(#pglow)" class="rimpulse"/>',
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
    active_tops = []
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

            faces = [
                poly([t3, t2, c2, c3], f"url(#l{lvl})"),
                poly([t1, t2, c2, c1], f"url(#r{lvl})"),
                poly([t0, t1, t2, t3], f"url(#t{lvl})", c["rims"][lvl], 0.6 if count > 0 else 0.35),
            ]
            if count > 0:
                delay = -((w_idx * 0.15 + r_idx * 0.24) % 4.4)
                faces.append(
                    f'<line x1="{t2[0]:.1f}" y1="{t2[1]:.1f}" x2="{c2[0]:.1f}" y2="{c2[1]:.1f}" '
                    f'stroke="url(#rg)" stroke-width="0.9"/>'
                )
                if lvl >= 2:
                    g_delay = -((w_idx * 0.23 + r_idx * 0.37) % 3.6)
                    faces.append(
                        poly([t0, t1, t2, t3], c["top_hi"][lvl],
                             extra=f' class="glint" style="animation-delay:{g_delay:.2f}s"')
                    )
                cx_bar = (c0[0] + c2[0]) / 2
                cy_base = (c0[1] + c2[1]) / 2
                o.append(
                    f'<g class="bar" style="transform-origin:{cx_bar:.1f}px {cy_base:.1f}px;animation-delay:{delay:.2f}s">'
                    + "".join(faces) + "</g>"
                )
                active_tops.append((count, w_idx, r_idx, cx_bar, cy_base - h))
            else:
                o += faces

    # Subtle diagonal sheen gliding across the card & deck
    o.append(
        f'<g clip-path="url(#card-clip)">'
        f'<g class="sheen"><polygon points="0,0 240,0 160,{H} -80,{H}" fill="url(#sheen-g)"/></g>'
        f'</g>'
    )

    # Deterministic rising energy sparks spread across active weeks & liveliest towers
    if active_tops:
        by_week = {}
        for item in active_tops:
            by_week.setdefault(item[1], []).append(item)
        picked = []
        # Take the peak day of each active week first so smaller clusters also glow, then fill with top overall
        for wi in sorted(by_week):
            picked.append(max(by_week[wi], key=lambda x: (x[0], x[2])))
        seen = {(x[1], x[2]) for x in picked}
        for item in sorted(active_tops, key=lambda x: (x[0], x[1], x[2]), reverse=True):
            if len(picked) >= 24:
                break
            if (item[1], item[2]) not in seen:
                picked.append(item)
                seen.add((item[1], item[2]))
        for idx, (cnt, wi, ri, sx0, sy0) in enumerate(picked[:24]):
            seed = wi * 31 + ri * 17 + cnt * 7 + idx * 13
            ox_s = ((seed % 11) - 5) * 1.0
            dx = ((seed * 3 % 13) - 6) * 1.5
            dur = 3.6 + (seed % 7) * 0.42
            delay = -((seed % 29) / 29.0 * dur)
            rad = 1.65 + (seed % 3) * 0.45
            col = c["sparks"][idx % len(c["sparks"])]
            glow_attr = ' filter="url(#pglow)"' if idx % 2 == 0 else ""
            o.append(
                f'<g transform="translate({sx0 + ox_s:.1f},{sy0 - 4:.1f})">'
                f'<circle cx="0" cy="0" r="{rad:.2f}" fill="{col}"{glow_attr} '
                f'class="spark" style="--dx:{dx:.1f}px;--dur:{dur:.2f}s;animation-delay:{delay:.2f}s"/></g>'
            )

    # Peak day callout pin with pulsing beacon rings & floating badge
    if peak:
        pw, pr, pd, ph = peak
        px0, py0 = pt(pw + pad, pr + pad)
        cx = px0 + (gwx + grx) / 2
        cy = py0 + (gwy + gry) / 2 - ph
        label = f'{pd["contributionCount"]} · {date.fromisoformat(pd["date"]).strftime("%b %d")}'
        pill_w = len(label) * 7.0 + 32
        bx = max(24.0 + pill_w / 2, min(W - 24.0 - pill_w / 2, cx))
        by = cy - 36.0
        o += [
            f'<line x1="{cx:.1f}" y1="{cy - 3:.1f}" x2="{cx:.1f}" y2="{by + 11:.1f}" '
            f'stroke="{c["peak_accent"]}" stroke-width="1.2" stroke-dasharray="2.5 2.5" opacity="0.9" class="tether"/>',
            f'<g transform="translate({cx:.1f},{cy:.1f})">'
            f'<circle cx="0" cy="0" r="3.8" fill="none" stroke="{c["peak_accent"]}" stroke-width="1.4" class="ring"/>'
            f'<circle cx="0" cy="0" r="3.8" fill="none" stroke="{c["peak_accent"]}" stroke-width="1.4" class="ring" style="animation-delay:-1.3s"/>'
            f'<circle cx="0" cy="0" r="3.1" fill="{c["peak_accent"]}" filter="url(#pglow)"/></g>',
            '<g class="bob">',
            f'<rect x="{bx - pill_w / 2:.1f}" y="{by - 11.5:.1f}" width="{pill_w:.1f}" height="23" rx="11.5" '
            f'fill="{c["pill_bg"]}" stroke="{c["pill_border"]}" stroke-width="1.1"/>',
            f'<circle cx="{bx - pill_w / 2 + 12:.1f}" cy="{by:.1f}" r="3" fill="{c["peak_accent"]}" filter="url(#pglow)" class="live"/>',
            f'<text x="{bx + 5:.1f}" y="{by + 3.5:.1f}" font-family="{MONO}" font-size="11" font-weight="600" '
            f'fill="{c["ink"]}" text-anchor="middle">{esc(label)}</text>',
            '</g>',
        ]

    # Subtle bottom telemetry & level legend (no top title)
    fy = H - 18
    start = date.fromisoformat(all_days[0]["date"]).strftime("%b %Y") if all_days else ""
    end = date.fromisoformat(all_days[-1]["date"]).strftime("%b %Y") if all_days else ""
    span = f"{start} – {end}" if start and end else ""
    o += [
        f'<circle cx="27" cy="{fy - 3.5}" r="3" fill="{c["peak_accent"]}" class="live"/>',
        f'<text x="36" y="{fy}" font-family="{MONO}" font-size="11" fill="{c["mute"]}">'
        f'<tspan fill="{c["ink"]}" font-weight="600">{total:,}</tspan> contributions · {esc(span)}</text>',
    ]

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
        f"{style}\n"
        f"<defs>\n" + "\n".join(defs) + "\n</defs>\n"
        + "\n".join(x for x in o if x)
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
