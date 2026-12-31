/**
 * What a page shows, read from its elements, and what it must show by the player's own view. The
 * sentences come from the text catalogue; what goes into them is worked out here again.
 */
import { t } from '../../../src/i18n/es'
import type { Page } from '../../fixtures'
import type { GameEvent, PublicView, Seat, SeatView } from '../../../src/types/play'
import { countOf, covers, kindsOf, mapOf } from './board'
import type { ExpansionPlay } from './expansion'
import type { Watcher } from './watcher'

/** The colours of the players, as the pictures and the texts name them. */
const LAST_LINES = 60
/** The hexes of each row of the board, from the first one on. */
const rowsOf = (game: PublicView) => {
  const { hexes } = mapOf(game)
  return [...new Set(hexes.map(({ y }) => y))].map(y => hexes.filter(hex => hex.y === y))
}

/** Reads the page in one go, so that all of it is of the same moment. */
const readPage = (page: Page, marks: string[]) =>
  page.evaluate(
    ([labels, last]) => {
      const clean = (text: string | null | undefined) => (text ?? '').replace(/\s+/g, ' ').trim()
      const all = (selector: string, from: ParentNode = document) => [
        ...from.querySelectorAll<HTMLElement>(selector),
      ]
      const isShown = (element: Element) => element.checkVisibility({ visibilityProperty: true })
      const shown = (selector: string) => all(selector).filter(isShown)
      const middle = (element: Element) => {
        const { x, y, width, height } = element.getBoundingClientRect()
        return { x: x + width / 2, y: y + height / 2 }
      }
      const board = document.querySelector(`section[aria-label="${labels.board}"]`)
      const hand = shown(`ul[aria-label="${labels.hand}"]`)[0]
      const robber = board?.querySelector('[data-sprite="pieces/robber"]')
      const foot = robber && middle(robber)
      const tiles = board ? all('[data-sprite^="tiles/"]', board).map(middle) : []
      const headings = board ? all('.sr-only > p', board) : []
      /** The list under a heading of the board in words. */
      const headed = (name: string) => {
        const list = headings.find(one => clean(one.textContent) === name)?.nextElementSibling
        return list?.tagName === 'UL' ? all(':scope > li', list) : []
      }
      const lines = all(`[role="region"][aria-label="${labels.log}"] ol > li`)
      return {
        pieces: board
          ? all('[data-piece]', board)
              .filter(piece => piece.dataset.piece !== 'robber')
              .map(piece => {
                const names = all('[data-sprite]', piece).map(one => one.dataset.sprite ?? '')
                return `${piece.dataset.piece} ${names.find(name => !name.endsWith('-shadow'))}`
              })
              .sort()
          : [],
        rows: board
          ? all('.sr-only > ul:first-of-type > li', board).map(li => clean(li.textContent))
          : [],
        /** Of each building one line, and of each player's roads one. */
        built: headed(labels.pieces).map(li => clean((li.querySelector('p') ?? li).textContent)),
        /** What an expansion says after everything of the base game: its title, and each sentence. */
        more: headings
          .filter(one => !labels.own.includes(clean(one.textContent)))
          .flatMap(one => [one, ...headed(clean(one.textContent))])
          .map(one => clean(one.textContent)),
        /** What an expansion has on the board, with its picture. */
        things: board
          ? all('[data-thing]', board).flatMap(thing =>
              [thing, ...all('[data-sprite]', thing)]
                .map(one => one.dataset.sprite ?? '')
                .filter(name => name && !name.endsWith('-shadow'))
                .map(name => `${thing.dataset.thing} ${name}`)
            )
          : [],
        /** What else an expansion draws there: each mark with its id, its text, and its parts. */
        marks: board
          ? labels.marks.flatMap(name =>
              all(`[data-${name}]`, board).map(
                one =>
                  `${name} ${one.dataset[name]} ${clean(one.textContent)}/${one.childElementCount}`
              )
            )
          : [],
        /** The panel beside a wide board, or the strip of a small screen. */
        status: shown('[data-status="brief"], [data-status="whole"]')
          // A low window has the strip in the place of the panel.
          .filter(one => !one.querySelector('[data-status]'))
          .map(one => ({
            isStrip: one.dataset.status === 'brief',
            text: clean(one.textContent),
          }))[0],
        /** The hexes from the nearest to the robber on. */
        robber: foot
          ? tiles
              .map((tile, hex) => ({ hex, away: Math.hypot(tile.x - foot.x, tile.y - foot.y) }))
              .sort((a, b) => a.away - b.away)[0]?.hex
          : undefined,
        hand: hand
          ? all('li', hand).map(li => ({
              said: clean(li.querySelector('.sr-only')?.textContent),
              seen: clean(li.lastElementChild?.textContent),
            }))
          : null,
        /** Everybody at the table, by seat. On a small screen I am only a tag beside my hand. */
        plates: shown('section[data-plate], button[data-plate]').map(plate => ({
          seat: Number(plate.dataset.plate),
          isTag: plate.tagName === 'BUTTON',
          name: plate.getAttribute('aria-label'),
          text: clean(plate.textContent),
          awards: plate.querySelectorAll('svg, img').length,
        })),
        /** The large plates in the sheet of a small screen. */
        details: shown('[role="dialog"] li[data-plate]').map(plate => ({
          seat: Number(plate.dataset.plate),
          text: clean(plate.textContent),
        })),
        /** The last line of the log, on the scroll of a wide table. */
        last: clean(
          shown('button[aria-controls][aria-expanded]')
            .find(one => clean(one.textContent).startsWith(`${labels.scroll}. `))
            ?.textContent?.slice(labels.scroll.length + 2)
        ),
        prompt: clean(shown(`section[aria-label="${labels.turn}"] p`)[0]?.textContent),
        dice: shown('[role="img"][aria-label^="Dados"]').map(one => one.getAttribute('aria-label')),
        /** Null where the log is behind a button. */
        log: lines.some(isShown)
          ? lines.slice(-last).map(li => clean(li.lastElementChild?.textContent))
          : null,
        logLength: lines.length,
        errors: shown('[data-sonner-toast][data-type="error"]').map(one => clean(one.textContent)),
        isTooWide: document.documentElement.scrollWidth > window.innerWidth,
      }
    },
    [
      {
        board: t.board.label,
        pieces: t.board.description.pieces,
        own: [
          t.board.description.terrains,
          t.board.description.ports,
          t.board.description.pieces,
          t.board.description.noPieces,
        ],
        hand: t.hand.title,
        log: t.status.log.title,
        scroll: t.game.screen.log,
        turn: t.status.turn.label,
        marks,
      },
      LAST_LINES,
    ] as const
  )

