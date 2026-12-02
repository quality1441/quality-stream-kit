# Config reference

`config.json` is the streamer setup file. It is not in git. Start from `config.example.json`.

You can edit it with the GUI (`config.cmd`) or by hand. After a manual edit, run `deploy.cmd`, or in OBS select the script and click **Restart services**. That rewrites `config.js`. Refresh layout browser sources to see brand and theme changes.

Setup and how-tos: [docs/README.md](docs/README.md) (start with [docs/setup.md](docs/setup.md) and [docs/next-steps.md](docs/next-steps.md)). Landing page: [README.md](README.md).

[Discord](https://qaulity.s.gy/github) · [Patreon](https://www.patreon.com/cw/Qaulity)

## GUI

Double-click `config.cmd` (or run `python config_gui.py`). It opens a local page, edits `config.json`, refreshes `config.js`, and previews layouts (including Credits). The UI is grouped by Brand / Look / Features / Scenes / Chat / Alerts / End of stream / Setup (`config.json` keys are unchanged). **Features** holds masters for chat, Now Playing, stream alerts, perks / reward alerts, moments, and credits. Checkboxes overlay chat, alert, reward alert, and now playing on the selected layout (locked when the matching feature is off). Close the terminal window to stop. Full install steps: [docs/setup.md](docs/setup.md).

### Export kit and Backup

Setup → **Export & backup** writes a timestamped folder (default parent `exports/` next to the kit; override with the path field). Same actions: `export.cmd`, `backup.cmd`, or `python kit_export.py kit|backup`.

| Mode | Checklist | Includes |
| --- | --- | --- |
| Export kit | `INSTALL.txt` | Pack files, redacted `config.json` (`youtubeApiKey` cleared), `config.js`, `quality-stream-kit-alerts.sb`. Omits `deploy.local.json`, `chat/chat-config.json`, `chat/stats/`. |
| Backup | `RESTORE.txt` | Pack files, live `config.json`, `deploy.local.json`, `chat/chat-config.json` and `chat/stats/` when present, `.sb`. Copies the OBS scene collection under `obs/` when OBS is closed. |

`INSTALL.txt` / `RESTORE.txt` list which folders belong in the OBS destination (`layouts/`, `chat/`, `music/`, `alerts/`, `fonts/`, plus `qaulity_obs.py`, `bundle_config.py`, `scenes.py`, `config.json`, `config.js`) and what you can leave out (`config-ui/`, export tools, tests, docs). **Run deploy** already copies only that runtime slice.

There is no guided Apply. Use the checklist plus Setup → OBS / Streamer.bot. `exports/` is gitignored.

## Apply changes

1. Edit `config.json` (GUI or by hand).
2. Run `deploy.cmd`, or OBS **Restart services**.
3. Refresh the layout browser sources in OBS.

If you only use the GUI in this repo folder and then deploy, run `deploy.cmd` so the OBS destination gets the new files. If you run the GUI inside the deployed OBS folder, **Restart services** is enough for chat and alerts; still refresh layout sources for brand and theme.

## Top-level keys

| Key | Type | Default | Notes |
| --- | --- | --- | --- |
| `channelName` | string | `QAULITY` | Wordmark on Be Right Back, Starting Soon, and Stream Ending. |
| `channelMark` | string | `tv` | Small suffix after the name. |
| `tagline` | string[] | `MODS`, `STREAMS`, `VIDEOS` | Words under the lockup. |
| `host` | string | `127.0.0.1` | Bind address. Only `127.0.0.1` or `::1`. |
| `twitchChannel` | string | `""` | Twitch login, no `#`. Lowercased on load. |
| `youtubeChannelId` | string | `""` | YouTube channel id (`UC…`). Blank turns YouTube chat off. |
| `youtubeApiKey` | string | `""` | Optional Data API backup if the website chat feed fails. |
| `streamerBot` | object | see below | Streamer.bot setup confirmation and OBS alert target names. |
| `ports` | object | see below | Local HTTP ports for chat, alerts, and music. |
| `ports.chat` | int | `8765` | Chat, credits, reward alert (`1`–`65535`). |
| `ports.alerts` | int | `8766` | Alert card server. |
| `ports.music` | int | `8767` | Now playing server. |
| `musicSources` | string[] | `LoFi`, `High Intensity` | OBS VLC source names. |
| `maxLines` | int | `50` | Chat DOM line cap (`1`–`200`). |
| `messageLife` | number | `30` | Seconds a chat line stays on fade scenes before it starts fading (`1`–`600`). Hold scenes (Just Chatting, BRB, Stream Ending) keep lines up. |
| `messageFade` | number | `0.8` | Seconds for the fade-out (`0.05`–`10`). |
| `hideCommands` | bool | `true` | Hide chat lines that start with `!`. |
| `hideNames` | string[] | bot list in the example | Display names dropped from chat. |
| `chatEnabled` | bool | `true` | Master switch for the shared Chat browser source on new starter scenes (Features tab). |
| `musicEnabled` | bool | `true` | Master switch for the Now Playing bar on new starter scenes (Features tab). |
| `alertsEnabled` | bool | `true` | Master for Streamer.bot alert browser sources and Alerts Scene creation. Off skips new Alerts / Alerts Scene work. |
| `momentsEnabled` | bool | `true` | Master for chat `!moment` / `!moments` / `!vote` and the Moments credits card. |
| `scenes` | object | all `true` | Create-in-OBS flags: `justChatting`, `brb`, `startingSoon`, `streamEnding`, `alertsScene`. `false` skips creating that scene (existing OBS scenes are not deleted). Alerts Scene also requires `alertsEnabled`. |
| `layoutChat` | object | all `true` | Per-layout chat column: `justChatting`, `brb`, `startingSoon`, `streamEnding`. `false` hides that frame. New starter scenes also skip the Chat source when off (and when `chatEnabled` is false). |
| `layoutMusic` | object | all `true` | Per-layout Now Playing: same keys as `layoutChat`. New starter scenes skip Now Playing when off (and when `musicEnabled` is false). |
| `layoutGame` | object | `justChatting: true` | Just Chatting game well. `layoutGame.justChatting: false` hides the GAME box. |
| `theme` | object | see below | Shared palette and motion. |
| `perks` | object | see below | Credits perk labels and `!perks` text. |
| `credits` | object | see below | Credits card on/off, titles, and end lines. |
| `alerts` | object | see below | Alert card position, titles, hold time, fireworks. |
| `rewardAlerts` | object | see below | Reward leader card position, titles, timing, fireworks. |

Legacy: a top-level `port` number is accepted as a fallback for `ports.chat`.

## `streamerBot`

Live follow/sub/raid/cheer (and similar) alerts are fired by Streamer.bot via **OBS → Set Browser Source URL**. Chat, reward leader cards, and now playing do not need Streamer.bot for that path.

The config GUI can build a Streamer.bot import (`.sb` / import string) under group `Quality Stream Kit` from these keys plus Alerts timing (`enterMs` + `holdMs` + `exitMs`) and `ports.alerts`. Re-importing the same action names updates the pack.

| Key | Type | Default | Notes |
| --- | --- | --- | --- |
| `confirmed` | bool | `false` | Set true in the config GUI after OBS is linked and the alert pack is imported. Alert preview Fire stays off until this is true. |
| `alertScene` | string | `Alerts Scene` | OBS scene name for Set Browser Source URL (starter pack adds `Alerts Scene` with source `Alerts`, also on each layout). |
| `alertSource` | string | `Alerts` | OBS browser source name to retarget. |

## `theme`

Used by the scene layouts and (for colors) the Now Playing strip.

| Key | Type | Default | Notes |
| --- | --- | --- | --- |
| `colors` | string[] | `#e06aa8`, `#e2ac2b`, `#49b7ef` | Hex colors (`#rgb` or `#rrggbb`). Up to 8. |
| `colorWheel` | bool | `true` | Borders and shapes cycle through `colors`. Off keeps the first color. |
| `useThemeColors` | bool | `false` | When on, lockup text colors come from the palette (name, mark, scene name, tagline) instead of the brand color fields. |
| `background` | string | `#07080a` | Stage / frame background color. |
| `backgroundOpacity` | number | `100` | Stage background opacity (`0`–`100`). Below 100 lets OBS layers behind the browser source show through. |
| `nameColor` | string | `#ffffff` | Channel name color on BRB / Starting Soon / Stream Ending. Ignored when `useThemeColors` is on. |
| `markColor` | string | `#ffffff` | Channel mark beside the name. Ignored when `useThemeColors` is on. |
| `sceneNameColor` | string | `#ffffff` | Scene name under the channel name (Be Right Back, Starting Soon, Stream Ending). Ignored when `useThemeColors` is on. |
| `taglineColor` | string | `#ffffff` | Tagline under the lockup. Ignored when `useThemeColors` is on. |
| `shapes` | string[] | `circle`, `square`, `triangle` | Allowed: `circle`, `square`, `triangle`, `diamond`, `pentagon`, `hexagon`, `star`. Empty list turns shapes off. |
| `shapeShow` | string | `both` | Sequence: `individually` = one kind at a time, `together` = all kinds at once, `both` = each kind then the mix. |
| `shapeCycle` | bool | `true` | Rotate through shape sets. |
| `shapeSpin` | bool | `true` | Spin each shape. |
| `shapeWhere` | string | `both` | `center` = large behind the name, `float` = small drifting, `both` = large and small. |
| `shapeCycleSeconds` | number | `10` | Dwell time per set (`2`–`120`) when cycle is on. |
| `shapeExtrude` | bool | `false` | Extruded wireframe depth. Combines with tilt and bevel. |
| `shapeTilt` | bool | `false` | Perspective tilt. Combines with extrude and bevel. |
| `shapeBevel` | bool | `false` | Soft beveled rim. Combines with extrude and tilt. |
| `collision` | bool | `true` | Moving shapes bounce and split. |
| `collisionClear` | bool | `true` | Crowded floaters clear and send one large shape. Off stops splits at 36. |
| `orbs` | bool | `true` | Soft blur circles. |
| `orbCount` | int | `9` | Orb count (`0`–`24`). |
| `orbRandom` | bool | `false` | Scatter orbs instead of the placed layout. |
| `motes` | bool | `true` | Small drifting dots. |
| `moteCount` | int | `22` | Dot count (`0`–`80`). |
| `glow` | bool | `true` | Broad color wash behind the frame. |
| `nowPlaying` | string | `letters` | Title mode: `letters`, `line`, `solid` (title stays on first color), or `pulse` (scale/brightness throb). `glow` is accepted as an alias for `pulse`. With `colorWheel` on, the progress fill cycles the palette in every mode; `letters` / `line` / `pulse` also walk title colors. |

## `perks`

Shown on the credits banners (`perk: …`) and used in chat reward announcements / `!perks`. Command gates (`/voice/`, `/sound/`, `/effect/`) still use `chat/chat-config.json` `rewardItems`.

| Key | Type | Default | Notes |
| --- | --- | --- | --- |
| `enabled` | bool | `true` | Off: no perk labels on credits, no reward alerts or chat reward announcements, `!perks` says perks are off. |
| `titles.bits` | string | `VIP for the day` | Bits leader prize. Empty hides that seat while others stay on. |
| `titles.donations` | string | `Voice changer` | Donations leader prize. |
| `titles.gifts` | string | `Background effect` | Gifts leader prize. |
| `titles.chat` | string | `Soundboard` | Comments leader prize. |
| `lines.bits` | string | `VIP for the day.` | Text `!perks` returns when that viewer holds the seat. |
| `lines.donations` | string | includes `!chipmunk`… | Same for donations. |
| `lines.gifts` | string | includes `!running`… | Same for gifts. |
| `lines.chat` | string | includes `!rimshot`… | Same for comments. |

Flat keys such as `"bits": "VIP for the day"` under `perks` are also accepted as titles.

## `credits`

Controls which ending-credits banners appear, their kickers, and the closing lines.

| Key | Type | Default | Notes |
| --- | --- | --- | --- |
| `enabled` | bool | `true` | Master for the ending credits scroll. Off skips every banner (Features → Credits). |
| `cards.totals` | object | enabled, `Stream Summary` | Summary bar above the scroll. |
| `cards.bits` | object | enabled, `Most Bits Today` | Bits leader card. |
| `cards.donations` | object | enabled, `Biggest donation of the day` | Donations card. |
| `cards.gifts` | object | enabled, `Most Gifted Today` | Gifts card. |
| `cards.chat` | object | enabled, `Most Comments Today` | Comments card. |
| `cards.sound` | object | enabled, `Most played sound FX` | Soundboard plays card. |
| `cards.voice` | object | enabled, `Most played voice change` | Voice plays card. |
| `cards.moments` | object | enabled, `Moments` | Moments board. Also gated by `momentsEnabled`. |
| `cards.joined` | object | enabled, `Shoutouts and Thank yous` | Followers, subs, raiders. |
| `cards.emoji` | object | enabled, `Top emojis of the day` | Emoji board. |
| `thanks` | string | `THANK YOU FOR WATCHING!` | Main sign-off line. |
| `soon` | string | `SEE YOU SOON (I hope!)` | Second sign-off line. |
| `empty` | string | nobody-was-here line | Shown when no cards have data. |

Each `cards.*` entry is `{ "enabled": true, "title": "…" }`. A bare `false` disables that card. A bare string sets the title and leaves it enabled. Prize text on a card still comes from `perks`.

Reward alerts use the same seat titles: `credits.cards.{bits,donations,gifts,chat}.title` for the kicker and `perks.titles.*` for the awarded line. `perks.enabled: false` turns reward alerts off entirely (no award line, no Fire preview). Turning a seat’s card off, or clearing that seat’s perk title, also stops that seat’s reward alert.

## `alerts`

Streamer.bot alert card (`alert.html`). The OBS browser source is full canvas; `x` / `y` / `width` / `height` place and size the card (same idea as reward alerts) so fireworks can draw around it.

| Key | Type | Default | Notes |
| --- | --- | --- | --- |
| `x` / `y` | int | `1010` / `180` | Top-left of the card on the 2560×1440 canvas. |
| `width` / `height` | int | `540` / `120` | Card size (not the browser source size). |
| `enter` | string | `pop` | Appear style: `fade`, `pop`, `bounce`, `slideUp`, `slideDown`, `slideLeft`, `slideRight`, `drop`, `fall`. |
| `exit` | string | `fade` | Leave style: same set as `enter` (`drop` and `fall` both allowed either way). |
| `enterMs` | int | `420` | Appear animation length. |
| `holdMs` | int | `3600` | Sit time after enter finishes, before exit starts (`500`–`30000`). |
| `exitMs` | int | `380` | Leave animation length. Total play is roughly enter + hold + exit. |
| `fireworks` | bool | `true` | Master switch. Off: no fireworks. |
| `fireworksOn` | string[] | `raid`, `resub`, `gift` | Which alert kinds get fireworks when the master switch is on. |
| `titles.*` | string | see example | Kicker text per kind. `followYoutube` is the YouTube follow line. |

**Create / update scenes** resizes an existing `Alerts` source to full canvas and pins it at 0,0 so fireworks are not clipped. Card position still comes from these keys.

## `rewardAlerts`

Leader reward card (`rewardalert.html`). When `perks.enabled` is on, starter scenes add a shared full-canvas `RewardAlerts` browser source on each layout (same idea as `Alerts`). With perks off, that source is not created.

| Key | Type | Default | Notes |
| --- | --- | --- | --- |
| `x` / `y` | int | `940` / `420` | Top-left of the card on the 2560×1440 canvas. |
| `width` / `height` | int | `680` / `220` | Card width and minimum height. |
| `enter` | string | `drop` | Appear style (same full set as alerts, including `drop` and `fall`). |
| `exit` | string | `fall` | Leave style (same full set as alerts, including `drop` and `fall`). |
| `enterMs` | int | `1100` | Appear animation length. Older `dropMs` still loads as an alias. |
| `holdMs` | int | `4000` | Sit time after enter finishes, before exit starts (`500`–`30000`). |
| `exitMs` | int | `900` | Leave animation length. Older `fallMs` still loads as an alias. Total play is roughly enter + hold + exit. |
| `fireworks` | bool | `true` | Off: no fireworks. |
| `fireworksOn` | string[] | all seats | Which seats get fireworks when the master switch is on. |
| `titles.*` | string | matches credits kickers | Bits / donations / gifts / chat kickers. |
| `awardPrefix` | string | `Awarded ` | Start of the award line. |
| `awardPerkSuffix` | string | ` perk` | Appended for non-bits seats. |

The awarded command name still comes from `perks.titles`.

## Example

```json
{
  "channelName": "QAULITY",
  "channelMark": "tv",
  "tagline": ["MODS", "STREAMS", "VIDEOS"],
  "host": "127.0.0.1",
  "twitchChannel": "your_login",
  "youtubeChannelId": "",
  "youtubeApiKey": "",
  "streamerBot": {
    "confirmed": false,
    "alertScene": "Alerts Scene",
    "alertSource": "Alerts"
  },
  "ports": {
    "chat": 8765,
    "alerts": 8766,
    "music": 8767
  },
  "musicSources": ["LoFi", "High Intensity"],
  "maxLines": 50,
  "messageLife": 30,
  "messageFade": 0.8,
  "hideCommands": true,
  "chatEnabled": true,
  "musicEnabled": true,
  "alertsEnabled": true,
  "momentsEnabled": true,
  "scenes": {
    "justChatting": true,
    "brb": true,
    "startingSoon": true,
    "streamEnding": true,
    "alertsScene": true
  },
  "layoutChat": {
    "justChatting": true,
    "brb": true,
    "startingSoon": true,
    "streamEnding": true
  },
  "layoutMusic": {
    "justChatting": true,
    "brb": true,
    "startingSoon": true,
    "streamEnding": true
  },
  "layoutGame": {
    "justChatting": true
  },
  "hideNames": ["Nightbot", "StreamElements"],
  "theme": {
    "colors": ["#e06aa8", "#e2ac2b", "#49b7ef"],
    "colorWheel": true,
    "useThemeColors": false,
    "background": "#07080a",
    "backgroundOpacity": 100,
    "nameColor": "#ffffff",
    "markColor": "#ffffff",
    "sceneNameColor": "#ffffff",
    "taglineColor": "#ffffff",
    "shapes": ["circle", "square", "triangle"],
    "shapeShow": "both",
    "shapeCycle": true,
    "shapeSpin": true,
    "shapeWhere": "both",
    "shapeCycleSeconds": 10,
    "shapeExtrude": false,
    "shapeTilt": false,
    "shapeBevel": false,
    "collision": true,
    "collisionClear": true,
    "orbs": true,
    "orbCount": 9,
    "orbRandom": false,
    "motes": true,
    "moteCount": 22,
    "glow": true,
    "nowPlaying": "letters"
  },
  "perks": {
    "enabled": true,
    "titles": {
      "bits": "VIP for the day",
      "donations": "Voice changer",
      "gifts": "Background effect",
      "chat": "Soundboard"
    },
    "lines": {
      "bits": "VIP for the day.",
      "donations": "Voice changer: !chipmunk !trailer !radio !barbarian !villager !chords !captain !meow !cave.",
      "gifts": "Background effect: !running !zombie !loading !fire !explosion !troll !rain !cheers !lightning !snow !down.",
      "chat": "Soundboard: !rimshot !60 !uhoh !whoop !laugh !bear !sad !nice !ready !applause !wow !thankyou."
    }
  },
  "credits": {
    "enabled": true,
    "cards": {
      "totals": { "enabled": true, "title": "Stream Summary" },
      "bits": { "enabled": true, "title": "Most Bits Today" },
      "donations": { "enabled": true, "title": "Biggest donation of the day" },
      "gifts": { "enabled": true, "title": "Most Gifted Today" },
      "chat": { "enabled": true, "title": "Most Comments Today" },
      "sound": { "enabled": true, "title": "Most played sound FX" },
      "voice": { "enabled": true, "title": "Most played voice change" },
      "moments": { "enabled": true, "title": "Moments" },
      "joined": { "enabled": true, "title": "Shoutouts and Thank yous" },
      "emoji": { "enabled": true, "title": "Top emojis of the day" }
    },
    "thanks": "THANK YOU FOR WATCHING!",
    "soon": "SEE YOU SOON (I hope!)",
    "empty": "Nobody was here for the stream. That's okay. There is always the next one."
  },
  "alerts": {
    "x": 1010,
    "y": 180,
    "width": 540,
    "height": 120,
    "holdMs": 3600,
    "enter": "pop",
    "exit": "fade",
    "enterMs": 420,
    "exitMs": 380,
    "fireworks": true,
    "fireworksOn": ["raid", "resub", "gift"],
    "titles": {
      "follow": "NEW FOLLOWER",
      "followYoutube": "NEW SUBSCRIBER",
      "sub": "NEW SUB",
      "resub": "RESUB",
      "member": "NEW MEMBER",
      "raid": "RAID",
      "gift": "GIFTED",
      "cheer": "BITS",
      "superchat": "SUPER CHAT",
      "donation": "DONATION"
    }
  },
  "rewardAlerts": {
    "x": 940,
    "y": 420,
    "width": 680,
    "height": 220,
    "holdMs": 4000,
    "enter": "drop",
    "exit": "fall",
    "enterMs": 1100,
    "exitMs": 900,
    "fireworks": true,
    "fireworksOn": ["bits", "donations", "gifts", "chat"],
    "awardPrefix": "Awarded ",
    "awardPerkSuffix": " perk",
    "titles": {
      "bits": "Most Bits Today",
      "donations": "Biggest donation of the day",
      "gifts": "Most Gifted Today",
      "chat": "Most Comments Today"
    }
  }
}
```

## What stays outside this file

Type, spacing, and some chrome still live in CSS or other files:

- `chat/chat.css` for the chat list
- `chat/endscreen.css` for credits banner colors
- `layouts/frame.css` for scene spacing and type
- `alerts/alert.html` for the alert card look

VIP tokens and channel point reward item lists use `chat/chat-config.json` (see `chat/chat-config.example.json`). That file is not edited by the config GUI yet.

`deploy.local.json` is only this machine’s copy destination for `deploy.cmd`, plus optional OBS WebSocket settings for the config GUI **OBS** section (`obsWebsocket.host` / `port` / `password`). Keep it out of git.

Timestamped Export kit / Backup folders land under `exports/` by default (also gitignored). See Setup → Export & backup above.

## Generated file

`config.js` is written from `config.json` by `bundle_config.py`. Do not edit it by hand. It exposes `window.QAULITY_CONFIG` with `channelName`, `channelMark`, `tagline`, and `theme` for the layout pages.
