# Alerts

Stream alerts need `alertsEnabled` (Features → Stream alerts). Off skips new Alerts sources and `Alerts Scene` on Create / update scenes, and locks Alert preview Fire. Reward alerts need `perks.enabled` (Features → Perks / reward alerts).

Live follow / sub / raid / cheer style alerts are fired by [Streamer.bot](https://streamer.bot/) via OBS → Set Browser Source URL. Chat, reward leader cards, and now playing do not need Streamer.bot for that path.

**Back up Streamer.bot** before importing. A fresh git clone does not include an `.sb` file; the config GUI builds it. An **Export kit** folder includes a generated `.sb` for sharing.

## Stream alerts

Alerts are a full-canvas browser source. Card size and position come from `alerts` in config (defaults 540×120 at 1010,180), so fireworks can bloom around the card. Streamer.bot changes the address when an event comes in. Connect OBS under **Servers/Clients**. In the config GUI **Setup → Streamer.bot** section, set the scene and source names, then **Download .sb** (or copy the import string) and Import in Streamer.bot. Actions land in group `Quality Stream Kit`. Defaults match starter scenes (`Alerts Scene` / `Alerts`); older packs used `[NS] Alerts` / `Alerts-BrowserSource`.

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

## Reward alerts

The reward alert fills its browser source. The card drops from the top, bounces, and falls off the bottom. Card size and position come from `rewardAlerts` in config. When `perks.enabled` is on, **Create / update scenes** adds a shared full-canvas `RewardAlerts` source on each layout scene (same pattern as `Alerts`), at `http://127.0.0.1:8765/rewardalert.html`. With perks off, that source is not created. It listens for reward events on its own. Streamer.bot does not change this address. Older installs named `RewardAlerts-BrowserSource` are still resized to full canvas when perks are on and you run Create / update scenes.

Leader chat commands that unlock sounds, voice, and effects are covered in [Rewards](rewards.md).
