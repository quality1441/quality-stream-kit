# Next steps (after Quick start)

Quick start gets you starter scenes, chat, the alerts path, and credits on Stream Ending. These pieces stay manual on purpose.

| Goal | What to do |
| --- | --- |
| Now Playing | In OBS, add **VLC Video Source** inputs named like `musicSources` in config (defaults `LoFi` and `High Intensity`). Point each at your playlists. The kit adds the Now Playing browser bar; it does not create the VLC sources. |
| Captures | Add webcam, game, or display capture into the layout scenes yourself. Starter scenes are chrome (layouts, chat, alerts), not a full production scene. |
| Reward commands | In the **destination** folder, copy `chat/chat-config.example.json` to `chat/chat-config.json`, fill `rewardItems`, then wire Streamer.bot Fetch URL actions per [rewards.md](rewards.md). Back up Streamer.bot before rewiring. Empty `rewardItems` lists refuse every command. |
| VIP for bits leader | Put broadcaster `twitchClientId` and `twitchAccessToken` in `chat/chat-config.json` with `channel:manage:vips`. Without them, credits still track the leader; VIP is not moved. |
| Chat OBS flags | On the Chat browser source: leave **Shutdown source when not visible** and **Refresh browser when scene becomes active** unchecked. Set **Page permissions** to read access for scene collection info. |
| Credits OBS flags | On Credits: **Shutdown source when not visible** on, so each cut to Stream Ending replays the scroll. |
| Canvas | Layouts are drawn at 2560×1440. Create / update scenes scales item placement to the current canvas. |

More detail: [setup.md](setup.md), [alerts.md](alerts.md), [rewards.md](rewards.md), [credits-moments.md](credits-moments.md).
