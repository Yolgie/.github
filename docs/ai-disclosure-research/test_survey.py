import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

import readme_survey as s

url = "https://github.com/x/y/blob/" + "a" * 40 + "/README.md"
example = (
    "This project was developed with AI assistance. I reviewed it and ran tests in CI."
)


class Tests(unittest.TestCase):
    def test_extract(self):
        class Fake:
            def get(self, *args, **kwargs):
                return [
                    {
                        "repository": {"private": p, "full_name": "x/y"},
                        "html_url": url,
                        "text_matches": [{"fragment": example, "property": "content"}],
                    }
                    for p in (True, False)
                ]

        hits = s.search(Fake(), "test")
        self.assertEqual(len(hits), 1)
        books = s.group([hits, hits])
        self.assertEqual(len(books), 1)
        self.assertEqual(books["x/y"]["matches"], [1, 2])
        self.assertEqual(books["x/y"]["text"], [example])
        with tempfile.TemporaryDirectory() as d:
            s.report(books, Path(d))
            counts = json.loads((Path(d) / "summary.json").read_text())["counts"]
            self.assertEqual(
                [counts[k] for k in ("testing", "CI", "review", "candidates")],
                [1, 1, 1, 1],
            )

    def test_negative(self):
        for t in [
            "No AI was used in development.",
            "If you use AI assistance, you must test code.",
            "AI-powered code editor.",
        ]:
            self.assertFalse(s.classify({"text": [t]}))

    def test_full(self):
        class Fake:
            def get(self, path):
                assert path.endswith("ref=" + "a" * 40)
                return {"body": "## AI disclosure\n" + example}

        row = s.group([[[url, ["## AI disclosure"]]]])["x/y"]
        with tempfile.TemporaryDirectory() as d:
            s.expand(Fake(), row, Path(d), False)
            s.expand(None, row, Path(d), True)
            self.assertEqual(row["source"], "full")
            self.assertEqual(s.classify(row)["review"], 1)

    def test_retry(self):
        api = s.API()
        api.token = "fake"
        with (
            patch.object(
                api,
                "open",
                side_effect=[
                    HTTPError("x", 429, "wait", {"Retry-After": "90"}, None),
                    HTTPError("x", 404, "missing", {}, None),
                ],
            ),
            patch.object(s.time, "sleep") as sleep,
        ):
            self.assertEqual(api.get("/x"), {"error": "404"})
            self.assertGreater(sleep.call_args.args[0], 90)


if __name__ == "__main__":
    unittest.main()
