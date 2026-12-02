# Quality Stream Kit

[![Quality Stream Kit banner](assets/banner.jpg)](https://github.com/quality1441/quality-stream-kit)

[![OBS](https://img.shields.io/badge/OBS-WebSocket%20v5-302E31?logo=obsstudio&logoColor=white)](https://obsproject.com/)
[![Streamer.bot](https://img.shields.io/badge/Streamer.bot-import%20.sb-5865F2)](https://streamer.bot/)
[![Config GUI](https://img.shields.io/badge/config-GUI%20%2B%20JSON-e06aa8)](CONFIG.md)
[![Discord](https://img.shields.io/badge/Discord-community-49b7ef)](https://qaulity.s.gy/github)
[![Patreon](https://img.shields.io/badge/Patreon-donate-e2ac2b)](https://www.patreon.com/cw/Qaulity)

Customizable local OBS starter scenes with combined Twitch and YouTube chat on screen, Streamer.bot alerts, and daily leader rewards. Collect stream stats for an ending credits summary, and let viewers file moments and vote on a favorite.

[OBS Studio](https://obsproject.com/) · [Streamer.bot](https://streamer.bot/) · [Docs](docs/README.md) · [CONFIG.md](CONFIG.md) · [Discord](https://qaulity.s.gy/github) · [Patreon](https://www.patreon.com/cw/Qaulity)

The pages listen on `127.0.0.1` only. They are not a public site.

## Requirements

- **Windows** (current ship path: `.cmd` and PowerShell deploy)
- [OBS Studio](https://obsproject.com/) with **Tools → WebSocket Server** (v5)
- [Streamer.bot](https://streamer.bot/) for the live alerts `.sb` pack (chat, rewards, and now playing use local HTTP without it)
- Python 3 for `config.cmd` and for **Tools → Scripts** in OBS (set the Scripts Python path if it is empty; `py -0p` prints a path)

## Features

- **Starter scenes** in OBS: Just Chatting, Be Right Back, Starting Soon, Stream Ending, plus an Alerts Scene
- **Combined chat** (Twitch and YouTube) as a shared browser source that survives scene changes
- **Streamer.bot alerts** on a full-canvas Alerts source, with an optional RewardAlerts card for daily leaders
- **Daily leader rewards** (bits, donations, gifts, comments) with chat commands for the winners
- **Ending credits** that scroll a stream summary from the day’s stats
- **Moments** via `!moment` / `!vote` so viewers can file clips and pick a favorite for credits
- **Now Playing** bar driven by your OBS VLC sources
- **Theme shapes and palette** (Extrude, Spin, Bevel, Tilt, Float) on the lockup scenes

A config GUI makes brand, look, feature masters, and OBS setup easy. Export kit and Backup share or restore the pack. Details: [CONFIG.md](CONFIG.md), [docs/setup.md](docs/setup.md).

## Demo

Use `config.cmd` and the layout preview in the GUI (no OBS script required). After the OBS script is loaded, you can also open `http://127.0.0.1:8765/chat.html?demo=1` and `http://127.0.0.1:8765/endscreen.html?demo=1`.

Motion previews (layouts, chat, credits, alerts) are generated locally, not stored in git. With the config GUI serving the pack, run:

```powershell
python assets/review-frames/capture_motion.py
```

That writes GIF and MP4 clips under `assets/review/` (gitignored).

## Quick start

1. **Get the pack.** Clone this repo or download the ZIP and unpack it on Windows.
2. **Back up before you change anything.** Duplicate or export your OBS scene collection, and backup/export Streamer.bot, before Create / update scenes, Create / update script, or importing the alert pack. Scene create, script registration, and `.sb` import are hard to undo by hand. (Full notes: [docs/setup.md](docs/setup.md#back-up-first).)
3. Double-click `config.cmd`. Set brand, Twitch login, and optional YouTube.
4. Under **Setup → OBS**, set the **deploy destination** (the folder OBS should load) and save. Edit and run the GUI from this pack folder; OBS uses the **destination** copy after deploy.
5. Click **Run deploy** in Setup (or run `deploy.cmd`). That copies only the OBS runtime (layouts, chat, music, alerts, fonts, and script files) to the destination.
6. In OBS, enable **WebSocket Server**. In Setup, save the password. Close OBS, then click **Create / update script** (deploys the pack first if needed). Open OBS again. If **Tools → Scripts** has no Python path, set it to your `python.exe`.
7. With OBS open, click **Create / update scenes**. Scenes that already exist under the same names are skipped.
8. In Streamer.bot, connect OBS under **Servers/Clients**. In the GUI **Setup → Streamer.bot**, click **Download .sb** (the file is not in the repo; the GUI builds it), Import in Streamer.bot, then check **Streamer.bot ready**.

Full walkthrough: [docs/setup.md](docs/setup.md).

### What you have now

Starter layout scenes, shared chat, Alerts / RewardAlerts when those features are on, a Credits source on Stream Ending, and a Streamer.bot alert pack path.

### Next steps

Music playlists, capture sources, reward commands, and VIP are not finished by Quick start alone. See [docs/next-steps.md](docs/next-steps.md). Alert URL tables and reward Fetch URL wiring: [docs/alerts.md](docs/alerts.md), [docs/rewards.md](docs/rewards.md).

## Config

Open `config.cmd` for the editor, or edit `config.json` by hand. Full key list: [CONFIG.md](CONFIG.md).

Feature masters (on/off for whole systems):

- Chat (`chatEnabled`)
- Now Playing (`musicEnabled`)
- Stream alerts (`alertsEnabled`)
- Moments (`momentsEnabled`)
- Perks / reward alerts (`perks.enabled`)
- Credits (`credits.enabled`)

## Export and backup

Setup → **Export & backup** (or `export.cmd` / `backup.cmd`) writes a timestamped folder under `exports/`.

- **Export kit**: shareable pack, secrets cleared, generated `.sb`, plus `INSTALL.txt`
- **Backup**: live config, local state, and `RESTORE.txt` (OBS scene collection when OBS is closed)

Kit Backup does not replace duplicating your OBS collection or backing up Streamer.bot. Details: [docs/setup.md](docs/setup.md#export-kit-and-backup).

## Documentation

- [docs/README.md](docs/README.md): guide index
- [docs/setup.md](docs/setup.md): install, backups, OBS sources
- [docs/next-steps.md](docs/next-steps.md): music, captures, rewards, VIP
- [docs/alerts.md](docs/alerts.md): Streamer.bot alerts and reward cards
- [docs/rewards.md](docs/rewards.md): leader commands and Fetch URL actions
- [docs/credits-moments.md](docs/credits-moments.md): credits rules and `!moment` / `!vote`
- [CONFIG.md](CONFIG.md): every `config.json` key

## Community

[Discord](https://qaulity.s.gy/github) · [Patreon](https://www.patreon.com/cw/Qaulity)

## Roadmap

- **Cumulative credits report**: roll up the daily `chat/stats` files into a longer-range summary (for example a 365-day screen). Day files are already shaped for that roll-up.

## License

[MIT](LICENSE)
