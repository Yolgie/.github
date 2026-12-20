# Settings synchronization pilot

The [repository standards](STANDARDS.md#10-synchronization-and-rollout) call
for a small dry run before enabling writes. The audit remains read-only. Keep
the pilot list, results and any credentials private.

## What to preview

Use an explicit list of repositories. Check ownership, identity, archive status,
fork status and topics against the
[scope rules](STANDARDS.md#1-scope-and-interpretation) before each preview and
again before any future change. Stop on unknown scope, missing settings, changed
eligibility or conflicts with stronger rules.

| Action input             | Target  |
| ------------------------ | ------- |
| `allow-squash-merge`     | `true`  |
| `allow-rebase-merge`     | `true`  |
| `allow-merge-commit`     | `false` |
| `allow-auto-merge`       | `true`  |
| `delete-branch-on-merge` | `true`  |

Enabling auto-merge makes it available for eligible pull requests. It does
not require checks or enable merging on individual PRs. Review branch
protections and required checks separately. Confirm feature availability for
each repository before applying changes.

## Action review

[Bulk GitHub Repository Settings Sync v2.17.1](https://github.com/joshjohanning/bulk-github-repo-settings-sync-action/tree/e5462fb55308a55e0ae26ef52473a5ae209a9dd3)
supports all five inputs. Use only the reviewed revision for this pilot.

- The
  [action manifest](https://github.com/joshjohanning/bulk-github-repo-settings-sync-action/blob/e5462fb55308a55e0ae26ef52473a5ae209a9dd3/action.yml#L212-L219)
  defaults to applying changes. Set `dry-run: true` explicitly. Keep the preview
  manual and private because logs and outputs identify repositories.
- The
  [settings code](https://github.com/joshjohanning/bulk-github-repo-settings-sync-action/blob/e5462fb55308a55e0ae26ef52473a5ae209a9dd3/src/index.js#L1465-L1594)
  skips archived repositories and guards the update call in dry-run mode. It
  does not enforce our opt-in and opt-out rules. Avoid `repositories: all`. Omit
  topic sync because it replaces topics. Leave files, rulesets and unrelated
  inputs unset. This release has no Issues toggle.
- The action checks for a group of unavailable fields. A single missing
  field can still appear as a difference. Verify every requested setting
  is a boolean before relying on the preview. If a change is needed, the
  update request includes all configured fields.

## Permissions and validation

GitHub's
[repository endpoint](https://docs.github.com/en/rest/repos/repos#get-a-repository)
requires Contents read and write access to expose merge settings. Keep the audit
credential read-only and treat missing values as unknown. A dry run can use
saved values from an authorized read with a simulated API, avoiding a
write-capable credential in the action. The
[update endpoint](https://docs.github.com/en/rest/repos/repos#update-a-repository)
requires Administration write access. Reserve any such credential for a
separately reviewed, narrowly scoped apply workflow.

The offline check ran the published Node bundle with a placeholder token,
network access blocked and simulated repository responses. It verified that
the action reported differences, proposed no changes for matching values and
failed when all merge fields were hidden. This does not test live write
permissions or plan restrictions.

Before enabling writes, review the private diff, confirm the targets are still
eligible and limit access to the approved repositories. After a change, read
back the settings and verify that another preview proposes no changes.
