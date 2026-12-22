# Yolgie repository standards

[![CI](https://github.com/Yolgie/.github/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Yolgie/.github/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

This repository defines [shared repository standards](STANDARDS.md) and
[agent instructions](AGENTS.md) for Yolgie's repositories.

**Current stage — read-only audit.** Run the audit to see which repositories are
in scope and which settings or files need attention. It makes no changes. This
repository runs its own CI. Other projects still need their own workflows and
agent instructions.

<!-- ai-disclosure:start -->

## How I use AI

I use AI when working on my projects.

I’ve been a software engineer for over 25 years and my way of work is deeply
connected to my experience. I have always put a high value on readability &
maintainability. This makes me value tests & CI and documentation very highly,
but I also still review all changes and read nearly all code myself. I make the
design and architecture decisions and try my best to thread the needle between
not reinventing the square wheel all the time and not overengineering too much.

<!-- ai-disclosure:end -->

The [README template](templates/readme/ai-disclosure.md) contains this section
for reuse in other projects. The
[research and examples](docs/ai-disclosure-research/README.md) compare how
maintainers describe AI assistance, code review and testing.

## Roadmap

| Stage                       | Status   | Outcome                                                                                                                                                                                  |
| --------------------------- | -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1. Repository standards     | Complete | [Shared rules](STANDARDS.md) define scope, exceptions and linting for every maintained language.                                                                                         |
| 2. Agent instructions       | Complete | [Shared instructions](AGENTS.md) define the pull request workflow.                                                                                                                       |
| 3. Compliance audit         | Current  | Run the [audit](compliance.py) privately and review the baseline before enabling writes.                                                                                                 |
| 4. Settings synchronization | Next     | Evaluate [Bulk GitHub Repo Settings Sync](https://github.com/joshjohanning/bulk-github-repo-settings-sync-action), review its permissions and preview proposed changes on a small pilot. |
| 5. Agent rollout            | Planned  | Open PRs to integrate the shared instructions while preserving each project's local guidance.                                                                                            |
| 6. Reusable automation      | Planned  | Roll out CI, Dependabot update rules, auto-merge safeguards and OpenSSF Scorecard in separate PRs.                                                                                       |
| 7. Gradual enforcement      | Planned  | Verify checks on pilot repositories, review exceptions and expand in batches. Require checks only after they run reliably.                                                               |

## Which repositories are included?

Public and private repositories owned by Yolgie are in scope by default.
Archived repositories are always excluded. Use `policy-opt-out` to exclude a
repository.

Forks are excluded by default. To include a fork such as
[SLI-Writer](https://github.com/Yolgie/SLI-Writer), add `policy-opt-in` to the
fork. `policy-opt-out` overrides `policy-opt-in`. See the
[scope rules](STANDARDS.md#1-scope-and-interpretation) for details.

## Read-only audit

This public repository hosts the code and offline tests. Each manual run in a
separate private repository uses `compliance.py` from this repository's `main`
branch. Review changes carefully before merging because the script receives
the read-only audit token. Keep audit tokens, Markdown summaries and JSON
reports out of this repository, including its issues, pull requests and
workflow logs.

The report shows **Last push (UTC)** for each repository, newest first.
GitHub's `pushed_at` covers pushes to any branch, including automated pushes.
Use `--sort oldest` to find inactive projects or `--sort name` for A–Z.
Both date orders put unknown times last and break ties by repository name.

The list below the table groups excluded repositories alphabetically by
reason, with names sorted A–Z in each group. Repositories with unknown
scope stay in the table for review.

Review exclusions first, then investigate unknowns and differences. A
successful run means the audit completed. It does not certify compliance.

The [audit](compliance.py) checks merge methods, auto-merge, branch deletion
after merge, issues, the default branch, descriptions and topics. It looks for a
README, license and `AGENTS.md` at the root of the default branch. Review
alternative file locations, rights statements and existing branch names manually
before acting.

A missing setting or an unreadable file listing is **unknown**. Branch
protections, CI results, dependency policy and file contents are **unsupported**
in this baseline. Repositories invisible to the credential cannot be reported.

### Local use

For a public-only inventory, supply `GH_TOKEN` locally and run
`python3 compliance.py`. For private coverage, use a fine-grained
`COMPLIANCE_TOKEN` owned by Yolgie with read-only **Metadata** and **Contents**
access to the selected repositories. Supply it through a local secret manager
and run `python3 compliance.py --show-private` in a private terminal.

In GitHub Actions the audit requires a manual run on `main` in a private
repository owned by Yolgie. It checks the destination with the job token
and writes directly to the job summary. The private workflow supplies the
separate audit token only to the reporting step.

### Machine-readable report

Add `--json-output PATH` to write the same audit to a new file outside the
checkout. Keep the file private. The audit refuses to overwrite a file and
still produces Markdown on a successful run. Both formats use one set of API
requests and the same visibility filters.

JSON schema version 1 includes `schema_version`, `generated_at` (UTC), `owner`,
`show_private`, `sort` and `unsupported_checks`. The `show_private` flag records
the requested coverage. The token determines which repositories are visible.

- `repositories` follows the table order. Each entry has a `name`, a UTC
  `pushed_at` timestamp or `null`, and a `scope` of `managed` or `unknown`.
- `settings` lists boolean `differences` with `actual` and `expected` values,
  `missing_metadata`, the `review_default_branch` flag and `unknown` keys.
  The entire field is `null` when scope is unknown.
- When `files_status` is `checked`, `missing_files` lists the missing root
  files. An empty array means all were present. For `unknown`, `unsupported`
  or `not_checked`, the list is `null`.
- `excluded` maps each exclusion reason to its sorted list of repository names.

## Linting and formatting

This repository runs [rumdl](https://rumdl.dev/) 0.4.2 and
[Ruff](https://docs.astral.sh/ruff/) 0.17.8 through
[pre-commit](https://pre-commit.com/) so local commits and CI use the same
versions. Both Markdown hooks use the [configuration](.rumdl.toml) that keeps
all default rules and adds one opt-in rule, MD060, to align Markdown tables. The
formatter wraps prose at 80 columns, preserves Markdown hard breaks and keeps
tables intact.

The Python hooks run `ruff check` and `ruff format` on the audit script and its
tests. The [hook configuration](.pre-commit-config.yaml) pins both tools.

### Local setup

Install pre-commit once with `pipx install pre-commit==4.7.0`. Run
`pre-commit install --install-hooks` in each clone to set up the Git hook. It
checks staged Markdown and Python files on commit. If it makes fixes, review and
stage them before committing again. Resolve extra cells manually to avoid losing
content.

To check and fix all tracked Markdown and Python files, run
`pre-commit run --all-files`.

A fresh Codex checkout has no installed hook. With
[uv](https://docs.astral.sh/uv/), run the check directly. The two exports
keep the tool data and cache writable when the home directory is read-only.

```sh
export XDG_CACHE_HOME="$(git rev-parse --absolute-git-dir)/cache"
export XDG_DATA_HOME="$(git rev-parse --absolute-git-dir)/data"
uvx pre-commit@4.7.0 run --all-files
```

The first run needs package access. Run the command again after fixes to verify
a clean result. To validate workflow files locally, run
[`actionlint`](https://github.com/rhysd/actionlint) v1.7.12 from the repository
root.

Run the audit tests with Python 3.12. They use standard library fixtures and
need no GitHub credentials.

```sh
python3 -m unittest discover -s tests
```

### CI

CI runs on every pull request and on pushes to `main`, including
documentation-only changes. The `quality-gate` job requires both lint and unit
tests to pass. Markdown lint errors, undefined reference labels, incorrect table
cell counts, invalid workflows and Python lint errors block the gate.

The lint job also reports warnings. A separate advisory job shows formatting
changes from `rumdl fmt` and `ruff format`. Only the manual audit uses
repository credentials to inspect other projects.
