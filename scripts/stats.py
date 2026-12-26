"""Draws the GitHub cards of the profile from public data. Standard library only."""
import json, os, sys, urllib.request
from datetime import date
from html import escape
from pathlib import Path

LOGIN = os.environ.get("LOGIN", "Manueinstein-tech")
OUT = Path(__file__).resolve().parent.parent / "assets" / "stats"
NAVY, RED, YEL, PALE, MUTE, LINE = "#14202e", "#ff6b78", "#fbd66a", "#ffffff", "#a9b8c9", "#2b4866"
QUERY = """query($l:String!){user(login:$l){followers{totalCount}
repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount nodes{stargazerCount
languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
contributionsCollection{totalCommitContributions totalPullRequestContributions totalIssueContributions
contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


def fetch():
    req = urllib.request.Request("https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"l": LOGIN}}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        answer = json.load(r)
    if answer.get("errors") or not answer["data"]["user"]:
        sys.exit("GitHub did not return the data: %s" % answer.get("errors"))
    return answer["data"]["user"]


def streaks(days):
    """(current, longest). A day still without activity does not break the current one."""
    longest = run = 0
    for n in days:
        run = run + 1 if n else 0
        longest = max(longest, run)
    if days and not days[-1]:
        days = days[:-1]
    current = 0
    for n in reversed(days):
        if not n:
            break
        current += 1
    return current, longest


def text(x, y, s, size=15, fill=PALE, weight=400, anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(s))}</text>'


def card(name, label, body):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="400" height="200" viewBox="0 0 400 200" role="img" aria-label="{escape(label)}" '
        f'font-family="-apple-system,\'Segoe UI\',Inter,Helvetica,Arial,sans-serif"><rect width="400" height="200" rx="14" fill="{NAVY}"/>{body}</svg>\n', encoding="utf-8")


def draw(u):
    c = u["contributionsCollection"]
    repos = u["repositories"]["nodes"]
    stars = sum(r["stargazerCount"] for r in repos)
    commits, prs, issues = c["totalCommitContributions"], c["totalPullRequestContributions"], c["totalIssueContributions"]
    nrepos, followers = u["repositories"]["totalCount"], u["followers"]["totalCount"]

    rows = [("Stars earned", stars), ("Commits, last year", commits), ("Pull requests, last year", prs),
            ("Issues, last year", issues), ("Public repositories", nrepos)]
    body = text(24, 38, "GitHub stats", 18, YEL, 700)
    for i, (k, v) in enumerate(rows):
        y = 70 + i * 26
        body += f'<circle cx="29" cy="{y - 5}" r="4" fill="{RED}"/>' + text(44, y, k) + text(376, y, v, 16, PALE, 700, "end")
    card("stats.svg", "GitHub stats: " + ", ".join(f"{k} {v}" for k, v in rows), body)

    sizes, colors = {}, {}
    for r in repos:
        for e in r["languages"]["edges"]:
            n = e["node"]["name"]
            sizes[n] = sizes.get(n, 0) + e["size"]
            colors[n] = e["node"]["color"] or MUTE
    total = sum(sizes.values()) or 1
    top = [(n, s) for n, s in sorted(sizes.items(), key=lambda p: -p[1]) if s / total >= .005][:4]
    body = text(24, 38, "Most used languages", 18, YEL, 700)
    for i, (n, s) in enumerate(top):
        y, share = 68 + i * 34, s / total
        body += text(24, y, n) + text(376, y, f"{share:.0%}", 14, MUTE, 400, "end")
        body += f'<rect x="24" y="{y + 7}" width="352" height="8" rx="4" fill="{LINE}"/><rect x="24" y="{y + 7}" width="{max(8, 352 * share):.0f}" height="8" rx="4" fill="{colors[n]}"/>'
    if not top:
        body += text(24, 72, "Nothing to show yet", 15, MUTE)
    card("languages.svg", "Most used languages: " + ", ".join(n for n, _ in top), body)

    today = date.today().isoformat()
    days = [d["contributionCount"] for w in c["contributionCalendar"]["weeks"] for d in w["contributionDays"] if d["date"] <= today]
    now, best = streaks(days)
    body = f'<path d="M134 46v108M266 46v108" stroke="{LINE}" stroke-width="2"/>'
    body += f'<circle cx="200" cy="86" r="38" fill="none" stroke="{YEL}" stroke-width="6"/>'
    body += text(67, 98, c["contributionCalendar"]["totalContributions"], 32, PALE, 700, "middle") + text(200, 98, now, 32, PALE, 700, "middle") + text(333, 98, best, 32, PALE, 700, "middle")
    body += text(67, 150, "Contributions", 13, MUTE, 400, "middle") + text(200, 150, "Day streak", 13, YEL, 700, "middle") + text(333, 150, "Longest streak", 13, MUTE, 400, "middle")
    body += text(67, 168, "last year", 12, MUTE, 400, "middle")
    card("streak.svg", f"{now} day streak, longest {best}", body)

    body = ""
    for i, (k, v) in enumerate([("Commits", commits), ("Stars", stars), ("Followers", followers), ("Repositories", nrepos), ("Issues", issues), ("Pull requests", prs)]):
        x, y = 67 + (i % 3) * 133, 14 + (i // 3) * 92
        cup, ink = (YEL, NAVY) if v else (LINE, MUTE)
        body += (f'<g transform="translate({x} {y})"><path d="M-17 7h-10c0 14 5 20 13 21M17 7h10c0 14-5 20-13 21" fill="none" stroke="{cup}" stroke-width="4"/>'
                 f'<path d="M-18 0h36c0 24-5 34-14 37v8h9v6h-26v-6h9v-8C-13 34-18 24-18 0z" fill="{cup}"/></g>')
        body += text(x, y + 23, v, 15, ink, 700, "middle") + text(x, y + 70, k, 13, PALE if v else MUTE, 600, "middle")
    card("trophies.svg", "Milestones", body)


if __name__ == "__main__":
    draw(json.load(open(sys.argv[1])) if len(sys.argv) > 1 else fetch())
