# Socket behaviour

One WebSocket per tab at `/ws`, one JSON object per text frame. Shapes: `socket.schema.json`. HTTP changes rooms and the queue, and the socket reports it. The socket carries the game. The server handles the messages of a socket one at a time, so answers come in the order of the requests.

## Opening

- **WS-AUTH-1** The handshake gets 403 unless `Origin` is `FRONTEND_URL`. The URL carries no token: URLs end up in logs.
- **WS-AUTH-2** `hello` comes first, within 5 s; anything else closes with `hello_expected`. Until then the server sends nothing. It checks `protocol`, then `token` as a bearer token, then sends `welcome`. A second `hello` gets `invalid_message` with `about` null. Never log a token or invite code.
- **WS-AUTH-3** When a session ends (logout, expiry, deactivated user), its sockets close within 5 s.
- **WS-AUTH-4** On `sign_in`: if a register or login request is in flight, wait for it. Then, if the stored token is not the one this socket sent in `hello`, reconnect with the stored one. Otherwise forget it and show the login; connect when a token is stored again, by any tab. A guest who registers in mid-game gets a new session this way and stays in.
- **WS-VER-1** `hello` and `closing` never change shape, so any two versions understand them.
- **WS-VER-2** A lower `protocol` than the server's closes with `outdated_client`: the browser reloads. A higher one, during a deploy, closes with `server_restart`: it reconnects, and reloads after 5 of these in a row with no `welcome`. It reloads by itself at most once for each version and never twice in 5 minutes, and never over typed text, an open dialog or a pending move. Otherwise it shows a button. `frontend/src/lib/reload.ts` is the one place that does this.
- **WS-VER-3** Raise `ProtocolVersion` when an open tab would misbehave: something removed, renamed or with a new meaning, a new client message, or a new key in one. The server rejects what it does not know. Browsers ignore unknown types, keys and enum values; an unknown `rejection` is final. Version 2 came with games of 5 and 6, version 3 with Mareas, version 4 with Caravanas y Fronteras, and version 5 with Murallas y Estandartes: an older page cannot draw them.
- **WS-CONN-1** To reconnect, wait 0.5 s, doubling up to 10 s, with random variation, and at least `retry_after_ms`. Only a snapshot, a `room` or 30 s connected puts the wait back to 0.5 s. When the person asks, or the browser says that it is online, try at once, but still not before `retry_after_ms`. Then `hello`, `watch` the same target, and send the pending move again.
- **WS-CONN-2** The server pings (protocol frames) every 10 s and drops a socket silent for 10 s more. After 15 s of silence the browser sends `ping`, and reconnects if nothing arrives in 5 s. It also reconnects if a `watch` or `move` has no answer in 10 s.

## Following

- **WS-WATCH-1** `watch` follows one room or game, in place of the last. The answer is `room`, a snapshot or an `error`; a null target has none. First join, reload, gap, reconnection and spectator all use it. Ignore messages about anything but the last target.
- **WS-WATCH-2** A user with a seat always gets that seat. Others get the spectator messages, if they may watch. After `left`, a person is like anyone without a seat: their socket gets that `game_status` and then follows nothing.
- **WS-WATCH-3** The server subscribes, reads the state, sends the snapshot, and then what arrived meanwhile, without the updates up to the snapshot's `seq`.
- **WS-WATCH-4** Each socket gets the updates, `game_status` and `game_over` of a game in the order the server stored them. A process that may have missed one sends its sockets a new snapshot unasked. A snapshot always replaces the screen.
- **WS-WATCH-5** After any failed `watch` the socket follows nothing. After `rate_limited` or `server_error`, send it again 1 s later. `not_found` is final: show it, with a button to try again.
- **WS-ROOM-1** Only members get a room, and so its code. Colours obey O-SEAT-1. The host can start when no seat is empty and every other person is ready.
- **WS-ROOM-2** HTTP answers and socket messages can cross: keep the highest `version`. A room with the same `version` is shown too: only `connected` changed, and for equal versions the socket wins over HTTP.
- **WS-QUEUE-1** On `matched`, only a tab that shows the queue opens the game. If it was offline then, `welcome.game_id` tells it.
- **WS-QUEUE-2** A person is in one place at a time. Joining the queue leaves the room, entering a room leaves the queue, and a running game refuses both with `already_playing`. Guests cannot join the queue.
- **WS-QUEUE-3** A queued person with no connection is not matched. They keep their place for 60 s, then leave the queue. After a change made through another server process, `queue` can arrive up to 1 s late. `matched` can arrive without a `waiting` before it.
- **WS-QUEUE-4** A ranked game has 4 people, or 3 when one of them has waited 30 s, the variable board, 90 s turns, and no bots at the start. People are grouped by rating. The accepted difference grows with the wait, and after 3 minutes the difference of the one who waits longest counts for the whole group.
- **WS-SEQ-1** Each accepted move adds 1 to `seq` and sends one update to each viewer. If the screen shows `n`, apply `n + 1` and ignore `n` or lower. Higher is a gap: send `watch` once and ignore updates until the snapshot.
- **WS-SEQ-2** `game_status` does not add to `seq`. The latest wins. If its `seq` is higher than the screen's, it is a gap; if lower, take its `players` and ignore its `clocks`.
- **WS-SEQ-3** Every update has the full view, about 5 KB; a snapshot has 16 KB. Keep `permessage-deflate` on: it leaves 1 KB and 1.4 KB.

