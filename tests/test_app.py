"""Check complete pagination, shared context, and every HTTP route."""

from http.server import ThreadingHTTPServer
import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import urlopen

import app


class PaginationTests(unittest.TestCase):
    def test_exact_reported_boundary(self):
        broken = app.replay()["before"]["page_ids"]
        fixed = app.replay()["after"]["page_ids"]
        self.assertEqual(sorted(set(broken[0]) & set(broken[1])), [1015])
        self.assertEqual((fixed[0][-1], fixed[1][0]), (1015, 1016))
        self.assertFalse(app.review(mode="buggy")["passed"])
        self.assertTrue(app.review(mode="fixed")["passed"])

    def test_complete_traversal_for_sizes_and_partial_pages(self):
        for count in (0, 1, 2, 14, 15, 16, 45, 46, 99):
            rows = [{"id": value} for value in range(count)]
            for size in range(2, 51):
                with self.subTest(count=count, size=size):
                    self.assertTrue(app.review(rows, size)["passed"])

    def test_bad_parameters(self):
        for page, size, mode in ((0, 15, "fixed"), (-1, 15, "fixed"), (1, 1, "fixed"), (1, 51, "fixed"), (1, 15, "unknown"), (True, 15, "fixed")):
            with self.assertRaises(ValueError):
                app.paginate(app.ORDERS, page, size, mode)

    def test_one_shared_deterministic_history(self):
        result = app.replay()
        self.assertEqual(result, app.replay())
        self.assertFalse(result["live_agents_ran"])
        for index, message in enumerate(result["messages"], 1):
            self.assertEqual(message["context_ids"], list(range(1, index)))


class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def test_all_routes_and_page_variants(self):
        paths = ["/", "/health", "/replay", "/api/replay"]
        paths += [f"/{prefix}orders?mode={mode}&page={page}" for prefix in ("", "api/") for mode in ("buggy", "fixed") for page in range(1, 5)]
        for path in paths:
            with self.subTest(path=path), urlopen(self.base + path) as response:
                content = response.read().decode()
                self.assertEqual(response.status, 200)
                if "application/json" in response.headers["Content-Type"]:
                    json.loads(content)
                else:
                    self.assertIn("<!doctype html>", content)
                    self.assertNotIn("<script", content.lower())
                self.assertIn("default-src 'none'", response.headers["Content-Security-Policy"])

    def test_invalid_queries_and_missing_route(self):
        for path in ("/orders?page=0", "/orders?page=NaN", "/api/orders?size=1", "/api/orders?mode=other", "/orders?page=1&page=2", "/orders?size="):
            with self.subTest(path=path), self.assertRaises(HTTPError) as failure:
                urlopen(self.base + path)
            self.assertEqual(failure.exception.code, 400)
            self.assertIn("error", json.loads(failure.exception.read()))
        with self.assertRaises(HTTPError) as missing:
            urlopen(self.base + "/missing")
        self.assertEqual(missing.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
