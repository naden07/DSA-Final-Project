import json
import mimetypes
import os
import socket
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from search_engine.engine import SearchEngine
from search_engine.tokenizer import stem, tokenize

HERE = os.path.dirname(os.path.abspath(__file__))
WEB_DIR = os.path.join(HERE, "web")
HOST = "127.0.0.1"

ENGINE = SearchEngine()


def marked(text, terms):
    pieces = []
    word = []

    def push(t, hit):
        if pieces and pieces[-1]["hit"] == hit:
            pieces[-1]["t"] += t
        else:
            pieces.append({"t": t, "hit": hit})

    def flush():
        if word:
            w = "".join(word)
            push(w, stem(w.lower()) in terms)
            word.clear()

    for ch in text:
        if ch.isalnum():
            word.append(ch)
        else:
            flush()
            push(ch, False)
    flush()
    return pieces


def api_stats(_params):
    return {
        "documents": ENGINE.document_count,
        "words": ENGINE.total_words,
        "unique_words": ENGINE.vocabulary_size,
    }


def api_suggest(params):
    text = params.get("q", "")
    items = [{"value": v, "word": v.split()[-1], "did_you_mean": False}
             for v in ENGINE.autocomplete(text, limit=8)]
    words = text.split()
    if not items and words and not text[-1].isspace() and len(words[-1]) >= 3:
        corrected, changes = ENGINE.correct_query(words[-1])
        if corrected:
            head = " ".join(words[:-1])
            items = [{"value": (head + " " + corrected).strip(), "word": corrected,
                      "did_you_mean": True, "distance": changes[0][2]}]
    if len(items) == 1 and items[0]["value"] == text.strip():
        items = []
    return {"query": text, "suggestions": items}


def api_search(params):
    query = params.get("q", "").strip()
    exact = params.get("exact") == "1"
    started = time.perf_counter()

    corrected, changes = (None, []) if exact else ENGINE.correct_query(query)
    results = ENGINE.search(query) if query else []
    shown = query
    auto_corrected = False
    if corrected and not results:
        results = ENGINE.search(corrected)
        shown = corrected
        auto_corrected = True
    elapsed_ms = (time.perf_counter() - started) * 1000

    terms = {stem(w) for w in tokenize(shown)}
    return {
        "query": query,
        "shown_query": shown,
        "corrected": corrected,
        "auto_corrected": auto_corrected,
        "changes": [{"wrong": w, "right": r, "distance": d} for w, r, d in changes],
        "elapsed_ms": round(elapsed_ms, 2),
        "results": [
            {
                "rank": i,
                "title": r["title"],
                "filename": r["filename"],
                "score": round(r["score"], 2),
                "matched": r["matched"],
                "snippet": marked(r["snippet"], terms),
            }
            for i, r in enumerate(results, start=1)
        ],
    }


def api_doc(params):
    name = params.get("file", "")
    terms = {stem(w) for w in tokenize(params.get("q", ""))}
    for doc in ENGINE.index.documents:
        if doc.filename == name:
            body = "\n".join(doc.text.strip().splitlines()[1:]).strip()
            paragraphs = [p.strip() for p in body.split("\n\n") if p.strip()]
            return {"title": doc.title, "filename": doc.filename, "words": doc.length,
                    "paragraphs": [marked(p, terms) for p in paragraphs]}
    return None


ROUTES = {"/api/stats": api_stats, "/api/suggest": api_suggest,
          "/api/search": api_search, "/api/doc": api_doc}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        if url.path in ROUTES:
            params = {k: v[0] for k, v in parse_qs(url.query).items()}
            data = ROUTES[url.path](params)
            if data is None:
                return self._send(404, b'{"error": "not found"}', "application/json")
            body = json.dumps(data).encode("utf-8")
            return self._send(200, body, "application/json; charset=utf-8")
        self._serve_static(url.path)

    def _serve_static(self, path):
        if path in ("", "/"):
            path = "/index.html"
        full = os.path.normpath(os.path.join(WEB_DIR, path.lstrip("/")))
        if not full.startswith(WEB_DIR + os.sep) or not os.path.isfile(full):
            return self._send(404, b"Not found", "text/plain")
        with open(full, "rb") as f:
            body = f.read()
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype.endswith("javascript"):
            ctype += "; charset=utf-8"
        self._send(200, body, ctype)

    def _send(self, status, body, ctype):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args):
        pass


class LocalServer(ThreadingHTTPServer):
    allow_reuse_address = sys.platform != "win32"


class LocalServerV6(LocalServer):
    address_family = socket.AF_INET6


def start_servers(first_port=8000, tries=50):
    for port in range(first_port, first_port + tries):
        try:
            server = LocalServer((HOST, port), Handler)
        except OSError:
            continue
        try:
            server_v6 = LocalServerV6(("::1", port), Handler)
        except OSError:
            server_v6 = None
        return server, server_v6, port
    raise SystemExit(f"Couldn't open any port from {first_port} to {first_port + tries - 1}. "
                     "Close other programs using them and try again.")


def main():
    sys.stdout.reconfigure(line_buffering=True)
    server, server_v6, port = start_servers()
    if server_v6:
        threading.Thread(target=server_v6.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{port}/"
    print(f"DSA Search is running. Open this address in your browser:\n\n    {url}\n")
    if server_v6:
        print(f"(http://localhost:{port}/ works too.)")
    print(f"Indexed {ENGINE.document_count} documents, {ENGINE.vocabulary_size} unique words.")
    print("Keep this window open while you use it. Press Ctrl+C to stop.")
    if "--no-browser" not in sys.argv:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
        if server_v6:
            server_v6.shutdown()
            server_v6.server_close()


if __name__ == "__main__":
    main()
