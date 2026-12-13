#!/usr/bin/env python3
"""A stand-in for the word finder on the home PC in the travel tests: python fake_wordfinder.py <rig> <port>
  /status          -> <rig>/wf.json (the tests change it to say a song's words are "queued" or "working")
  /ok              -> <rig>/ok.json
  /words?title=    -> <rig>/words.json[title], else {"status": "none"}"""
import json, os, sys, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

RIG, PORT = sys.argv[1], int(sys.argv[2])


def load(name, default):
    try:
        with open(os.path.join(RIG, name)) as f:
            return json.load(f)
    except Exception:
        return default


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        if u.path == "/status":
            body = load("wf.json", {"files": {}, "fixable": [], "avg": 60})
        elif u.path == "/ok":
            body = load("ok.json", {})
        elif u.path == "/words":
            body = load("words.json", {}).get((q.get("title") or [""])[0], {"status": "none"})
        else:
            body = {}
        b = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(b)))
        self.send_header("access-control-allow-origin", "*")
        self.end_headers()
        self.wfile.write(b)


ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
