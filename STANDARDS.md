# Repository standards

These standards govern repositories owned by Yolgie, including this repository.
They favor secure defaults, small maintainable projects, automation, and visible
deviations over unnecessary merge restrictions.

## 1. Scope and interpretation

MUST is a requirement, SHOULD a recommendation, and MAY an option. Applicability
and enforcement are independent of obligation. An advisory MUST can be
noncompliant without blocking a merge. Use the statuses compliant, noncompliant,
not applicable, unknown, and unsupported; never interpret missing data as
success.

For public and private repositories owned by Yolgie, including this repository,
apply the first matching rule before making any change:

1. Always exclude archived repositories.
2. Exclude any repository with the GitHub topic `policy-exempt`, even if it also
   has `policy-opt-in`.
3. Manage a fork only if it has the GitHub topic `policy-opt-in`. For example,
   add `policy-opt-in` to
   [Yolgie/SLI-Writer](https://github.com/Yolgie/SLI-Writer) to manage that fork
   independently of its upstream repository.
4. Manage all other repositories by default.

Removing `policy-opt-in` from a fork stops automatic management. Removing
`policy-exempt` resumes management only if the repository otherwise qualifies.
Leaving management does not undo previously applied settings.

Individual exceptions belong in central configuration with a reason and,
optionally, an expiry. Respect GitHub plan and API limitations and report
unsupported checks. Never publish private information or sensitive findings from
private repositories.

## 2. Repository settings

| Requirement                                                                           | Obligation | Enforcement    |
| ------------------------------------------------------------------------------------- | ---------- | -------------- |
| Default branch is `main` for new repositories; migrate existing branches deliberately | MUST       | Advisory       |
| Squash and rebase enabled; merge commits disabled                                     | MUST       | GitHub setting |
| Squash is the preferred method, including automated merges                            | SHOULD     | Advisory       |
| Linear default-branch history, no force pushes or deletion                            | MUST       | Blocking       |
| Changes enter default branch through PRs; no routine bypass                           | MUST       | Blocking       |
| Required CI checks and up-to-date branch before merge                                 | MUST       | Blocking       |
| Resolve review conversations before merging                                           | MUST       | Blocking       |
| Zero required independent approvals for single-maintainer repositories                | MUST       | GitHub setting |
| Enable auto-merge and delete merged head branches                                     | MUST       | GitHub setting |
| Enable issues; disable unused wiki and discussions                                    | SHOULD     | Advisory       |
| Meaningful description and relevant topics                                            | MUST       | Advisory       |
| Homepage points to live GitHub Pages site when deployed; otherwise set where relevant | MUST       | Advisory       |
| Signed commits                                                                        | SHOULD     | Advisory       |

Prefer rulesets where supported. Retain owner-controlled emergency recovery, but
never let routine bots bypass protections. Do not install required checks until
a functioning workflow supplies them. A branch rename, destructive change, or
weakening of an existing protection requires explicit review.

## 3. Dependency management

Enable Dependabot for all applicable ecosystems (including GitHub Actions),
security alerts, and security updates where supported. Run version checks daily.
Commit appropriate lockfiles. Group packages that must move together. Check
embedded libraries against upstream releases and show the result in CI and a
README badge.

| Update type                          |    Release cooldown | Ordinary dependencies | GitHub Actions dependencies           |
| ------------------------------------ | ------------------: | --------------------- | ------------------------------------- |
| Verified security update             |                None | Auto-merge            | Auto-merge, except privileged actions |
| Stable patch                         |              2 days | Auto-merge            | Auto-merge                            |
| Stable minor                         |              3 days | Manual                | Auto-merge                            |
| Major                                |              7 days | Manual                | Manual                                |
| Pre-1.0 or prerelease version update | Applicable cooldown | Manual                | Manual                                |
| Unknown or ambiguous classification  | Applicable cooldown | Manual                | Manual                                |

All automatic merges require successful CI on the exact current PR head and
satisfaction of branch protection. Verified security updates may bypass the
ordinary version classification restrictions, but never the privileged-action
restriction or required CI. A grouped update is eligible only when every change
is eligible. Privileged actions (repository administration, credential access,
write tokens, deployment/publishing and comparable sensitive operations) require
manual review, even for security fixes. When in doubt, leave the PR for review.

Prefer native Dependabot cooldowns. Desired settings where supported:

```yaml
schedule:
  interval: daily
cooldown:
  default-days: 3
  semver-patch-days: 2
  semver-minor-days: 3
  semver-major-days: 7
```

Where an ecosystem cannot express distinct cooldowns, use a supported three-day
default and report the limitation; do not claim exact 2/3/7-day compliance.
Security updates are exempt from the native cooldown. Daily scheduling may delay
PR creation beyond the minimum release age.

Verify the bot identity, trusted update metadata, permitted file changes, actual
old/new versions and every grouped dependency. Do not trust PR titles or labels
alone. Fail closed if eligibility or CI cannot be verified. Use squash merges;
no protection bypass. Ensure post-merge CI, CodeQL and deployments run as
intended even when merges are performed by automation. Set a Conventional
Commits-compatible Dependabot commit prefix.

## 4. CI and quality gates

Use one stable aggregate required check named `quality-gate` for applicable
blocking checks. It must distinguish intentional non-applicability from
unexpected skips, cancellations or failures. Required workflows must report on
all relevant PRs, including documentation-only PRs. Register the real check
context emitted by GitHub.

| Check                                                      | Obligation when applicable              | Enforcement |
| ---------------------------------------------------------- | --------------------------------------- | ----------- |
| Build                                                      | MUST                                    | Blocking    |
| Unit, integration and end-to-end tests                     | MUST                                    | Blocking    |
| Lint errors and type errors                                | MUST                                    | Blocking    |
| Valid workflow configuration (e.g. actionlint)             | MUST                                    | Blocking    |
| Conventional Commits PR title                              | MUST                                    | Blocking    |
| Formatting                                                 | MUST                                    | Advisory    |
| Coverage measurement                                       | MUST                                    | Advisory    |
| No coverage regressions; at least 80% coverage of new code | SHOULD                                  | Advisory    |
| CodeQL and Sonar quality analysis                          | MUST where supported and appropriate    | Advisory    |
| Dependency review and security findings                    | MUST where available                    | Advisory    |
| OpenSSF Scorecard                                          | MUST for applicable public repositories | Advisory    |
| Dependency freshness and documentation compliance          | MUST where applicable                   | Advisory    |

Advisory findings must remain visible as findings or failed advisory checks,
rather than being hidden to make CI green. Security-sensitive projects may
explicitly promote checks to blocking. Measure Scorecard regularly, publish its
result where appropriate, investigate weaknesses, and improve over time; no
minimum aggregate score. Coverage targets are not a reason to block merges or
weaken tests.

### Linting and formatting

Every managed repository MUST run linting in CI on every pull request and on
pushes to the default branch, including documentation-only changes. Cover all
maintained languages and file types present, including Markdown, build scripts
and workflow files. Apply all relevant checks in mixed-language repositories.
When adding a language, include its lint checks in the same change.

Use these defaults or equivalent tools that fit the project’s toolchain.

| Files                     | Lint                    | Format                    |
| ------------------------- | ----------------------- | ------------------------- |
| Markdown                  | All default rumdl rules | rumdl with aligned tables |
| Kotlin and Kotlin scripts | detekt                  | ktlint                    |
| Rust                      | Clippy                  | rustfmt                   |
| JavaScript and TypeScript | ESLint                  | Prettier                  |
| Python                    | Ruff                    | Ruff format               |
| GitHub Actions            | actionlint              | Project YAML style        |

For Markdown, enable all default rumdl rules plus MD060. Check cell counts
(MD056). Require outer pipes (MD055), blank lines around tables (MD058) and
aligned columns (MD060, `aligned`). Trim trailing spaces while preserving hard
breaks (MD009), collapse repeated blank lines (MD012) and end files with a
single newline (MD047).

Lint errors MUST fail `quality-gate`. Report formatting differences separately
as advisory findings. Document the commands and tool versions so contributors
and agents can reproduce CI locally without Git hooks. Document narrow
exclusions for generated or vendored files.

### Workflow naming

Use lowercase kebab-case `.yml` filenames, consistent display names, and
lowercase kebab-case job IDs. Use the following names when applicable:

| Filename                     | Display name             |
| ---------------------------- | ------------------------ |
| `ci.yml`                     | CI                       |
| `codeql.yml`                 | CodeQL                   |
| `sonar.yml`                  | SonarQube                |
| `scorecard.yml`              | OpenSSF Scorecard        |
| `deploy.yml`                 | Deploy                   |
| `release.yml`                | Release                  |
| `dependabot-automerge.yml`   | Dependabot Auto-Merge    |
| `dependency-review.yml`      | Dependency Review        |
| `scheduled-tests.yml`        | Scheduled Tests          |
| `compliance.yml`             | Repository Compliance    |
| `sync-settings.yml`          | Repository Settings Sync |
| `freshness-<dependency>.yml` | Freshness – <dependency> |

Reusable workflows use the `reusable-` prefix. Standard CI job IDs are `build`,
`lint`, `format`, `typecheck`, `unit-tests`, `integration-tests`, `e2e-tests`,
and `quality-gate`, as applicable. GitHub-managed workflow names are exempt
where they cannot be configured. Migrate workflow names, required check contexts
and badges together without introducing a merge deadlock.

## 5. Security and supply chain

- Pin external actions and reusable workflows to a full commit SHA with a
  human-readable version comment where available. Keep both updated.
- Default workflow token permissions to read-only (or none); grant only needed
  permissions per job. Prefer narrowly scoped GitHub App credentials for
  administrative automation. Never execute untrusted PR code in a privileged
  context.
- Enable secret scanning and push protection where available. Never commit
  credentials. Protect admin automation and avoid logging secrets.
- For containers, pin base dependencies appropriately and scan images. SBOMs and
  build provenance are recommended for distributed artifacts.
- Maintain a threat model for security-sensitive applications. A central
  security policy provides a reporting path.

## 6. Documentation and metadata

Every managed repository MUST have a meaningful README, explicit appropriate
license, relevant description and topics, and an AGENTS.md referencing these
central standards. Do not silently relicense projects. Preserve third-party
licensing and credits. Private repositories need an explicit appropriate
licensing/rights statement, not an automatic open-source grant.

README content, where applicable: purpose, status badges, live application or
artifact links, features, usage and installation, local development and tests,
deployment, license and third-party credits. Screenshots are encouraged when
useful. Standard badges: CI/build, CodeQL, Sonar quality gate and coverage,
OpenSSF Scorecard, deployment, license and project-specific checks such as
embedded dependency freshness. Each status badge links to its source and
reflects the intended branch/check. Do not add misleading badges for unsupported
services.

Shared CONTRIBUTING.md, SECURITY.md and CODE_OF_CONDUCT.md may be inherited
where GitHub supports inheritance. ROADMAP.md is recommended; CHANGELOG.md for
versioned releases; architecture documentation when warranted. Source
repositories should use .editorconfig, .gitattributes and suitable .gitignore
files; .editorconfig and .gitattributes are required for source repositories.

## 7. Development and agent practices

Prefer mise to define toolchain versions and tasks; document justified
ecosystem-specific alternatives. Use `mise install` and `mise run build`,
`test`, `lint`, `format`, `check` where applicable. `check` runs local
verification and distinguishes advisory results from blocking failures. CI
should reuse the same tasks where practical.

Use Conventional Commits for PR titles and squash commit messages; individual
commits need not follow this convention. Rebase is allowed; do not impose an
all-commits title rule. PRs describe the change, rationale and verification.
Include regression tests for bug fixes and tests/documentation for new features.
Keep unrelated refactoring separate. Justify new dependencies and favor
established solutions. Never weaken tests merely to pass CI; changing security
policy or disabling gates requires explicit approval.

Project AGENTS.md must tell agents to retrieve and follow these central
standards, account for repository-specific exceptions, and run applicable
verification. If central instructions cannot be retrieved, report that rather
than assuming compliance.

## 8. Builds and deployment

Document reproducible builds, toolchain versions and the local verification
entry point. Automate deployments from protected branches or approved releases
after successful blocking checks. Trace artifacts to source commits; avoid
manual production builds. Set the homepage to the live Pages URL for Pages
projects.

## 9. Applicability profiles

The `base` profile applies to every managed repository. Combine it with the
relevant profiles for the project, including `markdown`, `javascript`,
`typescript`, `kotlin`, `rust`, `python`, `static-web`, `container`,
`github-pages`, `library`, `security-sensitive` and `vendored-dependencies`.
Infer applicable checks from repository content and declared project settings.
Allow central overrides.

Apply [linting and formatting](#linting-and-formatting) across profiles.
TypeScript adds type checks. Rust uses Cargo tests, Clippy and rustfmt. Static
websites use relevant validation and browser smoke tests. Containers use build
and scan checks. Libraries use API docs and releases. Security-sensitive
projects require threat models. Vendored dependencies require freshness checks.

## 10. Synchronization and rollout

The desired state is central. Automatically correct safe settings drift and open
PRs for file changes. Do not overwrite unmanaged configuration, delete files,
change licensing, or weaken protections silently. Report missing descriptions,
missing topics and quality findings for human correction. Topic synchronization
must never add or remove `policy-opt-in` or `policy-exempt`. Every change must
be auditable and idempotent. Validate a dry run and review the initial rollout
before enabling write automation. Respect stronger existing protections and
report conflicts. Use least privilege, recheck scope before applying, and never
leak private repository information in public reports.

Implementation should evaluate Bulk GitHub Repo Settings Sync before building
custom synchronization. Review its source and permissions, pin it to a reviewed
commit, and keep privileged updates manual. Implement reusable CI, Dependabot
merge logic and Scorecard workflows separately. Monitoring and historical
statistics are out of scope for this initial policy.

References:
[Dependabot options](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference),
[GitHub rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/managing-rulesets-for-a-repository),
[OpenSSF Scorecard](https://github.com/ossf/scorecard),
[Bulk Settings Sync](https://github.com/joshjohanning/bulk-github-repo-settings-sync-action),
[mise](https://mise.jdx.dev/),
[Conventional Commits](https://www.conventionalcommits.org/).
