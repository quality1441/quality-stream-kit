from pathlib import Path

from playwright.sync_api import sync_playwright

frames = Path(__file__).resolve().parent
out_dir = frames.parent / "review"

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1400, "height": 1100})
    page.goto("http://127.0.0.1:50464/config-ui/", wait_until="networkidle")
    page.get_by_role("button", name="Setup").click()
    page.get_by_role("button", name="OBS").first.click()
    page.wait_for_timeout(500)
    page.locator("#fg-obs").evaluate(
        "el => { el.open = true; el.scrollIntoView({block: 'start'}); }"
    )
    page.wait_for_timeout(400)
    page.screenshot(path=str(frames / "setup-obs-playwright.png"), full_page=False)
    box = page.locator("#fg-obs").bounding_box()
    print("obs box", box)
    if box:
        page.screenshot(
            path=str(frames / "setup-obs-panel.png"),
            clip={
                "x": max(0, box["x"] - 12),
                "y": max(0, box["y"] - 8),
                "width": min(560, box["width"] + 24),
                "height": min(900, box["height"] + 40),
            },
        )
    browser.close()

from PIL import Image, ImageEnhance

panel = Image.open(frames / "setup-obs-panel.png").convert("RGB")
base = panel
if base.size[0] > 720:
    nh = int(base.size[1] * (720 / float(base.size[0])))
    base = base.resize((720, nh), Image.Resampling.LANCZOS)
bright = ImageEnhance.Brightness(base).enhance(1.06)
out = out_dir / "review-setup-obs.gif"
base.save(
    out,
    save_all=True,
    append_images=[bright, base],
    duration=900,
    loop=0,
    optimize=True,
)
base.save(out_dir / "review-setup-obs.png")
print("wrote", out, "KB", round(out.stat().st_size / 1024), "size", base.size)
