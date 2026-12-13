#!/usr/bin/env python3
"""A bad internet link for the travel tests: python flaky.py <listen port> <home port> <rig>
Passes everything through to the home player, except that a song copy (/media/...) is cut after <rig>/cut.json
bytes (default 1,000,000) as long as <rig>/cuts-left.json is above zero. Every /media request is written to
<rig>/flaky.log with its Range header, so a test can see the copy being picked up where it stopped."""
import json, os, sys, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT, HOME, RIG = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def num(name, default):
    try:
        with open(os.path.join(RIG, name)) as f:
            return json.load(f)
    except Exception:
        return default


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def pass_on(self, body=None):
        hdrs = {k: v for k, v in self.headers.items() if k.lower() in ("range", "content-type", "user-agent")}
        req = urllib.request.Request(f"http://127.0.0.1:{HOME}{self.path}", data=body, headers=hdrs)
        media = self.path.startswith("/media/")
        cut = num("cut.json", 1_000_000) if media and num("cuts-left.json", 0) > 0 else None
        if media:
            with open(os.path.join(RIG, "flaky.log"), "a") as f:
                f.write(f"{self.headers.get('Range')} cut={cut}\n")
        try:
            with DIRECT.open(req, timeout=120) as r:
                self.send_response(r.status)
                for k in ("content-type", "content-length", "content-range", "accept-ranges"):
                    if r.headers.get(k):
                        self.send_header(k, r.headers[k])
                self.end_headers()
                sent = 0
                while True:
                    chunk = r.read(64 * 1024)
                    if not chunk:
                        break
                    if cut is not None and sent + len(chunk) > cut:
                        left = num("cuts-left.json", 1) - 1    # (written before the cut: the next request can come at once)
                        with open(os.path.join(RIG, "cuts-left.json"), "w") as f:
                            json.dump(left, f)
                        self.wfile.write(chunk[:cut - sent])
                        self.wfile.flush()
                        self.connection.close()                # the link drops in the middle of the song
                        return
                    self.wfile.write(chunk)
                    sent += len(chunk)
        except urllib.error.HTTPError as e:
            self.send_response(e.code)
            self.end_headers()
        except Exception:
            try:
                self.send_response(502)
                self.end_headers()
            except Exception:
                pass

    def do_GET(self):
        self.pass_on()

    def do_POST(self):
        n = int(self.headers.get("content-length") or 0)
        self.pass_on(self.rfile.read(n) if n else b"")


ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
