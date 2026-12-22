#!/usr/bin/env python3
"""Collect public GitHub activity into _data/activity.json for the site build.

Standard library only. Reads GITHUB_TOKEN from the environment (the token that
GitHub Actions provides is enough). Only public repositories are ever written.

If anything fails, the existing file is left alone and the script exits 1, so
the site keeps showing the last good numbers with the date they were taken.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.github.com"
CONTRIBUTIONS = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection { contributionCalendar { totalContributions } }
  }
}
"""


def call(path, params=None, body=None, tries=3):
    url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "github-activity-script",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = "Bearer " + token
    data = json.dumps(body).encode() if body is not None else None
    for attempt in range(1, tries + 1):
        try:
            req = urllib.request.Request(url, data=data, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as res:
                return json.load(res)
        except urllib.error.HTTPError as err:
            retry = err.code in (403, 429) or err.code >= 500
            if not retry or attempt == tries:
                raise
            time.sleep(min(int(err.headers.get("Retry-After") or 5 * attempt), 60))
        except urllib.error.URLError:
            if attempt == tries:
                raise
            time.sleep(5 * attempt)


def commits(user, owners):
    """Every public commit by this author in the owners' own repositories (max 1000).

    Anyone can put someone else's email on a commit, so other people's repositories don't count.
    """
    mine = " ".join(f"user:{o}" for o in owners)
    out = []
    for page in range(1, 11):
        res = call("/search/commits", {
            "q": f"author:{user} {mine} is:public", "sort": "author-date",
            "order": "desc", "per_page": 100, "page": page})
        if res.get("incomplete_results"):
            raise RuntimeError("GitHub's search timed out")
        for item in res["items"]:
            if item["repository"]["private"]:
                continue
            out.append({
                "date": item["commit"]["author"]["date"][:10],
                "repo": item["repository"]["full_name"],
                "sha": item["sha"][:7],
                "message": clean(item["commit"]["message"].split("\n")[0]),
            })
        if len(res["items"]) < 100:
            break
    return out


def repos(user):
    """Public repositories the user owns, without forks."""
    out = []
    for page in range(1, 11):
        res = call(f"/users/{user}/repos", {"type": "owner", "per_page": 100, "page": page})
        for r in res:
            if r["private"] or r["fork"]:
                continue
            out.append({"full_name": r["full_name"], "created": r["created_at"][:10]})
        if len(res) < 100:
            break
    return out


def contributions(user):
    """GitHub's own contribution count for the last year."""
    res = call("/graphql", body={"query": CONTRIBUTIONS, "variables": {"login": user}})
    if res.get("errors"):
        raise RuntimeError(res["errors"][0].get("message", "GraphQL error"))
    return res["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]


def events(user):
    """Public things from the last month that aren't commits, in plain words."""
    out = []
    for e in call(f"/users/{user}/events/public", {"per_page": 100}):
        repo, kind, p = e["repo"]["name"], e["type"], e.get("payload") or {}
        short, url = repo.split("/")[-1], "https://github.com/" + repo
        text = None
        if kind == "PushEvent":
            text = f"Pushed to {short}"
            url += "/commits"
        elif kind == "PublicEvent":
            text = f"Made {short} public"
        elif kind == "ReleaseEvent" and p.get("action") == "published":
            text = f"Released {short} {p['release']['tag_name']}"
            url = p["release"]["html_url"]
        elif kind == "PullRequestEvent" and p.get("action") == "opened":
            pr = p["pull_request"]
            text = f"Opened a pull request: {pr['title']}" if pr.get("title") else f"Opened a pull request on {short}"
            url += f"/pull/{pr['number']}"
        elif kind == "IssuesEvent" and p.get("action") == "opened":
            text = f"Opened an issue: {p['issue']['title']}"
            url = p["issue"]["html_url"]
        if text:
            out.append({"date": e["created_at"][:10], "repo": repo, "text": clean(text), "url": url})
    return out


def started(all_repos):
    """New repositories. The events feed misses some of these, so use the creation dates."""
    return [{"date": r["created"], "repo": r["full_name"], "text": f"Started {r['full_name'].split('/')[-1]}",
             "url": "https://github.com/" + r["full_name"]} for r in all_repos]


def unmangle(text):
    """Undo UTF-8 that was read as Windows-1252 once ("a -> b" arrows and such)."""
    try:
        return text.encode("cp1252").decode("utf-8")
    except UnicodeError:
        return text


def clean(text):
    """A title the site build can read: it stops on control characters, so drop them."""
    return re.sub(r"[\x00-\x1f\x7f-\x9f\ud800-\udfff\ufffe\uffff]", "", unmangle(text))[:120]


def dedupe(all_commits, all_repos):
    """Count a commit once. If two repositories share it, the older one keeps it."""
    born = {r["full_name"]: r["created"] for r in all_repos}
    best = {}
    for c in all_commits:
        held = best.get(c["sha"])
        if held is None or born.get(c["repo"], "9") < born.get(held["repo"], "9"):
            best[c["sha"]] = c
    return sorted(best.values(), key=lambda c: (c["date"], c["repo"], c["sha"]), reverse=True)


def latest(all_commits, all_events, limit=8):
    """The newest things worth showing: one line per repo per day for pushes, and a merge
    only if it's all that repo has that day."""
    out, seen = [], set()
    for merge in (False, True):
        for c in all_commits:
            key = (c["date"], c["repo"])
            if c["message"].startswith("Merge ") != merge or merge and key in seen:
                continue
            seen.add(key)
            text = f"Merged a change into {c['repo'].split('/')[-1]}" if merge else c["message"]
            out.append({"date": c["date"], "repo": c["repo"], "text": text,
                        "url": f"https://github.com/{c['repo']}/commit/{c['sha']}"})
    for e in all_events:
        key = (e["date"], e["repo"])
        if e["text"].startswith("Pushed to "):
            if key in seen:
                continue
            seen.add(key)
        out.append(e)
    out.sort(key=lambda i: i["date"], reverse=True)
    return out[:limit]


def collect(users):
    all_commits, all_repos, all_events = [], [], []
    for user in users:
        all_commits += commits(user, users)
        all_repos += repos(user)
        all_events += events(user)
    if not all_commits or not all_repos:
        raise RuntimeError("GitHub returned no commits or no repositories")
    all_commits = dedupe(all_commits, all_repos)
    return {
        "generated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
        "contributions": contributions(users[0]),
        "latest": latest(all_commits, all_events + started(all_repos)),
        "commits": all_commits,
    }


def worth_saving(old, new, max_age=7):
    """True if the numbers changed, or the saved file is over a week old.

    The weekly save also keeps the schedule on: GitHub stops it after 60 days without a commit.
    """
    try:
        age = (dt.date.fromisoformat(new["generated"]) - dt.date.fromisoformat(old["generated"])).days
        same = all(old[k] == new[k] for k in ("commits", "latest", "contributions"))
    except (KeyError, TypeError, ValueError):
        return True
    return not same or age > max_age


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("users", nargs="+", help="GitHub logins; the contribution count is the first one's")
    ap.add_argument("--out", default="_data/activity.json")
    args = ap.parse_args()
    try:
        data = collect(args.users)
    except (urllib.error.URLError, RuntimeError, KeyError, TypeError, ValueError, TimeoutError) as err:
        print(f"::warning::GitHub activity not refreshed: {err}", file=sys.stderr)
        return 1
    try:
        with open(args.out, encoding="utf-8") as f:
            old = json.load(f)
    except (OSError, ValueError):
        old = {}
    if not worth_saving(old, data):
        print("Nothing new.")
        return 0
    tmp = args.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, args.out)
    print(f"{len(data['commits'])} commits, {data['contributions']} contributions in the last year")
    return 0


if __name__ == "__main__":
    sys.exit(main())
