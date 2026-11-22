#!/usr/bin/env python3
"""Builds assets/profile-dark.svg and assets/profile-light.svg: a Tactical Cyber-HUD Player Select card.

The README picks one per visitor with <picture> + prefers-color-scheme, which follows their GitHub theme.
Needs: gh CLI + GH_TOKEN, and PROFILE_USER (defaults to inferism). Set PROFILE_FAKE=<json file> to test offline.
"""
import base64
import json
import math
import os
import subprocess
import textwrap
from datetime import datetime, timezone

USER = os.environ.get("PROFILE_USER", "inferism")  # not USERNAME: that's the OS account on Windows
W = 1000

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    pinnedItems(first: 6, types: REPOSITORY) {
      nodes { ... on Repository { name description isPrivate stargazerCount pushedAt primaryLanguage { name } } }
    }
  }
}"""

SANS = "'Segoe UI Variable Display','Segoe UI',-apple-system,BlinkMacSystemFont,'Helvetica Neue',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,'SF Mono',Menlo,Consolas,monospace"

BIO = "2nd-year BSIT student building apps and tools that'll make my life easier"
LANG_NAMES = {"Visual Basic .NET": "VB.NET"}

STACK = [
    ("Languages", [("Ts", "TypeScript"), ("Js", "JavaScript"), ("Py", "Python"), ("Rs", "Rust"), ("Jv", "Java"), ("Lu", "Luau")]),
    ("Frontend", [("Re", "React"), ("Nx", "Next.js"), ("Vi", "Vite"), ("Tw", "Tailwind"), ("Th", "Three.js"), ("Zu", "Zustand")]),
    ("Systems", [("Ta", "Tauri"), ("Nd", "Node.js"), ("Xt", "xterm.js"), ("Ws", "WebSockets"), ("Cx", "Chrome MV3")]),
    ("Data & cloud", [("Sb", "Supabase"), ("Fb", "Firebase"), ("Pg", "PostgreSQL"), ("Vc", "Vercel"), ("Ga", "GH Actions")]),
    ("Quality", [("Pw", "Playwright"), ("Vt", "Vitest"), ("Zo", "Zod"), ("Es", "ESLint")]),
]

CAT = {
    "dark": ["#ff7a6b", "#4cc9f0", "#b794ff", "#ffcc4d", "#6fdc8c"],
    "light": ["#d13d2c", "#0a84b8", "#7340d6", "#b07800", "#1f9a4a"],
}

THEMES = {
    "dark": dict(
        bg="#060a10", panel="#0b121c", card="#101a28", grid="#101c2b", line="#1d3048",
        ink="#eaf4ff", sub="#9ab4d0", mute="#5e7a99", dim="#162436", acc="#d7ff3a",
        cyan="#38e8ff", coral="#ff5470", amber="#ffbe3b",
    ),
    "light": dict(
        bg="#edf2f7", panel="#ffffff", card="#f5f8fc", grid="#dde6f0", line="#c2d2e3",
        ink="#0c1829", sub="#3a526e", mute="#647c99", dim="#e1eaf3", acc="#5a8f00",
        cyan="#007aa8", coral="#d62849", amber="#b87600",
    ),
}


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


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


def sorted_days(cal):
    return sorted(
        (d for w in cal["weeks"] for d in w["contributionDays"]),
        key=lambda d: d["date"],
    )


def streaks(days):
    counts = [d["contributionCount"] for d in days]
    longest = run = 0
    for c in counts:
        run = run + 1 if c > 0 else 0
        longest = max(longest, run)
    if counts and counts[-1] == 0:  # today may not have activity yet
        counts = counts[:-1]
    current = 0
    for c in reversed(counts):
        if c == 0:
            break
        current += 1
    return current, longest


def wrap(s, n):
    return textwrap.wrap(s or "", n)


def lang_of(r):
    n = (r.get("primaryLanguage") or {}).get("name", "")
    return LANG_NAMES.get(n, n)


def pushed(r):
    return datetime.fromisoformat(r["pushedAt"].replace("Z", "+00:00"))


def repo_rows(pinned):
    return [r for r in (pinned or {}).get("nodes", []) if r and r.get("name") and not r.get("isPrivate")][:6]


# ── drawing helpers ──
def t(x, y, s, size=14, fill="#000", weight=400, anchor="start", font=SANS, ls=None):
    e = f' letter-spacing="{ls}"' if ls is not None else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" fill="{fill}" '
            f'font-weight="{weight}" text-anchor="{anchor}"{e}>{esc(s)}</text>')


def R(x, y, w, h, fill, rx=0, extra=""):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}" {extra}/>'


def hline(x1, x2, y, stroke, extra=""):
    return f'<line x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" stroke="{stroke}" {extra}/>'


def chamfer(x, y, w, h, cut=12, fill="none", stroke="none", sw=1.5, extra=""):
    pts = (
        f"{x + cut:.1f},{y:.1f} {x + w - cut:.1f},{y:.1f} {x + w:.1f},{y + cut:.1f} "
        f"{x + w:.1f},{y + h - cut:.1f} {x + w - cut:.1f},{y + h:.1f} {x + cut:.1f},{y + h:.1f} "
        f"{x:.1f},{y + h - cut:.1f} {x:.1f},{y + cut:.1f}"
    )
    return f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>'


def bevel_bar(x, y, w, h, frac, on, off, n=22):
    sw = (w - (n - 1) * 3) / n
    lit = round(max(0, min(1, frac)) * n)
    o = []
    for i in range(n):
        sx = x + i * (sw + 3)
        if i < lit:
            o += [R(sx, y, sw, h, on, 1.5), R(sx + 1, y + 1, max(1, sw - 2), h * 0.35, "#ffffff", 1, 'opacity=".28"')]
        else:
            o.append(R(sx, y, sw, h, off, 1.5))
    return o


# ── Tactical Cyber-HUD Player Select ──
def render(theme, data, now, pfp):
    c = THEMES[theme]
    cat = CAT[theme]
    user = data["data"]["user"]
    cc = user["contributionsCollection"]
    cal = cc["contributionCalendar"]
    days = sorted_days(cal)
    current, longest = streaks(days)
    total, commits = cal["totalContributions"], cc["totalCommitContributions"]
    repos = repo_rows(user.get("pinnedItems"))

    lv = int(math.sqrt(total / 10))
    lo, hi = (lv ** 2) * 10, ((lv + 1) ** 2) * 10
    win = days[-112:]
    active = sum(1 for d in win if d["contributionCount"])
    weeks = [sum(d["contributionCount"] for d in win[i:i + 7]) for i in range(0, len(win), 7)]

    X = 34
    grid_def = (
        f'<pattern id="hudgrid" width="28" height="28" patternUnits="userSpaceOnUse">'
        f'<path d="M28 0H0V28" fill="none" stroke="{c["grid"]}" stroke-width="1"/></pattern>'
    )
    o = [R(0, 0, W, 0, "none"), R(0, 0, W, 0, "none")]

    # Top Tactical Telemetry Strip
    o += [
        t(X, 46, "// AGENT_SELECT.EXE", 13, c["cyan"], 800, font=MONO, ls=2.2),
        t(W / 2, 46, f"HI-SCORE  {total:06d}", 13, c["ink"], 800, "middle", MONO, 2),
        f'<circle class="pulse" cx="{W - X - 122}" cy="41" r="4.5" fill="{c["acc"]}"/>',
        t(W - X, 46, "ONLINE · LOCKED IN", 12, c["acc"], 800, "end", MONO, 1.5),
        hline(X, W - X, 60, c["line"]),
        t(X, 108, "PLAYER SELECT", 38, c["ink"], 900, font=MONO, ls=3),
        t(X + 350, 106, f"UNIT // {USER.upper()}", 15, c["cyan"], 700, font=MONO, ls=1.6),
        chamfer(W - X - 134, 76, 134, 38, 8, c["card"], c["acc"], 1.8),
        t(W - X - 67, 101, f"TIER LV.{lv:02d}", 14, c["acc"], 800, "middle", MONO, 1.6),
    ]

    # Left: Agent Dossier
    py = 132
    o += [
        chamfer(X, py, 368, 446, 14, c["panel"], c["line"], 1.5),
        t(X + 18, py + 26, "01 // AGENT DOSSIER", 11, c["cyan"], 700, font=MONO, ls=1.8),
        t(X + 350, py + 26, "P1", 12, c["acc"], 800, "end", MONO),
        hline(X + 18, X + 350, py + 38, c["line"]),
        f'<clipPath id="cAv"><rect x="{X + 22}" y="{py + 54}" width="116" height="116" rx="4"/></clipPath>',
        f'<g clip-path="url(#cAv)"><use href="#pfp" transform="translate({X + 22} {py + 54}) scale(116)"/></g>',
        f'<path d="M{X+18},{py+68} V{py+50} H{X+36} M{X+124},{py+50} H{X+142} V{py+68} '
        f'M{X+18},{py+156} V{py+174} H{X+36} M{X+124},{py+174} H{X+142} V{py+156}" '
        f'fill="none" stroke="{c["cyan"]}" stroke-width="2.2"/>',
        t(X + 158, py + 76, USER.upper(), 23, c["ink"], 900, font=MONO, ls=1),
        t(X + 158, py + 100, "ROLE : BSIT · 2ND YR", 12, c["sub"], 700, font=MONO, ls=0.8),
        t(X + 158, py + 120, "SPEC : APPS & TOOLS", 12, c["sub"], 700, font=MONO, ls=0.8),
        t(X + 158, py + 140, f"STREAK : {current}D ACTIVE", 12, c["acc"], 800, font=MONO, ls=0.8),
        t(X + 158, py + 160, f"PEAK : {longest}D RECORD", 12, c["cyan"], 700, font=MONO, ls=0.8),
    ]

    stats = [
        ("XP PROGRESS", f"{total - lo}/{hi - lo}", (total - lo) / (hi - lo), c["acc"]),
        ("STREAK RATIO", f"{current}/{longest}d", current / max(longest, 1), c["amber"]),
        ("COMMIT SHARE", f"{commits}", commits / max(total, 1), c["coral"]),
        ("16W UPTIME", f"{round(active / len(win) * 100)}%", active / len(win), c["cyan"]),
    ]
    for i, (k, v, f, col) in enumerate(stats):
        sy = py + 204 + i * 40
        o += [
            t(X + 18, sy, k, 11, c["mute"], 700, font=MONO, ls=1.4),
            t(X + 350, sy, v, 11.5, col, 800, "end", MONO),
            *bevel_bar(X + 18, sy + 7, 332, 11, f, col, c["dim"], 22),
        ]

    # 16-week Output Signal bars
    cy = py + 428
    wm = max(weeks) or 1
    o += [
        t(X + 18, cy - 48, "16W OUTPUT TELEMETRY", 11, c["cyan"], 700, font=MONO, ls=1.5),
        t(X + 350, cy - 48, f"SUM {sum(weeks)}", 11, c["mute"], 700, "end", MONO),
    ]
    bw = (332 - 15 * 4) / 16
    for i, v in enumerate(weeks):
        bh = 5 + 34 * (v / wm) if v else 3
        col = c["acc"] if v >= wm * 0.6 else (c["cyan"] if v else c["dim"])
        o.append(R(X + 18 + i * (bw + 4), cy - bh, bw, bh, col, 1.5))

    # Right: Mission Select + Comms Bio
    RX, RW = 422, W - 422 - X
    o += [
        chamfer(RX, py, RW, 446, 14, c["panel"], c["line"], 1.5),
        t(RX + 20, py + 26, "02 // SELECT STAGE — PINNED DEPLOYMENTS", 11, c["cyan"], 700, font=MONO, ls=1.6),
        t(RX + RW - 20, py + 26, f"{len(repos)} READY", 11, c["acc"], 800, "end", MONO),
        hline(RX + 20, RX + RW - 20, py + 38, c["line"]),
    ]
    sw, sh = (RW - 40 - 12) / 2, 88
    newest = min(range(len(repos)), key=lambda i: (now - pushed(repos[i])).days) if repos else -1
    for i, r in enumerate(repos):
        col, row = i % 2, i // 2
        x, y = RX + 20 + col * (sw + 12), py + 52 + row * (sh + 11)
        d = (now - pushed(r)).days
        sel = i == newest
        tag, tcol = (("LIVE OP", c["acc"]) if d < 7 else ("CLEARED", c["cyan"]) if d < 30 else ("STANDBY", c["mute"]))
        o += [
            chamfer(x, y, sw, sh, 8, c["card"], c["acc"] if sel else c["line"], 2 if sel else 1.2),
            t(x + 14, y + 23, f"OP-{row + 1}{col + 1}", 10.5, c["mute"], 700, font=MONO, ls=1.2),
            t(x + sw - 14, y + 23, tag, 10.5, tcol, 800, "end", MONO, 1),
            t(x + 14, y + 49, r["name"], 17, c["ink"], 800, font=MONO),
            t(x + 14, y + 71, (lang_of(r) or "code").upper() + f" · {d}D AGO", 11.5, c["sub"], 600, font=MONO),
        ]
        if sel:
            o.append(f'<circle class="pulse" cx="{x + sw - 14 - len(tag) * 6.8 - 8:.1f}" cy="{y + 19}" r="3.5" fill="{c["acc"]}"/>')

    dy = py + 52 + 3 * (sh + 11) + 6
    dh = py + 430 - dy
    o += [
        chamfer(RX + 20, dy, RW - 40, dh, 8, c["card"], c["cyan"], 1.5),
        t(RX + 34, dy + 20, "COMMS // BIO", 10, c["cyan"], 800, font=MONO, ls=1.6),
    ]
    for i, ln in enumerate(wrap(BIO + ".", 48)):
        o.append(t(RX + 34, dy + 42 + i * 19, ln, 13, c["ink"], 600, font=MONO))
    o.append(f'<g class="blink">{t(RX + RW - 34, dy + dh - 12, "▋", 13, c["acc"], 800, "end", MONO)}</g>')

    # Bottom: Tactical Loadout (Tech Stack Inventory)
    iy = py + 446 + 20
    items = [(ci, sym, name) for ci, (_, grp) in enumerate(STACK) for sym, name in grp]
    ncol = 9
    rows_n = math.ceil((len(items) + 1) / ncol)
    ch2 = 68
    ih = 56 + rows_n * (ch2 + 9) + 16
    o += [
        chamfer(X, iy, W - X * 2, ih, 14, c["panel"], c["line"], 1.5),
        t(X + 20, iy + 28, "03 // TACTICAL LOADOUT — TECH STACK INVENTORY", 11.5, c["cyan"], 800, font=MONO, ls=1.8),
    ]
    lx = W - X - 20
    for ci in reversed(range(len(STACK))):
        name = STACK[ci][0].upper()
        wdt = len(name) * 10.5 * 0.62
        o += [t(lx, iy + 28, name, 10.5, cat[ci], 800, "end", MONO, 0.5),
              R(lx - wdt - 12, iy + 20, 8, 8, cat[ci], 1)]
        lx -= wdt + 24
    o.append(hline(X + 20, W - X - 20, iy + 40, c["line"]))

    gw = W - X * 2 - 40
    cw2 = (gw - (ncol - 1) * 9) / ncol
    for i, (ci, sym, name) in enumerate(items):
        col, row = i % ncol, i // ncol
        x, y = X + 20 + col * (cw2 + 9), iy + 52 + row * (ch2 + 9)
        o += [
            chamfer(x, y, cw2, ch2, 6, c["card"], c["line"], 1.2),
            R(x, y + 10, 3.5, ch2 - 20, cat[ci], 1),
            t(x + cw2 / 2, y + 35, sym.upper(), 21, cat[ci], 900, "middle", MONO, 1),
            t(x + cw2 / 2, y + 55, name, 11.5, c["ink"], 600, "middle", MONO),
        ]
    i = len(items)
    x, y = X + 20 + (i % ncol) * (cw2 + 9), iy + 52 + (i // ncol) * (ch2 + 9)
    o += [
        chamfer(x, y, cw2, ch2, 6, "none", c["mute"], 1.2, 'stroke-dasharray="5 4"'),
        t(x + cw2 / 2, y + 40, "+ ???", 13.5, c["mute"], 700, "middle", MONO),
    ]

    fy = iy + ih + 26
    o.append(t(W / 2, fy, f"PRESS START  ·  © {now.year} {USER.upper()}  ·  HUD SPEC 02", 11.5, c["mute"], 700, "middle", MONO, 2.2))
    H = int(fy + 22)
    o[0] = R(0, 0, W, H, c["bg"], 24, f'stroke="{c["line"]}" stroke-width="1.5"')
    o[1] = R(0, 0, W, H, "url(#hudgrid)", 24)

    css = (
        ".blink{animation:b 1.1s steps(1) infinite}@keyframes b{50%{opacity:.1}}"
        ".pulse{animation:p 2.2s ease-in-out infinite}@keyframes p{50%{opacity:.25}}"
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    )
    defs = (
        f'<image id="pfp" width="1" height="1" preserveAspectRatio="xMidYMid slice" '
        f'href="data:image/jpeg;base64,{pfp}"/>' + grid_def
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        f'aria-label="{esc(USER)}: {esc(BIO)}. Tactical Cyber-HUD Player Select card with contribution telemetry, '
        f'pinned projects, and tech stack inventory.">\n'
        f"<defs>{defs}</defs>\n<style>{css}</style>\n"
        + "\n".join(o)
        + "\n</svg>\n"
    )


def main():
    data = fetch()
    now = datetime.now(timezone.utc)
    with open("assets/pfp.jpg", "rb") as f:
        pfp = base64.b64encode(f.read()).decode()
    os.makedirs("assets", exist_ok=True)
    for theme in THEMES:
        with open(f"assets/profile-{theme}.svg", "w", encoding="utf8", newline="\n") as f:
            f.write(render(theme, data, now, pfp))


if __name__ == "__main__":
    main()