/** One line of the log. */
function sentence(
  event: GameEvent,
  names: string[],
  me: Seat,
  game: PublicView,
  play: ExpansionPlay | null
): string {
  const say = t.status.event
  const who = (seat: Seat) => ({ name: names[seat], me: seat === me })
  const orNull = (seat: Seat | null) => (seat === null ? null : who(seat))
  switch (event.type) {
    case 'first_player_rolled':
    case 'dice_rolled':
      return say[event.type](who(event.seat), event.dice)
    case 'first_player_tied':
      return say.first_player_tied(event.seats.map(who))
    case 'turn_started':
      return say.turn_started(who(event.seat), event.number)
    case 'resources_produced':
      return (
        [
          ...event.gains.map(gain => say.received(who(gain.seat), gain.cards)),
          ...event.shortages.map(one =>
            say.shortage(one.resource, one.supply, orNull(one.receiver))
          ),
        ].join(' ') || say.nothing_produced
      )
    case 'starting_resources':
    case 'cards_discarded':
    case 'year_of_plenty_taken':
      return say[event.type](who(event.seat), event.cards)
    case 'robber_moved': {
      const hex = game.board.hexes[event.hex]
      const place =
        hex.type === 'land'
          ? { terrain: hex.terrain, disc: hex.number }
          : { terrain: 'desert' as const, disc: null }
      return say.robber_moved(who(event.seat), place)
    }
    case 'theft_empty':
    case 'theft_hidden':
      return say[event.type](who(event.thief), who(event.victim))
    case 'theft_seen':
      return say.theft_seen(who(event.thief), who(event.victim), event.resource)
    case 'road_built':
      return say.road_built[event.source](who(event.seat))
    case 'settlement_built':
      return say.settlement_built[event.source](who(event.seat))
    case 'development_bought_seen':
    case 'development_played':
      return event.type === 'development_played'
        ? say.development_played(who(event.seat), event.card)
        : say.development_bought_seen(who(event.seat), event.card)
    case 'monopoly_taken':
      return say.monopoly_taken(
        who(event.seat),
        event.resource,
        event.losses.map(({ seat, count }) => ({ who: who(seat), count }))
      )
    case 'supply_traded':
      return say.supply_traded(who(event.seat), event.give, event.rate, event.get, event.count)
    case 'offer_made':
    case 'proposal_made':
      return say[event.type](who(event.seat), event.give, event.get)
    case 'trade_completed':
      return say.trade_completed(who(event.seat), who(event.partner), event.give, event.get)
    case 'award_changed':
      return say.award_changed(event.award, orNull(event.previous), orNull(event.holder))
    case 'game_finished': {
      const points = event.results.find(({ seat }) => seat === event.winner)!.points
      return say.game_finished(who(event.winner), points)
    }
    case 'expansion':
      return play!.screen.sentence(event, who, game)
    default:
      return say[event.type](who(event.seat))
  }
}

