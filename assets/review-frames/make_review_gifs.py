from pathlib import Path

from PIL import Image, ImageEnhance

root = Path(__file__).resolve().parents[1]
frames_dir = Path(__file__).resolve().parent
out_dir = root / "review"
out_dir.mkdir(parents=True, exist_ok=True)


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
        canvas = Image.new("RGB", (tw, th), (18, 21, 26))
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


layout_paths = [
    frames_dir / "layout-brb.png",
    frames_dir / "layout-starting-soon.png",
    frames_dir / "layout-just-chatting.png",
    frames_dir / "layout-stream-ending.png",
]
save_gif(layout_paths, "review-layouts.gif", duration=1600, width=960)

demo_paths = layout_paths + [frames_dir / "endscreen.png"]
save_gif(demo_paths, "review-demo.gif", duration=1500, width=960)

setup = Image.open(frames_dir / "setup-obs.png").convert("RGB")
w, h = setup.size
focus = setup.crop((0, 0, min(w, 720), h))
focus_a = ImageEnhance.Brightness(focus).enhance(1.0)
focus_b = ImageEnhance.Brightness(focus).enhance(1.08)
target_w = min(720, focus_a.size[0])
target_h = int(focus_a.size[1] * (target_w / float(focus_a.size[0])))
focus_a = focus_a.resize((target_w, target_h), Image.Resampling.LANCZOS)
focus_b = focus_b.resize(focus_a.size, Image.Resampling.LANCZOS)
out = out_dir / "review-setup-obs.gif"
focus_a.save(
    out,
    save_all=True,
    append_images=[focus_b, focus_a],
    duration=900,
    loop=0,
    optimize=True,
)
print("%s: %.0f KB, frames=3, %s" % (out.name, out.stat().st_size / 1024.0, focus_a.size))

setup_scaled = load_scaled(frames_dir / "setup-obs.png", 900)
setup_scaled.save(out_dir / "review-setup-obs.png")
print("wrote review-setup-obs.png")
