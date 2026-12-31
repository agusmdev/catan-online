# DESIGN.md: Beato

How every screen of Catan looks and behaves. The tokens are in `frontend/src/styles/tokens.css`; this file says when to use them.

## Intent

You are in a medieval hall. **Up there is a place; down here is the table, and your papers lie on it.** The game is the table itself. Every page outside it stands somewhere in the same hall: one idea for each page, carried by light, material and real things, not by ornament. What you read and press is calm, readable, and quick to use with one thumb.

1. **The board is the star.** Nothing else on a game screen has large colour areas, movement or ornament.
2. **Plain vellum, dark ink.** Text sits on a flat surface. No ruled lines, texture or image behind it. The one exception is the title of a page: it stands on the picture, in a shade that keeps it above 4.5:1 whatever is painted there (`shade`, `shade-top`, `shade-side`).
3. **Ornament on one edge.** The braid sits on one edge of a region, once. Never as a frame, never inside a list.
4. **Pigment always has a quill line.** Any coloured shape has an outline in `quill`. It keeps white and orange visible on vellum, and red and green visible at night.
5. **Colour is never the only signal.** Players have a crest and a road pattern, resources an icon, states a word or a shape.

## Surfaces

The body is the oak table. Panels are vellum. A surface class sets the background, the text colour and every colour name inside it, so the same component works on both.

| Class | Use |
|---|---|
| `surface-table` | The body, the site header, the game's bars. Add `oak` for the boards |
| `surface-vellum` | Panels, dialogs, sheets, toasts. `Card`, `Dialog`, `Sheet` and `Popover` set it |
| `surface-hall` | On a picture of the hall: pale ink by day and by night, and dark wood until the picture is here |

The materials, all in `styles/app.css`:

| Utility | What it is |
|---|---|
| `oak` | The top of the table, a photographed wood under a shade that keeps text on it readable |
| `table-edge` | The front of the table, where a picture of the hall ends |
| `sheet` | A sheet of vellum: calm in the middle, toned at the edge. `Card` and every dialog have it |
| `carved` | A piece that goes down under a finger. The filled buttons have it |
| `framed` | A picture in a narrow oak frame with a gilded edge |

Inside a surface:

| Token | Use |
|---|---|
| `bg-background`, `bg-raised`, `bg-sunken`, `bg-wash` | The surface, a control on it, a well in it, a hover |
| `text-foreground`, `text-muted-foreground`, `text-faint` | Main text, second text, placeholder and disabled text. All reach 4.5:1 |
| `text-link`, `text-gold-ink`, `text-success`, `text-info` | Links and errors, points and awards, good news, neutral news |
| `border-line`, `border-line-strong` | Separators, and the edge of a control (3:1) |
| `border-quill`, `stroke-quill` | The outline of any pigment |

Everywhere the same: `vermilion` (the one main action), `gold` (ornament, victory), `overlay`, the terrains (`forest hills pasture fields mountains desert sea`), the resources (`wood brick wool wheat ore`) and the players (`player-blue player-red player-orange player-white`, and `player-green player-brown` for games of 5 and 6, with the values of `PLAYER` in `features/board3d/palette.ts`, so that plate, crest and piece are one colour). Text on a pigment is `text-on-<name>`, for example `bg-wheat text-on-wheat`. Never set a player's name in the player's colour.

Tailwind's own palette is switched off: `bg-red-500` or `text-white` does nothing. Never write a hex value in a component.

## Day and night

Every colour token holds both values, `light-dark(day, night)`, so there is nothing to do: never write `dark:`. At night the vellum is seen by candle light: warm and brown, clearly lighter than the table, with pale ink. The pictures of the hall exist twice, and only the one that shows is loaded (`only-day`, `only-night`). The mode follows the system and `ThemeSwitch` changes it. Give painted art (board, cards, crests) the class `art`: it dims with the page. The shared components have it already.

## Type

