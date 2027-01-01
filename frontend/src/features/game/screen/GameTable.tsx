import { Suspense, useEffect, useMemo, useRef, useState } from 'react'
import { Link } from '@tanstack/react-router'
import { CircleQuestionMarkIcon, ScrollTextIcon } from 'lucide-react'
import { PaintedIcon } from '@/components/PaintedPicture'
import { Button, buttonVariants } from '@/components/ui/button'
import { Sheet, SheetContent } from '@/components/ui/sheet'
import { Tabs } from '@/components/ui/tabs'
import type { Insets } from '@/features/board/camera'
import { GameBoard } from '@/features/board3d/GameBoard'
import { useIsLargeText } from '@/hooks/useSize'
import { GameNewsButton, GameNewsList, WaitingMark } from '@/features/friends/GameNews'
import { useWaitingCount } from '@/hooks/useFriends'
import type { Expansion, ExpansionType, OwnPanel } from '@/features/expansions/parts'
import { deckOf, hasBaseExtras, partsOf } from '@/features/expansions/registry'
import { expansionPiece } from '@/features/board/aim'
import { t } from '@/i18n/es'
import type { Move } from '@/lib/engine/contract'
import type { LegalLookup } from '@/lib/engine/legal-lookup'
import { useLegalMoves } from '@/lib/engine/useLegalMoves'
import { useRecentReactions, type LiveGame } from '@/lib/socket/hooks'
import type { Game } from '@/lib/socket/machine'
import type { GamePlayer } from '@/lib/socket/messages'
import { holdReload } from '@/lib/reload'
import { cn } from '@/lib/utils'
import { ChatButton } from '../chat/ChatButton'
import { ChatPanel } from '../chat/ChatPanel'
import { useGameChat } from '../chat/useGameChat'
import { BuyPanel } from '../hand/BuyPanel'
import { kindsOf } from '../hand/kinds'
import { DevelopmentCards } from '../hand/DevelopmentCards'
import { buyOptions, type PlacedItem } from '../hand/hand-state'
import { GameMotion, useStage } from '../motion/GameMotion'
import { useTold } from '../motion/useTold'
import { targetOf } from '../placing/pieces'
import { PlacingBar } from '../placing/PlacingBar'
import { usePlacing } from '../placing/usePlacing'
import { SupplyPanel } from '../hand/SupplyPanel'
import { StealButtons } from '../robber/StealButtons'
import { useRobberStrip } from '../robber/useRobberStrip'
import { createDrafts, DraftsContext } from '../drafts'
import { News, NewsLine } from '../news'
import { EventLog, noteOf } from '../status/EventLog'
import { eventSentence } from '../status/event-sentence'
import { seatNames } from '../status/names'
import { PlayerList } from '../status/PlayerList'
import { SoundButton } from '../sound/SoundButton'
import { TableSounds } from '../sound/TableSounds'
import { ReactionBubble, ReactionPicker } from '../status/Reactions'
import { MainAction, mainMove, TurnBar } from '../status/TurnBar'
import { useOwnNews } from '../status/useOwnNews'
import { AnswerButtons } from '../trade/AnswerButtons'
import { hasOpenTrades, OpenTrades } from '../trade/OpenTrades'
import { isAsked, useTradeStrip } from '../trade/useTradeStrip'
import { ActionBar } from './ActionBar'
import { ExitButton, LeaveButton, LeaveQuestion } from './ExitButton'
import { canRematch, GameOver, PlayAgain } from './GameOver'
import type { GameActions } from './GameScreen'
import { Notes } from './Notes'
import { SpectatorNote } from './SpectatorNote'
import { BankTray } from '../table3d/BankTray'
import { CostBoard } from '../table3d/CostBoard'
import { HandFan } from '../table3d/HandFan'
import { LogScroll } from '../table3d/LogScroll'
import { LooseDice } from '../table3d/LooseDice'
import { Places } from '../table3d/Places'
import { TableLayout } from '../table3d/TableLayout'
import { useHasRoom } from '../table3d/useCovered'
import { useFirstLook } from '../table3d/useFirstLook'
import { diceOf, movesOf, movesWithoutRules, type Play } from './table'
import { askedTask, taskTitle, type TaskName } from './tasks'
import { TaskPanel } from './TaskPanel'
import { useGameLayout, useIsLow, type GameLayout } from './useLayout'

const NO_PARTS: Partial<Expansion<ExpansionType>> = {}

/** So long after the costs opened by themselves a press on their button does not close them. */
const COSTS_ALONE_MS = 1500
/** Between the lowest harbour and the bar that asks about a place, in px. */
const BAR_AIR = 8

const text = t.game.screen

/** A trade or a discard leaves the island in view: above it, or at its left on a low window. */
const TASK_SHEET: Record<GameLayout, string> = {
  column:
    'max-h-[62dvh] md:top-auto md:mb-0 md:max-w-xl md:rounded-b-none md:data-[state=open]:animate-sheet-in md:data-[state=closed]:animate-sheet-out',
  side: 'max-h-dvh md:mr-0 md:ml-auto md:h-dvh md:w-[min(34rem,64vw)] md:max-w-none md:rounded-none',
  wide: '',
}

