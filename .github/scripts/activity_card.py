"""Draw assets/activity.svg from GitHub's own contribution calendar.

Every figure covers the period of the graph on the profile: the last year.
Only daily totals are requested, never the names of repositories.
"""

import json
import os
import urllib.request
from datetime import date

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""

GREEN, GREY, BACKGROUND = "#39ff6a", "#8b949e", "#0d1117"
FLAME = (
    "M 1.5 0.67 C 1.5 0.67 2.24 3.32 2.24 5.47 C 2.24 7.53 0.89 9.2 -1.17 9.2 "
    "C -3.23 9.2 -4.79 7.53 -4.79 5.47 L -4.76 5.11 C -6.78 7.51 -8 10.62 -8 13.99 "
    "C -8 18.41 -4.42 22 0 22 C 4.42 22 8 18.41 8 13.99 C 8 8.6 5.41 3.79 1.5 0.67 Z "
    "M -0.29 19 C -2.07 19 -3.51 17.6 -3.51 15.86 C -3.51 14.24 -2.46 13.1 -0.7 12.74 "
    "C 1.07 12.38 2.9 11.53 3.92 10.16 C 4.31 11.45 4.51 12.81 4.51 14.2 "
    "C 4.51 16.85 2.36 19 -0.29 19 Z"
)


def fetch(login, token):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": "activity-card"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        answer = json.load(response)
    if answer.get("errors"):
        raise SystemExit(f"GitHub API error: {answer['errors']}")
    calendar = answer["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = sorted(
        (day["date"], day["contributionCount"])
        for week in calendar["weeks"]
        for day in week["contributionDays"]
    )
    return calendar["totalContributions"], days


def streaks(days):
    """Return the current and longest streaks, each as a list of dates."""
    longest, run = [], []
    for index, (day, count) in enumerate(days):
        if count:
            run = run + [day]
            if len(run) > len(longest):
                longest = run
        elif index < len(days) - 1:  # today may still get a contribution
            run = []
    return run, longest


def period(run):
    if not run:
        return "none"
    ends = [date.fromisoformat(day) for day in (run[0], run[-1])]
    labels = [f"{day:%b} {day.day}" for day in ends]
    return labels[0] if len(run) == 1 else " - ".join(labels)


def text(x, y, size, colour, value, weight=400):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
        f'fill="{colour}">{value}</text>'
    )


def draw(total, current, longest):
    left, middle, right = 107, 320, 533
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 172" width="640" '
        'height="172" role="img" text-anchor="middle" '
        'font-family="\'Segoe UI\', Ubuntu, sans-serif">',
        f"<title>{total} contributions in the last year, current streak "
        f"{len(current)}, longest streak {len(longest)}</title>",
        f'<rect width="640" height="172" rx="4.5" fill="{BACKGROUND}"/>',
        f'<path d="M213.5 15V157M426.5 15V157" stroke="{GREEN}"/>',
        text(left, 67, 28, GREEN, total, 700),
        text(left, 103, 14, GREY, "Total Contributions"),
        text(left, 133, 12, GREY, "in the last year"),
        f'<circle cx="{middle}" cy="58" r="40" fill="none" stroke="{GREEN}" stroke-width="5"/>',
        f'<ellipse cx="{middle}" cy="19" rx="13" ry="18" fill="{BACKGROUND}"/>',
        f'<path transform="translate({middle} 6.5)" d="{FLAME}" fill="{GREEN}"/>',
        text(middle, 67, 28, GREEN, len(current), 700),
        text(middle, 127, 14, GREEN, "Current Streak", 700),
        text(middle, 153, 12, GREY, period(current)),
        text(right, 67, 28, GREEN, len(longest), 700),
        text(right, 103, 14, GREY, "Longest Streak"),
        text(right, 133, 12, GREY, period(longest)),
        "</svg>",
    ]
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    total, days = fetch(os.environ["PROFILE_LOGIN"], os.environ["GITHUB_TOKEN"])
    card = draw(total, *streaks(days))
    with open("assets/activity.svg", "w", encoding="utf-8") as file:
        file.write(card)
    print(f"{total} contributions, {days[0][0]} to {days[-1][0]}")