| Class | Size | Use |
|---|---|---|
| `font-display text-4xl`, `text-5xl` | 48, 64 | Victory, landing |
| `font-display text-3xl` | 36 | Page title (`h1`) |
| `font-display text-2xl` | 28 | Section title (`h2`), large numerals |
| `font-display text-xl` | 23 | Panel and dialog title. The smallest size for this face |
| `text-lg` | 19 | Lead text, a player's name |
| `text-base` | 17 | Default |
| `text-sm` | 15 | Second text, labels |
| `text-xs` | 14 | Counts and captions. Nothing is smaller |

- `font-display` is Grenze Gotisch, for titles and large numerals only. Buttons, labels, tabs and lists use Alegreya Sans, regular or `font-bold`; there is no other weight.
- `initials` gives the ornate capitals: the app's name, or one large initial. Never in a sentence.
- Titles are in sentence case. No text in capitals, no small label above a title.
- Figures are lining and tabular by default, so columns align.

## Space, shape and depth

- Steps of 4 px. Inside a group 8, between groups 16, between regions 24. Page margin 12 at 360 px, 16 from 640, 24 from 1024.
- Every target is at least 44 px: `min-h-touch` when it holds text, `size-touch` for an icon alone. It is in px, because a finger does not grow with the text. Leave 8 px between targets.
- Corners: `rounded-md` controls, `rounded-lg` panels, `rounded-t-xl` sheets. `rounded-full` only for the timer and count badges.
- `shadow-chip` for what a player can pick up, `shadow-panel` for what lies on the table, `shadow-float` for what is above everything.
- Order: `z-board`, `z-piece`, `z-hud`, `z-nav`, `z-dialog`, `z-popover`, `z-toast`. No other z-index.

## Large text

Many players read with text at 200%. Every component and screen must work like that at 360 px: nothing cut, nothing on top of something else, no page that scrolls sideways.

- Text and what is around it are in rem, so they grow. Pictures (cards, dice, crests, road patterns) are in px, so the text gets the room.
- A box with text has a least height, never a fixed one: `min-h-14`, not `h-14`.
- The five resources: `grid-cols-[repeat(auto-fit,minmax(3.1rem,1fr))]`, never `grid-cols-5` in a sheet. The main action of a sheet stays in view with `sticks-low`.
- A row wraps: `flex-wrap`, and `basis-*` for the width at which a part takes its own line. For a row of equal things: `grid-cols-[repeat(auto-fit,minmax(5rem,1fr))]`.
- `Button` and `Badge` take a second line by themselves. Do not add `whitespace-nowrap`.
- `truncate` only for a name that a player wrote, and only where the whole name is somewhere else.
- What cannot wrap, such as a table or the hand in a game, scrolls by itself in `overflow-x-auto`.

## Motion

| Token | Value | Use |
|---|---|---|
| `duration-press` | 120 ms | Press, hover, colour |
| `duration-quick` | 160 ms | Tooltip, popover |
| `duration-ui` | 220 ms | Dialog, a card that moves |
| `duration-sheet` + `ease-drawer` | 280 ms | Bottom sheet |
| `ease-out` | strong ease-out | Anything that enters or leaves |
| `ease-in-out` | strong ease-in-out | Anything that moves across the screen |

- Ready to use: `animate-fade-in`, `animate-pop-in`, `animate-sheet-in` and their `-out` pairs. For a piece on the flat board: `animate-rise` when it gets stronger and `animate-go-home` when it leaves.
- Common movement stays under 300 ms, toasts too (220 ms).
- Animate only `transform` and `opacity`. Name the properties; never `transition-all`. Never `ease-in`.
- Hover, tabs, counters and keyboard actions do not move.
- What happens in the game plays over the table (`features/game/motion/`): dice, the cards they give, a theft, a new piece, an award, the victory. A roll with its cards, and the victory, may last up to 1.2 s; one card, piece or award less than that. The table under it already shows the result: every number and the hand change at once. Only the dice of the 3D table come first: while they roll (0.85 s) the panels wait with what was rolled, and any tap, key or next move ends that wait.
- On the 3D table things have weight: a roll with what it gives may last 2.2 s, and the note with the cards of each player 0.6 s more, the robber's walk 1.5 s, and the victory, with the camera around the towns of the winner, 6 s. The rules are the same: the state under it is already the new one, and any tap or the next move ends it in 150 ms.
- **The opening shot.** When a game begins, the 3D table is seen from a chair: the hall with its fire, window and chairs, for half a second. Then the eye rises in 2 s to the view of the game (`features/board3d/useOpening.ts`). It comes once for each game, for a player at its beginning and for a spectator at their first look (`features/game/table3d/useFirstLook.ts`). Any tap or key ends it at once; a tap on the board does only that, and one on a panel also does what it is for. There is none after a reload or for who comes back, with less than 15 s left for an own move, with reduced motion, in a hidden tab, or on a device that draws slowly.
- Such a scene never takes a tap, never moves the layout, and ends with any tap or key. When the next move comes, what is left ends in 150 ms. Nothing plays after a reload, a reconnection or in a hidden tab. Only the results of a finished game wait, until the victory ends.
- The tutorial has the same movements. Its next words come when the movement can be understood, which is before it ends: the dice are read, the card is in the hand, the piece stands. A tap or a key brings them at once.
- With reduced motion things fade and nothing moves. On the 3D table a soft light says where a new piece or the robber stands. The tokens above already do this. Put any other movement behind `motion-safe:`.

