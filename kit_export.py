"""Export a portable kit folder or a full machine backup folder."""

from __future__ import annotations

import json
import os
import shutil
from datetime import datetime
from typing import Any

import bundle_config
import obs_setup
import streamerbot_pack

MODES = ("kit", "backup")
SB_FILENAME = "quality-stream-kit-alerts.sb"
DEFAULT_PARENT_NAME = "exports"

EXCLUDE_DIRS = ("__pycache__", ".git", "exports")
EXCLUDE_FILES = {"config.json", "deploy.local.json"}
EXCLUDE_EXTS = {".pyc", ".gif"}

REDACT_CONFIG_KEYS = ("youtubeApiKey",)


class KitExportError(ValueError):
    pass


def default_parent(root: str | None = None) -> str:
    base = root if root is not None else bundle_config.ROOT
    return os.path.join(os.path.abspath(base), DEFAULT_PARENT_NAME)


def _rel(path: str, root: str) -> str:
    return os.path.relpath(path, root).replace("\\", "/")


def _should_skip_file(relative: str, mode: str) -> bool:
    parts = relative.replace("\\", "/").split("/")
    if not parts or parts[0] == "":
        return True
    if parts[0] in EXCLUDE_DIRS:
        return True
    if any(part == "__pycache__" for part in parts):
        return True
    name = parts[-1]
    if name in EXCLUDE_FILES:
        return True
    _, ext = os.path.splitext(name)
    if ext.lower() in EXCLUDE_EXTS:
        return True
    if mode == "kit":
        if parts[0] == "chat" and len(parts) > 1 and parts[1] == "stats":
            return True
        if relative.replace("\\", "/") == "chat/chat-config.json":
            return True
    return False


def iter_kit_files(root: str, mode: str):
    root = os.path.abspath(root)
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = _rel(dirpath, root)
        if rel_dir == ".":
            rel_dir = ""
        # Prune excluded directories in-place.
        keep = []
        for name in list(dirnames):
            candidate = "%s/%s" % (rel_dir, name) if rel_dir else name
            candidate = candidate.replace("\\", "/")
            top = candidate.split("/", 1)[0]
            if name in EXCLUDE_DIRS or name == "__pycache__" or top in EXCLUDE_DIRS:
                continue
            if mode == "kit" and candidate.replace("\\", "/") in ("chat/stats",):
                continue
            keep.append(name)
        dirnames[:] = keep
        for name in filenames:
            relative = "%s/%s" % (rel_dir, name) if rel_dir else name
            relative = relative.replace("\\", "/")
            if _should_skip_file(relative, mode):
                continue
            yield relative, os.path.join(dirpath, name)


def redact_config(cfg: dict[str, Any]) -> dict[str, Any]:
    out = json.loads(json.dumps(cfg))
    for key in REDACT_CONFIG_KEYS:
        if key in out:
            out[key] = ""
    return out


def _write_json(path: str, data: Any) -> None:
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def write_brand_js_for(cfg: dict[str, Any], path: str) -> None:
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
    text = "window.QAULITY_CONFIG = %s;\n" % json.dumps(payload, ensure_ascii=False)
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def _stamp() -> str:
    return datetime.now().strftime("%Y-%m-%d-%H%M")


def _folder_name(mode: str) -> str:
    prefix = "quality-stream-kit-export" if mode == "kit" else "quality-stream-kit-backup"
    return "%s-%s" % (prefix, _stamp())


def _ports_line(cfg: dict[str, Any]) -> str:
    ports = cfg.get("ports") or {}
    return "chat %s, alerts %s, music %s" % (
        ports.get("chat", 8765),
        ports.get("alerts", 8766),
        ports.get("music", 8767),
    )


def _sb_line(cfg: dict[str, Any]) -> str:
    sb = cfg.get("streamerBot") or {}
    return "scene %s / source %s" % (
        sb.get("alertScene") or "Alerts Scene",
        sb.get("alertSource") or "Alerts",
    )