## Moves

- **WS-MOVE-1** The server takes the moves of a game one at a time and stores each before announcing it. It retries a player's move that lost a race on `UNIQUE (game_id, seq)` itself.
- **WS-MOVE-2** `expected_seq` is stale only if **the sender's own seat has moved since**, by the person, the timer or a bot. Then, or if it is above the current `seq`, the answer is `out_of_date`. Otherwise the engine judges the move on the current state. Other seats' moves never make it stale: trade moves repeat turn and terms, and nobody else can use up a seat's discard or turn.
- **WS-MOVE-3** One pending move at a time. It ends with a final `move_rejected`, with an `error` about `move`, or once both `move_accepted` and the state of its `seq` or a later one arrive, in either order. Ignore answers to other moves. The action `stop` drops it.
- **WS-MOVE-4** The same `client_move_id` gets the same answer, even after a restart, and never plays twice. Accepted ids are in `game_moves`; also store the last final rejection of each seat. The same id with another move is `id_reused`, which is not stored. After a final rejection, `bot_playing` included, a new attempt uses a new id.
- **WS-MOVE-5** After `out_of_date` the browser drops the move and the player decides again.
- **WS-MOVE-6** No legal moves are sent. The browser asks its own `engine_legal`, with its view.
- **WS-MOVE-7** A readable `move` is always answered by `move_accepted` or `move_rejected`, also over the rate limit. `error` about `move` is only ever `invalid_message`. The socket need not follow the game.
- **WS-MOVE-8** `rate_limited` and `server_error` are not final and not stored. The move stays pending: send the same message again after 1, 2 and 4 s. A reconnection does not reset the count. After the fourth failure drop it and send `watch`: the snapshot tells whether it counted.
- **WS-MOVE-9** Order of the checks, after the rate limit: `client_move_id`, also for a person who left; `not_a_player`; game over, `stopped` included (`rules` with `game_finished`, O-MOVE-1); `bot_playing`; `out_of_date`; the engine.
- **WS-MOVE-10** A timer's move counts only while the clock that caused it is still the stored one. A bot's counts only while the bot controls the seat, the phase and turn are those it decided on and the seat has not moved since. Check this in the transaction that stores the move. A lost race drops the move, and the server looks again at who must act.

## Clocks and absent players