## Sound

The sounds (`features/game/sound/`) belong to the movements: they start at the moment that is seen and end when a tap or the next move ends the scene.

- `cues.ts` says which sound a move has and when, from the same scenes and stories that move the pieces. A sound depends on the kind of thing that happened, never on what it was: a hidden theft sounds as one that the viewer sees, and dice sound the same whatever they show.
- Everything that sounds is also on the screen. What has no movement, such as my turn, my clock, a message or an offer, is in `TableSounds.tsx`.
- Effects are on at a moderate volume. The hall, and the call when it is my turn, are off until the player wants them. `SoundButton` is a tool of the board, and the same settings are at home.
- Nothing sounds in a hidden tab, except that call. Nothing sounds before the first tap, and what was missed never comes later.
- Six sounds at most at a time. The voice of a screen reader comes first: what may sound beside it is short, and softer than the pieces.

## Screens

**Game.** The game screen is a table: `features/game/screen/GameScreen.tsx`, with an example game at `/diseno/partida` and in every important moment at `/dev/mesa3d`. The scene fills the window behind everything (the 3D table, or the flat board), and what a player needs lies on it as a thing. [docs/ART3D.md](docs/ART3D.md) says what the scene looks like.

- **The view of the game.** On a wide window the eye is at 44 degrees and close (`VIEWS` in `features/board3d/camera.ts`): the land has depth, the hall looks over the far edge of the table, and candle, tankard, dice cup, map and nuts stand where no plate is. It is as low as it can be: from lower, a city hides a part of the number behind it. A phone looks down more steeply, because its island needs the height.
- **Two materials.** `t3-oak`: hewn boards with a thickness, for who plays, what to do and the buttons. `t3-sheet`: thick vellum with a worn edge, for what is read or decided. Always with `surface-table` or `surface-vellum`, so that text stands on a flat ground; wear and shadow stay outside it. Shadows fall as in the hall: to the right by day, from the high window, and to the left at night, from the fire. All of it is in `features/game/table3d/table3d.css`.
- **The island never changes size because something happened.** `useCovered` measures what lies at each edge (`data-covers`) and gives the camera the rest as `insets`. On a wide table the camera keeps free of the whole column of the actions, so what opens there never lies on a harbour. At rest no harbour, number or place lies under a plate, the bank, a button or the hand: what lies only on a part of a side has `data-place` or `data-lies`, and `features/board/room.ts` moves the island, or makes it a little smaller, until it is clear. `e2e/table3d.spec.ts` measures it.
- **Seats are sides of the table.** The next player is on the left, then across, then on the right, clockwise. Gold and candle light are round who plays. The answer to an offer stands on the seat of who gave it.
- **Whose piece is it?** Each plate has a band in the full colour of its player along the upper rim, with the same dark and pale line as their pieces. It lies on the wood, so it takes no room. Gold is for the turn and stays round the whole plate; the band never changes, blinks or grows.
- **The hand** is a fan from the lower edge: equal cards together, always in the same order, with the number at the upper left, because the next group may lie over the right part, and the name on a band at the lowest part in view. At least two thirds of a card show, and it rises whole under the mouse or the finger. Development cards stand apart from the resources.
- **Placing a piece** puts `PlacingBar` over the hand, which rests lower with its numbers and pictures in view. On a phone on its side or a small laptop it takes the place of the actions, which all wait, so the island gets the height; on a wide table it stands over them. It never covers the island, and what the robber does is said once, in that bar.

