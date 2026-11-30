# Credits and moments

## Moments

Requires `momentsEnabled` (Features → Moments). Off refuses `!moment` / `!moments` / `!vote` and skips the Moments credits card.

Anyone in Twitch or YouTube chat can send `!moment the clutch` (`!moments` is the same). The title is the rest of the line. The command stays out of the on-stream chat. One person can file one every 30 seconds, up to 100 a day.

`!vote` with nothing lists the commands and the moments filed today. `!vote 1` picks the first moment filed today. `!vote the clutch` picks that title, and a partial title works when only one moment matches. One person has one vote, and a later vote moves it. The command stays out of chat and does not count as a comment. The moment banner header ends with `(!vote)`.

The credits rank moments by votes. The banner is the favorite. A tie keeps the moment that was filed first. With no votes yet, the list stays newest first.

The day file stores a Twitch link and a YouTube link to that second when each broadcast is known. The links are normal watch URLs, so you can open one later and cut the clip on the site. They are not drawn on the credits. A link stays blank if that platform is not live, Twitch past broadcasts are off, or the YouTube live is not archived.

## Credits

Requires `credits.enabled` (Features → Credits). Off skips every ending banner even if individual cards are on.

While you are live, the chat side records bits, new subs, gifted subs, gifted YouTube memberships, new YouTube memberships, Super Chats, comments, and moments. Biggest donation of the day combines YouTube Super Chats with Twitch charity donations from chat. Ko-fi and Streamlabs are not recorded. If the same person gives more than once in the same currency, those amounts add together, and the number by the name is that person's total. Stream totals add Twitch and YouTube into one number each. Most viewers is the two peaks added. Followers is the Twitch change plus YouTube subscribers. New subs is Twitch subs plus YouTube memberships. Gifted is the gift count from both platforms. If a viewer page cannot be read, that peak is left out of the sum instead of counting as 0. A Twitch follow or a YouTube subscribe is recorded by name when that alert plays. Someone who subscribes or joins a membership themselves is listed too. Gifted Twitch subs and gifted YouTube memberships share one banner, Most gifted of the day. Each one counts as a gift, on either platform. A tie keeps the person who reached that total first. Comments from every platform share Most comments of the day. One person wins. The number by the name is that person's comments, and the card ends with the chatter count. Moments from Twitch and YouTube share one favorite. Only the top moment wins.

Chat announces when someone takes a reward, for example "Ada earned VIP for the day". The same person is not announced again until someone else passes them. VIP for the day is only the bits leader. When someone passes that total, Twitch VIP moves to them and the previous person loses it. A tie keeps the person who got there first. Ending the stream, or closing the chat script, removes VIP from whoever has it. Put `twitchClientId` and `twitchAccessToken` in `chat/chat-config.json`. The token belongs to the broadcaster and needs the `channel:manage:vips` scope. Without those two values the credits still track the leader, and no VIP call is sent. If the VIP list is already full, Twitch will not add the new person. Voice changer, Soundboard, and Background effect are chat commands. The setup is under [Rewards](rewards.md).

Each banner is a small window. The bar is the award, such as Most comments of the day, plus the prize for winning it. Platform icons stay on each name, not in the title bar. Stream totals use the same window, titled Stream Totals for the day. After every award, a last window lists who joined: Twitch followers with YouTube subscribers, then people who subscribed or joined a membership themselves. Each name keeps its platform icon. Names sit in columns, about six across. The person's name is the large line on an award, with a small trophy beside it and the amount they won with. Everyone else is listed under that line, and the card ends with the day's total. A tie keeps the person who reached that total first.

The files are `chat/stats/YYYY-MM-DD.json`, one per stream day. A stream that crosses midnight stays in the start day's file. The next time you go live on a new local date starts a new file. Old files are left in place so a later 365-day roll can add them up. Deploy does not copy or delete them.

Preview credits at `http://127.0.0.1:8765/endscreen.html?demo=1` while the script is running.
