# Yolgie repository standards

[![CI](https://github.com/Yolgie/.github/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Yolgie/.github/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

This repository defines [shared repository standards](STANDARDS.md) and
[agent instructions](AGENTS.md) for Yolgie's repositories.

## Linting and formatting

This repository runs [rumdl](https://rumdl.dev/) through
[pre-commit](https://pre-commit.com/) so local commits and CI use the same
version. The [configuration](.rumdl.toml) keeps all default rules and adds
one opt-in rule, MD060, to align Markdown tables. The formatter wraps prose
at 80 columns, preserves Markdown hard breaks and keeps tables intact.

### Local setup

Install pre-commit once with `pipx install pre-commit==4.7.0`. Run
`pre-commit install --install-hooks` in each clone to set up the Git hook.
It checks staged Markdown files on commit. If it makes fixes, review and
stage them before committing again. Resolve extra cells manually to avoid
losing content.

To check and fix all tracked Markdown files, run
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

### CI

CI runs on pull requests and pushes to `main`. Both hooks use `.rumdl.toml`.
Markdown lint errors and invalid GitHub Actions workflows fail `quality-gate`.
Undefined reference labels and incorrect table cell counts are errors.
The lint job also reports warnings. The advisory formatting job shows a diff
for fixes that `rumdl fmt` can apply.
