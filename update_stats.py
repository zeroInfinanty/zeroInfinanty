#!/usr/bin/env python3
"""Update Uptime and GitHub Stats inside dark_mode.svg and light_mode.svg."""

import datetime
import json
import os
import re
import urllib.request

USERNAME = "zeroInfinanty"
JOIN_DATE = datetime.date(2022, 1, 6)
WIDTH = 62
LEFT_W = 30
RIGHT_W = WIDTH - LEFT_W - 3


def compute_uptime(start: datetime.date, today: datetime.date) -> str:
    years = today.year - start.year
    months = today.month - start.month
    days = today.day - start.day
    if days < 0:
        months -= 1
        prev_month_last = today.replace(day=1) - datetime.timedelta(days=1)
        days += prev_month_last.day
    if months < 0:
        years -= 1
        months += 12
    parts = []
    if years:
        parts.append(f"{years} {'year' if years == 1 else 'years'}")
    if months:
        parts.append(f"{months} {'month' if months == 1 else 'months'}")
    parts.append(f"{days} {'day' if days == 1 else 'days'}")
    return ", ".join(parts)


def graphql(query: str, token: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "neofetch-profile-updater",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_stats(token: str) -> dict:
    q = f"""
    query {{
      user(login: "{USERNAME}") {{
        repositories(first: 100, ownerAffiliations: OWNER) {{
          totalCount
          nodes {{ isPrivate stargazerCount }}
        }}
        followers {{ totalCount }}
      }}
    }}
    """
    data = graphql(q, token)["data"]["user"]
    repos_total = data["repositories"]["totalCount"]
    nodes = data["repositories"]["nodes"]
    public_repos = sum(1 for n in nodes if not n["isPrivate"])
    stars = sum(n["stargazerCount"] for n in nodes)
    followers = data["followers"]["totalCount"]

    total_commits = 0
    this_year = datetime.date.today().year
    for yr in range(JOIN_DATE.year, this_year + 1):
        cq = f"""
        query {{
          user(login: "{USERNAME}") {{
            contributionsCollection(from: "{yr}-01-01T00:00:00Z", to: "{yr}-12-31T23:59:59Z") {{
              totalCommitContributions
              restrictedContributionsCount
            }}
          }}
        }}
        """
        c = graphql(cq, token)["data"]["user"]["contributionsCollection"]
        total_commits += c["totalCommitContributions"] + c["restrictedContributionsCount"]

    return {
        "repos": f"{repos_total} {{Public: {public_repos}}}",
        "stars": f"{stars:,}",
        "commits": f"{total_commits:,}",
        "followers": f"{followers:,}",
    }


def replace_tspan(svg: str, element_id: str, new_text: str) -> str:
    pattern = rf'(<tspan[^>]*\bid="{element_id}"[^>]*>)([^<]*)(</tspan>)'
    return re.sub(pattern, rf"\g<1>{new_text}\g<3>", svg)


def update_svg_file(path: str, uptime: str, stats: dict) -> None:
    with open(path, "r", encoding="utf-8") as f:
        svg = f.read()

    uptime_dots = "." * max(2, WIDTH - (2 + len("Uptime") + 1 + 1 + 1 + len(uptime)))
    repos_dots = "." * max(2, LEFT_W - (2 + len("Repos") + 1 + 1 + 1 + len(stats["repos"])))
    stars_dots = "." * max(2, RIGHT_W - (len("Stars") + 1 + 1 + 1 + len(stats["stars"])))
    commits_dots = "." * max(2, LEFT_W - (2 + len("Commits") + 1 + 1 + 1 + len(stats["commits"])))
    followers_dots = "." * max(2, RIGHT_W - (len("Followers") + 1 + 1 + 1 + len(stats["followers"])))

    svg = replace_tspan(svg, "uptime_dots", f" {uptime_dots} ")
    svg = replace_tspan(svg, "uptime_data", uptime)
    svg = replace_tspan(svg, "repos_dots", f" {repos_dots} ")
    svg = replace_tspan(svg, "repos_data", stats["repos"])
    svg = replace_tspan(svg, "stars_dots", f" {stars_dots} ")
    svg = replace_tspan(svg, "stars_data", stats["stars"])
    svg = replace_tspan(svg, "commits_dots", f" {commits_dots} ")
    svg = replace_tspan(svg, "commits_data", stats["commits"])
    svg = replace_tspan(svg, "followers_dots", f" {followers_dots} ")
    svg = replace_tspan(svg, "followers_data", stats["followers"])

    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)


def main() -> None:
    token = os.environ.get("ACCESS_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("Missing ACCESS_TOKEN or GITHUB_TOKEN")
    uptime = compute_uptime(JOIN_DATE, datetime.date.today())
    stats = fetch_stats(token)
    for fname in ("dark_mode.svg", "light_mode.svg"):
        if os.path.exists(fname):
            update_svg_file(fname, uptime, stats)
    print("Updated SVGs:", uptime, stats)


if __name__ == "__main__":
    main()