- **WS-CLOCK-1** Time left is `deadline - server_time` on arrival, counted down with `performance.now()`. Never use the browser's date.
- **WS-CLOCK-2** The server alone decides. It plays the default move (O-TIME-1) 1 s after `deadline`, to allow for the network. Until then the person's move counts.
- **WS-CLOCK-3** Each seat in `must_act` that a person controls has a clock, unless `turn_seconds` is null: then the game has none. `Main`, setup settlements and the voyage of the expansion Voyages get `turn_seconds`, every other phase 30 s; the two free roads share one. A clock starts with its phase (a new round of first rolls is a new phase), and moves within the phase do not restart it. When cards, a 7 or settlers called for a favour (CF-DUEL-5) interrupt `Roll` or `Main`, going back restores what was left there. The second part of a paired turn (R-BIG-8) is a turn of its own, with a full clock.
- **WS-CLOCK-4** Deadlines are stored. Each server process stores every 5 s that it is alive; after 15 s without, it ended at the last of these, and if it still runs it closes its sockets. Only the process that holds a person's socket plays their time-outs; any process does the rest. When that process ends, their clock is `paused` from that moment, with control still `player`, and grace starts 30 s later unless they are back. The start of a game gives the same 30 s to begin watching. While no process is alive nothing runs: every stored deadline moves by that time.
- **WS-AWAY-1** A person is connected while a socket watches the game from their seat. Without one, `grace` starts, at once except in WS-CLOCK-4: 60 s, or what is left of 180 s per game. Their clock is `paused`. Coming back in time restores it.
- **WS-AWAY-2** A bot takes over when grace ends (`disconnected`), when the person is `idle`, or when they leave over HTTP (`left`).
- **WS-AWAY-3** `resume_play` gives the seat back at once, and everyone gets `game_status`. The browser sends it only when the person asks: reconnecting alone does not, so a forgotten tab cannot take the seat. `left` is final.
- **WS-AWAY-4** `resume_play` restores the time that was left when the bot took over, or 10 s if less; that raise happens once per clock. A clock that would have started under the bot is full. If the person already plays or the game is over, nothing changes and only the sender gets `game_status`.
- **WS-AWAY-5** `idle` means time-outs in two different turns, with no accepted move of the person and no `resume_play` in between. All before turn 1 is one turn. A rejected move does not reset the count.
- **WS-AWAY-6** When all people are gone, bots finish a ranked game. A private game with no person connected for 10 minutes is `stopped`.
- **WS-AWAY-7** In a ranked game, a person whose seat a bot holds at the end lost it, whatever the bot did: they left, lost the connection or were idle. Who came back and took the seat again has the real result.

## Friends and invitations

Everything here is asked and answered over HTTP (`/friends`). The socket only says that something is new.

- **WS-NEWS-1** `friend_request`, `friend_added`, `room_invitation` and `room_invitation_ended` go to every socket of the user, through any server process, whatever it follows. They are no answer to `watch` and change nothing that is followed. A browser with a registered user keeps a socket open on every page. Guests have no friends and get none of them.
- **WS-NEWS-2** They tell only what the HTTP answer shows that person at the moment of sending: the server reads it then, for them. An invitation has neither the code nor the id of the room. Nobody is told of a request from a person they blocked, of one that was declined or withdrawn, or of a friendship that ended: the lists show it when they are asked again.
- **WS-NEWS-3** They are not kept for who is away. After every `welcome` the browser asks the HTTP endpoints again, and an HTTP answer asked for after a message wins over it. A message may come twice, or tell what the browser already knows: say it to the person once.
- **WS-NEWS-4** `room_invitation` comes when a friend invites, when its `settings` or `people` changed, and when it works again. `room_invitation_ended` comes when it stops working: answered, also in another tab; the room is full, started or closed; the inviter left it; the host removed the invited person; or they are no longer friends. It never says why. An invitation to a full room can work again. Nothing is sent when `expires_at` passes.
- **WS-NEWS-5** In a game they wait at the edge of the screen: they never cover the board, the hand or a trade, take the focus or open by themselves.

## End, talk and privacy

