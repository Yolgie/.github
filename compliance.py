"""Read-only baseline for Yolgie's repositories. Never output raw API data."""

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, Request, build_opener

OWNER = "Yolgie"
SORT_ORDERS = {
    "newest": "Most recent push first",
    "oldest": "Oldest push first",
    "name": "Repository name (A–Z)",
}
SETTINGS = {
    "allow_squash_merge": True,
    "allow_rebase_merge": True,
    "allow_merge_commit": False,
    "allow_auto_merge": True,
    "delete_branch_on_merge": True,
    "has_issues": True,
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None  # Never forward credentials or follow a transferred repository.


def github(token):
    client = build_opener(NoRedirect)

    def get(path):
        request = Request(
            "https://api.github.com" + path,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {token}",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
        with client.open(request, timeout=20) as response:
            return json.load(response)

    return get


def inventory(get, authenticated):
    if authenticated:
        if get("/user")["login"].lower() != OWNER.lower():
            raise ValueError("Unexpected token owner")
        endpoint = "/user/repos?affiliation=owner&visibility=all"
    else:
        endpoint = f"/users/{OWNER}/repos?type=owner"
    page = 1
    while True:
        batch = get(f"{endpoint}&sort=full_name&per_page=100&page={page}")
        if not isinstance(batch, list):
            raise TypeError("Invalid repository list")
        for repo in batch:
            if repo["owner"]["login"].lower() == OWNER.lower():
                yield repo
        if len(batch) < 100:
            break
        page += 1


def exclusion(repo):
    if repo.get("archived") is True:
        return "archived"
    topics = repo.get("topics")
    if not isinstance(topics, list):
        return "unknown scope"
    if "policy-opt-out" in topics:
        return "policy-opt-out"
    if repo.get("archived") is not False or type(repo.get("fork")) is not bool:
        return "unknown scope"
    if repo["fork"] and "policy-opt-in" not in topics:
        return "fork without policy-opt-in"
    return None


@dataclass(frozen=True)
class SettingsReview:
    differences: dict[str, dict[str, bool]]
    missing_metadata: list[str]
    review_default_branch: bool
    unknown: list[str]

    def markdown(self):
        changes = [
            f"{key} → {str(values['expected']).lower()}"
            for key, values in self.differences.items()
        ]
        changes.extend(f"missing {key}" for key in self.missing_metadata)
        if self.review_default_branch:
            changes.append("review default branch")
        return ", ".join(changes) or "none"


def check_settings(repo):
    differences, missing, unknown = {}, [], []
    for key, expected in SETTINGS.items():
        if type(repo.get(key)) is not bool:
            unknown.append(key)
        elif repo[key] != expected:
            differences[key] = {"actual": repo[key], "expected": expected}
    for key in ("description", "topics"):
        if key not in repo:
            unknown.append(key)
        elif not repo[key] or (key == "description" and not repo[key].strip()):
            missing.append(key)
    branch = repo.get("default_branch")
    if not branch:
        unknown.append("default_branch")
    return SettingsReview(
        differences, missing, bool(branch and branch != "main"), unknown
    )


def missing_files(tree):
    files = {
        item["path"]
        for item in tree["tree"]
        if item["type"] == "blob" and item["mode"] != "120000"
    }
    missing = []
    for base in ("README", "LICENSE"):
        if not any(
            name.upper() == base or name.upper().startswith(base + ".")
            for name in files
        ):
            missing.append(base)
    if "AGENTS.md" not in files:
        missing.append("AGENTS.md")
    return missing


def public(repo):
    return repo.get("visibility") == "public" and repo.get("private") is False


def push_time(value):
    """Normalize GitHub's repository-wide pushed_at without guessing a timezone."""
    if not isinstance(value, str):
        return None
    try:
        date = datetime.fromisoformat(value)
        return date.astimezone(UTC) if date.tzinfo else None
    except (ValueError, OverflowError):
        return None


@dataclass(frozen=True)
class ExcludedRepo:
    name: str
    reason: str


@dataclass(frozen=True)
class ReportRow:
    name: str
    pushed: datetime | None
    settings: SettingsReview | None
    files_status: str = "not_checked"
    missing_files: list[str] | None = None

    def sort_key(self, order):
        name = self.name.casefold()
        if order == "name":
            return (name,)
        if self.pushed is None:
            return (True, 0, name)
        seconds = self.pushed.timestamp()
        return (False, -seconds if order == "newest" else seconds, name)

    def markdown(self):
        date = self.pushed.strftime("%Y-%m-%d %H:%M:%S") if self.pushed else "unknown"
        if self.settings is None:
            return f"| `{self.name}` | {date} | Unknown scope | — | — |"
        files = self.files_status
        if self.missing_files is not None:
            files = ", ".join(self.missing_files) or "none"
        unknown = ", ".join(self.settings.unknown) or "none"
        return f"| `{self.name}` | {date} | {self.settings.markdown()} | {files} | {unknown} |"

    def record(self):
        return {
            "name": self.name,
            "pushed_at": self.pushed.isoformat().replace("+00:00", "Z")
            if self.pushed
            else None,
            "scope": "managed" if self.settings is not None else "unknown",
            "settings": asdict(self.settings) if self.settings is not None else None,
            "files_status": self.files_status,
            "missing_files": self.missing_files,
        }


def inspect_repo(get, listed, show_private):
    name = listed["name"]
    if not re.fullmatch(r"[a-zA-Z0-9_.-]+", name) or name in (".", ".."):
        raise ValueError("Invalid repository name")
    path = f"/repos/{OWNER}/{name}"
    repo = get(path)
    if repo["id"] != listed["id"] or repo["owner"]["login"].lower() != OWNER.lower():
        raise ValueError("Repository changed during audit")

    if not show_private and not (public(listed) and public(repo)):
        return None

    pushed = push_time(repo.get("pushed_at"))
    reason = exclusion(repo)
    if reason == "unknown scope":
        return ReportRow(name, pushed, None)
    if reason:
        return ExcludedRepo(name, reason)
    settings = check_settings(repo)
    status = "unknown"
    if repo.get("default_branch"):
        branch = quote(repo["default_branch"], safe="")
        try:
            tree = get(f"{path}/git/trees/{branch}")
            if tree.get("truncated") is False:
                return ReportRow(name, pushed, settings, "checked", missing_files(tree))
        except HTTPError as exc:
            if exc.code not in (403, 404, 409, 451):
                raise
            exc.close()
            if exc.code == 451:
                status = "unsupported"
    return ReportRow(name, pushed, settings, status)


@dataclass(frozen=True)
class AuditReport:
    generated_at: datetime
    show_private: bool
    sort_by: str
    rows: list[ReportRow]
    excluded: dict[str, list[str]]

    def write_json(self, path):
        data = {
            "schema_version": 1,
            "generated_at": self.generated_at.isoformat().replace("+00:00", "Z"),
            "owner": OWNER,
            "show_private": self.show_private,
            "sort": self.sort_by,
            "repositories": [row.record() for row in self.rows],
            "excluded": self.excluded,
            "unsupported_checks": [
                "branch_rules",
                "ci_results",
                "dependency_policy",
                "file_contents",
            ],
        }
        # Refuse to overwrite existing files or follow a destination symlink.
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as output:
            json.dump(data, output, indent=2)
            output.write("\n")


def report(get, show_private=False, sort_by="newest"):
    rows = []
    excluded = {}
    seen = set()
    for repo in inventory(get, authenticated=show_private):
        if repo["id"] in seen:
            continue
        seen.add(repo["id"])
        row = inspect_repo(get, repo, show_private)
        if isinstance(row, ExcludedRepo):
            excluded.setdefault(row.reason, []).append(row.name)
        elif row is not None:
            rows.append(row)
    if not seen:
        raise ValueError("Empty inventory")
    rows.sort(key=lambda row: row.sort_key(sort_by))
    groups = {
        reason: sorted(names, key=str.casefold)
        for reason, names in sorted(excluded.items())
    }
    return AuditReport(datetime.now(UTC), show_private, sort_by, rows, groups)


def markdown(result):
    excluded = sum(len(names) for names in result.excluded.values())
    unknown = sum(row.settings is None for row in result.rows)
    managed = len(result.rows) - unknown
    total = len(result.rows) + excluded
    lines = [
        "## Repository baseline",
        "",
        f"**Repositories** · {total} total · {managed} managed · {excluded} excluded · {unknown} unknown scope",
        "",
        "Only repositories visible to this credential can be checked.",
        "Private reporting enabled. Verify that expected repositories appear below."
        if result.show_private
        else "Only confirmed public repositories are displayed.",
        "",
    ]
    if result.rows:
        lines.extend(
            [
                f"{SORT_ORDERS[result.sort_by]}.",
                "",
                "| Repository | Last push (UTC) | Settings to review | Missing root files | Unknown settings |",
                "|---|---|---|---|---|",
            ]
        )
        lines.extend(row.markdown() for row in result.rows)
    else:
        lines.append("No repositories to display in the audit table.")
    lines.extend(
        [
            "",
            "This baseline does not evaluate branch rules, CI results, dependency policy or file contents.",
        ]
    )
    if result.excluded:
        lines.extend(["", "### Excluded repositories", ""])
        for reason, names in result.excluded.items():
            lines.append(f"- **{reason} ({len(names)})**")
            lines.extend(f"  - `{name}`" for name in names)
    return "\n".join(lines)


def check_destination():
    """Check current visibility, including when a previous run is retried."""
    name = os.environ["GITHUB_REPOSITORY"]
    if (
        os.environ["GITHUB_EVENT_NAME"] != "workflow_dispatch"
        or os.environ["GITHUB_REF"] != "refs/heads/main"
        or not re.fullmatch(rf"{OWNER}/[a-zA-Z0-9_.-]+", name)
    ):
        raise ValueError("Invalid run context")
    repo = github(os.environ["GH_TOKEN"])(f"/repos/{name}")
    if (
        str(repo["id"]) != os.environ["GITHUB_REPOSITORY_ID"]
        or repo["full_name"] != name
        or repo.get("private") is not True
        or repo.get("visibility") != "private"
    ):
        raise ValueError("Unverified destination")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--show-private", action="store_true", help="Include private findings"
    )
    parser.add_argument(
        "--sort",
        choices=SORT_ORDERS,
        default="newest",
        help="Report order (default: newest push first)",
    )
    parser.add_argument(
        "--json-output", type=Path, help="Also write JSON to a new file"
    )
    args = parser.parse_args()
    actions = bool(os.environ.get("GITHUB_ACTIONS"))
    key = "COMPLIANCE_TOKEN" if args.show_private else "GH_TOKEN"
    token = os.environ.get(key)
    if not token:
        parser.error(f"{key} is required")
    try:
        if actions:
            check_destination()
        result = report(
            github(token), show_private=args.show_private, sort_by=args.sort
        )
        if actions:
            check_destination()
        if args.json_output:
            result.write_json(args.json_output)
        if actions:
            with Path(os.environ["GITHUB_STEP_SUMMARY"]).open(
                "a", encoding="utf-8"
            ) as output:
                print(markdown(result), file=output)
        else:
            print(markdown(result))
    except (OSError, URLError, ValueError, KeyError, TypeError) as exc:
        # HTTP exceptions can include private names and API response details.
        if isinstance(exc, HTTPError):
            exc.close()
        print(
            "Audit incomplete. Check the destination, token access, API limits and JSON output path.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
