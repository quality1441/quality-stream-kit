"""Record continuous Playwright videos of each feature and export motion GIFs + MP4s."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))

import bundle_config  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

frames = Path(__file__).resolve().parent
out_dir = frames.parent / "review"
video_dir = frames / "motion"
brand = root / "config.js"
backup = frames / "config.js.capture-backup"
base = "http://127.0.0.1:50464"

# Layouts are authored at 2560x1440; record full size, scale in ffmpeg.
VIEW_W, VIEW_H = 2560, 1440
CHAT_X, CHAT_Y, CHAT_W, CHAT_H = 2004, 128, 492, 1248

FFMPEG = shutil.which("ffmpeg") or (
    r"C:\Users\gunne\AppData\Local\Microsoft\WinGet\Packages"
    r"\yt-dlp.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe"
    r"\ffmpeg-N-125875-g5d4d3bdc61-win64-gpl\bin\ffmpeg.exe"
)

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


def run_ffmpeg(args):
    cmd = [FFMPEG, "-y", *args]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(
            "ffmpeg failed (%s):\n%s\n%s"
            % (proc.returncode, proc.stdout[-2000:], proc.stderr[-2000:])
        )


def export_media(webm: Path, stem: str, fps: int = 8, width: int = 560, tmax: float | None = None):
    """Write MP4 + palette GIF from a Playwright WebM."""
    out_dir.mkdir(parents=True, exist_ok=True)
    mp4 = out_dir / ("%s.mp4" % stem)
    gif = out_dir / ("%s.gif" % stem)
    trim = ["-t", str(tmax)] if tmax else []
    # Stable MP4 for sharing / README alternatives.
    run_ffmpeg(
        [
            *trim,
            "-i",
            str(webm),
            "-an",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-vf",
            "scale=%d:-2:flags=lanczos" % width,
            "-movflags",
            "+faststart",
            str(mp4),
        ]
    )
    # Two-pass palette GIF keeps motion readable without huge files.
    vf = (
        "fps=%d,scale=%d:-1:flags=lanczos,split[s0][s1];"
        "[s0]palettegen=max_colors=96:stats_mode=diff[p];"
        "[s1][p]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle"
        % (fps, width)
    )
    run_ffmpeg([*trim, "-i", str(webm), "-vf", vf, str(gif)])
    print(
        "%s: gif=%.0f KB mp4=%.0f KB"
        % (stem, gif.stat().st_size / 1024.0, mp4.stat().st_size / 1024.0)
    )
    return gif, mp4


def new_recording_page(browser, name: str):
    ctx = browser.new_context(
        viewport={"width": VIEW_W, "height": VIEW_H},
        record_video_dir=str(video_dir),
        record_video_size={"width": VIEW_W, "height": VIEW_H},
        device_scale_factor=1,
    )
    page = ctx.new_page()
    page._qa_name = name  # type: ignore[attr-defined]
    page._qa_ctx = ctx  # type: ignore[attr-defined]
    return page


def finish_recording(page) -> Path:
    name = page._qa_name  # type: ignore[attr-defined]
    ctx = page._qa_ctx  # type: ignore[attr-defined]
    video = page.video
    page.close()
    ctx.close()
    dest = video_dir / ("%s.webm" % name)
    video.save_as(str(dest))
    # Drop Playwright's random filename if still present.
    try:
        raw = Path(video.path())
        if raw.exists() and raw.resolve() != dest.resolve():
            raw.unlink(missing_ok=True)
    except Exception:
        pass
    print("recorded", dest.name, "%.0f KB" % (dest.stat().st_size / 1024.0))
    return dest


def paint_stage(page):
    page.evaluate(
        """() => {
          document.documentElement.style.background = '#07080a';
          document.body.style.background = '#07080a';
        }"""
    )


def force_alert_fireworks(page):
    script = """() => {
      if (typeof alertSettings !== 'undefined') {
        alertSettings.fireworks = true;
        alertSettings.fireworksOn = [
          'follow','sub','resub','member','raid','gift','cheer','donation','superchat'
        ];
      }
    }"""
    page.evaluate(script)
    for frame in page.frames:
        try:
            frame.evaluate(script)
        except Exception:
            pass


def inject_chat_column(page):
    page.evaluate(
        """({ src, x, y, w, h }) => {
          const old = document.getElementById('qa-review-chat');
          if (old) old.remove();
          const frame = document.createElement('iframe');
          frame.id = 'qa-review-chat';
          frame.src = src;
          frame.setAttribute('scrolling', 'no');
          frame.style.cssText = [
            'position:fixed',
            'left:' + x + 'px',
            'top:' + y + 'px',
            'width:' + w + 'px',
            'height:' + h + 'px',
            'border:0',
            'z-index:40',
            'background:transparent',
            'pointer-events:none',
            'overflow:hidden'
          ].join(';');
          document.body.appendChild(frame);
        }""",
        {
            # Full demo feed (not overlay Samples), column chrome included.
            "src": "%s/chat.html?demo=1" % base,
            "x": CHAT_X,
            "y": CHAT_Y,
            "w": CHAT_W,
            "h": CHAT_H,
        },
    )


def inject_alert_overlay(page):
    page.evaluate(
        """(src) => {
          const old = document.getElementById('qa-review-alert');
          if (old) old.remove();
          const frame = document.createElement('iframe');
          frame.id = 'qa-review-alert';
          frame.src = src;
          frame.style.cssText = [
            'position:fixed',
            'inset:0',
            'width:100%',
            'height:100%',
            'border:0',
            'z-index:50',
            'background:transparent',
            'pointer-events:none'
          ].join(';');
          document.body.appendChild(frame);
        }""",
        "%s/alert.html?demo=1&overlay=1" % base,
    )


def main():
    if not Path(FFMPEG).exists():
        raise SystemExit("ffmpeg not found; install it or update FFMPEG path in capture_motion.py")

    video_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    shutil.copy2(brand, backup)
    clips = {}
    try:
        write_demo_brand()
        # Give the GUI a beat to notice brand change if it is watching files.
        time.sleep(0.4)

        with sync_playwright() as p:
            browser = p.chromium.launch()

            # --- Layouts: continuous motion while cycling scenes ---
            page = new_recording_page(browser, "layouts")
            layouts = [
                ("brb", "/layouts/brb.html"),
                ("starting-soon", "/layouts/starting-soon.html"),
                ("just-chatting", "/layouts/just-chatting.html"),
                ("stream-ending", "/layouts/stream-ending.html"),
            ]
            for name, path in layouts:
                page.goto(base + path, wait_until="networkidle")
                paint_stage(page)
                page.wait_for_timeout(2800)
            clips["layouts"] = finish_recording(page)

            # --- Credits: live reel scroll ---
            page = new_recording_page(browser, "credits")
            # rate=6: live pace barely clears the heading in ~30s; this shows most cards.
            # ~20s is about one full pass before the reel loops.
            page.goto(base + "/endscreen.html?demo=1&rate=6", wait_until="networkidle")
            paint_stage(page)
            page.wait_for_timeout(20000)
            clips["credits"] = finish_recording(page)

            # --- Chat: messages + confetti over BRB ---
            page = new_recording_page(browser, "chat")
            page.goto(base + "/layouts/brb.html", wait_until="networkidle")
            paint_stage(page)
            inject_chat_column(page)
            # Full samples at 420ms ≈ 14 * 420 + confetti settle.
            page.wait_for_timeout(9000)
            clips["chat"] = finish_recording(page)

            # --- Alerts: demo cycle with fireworks over BRB ---
            page = new_recording_page(browser, "alerts")
            page.goto(base + "/layouts/brb.html", wait_until="networkidle")
            paint_stage(page)
            inject_alert_overlay(page)
            page.wait_for_timeout(800)
            force_alert_fireworks(page)
            # Demo cycle is ~4.6s; cover a solid mix of follows / subs / raid / gifts.
            page.wait_for_timeout(28000)
            clips["alerts"] = finish_recording(page)

            browser.close()
    finally:
        if backup.exists():
            shutil.copy2(backup, brand)
            backup.unlink(missing_ok=True)
        bundle_config.write_brand_js()

    # Export per-feature media (compact GIF + MP4).
    export_media(clips["layouts"], "review-layouts", fps=8, width=560)
    export_media(clips["credits"], "review-credits", fps=8, width=560, tmax=20)
    export_media(clips["chat"], "review-chat", fps=8, width=560)
    export_media(clips["alerts"], "review-alerts", fps=8, width=560, tmax=22)

    # Combined demo from the scaled MP4s (same size / codec).
    concat_list = video_dir / "demo-concat.txt"
    mp4s = [
        out_dir / "review-layouts.mp4",
        out_dir / "review-chat.mp4",
        out_dir / "review-credits.mp4",
        out_dir / "review-alerts.mp4",
    ]
    concat_list.write_text(
        "".join("file '%s'\n" % p.as_posix().replace("'", r"'\''") for p in mp4s),
        encoding="utf-8",
    )
    demo_mp4 = out_dir / "review-demo.mp4"
    run_ffmpeg(
        [
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_list),
            "-c",
            "copy",
            str(demo_mp4),
        ]
    )
    vf = (
        "fps=8,scale=560:-1:flags=lanczos,split[s0][s1];"
        "[s0]palettegen=max_colors=96:stats_mode=diff[p];"
        "[s1][p]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle"
    )
    demo_gif = out_dir / "review-demo.gif"
    run_ffmpeg(["-i", str(demo_mp4), "-vf", vf, str(demo_gif)])
    print(
        "review-demo: gif=%.0f KB mp4=%.0f KB"
        % (demo_gif.stat().st_size / 1024.0, demo_mp4.stat().st_size / 1024.0)
    )
    print("done")


if __name__ == "__main__":
    main()