/** The player that a line of the log is about, if it is one. */
function actorOf(event: GameEvent, play: ExpansionPlay | null): Seat | null {
  switch (event.type) {
    case 'first_player_tied':
      return null
    case 'resources_produced':
      return event.gains.length === 1 ? event.gains[0].seat : null
    case 'theft_empty':
    case 'theft_hidden':
    case 'theft_seen':
      return event.thief
    case 'award_changed':
      return event.holder
    case 'game_finished':
      return event.winner
    case 'expansion':
      return play!.screen.actorOf(event)
    default:
      return event.seat
  }
}

/** What the bar at the top may say. */
function prompts(view: SeatView, names: string[], play: ExpansionPlay | null): string[] {
  const { seat, own, public: game } = view
  const { mine, theirs } = t.status.turn
  const { phase, must_act } = game
  const isMine = must_act.includes(seat)
  const waiting = must_act.map(one => names[one])
  const either = (yes: string, no: string) => [isMine ? yes : no]
  switch (phase.type) {
    case 'first_player':
      return either(mine.first_player, theirs.first_player(waiting))
    case 'setup_settlement':
      return either(
        mine.setup_settlement(phase.round),
        theirs.setup_settlement(names[phase.active], phase.round)
      )
    case 'setup_road':
      return either(mine.setup_road, theirs.setup_road(names[phase.active]))
    case 'finished':
      return [phase.winner === seat ? mine.finished : theirs.finished(names[phase.winner])]
  }
  const active = names[phase.turn.active]
  switch (phase.type) {
    case 'roll': {
      const { knight, road_building, year_of_plenty, monopoly } = own.development
      const canPlay =
        !phase.turn.development_played && knight + road_building + year_of_plenty + monopoly > 0
      return either(canPlay ? mine.rollOrPlay : mine.roll, theirs.roll(active))
    }
    case 'discard': {
      const count = phase.owed.find(owed => owed.seat === seat)?.count ?? 0
      return either(mine.discard(count), theirs.discard(waiting))
    }
    case 'expansion': {
      const { own: yes, other } = play!.screen.prompt(view, names)
      return isMine || other ? either(yes, other) : []
    }
    case 'move_robber':
      return either(mine.move_robber, theirs.move_robber(active))
    case 'steal':
      return either(mine.steal(phase.targets.map(one => names[one])), theirs.steal(active))
    case 'road_building':
      return either(mine.road_building[phase.remaining], theirs.road_building(active))
    case 'main': {
      // The second part of a turn of five or six belongs to the partner (R-BIG-8, O-BIG-1).
      if (game.players.length > 4 && phase.turn.number % 2 === 0)
        return either(mine.partner, theirs.partner(active))
      const { offer, proposals } = phase.trade
      const hasAnswered =
        proposals.some(one => one.seat === seat) ||
        (offer?.type === 'offer' && offer.answers.some(one => one.seat === seat))
      if (isMine || !offer || hasAnswered) return either(mine.main, theirs.main(active))
      const canPay = covers(own.resources, offer.get)
      const hasCards = game.players[seat].resource_cards > 0
      if (offer.type === 'offer') return [canPay ? theirs.offer(active) : theirs.main(active)]
      return [hasCards ? theirs.request(active) : theirs.main(active)]
    }
  }
}