`TableLayout` only says where each thing lies; `Table` knows the game. There are three layouts (`features/game/screen/useLayout.ts`). Their 1280 px is 80rem: with text at 200%, a window of 1440 px gets the board and one column, not a board squeezed between two.

- **Column**, portrait. When large text needs more room, each seat takes a row, the things scroll over the scene, which stays, and the action bar stays at the bottom. The names of the cards stay whole: the hand scrolls sideways.
- **Side**, landscape below 1280 px wide or up to 640 px high: phones on their side, small laptops. The seats scroll; the hand and the actions stay in the window.
- **Wide**, from 1280 px wide and over 640 px high.

| Thing | Column | Side | Wide |
|---|---|---|---|
| Turn, hint, clock | Top bar | Over the actions, right | Over the actions, bottom right |
| Rivals | A row at the far edge | One under the other, left | Left, across and right |
| My place | Tag over the hand | Tag, bottom left | Bottom left |
| Hand | Over the actions | Bottom | Bottom |
| Dice | On the table over the hand | On the table over the turn | The same |
| Actions | Bottom bar, icon over a short label: Construir, Comerciar, Cartas, and the vermilion main one | The same, right | Construir, Comerciar and the main one, bottom right |
| Costs | `Sheet` | `Sheet` | Over the actions: opens by itself while something can be bought, and with "Construir" or a resource card |
| Development cards | `Sheet`. In the hand from 700 px | `Sheet`. In the hand from 1000 px | In the hand |
| Trade, discard | `Sheet` of 62% of the height at most: the island stays in view above it | `Sheet` at the right, the island at its left | Over the actions |
| Chat, with a count of what is new on its button | `Sheet` of 62% of the height at most, over the keyboard of the phone | `Sheet` at the right | A sheet of vellum over the actions, in the free part of their column. The board stays usable |
| Log, bank, players in words | `Sheet` "La mesa" | The same | The log is a scroll, top right, with the last line on it. The bank is a row of piles, bottom left |

**Spectators.** Who only watches has no hand and no buttons: the action bar says "Estás mirando" and how late (`SpectatorNote`), and all players have their seats, the first one on the near side. On an upright phone all are over the board and fill the rows, three in one or two in each of two, with their whole names. Players see an eye with the number of people who watch in the lower left corner of the board (`Watchers`), and the host taps it to end it.

**The state of a scenario.** An expansion has one sheet of vellum for what its table shows: prices, orders, the next event. On a wide table it lies under the left plate and over the tools of the board, and the island keeps clear of it. A small screen has one strip under the turn with the player's own numbers, and a tap opens the same sheet with everybody's numbers and the rules. It never opens or grows by itself.

Where offers are in a sheet, a new one shows as a line over the board with the button that opens it. Placing a piece happens on the board, with one line of help and the buttons Cancelar and confirm (`PlacingBar`): never a dialog over the board. With large text (`useIsLargeText`) that bar takes the place of the actions in every layout, so it covers no place.

The action bar changes under the finger: the dice become the end of the turn, a sheet closes over it. `ActionBar` takes no press for half a second after that, so a double tap does nothing more. A button that was there already and opens the same panel as before has `data-steady` and takes every press. Give a new set of buttons there a name in `shows`; a button elsewhere that changes its terms is a `MoveButton`.

A sheet or a dialog hides the lines over the board and over the hand. What the player must know at once (the connection, a card just bought, the time that ran out) goes in `News`, and every sheet of the game shows it under its title.

**Pages outside the game.** `Page` (`components/Page.tsx`) is their frame: header, a place of the hall with the title in its shade, the edge of the table, and the content on it, at most `max-w-6xl` (`wide`) or `max-w-2xl` (`read`). Who has no way in yet stands before the closed door: `Gate`, one sheet with one thing to do. A new page takes one of the two and names its place; it sets no padding for the header.

