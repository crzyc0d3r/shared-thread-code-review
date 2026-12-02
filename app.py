"""Orders pagination and a deterministic shared-thread code review exercise."""

import argparse
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
from urllib.parse import parse_qs, urlsplit


ORDERS = tuple({"id": value, "item": f"Item {value - 1000}", "total": (value % 17 + 1) * 7} for value in range(1001, 1046))


def paginate(orders, page=1, size=15, mode="fixed"):
    """Return a page, retaining an explicit broken implementation for comparison."""
    if type(page) is not int or page < 1 or type(size) is not int or not 2 <= size <= 50:
        raise ValueError("page must be positive; size must be between 2 and 50")
    if mode not in ("buggy", "fixed"):
        raise ValueError("mode must be buggy or fixed")
    start = (page - 1) * (size if mode == "fixed" else size - 1)
    return list(orders[start:start + size])


def review(orders=ORDERS, size=15, mode="fixed"):
    """Independently check page boundaries and complete ordered traversal."""
    # One extra page catches records leaking beyond the final expected page.
    count = math.ceil(len(orders) / size)
    pages = [paginate(orders, page, size, mode) for page in range(1, count + 2)]
    expected = [row["id"] for row in orders]
    actual = [row["id"] for page in pages for row in page]
    duplicates = sorted({value for value in actual if actual.count(value) > 1})
    checks = {"no_duplicate_ids": not duplicates, "complete_ordered_traversal": actual == expected,
              "empty_after_last_page": not pages[-1]}
    return {"mode": mode, "checks": checks, "passed": all(checks.values()),
            "duplicate_ids": duplicates, "page_ids": [[row["id"] for row in page] for page in pages]}


def replay():
    """Build evidence first, then attach all roles to one immutable thread."""
    before = review(mode="buggy")
    after = review(mode="fixed")
    overlap = sorted(set(before["page_ids"][0]) & set(before["page_ids"][1]))
    messages = [
        ("Human", "Order 1015 appears on both page 1 and page 2. Please investigate."),
        ("Claude fixer · scripted", f"Reproduced adjacent-page overlap: {overlap}. The broken offset advances 14 rows for a 15-row page."),
        ("Claude fixer · scripted", "Proposed correction: start = (page - 1) * size. The first page ends at 1015; the second starts at 1016."),
        ("Claude fixer · scripted", "Codex reviewer, inspect the same thread and independently check every page, including the final partial page and the empty next page."),
        ("Codex reviewer · scripted", f"Reviewed all 45 synthetic records. Corrected implementation checks: {json.dumps(after['checks'], sort_keys=True)}."),
        ("Codex reviewer · scripted", "Approved the demonstrated correction in this deterministic exercise. No live agent, git branch or external chat was used."),
    ]
    thread = []
    for index, (role, text) in enumerate(messages, 1):
        thread.append({"id": index, "role": role, "text": text, "context_ids": list(range(1, index))})
    return {"execution": "deterministic_offline_replay", "live_agents_ran": False,
            "thread_id": "orders-pagination", "before": before, "after": after, "messages": thread}


STYLE = """body{font:17px/1.5 system-ui,sans-serif;color:#172534;background:#f4f6f9;max-width:1050px;margin:40px auto;padding:0 24px}h1{font-size:34px;line-height:1.2}nav{display:flex;gap:20px;flex-wrap:wrap}a{color:#075f9b}section{background:white;border:1px solid #dbe2e9;border-radius:10px;padding:20px;margin:22px 0}table{border-collapse:collapse;width:100%}th,td{text-align:left;border-bottom:1px solid #e1e6ec;padding:8px}code{font-size:14px;overflow-wrap:anywhere}.muted{color:#526577}.tag{font-size:14px;font-weight:650}.thread li{padding:15px 0;border-bottom:1px solid #e1e6ec}.thread p{margin:5px 0}footer{font-size:14px;color:#526577;margin:32px 0}"""


def document(title, content):
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title><style>{STYLE}</style></head><body><nav><a href="/">Overview</a><a href="/orders?mode=buggy&amp;page=1">Broken orders</a><a href="/orders?mode=fixed&amp;page=1">Corrected orders</a><a href="/replay">Shared review thread</a></nav>{content}<footer>Local exercise · Synthetic order data · No external chat or model calls</footer></body></html>'