def build_install_text(cfg: dict[str, Any], mode: str, warnings: list[str]) -> str:
    ports = _ports_line(cfg)
    sb = _sb_line(cfg)
    title = "Quality Stream Kit - INSTALL" if mode == "kit" else "Quality Stream Kit - RESTORE"
    lines = [
        title,
        "",
        "This folder is a self-contained pack. Follow the steps below by hand.",
        "There is no one-click Apply; use the config GUI Setup buttons where noted.",
        "",
        "Back up first",
        "Duplicate or export your OBS scene collection, and backup/export Streamer.bot,",
        "before Create / update scenes, Create / update script, or importing the .sb.",
        "Kit Backup later does not replace those two restore points.",
        "",
        "OBS area vs config tool",
        "This export includes the config GUI, docs, tests, and export tools. OBS only",
        "needs the runtime folders and a few root files. Run deploy copies only that",
        "slice into the destination; keep editing in the pack folder.",
        "",
        "OBS runtime (what deploy copies):",
        "  layouts/",
        "  chat/",
        "  music/",
        "  alerts/",
        "  fonts/",
        "  qaulity_obs.py",
        "  bundle_config.py",
        "  scenes.py",
        "  config.json",
        "  config.js",
        "",
        "Left in the pack folder (not deployed):",
        "  config-ui/",
        "  config.cmd, config_gui.py",
        "  export.cmd, backup.cmd, kit_export.py",
        "  streamerbot_pack.py, obs_setup.py",
        "  tests, docs, README.md, CONFIG.md, and similar",
        "",
        "Import %s in Streamer.bot from anywhere; it does not need to live under OBS."
        % SB_FILENAME,
        "",
        "1. Back up OBS and Streamer.bot (see Back up first above).",
        "2. Put the OBS-area files above where OBS should load them, or keep this whole",
        "   folder and point deploy destination at it (Setup → OBS, or deploy.local.json).",
        "   Edit the pack in one folder; OBS loads the destination after deploy.",
        "3. Run config.cmd from this pack. Set destination, Run deploy (or deploy.cmd).",
        "4. In OBS: Tools → WebSocket Server. Save the password under Setup → OBS.",
        "5. Close OBS: Setup → OBS → Create / update script (deploys first if needed).",
        "6. Open OBS: Setup → OBS → Create / update scenes.",
        "7. In Streamer.bot: connect OBS under Servers/Clients.",
        "8. Import %s (group Quality Stream Kit). Alert target: %s."
        % (SB_FILENAME, sb),
        "   (Export kits include this file. A plain git clone must Download .sb from the GUI.)",
        "9. Save config, then check Streamer.bot ready.",
        "",
        "Ports in this pack: %s." % ports,
        "",
        "Still manual:",
        "- OBS VLC sources named like musicSources in config.json (see docs/next-steps.md)",
        "- Webcam / game / display capture on layout scenes",
        "- Streamer.bot reward-command Fetch URL actions (see docs/rewards.md)",
        "",
    ]
    if mode == "kit":
        lines.extend(
            [
                "Export kit notes:",
                "- youtubeApiKey and similar secrets were cleared for sharing.",
                "- chat/stats and chat/chat-config.json are not included.",
                "- deploy.local.json is not included (machine paths and WS password).",
                "",
            ]
        )
    else:
        lines.extend(
            [
                "Backup notes:",
                "- config.json and deploy.local.json are your live copies.",
                "- chat/chat-config.json and chat/stats/ are included when present.",
                "- OBS scene collection JSON is under obs/ when OBS was closed during backup.",
                "",
            ]
        )
    if warnings:
        lines.append("Warnings from this run:")
        for item in warnings:
            lines.append("- %s" % item)
        lines.append("")
    lines.append("After restore, run deploy.cmd (or work from this folder) before going live.")
    lines.append("")
    return "\n".join(lines)


def _copy_tree(root: str, out_dir: str, mode: str) -> int:
    count = 0
    for relative, source in iter_kit_files(root, mode):
        target = os.path.join(out_dir, relative.replace("/", os.sep))
        parent = os.path.dirname(target)
        if parent:
            os.makedirs(parent, exist_ok=True)
        shutil.copy2(source, target)
        count += 1
    return count


def _load_config(root: str) -> dict[str, Any]:
    path = os.path.join(root, "config.json")
    example = os.path.join(root, "config.example.json")
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as handle:
            raw = json.load(handle)
    elif os.path.isfile(example):
        with open(example, encoding="utf-8") as handle:
            raw = json.load(handle)
    else:
        raw = {}
    if not isinstance(raw, dict):
        raise KitExportError("config.json must be a JSON object")
    return bundle_config.normalize(raw)


