# Agent instructions

These instructions are the shared AGENTS.md building block for managed
repositories. Follow the
[central repository standards](https://github.com/Yolgie/.github/blob/main/STANDARDS.md)
and applicable repository-specific instructions and exceptions. If central
instructions cannot be retrieved, report that rather than assuming compliance.

## Mandatory delivery workflow

Unless explicitly instructed otherwise:

- All repository modifications MUST be delivered through a GitHub pull request.
- Never commit directly to the default branch.
- Create a dedicated branch, implement the changes, run the relevant tests and
  quality checks, commit, push, and open a pull request.
- When working on an existing pull request, update that pull request instead of
  creating a new one.
- Use the GitHub connector to publish changes and create pull requests whenever
  direct Git operations are unavailable and the connector is available.
- Do not leave changes solely in the execution environment, even if they are
  committed locally.
- Creating a pull request does not require additional confirmation.
- Once the work is complete and ready for the user's review, open the pull
  request in GitHub's **Ready for review** state or move an existing draft
  to that state without waiting for confirmation.
- Never merge a pull request without explicit authorization.

### Commit hygiene

- Every pull request MUST contain exactly one commit when published or updated.
  Intermediate local commits are permitted but MUST be squashed before
  publishing.
- Use a meaningful Conventional Commit message describing the overall purpose
  and net result of the pull request, rather than individual implementation
  steps.
- When updating an existing pull request, amend or squash the changes into its
  existing commit. Use `--force-with-lease` when necessary on the pull request
  branch only; never overwrite unrelated or concurrent changes. If rewriting
  safely is not possible, report the blocker.
- The pull request title MUST follow the Conventional Commits specification.

### Linting and formatting

- Identify all maintained languages and file types in the repository. Check that
  CI covers each one under the
  [shared linting standards](https://github.com/Yolgie/.github/blob/main/STANDARDS.md#linting-and-formatting),
  including Markdown in documentation-only changes. Add corresponding CI checks
  when introducing a language.
- Before publishing, run the repository's documented lint and formatting checks
  even if no Git hook is installed. For Markdown, verify that table columns
  align and each row has the expected number of cells.
- Review automatic fixes, stage only intended changes and rerun the checks. Fix
  lint errors introduced by the change. Report missing CI coverage, checks you
  could not run and any remaining findings.

### Documentation hygiene

- Evaluate changes against the pull request's base branch, not against
  intermediate implementation states.
- Documentation, changelogs, commit messages, and pull request descriptions MUST
  describe the final, net result of the changes.
- Do not document temporary implementation decisions, intermediate bugs, or
  corrections to problems introduced and resolved within the same pull request.
- Remove obsolete documentation, comments, and workarounds introduced during
  development that are no longer relevant to the final implementation.
- The resulting changes should read as one intentional, coherent modification,
  not a chronological record of the development process.
- Preserve relevant architectural decisions, rationale, and known limitations
  where they provide lasting value.

### Definition of done

A modification task is only considered complete when:

- Relevant tests and quality checks have been executed.
- The changes are published in a GitHub pull request marked ready for review,
  unless the user explicitly requested that it remain a draft.
- The pull request contains exactly one commit with a meaningful Conventional
  Commit message.
- Documentation accurately reflects the final implementation.
- The pull request URL and verification results are included in the final
  response.

If publishing fails or any requirement cannot be fulfilled, explicitly report
the blocker and mark the task as incomplete. Do not claim that checks passed if
they were not run.

Read-only analysis and research tasks are exempt from the delivery workflow.
