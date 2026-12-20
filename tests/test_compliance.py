import json
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
from urllib.error import HTTPError

import compliance as audit

DESTINATION = {
    "id": 2,
    "full_name": "Yolgie/example",
    "private": True,
    "visibility": "private",
}
REPO = {
    "id": 1,
    "owner": {"login": "Yolgie"},
    "name": "sample",
    "visibility": "public",
    "private": False,
    "archived": False,
    "fork": False,
    "topics": ["python"],
    "description": "Sample project",
    "default_branch": "main",
    **audit.SETTINGS,
}


def tree(*names):
    return {
        "truncated": False,
        "tree": [{"path": name, "mode": "100644", "type": "blob"} for name in names],
    }


class ComplianceTests(unittest.TestCase):
    def read_json(self, result):
        with TemporaryDirectory() as work:
            path = Path(work) / "report.json"
            result.write_json(path)
            return json.loads(path.read_text())

    def test_scope_precedence(self):
        opt_in = ["policy-opt-in"]
        for fork, archived, topics, expected in [
            (False, False, [], None),
            (False, False, ["unrelated"], None),
            (False, False, ["policy-opt-out"], "policy-opt-out"),
            (True, False, opt_in + ["policy-opt-out"], "policy-opt-out"),
            (True, True, ["policy-opt-out"], "archived"),
            (True, False, [], "fork without policy-opt-in"),
            (True, False, opt_in, None),
            (True, True, opt_in, "archived"),
            (False, False, None, "unknown scope"),
        ]:
            with self.subTest(fork=fork, archived=archived, topics=topics):
                repo = dict(REPO, fork=fork, archived=archived, topics=topics)
                self.assertEqual(audit.exclusion(repo), expected)

    def test_pagination_and_ownership(self):
        other = dict(REPO, owner={"login": "someone-else"})
        get = Mock(side_effect=[{"login": "Yolgie"}, [other] * 100, [REPO]])
        self.assertEqual(list(audit.inventory(get, True)), [REPO])
        self.assertIn("page=2", get.call_args.args[0])
        with self.assertRaises(ValueError):
            list(audit.inventory(lambda _: other["owner"], True))

    def test_excluded_repo_skips_files(self):
        get = Mock(side_effect=[[REPO], dict(REPO, archived=True)])
        summary = audit.markdown(audit.report(get))
        self.assertNotIn("|", summary)
        self.assertIn(
            "**Repositories** · 1 total · 0 managed · 1 excluded · 0 unknown scope",
            summary,
        )
        self.assertIn("- **archived (1)**\n  - `sample`", summary)
        self.assertEqual(get.call_count, 2)

    def test_header_counts_unique_visible_repositories_by_scope(self):
        unknown = dict(REPO, id=2, name="unknown", topics=None)
        archived = dict(REPO, id=3, name="archived", archived=True)
        opt_out = dict(REPO, id=4, name="skip", topics=["policy-opt-out"])
        private = dict(REPO, id=5, name="private", private=True, visibility="private")
        listed = [REPO, REPO, unknown, archived, opt_out, private]
        get = Mock(
            side_effect=[listed, REPO, tree(), unknown, archived, opt_out, private]
        )
        summary = audit.markdown(audit.report(get))
        self.assertEqual(
            summary.splitlines()[:3],
            [
                "## Repository baseline",
                "",
                "**Repositories** · 4 total · 1 managed · 2 excluded · 1 unknown scope",
            ],
        )

    def test_exclusions_grouped_after_table_in_every_sort_order(self):
        repos = [
            dict(REPO, id=2, name="Zulu", topics=["policy-opt-out"]),
            dict(REPO, id=3, name="Old", archived=True),
            dict(REPO, id=5, name="Fork", fork=True),
            dict(REPO, id=6, name="alpha", topics=["policy-opt-out"]),
            dict(REPO, id=7, name="Unclear", topics=None),
            REPO,
        ]
        for order in audit.SORT_ORDERS:
            with self.subTest(order=order):
                get = Mock(side_effect=[repos, *repos, tree()])
                result = audit.report(get, sort_by=order)
                summary = audit.markdown(result)
                data = self.read_json(result)
                self.assertEqual(
                    list(data["excluded"].items()),
                    [
                        ("archived", ["Old"]),
                        ("fork without policy-opt-in", ["Fork"]),
                        ("policy-opt-out", ["alpha", "Zulu"]),
                    ],
                )
                sample, unclear = data["repositories"]
                self.assertEqual(unclear["scope"], "unknown")
                self.assertIsNone(unclear["settings"])
                self.assertEqual(unclear["files_status"], "not_checked")
                self.assertIsNone(unclear["missing_files"])
                self.assertEqual(sample["scope"], "managed")
                table, exclusions = summary.split("### Excluded repositories")
                self.assertIn("| `Unclear` | unknown | Unknown scope |", table)
                self.assertIn("| `sample` |", table)
                for repo in repos[:4]:
                    self.assertNotIn(f"`{repo['name']}`", table)
                self.assertEqual(
                    exclusions.strip().splitlines(),
                    [
                        "- **archived (1)**",
                        "  - `Old`",
                        "- **fork without policy-opt-in (1)**",
                        "  - `Fork`",
                        "- **policy-opt-out (2)**",
                        "  - `alpha`",
                        "  - `Zulu`",
                    ],
                )
                self.assertEqual(get.call_count, len(repos) + 2)

    def test_private_exclusions_do_not_leak_in_public_report(self):
        private = dict(
            REPO,
            id=2,
            name="confidential",
            private=True,
            visibility="private",
            archived=True,
        )
        get = Mock(side_effect=[[private, REPO], private, REPO, tree()])
        result = audit.report(get)
        summary = audit.markdown(result)
        self.assertEqual(self.read_json(result)["excluded"], {})
        self.assertIn(
            "**Repositories** · 1 total · 1 managed · 0 excluded · 0 unknown scope",
            summary,
        )
        self.assertNotIn("confidential", summary)
        self.assertNotIn("Excluded repositories", summary)

    def test_differences_and_missing_data(self):
        repo = dict(REPO, allow_merge_commit=True, allow_auto_merge=None, topics=[])
        del repo["has_issues"]
        review = audit.check_settings(repo)
        self.assertEqual(
            review.markdown(), "allow_merge_commit → false, missing topics"
        )
        self.assertEqual(review.unknown, ["allow_auto_merge", "has_issues"])

    def test_root_files(self):
        self.assertEqual(
            audit.missing_files(tree("Readme.rst", "LICENSE.txt")), ["AGENTS.md"]
        )
        self.assertEqual(
            audit.missing_files(tree("README", "LICENSE", "AGENTS.md")), []
        )
        self.assertIn("README", audit.missing_files(tree("README-backup.md")))

    def test_json_is_structured_and_omits_raw_metadata(self):
        repo = dict(
            REPO,
            has_issues=False,
            allow_auto_merge=None,
            topics=[],
            description="sensitive",
            default_branch="sensitive",
            pushed_at="2025-01-02T01:00:00+02:00",
        )
        get = Mock(
            side_effect=[[repo], repo, tree("README.md", "LICENSE", "sensitive")]
        )
        result = audit.report(get)
        data = self.read_json(result)
        self.assertEqual(data["schema_version"], 1)
        self.assertEqual(data["owner"], audit.OWNER)
        self.assertFalse(data["show_private"])
        self.assertTrue(data["generated_at"].endswith("Z"))
        self.assertIn("branch_rules", data["unsupported_checks"])
        self.assertNotIn("sensitive", json.dumps(data))
        self.assertEqual(
            data["repositories"],
            [
                {
                    "name": "sample",
                    "pushed_at": "2025-01-01T23:00:00Z",
                    "scope": "managed",
                    "settings": {
                        "differences": {
                            "has_issues": {"actual": False, "expected": True}
                        },
                        "missing_metadata": ["topics"],
                        "review_default_branch": True,
                        "unknown": ["allow_auto_merge"],
                    },
                    "files_status": "checked",
                    "missing_files": ["AGENTS.md"],
                }
            ],
        )
        self.assertIn("has_issues → true", audit.markdown(result))
        self.assertEqual(get.call_count, 3)

    def test_checked_files_distinct_from_unsupported(self):
        error = HTTPError("confidential", 451, "unavailable", {}, None)
        for response, status, missing in [
            (tree("README", "LICENSE", "AGENTS.md"), "checked", []),
            (error, "unsupported", None),
        ]:
            result = audit.report(Mock(side_effect=[[REPO], REPO, response]))
            row = self.read_json(result)["repositories"][0]
            self.assertEqual(row["files_status"], status)
            self.assertEqual(row["missing_files"], missing)
        self.assertTrue(error.closed)

    def run_local(self, *args):
        output = StringIO()
        get = Mock(side_effect=[[REPO], REPO, tree()])
        with (
            patch.dict(os.environ, {"GH_TOKEN": "fake"}, clear=True),
            patch("sys.argv", ["audit", *args]),
            patch("compliance.github", return_value=get),
            redirect_stdout(output),
            redirect_stderr(output),
        ):
            code = audit.main()
        return code, output.getvalue()

    def test_local_json_preserves_markdown_output(self):
        with TemporaryDirectory() as work:
            path = Path(work) / "report.json"
            code, summary = self.run_local()
            self.assertEqual(code, 0)
            self.assertIn("## Repository baseline", summary)
            self.assertNotIn("schema_version", summary)
            self.assertEqual(self.run_local("--json-output", str(path)), (0, summary))
            self.assertEqual(json.loads(path.read_text())["sort"], "newest")

    def test_local_json_never_overwrites(self):
        with TemporaryDirectory() as work:
            path = Path(work) / "report.json"
            path.write_text("keep")
            code, output = self.run_local("--json-output", str(path))
            self.assertEqual(code, 1)
            self.assertEqual(path.read_text(), "keep")
            self.assertNotIn("sample", output)

    def test_public_report(self):
        repo = dict(REPO, has_issues=False, default_branch="release/stable")
        get = Mock(side_effect=[[repo], repo, tree("README.md", "LICENSE")])
        summary = audit.markdown(audit.report(get))
        self.assertIn("has_issues → true", summary)
        self.assertIn("review default branch", summary)
        self.assertIn("| AGENTS.md | none |", summary)
        get.assert_called_with("/repos/Yolgie/sample/git/trees/release%2Fstable")

    def test_sort_across_pages_uses_push_time(self):
        older = dict(
            REPO,
            name="Alpha",
            pushed_at="2025-01-01T22:59:59Z",
            updated_at="2026-03-01T00:00:00Z",
        )
        recent = dict(
            REPO,
            id=2,
            name="Zeta",
            pushed_at="2025-01-02T01:00:00+02:00",
        )
        get = Mock(side_effect=[[older] * 100, older, tree(), [recent], recent, tree()])
        summary = audit.markdown(audit.report(get))
        self.assertIn("Last push (UTC)", summary)
        self.assertIn("`Zeta` | 2025-01-01 23:00:00 | none |", summary)
        self.assertLess(summary.index("`Zeta`"), summary.index("`Alpha`"))
        self.assertEqual(summary.count("`Alpha`"), 1)
        self.assertEqual(get.call_count, 6)
        for line in summary.splitlines():
            if line.startswith("|"):
                self.assertEqual(line.count("|"), 6)

    def test_sort_choices_and_ties(self):
        repos = [
            dict(REPO, name="Zulu", pushed_at="2026-01-01T00:00:00Z"),
            dict(REPO, id=2, name="alpha", pushed_at=None),
            dict(REPO, id=3, name="beta", pushed_at="2026-01-01T00:00:00Z"),
            dict(REPO, id=4, name="delta", pushed_at="2025-01-01T00:00:00Z"),
            dict(REPO, id=5, name="echo", pushed_at="invalid"),
        ]
        for order, expected in [
            ("newest", ["beta", "Zulu", "delta", "alpha", "echo"]),
            ("oldest", ["delta", "beta", "Zulu", "alpha", "echo"]),
            ("name", ["alpha", "beta", "delta", "echo", "Zulu"]),
        ]:
            with self.subTest(order=order):
                responses = [repos]
                for repo in repos:
                    responses.extend([repo, tree()])
                result = audit.report(Mock(side_effect=responses), sort_by=order)
                summary = audit.markdown(result)
                data = self.read_json(result)
                self.assertEqual(data["sort"], order)
                self.assertEqual(
                    [row["name"] for row in data["repositories"]], expected
                )
                for row in data["repositories"]:
                    if row["name"] in ("alpha", "echo"):
                        self.assertIsNone(row["pushed_at"])
                rows = [line for line in summary.splitlines() if line.startswith("| `")]
                self.assertEqual([line.split("`")[1] for line in rows], expected)
                self.assertIn("`alpha` | unknown |", summary)
                self.assertIn("`echo` | unknown |", summary)

    def test_invalid_sort_stops_before_api_access(self):
        with (
            patch("sys.argv", ["audit", "--sort", "arbitrary"]),
            patch("compliance.github") as api,
            redirect_stderr(StringIO()),
            self.assertRaises(SystemExit),
        ):
            audit.main()
        api.assert_not_called()

    def test_empty_page_cannot_certify_compliance(self):
        with self.assertRaises(ValueError):
            audit.report(lambda _: [])

    def test_read_only_request(self):
        with patch("compliance.build_opener") as opener:
            client = opener.return_value
            client.open.return_value.__enter__.return_value.read.return_value = b"[]"
            self.assertEqual(audit.github("fake")("/repos/Yolgie/sample"), [])
            request = client.open.call_args.args[0]
            self.assertEqual(request.get_method(), "GET")
            self.assertEqual(
                request.full_url, "https://api.github.com/repos/Yolgie/sample"
            )

    def test_unknown_files(self):
        error = HTTPError("private-url", 404, "unavailable", {}, None)
        for response in [error, {"truncated": True}]:
            get = Mock(side_effect=[[REPO], REPO, response])
            result = audit.report(get)
            self.assertIn("| unknown |", audit.markdown(result))
            row = self.read_json(result)["repositories"][0]
            self.assertEqual(row["files_status"], "unknown")
            self.assertIsNone(row["missing_files"])
        self.assertTrue(error.closed)

    def test_public_summary_requires_confirmed_visibility(self):
        private = dict(
            REPO,
            name="confidential",
            private=True,
            visibility="private",
            allow_merge_commit=True,
        )
        for listed, detail in [
            (private, private),
            (REPO, private),
            (private, REPO),
            (REPO, dict(REPO, visibility=None)),
        ]:
            get = Mock(side_effect=[[listed], detail, tree()])
            result = audit.report(get)
            self.assertEqual(self.read_json(result)["repositories"], [])
            self.assertNotIn(listed["name"], audit.markdown(result))
            self.assertNotIn("allow_merge_commit", audit.markdown(result))
        get = Mock(side_effect=[{"login": "Yolgie"}, [private], private, tree()])
        self.assertIn(
            "confidential", audit.markdown(audit.report(get, show_private=True))
        )

    def test_missing_audit_token_never_falls_back_to_job_token(self):
        with (
            patch.dict(os.environ, {"GH_TOKEN": "job"}, clear=True),
            patch("sys.argv", ["audit", "--show-private"]),
            patch("compliance.github") as api,
            redirect_stderr(StringIO()),
            self.assertRaises(SystemExit),
        ):
            audit.main()
        api.assert_not_called()

    def run_action(self, destination, **overrides):
        private = dict(REPO, name="confidential", private=True, visibility="private")
        audit_get = Mock(side_effect=[{"login": "Yolgie"}, [private], private, tree()])
        clients = {"job": destination, "audit": audit_get}
        output = StringIO()
        with TemporaryDirectory() as work:
            summary = Path(work) / "summary.md"
            summary.touch()
            path = Path(work) / "report.json"
            env = {
                "GITHUB_ACTIONS": "true",
                "GITHUB_REPOSITORY": "Yolgie/example",
                "GITHUB_REPOSITORY_ID": "2",
                "GITHUB_EVENT_NAME": "workflow_dispatch",
                "GITHUB_REF": "refs/heads/main",
                "GITHUB_STEP_SUMMARY": str(summary),
                "GH_TOKEN": "job",
                "COMPLIANCE_TOKEN": "audit",
                **overrides,
            }
            with (
                patch.dict(os.environ, env, clear=True),
                patch(
                    "sys.argv", ["audit", "--show-private", "--json-output", str(path)]
                ),
                patch("compliance.github", side_effect=clients.__getitem__),
                redirect_stderr(output),
                redirect_stdout(output),
            ):
                code = audit.main()
            self.assertNotIn("confidential", output.getvalue())
            if code:
                self.assertFalse(path.exists())
            else:
                data = json.loads(path.read_text())
                self.assertTrue(data["show_private"])
                self.assertEqual(data["repositories"][0]["name"], "confidential")
                self.assertEqual(path.stat().st_mode & 0o077, 0)
            return code, summary.read_text(), audit_get

    def test_private_action_writes_summary_and_json_without_logging(self):
        destination = Mock(return_value=DESTINATION)
        code, summary, requests = self.run_action(destination)
        self.assertEqual(code, 0)
        self.assertIn("confidential", summary)
        self.assertEqual(requests.call_args_list[0].args, ("/user",))
        destination.assert_called_with("/repos/Yolgie/example")

    def test_unverified_actions_stop_before_inventory(self):
        valid = DESTINATION
        for repo, env in [
            (dict(valid, private=False, visibility="public"), {}),
            (dict(valid, visibility=None), {}),
            (dict(valid, id=3), {}),
            (valid, {"GITHUB_EVENT_NAME": "pull_request"}),
            (valid, {"GITHUB_REF": "refs/heads/feature"}),
            (valid, {"GITHUB_REPOSITORY": "other/example"}),
        ]:
            with self.subTest(repo=repo, env=env):
                code, summary, requests = self.run_action(
                    Mock(return_value=repo), **env
                )
                self.assertEqual((code, summary), (1, ""))
                requests.assert_not_called()

    def test_visibility_change_discards_report(self):
        repo = DESTINATION
        get = Mock(side_effect=[repo, dict(repo, private=False, visibility="public")])
        code, summary, requests = self.run_action(get)
        self.assertTrue(requests.called)
        self.assertEqual((code, summary), (1, ""))

    def test_failure_does_not_log_private_url(self):
        error = HTTPError("confidential", 401, "confidential", {}, None)
        output = StringIO()
        with (
            patch.dict(os.environ, {"GH_TOKEN": "fake"}, clear=True),
            patch("sys.argv", ["audit"]),
            patch("compliance.github", return_value=Mock(side_effect=error)),
            redirect_stderr(output),
            redirect_stdout(output),
        ):
            self.assertEqual(audit.main(), 1)
        self.assertNotIn("confidential", output.getvalue())
        self.assertIn("incomplete", output.getvalue())
        self.assertTrue(error.closed)


if __name__ == "__main__":
    unittest.main()
