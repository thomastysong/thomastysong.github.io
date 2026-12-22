"""Run with: python3 -m unittest discover scripts"""
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
import github_activity as ga


def commit(repo, sha, date, private=False, msg="one\ntwo"):
    return {"sha": sha * 10, "commit": {"author": {"date": date + "T10:00:00Z"}, "message": msg},
            "repository": {"full_name": repo, "private": private}}


def repo(name, private=False, fork=False):
    return {"name": name, "full_name": "u/" + name, "html_url": "https://github.com/u/" + name,
            "description": None, "language": "Go", "stargazers_count": 1, "private": private,
            "fork": fork, "created_at": "2025-01-01T00:00:00Z", "pushed_at": "2025-02-01T00:00:00Z"}


def fake(path, params=None, body=None, tries=3):
    if path == "/search/commits":
        return {"items": [commit("u/a", "abcdef1", "2025-01-02"), commit("u/a", "abcdef1", "2025-01-02"),
                          commit("u/secret", "1234567", "2025-01-03", private=True),
                          commit("u/b", "7654321", "2025-03-01")]}
    if path.endswith("/events/public"):
        def ev(kind, repo, date, **payload):
            return {"type": kind, "repo": {"name": repo}, "created_at": date + "T09:00:00Z", "payload": payload}
        return [ev("PushEvent", "u/a", "2025-04-02"), ev("PushEvent", "u/a", "2025-04-02"),
                ev("PushEvent", "u/b", "2025-03-01"), ev("WatchEvent", "x/y", "2025-04-03"),
                ev("CreateEvent", "u/a", "2025-04-01", ref_type="repository"),
                ev("CreateEvent", "u/a", "2025-04-01", ref_type="branch")]
    if path.startswith("/users/"):
        return [repo("a"), repo("secret", private=True), repo("forked", fork=True)]
    if path == "/graphql":
        return {"data": {"user": {"contributionsCollection": {"contributionCalendar": {"totalContributions": 3}}}}}
    raise AssertionError(path)


class Collect(unittest.TestCase):
    def test_public_only_deduplicated_newest_first(self):
        with mock.patch.object(ga, "call", fake):
            data = ga.collect(["u"])
        self.assertEqual([c["repo"] for c in data["commits"]], ["u/b", "u/a"])
        self.assertEqual(data["commits"][0]["message"], "one")
        self.assertEqual(data["contributions"], 3)
        self.assertEqual([(i["date"], i["text"]) for i in data["latest"]],
                         [("2025-04-02", "Pushed to a"), ("2025-04-01", "Started a"),
                          ("2025-03-01", "one"), ("2025-01-02", "one")])
        self.assertNotIn("secret", json.dumps(data))

    def test_shared_commit_goes_to_the_older_repo(self):
        c = [{"sha": "aaaaaaa", "repo": "u/new", "date": "2025-01-01"},
             {"sha": "aaaaaaa", "repo": "u/old", "date": "2025-01-01"}]
        r = [{"full_name": "u/new", "created": "2026-01-01"}, {"full_name": "u/old", "created": "2025-01-01"}]
        self.assertEqual([x["repo"] for x in ga.dedupe(c, r)], ["u/old"])

    def test_merge_is_news_only_on_its_own(self):
        c = [{"sha": "a", "repo": "u/a", "date": "2025-01-01", "message": "Merge pull request #1 from x"}]
        self.assertEqual([i["text"] for i in ga.latest(c, [])], ["Merged a change into a"])
        c.append(dict(c[0], sha="b", message="Fix it"))
        self.assertEqual([i["text"] for i in ga.latest(c, [])], ["Fix it"])

    def test_only_searches_our_own_repositories(self):
        with mock.patch.object(ga, "call", return_value={"items": []}) as call:
            ga.commits("u", ["u", "old"])
        self.assertEqual(call.call_args.args[1]["q"], "author:u user:u user:old is:public")

    def test_partial_results_are_refused(self):
        with mock.patch.object(ga, "call", return_value={"items": [], "incomplete_results": True}):
            self.assertRaises(RuntimeError, ga.commits, "u", ["u"])

    def test_control_characters_are_dropped(self):
        self.assertEqual(ga.clean("a\x9db\x7f\u00a0c"), "ab\u00a0c")

    def test_unmangle(self):
        self.assertEqual(ga.unmangle("Intune\u00e2\u2020\u2019Fleet"), "Intune\u2192Fleet")
        self.assertEqual(ga.unmangle("caf\u00e9 \u2192 plain"), "caf\u00e9 \u2192 plain")

    def test_only_saves_when_something_changed(self):
        with mock.patch.object(ga, "call", fake):
            new = ga.collect(["u"])
        self.assertTrue(ga.worth_saving({}, new))
        self.assertTrue(ga.worth_saving(dict(new, contributions=None), new))
        self.assertTrue(ga.worth_saving(dict(new, commits=[]), new))
        self.assertFalse(ga.worth_saving(new, new))
        self.assertTrue(ga.worth_saving(dict(new, generated="2000-01-01"), new))

    def test_failure_keeps_the_old_file(self):
        def down(*a, **k):
            raise urllib.error.URLError("offline")
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "activity.json")
            with open(out, "w") as f:
                f.write("old")
            with mock.patch.object(ga, "call", down), mock.patch.object(sys, "argv", ["x", "u", "--out", out]):
                self.assertEqual(ga.main(), 1)
            with open(out) as f:
                self.assertEqual(f.read(), "old")


if __name__ == "__main__":
    unittest.main()
