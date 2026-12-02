# Setup

Full install path for Quality Stream Kit. Short path: [README Quick start](../README.md#quick-start). After that: [Next steps](next-steps.md).

**Windows** is the supported ship path (`.cmd`, PowerShell deploy). You need [OBS Studio](https://obsproject.com/) with WebSocket Server (v5), [Streamer.bot](https://streamer.bot/) for the live alerts pack, and Python 3 for the config GUI and for **Tools → Scripts** in OBS.

## Back up first

Do this before Create / update scenes, Create / update script, or importing the alert `.sb`.

- **OBS:** Scene Collection → **Duplicate** (or export/backup the current collection). Script registration edits the collection while OBS is closed; a duplicate is the easy restore point.
- **Streamer.bot:** Use Streamer.bot’s backup/export before Import of the Quality Stream Kit pack or before rewiring reward Fetch URL actions.
- **Kit Backup (optional, later):** After the pack works, Setup → **Backup** (or `backup.cmd`) saves kit config and local state. That does **not** replace an OBS collection duplicate or a Streamer.bot backup.

## Repo folder vs OBS destination

Edit brand and run `config.cmd` from the **pack folder** (clone or unzip). Set **deploy destination** to the folder OBS should load. **Run deploy** (or `deploy.cmd`) copies only the OBS runtime (`layouts/`, `chat/`, `music/`, `alerts/`, `fonts/`, plus `qaulity_obs.py`, `bundle_config.py`, `scenes.py`, and config). Create / update scenes or script will deploy first if that pack is missing.

## Steps

1. Get the pack (clone or ZIP) on Windows.
2. Back up OBS and Streamer.bot (above).
3. Double-click `config.cmd` (creates `config.json` from the example if needed). Set `channelName`, `channelMark`, `tagline`, `twitchChannel`, and optional `youtubeChannelId`. Use **Features** for masters. Key list: [CONFIG.md](../CONFIG.md).
4. In **Setup → OBS**, set deploy destination and WebSocket settings, then save. Or copy `deploy.local.example.json` to `deploy.local.json` and edit by hand.
5. Click **Run deploy** (or `deploy.cmd`). Existing `config.json` at the destination is left alone.
6. In OBS, enable **Tools → WebSocket Server**. Close OBS → **Create / update script** (deploys first if needed) → open OBS again. If **Tools → Scripts** has no Python path, set it (`py -0p` in PowerShell).
7. With OBS open, **Create / update scenes**. Only missing scene names are created; existing names are skipped.
8. Streamer.bot: connect OBS under **Servers/Clients**. In Setup → Streamer.bot, **Download .sb** (built by the GUI; not a file in the git repo), Import, then check Streamer.bot ready. Details: [alerts.md](alerts.md).

You can still add the script and click **Create starter scenes** from the script properties by hand if you prefer.

## Export kit and Backup

Setup → **Export & backup** (or `export.cmd` / `backup.cmd`) writes a timestamped folder under `exports/` (or a parent path you choose):

- **Export kit**: portable pack for another machine or a friend. Includes redacted `config.json`, a **generated** `quality-stream-kit-alerts.sb`, and `INSTALL.txt`. Skips `chat/stats`, `chat/chat-config.json`, and `deploy.local.json`.
- **Backup**: full dump for this PC. Keeps live `config.json`, `deploy.local.json`, `chat/chat-config.json` and `chat/stats/` when present, the `.sb`, and `RESTORE.txt`. If OBS is closed, also copies the current scene collection JSON under `obs/`.

A fresh clone does not contain an `.sb`; use **Download .sb** in the GUI. An Export kit folder does include one for the person receiving the pack.

Follow the checklist in the folder. **Run deploy** copies only the OBS runtime (`layouts/`, `chat/`, `music/`, `alerts/`, `fonts/`, and a few root files). Config GUI, docs, and tests stay in the pack folder.

Do not also run `chat_server.py` or `alerts_server.py` while the OBS script is loaded. They use the same ports.

After you edit `config.json` in the pack folder, Run deploy again (or edit inside the destination and **Restart services**). Refresh layout browser sources to see brand and theme changes. Now playing stays loaded so its hotkeys are kept.

## Config and Features

`config.json` is brand, connections, theme, feature masters, scene flags, credits copy, perks, and alerts. Use `config.cmd` or edit by hand. Full key reference: [CONFIG.md](../CONFIG.md).

**Features** (GUI tab, or these keys): `chatEnabled`, `musicEnabled`, `alertsEnabled`, `momentsEnabled`, `perks.enabled`, `credits.enabled`. Off skips new OBS sources for that system where Create / update scenes would add them, turns off moments chat commands when `momentsEnabled` is false, skips every credits banner when `credits.enabled` is false, and locks the matching preview overlays and Fire buttons. `perks.enabled: false` also hides prize labels and reward alerts. Fine-grained banners and per-scene chrome stay under **Scenes** and **End of stream**.

`deploy.local.json` is only this machine’s destination and optional OBS WebSocket settings. It stays out of git, with `config.json` and `chat/stats/`.

## What OBS loads

| Piece | Where |
| --- | --- |
| Script | `qaulity_obs.py` |
| Just Chatting, Be Right Back, Starting Soon, Stream Ending | local files in `layouts/`, browser source **2560×1440** |
| Chat | `http://127.0.0.1:8765/chat.html` |
| Alerts | `http://127.0.0.1:8766/alert.html`, full canvas (card size from `alerts.width` / `height`) |
| Reward alert | `http://127.0.0.1:8765/rewardalert.html`, full canvas (source `RewardAlerts`, when perks are on) |
| Credits | `http://127.0.0.1:8765/endscreen.html` (honors `credits.enabled`) |
| Now playing | browser bar when music is enabled; needs your VLC sources (see [next-steps.md](next-steps.md)) |

Ports follow `config.json` when you change them. The table is the defaults.

On a canvas smaller than 2560×1440, Create / update scenes scales positions to the current canvas. The layout pages themselves are still drawn at 2560×1440.

Chat is one browser source shared by the scenes, so the list survives a scene change. Leave **Shutdown source when not visible** and **Refresh browser when scene becomes active** unchecked on chat. Set **Page permissions** to **Read access to user information (current Scene Collection, Transitions)**. Hold scenes keep lines up; others fade after `messageLife` seconds.

Credits use **Shutdown source when not visible** on, so each cut to Stream Ending replays the scroll. Keep Chat above Credits if that column should stay visible.

If a browser source is gray instead of transparent, set Custom CSS on that source:

```css
body { background-color: rgba(0, 0, 0, 0); margin: 0; overflow: hidden; }
```

## Now playing

`LoFi` and `High Intensity` (or your `musicSources` names) should start paused when OBS opens once those VLC sources exist. Ctrl+Shift+Right and Ctrl+Shift+Left move only the playlist that is playing.

## YouTube quota

Chat from the website does not spend the Data API quota. The key is used only if that website feed breaks. Viewers, Super Chats, gifted memberships, new memberships, and moment links stay on the website path. The free quota is 10,000 units per day, and it resets at midnight Pacific time.