def export_kit(
    root: str | None = None,
    parent: str | None = None,
    mode: str = "kit",
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if mode not in MODES:
        raise KitExportError("mode must be kit or backup")
    root = os.path.abspath(root if root is not None else bundle_config.ROOT)
    parent_dir = os.path.abspath(parent) if parent else default_parent(root)
    os.makedirs(parent_dir, exist_ok=True)
    out_dir = os.path.join(parent_dir, _folder_name(mode))
    if os.path.exists(out_dir):
        raise KitExportError("Output folder already exists: %s" % out_dir)
    os.makedirs(out_dir, exist_ok=True)

    warnings: list[str] = []
    copied = _copy_tree(root, out_dir, mode)

    if isinstance(config, dict):
        cfg = bundle_config.normalize(config)
    else:
        cfg = _load_config(root)
    if mode == "kit":
        cfg_out = redact_config(cfg)
    else:
        cfg_out = cfg
    _write_json(os.path.join(out_dir, "config.json"), cfg_out)
    write_brand_js_for(cfg_out, os.path.join(out_dir, "config.js"))

    pack = streamerbot_pack.build_pack(cfg_out)
    with open(os.path.join(out_dir, SB_FILENAME), "w", encoding="utf-8", newline="\n") as handle:
        handle.write(pack["importString"])
        if not pack["importString"].endswith("\n"):
            handle.write("\n")

    if mode == "backup":
        deploy_src = os.path.join(root, "deploy.local.json")
        if os.path.isfile(deploy_src):
            shutil.copy2(deploy_src, os.path.join(out_dir, "deploy.local.json"))
        else:
            warnings.append("deploy.local.json was missing; only the example is in this folder.")

        chat_cfg = os.path.join(root, "chat", "chat-config.json")
        if os.path.isfile(chat_cfg):
            dest_chat = os.path.join(out_dir, "chat", "chat-config.json")
            os.makedirs(os.path.dirname(dest_chat), exist_ok=True)
            shutil.copy2(chat_cfg, dest_chat)

        if obs_setup.obs_is_running():
            warnings.append(
                "OBS was running; scene collection JSON was not copied. Close OBS and run Backup again to include it."
            )
        else:
            try:
                collection = obs_setup.scene_collection_path()
                obs_dir = os.path.join(out_dir, "obs")
                os.makedirs(obs_dir, exist_ok=True)
                dest = os.path.join(obs_dir, os.path.basename(collection))
                shutil.copy2(collection, dest)
                meta = {
                    "sourcePath": collection,
                    "copiedAs": os.path.basename(collection),
                    "note": "Copy back into %%APPDATA%%/obs-studio/basic/scenes/ only when OBS is closed.",
                }
                _write_json(os.path.join(obs_dir, "scene-collection-meta.json"), meta)
            except obs_setup.ObsSetupError as exc:
                warnings.append("OBS scene collection was not copied: %s" % exc)
    else:
        # Ensure example deploy file exists (copied with tree if present).
        example_deploy = os.path.join(out_dir, "deploy.local.example.json")
        if not os.path.isfile(example_deploy):
            src = os.path.join(root, "deploy.local.example.json")
            if os.path.isfile(src):
                shutil.copy2(src, example_deploy)

    checklist_name = "INSTALL.txt" if mode == "kit" else "RESTORE.txt"
    with open(os.path.join(out_dir, checklist_name), "w", encoding="utf-8", newline="\n") as handle:
        handle.write(build_install_text(cfg_out, mode, warnings))

    return {
        "ok": True,
        "mode": mode,
        "path": out_dir,
        "filesCopied": copied,
        "warnings": warnings,
        "checklist": checklist_name,
        "streamerBotFile": SB_FILENAME,
    }


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Export or back up Quality Stream Kit")
    parser.add_argument(
        "mode",
        choices=MODES,
        help="kit = portable shareable folder; backup = full machine dump",
    )
    parser.add_argument(
        "--parent",
        default="",
        help="Parent folder for the timestamped dump (default: <repo>/exports)",
    )
    parser.add_argument(
        "--root",
        default="",
        help="Kit root (default: this repo)",
    )
    args = parser.parse_args(argv)
    root = args.root.strip() or bundle_config.ROOT
    parent = args.parent.strip() or None
    try:
        result = export_kit(root=root, parent=parent, mode=args.mode)
    except KitExportError as exc:
        print("ERROR:", exc)
        return 1
    print("Wrote", result["path"])
    for warning in result.get("warnings") or []:
        print("Warning:", warning)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