| Place (`scene`) | Page |
|---|---|
| `table-wide`, `table-tall` | Landing, the end of a game |
| `door` | Home, and any page while it loads |
| `wall` | Room |
| `hearth` | Ranked queue |
| `ledger` | Ranking |
| `shields` | Profile, the games of a player |
| `board` | Friends |
| `gate` | Signing in, invitations, what did not open |

`assets/src3d/pages/README.md` says how they are made. On a phone a picture weighs at most 90 KB. No text, button or field waits for one. On a phone on its side (`short:`, a landscape window up to 500 px high) the header scrolls away and the picture is a narrow band.

**Landing.** The table and the island, before anything else. Below 1024 px the words are under the picture (`under:`); from there, and on a phone on its side, they stand beside the island in the shade of the wall (`beside:`). The picture is rendered from the models of the game, with the same pieces in the same places (`features/home/landing-view.ts`).

**Room.** Four chairs behind the table. A chair wears the cloth of its player's colour, with portrait and crest; before it lies the card that says who sits there, and what you can do about it. A free place is a bare chair and a dashed card with its buttons. From 768 px the chairs stand in the hall, in one row; on a phone two by two. Host on a phone: the invitation first, then the chairs. The main action stays at the bottom below 1024 px. When it would take over a third of the window, as with large text, it goes into the page under the chairs. The order in the document is the order on screen.

**Replay.** The game screen without actions (`features/game/end/ReplayViewer.tsx`), in the same three layouts. The controls stay at the bottom: a slider over the moves, then play, steps, turns and speed. What the move changed has a gold ring on the board.

**Charts.** On vellum, like any panel (`features/game/end/`). A line of a player has the quill outline, their pigment and the mark of their roads, and ends in their crest. Every number is also there as text: in a table, or in the label of a slider.

**Chat of a waiting room.** A `Card` that is always open: right under the table on a phone, first in the right column from 1024 px. Its list has a fixed height once there are messages, so nothing below moves, and the field stops above the bar with the start. It goes on in the game.

**News of friends.** An invitation to a room shows as one small panel, under the header or in the lower right corner from 1024 px, until it is answered, hidden or over. During a game it does not show: a count sits on the button of "La mesa", or on a button of its own in the top bar from 1280 px, and the player opens it.

## Keyboard and screen readers

A whole game works with the keyboard alone. `frontend/e2e/keyboard.spec.ts` plays one.

- **One voice.** On the game screen only `features/game/aloud/Announcer.tsx` says what happened. A panel does not add its own live region for news; it may have one for what the player is doing in it, such as "Te faltan 2 cartas".
- **Urgent** (may interrupt): it is my turn or the rules ask me for something while I waited, a theft from me, my time is ending, the end of the game. **Polite** (waits for a pause): the roll and what I received, offers to me and the answers to mine, what others write in the chat, awards, buildings, my own moves.
- News that comes together is said together, at most five sentences. What is left out is in the log. Only events of the player's own seat are the source, so nothing hidden is ever said.
- **Focus** stays where the player put it. When its control goes away, `features/game/keyboard/FocusKeeper.tsx` puts it on what the game asks for, else on the last thing pressed, else on the main action, else on the action bar. Dialogs give it back to what opened them.
- **The board** is one stop of the Tab key while places are offered. Left and right go through all of them, up and down to the nearest row, Home and End to the first and last. Enter chooses, and Enter again confirms.
- **The board in words** is in `BoardDescription`: terrains, ports, buildings, and each player's roads as connected stretches with their ends and the longest route. Every road of a stretch opens on demand.

## Components

All of them are at `/diseno`, with the states that a screen sets: chosen, disabled, loading, error, empty, offline. Hover, press and focus are real there: use the pointer and the Tab key. Look there first; do not build a second one.

