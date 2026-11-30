# Quality Stream Kit

[![Quality Stream Kit banner](assets/banner.jpg)](https://github.com/quality1441/quality-stream-kit)

[![OBS](https://img.shields.io/badge/OBS-WebSocket%20v5-302E31?logo=obsstudio&logoColor=white)](https://obsproject.com/)
[![Streamer.bot](https://img.shields.io/badge/Streamer.bot-import%20.sb-5865F2)](https://streamer.bot/)
[![Config GUI](https://img.shields.io/badge/config-GUI%20%2B%20JSON-e06aa8)](CONFIG.md)
[![Discord](https://img.shields.io/badge/Discord-community-49b7ef)](https://qaulity.s.gy/github)
[![Patreon](https://img.shields.io/badge/Patreon-donate-e2ac2b)](https://www.patreon.com/cw/Qaulity)

A local stream kit for OBS: starter scenes, combined Twitch and YouTube chat, Streamer.bot alerts, daily leader rewards, ending credits, and a now-playing bar. One OBS script starts the local pages. Setup is `config.json` or the config GUI (Brand, Look, Features, Scenes, Chat, Alerts, End of stream, Setup). Feature masters turn whole systems on or off. Theme colors and motion live in config. Spacing and type stay in CSS. Export kit and Backup share a portable pack or a full PC dump.

[Discord](https://qaulity.s.gy/github) · [Patreon](https://www.patreon.com/cw/Qaulity)

The pages listen on `127.0.0.1` only. They are not a public site.

### Highlights

- **One script** (`qaulity_obs.py`) for chat, alerts, credits, and now playing
- **Features tab** masters for chat, music, stream alerts, perks / reward alerts, moments, and credits
- **Create / update scenes** from the GUI over OBS WebSocket (layouts, Alerts, RewardAlerts)
- **Export kit** and **Backup** with `INSTALL.txt` / `RESTORE.txt` and a lean OBS-folder checklist
- **Streamer.bot** `.sb` pack for follow / sub / raid / cheer style alerts

## Setup

1. Copy `config.example.json` to `config.json`, or double-click `config.cmd` to create it and open the config GUI (no OBS required). The GUI edits every `config.json` key, previews layouts and overlays, and refreshes `config.js`. Use **Features** for masters (chat, Now Playing, stream alerts, perks / reward alerts, moments, credits). Manual key list: [CONFIG.md](CONFIG.md).
2. Set `channelName`, `channelMark`, and `tagline`. Those are the name on Be Right Back, Starting Soon, and Stream Ending.
3. `twitchChannel` is the login in the channel URL, with no `#`.
4. `youtubeChannelId` starts with `UC`. Leave it blank to turn YouTube chat off. `youtubeApiKey` is optional. Chat is read from the YouTube website first. The key is only the backup if that feed breaks, and it is the only thing that spends YouTube Data API quota. This pack does not call that API for viewers, credits, or moment links.
5. `musicSources` must match the VLC source names in OBS. The defaults are `LoFi` and `High Intensity`.
6. Copy `deploy.local.example.json` to `deploy.local.json` and set `destination` to the folder OBS should use. Optional `obsWebsocket` holds the OBS WebSocket host, port, and password for the config GUI (not committed). The destination only needs the OBS-area folders listed in `INSTALL.txt` if you keep the config GUI elsewhere.
7. Run `deploy.cmd`. That copies the pack, leaves an existing `config.json` alone, and refreshes `config.js` from it.
8. In OBS, enable **Tools → WebSocket Server**. Open the config GUI (`config.cmd`), go to **Setup → OBS**, paste the WebSocket password, then with OBS open click **Create / update scenes**. That adds only what **Features** and **Scenes → Create in OBS** allow (layouts, `Alerts Scene`, Chat, Now Playing, Alerts, RewardAlerts) when those names are missing. Existing OBS scenes are never deleted.
9. Close OBS. In the config GUI click **Create / update script**. That registers `qaulity_obs.py` in the current scene collection (and removes old separate `chat_obs` / `alerts_obs` / `music_obs` entries). Open OBS again. If the Python path under **Tools → Scripts** is empty, set it to `python.exe` (`py -0p` in PowerShell prints the path).

You can still add the script and click **Create starter scenes** from the script properties by hand if you prefer.

### Export kit and Backup

Setup → **Export & backup** (or double-click `export.cmd` / `backup.cmd`) writes a timestamped folder under `exports/` (or a parent path you choose):

- **Export kit**: portable pack for another machine or a friend. Includes `config.json` with secrets cleared, `quality-stream-kit-alerts.sb`, and `INSTALL.txt`. Skips `chat/stats`, `chat/chat-config.json`, and `deploy.local.json`.
- **Backup**: full dump for this PC. Keeps live `config.json`, `deploy.local.json`, `chat/chat-config.json`, `chat/stats/`, the `.sb`, and `RESTORE.txt`. If OBS is closed, also copies the current scene collection JSON under `obs/`.

Follow the checklist in the folder. It names the OBS-area folders (`layouts/`, `chat/`, `music/`, `alerts/` and a few root files) if you want a lean destination without the config GUI and docs. There is no one-click Apply; use the existing Setup OBS and Streamer.bot buttons after you point OBS at the pack.

Do not also run `chat_server.py` or `alerts_server.py` while the OBS script is loaded. They use the same ports.

After you edit `config.json`, run `deploy.cmd` again, or select the script and click **Restart services**. That reloads chat and alerts, and rewrites `config.js`. Refresh a layout browser source to see a new channel name. Now playing stays loaded so its hotkeys are kept.

## Two places to edit

`config.json` is brand, connections, theme, feature masters, scene flags, credits copy, perks, and alerts. Use `config.cmd` or edit the file by hand. Full key reference: [CONFIG.md](CONFIG.md).

**Features** (GUI tab, or these keys): `chatEnabled`, `musicEnabled`, `alertsEnabled`, `momentsEnabled`, `perks.enabled`, `credits.enabled`. Off skips new OBS sources for that system where Create / update scenes would add them, turns off moments chat commands when `momentsEnabled` is false, skips every credits banner when `credits.enabled` is false, and locks the matching preview overlays and Fire buttons. `perks.enabled: false` also hides prize labels and reward alerts. Fine-grained banners and per-scene chrome stay under **Scenes** and **End of stream**.

Edit `credits.cards` to show or rename each banner, change `credits.thanks` / `credits.soon` for the end message, and use `alerts` / `rewardAlerts` for card position, titles, hold time, and fireworks.

`theme` is the shared palette and the motion on Be Right Back, Starting Soon, Stream Ending, Just Chatting, and the Now Playing line. The defaults are the rose, gold, and blue look. Brand color fields (`nameColor`, `markColor`, `sceneNameColor`, `taglineColor`) and `backgroundOpacity` live under Look. After you edit theme or brand colors, run `deploy.cmd` again, or click **Restart services**, then refresh those browser sources.

| Key | What it does |
| --- | --- |
| `colors` | The palette. Borders, shapes, the wash, the soft circles, the dots, and Now Playing use this list. Up to 8. |
| `colorWheel` | On, borders and shapes cycle through `colors`. Off, they stay on the first color. |
| `useThemeColors` | On, lockup text uses the palette instead of the brand color fields. |
| `background` | The frame color behind the layouts. |
| `backgroundOpacity` | How solid that frame is (`0`–`100`). Lower values show OBS layers behind the browser source. |
| `nameColor` | Channel name color on the lockup scenes (ignored when `useThemeColors` is on). |
| `markColor` | Color of the mark next to the name (for example `tv`). |
| `sceneNameColor` | Color of the scene name (Be Right Back, Starting Soon, Stream Ending). |
| `taglineColor` | Color of the tagline under the lockup. |
| `shapes` | `circle`, `square`, `triangle`, `diamond`, `pentagon`, `hexagon`, `star`. An empty list turns shapes off. |
| `shapeShow` | Sequence when cycling: `individually` = one kind at a time, `together` = all kinds at once, `both` = each kind then the mix. |
| `shapeCycle` | On, the screen rotates through those sets. Off, it stays on the first set. |
| `shapeSpin` | On, each shape turns. Off, it holds still. |
| `shapeWhere` | Which layers run: `center` = large shapes behind the name, `float` = small drifting shapes, `both` = large and small. |
| `shapeCycleSeconds` | How long each set stays when `shapeCycle` is on. |
| `shapeExtrude` | Offset stacked copies behind each wireframe for depth. Mix with tilt and bevel. |
| `shapeTilt` | Perspective tip on the shape field. Mix with extrude and bevel. |
| `shapeBevel` | Soft highlight/shadow rim on edges. Mix with extrude and tilt. |
| `collision` | On, the moving shapes bounce off each other and split. Off, they pass through. |
| `collisionClear` | On, a crowded screen clears the small pieces and sends in one large shape. Off, the pieces stay, and splitting stops at 36 so the page stays light. |
| `orbs` | The soft blurry circles. |
| `orbCount` | How many circles. |
| `orbRandom` | Off keeps the placed layout. On scatters them. |
| `motes` | The small drifting dots. |
| `moteCount` | How many dots. |
| `glow` | The broad color wash behind the frame. |
| `nowPlaying` | Title style: `letters` walks the palette per letter, `line` shifts the whole title, `solid` locks the title to the first color, `pulse` scales and brightens in a throb (and walks the palette when `colorWheel` is on). With `colorWheel` on, the progress fill still cycles the palette in every mode. |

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

## Moments

Requires `momentsEnabled` (Features → Moments). Off refuses `!moment` / `!moments` / `!vote` and skips the Moments credits card.

Anyone in Twitch or YouTube chat can send `!moment the clutch` (`!moments` is the same). The title is the rest of the line. The command stays out of the on-stream chat. One person can file one every 30 seconds, up to 100 a day.

`!vote` with nothing lists the commands and the moments filed today. `!vote 1` picks the first moment filed today. `!vote the clutch` picks that title, and a partial title works when only one moment matches. One person has one vote, and a later vote moves it. The command stays out of chat and does not count as a comment. The moment banner header ends with `(!vote)`.

The credits rank moments by votes. The banner is the favorite. A tie keeps the moment that was filed first. With no votes yet, the list stays newest first.

The day file stores a Twitch link and a YouTube link to that second when each broadcast is known. The links are normal watch URLs, so you can open one later and cut the clip on the site. They are not drawn on the credits. A link stays blank if that platform is not live, Twitch past broadcasts are off, or the YouTube live is not archived.

## Credits

Requires `credits.enabled` (Features → Credits). Off skips every ending banner even if individual cards are on.

While you are live, the chat side records bits, new subs, gifted subs, gifted YouTube memberships, new YouTube memberships, Super Chats, comments, and moments. Biggest donation of the day combines YouTube Super Chats with Twitch charity donations from chat. Ko-fi and Streamlabs are not recorded. If the same person gives more than once in the same currency, those amounts add together, and the number by the name is that person's total. Stream totals add Twitch and YouTube into one number each. Most viewers is the two peaks added. Followers is the Twitch change plus YouTube subscribers. New subs is Twitch subs plus YouTube memberships. Gifted is the gift count from both platforms. If a viewer page cannot be read, that peak is left out of the sum instead of counting as 0. A Twitch follow or a YouTube subscribe is recorded by name when that alert plays. Someone who subscribes or joins a membership themselves is listed too. Gifted Twitch subs and gifted YouTube memberships share one banner, Most gifted of the day. Each one counts as a gift, on either platform. A tie keeps the person who reached that total first. Comments from every platform share Most comments of the day. One person wins. The number by the name is that person's comments, and the card ends with the chatter count. Moments from Twitch and YouTube share one favorite. Only the top moment wins.

Chat announces when someone takes a reward, for example "Ada earned VIP for the day". The same person is not announced again until someone else passes them. VIP for the day is only the bits leader. When someone passes that total, Twitch VIP moves to them and the previous person loses it. A tie keeps the person who got there first. Ending the stream, or closing the chat script, removes VIP from whoever has it. Put `twitchClientId` and `twitchAccessToken` in `chat/chat-config.json`. The token belongs to the broadcaster and needs the `channel:manage:vips` scope. Without those two values the credits still track the leader, and no VIP call is sent. If the VIP list is already full, Twitch will not add the new person. Voice changer, Soundboard, and Background effect are chat commands. The setup is under Reward commands.

Each banner is a small window. The bar is the award, such as Most comments of the day, plus the prize for winning it. Platform icons stay on each name, not in the title bar. Stream totals use the same window, titled Stream Totals for the day. After every award, a last window lists who joined: Twitch followers with YouTube subscribers, then people who subscribed or joined a membership themselves. Each name keeps its platform icon. Names sit in columns, about six across. The person's name is the large line on an award, with a small trophy beside it and the amount they won with. Everyone else is listed under that line, and the card ends with the day's total. A tie keeps the person who reached that total first.

The files are `chat/stats/YYYY-MM-DD.json`, one per stream day. A stream that crosses midnight stays in the start day's file. The next time you go live on a new local date starts a new file. Old files are left in place so a later 365-day roll can add them up. Deploy does not copy or delete them.

## Reward commands

Each offered command is one item. Streamer.bot asks the chat server if that person holds the reward, then plays the item. The chat server does not play the sound, show the effect, or change the voice itself.

| Command | Who can use it | Address |
| --- | --- | --- |
| `!chipmunk` | Donations leader (Voice changer) | `http://127.0.0.1:8765/voice/chipmunk` |
| `!horn` | Comments leader (Soundboard) | `http://127.0.0.1:8765/sound/horn` |
| `!confetti` | Gifts leader (Background effect) | `http://127.0.0.1:8765/effect/confetti` |

The item name is one word: letters, numbers, and hyphens, up to 32 characters. The same spelling goes in `chat/chat-config.json` and in the Streamer.bot case. Names are matched without caring about capital letters.

```json
"rewardItems": {
  "voice": ["chipmunk", "deep", "robot"],
  "sound": ["horn"],
  "effect": ["confetti"]
},
"rewardMinutes": {
  "voice": 20,
  "sound": 30,
  "effect": 20
}
```

`rewardMinutes` is the shared wait for that whole command, in minutes. Using `chipmunk` starts the voice wait, so `deep` is refused until those 20 minutes pass. When a different person takes the donations lead, the comments lead, or the gifts lead, that command's wait clears and the new person can use it right away. Voice, sound, and effect each keep a single wait. The same person adding more does not clear it. The favorite moment is a community pick and does not unlock a command. The wait is stored in the day file, so reloading the chat script does not clear it. An item that is not in the list is refused and does not start the wait or move a wait that is already running. Until a list has at least one name, that command refuses everyone.

Each accepted command is saved on that day's file: the time, the reward (`voice`, `sound`, or `effect`), the item, and who used it. A wrong name or a wait is not saved. Open `http://127.0.0.1:8765/stats` and read `commandUses` for the list, `commandTotals` for which items were used most, and `commandPeople` for who used which item. The credits screen does not draw this.

The reply is JSON. `answer` is `yes`, `no`, or `wait`. On `yes` or `wait`, `item` is the name in lowercase. On `no`, `message` is the chat line to send. When someone else holds the reward it names them: `@Juniper currently owns this command because they are the top donor.` Soundboard uses `top commenter`. A background effect names the top gifter. When nobody has earned it, the line is `Nobody owns this command yet.` When the caller does hold it and the command is still refused, the line stays `You do not have that reward.`

Reload the chat script in OBS after changing `chat_server.py` or the item lists. Use the chat port from your config if it is not 8765.

### Streamer.bot

Use the command groups you already have. The chat server does not see those groups. Each command asks for its own item, and the group only keeps them together.

| Group | Reward | Address each command calls |
| --- | --- | --- |
| Audio Alerts | Soundboard, comments leader | `http://127.0.0.1:8765/sound/horn` |
| Background effect | Gifts leader or the moment winner | `http://127.0.0.1:8765/effect/confetti` |
| Voice | Voice changer, donations leader | `http://127.0.0.1:8765/voice/chipmunk` |

Replace `horn`, `confetti`, and `chipmunk` with that command's item name. Put the same names in `rewardItems`. A command named `!airhorn` uses the item `airhorn`.

Every sound shares the 30 minute wait, and every effect shares the 20 minute wait. The comments leader can play any Audio Alerts command, and the next sound, whichever one it is, waits. The same is true for background effects. Leave a command out of `rewardItems` when it should stay available to everyone.

**Audio Alerts.** Keep the group. On each command you want to offer, make the first sub-action the reward check below. The sound that already plays stays inside the `yes` branch. A person who is not the comments leader no longer plays that sound.

**Background effect.** Move those actions out of the YouTube group into their own group. Take off the YouTube trigger, or the effect still runs for a YouTube event with no leader check. The trigger that remains is the chat command. The first sub-action is the `/effect/` check, and the effect you already run stays inside the `yes` branch.

**Voice.** Add a new group. Graillon 3 Free is the plugin: [Auburn Sounds](https://www.auburnsounds.com/products/Graillon.html). Install the VST2 build. On the mic source, under the noise suppression and noise gate, add one Graillon filter per voice and save a different setting in each. Leave every one of them off. Use the G2 or G3 engine. One command per filter, for example `!chipmunk`, in the Voice group. On `yes`, **OBS Studio > Sources > Set Source Filter State** sets that filter to Visible, **Core > Delay** with **Random** checked waits, then the same filter is set to Hidden. Keep the delay shorter than the voice minutes.

For every offered command:

- **Case Sensitive:** off
- **Sources:** Twitch Message and YouTube Message
- **Global cooldown** and **User cooldown:** 0. This server owns the wait
- Leave permissions open

The action trigger is **Core > Commands > Command Triggered**.

1. **Core > Network > Fetch URL.** Turn on **Parse JSON**. Variable name: `reward`. Put the item name in the path:

```text
http://127.0.0.1:8765/sound/horn?platform=%commandSource%&user=$urlEncode(%userName%)$&display=$urlEncode(%user%)$
```

`%userName%` is the Twitch login. `%user%` is the display name on Twitch and YouTube. `%commandSource%` is `twitch` or `youtube`.

2. **Core > Logic > If / Else.** Input `%reward.answer%`, operator **Equals**, value `yes`. The existing sound, effect, or voice filter runs inside this branch.

3. In the else branch, add another **If / Else**. Input `%reward.answer%`, operator **Equals**, value `wait`.

On wait, send `That reward is still on cooldown.` On no, send `%reward.message%`. Use a Twitch send-message sub-action when `%commandSource%` equals `twitch`, and a YouTube send-message sub-action when it equals `youtube`.

## Alerts

Stream alerts need `alertsEnabled` (Features → Stream alerts). Off skips new Alerts sources and `Alerts Scene` on Create / update scenes, and locks Alert preview Fire. Reward alerts need `perks.enabled` (Features → Perks / reward alerts).

Alerts are a full-canvas browser source. Card size and position come from `alerts` in config (defaults 540×120 at 1010,180), so fireworks can bloom around the card. Streamer.bot changes the address when an event comes in. Connect OBS under **Servers/Clients**. In the config GUI **Setup → Streamer.bot** section, set the scene and source names, then **Download .sb** (or copy the import string) and Import in Streamer.bot. Actions land in group `Quality Stream Kit`. Defaults match starter scenes (`Alerts Scene` / `Alerts`); older packs used `[NS] Alerts` / `Alerts-BrowserSource`.

The reward alert fills its browser source. The card drops from the top, bounces, and falls off the bottom. Card size and position come from `rewardAlerts` in config. When `perks.enabled` is on, **Create / update scenes** adds a shared full-canvas `RewardAlerts` source on each layout scene (same pattern as `Alerts`), at `http://127.0.0.1:8765/rewardalert.html`. With perks off, that source is not created. It listens for reward events on its own. Streamer.bot does not change this address. Older installs named `RewardAlerts-BrowserSource` are still resized to full canvas when perks are on and you run Create / update scenes.

`%user%` is the display name on Twitch and YouTube events. The random `id` makes OBS reload when the same person triggers twice.

| Trigger | URL |
| --- | --- |
| Twitch, Follow | `http://127.0.0.1:8766/alert.html?type=follow&name=$urlEncode(%user%)$&id=$random(1,999999)$` |
| YouTube, New Subscriber | `http://127.0.0.1:8766/alert.html?type=follow&platform=youtube&name=$urlEncode(%user%)$&id=$random(1,999999)$` |
| YouTube, New Member | `http://127.0.0.1:8766/alert.html?type=member&platform=youtube&name=$urlEncode(%user%)$&id=$random(1,999999)$` |
| Twitch, Sub | `http://127.0.0.1:8766/alert.html?type=sub&name=$urlEncode(%user%)$&tier=%tier%&id=$random(1,999999)$` |
| Twitch, Resub | `http://127.0.0.1:8766/alert.html?type=resub&name=$urlEncode(%user%)$&tier=%tier%&months=%cumulative%&id=$random(1,999999)$` |
| Twitch, Raid | `http://127.0.0.1:8766/alert.html?type=raid&name=$urlEncode(%user%)$&count=%viewers%&image=$urlEncode(%targetUserProfileImageUrl%)$&id=$random(1,999999)$` |
| Twitch, Gift Bomb | `http://127.0.0.1:8766/alert.html?type=gift&name=$urlEncode(%user%)$&count=%gifts%&id=$random(1,999999)$` |
| Twitch, Gift Sub | `http://127.0.0.1:8766/alert.html?type=gift&name=$urlEncode(%user%)$&count=1&recipient=$urlEncode(%recipientUser%)$&id=$random(1,999999)$` |
| Twitch, Cheer | `http://127.0.0.1:8766/alert.html?type=cheer&name=$urlEncode(%user%)$&amount=%bits%&id=$random(1,999999)$` |
| YouTube, Super Chat | `http://127.0.0.1:8766/alert.html?type=superchat&name=$urlEncode(%user%)$&amount=$urlEncode(%amount%)$&id=$random(1,999999)$` |
| YouTube, Membership Gift | `http://127.0.0.1:8766/alert.html?type=gift&platform=youtube&name=$urlEncode(%user%)$&count=%count%&id=$random(1,999999)$` |
| Ko-fi, Donation | `http://127.0.0.1:8766/alert.html?type=donation&name=$urlEncode(%from%)$&amount=$urlEncode(%amount% %currency%)$&id=$random(1,999999)$` |
| Streamlabs, Donation | `http://127.0.0.1:8766/alert.html?type=donation&name=$urlEncode(%donationFrom%)$&amount=$urlEncode(%donationFormattedAmount%)$&id=$random(1,999999)$` |

Gift Bomb covers a bulk gift. Gift Sub covers one gifted sub, and it stays quiet when `%fromGiftBomb%` is true so a bomb does not also play one card per person.

A raid looks up the raider before it changes the browser address. Add **Twitch**, **User**, **Get User Info for Target**, and set the login to `%userName%`. That supplies the profile picture. Raids, resubs, and gifts play a short burst of fireworks over the card.

A cheer and a super chat look for `alerts/sounds/cheer.mp3`. That file is not included. Drop a short cheer there when you have one. Follows, subs, raids, and gifts play `alerts/sounds/swipe.mp3`.

Preview: `http://127.0.0.1:8766/alert.html?type=follow&name=GUNNER`

## Now playing

`LoFi` and `High Intensity` start paused when OBS opens. Ctrl+Shift+Right and Ctrl+Shift+Left move only the playlist that is playing. The line is added on scenes that already contain those sources.

## YouTube quota

Chat from the website does not spend the Data API quota. The key is used only if that website feed breaks. Viewers, Super Chats, gifted memberships, new memberships, and moment links stay on the website path. If the watch page cannot be parsed, the YouTube peak and the YouTube moment link stay blank. They are not filled with a Data API call.

The free quota is 10,000 units per day, and it resets at midnight Pacific time. A healthy website feed leaves that whole day unused.

## Not in this pack

Panels, the wordmark transition, interaction clips, the LUT, and WinWhisp stay out. A 365-day credits screen is later. The day files are already shaped for it.

Anton is the wordmark font, by Vernon Adams, under the SIL Open Font License (`fonts/OFL.txt`).
