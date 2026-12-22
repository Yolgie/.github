"""Compare passages about AI use in public root README.md files (Python 3.10+).

Set GH_TOKEN or GITHUB_TOKEN in the environment. A public-only read token suffices.
    python readme_survey.py                  # Search excerpts, about 5–6 minutes
    python readme_survey.py --offline        # Re-analyze cached public hits
    python readme_survey.py --full 3000      # Also inspect up to 3,000 entire READMEs
    python readme_survey.py --out new-run    # Fresh snapshot, no cache reuse

Each search uses a single ranked page. The resulting sample cannot estimate
prevalence. Only public matches are cached. Full mode requests the same path
and revision as the search hit. It looks for the same phrases and classifies
nearby lines, not distant badges or unrelated sections. Failures are recorded.
Keep the cache local. Only share the TSV and summary, after checking the rows.
For safety, treat every README as untrusted text. Nothing from it is executed.
"""

import argparse
import hashlib
import json
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path
from urllib import error, parse, request

PHRASES = [
    "AI disclosure",
    "AI usage",
    "AI assistance",
    "AI disclaimer",
    "AI-assisted development",
    "AI transparency",
    "AI use statement",
    "use of AI",
    "AI-assisted coding",
    "AI tools were used",
    "AI was used",
    "developed with the help of",
    "built with the help of",
    "AI-assisted",
    "AI involvement",
    "AI contributions",
    "AI acknowledgement",
    "AI-generated code",
    "written with the help of",
    "AI policy",
    "vibe coded",
    "AI aided",
    "I use AI",
    "built with AI",
    "use of generative AI",
    "developed with AI",
    "AI statement",
    "AI usage disclosure",
    "assisted by AI",
    "AI development disclosure",
    "coded with",
    "LLM usage",
    "Generative AI disclosure",
    "AI in development",
    "AI assistance disclosure",
    "written with AI",
    "created with the assistance of",
    "made with AI",
    "built with Claude Code",
    "AI attribution",
    "AI usage policy",
    "AI notice",
    "AI usage statement",
    "AI development practices",
]
EXCLUDE = set()  # Optional case-insensitive owner names
URL = re.compile(
    r"https://github\.com/([a-z0-9][a-z0-9-]*/[a-z0-9_.-]+)/blob/([0-9a-f]{40}(?:[0-9a-f]{24})?)/(readme\.md)",
    re.IGNORECASE,
)
MAX_SIZE = 2_000_000


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # Never forward credentials


