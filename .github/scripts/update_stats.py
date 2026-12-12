#!/usr/bin/env python3
"""Fetch live GitHub stats for mayankreseracher and render a themed SVG card."""

from __future__ import annotations

import json
import os
import urllib.request
from datetime import datetime, timezone, timedelta

USERNAME = os.environ.get("GITHUB_USERNAME", "mayankreseracher")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "github-stats.svg")

LANG_COLORS = {
    "Python": "#3572A5",
    "C++": "#f34b7d",
    "C": "#555555",
    "TypeScript": "#3178c6",
    "JavaScript": "#f1e05a",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "Go": "#00ADD8",
    "Rust": "#dea584",
    "Shell": "#89e051",
    "Dockerfile": "#384d54",
    "Cuda": "#3A4E3A",
    "CMake": "#DA3434",
    "PowerShell": "#012456",
}


def gh_get(url: str) -> dict | list:
    headers = {
        "User-Agent": "mayankreseracher-stats-updater",
        "Accept": "application/vnd.github+json",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    user = gh_get(f"https://api.github.com/users/{USERNAME}")
    repos = gh_get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&sort=updated")
    events = gh_get(f"https://api.github.com/users/{USERNAME}/events/public?per_page=100")

    total_stars = sum(r.get("stargazers_count", 0) for r in repos)
    total_forks = sum(r.get("forks_count", 0) for r in repos)
    public_repos = user.get("public_repos", len(repos))
    followers = user.get("followers", 0)

    # Count recent push commits & active repos from public events
    recent_commits = 0
    for ev in events:
        if ev.get("type") == "PushEvent":
            commits = ev.get("payload", {}).get("commits")
            recent_commits += len(commits) if isinstance(commits, list) else ev.get("payload", {}).get("size", 1)

    # Aggregate language bytes across non-forked repos (plus fallback to primary language)
    lang_bytes: dict[str, int] = {}
    for r in repos:
        if r.get("fork"):
            continue
        try:
            langs = gh_get(r["languages_url"])
            for k, v in langs.items():
                lang_bytes[k] = lang_bytes.get(k, 0) + int(v)
        except Exception:
            lang = r.get("language")
            if lang:
                lang_bytes[lang] = lang_bytes.get(lang, 0) + 1000

    total_bytes = sum(lang_bytes.values()) or 1
    top_langs = sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True)[:5]

    ist = timezone(timedelta(hours=5, minutes=30))
    now_str = datetime.now(ist).strftime("%Y-%m-%d %H:%M IST")

    # Build stacked language bar & legend
    bar_x = 28
    bar_w = 704
    bar_segments = []
    cur_x = bar_x
    for idx, (lang, b) in enumerate(top_langs):
        pct = b / total_bytes
        seg_w = max(4.0, pct * bar_w)
        if idx == len(top_langs) - 1:
            seg_w = max(4.0, (bar_x + bar_w) - cur_x)
        color = LANG_COLORS.get(lang, "#ff6b35")
        bar_segments.append(
            f'<rect x="{cur_x:.1f}" y="152" width="{seg_w:.1f}" height="10" fill="{color}" />'
        )
        cur_x += seg_w

    legend_items = []
    for idx, (lang, b) in enumerate(top_langs):
        lx = 28 + idx * 142
        pct = (b / total_bytes) * 100
        color = LANG_COLORS.get(lang, "#ff6b35")
        legend_items.append(
            f'<circle cx="{lx + 5}" cy="182" r="4.5" fill="{color}" />'
            f'<text x="{lx + 15}" y="186" fill="#c9d1d9" font-size="11.5" font-family="Segoe UI, Ubuntu, sans-serif">'
            f'{lang} {pct:.1f}%</text>'
        )

    svg = f'''<svg width="760" height="214" viewBox="0 0 760 214" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="760" y2="214" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0d1117" />
      <stop offset="100%" stop-color="#161b22" />
    </linearGradient>
    <clipPath id="barClip">
      <rect x="28" y="152" width="704" height="10" rx="5" />
    </clipPath>
  </defs>

  <rect x="1" y="1" width="758" height="212" rx="12" fill="url(#bg)" stroke="#30363d" stroke-width="1.5" />

  <!-- Header -->
  <circle cx="34" cy="31" r="5" fill="#3fb950" />
  <text x="48" y="36" fill="#ff6b35" font-size="16" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">
    LIVE GITHUB TELEMETRY // @{USERNAME}
  </text>
  <text x="732" y="35" text-anchor="end" fill="#8b949e" font-size="11" font-family="Consolas, monospace">
    Updated: {now_str}
  </text>

  <!-- Stat Cards -->
  <rect x="28" y="54" width="132" height="72" rx="8" fill="#0d1117" stroke="#21262d" />
  <text x="42" y="77" fill="#8b949e" font-size="11.5" font-family="Segoe UI, Ubuntu, sans-serif">Public Repos</text>
  <text x="42" y="109" fill="#e6edf3" font-size="24" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">{public_repos}</text>

  <rect x="171" y="54" width="132" height="72" rx="8" fill="#0d1117" stroke="#21262d" />
  <text x="185" y="77" fill="#8b949e" font-size="11.5" font-family="Segoe UI, Ubuntu, sans-serif">Total Stars</text>
  <text x="185" y="109" fill="#ff6b35" font-size="24" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">{total_stars}</text>

  <rect x="314" y="54" width="132" height="72" rx="8" fill="#0d1117" stroke="#21262d" />
  <text x="328" y="77" fill="#8b949e" font-size="11.5" font-family="Segoe UI, Ubuntu, sans-serif">Total Forks</text>
  <text x="328" y="109" fill="#58a6ff" font-size="24" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">{total_forks}</text>

  <rect x="457" y="54" width="132" height="72" rx="8" fill="#0d1117" stroke="#21262d" />
  <text x="471" y="77" fill="#8b949e" font-size="11.5" font-family="Segoe UI, Ubuntu, sans-serif">Followers</text>
  <text x="471" y="109" fill="#e6edf3" font-size="24" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">{followers}</text>

  <rect x="600" y="54" width="132" height="72" rx="8" fill="#0d1117" stroke="#21262d" />
  <text x="614" y="77" fill="#8b949e" font-size="11.5" font-family="Segoe UI, Ubuntu, sans-serif">Recent Commits</text>
  <text x="614" y="109" fill="#3fb950" font-size="24" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">{recent_commits}</text>

  <!-- Language Bar -->
  <text x="28" y="144" fill="#8b949e" font-size="11.5" font-family="Segoe UI, Ubuntu, sans-serif">Top Languages (Owned Repos)</text>
  <g clip-path="url(#barClip)">
    {''.join(bar_segments)}
  </g>
  {''.join(legend_items)}
</svg>
'''
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generated {OUT_PATH} for @{USERNAME} ({public_repos} repos, {total_stars} stars, {recent_commits} recent commits)")


if __name__ == "__main__":
    main()
