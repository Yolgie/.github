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
    def test_scope_precedence(self):
        opt_in = ["policy-opt-in"]
        exempt = ["policy-exempt"]
        for fork, archived, topics, expected in [
            (False, False, [], None),
            (False, False, exempt, "policy-exempt"),
            (True, False, [], "fork without policy-opt-in"),
            (True, False, opt_in, None),
            (True, False, opt_in + exempt, "policy-exempt"),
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
        self.assertIn("Excluded (archived)", audit.report(get))
        self.assertEqual(get.call_count, 2)

    def test_differences_and_missing_data(self):
        repo = dict(REPO, allow_merge_commit=True, allow_auto_merge=None, topics=[])
        del repo["has_issues"]
        changes, unknown = audit.check_settings(repo)
        self.assertEqual(changes, ["allow_merge_commit → false", "missing topics"])
        self.assertEqual(unknown, ["allow_auto_merge", "has_issues"])

    def test_root_files(self):
        self.assertEqual(
            audit.missing_files(tree("Readme.rst", "LICENSE.txt")), ["AGENTS.md"]
        )
        self.assertEqual(
            audit.missing_files(tree("README", "LICENSE", "AGENTS.md")), []
        )
        self.assertIn("README", audit.missing_files(tree("README-backup.md")))

    def test_public_report(self):
        repo = dict(REPO, has_issues=False, default_branch="release/stable")
        get = Mock(side_effect=[[repo], repo, tree("README.md", "LICENSE")])
        summary = audit.report(get)
        self.assertIn("has_issues → true", summary)
        self.assertIn("review default branch", summary)
        self.assertIn("| AGENTS.md | none |", summary)
        get.assert_called_with("/repos/Yolgie/sample/git/trees/release%2Fstable")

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
            self.assertIn("| unknown |", audit.report(get))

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
            self.assertNotIn(listed["name"], result)
            self.assertNotIn("allow_merge_commit", result)
        get = Mock(side_effect=[{"login": "Yolgie"}, [private], private, tree()])
        self.assertIn("confidential", audit.report(get, show_private=True))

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
                patch("sys.argv", ["audit", "--show-private"]),
                patch("compliance.github", side_effect=clients.__getitem__),
                redirect_stderr(output),
                redirect_stdout(output),
            ):
                code = audit.main()
            self.assertNotIn("confidential", output.getvalue())
            return code, summary.read_text(), audit_get

    def test_private_action_only_writes_summary(self):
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


if __name__ == "__main__":
    unittest.main()
