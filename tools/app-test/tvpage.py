"""Keeps the player's real TV page open in Chrome so songs really play.  python3 tvpage.py URL MINUTES"""
import sys, time
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required", "--mute-audio"])
    pg = b.new_page(viewport={"width": 1280, "height": 720})
    pg.goto(sys.argv[1], wait_until="domcontentloaded")
    time.sleep(float(sys.argv[2]) * 60)
