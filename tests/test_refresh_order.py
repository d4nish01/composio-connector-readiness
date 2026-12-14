"""Regression test: ``refresh`` applies --missing-only before --limit.

The README documents resuming a partial run with --missing-only. While --limit
was applied first, a resume re-selected the first N sources, found them already
cached and fetched nothing. This test pins the order using a temporary copy of
the reviewed data, so it needs neither the cache archive nor the network.
"""
import hashlib
import json
import pathlib
import tempfile
import unittest

import research


class RefreshOrderTest(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        (self.tmp / "data").mkdir()
        (self.tmp / "cache").mkdir()
        rows = [{
            "id": 1,
            "name": "Example App",
            "category": "Test",
            "evidence": [
                {"url": f"https://example.com/{i}", "title": "Example", "claims": ["claim"]}
                for i in range(6)
            ],
        }]
        (self.tmp / "data" / "reviewed.json").write_text(json.dumps(rows), encoding="utf-8")

        self._root = research.ROOT
        self._fetch = research.fetch
        self._write_json = research.write_json
        research.ROOT = self.tmp
        self.fetched = []
        research.fetch = self._fake_fetch
        research.write_json = lambda path, obj: None

    def tearDown(self):
        research.ROOT = self._root
        research.fetch = self._fetch
        research.write_json = self._write_json

    def _fake_fetch(self, url, timeout=20):
        self.fetched.append(url)
        return {"url": url, "status": "fetched", "fetched_at": research.now(), "text": "x" * 300}

    @staticmethod
    def _args(**overrides):
        values = {"limit": None, "force": False, "missing_only": False}
        values.update(overrides)
        return type("Args", (), values)()

    def _cache(self, url):
        key = hashlib.sha256(url.encode()).hexdigest()[:20]
        (self.tmp / "cache" / f"{key}.json").write_text("{}", encoding="utf-8")

    def test_limit_counts_uncached_sources(self):
        for i in range(4):
            self._cache(f"https://example.com/{i}")

        research.refresh(self._args(limit=2, missing_only=True))

        self.assertEqual(self.fetched, ["https://example.com/4", "https://example.com/5"])

    def test_limit_zero_fetches_nothing(self):
        research.refresh(self._args(limit=0))

        self.assertEqual(self.fetched, [])


if __name__ == "__main__":
    unittest.main()
