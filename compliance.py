"""Read-only baseline for Yolgie's repositories. Never output raw API data."""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, Request, build_opener

OWNER = "Yolgie"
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
    if "policy-exempt" in topics:
        return "policy-exempt"
    if repo.get("archived") is not False or type(repo.get("fork")) is not bool:
        return "unknown scope"
    if repo["fork"] and "policy-opt-in" not in topics:
        return "fork without policy-opt-in"
    return None


def check_settings(repo):
    differences, unknown = [], []
    for key, expected in SETTINGS.items():
        if type(repo.get(key)) is not bool:
            unknown.append(key)
        elif repo[key] != expected:
            differences.append(f"{key} → {str(expected).lower()}")
    for key in ("description", "topics", "default_branch"):
        if key not in repo:
            unknown.append(key)
        elif key == "default_branch":
            if not repo[key]:
                unknown.append(key)
            elif repo[key] != "main":
                differences.append("review default branch")
        elif not repo[key] or (key == "description" and not repo[key].strip()):
            differences.append(f"missing {key}")
    return differences, unknown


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


def inspect_repo(get, listed, show_private):
    name = listed["name"]
    if not re.fullmatch(r"[a-zA-Z0-9_.-]+", name) or name in (".", ".."):
        raise ValueError("Invalid repository name")
    path = f"/repos/{OWNER}/{name}"
    repo = get(path)
    if repo["id"] != listed["id"] or repo["owner"]["login"].lower() != OWNER.lower():
        raise ValueError("Repository changed during audit")

    reason = exclusion(repo)
    if reason:
        result = (
            f"Excluded ({reason})" if reason != "unknown scope" else "Unknown scope"
        )
        row = f"| `{name}` | {result} | — | — |"
    else:
        differences, unknown = check_settings(repo)
        files = "unknown"
        if repo.get("default_branch"):
            branch = quote(repo["default_branch"], safe="")
            try:
                tree = get(f"{path}/git/trees/{branch}")
                if tree.get("truncated") is False:
                    files = ", ".join(missing_files(tree)) or "none"
            except HTTPError as exc:
                if exc.code not in (403, 404, 409, 451):
                    raise
                if exc.code == 451:
                    files = "unsupported"
        changes = ", ".join(differences) or "none"
        unavailable = ", ".join(unknown) or "none"
        row = f"| `{name}` | {changes} | {files} | {unavailable} |"

    if show_private or (public(listed) and public(repo)):
        return row
    return None


def report(get, show_private=False):
    lines = [
        "## Repository baseline",
        "",
        "Only repositories visible to this credential can be checked.",
        "Private reporting enabled. Verify that expected repositories appear below."
        if show_private
        else "Only confirmed public repositories are displayed.",
        "",
        "| Repository | Settings to review or exclusion | Missing root files | Unknown settings |",
        "|---|---|---|---|",
    ]
    seen = set()
    for repo in inventory(get, authenticated=show_private):
        if repo["id"] in seen:
            continue
        seen.add(repo["id"])
        row = inspect_repo(get, repo, show_private)
        if row:
            lines.append(row)
    if not seen:
        raise ValueError("Empty inventory")
    lines.extend(
        [
            "",
            "This baseline does not evaluate branch rules, CI results, dependency policy or file contents.",
        ]
    )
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
    args = parser.parse_args()
    actions = bool(os.environ.get("GITHUB_ACTIONS"))
    key = "COMPLIANCE_TOKEN" if args.show_private else "GH_TOKEN"
    token = os.environ.get(key)
    if not token:
        parser.error(f"{key} is required")
    try:
        if actions:
            check_destination()
        summary = report(github(token), show_private=args.show_private)
        if actions:
            check_destination()
            with Path(os.environ["GITHUB_STEP_SUMMARY"]).open(
                "a", encoding="utf-8"
            ) as output:
                print(summary, file=output)
        else:
            print(summary)
    except (OSError, URLError, ValueError, KeyError, TypeError):
        # HTTP exceptions can include private names and API response details.
        print(
            "Audit incomplete. Check the private destination, token access and API limits.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
