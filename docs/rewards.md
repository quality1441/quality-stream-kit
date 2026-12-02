# Reward commands

Do this **after** the alerts pack from [alerts.md](alerts.md). Back up Streamer.bot before adding Fetch URL actions. Put `rewardItems` in `chat/chat-config.json` on the **OBS destination** (copy from `chat/chat-config.example.json`). Empty lists refuse every command.

Each offered command is one item. [Streamer.bot](https://streamer.bot/) asks the chat server if that person holds the reward, then plays the item. The chat server does not play the sound, show the effect, or change the voice itself.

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

## Streamer.bot wiring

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
