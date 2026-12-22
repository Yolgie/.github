# How to disclose AI use in a software README

21 December 2026 · Research prepared with ChatGPT

The [README section template](../../templates/readme/ai-disclosure.md) contains
the wording for reuse in public projects. This study compares how other
maintainers describe AI assistance, who makes decisions and how they check
their work.

## Example wording from the study

### How I use AI

I use AI in development, sometimes for a second opinion and sometimes to write
most of a feature.

I’ve been a software engineer for over 25 years. I make the design decisions,
read nearly all the code myself, and take responsibility for what I ship. I run
automated tests in CI and document how the software works.

## Adapting the example to a project

Place the paragraph near **Development** or **Contributing**, with one sentence
that points to a check readers can run or inspect. Use the claims about CI and
documentation only where they hold. For a repository with occasional AI use,
change the first sentence to “I use AI on this project, mostly as a second
opinion.” If AI wrote most of a particular project, say that directly.

For
[libation-webviewer](https://github.com/Yolgie/libation-webviewer#development),
the following sentence could replace the generic testing claim.

> You can run the project’s checks locally with `just ci`, including tests,
> coverage, linting and dependency checks.

A shared page can describe the maintainer’s background and approach in more
detail. A shorter README section could then link to that page.

> I use AI for everything from a second opinion to substantial parts of the
> implementation. I read nearly all the code myself and take responsibility for
> what I ship.

“Nearly all” communicates the extent of review without promising a line-by-line
check of every change. A badge can say that AI was involved. It cannot say which
decisions you made or how someone can check the result.

## Examples worth borrowing from

| Project                                                                           | What the maintainer tells readers                                                                                                  | What to borrow                                                                                            |
| --------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| [PCons](https://github.com/DarkStarSystems/pcons)                                 | Extensive use of Claude Code, over 40 years of experience, personal ownership of the architecture and review of nearly every line. | The closest precedent. Keep the candid review qualification and drop the challenge to readers who object. |
| [Salsa64](https://github.com/ricowp81/Salsa64#ai-disclosure)                      | The developer pairs a brief disclosure with testing on actual PS3 hardware.                                                        | One detail tied to what users need to work.                                                               |
| [pgr2-recomp](https://github.com/hk21x/pgr2-recomp)                               | Much of the code, tooling and documentation used AI. The author describes directing, reviewing and playtesting the result.         | A concise split of work between author and tools.                                                         |
| [SpeakThat](https://github.com/mitchib1440/SpeakThat)                             | The author describes heavy assistance, checks on physical and emulated devices, and separate treatment of art and documentation.   | Spell out scope where it matters to users.                                                                |
| [Wanix](https://github.com/tractordev/wanix#ai-disclosure)                        | The project acknowledges assisted code and sets an expectation that contributors understand and own their changes.                 | Keep contribution rules separate if they apply to other people.                                           |
| [AI disclosure research code](https://github.com/aratimo/ai-disclosure-practices) | The authors identify specific tasks including parallelizing extraction and preparing the code for release.                         | A useful model for limited assistance. Avoid adopting a universal verification claim unless it fits.      |

These examples come from targeted web searches and direct README checks. They
illustrate wording choices. They are not an independent sample for estimating
frequency.

## What maintainers actually say

ChatGPT examined the disclosure sections in 46 full READMEs from 46 owners. Of
those, 36 described using AI in the project’s development or supporting work,
broadly including research, testing and documentation. Three primarily
redirected readers elsewhere, two reported no AI use, one described music only,
and four hits were about policy, templates or other subjects.

| What the disclosure said                                                         | Out of 36 |
| -------------------------------------------------------------------------------- | --------: |
| A human reviewed, proofread or vetted the work                                   |        14 |
| The project uses tests, playtesting or CI to check the work, or has a test suite |        12 |
| Both of the above                                                                |         7 |
| Identifies a test environment or a concrete testing method                       |         6 |
| Explicitly accepts responsibility for the result                                 |         2 |
| Mentions years of experience                                                     |         1 |

The categories overlap. The counts cover only the disclosure itself. For
example, AI helping write test cases alone did not count as validation. Generic
supervision did not count as a review. A direction to contributors did not count
as the author's own practice. Absence of a claim here says nothing about whether
the project actually does it.

Three of the seven that paired human review with testing or CI illustrate useful
options.

- [ReLith](https://github.com/alex-nax/relith#ai-disclosure) describes a
  workflow where assistants write much of the code. The maintainer chooses the
  work, reviews changes and plays every build on the target headsets before
  release.
- [volume_plus_plus](https://github.com/noel-digital-fan/volume_plus_plus#ai-disclosure)
  separates assisted coding, refactoring and writing from the author's design
  decisions, device testing and final review.
- [Warpbox](https://github.com/mainlink0435/warpbox#ai-disclosure) pairs a short
  statement about review and CI with a link to a longer document. Its “every
  commit” standard makes a particularly strong commitment.

[TabType](https://github.com/nilava/TabType) is the example in this group that
mentions years of experience. It also names concrete engineering work and a test
count. A short reference to experience leaves space for details readers can
verify.

**Selection.** The study took the first 50 results of a separate GitHub code
search for `"AI disclosure" filename:README.md`, kept only root files and
retained the first per owner. The 46 resulting files were retrieved at the
indexed revisions. This is a deliberately narrow sample with several game
projects. Similar language occurs even across different owners. The
[review table](audit.tsv) contains the pinned links and coding decisions. This
group overlaps the broader scan and must not be added to it.

## The broader GitHub comparison

The broader scan used GitHub code search to look for 44 English phrases in root
README.md files. After filtering to root files, the 4,354 hits represented
**4,120 repositories under 3,832 owners**. The disclosure filter flagged
**1,293 possible examples** across 1,235 owners. The table counts repositories
whose candidate passages matched each category.

| Wording in the returned passages                 | Repositories | Share of candidates |
| ------------------------------------------------ | -----------: | ------------------: |
| Names a tool or model from the search dictionary |          610 |               47.2% |
| Testing or playtesting                           |          336 |               26.0% |
| Documentation or README                          |          326 |               25.2% |
| Review or inspection                             |          315 |               24.4% |
| Architecture or design                           |          243 |               18.8% |
| Both review and testing                          |          148 |               11.4% |
| Responsibility, accountability or ownership      |           57 |                4.4% |
| CI or GitHub Actions                             |           24 |                1.9% |

In this sample it was much easier to find a tool name than a description of both
review and testing. One query explicitly named Claude Code, so the search itself
favors some tool mentions. Use the limited space to describe how you work. Names
and versions are worth adding when they matter to reproduction or to the
project’s purpose.

**How to read the counts.** One repository can match several rows. The filter
looks for a reference to AI, language suggesting how it was used and a software
development term in the same excerpt. It excludes some common policy and
prohibition phrases. The 1,293 are search candidates, not verified declarations.
The terms may refer to a model reviewing code, negative statements, or nearby
text. They also miss disclosures cut off by search. For example,
[Code-Editor/PCF](https://github.com/Charlesllamas/Code-Editor-PCF/blob/705a1197b575b048cf9effc2753e2a6e36e26d38/README.md)
mentions both testing and review because the maintainer specifically discloses a
limit on line-by-line review. A feature list for an
[AI editor](https://github.com/0xandrewshu/ai-ide/blob/20d9900437b1299944322e1f2e7681e31a7ab3ab/README.md)
was a false positive.

**Sampling limits.** Each query used up to 100 ranked results. This selects
projects that use the search vocabulary and misses other languages, filenames
and separate policies. Owners can repeat in the broad scan. The scan excluded
owners connected to the research account. The libation-webviewer example came
from a separate lookup. ChatGPT spot-checked 40 candidates sampled from the
sorted candidate URLs with Python’s `random.Random(20261221)` and separately
examined the 46 full files above. None of these figures measures adoption across
GitHub, actual software quality or how often developers really review code.

**Other approaches.** [Ticky](https://github.com/dkorecko/Ticky) distinguishes
its original code from how development works today, which is useful for older
projects. [AI Disclosure](https://github.com/ggfevans/ai-disclosure) proposes
machine-readable repository and file metadata. That level of detail seems
unnecessary for a personal statement unless you intend to maintain file-level
provenance.

## Essays and research

### Practical advice

- [Personal AI usage disclosure](https://dpc.pw/posts/personal-ai-usage-disclosure/)
  shows how to publish a single account of a workflow and link to it from many
  projects. This approach makes sense if your approach evolves across
  repositories.
- [Jason Morley, Responsible Disclosure](https://jbmorley.co.uk/posts/2026-10-08-responsible-disclosure/)
  takes a project-by-project approach. It works particularly well when artwork,
  writing and code have different origins.
- [Simon Willison, Your job is to deliver code you have proven to work](https://simonwillison.net/2025/Dec/18/code-proven-to-work/)
  argues that authors should test changes themselves and provide evidence. His
  [review guide](https://simonwillison.net/guides/agentic-engineering-patterns/anti-patterns/)
  gives examples, including manual test notes and screenshots. This is the
  rationale for adding a link to a command or test run.

### What the evidence can tell us

- [Baltes, Cheong and Treude, IEEE Software](https://assets.empirical-software.engineering/pdf/ieeesw26-ai-slop.pdf)
  analyzed 1,154 Reddit and Hacker News posts. One recurring concern was that
  authors could save time by leaving others to do the verification. These are
  reported concerns in selected discussions, not a population survey.
- [AI Policy, Disclosure, and Human in the Loop](https://arxiv.org/abs/2605.16706)
  found 118 contributor policies in 1,000 popular repositories. Of those
  policies, 74% required human involvement and 51% required disclosure. These
  are expectations for contributors. A maintainer explaining personal practice
  is answering a different question.
- [Gai, Hou and Tu](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5255039)
  reported a 9% drop in perceived competence for identical work attributed to AI
  users in an experiment with 1,026 participants. A
  [study of 447 Microsoft engineers](https://borowiecki.dev/pdf/2611.18572)
  found no detectable AI disclosure penalty in a workplace where AI was widely
  used. Seniority labels did affect judgments. The studies concern evaluation of
  code and its author. Neither establishes what wording wins trust in a public
  README.
- [Xiao and colleagues, Self-Admitted GenAI Usage in Open-Source Software](https://assets.empirical-software.engineering/pdf/tse26-genai-usage.pdf)
  studied explicit mentions in commits, code and documentation. Their approach
  highlights a limit of any text search. You observe what people choose to say
  about their process.

**Who checks the work before I depend on it?** Pair an honest description of how
much AI does with one way to inspect the result.

## Reproducing or extending the scan

This directory contains the [Python 3.10+ script](readme_survey.py),
[tests](test_survey.py), [pinned URL index](index.tsv),
[46-row review table](audit.tsv) and
[summary with all search phrases](summary.json). The snapshot omits README
bodies and the local cache. The scan used GitHub's connector. The script calls
[GitHub REST code search](https://docs.github.com/en/rest/search/search#search-code)
directly. The same analysis code processed the connector results. The standalone
client was tested locally with simulated API responses only. A fresh query can
return different rankings and revisions.

Run the offline tests from this directory with
`python3 -m unittest test_survey`.

For a fresh scan, set `GH_TOKEN` or `GITHUB_TOKEN` in your environment using a
token limited to public read access. Keep the output directory outside the
repository to avoid publishing cached text.

```sh
python3 readme_survey.py --out "$HOME/readme-survey"
```

The default makes 44 serial search calls, spaced at least 7.2 seconds apart.
Results are cached in a separate directory so an interrupted run can resume.
`--offline` reuses that local cache. `--full 3000` additionally fetches up to
3,000 pinned files one at a time with at least 1.5 seconds between starts. Allow
at least 75 minutes extra. That mode checks a larger window near matched
phrases, so expect different counts. The script honors rate-limit responses with
bounded retries following
[GitHub’s guidance](https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api).
It skips redirects and falls back to excerpts for missing or oversized files.

The index has one row per repository. Query numbers correspond to the summary. A
1 marks a keyword match, 0 marks no match, and blank means the candidate filter
did not select the row. The `experience` field catches any mention of a duration
in years, including project age, so the comparison omits it. The review table is
separate and records only what the disclosure states.