| In `components/ui/` | Notes |
|---|---|
| `Button` | `default` (vermilion: one for each screen), `secondary`, `outline`, `ghost` (quiet), `destructive` (says what is lost), `link`. Sizes `default`, `sm`, `lg`, `icon`. A disabled `default` rests in dull wax, and a text next to it says what is missing. `loading` keeps the width. For a link: `buttonVariants()` |
| `Input`, `Textarea`, `Select`, `Checkbox`, `Switch` | An error is `aria-invalid` plus a sentence. `Select` is the browser's own. The label of `Checkbox` and `Switch` is part of the target |
| `Card` | The panel. `ornament` puts the braid on its top edge |
| `Dialog`, `AlertDialog` | `AlertDialog` only for what cannot be undone. The safe choice gets the focus |
| `Sheet` | Bottom sheet on a phone, centred dialog from 768 px. The main action goes in `footer` |
| `Popover`, `Tooltip` | Popover: detail on tap. Tooltip: mouse and keyboard only, never the only place for something |
| `Tabs`, `Badge`, `Progress`, `TimerRing`, `Skeleton`, `EmptyState`, toasts | `TimerRing` turns thick and red in the last 10 s. An empty state gives the next step |

| In `components/` | Notes |
|---|---|
| `Page`, `Gate`, `Scene` | The frame of a page, the closed door, and a picture of the hall by day and by night |
| `Crest`, `RoadPattern`, `PlayerAvatar`, `PlayerBand` | The signs of a player. The first three have the mark too: one of them goes wherever a colour does. `PlayerBand` is the colour along the upper rim of a plate, in every state of it, and never without the crest. `seal` is the crest for less than 32 px. `large` is the avatar for more than 48 px |
| `PaintedIcon`, `PaintedAvatar` | A thing of the game as a painted object, for 20 to 48 px, and a portrait. With `label` they are pictures for a screen reader, without it decoration |
| `PlayerPlate` | `active` turns it to vellum and says "Juega". `compact` for a phone, `offline` |
| `ResourceChip` | A quantity. `missing` marks what the player lacks |
| `CardFace`, `CardFan` | A painted card, 2:3, with its name under it, because no picture holds words. The hand in stacks: `selected`, `disabled`, and a stack of 0 is grey. The game's own hand is `HandFan` in `features/game/table3d/`, on show beside them |
| `Icon`, `GameIcon` | `Icon`: our icon sheet, in the colour of the text. `GameIcon`: a thing of the game by its code; resources are painted signs |
| `DiceRoll`, `NumberToken`, `TradeOfferRow`, `ThemeSwitch` | An offer is always read from the player's own side: "Das", "Recibes" |

**Art.** Every picture comes from `@/lib/art`, which `assets/pack` writes: never a path in a component, never a copy of a drawing. Use the components above first. For the rest, such as awards or the emblem: `pictureUrl(name)` for an `<img>`, `sprite(name, density)` for the board and the dice, `iconUrl(name)` through `Icon`. The full table is in [assets/README.md](assets/README.md#packing-for-the-app).

**Icons.** A thing of the game or a person is a painted object: `PaintedIcon`. A control, such as close or copy, is a plain sign: `Icon` first. Lucide only for signs that we have not drawn: cross, arrows, chevron, sun, moon, spinner.

**Every control has** hover, press, focus (`focus-ring`), disabled, loading and error. A disabled button has its reason in text next to it.

## Tone

Spanish with "tú", short, calm, and a little dry. A button is a verb: "Terminar turno". An error says what happened and what to do: "La sala está llena. Prueba con otra o crea la tuya." No fake medieval speech, no exclamation marks except for a victory.

## Avoid

- A second vermilion button on the same screen, or a dangerous button next to it.
- Cards inside cards. Use space or a `border-line`.
- Blur, coloured glows, gold text effects, burnt edges, scrolls and wax everywhere. A gradient under text, except the shade of a title on a picture.
- Colour bars on one side of a list item. The band of a player is paint on the rim of their plate, and only there.
- Information that exists only in a tooltip: phones have none.

## Proof

`frontend/e2e/design.spec.ts` measures every pair of text and surface in both modes, every text on the two sample pages, the size of every target, and the width of the page at 360, 768 and 1440 px. It repeats this with text at 200%, opens the game on phones on their side, and measures how long things move. Add a new token to its lists.
