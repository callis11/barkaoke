"""The TV's QR code when the network comes late, changes, and goes: the real player + the real tv.html in a browser.

    python test.py <folder with barkaoke.py, tv.html and a test barkaoke.json> <the player's port in that json>

See README.md for the barkaoke.json. Needs: pip install playwright segno opencv-python-headless numpy, and Chrome.
"""
import base64, json, os, subprocess, sys, tempfile, time, urllib.request
import cv2, numpy as np
from playwright.sync_api import sync_playwright

player, port = os.path.abspath(sys.argv[1]), int(sys.argv[2])
here, tmp = os.path.dirname(os.path.abspath(__file__)), tempfile.mkdtemp(prefix="qr-test-")
ipf = os.path.join(tmp, "ip.txt")
def setip(ip):
    open(ipf, "w").write(ip)
setip("")
proc = subprocess.Popen([sys.executable, os.path.join(here, "run.py"), player, ipf],
                        stdout=open(os.path.join(tmp, "player.log"), "w"), stderr=subprocess.STDOUT)
for _ in range(60):
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{port}/api/qr", timeout=1).read(); break
    except Exception:
        time.sleep(0.5)
else:
    sys.exit("player did not start")

det = cv2.QRCodeDetector()
def decode_png(png):
    img = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_GRAYSCALE)
    img = cv2.copyMakeBorder(img, 40, 40, 40, 40, cv2.BORDER_CONSTANT, value=255)
    img = cv2.resize(img, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST)
    return det.detectAndDecode(img)[0]
def read(page, sel):
    d = page.evaluate("""s => { const e = document.querySelector(s); if (!e) return "";
        return e.tagName === "CANVAS" ? e.toDataURL() : (e.src || ""); }""", sel)
    return decode_png(base64.b64decode(d.split(",", 1)[1])) if d.startswith("data:image") else ""
def wait_for(page, sel, want, secs):
    t0 = time.time()
    while time.time() - t0 < secs:
        got = read(page, sel)
        if got == want:
            return round(time.time() - t0, 1), got
        page.wait_for_timeout(500)
    return None, read(page, sel)

res, ok = [], True
def note(name, good, detail):
    global ok
    ok = ok and good
    res.append(f"{'PASS' if good else 'FAIL'}  {name}: {detail}")

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
    page = b.new_page(viewport={"width": 1920, "height": 1080})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    state = {"openmic": False}
    def answer(route):
        r = route.fetch()
        if not state["openmic"]:
            return route.fulfill(response=r)
        st = r.json()
        st.update(phase="play", src="/media/none.mp4", seek=0,
                  now={"id": "t1", "open_mic": True, "who": "", "song": "Test Song", "title": "Test Song", "kind": "video"})
        route.fulfill(response=r, body=json.dumps(st))
    page.route("**/api/player", answer)
    page.goto(f"http://127.0.0.1:{port}/tv")
    page.wait_for_timeout(2500)

    got = read(page, "#qr")
    note("1 no network at start", got == "http://192.168.5.0/play", f"TV shows the built-in code -> {got!r}")

    setip("172.20.10.4")                       # joins the iPhone hotspot
    api = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/api/qr"))
    u1 = api.get("url", "")
    secs, got = wait_for(page, "#qr", u1, 25)
    note("2 network arrives (hotspot)", secs is not None, f"player says {u1!r}; TV code -> {got!r} after {secs} s")
    page.screenshot(path=os.path.join(tmp, "tv-hotspot.png"))
    shot = decode_png(open(os.path.join(tmp, "tv-hotspot.png"), "rb").read())
    note("2b the code read off a picture of the whole TV screen", shot == u1, f"-> {shot!r}")

    setip("192.168.1.57")                      # moved to the house's Wi-Fi from the admin page
    u2 = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/api/qr")).get("url", "")
    secs, got = wait_for(page, "#qr", u2, 25)
    note("3 address changes (house Wi-Fi)", secs is not None and u2 != u1, f"player says {u2!r}; TV code -> {got!r} after {secs} s")

    setip("")                                  # network lost
    page.wait_for_timeout(13000)
    got = read(page, "#qr")
    note("4 network lost", got == u2, f"TV keeps the last code -> {got!r}")

    # open mic on: the small "your song next" copy, and a trivia join picture, follow the main code
    state["openmic"] = True
    page.wait_for_timeout(2500)
    page.evaluate("""() => { const i = document.createElement("img"); i.id = "tqr"; i.style.display = "none"; document.body.appendChild(i); }""")
    vis = page.evaluate("() => !document.getElementById('nextQr').hidden")
    got = read(page, "#qr2")
    note("5 open mic copy shows the current code", vis and got == u2, f"shown {vis}; copy -> {got!r}")
    setip("10.0.0.23")                         # back, on a different network
    u3 = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/api/qr")).get("url", "")
    secs, got = wait_for(page, "#qr", u3, 25)
    note("6 back on another network", secs is not None, f"TV code -> {got!r} after {secs} s")
    page.wait_for_timeout(600)
    g2, g3 = read(page, "#qr2"), read(page, "#tqr")
    note("7 open mic copy follows", g2 == u3, f"-> {g2!r}")
    note("8 trivia copy follows", g3 == u3, f"-> {g3!r}")
    page.screenshot(path=os.path.join(tmp, "tv-openmic.png"))

    # same address again: nothing is redrawn (count draws for 25 s)
    page.evaluate("""() => { window.__n = 0; const c = document.getElementById("qr"), x = c.getContext("2d"), f = x.fillRect.bind(x);
        x.fillRect = function () { window.__n++; return f.apply(null, arguments); }; }""")
    page.wait_for_timeout(25000)
    n = page.evaluate("() => window.__n")
    note("9 same address: no redraw", n == 0, f"{n} drawing calls in 25 s")
    note("10 no page errors", not errs, f"{errs[:3]}")
    b.close()
proc.terminate()
print(f"== {player} ==  (screenshots and the player's log: {tmp})")
print("\n".join(res))
print("ALL PASS" if ok else "SOME FAILED")