/**
 * Trades say their terms and pieces say their place, so the server refuses one that came late
 * (O-TRADE-2, O-TRADE-5, O-MOVE-1). They need not wait for the engine after each answer of somebody
 * else, which would swallow the tap.
 */
const hasOwnTerms = (move: Move) =>
  move.type === 'offer_trade' ||
  move.type === 'propose_trade' ||
  move.type === 'accept_trade' ||
  move.type === 'decline_trade' ||
  move.type === 'confirm_trade' ||
  (move.type === 'expansion' && !!partsOf(move.move).hasOwnTerms?.(move.move)) ||
  targetOf(move) !== null

type OpenSheet = 'build' | 'cards' | 'talk' | 'guide' | null

/** A lesson on the real screen (features/tutorial). A real game has none. */
export interface TableGuide {
  /** Changes with each step. Whatever was open then closes. */
  moment: string
  /** In the place of the way out and the turn bar. */
  bar: React.ReactNode
  /** What to do now, for the sheets that cover the bar. */
  task: string
  /** Takes away what this step does not offer. The same function while the step lasts. */
  limit: (legal: LegalLookup) => LegalLookup | null
  /** In the place of the results. */
  results: (open: boolean, onOpenChange: (open: boolean) => void) => React.ReactNode
}

/** The table with a game on it, in one of the layouts of useLayout.ts. */
export function Table({
  live,
  game: newest,
  actions,
  guide,
  corner,
  withChat = false,
}: {
  live: LiveGame
  game: Game
  actions: GameActions
  guide?: TableGuide
  corner?: React.ReactNode
  withChat?: boolean
}) {
  const { connection, following, pending } = live
  const { stage, setBoard, isCelebrating, isThrowing } = useStage()
  const game = useTold(newest, isThrowing)
  const { view, players, outcome } = game
  const { phase } = view.public
  const opensBefore = useFirstLook(newest)
  const layout = useGameLayout()
  const isWide = layout === 'wide'
  const isSide = layout === 'side'
  const isColumn = layout === 'column'
  const engine = useLegalMoves(view)
  const reactions = useRecentReactions(live.reactions)

  const names = seatNames(players, view.public.players)
  const seated = view.type === 'seat' ? view : null
  const me = seated?.seat ?? null
  const control = players.find(({ seat }) => seat === me)
  const isBot = control?.type === 'person' && control.control.type === 'bot'
  const stopped = outcome?.ending === 'stopped'
  const isOver = stopped || phase.type === 'finished'
  const isOnline = connection === 'online'
  const hasRules = engine.status !== 'failed'
  const waiting = useWaitingCount()
  // Only who plays is kept from entering another room.
  const isPlaying = seated !== null && !isOver && following.status !== 'left'

  // Keep the last answer until the next one is here: null would close an open card.
  const found = isOver || isBot ? null : (engine.legal ?? engine.previous)
  const limit = guide?.limit
  const legal = useMemo(() => (found && limit ? limit(found) : found), [found, limit])
  const deliver = (move: Move) => {
    if (isOnline) actions.sendMove(move)
  }
  const play: Play | null = seated && {
    view: seated,
    legal,
    moves:
      isOver || isBot ? null : legal ? movesOf(legal) : hasRules ? null : movesWithoutRules(seated),
    busy: pending !== null || !isOnline || isThrowing,
    send: move => {
      // A lesson has its own judge in this page, which is never behind.
      if (engine.legal || !hasRules || guide || hasOwnTerms(move)) deliver(move)
    },
    names,
  }

  // Large text makes the bar too big to lie over the board: it takes the place of the actions.
  const isLargeText = useIsLargeText()
  const hasRoom = useHasRoom() && !isLargeText
  // Beside the board the bar has the place of the actions too: they wait, and the island keeps its room.
  const isBarBelow = isLargeText || isSide
  // What goes on a place has its own terms, also for an expansion: see `hasOwnTerms`.
  const placing = usePlacing(
    play && { ...play, send: deliver },
    pending?.message.move ?? null,
    isBarBelow
  )
  const place = (item: PlacedItem) => {
    placing.start(item)
    setSheet(null)
    setOwnPanel(null)
  }
  const [sheet, setSheet] = useState<OpenSheet>(null)
  const closeSheet = () => setSheet(null)
  /** The name of the panel of the expansion that is open. */
  const [ownPanel, setOwnPanel] = useState<string | null>(null)
  const [isLeaving, setIsLeaving] = useState(false)
  const canLeave = me !== null && !isOver && !guide && following.status !== 'left'

  // What the rules ask for, and the results, open by themselves. The player may close them to look
  // at the board; that holds for this one only.
  const [closedAt, setClosedAt] = useState('')
  const moment = phase.type === 'expansion' ? `${phase.phase.phase.type}` : phase.type
  const momentKey = `${moment} ${'turn' in phase ? phase.turn.number : 0} ${outcome?.ending ?? ''}`
  const isOpenNow = closedAt !== momentKey
  const setOpenNow = (open: boolean) => setClosedAt(open ? '' : momentKey)

  const [trading, setTrading] = useState<'open' | 'new' | null>(null)
  const [guided, setGuided] = useState(guide?.moment)
  if (guide && guided !== guide.moment) {
    setGuided(guide.moment)
    setSheet(null)
    setTrading(null)
  }
  // The results come by themselves, and behind them is the board: not the shop where the last card
  // was bought, nor what somebody else was looking at.
  const [wasOver, setWasOver] = useState(isOver)
  if (isOver !== wasOver) {
    setWasOver(isOver)
    setSheet(null)
    setTrading(null)
    setOwnPanel(null)
  }
  // What was bought in the shop may ask for a place at once, and the board is behind that sheet.
  const [wasPlacing, setWasPlacing] = useState(false)
  if ((placing.piece !== null) !== wasPlacing) {
    setWasPlacing(!wasPlacing)
    if (!wasPlacing && sheet === 'build') setSheet(null)
  }
  const isTrading = trading === 'new' || (trading === 'open' && hasOpenTrades(view))
  const isMaking = trading === 'new'
  const asked = play && askedTask(play)
  const task: TaskName | null =
    asked ?? (isTrading && phase.type === 'main' && play ? 'trade' : null)
  const doneTask = () => (asked ? setOpenNow(false) : setTrading(isWide ? 'open' : null))
  const taskKey = `${momentKey} ${trading}`
  // What is chosen in it stays when the window gets another layout.
  const [drafts] = useState(createDrafts)
  const hasTask = task !== null
  useEffect(() => {
    if (!hasTask) drafts.clear()
  }, [hasTask, drafts])
  const taskPanel = task && play && (
    <DraftsContext value={drafts.of(taskKey)}>
      <TaskPanel
        key={taskKey}
        task={task}
        play={play}
        onDone={doneTask}
        onNew={() => setTrading('new')}
        start={trading ?? undefined}
      />
    </DraftsContext>
  )

  // A piece on the board or cards in a panel that are not confirmed yet are lost with the page.
  const isChoosing = placing.selection !== null || placing.pending !== null || task !== null
  useEffect(() => (isChoosing ? holdReload(() => true) : undefined), [isChoosing])

  const clocks = { clocks: game.clocks, arrivedAt: game.arrivedAt }
  const motion = <GameMotion stage={stage} view={view.public} me={me} names={names} />
  const quiet = isBot || isOver || following.status === 'left'
  const sound = (
    <TableSounds {...{ stage, game, me }} isWaiting={quiet} reactions={live.reactions} />
  )

  // One line that never covers the board: over the hand, or in the top bar of a wide screen.
  // It says nothing aloud, because aloud/Announcer says everything. A lesson has no Announcer.
  const spoken = guide && 'status'
  const table = {
    view,
    names,
    legal: play?.legal ?? null,
    busy: play?.busy ?? true,
    log: game.log,
    onMove: (move: Move) => play?.send(move),
  }
  const robberStrip = useRobberStrip({
    ...table,
    players,
    aimed: placing.selection?.as === 'robber' ? placing.selection.id : null,
  })
  const tradeStrip = useTradeStrip({ ...table, onSee: () => setTrading('open') })
  const ownNews = useOwnNews({ log: game.log, names, me, view: view.public })
  const isRobbing =
    phase.type === 'discard' || phase.type === 'move_robber' || phase.type === 'steal'
  const strip =
    isOver || isBot
      ? null
      : isRobbing
        ? robberStrip
        : (tradeStrip ?? (ownNews && <OwnNews text={ownNews} />) ?? robberStrip)
  // A sheet or a dialog covers that line, and the note over the board.
  const news =
    connection === 'reconnecting' || connection === 'restarting'
      ? t.connection.note[connection]
      : ownNews
  // Whom the robber hits stands in the PlacingBar, beside the question whether to move it there.
  const victims =
    placing.selection?.as === 'robber' && robberStrip
      ? () => (
          <div
            className={cn(
              'flex min-w-0 flex-1 items-center gap-2',
              isBarBelow && 'basis-full flex-wrap gap-y-1 [&>ul]:basis-full [&>ul]:flex-wrap'
            )}
          >
            {robberStrip}
          </div>
        )
      : undefined
  // PlacingBar has the actions while a piece goes on the board, and the others wait.
  const isPlacing = placing.piece !== null
  // Then the page scrolls, and the places may be out of view or under the bar.
  const boardBox = useRef<HTMLDivElement>(null)
  // On a phone the bar stands higher than the hand, and with 5 or 6 players the island reaches down to it.
  const isBarOver = isColumn && isPlacing && !isBarBelow
  const roomFor = (insets: Insets): Insets => {
    // The hand goes down while a piece is placed, and a low window needs its room.
    if (isSide && isPlacing && !isLargeText) return { ...insets, bottom: 8 }
    if (!isBarOver) return insets
    return { ...insets, bottom: Math.max(insets.bottom ?? 0, placing.barReach + BAR_AIR) }
  }
  const barHeight = isPlacing && isLargeText ? placing.barHeight : 0
  useEffect(() => {
    const box = boardBox.current
    const page = box?.parentElement
    if (!page || !barHeight) return
    // A phase with other buttons has them in the same place, under the question. They come and go.
    const bar = page.querySelector<HTMLElement>('[data-bar]')
    const reveal = () => {
      // Under the board the bar stays at the bottom of the window, over what scrolls: the board ends
      // where it begins, as useCovered expects. `scrollIntoView` does not know about the bar.
      if (isColumn) {
        const covered = bar?.offsetHeight ?? barHeight
        page.scrollTop = box.offsetTop + box.offsetHeight + covered - page.clientHeight
      } else box.scrollIntoView({ block: 'nearest' })
    }
    reveal()
    if (!bar) return
    const observer = new ResizeObserver(reveal)
    observer.observe(bar)
    return () => observer.disconnect()
  }, [barHeight, isColumn])

  const allPlayers = (
    <PlayerList
      {...{ view, players, names, clocks, reactions, stopped }}
      // The rivals of the lesson are nobody.
      gameId={guide ? undefined : game.game_id}
    />
  )
  const log = (
    <EventLog moves={game.log} view={view.public} names={names} me={me} players={players} />
  )
  const reactionPicker = me !== null && !isOver && isOnline && !guide && (
    <ReactionPicker onReact={actions.react} />
  )
  const canTalk = withChat && me !== null && following.status !== 'left'
  const self = game.players.find(({ seat }) => seat === me)
  const myId = self?.type === 'person' ? self.player.user_id : ''
  const chat = useGameChat(canTalk ? game.game_id : null, myId)
  const [chatPlace, setChatPlace] = useState<HTMLElement | null>(null)
  const supply = (
    <SupplyPanel
      supply={view.public.supply}
      deckCards={deckOf(view.public)}
      kinds={kindsOf(view.public)}
    />
  )

  const leaveButton = canLeave && !game.ranked && (
    <LeaveButton onLeave={() => setIsLeaving(true)} className="shrink-0" />
  )
  // Last in <News> in every layout, so that it stays open when the window gets another one.
  const leaveQuestion = (
    <LeaveQuestion
      gameId={game.game_id}
      ranked={game.ranked}
      people={players.flatMap(player =>
        player.type === 'person' && player.player.user_id && player.seat !== me
          ? { id: player.player.user_id, name: player.player.display_name }
          : []
      )}
      alone={!players.some(player => player.seat !== me && playsOn(player))}
      open={isLeaving && canLeave}
      onOpenChange={setIsLeaving}
    />
  )

  const newsLine = <NewsLine className="px-4 pb-2 sm:px-6" />

  // On a wide table the costs lie open while something can be bought, and when the player asks.
  // Closing or opening them by hand holds for this turn.
  const [costs, setCosts] = useState<{ at: string; open: boolean } | null>(null)
  const canBuy =
    phase.type === 'main' &&
    !!play?.moves &&
    buyOptions(play.view, play.moves).some(({ possible }) => possible)
  const showsCosts =
    isWide && !isPlacing && !isOver && (costs?.at === momentKey ? costs.open : canBuy)
  // After a roll they may open just before the player presses the button for them, and after a piece
  // is placed they come back. That press asks for what is there now, and does not close it. The first
  // half second the bar takes no press at all.
  const costsSince = useRef(0)
  const placedAt = useRef(0)
  useEffect(() => {
    if (showsCosts) costsSince.current = performance.now()
  }, [showsCosts])
  useEffect(() => {
    if (!isPlacing) placedAt.current = performance.now()
  }, [isPlacing])
  const justOpenedAlone = () => {
    const since = costs?.at === momentKey ? placedAt.current : costsSince.current
    return performance.now() - since < COSTS_ALONE_MS
  }
  const openCosts = () => {
    setTrading(null)
    setOwnPanel(null)
    setCosts({ at: momentKey, open: true })
  }

  // The hand has the bar for placing a piece over it, so that nothing covers the island.
  const turnBar = (
    <TurnBar
      view={view.public}
      {...{ names, me, players, clocks, stopped }}
      legal={play?.moves ?? null}
      busy={play?.busy}
      onMove={actions.sendMove}
      onResume={actions.resumePlay}
      hideAction
      compact={!isWide}
      className={cn(
        'min-w-0 flex-1 gap-x-2! gap-y-1!',
        // On a phone the clock stands beside the words, with the chat and the table at their right.
        isColumn ? '[&>div:first-child]:min-w-28' : '[&>div:first-child]:min-w-32',
        // On a phone every line counts: the number of the turn is in the log.
        isColumn &&
          '@max-[30rem]:min-h-11 @max-[30rem]:[&>div:first-child>p]:text-base @max-[30rem]:[&>div:first-child>p]:leading-tight @max-[30rem]:[&>div:first-child>p+p]:hidden',
        isSide &&
          '[&>div:first-child>p]:text-base [&>div:first-child>p]:leading-tight [&>div:first-child>p+p]:hidden',
        // The bar under it asks for the same, and a low window has no room for both.
        isSide && isPlacing && '[&>div:first-child]:sr-only'
      )}
    />
  )
  const lastMove = game.log.at(-1)
  const lastEvent = lastMove?.events.at(-1)
  const lastNote = lastMove && lastEvent && noteOf(lastMove.origin, lastEvent, players)
  const sentence = { names, me, board: view.public.board, view: view.public }
  const { expansion } = view.public
  const parts = expansion && partsOf(expansion)
  const { Status, Guide, MainButtons, Shop, panels = [] } = parts ?? NO_PARTS
  // A piece on its way to the board, or what the rules ask for, comes first on a wide table.
  const own = panels.find(({ name }) => name === ownPanel && !(isWide && (isPlacing || asked)))
  const togglePanel = (name: string) => {
    if (own?.name === name) return setOwnPanel(null)
    setTrading(null)
    setOwnPanel(name)
  }
  const contentOf = ({ Panel }: OwnPanel) => (
    <Panel
      view={view.public}
      names={names}
      play={isOver ? null : play}
      onPlace={piece => place(expansionPiece(piece))}
    />
  )
  const signs = panels.flatMap(({ name, title, Sign }) =>
    Sign
      ? {
          name,
          title,
          isOpen: own?.name === name,
          onOpen: () => togglePanel(name),
          content: (isBrief: boolean) => (
            <Sign view={view.public} play={isOver ? null : play} brief={isBrief} />
          ),
        }
      : []
  )
  // What a phase of the expansion asks for near the thumb, if no panel asks for it.
  const PhaseButtons =
    phase.type === 'expansion' &&
    me !== null &&
    view.public.must_act.includes(me) &&
    !asked &&
    (partsOf(phase.phase).hasButtons?.(phase.phase) ?? true)
      ? partsOf(phase.phase).Buttons
      : undefined

  const hasMainButtons =
    !!MainButtons && phase.type === 'main' && phase.turn.active === me && !isPlacing
  // Its buttons come and go with its moves, so the bar has to hear of them: see ActionBar.
  const extraMoves = hasMainButtons
    ? [...new Set(play?.legal?.expansion.map(({ move }) => move.move.type))].join()
    : ''
  const shop = Shop && play && <Shop play={play} />

  // Until the rules are here the button of the turn has its place already, and waits: when it came
  // later it moved the others from under the finger.
  const mainMoves =
    play && (play.moves ?? (isOver || isBot || guide ? null : movesWithoutRules(play.view)))

  /** The buttons near the thumb, with a name for each set of them: see ActionBar. */
  const { shows, buttons } = ((): { shows: string; buttons: React.ReactNode } => {
    if (isOver) {
      return {
        shows: canRematch(game) ? 'results-rematch' : 'results',
        buttons: (
          <>
            <Button
              variant={canRematch(game) ? 'secondary' : 'default'}
              className={mainClass}
              onClick={() => setOpenNow(true)}
            >
              {text.over.results}
            </Button>
            {canRematch(game) && <PlayAgain game={game} className={mainClass} />}
          </>
        ),
      }
    }
    if (!play) {
      return {
        shows: 'spectator',
        buttons: <SpectatorNote delayMs={game.delay_ms} />,
      }
    }
    if (following.status === 'left') {
      return {
        shows: 'left',
        buttons: (
          <Link to="/home" className={buttonVariants({ className: mainClass })}>
            {t.errors.notFound.backHome}
          </Link>
        ),
      }
    }
    if (phase.type === 'steal' && play.legal?.victims.size) {
      return {
        shows: `steal ${[...play.legal.victims.keys()].join()}`,
        buttons: <StealButtons {...table} view={play.view} legal={play.legal} />,
      }
    }
    if (phase.type === 'expansion' && PhaseButtons) {
      return {
        // Its buttons follow its moves, and one that comes or goes moves the others.
        shows: `expansion ${phase.phase.phase.type} ${JSON.stringify(play.legal?.expansion)}`,
        buttons: <PhaseButtons play={play} className={actionClass} />,
      }
    }
    if (play.legal && !isTrading && isAsked(view)) {
      return {
        shows: `answer ${phase.type === 'main' && phase.trade.offer?.type}`,
        buttons: (
          <AnswerButtons
            {...table}
            view={play.view}
            legal={play.legal}
            onOther={() => setTrading('new')}
            large
          />
        ),
      }
    }
    const main =
      asked && !isWide
        ? {
            shows: asked,
            buttons: (
              <Button className={mainClass} disabled={play.busy} onClick={() => setOpenNow(true)}>
                {asked === 'discard' ? text.actions.discard : taskTitle(asked, play.view)}
              </Button>
            ),
          }
        : isPlacing && phase.type === 'main'
          ? {
              shows: 'placing',
              buttons: (
                <Button className={mainClass} disabled>
                  {t.status.turn.end}
                </Button>
              ),
            }
          : {
              shows: mainMove(mainMoves)?.type ?? 'none',
              buttons: (
                <MainAction
                  legal={mainMoves}
                  busy={play.busy || !play.moves}
                  onMove={play.send}
                  className={mainClass}
                />
              ),
            }
    return {
      shows: `${layout} ${main.shows} ${phase.type === 'main'} ${isPlacing} ${extraMoves}`,
      buttons: (
        <>
          <Button
            variant="secondary"
            data-steady
            className={actionClass}
            aria-pressed={isWide ? showsCosts && !task && !own : undefined}
            disabled={isPlacing || (isWide && !!asked)}
            onClick={() => {
              if (!isWide) setSheet('build')
              else if (showsCosts && !task && !own && !justOpenedAlone())
                setCosts({ at: momentKey, open: false })
              else openCosts()
            }}
          >
            <PaintedIcon name="build" className={paintedClass} />
            {text.actions.build}
          </Button>
          {panels.map(
            ({ name, button }) =>
              button && (
                <Button
                  key={name}
                  variant="secondary"
                  data-steady
                  className={actionClass}
                  aria-pressed={isWide ? own?.name === name && !task : undefined}
                  disabled={isPlacing || (isWide && !!asked)}
                  onClick={() => togglePanel(name)}
                >
                  <button.icon className={paintedClass} />
                  {button.label}
                </Button>
              )
          )}
          <Button
            variant="secondary"
            data-steady
            className={actionClass}
            aria-pressed={isWide ? isMaking : undefined}
            disabled={phase.type !== 'main' || isPlacing}
            // From what the others propose it goes on to an offer of my own.
            onClick={() => {
              setOwnPanel(null)
              setTrading(isMaking ? null : 'new')
            }}
          >
            <PaintedIcon name="trade" className={paintedClass} />
            {text.actions.trade}
          </Button>
          {!isWide && hasBaseExtras(view.public) && (
            <Button
              variant="secondary"
              data-steady
              className={actionClass}
              disabled={isPlacing}
              onClick={() => setSheet('cards')}
            >
              <PaintedIcon name="development" className={paintedClass} />
              {text.actions.cards(view.public.players[play.view.seat].development_cards)}
            </Button>
          )}
          {hasMainButtons && (
            <MainButtons
              play={play}
              className={actionClass}
              onPlace={piece => place(expansionPiece(piece))}
            />
          )}
          {main.buttons}
        </>
      ),
    }
  })()
  const hasSheet = sheet !== null || !!own || isTrading || (!!asked && isOpenNow)
  const bar =
    seated && isPlacing && isBarBelow ? (
      <>
        <PlacingBar view={seated} placing={placing} aside={victims} below />
        {/* The rules let the player do something else than place, such as to stop here. */}
        {PhaseButtons && (
          <ActionBar shows={shows} covered={false}>
            {buttons}
          </ActionBar>
        )}
      </>
    ) : (
      <ActionBar shows={shows} covered={isOver ? isOpenNow : !isWide && hasSheet}>
        {buttons}
      </ActionBar>
    )

  const results = guide ? (
    isOver && guide.results(isOpenNow && !isCelebrating, setOpenNow)
  ) : isOver ? (
    <GameOver
      game={game}
      names={names}
      open={isOpenNow && !isCelebrating}
      onOpenChange={setOpenNow}
    />
  ) : (
    // A spectator has no place for tasks, but the terms are open to all (R-TRADE-7).
    !play && (
      <Sheet open={isTrading} onOpenChange={() => setTrading(null)}>
        <SheetContent note={newsLine} title={t.trade.title}>
          <OpenTrades {...table} onEdit={() => {}} />
        </SheetContent>
      </Sheet>
    )
  )

  const rivals = players.filter(({ seat }) => seat !== me)
  const hasGuide = !!(Guide ?? Status)
  const guideButton = (variant: 'ghost' | 'secondary') =>
    parts &&
    hasGuide && (
      <Button
        variant={variant}
        size="icon"
        aria-label={text.guide(parts.name)}
        onClick={() => setSheet('guide')}
      >
        <CircleQuestionMarkIcon aria-hidden />
      </Button>
    )
  // On a wide but low window the whole of it would show two lines and scroll.
  const isLow = useIsLow()
  const isStripped = !isWide || isLow
  const standing = {
    view: view.public,
    names,
    me,
    hand: seated?.own.resources,
    moves: game.log,
  }
  const status = Status && (
    <Suspense fallback={null}>
      <Status {...standing} brief={isStripped} />
    </Suspense>
  )
  const isSetup = 'round' in phase

  return (
    <News value={news}>
      <TableLayout
        layout={layout}
        large={isLargeText}
        rivals={guide && !isWide ? 0 : rivals.length}
        lesson={guide?.bar}
        scene={insets => (
          <>
            <GameBoard
              ref={setBoard}
              view={view}
              {...placing.board}
              // A lesson begins with its words.
              opensBefore={guide ? null : opensBefore}
              insets={roomFor(insets)}
            />
            <SoundButton />
          </>
        )}
        exit={
          <>
            <ExitButton
              exit={!canLeave ? 'free' : game.ranked ? 'leaves' : 'keeps'}
              onLeave={() => setIsLeaving(true)}
            />
            {isWide && leaveButton}
          </>
        }
        turn={turnBar}
        talk={
          !isWide && (
            <div className="flex shrink-0">
              {!status && guideButton('ghost')}
              {canTalk && <ChatButton chat={chat} variant="ghost" />}
              <Button
                variant="ghost"
                size="icon"
                aria-label={
                  waiting ? `${text.tableTalk}. ${t.friends.news.inGame(waiting)}` : text.tableTalk
                }
                onClick={() => setSheet('talk')}
              >
                <ScrollTextIcon aria-hidden />
                <WaitingMark />
              </Button>
            </div>
          )
        }
        tools={
          isWide && (
            <>
              <LogScroll
                last={
                  lastEvent
                    ? `${eventSentence(lastEvent, sentence)}${lastNote ? ` (${lastNote})` : ''}`
                    : null
                }
              >
                {log}
              </LogScroll>
              <div className="surface-table t3-solid flex gap-2 rounded-md">
                <GameNewsButton isPlaying={isPlaying} />
                {guideButton('secondary')}
                {reactionPicker}
                {canTalk && <ChatButton chat={chat} variant="secondary" />}
              </div>
            </>
          )
        }
        status={
          status &&
          parts && {
            title: parts.name,
            content: status,
            isBrief: isStripped,
            open: text.guide(parts.name),
            onOpen: () => setSheet('guide'),
            signs,
          }
        }
        places={
          <Places
            {...{ view, players, names, clocks, reactions, stopped, layout }}
            gameId={guide ? undefined : game.game_id}
            small={!isWide && !hasRoom}
            large={isLargeText}
            // A lesson needs the room for its words.
            hideRivals={!!guide && !isWide}
            hideOwn={isColumn && (!!strip || isPlacing)}
          />
        }
        free={boardBox}
        notes={
          <>
            <Notes connection={connection} failed={!hasRules} />
            {corner && <div className="t3-solid absolute bottom-2 left-2 z-hud">{corner}</div>}
          </>
        }
        placing={
          seated &&
          isWide &&
          !isLargeText && <PlacingBar view={seated} placing={placing} aside={victims} beside />
        }
        news={
          // Never twice: the PlacingBar asks for the robber or what goes in its place, and an open trade speaks for itself.
          strip &&
          !(isWide && task === 'trade') &&
          placing.piece !== 'robber' &&
          !(phase.type === 'move_robber' && placing.piece) && (
            <div
              role={spoken}
              className="surface-vellum t3-sheet t3-solid flex min-h-touch w-full max-w-xl items-center gap-2 py-1 pr-2 pl-3"
            >
              {strip}
            </div>
          )
        }
        dice={!(isColumn && isPlacing) && <LooseDice values={diceOf(newest.view)} />}
        chat={
          canTalk && chat.isOpen && <div ref={setChatPlace} className="min-h-44 shrink basis-96" />
        }
        bank={
          isWide && (
            <BankTray
              supply={view.public.supply}
              rates={me === null ? undefined : view.public.players[me].rates}
              deckCards={deckOf(view.public)}
              kinds={kindsOf(view.public)}
            />
          )
        }
        panel={
          task && taskPanel
            ? {
                name: `${task} ${trading}`,
                title: play ? taskTitle(task, play.view) : '',
                content: taskPanel,
                onClose: asked ? undefined : () => setTrading(null),
              }
            : own && isWide
              ? {
                  name: own.name,
                  title: own.title,
                  content: contentOf(own),
                  onClose: () => setOwnPanel(null),
                }
              : showsCosts && play
                ? {
                    name: costs?.open ? 'costs' : undefined,
                    title: t.hand.buy.title,
                    content: (
                      <>
                        <CostBoard
                          view={play.view}
                          legal={play.moves}
                          placing={null}
                          busy={play.busy}
                          onPlace={place}
                          onMove={play.send}
                        />
                        {shop}
                      </>
                    ),
                    onClose: () => setCosts({ at: momentKey, open: false }),
                  }
                : null
        }
        hand={
          seated && (
            <HandFan
              view={seated}
              legal={play?.moves ?? null}
              busy={play?.busy ?? true}
              layout={layout}
              withDevelopments={isWide || hasRoom}
              resting={isPlacing && !isLargeText}
              onMove={table.onMove}
              onAsk={isWide && !isOver ? openCosts : undefined}
            >
              {isColumn && !isLargeText && (
                <PlacingBar view={seated} placing={placing} aside={victims} />
              )}
            </HandFan>
          )
        }
        // The buttons come with the first turn of a lesson: its words need the room.
        bar={guide && isColumn && isSetup && !(isPlacing && isLargeText) ? null : bar}
      />

      {parts && hasGuide && (
        <Sheet open={sheet === 'guide'} onOpenChange={closeSheet}>
          <SheetContent note={newsLine} title={parts.name}>
            <div className="space-y-5">
              {Status && (
                <Suspense fallback={null}>
                  <Status {...standing} withSeats />
                </Suspense>
              )}
              {Guide && <Guide view={view.public} names={names} />}
            </div>
          </SheetContent>
        </Sheet>
      )}
      {!isWide &&
        panels.map(panel => (
          <Sheet key={panel.name} open={panel === own} onOpenChange={() => setOwnPanel(null)}>
            <SheetContent note={newsLine} title={panel.title}>
              {contentOf(panel)}
            </SheetContent>
          </Sheet>
        ))}
      <Sheet open={sheet === 'talk'} onOpenChange={closeSheet}>
        <SheetContent note={newsLine} title={text.tableTalk}>
          <GameNewsList isPlaying={isPlaying} />
          <Tabs
            label={text.tableTalk}
            items={[
              {
                value: 'log',
                label: text.log,
                content: (
                  <div className="grid gap-3">
                    <div className="h-[45dvh]">{log}</div>
                    {reactionPicker}
                  </div>
                ),
              },
              { value: 'players', label: text.players, content: allPlayers },
              { value: 'bank', label: text.bank, content: supply },
            ]}
          />
          {leaveButton && <div className="mt-3 border-t border-line pt-2">{leaveButton}</div>}
        </SheetContent>
      </Sheet>
      {play && !isWide && (
        <>
          <Sheet open={sheet === 'build'} onOpenChange={closeSheet}>
            <SheetContent note={newsLine} title={t.hand.buy.title} description={guide?.task}>
              <BuyPanel
                view={play.view}
                legal={play.moves}
                busy={play.busy}
                onPlace={place}
                onMove={play.send}
              />
              {shop}
            </SheetContent>
          </Sheet>
          <Sheet open={sheet === 'cards'} onOpenChange={closeSheet}>
            <SheetContent
              note={newsLine}
              title={t.hand.development.title}
              description={guide?.task}
            >
              <DevelopmentCards
                view={play.view}
                legal={play.moves}
                busy={play.busy}
                onMove={move => {
                  play.send(move)
                  closeSheet()
                }}
              />
            </SheetContent>
          </Sheet>
          {task && (
            <Sheet
              open={task === 'trade' || isOpenNow}
              onOpenChange={open => (open ? setOpenNow(true) : doneTask())}
            >
              <SheetContent
                note={newsLine}
                title={taskTitle(task, play.view)}
                description={guide?.task}
                className={cn(
                  TASK_SHEET[layout],
                  't3-exchange',
                  // It grows with the first card, and what is under the finger must not move.
                  isColumn && isMaking && 'max-sm:min-h-[62dvh]'
                )}
                overlayClassName="bg-transparent bg-linear-to-b from-transparent from-30% to-overlay"
              >
                {taskPanel}
              </SheetContent>
            </Sheet>
          )}
        </>
      )}
      {/* The small seats have no room for a bubble: what the others say floats here. */}
      {isColumn && !hasRoom && (
        <div className="contents">
          {rivals.map(({ seat }) => {
            const reaction = reactions[seat]
            return (
              reaction && (
                <div key={seat} className="pointer-events-none fixed inset-x-3 top-32 z-hud">
                  <ReactionBubble reaction={reaction} name={names[seat]} />
                </div>
              )
            )
          })}
        </div>
      )}
      {canTalk && (
        <ChatPanel
          {...{ chat, layout, names }}
          me={myId}
          people={game.players}
          place={chatPlace}
          gameId={game.game_id}
          players={view.public.players}
        />
      )}
      {results}
      {motion}
      {sound}
      {leaveQuestion}
    </News>
  )
}

/** On a phone the icon is over a short label, so three fit next to the main action. */
const actionClass =
  'min-h-13 min-w-0 shrink grow basis-[3.5rem] flex-col gap-0 px-0 text-xs @max-[24rem]:tracking-tighter @min-[40rem]:flex-row @min-[40rem]:gap-2 @min-[40rem]:px-4 @min-[40rem]:text-base'
/** The painted object of an action, pale while its button waits. */
const paintedClass = 'size-[26px] in-disabled:opacity-45 in-disabled:grayscale'
const mainClass = 'min-h-13 min-w-0 shrink grow-[1.35] basis-[5rem] px-2 leading-tight'

/** One line about me, in the place of the strips of trades and the robber. */
const OwnNews = ({ text }: { text: string }) => (
  <p className="line-clamp-2 min-w-0 flex-1 text-sm leading-tight font-bold">{text}</p>
)

/** A person who did not leave for good. One who is away may still come back. */
const playsOn = (player: GamePlayer) =>
  player.type === 'person' && !(player.control.type === 'bot' && player.control.reason === 'left')
