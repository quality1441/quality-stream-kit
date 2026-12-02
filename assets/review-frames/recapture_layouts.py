"""Capture rich demo frames (layouts, credits beats, alerts) and rebuild review GIFs."""

from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path
from urllib.parse import urlencode

from PIL import Image

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))

import bundle_config  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

frames = Path(__file__).resolve().parent
out_dir = frames.parent / "review"
brand = root / "config.js"
backup = frames / "config.js.capture-backup"
base = "http://127.0.0.1:50464"

example = json.loads((root / "config.example.json").read_text(encoding="utf-8"))
cfg = bundle_config.normalize(example)
cfg["theme"]["background"] = "#07080a"
cfg["theme"]["backgroundOpacity"] = 100
cfg["theme"]["orbs"] = True
cfg["theme"]["glow"] = True
cfg["theme"]["motes"] = True
cfg["theme"]["useThemeColors"] = False


def write_demo_brand():
    payload = {
        "channelName": cfg["channelName"],
        "channelMark": cfg["channelMark"],
        "tagline": cfg["tagline"],
        "theme": cfg["theme"],
        "layoutChat": cfg["layoutChat"],
        "layoutGame": cfg["layoutGame"],
        "alertsEnabled": cfg.get("alertsEnabled", True),
        "momentsEnabled": cfg.get("momentsEnabled", True),
        "perks": cfg["perks"],
        "credits": cfg["credits"],
        "alerts": cfg["alerts"],
        "rewardAlerts": cfg["rewardAlerts"],
        "messageLife": cfg["messageLife"],
        "messageFade": cfg["messageFade"],
    }
    brand.write_text(
        "window.QAULITY_CONFIG = %s;\n" % json.dumps(payload, ensure_ascii=False),
        encoding="utf-8",
        newline="\n",
    )


def load_scaled(path, width=960):
    img = Image.open(path).convert("RGB")
    w, h = img.size
    if w > width:
        nh = int(h * (width / float(w)))
        img = img.resize((width, nh), Image.Resampling.LANCZOS)
    return img