- **WS-END-1** `game_over` follows the last update, and comes again when `rematch_room_id` appears. Winner and points are in the view. A `stopped` game has no last update and its view keeps its phase, so trust `outcome`.
- **WS-TALK-1** Reactions reach every viewer, sender included, and are not stored. `react` and `resume_play` need a socket that follows that game from a seat; otherwise `not_allowed`.
- **WS-TALK-2** The chat of a waiting room and of its game is one, because both have one id. It is written and read over HTTP, `/games/{id}/chat`, by people with a seat there, also after the end of the game. `chat` only brings what was stored to those who follow the room, or the game from their seat, sender included. It names the person and not the seat: in a room people change places and go. Spectators never get it, nor who left or was taken out. Neither does a person who blocked the author, over HTTP either; nobody tells the author. It is not kept for who is away: after every `room` and every snapshot the browser asks HTTP again. `chat` came later than version 1 of the protocol, and a page that does not know it ignores it (WS-VER-3).
- **WS-HIDE-1** Build a spectator's messages as `SpectatorGameMessage`: `tools/contracts` proves it cannot hold a hidden card. No schema can tell seat 1 from seat 2, so copy `events` from that seat's `Delivery` and `view` from its `engine_view`, and test it.
- **WS-HIDE-2** A rejected move uses no `seq`, changes no clock and reaches only the socket that sent it. Any trace of a failed `confirm_trade` would reveal a bluff (O-TRADE-10).
- **WS-HIDE-3** With `delay_ms`, everything a spectator gets, snapshots included, is that old, and its times show the delayed moment. Until `delay_ms` after the start they get `not_found`.
- **WS-HIDE-5** Only the games of rooms have spectators, and only if the host allowed them before the start (off by default). `delay_ms` is 60 000. A game has at most about 20. The host can stop them all or remove one at any time; then their socket gets `not_found` about `watch`. The setting, the count for the players and the names for the host come over HTTP, `/rooms/{id}/spectators`. For who has only the link, HTTP answers with the same delay, also about the end. So does the list of public rooms, `/rooms/public`, which gives everybody the code of a room that its host made public.
- **WS-HIDE-6** A bid by the clock is a bid of no cards (CF-LAN-2), so for everybody but its own seat its `origin` is `player`, also in `recent`.
- **WS-HIDE-4** A bot's delay does not depend on its hidden cards: choose it before the bot decides.

## Limits and closing

- **WS-LIMIT-1** A message has at most 4 KB. A socket may send 5 per second, 20 in a burst, and one reaction every 3 s. Above that a message gets `rate_limited` and is not handled; 50 of those in a minute close the socket.
- **WS-LIMIT-2** A user has at most 5 sockets. At `hello`, a sixth replaces the oldest that does not watch a game from a seat, or the oldest if all do.
- **WS-TAB-1** Only the newest socket watching a game plays its seat: the last to send `watch`, in one order kept in the database for all processes. The older one closes, and the seat never counts as disconnected.
- **WS-CLOSE-1** `closing` is the last message, then close code 4000. Follow `action`, even for an unknown `reason`. A close without `closing` means `reconnect`, except code 1009 (a frame over the server's hard limit), which means `stop`: the browser must not send that message again.
- **WS-CLOSE-2** Reasons and actions:

| Reason | Action | When |
|---|---|---|
| `outdated_client` | `reload` | WS-VER-2 |
| `hello_expected` | `reconnect` | WS-AUTH-2 |
| `sign_in_failed`, `session_ended` | `sign_in` | WS-AUTH-2, WS-AUTH-3. The browser follows WS-AUTH-4 |
| `replaced` | `stop` | WS-TAB-1, WS-LIMIT-2. A "play here" button connects again |
| `server_restart` | `reconnect` | A random wait of up to 3 s. Also WS-VER-2 |
| `rate_limited` | `reconnect` | WS-LIMIT-1, after 30 s |
| `message_too_large` | `stop` | Over 4 KB. Do not send it again |
| `too_slow` | `reconnect` | More than 1 MB is waiting to be sent |

## Examples

`>` is from the browser, `<` from the server.

```
Normal move                                  Crossing answers: all three saw seq 41
> move {expected_seq 41, id A, build_road}   seat 1 > move {41, accept_trade}   < accepted 42
< seat_update {seq 42, events, view}         seat 2 > move {41, decline_trade}  < accepted 43
< move_accepted {id A, seq 42}               seat 0 > move {41, build_road}     < accepted 44
  others: < seat_update {seq 42}             seat 3 > move {41, accept_trade}   < illegal_target
                                             (the road closed the offer, O-TRADE-7)
Lost connection                              Two tabs
> move {41, id B, end_turn}   (line drops)   tab 1 plays
  others: < game_status {seat 0: grace}      tab 2 > hello, watch game
> hello   < welcome {game_id}                tab 2 < seat_snapshot
> watch   < seat_snapshot {seq 42}           tab 1 < closing {replaced, stop}
> move {41, id B, end_turn}                  tab 1 shows "play here", does not reconnect
< move_accepted {id B, seq 42}
  if the timer had moved first: < out_of_date
```
