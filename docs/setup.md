# Setup

Full install path for Quality Stream Kit. For a short path, see the [README Quick start](../README.md#quick-start).

Requirements: [OBS Studio](https://obsproject.com/) with WebSocket Server (v5), [Streamer.bot](https://streamer.bot/) for the live alerts pack, and Python 3 for the OBS script and config GUI.

## Steps

1. Copy `config.example.json` to `config.json`, or double-click `config.cmd` to create it and open the config GUI (no OBS required). The GUI edits every `config.json` key, previews layouts and overlays, and refreshes `config.js`. Use **Features** for masters (chat, Now Playing, stream alerts, perks / reward alerts, moments, credits). Manual key list: [CONFIG.md](../CONFIG.md).
2. Set `channelName`, `channelMark`, and `tagline`. Those are the name on Be Right Back, Starting Soon, and Stream Ending.
3. `twitchChannel` is the login in the channel URL, with no `#`.
4. `youtubeChannelId` starts with `UC`. Leave it blank to turn YouTube chat off. `youtubeApiKey` is optional. Chat is read from the YouTube website first. The key is only the backup if that feed breaks, and it is the only thing that spends YouTube Data API quota. This pack does not call that API for viewers, credits, or moment links.
5. `musicSources` must match the VLC source names in OBS. The defaults are `LoFi` and `High Intensity`.
6. Copy `deploy.local.example.json` to `deploy.local.json` and set `destination` to the folder OBS should use. Optional `obsWebsocket` holds the OBS WebSocket host, port, and password for the config GUI (not committed). The destination only needs the OBS-area folders listed in `INSTALL.txt` if you keep the config GUI elsewhere.
7. Run `deploy.cmd`. That copies the pack, leaves an existing `config.json` alone, and refreshes `config.js` from it.
8. In OBS, enable **Tools → WebSocket Server**. Open the config GUI (`config.cmd`), go to **Setup → OBS**, paste the WebSocket password, then with OBS open click **Create / update scenes**. That adds only what **Features** and **Scenes → Create in OBS** allow (layouts, `Alerts Scene`, Chat, Now Playing, Alerts, RewardAlerts) when those names are missing. Existing OBS scenes are never deleted.
9. Close OBS. In the config GUI click **Create / update script**. That registers `qaulity_obs.py` in the current scene collection (and removes old separate `chat_obs` / `alerts_obs` / `music_obs` entries). Open OBS again. If the Python path under **Tools → Scripts** is empty, set it to `python.exe` (`py -0p` in PowerShell prints the path).

You can still add the script and click **Create starter scenes** from the script properties by hand if you prefer.

Import the Streamer.bot alert pack next. See [Alerts](alerts.md).

## Export kit and Backup

Setup → **Export & backup** (or double-click `export.cmd` / `backup.cmd`) writes a timestamped folder under `exports/` (or a parent path you choose):

- **Export kit**: portable pack for another machine or a friend. Includes `config.json` with secrets cleared, `quality-stream-kit-alerts.sb`, and `INSTALL.txt`. Skips `chat/stats`, `chat/chat-config.json`, and `deploy.local.json`.
- **Backup**: full dump for this PC. Keeps live `config.json`, `deploy.local.json`, `chat/chat-config.json`, `chat/stats/`, the `.sb`, and `RESTORE.txt`. If OBS is closed, also copies the current scene collection JSON under `obs/`.

Follow the checklist in the folder. It names the OBS-area folders (`layouts/`, `chat/`, `music/`, `alerts/` and a few root files) if you want a lean destination without the config GUI and docs. There is no one-click Apply; use the existing Setup OBS and Streamer.bot buttons after you point OBS at the pack.

Do not also run `chat_server.py` or `alerts_server.py` while the OBS script is loaded. They use the same ports.

After you edit `config.json`, run `deploy.cmd` again, or select the script and click **Restart services**. That reloads chat and alerts, and rewrites `config.js`. Refresh a layout browser source to see a new channel name. Now playing stays loaded so its hotkeys are kept.

## Config and Features

`config.json` is brand, connections, theme, feature masters, scene flags, credits copy, perks, and alerts. Use `config.cmd` or edit the file by hand. Full key reference: [CONFIG.md](../CONFIG.md).

**Features** (GUI tab, or these keys): `chatEnabled`, `musicEnabled`, `alertsEnabled`, `momentsEnabled`, `perks.enabled`, `credits.enabled`. Off skips new OBS sources for that system where Create / update scenes would add them, turns off moments chat commands when `momentsEnabled` is false, skips every credits banner when `credits.enabled` is false, and locks the matching preview overlays and Fire buttons. `perks.enabled: false` also hides prize labels and reward alerts. Fine-grained banners and per-scene chrome stay under **Scenes** and **End of stream**.

Edit `credits.cards` to show or rename each banner, change `credits.thanks` / `credits.soon` for the end message, and use `alerts` / `rewardAlerts` for card position, titles, hold time, and fireworks.

`theme` is the shared palette and the motion on Be Right Back, Starting Soon, Stream Ending, Just Chatting, and the Now Playing line. The defaults are the rose, gold, and blue look. Brand color fields (`nameColor`, `markColor`, `sceneNameColor`, `taglineColor`) and `backgroundOpacity` live under Look. After you edit theme or brand colors, run `deploy.cmd` again, or click **Restart services**, then refresh those browser sources. Theme keys are listed in [CONFIG.md](../CONFIG.md).

Preview the Now Playing line at `http://127.0.0.1:8767/now-playing.html?demo=1` while the script is running.

Finer layout still stays in CSS:

- `chat/chat.css` for the chat list (`--chat-size`, `--name-color`, `--message-color`, and the rest at the top of that file). On-screen time is `messageLife` / `messageFade` in `config.json`
- `chat/endscreen.css` for the winner bars (`--banner-bits`, `--banner-superchat`, `--banner-gifts`, `--banner-memberships`, `--banner-chat`, `--banner-moment`, and `--banner-ink` for the type on those bars)
- `layouts/frame.css` for spacing and type on the scene frames
- `alerts/alert.html` for the alert card

`deploy.local.json` is only this machine's copy destination. It stays out of git, with `config.json` and `chat/stats/`.

## What OBS loads

| Piece | Where |
| --- | --- |
| Script | `qaulity_obs.py` |
| Just Chatting, Be Right Back, Starting Soon, Stream Ending | local files in `layouts/`, browser source **2560×1440** |
| Chat | `http://127.0.0.1:8765/chat.html` |
| Alerts | `http://127.0.0.1:8766/alert.html`, full canvas (card size from `alerts.width` / `height`) |
| Reward alert | `http://127.0.0.1:8765/rewardalert.html`, full canvas (source `RewardAlerts`, when perks are on) |
| Credits | `http://127.0.0.1:8765/endscreen.html` (honors `credits.enabled`) |
| Now playing | added by the script when a scene has `LoFi` or `High Intensity` (and music is enabled) |

Ports follow `config.json` when you change them. The table is the defaults.

On a canvas smaller than 2560×1440, the starter button scales positions to the current canvas. The layout pages themselves are still drawn at 2560×1440.

Chat is one browser source shared by the scenes, so the list survives a scene change. Leave **Shutdown source when not visible** and **Refresh browser when scene becomes active** unchecked on chat. Set **Page permissions** to **Read access to user information (current Scene Collection, Transitions)**. `Just Chatting`, `Be Right Back`, `Stream Ending`, and `BRB` keep lines up. Other scenes fade them after `messageLife` seconds (`messageFade` is the fade length).

Use the **Features** tab for masters (chat, Now Playing, stream alerts, perks / reward alerts, moments, credits). Use **Scenes** (or `scenes`, `layoutChat`, `layoutMusic`, `layoutGame` in `config.json`) for which layouts Create / update scenes adds and which chrome each layout shows. Off skips creation or hides that frame; existing OBS items stay. `layoutGame.justChatting` shows or hides the GAME well on Just Chatting.

If a browser source is gray instead of transparent, set Custom CSS on that source:

```css
body { background-color: rgba(0, 0, 0, 0); margin: 0; overflow: hidden; }
```

Credits use **Shutdown source when not visible** on, so each cut to Stream Ending replays the scroll, then wraps and runs again. The credits page paints the same stage background as Be Right Back, Stream Ending, and Just Chatting, so a full-frame Credits source covers the lockup underneath it. Keep Chat above Credits if that column should stay visible. Leave the OBS replay buffer off. Credits do not use it.

Open `http://127.0.0.1:8765/chat.html?demo=1` and `http://127.0.0.1:8765/endscreen.html?demo=1` while the script is running to preview without a live stream.

## Now playing

`LoFi` and `High Intensity` start paused when OBS opens. Ctrl+Shift+Right and Ctrl+Shift+Left move only the playlist that is playing. The line is added on scenes that already contain those sources.

## YouTube quota

Chat from the website does not spend the Data API quota. The key is used only if that website feed breaks. Viewers, Super Chats, gifted memberships, new memberships, and moment links stay on the website path. If the watch page cannot be parsed, the YouTube peak and the YouTube moment link stay blank. They are not filled with a Data API call.

The free quota is 10,000 units per day, and it resets at midnight Pacific time. A healthy website feed leaves that whole day unused.
