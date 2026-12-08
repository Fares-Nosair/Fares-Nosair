import json
import os
import urllib.request
from datetime import datetime, timezone
from xml.sax.saxutils import escape


USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER", "Fares-Nosair")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUTPUT_PATH = os.path.join("assets", "star-chart.svg")


def fetch_repos(username: str) -> list[dict]:
    """Fetch all public owned repositories for the given GitHub user."""
    repos: list[dict] = []
    page = 1
    while True:
        url = f"https://api.github.com/users/{username}/repos?type=owner&per_page=100&page={page}"
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "star-chart-generator",
        }
        if TOKEN:
            headers["Authorization"] = f"Bearer {TOKEN}"
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=20) as resp:
            batch = json.loads(resp.read().decode("utf-8"))
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return [r for r in repos if not r.get("fork")]


def build_svg(repos: list[dict], username: str) -> str:
    """Build a tokyonight-themed horizontal bar chart SVG of repository stars."""
    sorted_repos = sorted(
        repos,
        key=lambda r: (r.get("stargazers_count", 0), r.get("name", "").lower()),
        reverse=True,
    )
    total_stars = sum(r.get("stargazers_count", 0) for r in sorted_repos)
    public_count = len(sorted_repos)

    # Display up to top 8 non-fork public repos
    display_repos = sorted_repos[:8]
    max_stars = max((r.get("stargazers_count", 0) for r in display_repos), default=1)
    if max_stars == 0:
        max_stars = 1

    width = 780
    padding_x = 32
    header_h = 84
    row_h = 40
    footer_h = 34
    height = header_h + max(len(display_repos), 1) * row_h + footer_h

    label_x = padding_x
    bar_x = 270
    bar_max_w = 400
    count_x = bar_x + bar_max_w + 16

    palette = ["#38BDF8", "#7AA2F7", "#BB9AF7", "#7DCFFF", "#9ECE6A", "#E0AF68", "#F7768E", "#2AC3DE"]
    updated_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Repository Star Count Chart for {escape(username)}">',
        "  <defs>",
        '    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">',
        '      <stop offset="0%" stop-color="#1a1b27"/>',
        '      <stop offset="100%" stop-color="#16161e"/>',
        "    </linearGradient>",
        "  </defs>",
        f'  <rect width="{width}" height="{height}" rx="12" fill="url(#bgGrad)" stroke="#292e42" stroke-width="1"/>',
        f'  <text x="{padding_x}" y="36" fill="#7aa2f7" font-family="Segoe UI, Ubuntu, sans-serif" font-size="19" font-weight="700">Repository Stars Overview</text>',
        f'  <text x="{padding_x}" y="58" fill="#a9b1d6" font-family="Segoe UI, Ubuntu, sans-serif" font-size="13">Total Stars: {total_stars} across {public_count} public repositories</text>',
        f'  <rect x="{width - 154}" y="22" width="122" height="28" rx="14" fill="#24283b" stroke="#38BDF8" stroke-width="1"/>',
        f'  <text x="{width - 93}" y="40" text-anchor="middle" fill="#38BDF8" font-family="Segoe UI, Ubuntu, sans-serif" font-size="13" font-weight="700">★ {total_stars} Stars</text>',
        f'  <line x1="{padding_x}" y1="{header_h - 10}" x2="{width - padding_x}" y2="{header_h - 10}" stroke="#292e42" stroke-width="1"/>',
    ]

    if not display_repos:
        lines.append(
            f'  <text x="{width // 2}" y="{header_h + 24}" text-anchor="middle" fill="#565f89" font-family="Segoe UI, Ubuntu, sans-serif" font-size="14">No public repositories found.</text>'
        )
    else:
        for idx, repo in enumerate(display_repos):
            name = repo.get("name", "")
            stars = repo.get("stargazers_count", 0)
            y = header_h + idx * row_h
            color = palette[idx % len(palette)]
            bar_w = max(6, int((stars / max_stars) * bar_max_w)) if stars > 0 else 4
            short_name = name if len(name) <= 28 else name[:25] + "..."

            lines.extend([
                f'  <text x="{label_x}" y="{y + 22}" fill="#c0caf5" font-family="Segoe UI, Ubuntu, sans-serif" font-size="13.5" font-weight="600">{escape(short_name)}</text>',
                f'  <rect x="{bar_x}" y="{y + 8}" width="{bar_max_w}" height="18" rx="9" fill="#24283b"/>',
                f'  <rect x="{bar_x}" y="{y + 8}" width="{bar_w}" height="18" rx="9" fill="{color}"/>',
                f'  <text x="{count_x}" y="{y + 22}" fill="#a9b1d6" font-family="Segoe UI, Ubuntu, sans-serif" font-size="13" font-weight="600">★ {stars}</text>',
            ])

    lines.append(
        f'  <text x="{width - padding_x}" y="{height - 12}" text-anchor="end" fill="#565f89" font-family="Segoe UI, Ubuntu, sans-serif" font-size="11">Auto-updated via GitHub Actions • {updated_str}</text>'
    )
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def main() -> None:
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    repos = fetch_repos(USERNAME)
    svg = build_svg(repos, USERNAME)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generated {OUTPUT_PATH} for {USERNAME} ({len(repos)} repos)")


if __name__ == "__main__":
    main()