function diceOf({ seat, public: game }: SeatView, play: ExpansionPlay | null): string {
  const { phase } = game
  const { parts } = t.design
  const own =
    phase.type === 'first_player'
      ? phase.round.find(one => one.seat === seat)?.dice
      : 'dice' in phase
        ? phase.dice
        : phase.type === 'expansion'
          ? play!.screen.dice(game)
          : 'resume' in phase && phase.resume.type === 'main'
            ? phase.resume.dice
            : null
  return own ? parts.dice(...own) : parts.diceWaiting
}

/** Everything in which this page differs from its player's view. */
export async function compareScreen(
  page: Page,
  { now: view, log, players }: Watcher,
  names: string[],
  isFlat: boolean,
  play: ExpansionPlay | null
): Promise<string[]> {
  const screen = await readPage(page, play?.screen.marks?.names ?? [])
  const { seat: me, own, public: game } = view
  const rivals = game.players.length - 1
  const faults: string[] = []
  const same = (what: string, seen: unknown, right: unknown) => {
    const [a, b] = [JSON.stringify(seen), JSON.stringify(right)]
    if (a !== b) faults.push(`${what}: the screen has ${a}, the view ${b}`)
  }
  const has = (what: string, text: string, part: string) => {
    if (!text.includes(part)) faults.push(`${what}: "${part}" is not in "${text}"`)
  }

  const pieces = [
    ...game.roads.flatMap((seat, edge) => {
      if (seat === null) return []
      const own = play?.screen.picture(game, 'edge', edge)
      return [`edge-${edge} ${own ?? `pieces/road-${game.players[seat].colour}`}`]
    }),
    ...game.buildings.flatMap((one, corner) => {
      if (!one) return []
      const own = play?.screen.picture(game, 'corner', corner)
      return [`corner-${corner} ${own ?? `pieces/${one.piece}-${game.players[one.seat].colour}`}`]
    }),
  ].sort()
  // The name of what lies on an edge ends with its direction, which is a matter of drawing.
  const seen = screen.pieces.map(one => one.replace(/-(v|up|down)$/, '')).sort()
  if (isFlat)
    same(
      'board, missing',
      pieces.filter(one => !seen.includes(one)),
      []
    )
  if (isFlat)
    same(
      'board, too many',
      seen.filter(one => !pieces.includes(one)),
      []
    )
  if (isFlat) same('board, robber', screen.robber, game.robber)
  const { hex: hexName, description } = t.board
  const rows = rowsOf(game).map((row, index) => {
    const texts = row.map(({ hex }) => {
      const content = game.board.hexes[hex]
      const name =
        content.type === 'land' ? hexName(content.terrain, content.number) : hexName('desert')
      return hex === game.robber ? description.blocked(name) : name
    })
    return description.row(index + 1, texts)
  })
  same('board, in words', screen.rows, rows)
  // The words are the same on the 3D table, which has no pictures of pieces to read.
  const { length: count } = game.players
  const buildings = game.buildings.filter(one => one !== null && one.seat < count)
  const roads = game.players.flatMap(({ seat, colour, route_length }) => {
    const count = game.roads.filter(owner => owner === seat).length
    return count > 0
      ? [description.roads(colour, count, route_length, game.longest_road === seat)]
      : []
  })
  same('board, buildings in words', screen.built.length - roads.length, buildings.length)
  same('board, roads in words', screen.built.slice(buildings.length), roads)

  if (play) {
    const { things, described, panel, strip } = play.screen
    if (isFlat) same('the expansion on the board', screen.things.sort(), things(game).sort())
    const { marks } = play.screen
    if (isFlat && marks) same('its marks', screen.marks.sort(), marks.of(game).sort())
    const colours = game.players.map(({ colour }) => t.status.player.colour[colour])
    same('the expansion in words', [...screen.more].sort(), described(game, colours).sort())
    if (!screen.status) faults.push('the expansion has no panel and no strip')
    else {
      const { isStrip, text } = screen.status
      const what = isStrip ? 'strip of the expansion' : 'panel of the expansion'
      for (const part of isStrip ? strip(view, names) : panel(view, names, colours))
        has(what, text, part)
    }
  }

  same(
    'hand',
    screen.hand,
    kindsOf(play?.rules)
      // A good without cards takes no place.
      .filter(one => one in own.resources)
      .map(one => ({
        said: t.hand.held(one, countOf(own.resources, one)),
        seen: `${t.game.resource[one]}${countOf(own.resources, one)}`,
      }))
  )

  const { player: say } = t.status
  const { largest_army, longest_road } = t.game.award
  const results = game.phase.type === 'finished' ? game.phase.results : null
  const shownPoints = (seat: Seat) =>
    results?.find(one => one.seat === seat)?.points ?? game.players[seat].public_points
  const plate = (what: string, seat: Seat, text: string, isSmall: boolean) => {
    const player = game.players[seat]
    const open = shownPoints(seat)
    const hidden = seat === me ? own.points - open : 0
    has(what, text, names[seat])
    const points = `${say.points(open)}${hidden ? ` ${say.hiddenPoints(hidden)}` : ''}.`
    has(what, text, `${open}${hidden ? `+${hidden}` : ''}${points}`)
    const isArmy = game.largest_army === seat
    const isRoute = game.longest_road === seat
    const stat = (value: number, label: string, award?: string | false) =>
      has(what, text, `${value}${label}.${award ? ` ${award}.` : ''}`)
    stat(player.resource_cards, say.handCards(player.resource_cards))
    stat(player.development_cards, say.development(player.development_cards))
    stat(player.played.knight, say.knights(player.played.knight), isArmy && largest_army)
    // A small plate leaves the route out when it needs the room for the other award.
    if (!isSmall || isRoute || !isArmy)
      stat(player.route_length, say.routeLength(player.route_length), isRoute && longest_road)
    if (play) {
      const facts = play.screen.facts(game, seat)
      for (const { value, label, award } of facts) stat(value, label, award)
    }
    if (!isArmy && text.includes(largest_army)) faults.push(`${what}: has "${largest_army}"`)
    if (!isRoute && text.includes(longest_road)) faults.push(`${what}: has "${longest_road}"`)
  }
  const isWide = !screen.plates.some(({ isTag }) => isTag) && screen.plates.length > rivals
  same(
    'seats at the table',
    screen.plates.flatMap(({ seat, isTag }) => (isTag ? [] : [seat])).sort(),
    game.players.map(({ seat }) => seat).filter(seat => isWide || seat !== me)
  )
  for (const { seat, isTag, text } of screen.plates) {
    if (!isTag) plate(`plate of ${names[seat]}`, seat, text, !isWide)
    else {
      const total = results ? shownPoints(seat) : own.points
      same('my own points', text, `${total}${t.game.screen.points(total)}`)
    }
  }
  for (const { seat, text } of screen.details) plate(`details of ${names[seat]}`, seat, text, false)

  const mine = players.find(({ seat }) => seat === me)
  const isBot = mine?.type === 'person' && mine.control.type === 'bot'
  const allowed = isBot && !results ? [t.status.turn.botPlaysForYou] : prompts(view, names, play)
  if (allowed.length > 0 && !allowed.includes(screen.prompt))
    same('what to do now', screen.prompt, allowed[0])
  for (const dice of screen.dice) same('dice', dice, diceOf(view, play))
  const { byTimer, byBot } = t.status.log
  const lines = log.flatMap(({ origin, events }) =>
    events.map((event, index) => {
      const text = sentence(event, names, me, game, play)
      // The line of a new turn is about the next player, not about who ended the last one.
      if (origin === 'player' || event.type === 'turn_started') return { text, note: text }
      const actor = players.find(({ seat }) => seat === actorOf(event, play))
      const note = origin === 'timer' ? byTimer : actor?.type === 'person' ? byBot : null
      return {
        text: index === 0 && note ? `${text} (${note})` : text,
        note: note ? `${text} (${note})` : text,
      }
    })
  )
  if (screen.last)
    same('the scroll of the log', screen.last, lines.at(-1)?.note ?? t.status.log.empty)
  if (screen.log) {
    same('log, lines', screen.logLength, lines.length)
    const right = lines.slice(-LAST_LINES).map(({ text }) => text)
    const wrong = screen.log.findIndex((line, index) => line !== right[index])
    if (wrong >= 0) same(`log, line ${wrong}`, screen.log[wrong], right[wrong])
  }
  for (const error of screen.errors) faults.push(`an error on the screen: ${error}`)
  if (screen.isTooWide) faults.push('the page is wider than the screen')
  return faults
}
