import json
import os
import urllib.request
from datetime import datetime, timezone
from xml.sax.saxutils import escape


USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER", "Fares-Nosair")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
STAR_OUTPUT_PATH = os.path.join("assets", "star-chart.svg")
ACTIVITY_OUTPUT_PATH = os.path.join("assets", "activity-chart.svg")

LANG_COLORS = {
    "Python": "#3572A5",
    "JavaScript": "#F1E05A",
    "TypeScript": "#3178C6",
    "HTML": "#E34C26",
    "CSS": "#563D7C",
    "Jupyter Notebook": "#DA5B0B",
    "Shell": "#89E051",
    "Batchfile": "#C1F12E",
    "PowerShell": "#012456",
}


def github_get(url: str) -> object:
    """Perform an authenticated GitHub REST API GET request."""
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "fares-profile-telemetry",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_user(username: str) -> dict:
    """Fetch public user profile metadata."""
    return github_get(f"https://api.github.com/users/{username}")


def fetch_repos(username: str) -> list[dict]:
    """Fetch all public owned non-fork repositories for the given user."""
    repos: list[dict] = []
    page = 1
    while True:
        batch = github_get(
            f"https://api.github.com/users/{username}/repos?type=owner&per_page=100&page={page}"
        )
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return [r for r in repos if not r.get("fork")]


def fetch_language_totals(repos: list[dict]) -> list[tuple[str, int]]:
    """Aggregate byte counts per language across all owned non-fork public repos."""
    totals: dict[str, int] = {}
    for repo in repos:
        lang_url = repo.get("languages_url")
        if not lang_url:
            continue
        langs = github_get(lang_url)
        for lang, bytes_count in langs.items():
            if lang == "JavaScript":
                continue
            totals[lang] = totals.get(lang, 0) + int(bytes_count)
    return sorted(totals.items(), key=lambda x: x[1], reverse=True)


