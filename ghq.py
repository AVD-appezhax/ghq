#!/usr/bin/env python3
"""ghq: quick GitHub repo report (stars, forks, release, open PRs).
Usage: python ghq.py owner/repo [owner/repo ...]   |   python ghq.py --selftest
Set GITHUB_TOKEN for 5000 req/h instead of 60."""
import json, os, sys, urllib.error, urllib.request


def get(path):
    req = urllib.request.Request("https://api.github.com/repos/" + path,
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "ghq"})
    if tok := os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", f"Bearer {tok}")
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.load(r)


def fmt(r, rel, prs):
    out = [f"{r['full_name']}  stars:{r['stargazers_count']}  forks:{r['forks_count']}  open issues+PRs:{r['open_issues_count']}",
           f"  {r.get('description') or '(no description)'}",
           f"  lang:{r.get('language')}  license:{(r.get('license') or {}).get('spdx_id')}  last push:{r['pushed_at'][:10]}",
           f"  latest release: {rel['tag_name']} ({rel['published_at'][:10]})" if rel else "  latest release: none"]
    out += [f"  PR #{p['number']} {p['title']} ({p['user']['login']})" for p in prs]
    return "\n".join(out)


def report(repo):
    try:
        rel = get(repo + "/releases/latest")
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        rel = None
    return fmt(get(repo), rel, get(repo + "/pulls?state=open&per_page=5"))


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        r = {"full_name": "a/b", "stargazers_count": 3, "forks_count": 1, "open_issues_count": 2,
             "description": None, "language": "Go", "license": None, "pushed_at": "2026-01-02T00:00:00Z"}
        s = fmt(r, None, [{"number": 7, "title": "fix", "user": {"login": "x"}}])
        assert "stars:3" in s and "release: none" in s and "PR #7 fix (x)" in s, s
        sys.exit(print("selftest ok"))
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for repo in sys.argv[1:]:
        try:
            print(report(repo.strip("/")), "\n")
        except urllib.error.HTTPError as e:
            print(f"{repo}: HTTP {e.code} {e.reason}\n", file=sys.stderr)