def render_home():
    return document("Shared-thread code review", '<h1>One bug, one shared review thread</h1><p>Reproduce order 1015 appearing on two adjacent pages, inspect the corrected pagination, and follow the fixer-to-reviewer handoff.</p><section><p class="tag">DETERMINISTIC OFFLINE REPLAY</p><p>The roles and messages are scripted. This app runs real pagination and regression checks; it does not launch Claude, Codex or Switch.</p><p><a href="/orders?mode=buggy&amp;page=2">See the repeated boundary order →</a></p><p><a href="/replay">Read the evidence and shared review →</a></p></section><section><h2>Optional live integration</h2><p>The included Switch template defines a Claude fixer and Codex reviewer in the same private room. Importing it requires your own Switch server and authenticated local providers. See the README for setup and verification limits.</p></section>')


def render_orders(page, size, mode):
    rows = paginate(ORDERS, page, size, mode)
    body = ''.join(f'<tr><td>{row["id"]}</td><td>{escape(row["item"])}</td><td>${row["total"]:.2f}</td></tr>' for row in rows)
    if not rows:
        body = '<tr><td colspan="3">No orders on this page.</td></tr>'
    links = [f'<a href="/orders?mode={mode}&amp;page={number}&amp;size={size}">Page {number}</a>' for number in range(1, math.ceil(len(ORDERS) / size) + 2)]
    alternative = "fixed" if mode == "buggy" else "buggy"
    explanation = "Broken offset: (page - 1) × (size - 1). Adjacent pages repeat boundary records." if mode == "buggy" else "Corrected offset: (page - 1) × size. Each record appears once across all pages."
    return document("Orders", f'<h1>Orders · {mode} · page {page}</h1><p>{explanation}</p><p><a href="/orders?mode={alternative}&amp;page={page}&amp;size={size}">Compare {alternative} pagination</a></p><section><nav>{" ".join(links)}</nav><table><thead><tr><th>Order</th><th>Item</th><th>Total</th></tr></thead><tbody>{body}</tbody></table></section>')


def render_replay():
    data = replay()
    entries = ''.join(f'<li><strong>{escape(message["role"])}</strong><p>{escape(message["text"])}</p><span class="muted">Prior messages visible: {escape(str(message["context_ids"]))}</span></li>' for message in data["messages"])
    return document("Shared review thread", f'<h1>Orders pagination: shared thread</h1><p class="tag">DETERMINISTIC OFFLINE REPLAY · NO LIVE AGENTS</p><p>All roles read the same ordered history. Evidence comes from executed pagination checks.</p><section><p>Broken duplicate IDs: <code>{data["before"]["duplicate_ids"]}</code></p><p>Corrected review passed: <strong>{data["after"]["passed"]}</strong></p><ol class="thread">{entries}</ol></section><p><a href="/api/replay">Inspect replay JSON</a></p>')


def route(target):
    path = urlsplit(target)
    params = parse_qs(path.query, keep_blank_values=True)
    if path.path == "/health":
        return 200, "application/json", {"status": "ok"}
    if path.path == "/":
        return 200, "text/html", render_home()
    if path.path in ("/replay", "/api/replay"):
        return 200, "application/json" if path.path.startswith("/api/") else "text/html", replay() if path.path.startswith("/api/") else render_replay()
    if path.path in ("/orders", "/api/orders"):
        try:
            if any(len(values) != 1 for values in params.values()):
                raise ValueError("query parameters must be unique")
            page = int(params.get("page", ["1"])[0])
            size = int(params.get("size", ["15"])[0])
            mode = params.get("mode", ["fixed"])[0]
            orders = paginate(ORDERS, page, size, mode)
        except (ValueError, OverflowError) as exc:
            return 400, "application/json", {"error": str(exc)}
        if path.path == "/api/orders":
            return 200, "application/json", {"page": page, "size": size, "mode": mode, "total": len(ORDERS), "orders": orders}
        return 200, "text/html", render_orders(page, size, mode)
    return 404, "application/json", {"error": "route not found"}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        status, kind, content = route(self.path)
        payload = (json.dumps(content) if kind == "application/json" else content).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("serve", "replay"), nargs="?", default="serve")
    parser.add_argument("--port", type=int, default=8892)
    args = parser.parse_args()
    if args.command == "replay":
        print(json.dumps(replay(), indent=2))
        return
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Review exercise: http://127.0.0.1:{server.server_port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