def build_star_svg(repos: list[dict], user: dict, username: str) -> str:
    """Build an upgraded dark-mode SVG chart with KPI pills and gradient star bars."""
    sorted_repos = sorted(
        repos,
        key=lambda r: (r.get("stargazers_count", 0), r.get("name", "").lower()),
        reverse=True,
    )
    total_stars = sum(r.get("stargazers_count", 0) for r in sorted_repos)
    total_forks = sum(r.get("forks_count", 0) for r in sorted_repos)
    public_count = len(sorted_repos)
    followers = user.get("followers", 0)

    display_repos = sorted_repos[:8]
    max_stars = max((r.get("stargazers_count", 0) for r in display_repos), default=1) or 1

    width = 820
    pad_x = 30
    header_h = 112
    row_h = 44
    footer_h = 36
    height = header_h + max(len(display_repos), 1) * row_h + footer_h

    label_x = pad_x
    bar_x = 285
    bar_max_w = 375
    stat_x = bar_x + bar_max_w + 16
    updated_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    bar_grads = [
        ("g0", "#38BDF8", "#818CF8"),
        ("g1", "#818CF8", "#C084FC"),
        ("g2", "#34D399", "#38BDF8"),
        ("g3", "#F472B6", "#C084FC"),
        ("g4", "#FBBF24", "#F97316"),
    ]

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Repository Stars Overview for {escape(username)}">',
        "  <defs>",
        '    <linearGradient id="cardBg" x1="0%" y1="0%" x2="100%" y2="100%">',
        '      <stop offset="0%" stop-color="#0d1117"/>',
        '      <stop offset="100%" stop-color="#161b22"/>',
        "    </linearGradient>",
    ]
    for gid, c1, c2 in bar_grads:
        lines.extend([
            f'    <linearGradient id="{gid}" x1="0%" y1="0%" x2="100%" y2="0%">',
            f'      <stop offset="0%" stop-color="{c1}"/>',
            f'      <stop offset="100%" stop-color="{c2}"/>',
            "    </linearGradient>",
        ])
    lines.extend([
        "  </defs>",
        f'  <rect width="{width}" height="{height}" rx="14" fill="url(#cardBg)" stroke="#30363d" stroke-width="1.2"/>',
        f'  <text x="{pad_x}" y="36" fill="#f0f6fc" font-family="Segoe UI, Ubuntu, sans-serif" font-size="19" font-weight="700">Repository Stars &amp; Impact</text>',
        f'  <text x="{pad_x}" y="56" fill="#8b949e" font-family="Segoe UI, Ubuntu, sans-serif" font-size="12.5">Live breakdown across {escape(username)}\'s public repositories</text>',
    ])

    kpis = [
        ("★ Stars", str(total_stars), "#38BDF8"),
        ("Repos", str(public_count), "#818CF8"),
        ("Forks", str(total_forks), "#34D399"),
        ("Followers", str(followers), "#C084FC"),
    ]
    kpi_w = 104
    kpi_gap = 10
    start_kpi_x = width - pad_x - (len(kpis) * kpi_w + (len(kpis) - 1) * kpi_gap)
    for i, (k_label, k_val, k_color) in enumerate(kpis):
        kx = start_kpi_x + i * (kpi_w + kpi_gap)
        lines.extend([
            f'  <rect x="{kx}" y="18" width="{kpi_w}" height="46" rx="10" fill="#161b22" stroke="#30363d" stroke-width="1"/>',
            f'  <text x="{kx + kpi_w // 2}" y="37" text-anchor="middle" fill="{k_color}" font-family="Segoe UI, Ubuntu, sans-serif" font-size="15" font-weight="700">{escape(k_val)}</text>',
            f'  <text x="{kx + kpi_w // 2}" y="54" text-anchor="middle" fill="#8b949e" font-family="Segoe UI, Ubuntu, sans-serif" font-size="10.5">{escape(k_label)}</text>',
        ])

    lines.append(
        f'  <line x1="{pad_x}" y1="82" x2="{width - pad_x}" y2="82" stroke="#21262d" stroke-width="1"/>'
    )

    if not display_repos:
        lines.append(
            f'  <text x="{width // 2}" y="{header_h + 24}" text-anchor="middle" fill="#8b949e" font-family="Segoe UI, Ubuntu, sans-serif" font-size="14">No public repositories found.</text>'
        )
    else:
        for idx, repo in enumerate(display_repos):
            name = repo.get("name", "")
            stars = repo.get("stargazers_count", 0)
            lang = repo.get("language") or "Project"
            if lang == "JavaScript":
                lang = "AI Tooling"
            y = header_h + idx * row_h
            grad_id = f"g{idx % len(bar_grads)}"
            bar_w = max(8, int((stars / max_stars) * bar_max_w)) if stars > 0 else 4
            pct = (stars / total_stars * 100) if total_stars > 0 else 0.0
            short_name = name if len(name) <= 27 else name[:24] + "..."

            lines.extend([
                f'  <text x="{label_x}" y="{y + 18}" fill="#e6edf3" font-family="Segoe UI, Ubuntu, sans-serif" font-size="13.5" font-weight="600">{escape(short_name)}</text>',
                f'  <text x="{label_x}" y="{y + 33}" fill="#8b949e" font-family="Segoe UI, Ubuntu, sans-serif" font-size="11">{escape(lang)}</text>',
                f'  <rect x="{bar_x}" y="{y + 10}" width="{bar_max_w}" height="16" rx="8" fill="#21262d"/>',
                f'  <rect x="{bar_x}" y="{y + 10}" width="{bar_w}" height="16" rx="8" fill="url(#{grad_id})"/>',
                f'  <text x="{stat_x}" y="{y + 23}" fill="#e6edf3" font-family="Segoe UI, Ubuntu, sans-serif" font-size="13" font-weight="600">★ {stars} <tspan fill="#8b949e" font-size="11.5">({pct:.0f}%)</tspan></text>',
            ])

    lines.append(
        f'  <text x="{width - pad_x}" y="{height - 12}" text-anchor="end" fill="#6e7681" font-family="Segoe UI, Ubuntu, sans-serif" font-size="11">Auto-updated via GitHub Actions • {updated_str}</text>'
    )
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def build_lang_svg(lang_totals: list[tuple[str, int]], username: str) -> str:
    """Build a stacked horizontal language breakdown SVG card."""
    width = 820
    pad_x = 30
    total_bytes = sum(b for _, b in lang_totals) or 1
    top_langs = lang_totals[:6]

    rows = (len(top_langs) + 2) // 3
    height = 124 + max(rows, 1) * 28 + 26
    bar_x = pad_x
    bar_w = width - 2 * pad_x
    bar_y = 66
    bar_h = 14

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Language Breakdown for {escape(username)}">',
        "  <defs>",
        '    <linearGradient id="langBg" x1="0%" y1="0%" x2="100%" y2="100%">',
        '      <stop offset="0%" stop-color="#0d1117"/>',
        '      <stop offset="100%" stop-color="#161b22"/>',
        "    </linearGradient>",
        f'    <clipPath id="barClip"><rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="7"/></clipPath>',
        "  </defs>",
        f'  <rect width="{width}" height="{height}" rx="14" fill="url(#langBg)" stroke="#30363d" stroke-width="1.2"/>',
        f'  <text x="{pad_x}" y="36" fill="#f0f6fc" font-family="Segoe UI, Ubuntu, sans-serif" font-size="18" font-weight="700">Most Used Languages</text>',
        f'  <text x="{width - pad_x}" y="36" text-anchor="end" fill="#8b949e" font-family="Segoe UI, Ubuntu, sans-serif" font-size="12">Across owned public repositories</text>',
        '  <g clip-path="url(#barClip)">',
    ]

    cur_x = float(bar_x)
    for idx, (lang, b_count) in enumerate(top_langs):
        seg_w = (b_count / total_bytes) * bar_w
        if idx == len(top_langs) - 1:
            seg_w = max(0.0, (bar_x + bar_w) - cur_x)
        color = LANG_COLORS.get(lang, "#8b949e")
        lines.append(
            f'    <rect x="{cur_x:.1f}" y="{bar_y}" width="{seg_w:.1f}" height="{bar_h}" fill="{color}"/>'
        )
        cur_x += seg_w
    lines.append("  </g>")

    col_w = bar_w // 3
    for idx, (lang, b_count) in enumerate(top_langs):
        col = idx % 3
        row = idx // 3
        lx = pad_x + col * col_w
        ly = 108 + row * 28
        pct = (b_count / total_bytes) * 100
        color = LANG_COLORS.get(lang, "#8b949e")
        lines.extend([
            f'  <circle cx="{lx + 6}" cy="{ly - 4}" r="5" fill="{color}"/>',
            f'  <text x="{lx + 18}" y="{ly}" fill="#e6edf3" font-family="Segoe UI, Ubuntu, sans-serif" font-size="12.5" font-weight="600">{escape(lang)} <tspan fill="#8b949e" font-weight="400">{pct:.1f}%</tspan></text>',
        ])

    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def fetch_contributions(username: str) -> tuple[int, list[tuple[str, int]]]:
    """Fetch yearly total and last 30 days of contributions via GitHub GraphQL API."""
    if not TOKEN:
        return 0, []
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "Accept": "application/vnd.github+json",
            "User-Agent": "fares-profile-telemetry",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    total_year = int(cal.get("totalContributions", 0))
    days = [
        (d["date"], int(d["contributionCount"]))
        for w in cal.get("weeks", [])
        for d in w.get("contributionDays", [])
    ]
    return total_year, days[-30:]


