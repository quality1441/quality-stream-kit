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

- [OBS Studio](https://obsproject.com/) with **Tools → WebSocket Server** (v5)
- [Streamer.bot](https://streamer.bot/) for the live alerts `.sb` pack (chat, rewards, and now playing use local HTTP without it)
- Python 3 for `qaulity_obs.py` and `config.cmd`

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

An introduction video and screen capture are coming. Until then, use `config.cmd` for the layout preview, or open `http://127.0.0.1:8765/chat.html?demo=1` and `http://127.0.0.1:8765/endscreen.html?demo=1` while the script is running.

## Quick start

1. Double-click `config.cmd` (or copy `config.example.json` to `config.json`) and set brand, Twitch, and optional YouTube.
2. Copy `deploy.local.example.json` to `deploy.local.json` and set `destination` to your OBS pack folder. Run `deploy.cmd`.
3. In OBS, enable **WebSocket Server**. In the GUI **Setup → OBS**, save the password, then **Create / update scenes** with OBS open.
4. Close OBS, click **Create / update script**, then open OBS again (set **Tools → Scripts** Python path if needed).
5. In Streamer.bot, connect OBS under **Servers/Clients**, import `quality-stream-kit-alerts.sb`, then mark Streamer.bot ready in Setup.

Full walkthrough: [docs/setup.md](docs/setup.md). Alert URLs and reward-command wiring: [docs/alerts.md](docs/alerts.md), [docs/rewards.md](docs/rewards.md).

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

- **Export kit**: shareable pack, secrets cleared, plus `INSTALL.txt`
- **Backup**: live config, local state, and `RESTORE.txt` (OBS scene collection when OBS is closed)

The checklist lists lean OBS-area folders if you keep the config GUI elsewhere. Details: [docs/setup.md](docs/setup.md#export-kit-and-backup).

## Documentation

- [docs/README.md](docs/README.md): guide index
- [docs/setup.md](docs/setup.md): install, OBS sources, theme tips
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