class API:
    def __init__(self):
        self.open = request.build_opener(NoRedirect()).open
        self.token = os.getenv("GH_TOKEN") or os.getenv("GITHUB_TOKEN")
        self.ready = 0

    def get(self, path, search=False):
        if not self.token:
            raise SystemExit("Set GH_TOKEN or GITHUB_TOKEN for GitHub code search.")
        accept = "text-match" if search else "raw"
        req = request.Request(
            "https://api.github.com" + path,
            headers={
                "User-Agent": "readme-disclosure-survey/1.0",
                "Authorization": "Bearer " + self.token,
                "Accept": f"application/vnd.github.{accept}+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
        for attempt in range(5):
            time.sleep(max(0, self.ready - time.time()))
            self.ready = time.time() + (7.2 if search else 1.5)
            try:
                with self.open(req, timeout=40) as res:
                    h = res.headers
                    if h.get("X-RateLimit-Remaining") == "0":
                        self.ready = max(
                            self.ready,
                            int(h.get("X-RateLimit-Reset") or time.time() + 60) + 2,
                        )
                    data = res.read((20_000_000 if search else MAX_SIZE) + 1)
                    if search:
                        obj = json.loads(data)
                        if obj.get("incomplete_results"):
                            print("Incomplete GitHub search page", file=sys.stderr)
                        return obj["items"]
                    if len(data) > MAX_SIZE:
                        return {"error": "size limit"}
                    return {"body": data.decode("utf-8", "replace")}
            except error.HTTPError as ex:
                h = ex.headers
                msg = ex.read(1000).lower()
                if not search and ex.code in (301, 302, 307, 308, 404, 410, 451):
                    return {"error": str(ex.code)}
                limited = ex.code == 429 or (
                    ex.code == 403
                    and (
                        b"rate limit" in msg
                        or b"abuse" in msg
                        or "Retry-After" in h
                        or h.get("X-RateLimit-Remaining") == "0"
                    )
                )
                if limited:
                    pause = max(60 * 2**attempt, int(h.get("Retry-After", "0")) + 2)
                    if h.get("X-RateLimit-Remaining") == "0":
                        pause = max(
                            pause,
                            int(h.get("X-RateLimit-Reset", "0")) - time.time() + 2,
                        )
                elif 500 <= ex.code <= 599:
                    pause = 5 * 2**attempt
                else:
                    raise SystemExit(
                        f"GitHub HTTP {ex.code}. Check access. Resume with the same --out."
                    )
            except (error.URLError, TimeoutError, ConnectionError):
                pause = 5 * 2**attempt
            print(f"Backing off {pause:.0f}s", file=sys.stderr)
            self.ready = max(self.ready, time.time() + pause)
        raise SystemExit("Retry limit reached. Resume with the same --out later.")


def write(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def search(api, phrase):
    query = parse.urlencode(
        {"q": f'"{phrase}" filename:README.md path:/', "per_page": 100}
    )
    hits = []
    for item in api.get("/search/code?" + query, search=True):
        repo = item["repository"]
        if (
            repo.get("private") is not False
            or repo.get("visibility", "public") != "public"
        ):
            continue
        url = item["html_url"]
        if (
            URL.fullmatch(url)
            and repo["full_name"].lower() == URL.fullmatch(url)[1].lower()
        ):
            hits.append(
                [
                    url,
                    [
                        m["fragment"]
                        for m in item.get("text_matches", [])
                        if m.get("property") == "content"
                    ],
                ]
            )
    return hits


def group(pages):
    books = {}
    for i, hits in enumerate(pages):
        for url, excerpts in hits:
            hit = URL.fullmatch(url)
            if not hit or hit[1].split("/")[0].lower() in EXCLUDE:
                continue
            row = books.setdefault(
                hit[1].lower(),
                {"url": url, "matches": [], "text": [], "source": "excerpt"},
            )
            if row["url"] != url:
                continue  # Avoid pooling across revisions
            row["matches"].append(i + 1)
            row["text"].extend(t for t in excerpts if t and t not in row["text"])
    return books


def expand(api, row, cache, offline):
    hit = URL.fullmatch(row["url"])
    key = hashlib.sha256(row["url"].encode()).hexdigest()
    path = cache / (key + ".json")
    if not path.exists():
        if offline:
            row["source"] = "excerpt_cache_miss"
            return
        write(path, api.get(f"/repos/{hit[1]}/contents/{hit[3]}?ref={hit[2]}"))
    data = json.loads(path.read_text(encoding="utf-8"))
    if "body" not in data:
        row["source"] = "excerpt_" + data["error"]
        return
    lines = data["body"].splitlines()
    phrases = [PHRASES[j - 1].lower() for j in row["matches"]]
    windows = [
        "\n".join(lines[max(i - 2, 0) : i + 8])[:1800]
        for i, line in enumerate(lines)
        if any(p in line.lower() for p in phrases)
    ]
    if windows:
        row.update(text=windows, source="full")
    else:
        row["source"] = "excerpt_no_literal_match"


# These are lexical indicators, not verified claims about authors or code.
AI = r"(?:ai|llms?|claude|copilot|chatgpt|gemini|codex|gpt[- ]?\d|artificial intelligence|cursor|large language models?)"
CUE = re.compile(r"\b" + AI + r"\b", re.IGNORECASE)
ACTION = re.compile(
    r"\b(?:i|we)\s+(?:(?:have|also|sometimes|extensively|regularly|do|actively|heavily|occasionally|often|primarily)\s+){0,3}(?:use[ds]?|employ\w*|rel(?:y|ied)|leverage[ds]?|worked with)\b.{0,75}?\b"
    + AI
    + r"\b"
    r"|\b(?:built|created|coded|implemented|developed|maintained|written|produced|made|generated|programmed|debugged)\s+(?:(?:entirely|primarily|mostly|largely|partially|in part|extensively)\s+)?(?:by|using|with|via|through|alongside)\b.{0,80}?\b"
    + AI
    + r"\b"
    r"|\b"
    + AI
    + r"\b.{0,42}?\b(?:was|were|has been|have been|are|is)\s+(?:(?:extensively|also|primarily|only|heavily|sometimes)\s+)?used\b"
    r"|\b(?:this|the) (?:project|library|tool|app|codebase|repository|software|game|module)\s+(?:uses|used|is|was|has been)\b.{0,60}?\bai.assisted\b"
    r"|\b(?:with|using) (?:generative )?ai assistance\b",
    re.IGNORECASE,
)
TECH = re.compile(
    r"\b(?:cod(?:e|ing|ed|ebase)|programm(?:ing|ed)|implement\w*|develop(?:ed|ing|ment)|debug\w*|refactor\w*|unit tests?|software|scripting|programming|functions?|boilerplate|algorithms?)\b",
    re.IGNORECASE,
)
OTHER = re.compile(
    r"\b(?:must|shall|required to|do not submit|if you|you should|you use|not (?:allowed|accepted)|we (?:accept|welcome)|no (?:generative )?ai (?:was|has been|is)|without (?:the use of )?ai)\b",
    re.IGNORECASE,
)
FLAGS = {
    "review": r"\b(?:review(?:s|ed|ing)?|inspect(?:ed|ion)?|read (?:every|all|most)|double.checked)\b",
    "testing": r"\b(?:tests?|tested|testing|playtest(?:s|ed|ing)?|test suite|test cases?)\b",
    "docs": r"\b(?:doc(?:s|umentation|umenting|uments|strings?)?|readme)\b",
    "responsibility": r"\b(?:responsib(?:le|ility)|accountab(?:le|ility)|own(?:s)? (?:the|what)|ownership|stand behind)\b",
    "CI": r"\b(?:continuous integration|github actions|ci(?:/cd)?)\b",
    "experience": r"\b(?:\d+\+? years?|decades?)\b",
    "tools": r"\b(?:claude|copilot|chatgpt|gemini|codex|gpt[- ]?\d|cursor|windsurf|aider)\b",
    "design": r"\b(?:architect\w*|design(?:ed|s|ing)?|design decisions)\b",
}


def classify(row):
    passages = [re.sub(r"\s+", " ", re.sub(r"[*_`]", "", t)) for t in row["text"]]
    candidates = [
        s
        for s in passages
        if CUE.search(s) and ACTION.search(s) and TECH.search(s) and not OTHER.search(s)
    ]
    return (
        {
            k: int(any(re.search(p, s, re.IGNORECASE) for s in candidates))
            for k, p in FLAGS.items()
        }
        if candidates
        else {}
    )


def report(books, out):
    counts = Counter()
    sources = Counter()
    with (out / "index.tsv").open("w", encoding="utf-8") as f:
        print("readme", "queries", "source", "candidate", *FLAGS, sep="\t", file=f)
        for key, row in sorted(books.items()):
            flags = classify(row)
            if flags:
                counts.update(flags)
                counts["candidates"] += 1
            if row["text"]:
                counts["with_text"] += 1
            sources[row["source"]] += 1
            print(
                row["url"],
                ",".join(map(str, row["matches"])),
                row["source"],
                int(bool(flags)),
                *(flags.get(k, "") for k in FLAGS),
                sep="\t",
                file=f,
            )
    summary = {
        "repositories": len(books),
        "owners": len({k.split("/")[0] for k in books}),
        "sources": dict(sources),
        "counts": dict(counts),
        "queries": {i: p for i, p in enumerate(PHRASES, 1)},
    }
    write(out / "summary.json", summary)
    print(json.dumps(summary, indent=2))


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--out", type=Path, default=Path("readme-survey"))
    parser.add_argument(
        "--full",
        type=int,
        default=0,
        metavar="N",
        help="Retrieve up to N pinned README files, first hit per repository",
    )
    args = parser.parse_args()
    if args.full < 0:
        parser.error("N must be non-negative")
    cache = args.out / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    api = API()
    pages = []
    for i, phrase in enumerate(PHRASES, 1):
        path = cache / ("page-" + hashlib.sha256(phrase.encode()).hexdigest() + ".json")
        if not path.exists():
            if args.offline:
                raise SystemExit(f"Missing search page {i}. Resume without --offline.")
            print(f"Searching {i}/{len(PHRASES)}", file=sys.stderr)
            write(path, search(api, phrase))
        pages.append(json.loads(path.read_text(encoding="utf-8")))
    books = group(pages)
    for i, row in enumerate(list(books.values())[: args.full], 1):
        if i % 50 == 1:
            print(f"Reading {i}/{min(len(books), args.full)}", file=sys.stderr)
        expand(api, row, cache, args.offline)
    report(books, args.out)


if __name__ == "__main__":
    main()