def build_activity_svg(total_year: int, days: list[tuple[str, int]], username: str) -> str:
    """Build a dark-mode 30-day contribution activity area chart SVG."""
    width = 820
    height = 280
    pad_l, pad_r = 56, 30
    pad_t, pad_b = 74, 48
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    if not days:
        days = [(datetime.now(timezone.utc).strftime("%Y-%m-%d"), 0)]

    total_30d = sum(c for _, c in days)
    max_c = max((c for _, c in days), default=1)
    y_max = max(4, ((max_c + 3) // 4) * 4)

    n = len(days)
    pts: list[tuple[float, float, str, int]] = []
    for i, (date_str, count) in enumerate(days):
        x = pad_l + (i / max(n - 1, 1)) * plot_w
        y = pad_t + plot_h - (count / y_max) * plot_h
        pts.append((x, y, date_str, count))

    line_d = " ".join(f"{'M' if i == 0 else 'L'} {x:.1f} {y:.1f}" for i, (x, y, _, _) in enumerate(pts))
    area_d = (
        f"M {pts[0][0]:.1f} {pad_t + plot_h:.1f} "
        + " ".join(f"L {x:.1f} {y:.1f}" for x, y, _, _ in pts)
        + f" L {pts[-1][0]:.1f} {pad_t + plot_h:.1f} Z"
    )
    updated_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="30-Day Contribution Activity for {escape(username)}">',
        "  <defs>",
        '    <linearGradient id="actBg" x1="0%" y1="0%" x2="100%" y2="100%">',
        '      <stop offset="0%" stop-color="#0d1117"/>',
        '      <stop offset="100%" stop-color="#161b22"/>',
        "    </linearGradient>",
        '    <linearGradient id="areaFill" x1="0%" y1="0%" x2="0%" y2="100%">',
        '      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.42"/>',
        '      <stop offset="100%" stop-color="#818CF8" stop-opacity="0.02"/>',
        "    </linearGradient>",
        '    <linearGradient id="lineStroke" x1="0%" y1="0%" x2="100%" y2="0%">',
        '      <stop offset="0%" stop-color="#38BDF8"/>',
        '      <stop offset="100%" stop-color="#818CF8"/>',
        "    </linearGradient>",
        "  </defs>",
        f'  <rect width="{width}" height="{height}" rx="14" fill="url(#actBg)" stroke="#30363d" stroke-width="1.2"/>',
        f'  <text x="30" y="34" fill="#f0f6fc" font-family="Segoe UI, Ubuntu, sans-serif" font-size="18" font-weight="700">Contribution Activity (Last 30 Days)</text>',
        f'  <text x="30" y="53" fill="#8b949e" font-family="Segoe UI, Ubuntu, sans-serif" font-size="12">{total_30d} contributions in the last 30 days • {total_year} in the past year</text>',
    ]

    for step in range(5):
        val = int(y_max * step / 4)
        gy = pad_t + plot_h - (step / 4) * plot_h
        lines.extend([
            f'  <line x1="{pad_l}" y1="{gy:.1f}" x2="{width - pad_r}" y2="{gy:.1f}" stroke="#21262d" stroke-width="1"/>',
            f'  <text x="{pad_l - 10}" y="{gy + 4:.1f}" text-anchor="end" fill="#6e7681" font-family="Segoe UI, Ubuntu, sans-serif" font-size="11">{val}</text>',
        ])

    lines.extend([
        f'  <path d="{area_d}" fill="url(#areaFill)"/>',
        f'  <path d="{line_d}" fill="none" stroke="url(#lineStroke)" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>',
    ])

    for i, (x, y, date_str, count) in enumerate(pts):
        if count > 0:
            lines.append(
                f'  <circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="#f0f6fc" stroke="#38BDF8" stroke-width="1.8"/>'
            )
        if i in (0, n // 3, (2 * n) // 3, n - 1):
            label = date_str[5:]
            lines.append(
                f'  <text x="{x:.1f}" y="{pad_t + plot_h + 20}" text-anchor="middle" fill="#8b949e" font-family="Segoe UI, Ubuntu, sans-serif" font-size="11">{escape(label)}</text>'
            )

    lines.append(
        f'  <text x="{width - pad_r}" y="{height - 10}" text-anchor="end" fill="#6e7681" font-family="Segoe UI, Ubuntu, sans-serif" font-size="10.5">Auto-updated via GitHub Actions • {updated_str}</text>'
    )
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def main() -> None:
    os.makedirs("assets", exist_ok=True)
    user = fetch_user(USERNAME)
    repos = fetch_repos(USERNAME)
    total_year, days = fetch_contributions(USERNAME)

    with open(STAR_OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(build_star_svg(repos, user, USERNAME))
    with open(ACTIVITY_OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(build_activity_svg(total_year, days, USERNAME))

    print(f"Generated {STAR_OUTPUT_PATH} and {ACTIVITY_OUTPUT_PATH} ({len(repos)} repos, {len(days)} days)")


if __name__ == "__main__":
    main()
