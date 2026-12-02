"""Capture chat demo beats and rebuild review-chat / review-demo GIFs."""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))

frames = Path(__file__).resolve().parent
out_dir = frames.parent / "review"
base = "http://127.0.0.1:50464"

# Chat column on 2560x1440 layouts (from obs_setup).
CHAT_X, CHAT_Y, CHAT_W, CHAT_H = 2004.0, 120.0, 492, 1248


def load_scaled(path, width=960):
    img = Image.open(path).convert("RGB")
    w, h = img.size
    if w > width:
        nh = int(h * (width / float(w)))
        img = img.resize((width, nh), Image.Resampling.LANCZOS)
    return img


def save_gif(paths, out_name, duration=1100, width=960):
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
    print("%s: %.0f KB, %s frames" % (out.name, out.stat().st_size / 1024.0, len(padded)))


with sync_playwright() as p:
    browser = p.chromium.launch()
    # Standalone chat feed (full column look).
    page = browser.new_page(viewport={"width": 492, "height": 1248})
    page.goto(base + "/chat.html?demo=1", wait_until="networkidle")
    # 14 samples * 420ms, plus a little settle.
    waits = [800, 2200, 4000, 6200]
    chat_col_paths = []
    prev = 0
    for index, wait_ms in enumerate(waits, start=1):
        page.wait_for_timeout(wait_ms - prev)
        prev = wait_ms
        out = frames / ("chat-col-%02d.png" % index)
        page.screenshot(path=str(out), full_page=False)
        chat_col_paths.append(out)
        print("chat-col", index, out.stat().st_size)

    # Overlay chat on BRB at the real column position.
    overlay = browser.new_page(viewport={"width": 492, "height": 1248})
    overlay.goto(base + "/chat.html?demo=1&overlay=1&page=hold", wait_until="networkidle")
    overlay.wait_for_timeout(7000)
    chat_overlay = frames / "chat-overlay-full.png"
    overlay.screenshot(path=str(chat_overlay), full_page=False)

    brb = Image.open(frames / "layout-brb.png").convert("RGBA")
    if brb.size != (2560, 1440):
        brb = brb.resize((2560, 1440), Image.Resampling.LANCZOS)
    chat_img = Image.open(chat_overlay).convert("RGBA")
    if chat_img.size != (CHAT_W, CHAT_H):
        chat_img = chat_img.resize((CHAT_W, CHAT_H), Image.Resampling.LANCZOS)

    # Progressive fills: paste earlier column captures too.
    on_layout = []
    for index, col in enumerate(chat_col_paths, start=1):
        canvas = brb.copy()
        piece = Image.open(col).convert("RGBA")
        if piece.size != (CHAT_W, CHAT_H):
            piece = piece.resize((CHAT_W, CHAT_H), Image.Resampling.LANCZOS)
        # Drop near-black stage so layout shows through gaps.
        pixels = []
        for r, g, b, a in piece.getdata():
            if r < 18 and g < 14 and b < 10:
                pixels.append((0, 0, 0, 0))
            else:
                pixels.append((r, g, b, 255))
        piece.putdata(pixels)
        canvas.alpha_composite(piece, (int(CHAT_X), int(CHAT_Y)))
        out = frames / ("chat-on-brb-%02d.png" % index)
        canvas.convert("RGB").save(out)
        on_layout.append(out)
        print("chat-on-brb", index, out.stat().st_size)

    # Final full overlay sample as last beat.
    canvas = brb.copy()
    piece = chat_img.copy()
    pixels = []
    for r, g, b, a in piece.getdata():
        if a < 8 or (r < 12 and g < 12 and b < 12 and a < 40):
            pixels.append((0, 0, 0, 0))
        else:
            pixels.append((r, g, b, a if a < 250 else 255))
    piece.putdata(pixels)
    canvas.alpha_composite(piece, (int(CHAT_X), int(CHAT_Y)))
    final = frames / "chat-on-brb-05.png"
    canvas.convert("RGB").save(final)
    on_layout.append(final)
    print("chat-on-brb final", final.stat().st_size)

    browser.close()

out_dir.mkdir(parents=True, exist_ok=True)
save_gif(on_layout, "review-chat.gif", duration=1200)

layout_paths = [
    frames / "layout-brb.png",
    frames / "layout-starting-soon.png",
    frames / "layout-just-chatting.png",
    frames / "layout-stream-ending.png",
]
credit_paths = sorted(frames.glob("credits-*.png"))
alert_paths = sorted(frames.glob("alert-on-*.png"))
save_gif(
    layout_paths + on_layout + credit_paths + alert_paths,
    "review-demo.gif",
    duration=1000,
)
print("done")