def save_gif(paths, out_name, duration=1400, width=960):
    images = [load_scaled(p, width) for p in paths]
    tw = max(i.size[0] for i in images)
    th = max(i.size[1] for i in images)
    padded = []
    for img in images:
        canvas = Image.new("RGB", (tw, th), (7, 8, 10))
        canvas.paste(img, ((tw - img.size[0]) // 2, (th - img.size[1]) // 2))
        padded.append(canvas)
    out = out_dir / out_name
    padded[0].save(
        out,
        save_all=True,
        append_images=padded[1:],
        duration=duration,
        loop=0,
        optimize=True,
    )
    print("%s: %.0f KB, %s frames, %s" % (out.name, out.stat().st_size / 1024.0, len(padded), padded[0].size))


def paint_stage(page):
    page.evaluate(
        """() => {
          document.documentElement.style.background = '#07080a';
          document.body.style.background = '#07080a';
        }"""
    )


shutil.copy2(brand, backup)
try:
    write_demo_brand()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 2560, "height": 1440})

        layouts = [
            ("brb", "/layouts/brb.html"),
            ("starting-soon", "/layouts/starting-soon.html"),
            ("just-chatting", "/layouts/just-chatting.html"),
            ("stream-ending", "/layouts/stream-ending.html"),
        ]
        for name, path in layouts:
            page.goto(base + path, wait_until="networkidle")
            page.wait_for_timeout(1800)
            out = frames / ("layout-%s.png" % name)
            page.screenshot(path=str(out), full_page=False)
            print("layout", name, out.stat().st_size)

        # Credits: several beats while the demo reel plays (past the sticky totals).
        page.goto(base + "/endscreen.html?demo=1", wait_until="networkidle")
        credit_waits_ms = [2000, 12000, 22000, 32000, 42000, 52000, 62000]
        credit_paths = []
        prev_wait = 0
        for index, wait_ms in enumerate(credit_waits_ms, start=1):
            page.wait_for_timeout(wait_ms - prev_wait)
            prev_wait = wait_ms
            out = frames / ("credits-%02d.png" % index)
            page.screenshot(path=str(out), full_page=False)
            credit_paths.append(out)
            print("credits", index, out.stat().st_size)

        # Alert samples: center the card, then re-fire so fireworks bloom during the shot.
        # Default config only puts fireworks on raid / resub / gift; capture forces them on.
        alert_page = browser.new_page(viewport={"width": 1280, "height": 720})
        alert_samples = [
            ("follow", {"type": "follow", "name": "Moss", "id": "1"}),
            ("sub", {"type": "sub", "name": "Juniper", "tier": "2", "id": "2"}),
            ("raid", {"type": "raid", "name": "Pell", "count": "42", "id": "3"}),
            ("cheer", {"type": "cheer", "name": "Juniper", "amount": "500", "id": "4"}),
            ("donation", {"type": "donation", "name": "Ben", "amount": "$10.00", "id": "5"}),
            ("gift", {"type": "gift", "name": "Moss", "count": "5", "id": "6"}),
        ]
        alert_paths = []
        for name, query in alert_samples:
            url = "%s/alert.html?%s" % (base, urlencode(query))
            alert_page.goto(url, wait_until="networkidle")
            alert_page.evaluate(
                """() => {
                  document.documentElement.style.background = '#07080a';
                  document.body.style.background = '#07080a';
                  document.body.classList.remove('placed', 'overlay');
                  document.body.classList.add('demo');
                  const slot = document.querySelector('.slot');
                  if (slot) {
                    slot.style.left = '50%';
                    slot.style.top = '42%';
                    slot.style.transform = 'translate(-50%, -50%) scale(1.55)';
                  }
                  // Stream defaults only firework a few kinds; force them for demo frames.
                  if (typeof alertSettings !== 'undefined') {
                    alertSettings.fireworks = true;
                    alertSettings.fireworksOn = [
                      'follow','sub','resub','member','raid','gift','cheer','donation','superchat'
                    ];
                  }
                  if (typeof show === 'function') {
                    show(new URLSearchParams(location.search));
                  }
                }"""
            )
            # Shells rise ~320ms; sparks are brightest around 500-800ms after show.
            alert_page.wait_for_timeout(700)
            out = frames / ("alert-%s.png" % name)
            alert_page.screenshot(path=str(out), full_page=False)
            alert_paths.append(out)
            print("alert", name, out.stat().st_size)
        alert_page.close()

        browser.close()
finally:
    if backup.exists():
        shutil.copy2(backup, brand)
        backup.unlink(missing_ok=True)
    bundle_config.write_brand_js()

out_dir.mkdir(parents=True, exist_ok=True)

layout_paths = [
    frames / "layout-brb.png",
    frames / "layout-starting-soon.png",
    frames / "layout-just-chatting.png",
    frames / "layout-stream-ending.png",
]
credit_paths = sorted(frames.glob("credits-*.png"))
alert_paths = [
    frames / "alert-follow.png",
    frames / "alert-sub.png",
    frames / "alert-raid.png",
    frames / "alert-cheer.png",
    frames / "alert-donation.png",
    frames / "alert-gift.png",
]

# Composite alerts onto BRB so fireworks read against the stream look (not a black void).
bg = Image.open(frames / "layout-brb.png").convert("RGBA").resize(
    (1280, 720), Image.Resampling.LANCZOS
)
composited = []
for path in alert_paths:
    alert = Image.open(path).convert("RGBA")
    if alert.size != bg.size:
        alert = alert.resize(bg.size, Image.Resampling.LANCZOS)
    pixels = []
    for r, g, b, a in alert.getdata():
        # Key only near-pure stage black; keep firework sparks and glow.
        if r < 10 and g < 10 and b < 10:
            pixels.append((0, 0, 0, 0))
        else:
            pixels.append((r, g, b, 255))
    alert.putdata(pixels)
    canvas = bg.copy()
    canvas.alpha_composite(alert)
    out = frames / ("alert-on-%s" % path.name.replace("alert-", ""))
    rgb = canvas.convert("RGB")
    rgb.save(out)
    composited.append(out)

save_gif(layout_paths, "review-layouts.gif", duration=1500)
save_gif(credit_paths, "review-credits.gif", duration=1200)
save_gif(composited, "review-alerts.gif", duration=1100)
save_gif(
    layout_paths + credit_paths + composited,
    "review-demo.gif",
    duration=1100,
)
print("done")
