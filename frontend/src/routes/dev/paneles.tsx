import { useState } from 'react'
import { createFileRoute } from '@tanstack/react-router'
import { setTheme, useTheme } from '@/components/theme'
import { controlClass } from '@/components/ui/control'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { CardPicker } from '@/features/game/hand/CardPicker'
import { HandPanel } from '@/features/game/hand/HandPanel'
import type { PlacedItem } from '@/features/game/hand/hand-state'
import { NO_RESOURCES } from '@/features/game/hand/resources'
import { SupplyPanel } from '@/features/game/hand/SupplyPanel'
import type { ArrivedClocks } from '@/features/game/status/clocks'
import { EventLog } from '@/features/game/status/EventLog'
import { seatNames } from '@/features/game/status/names'
import { PlayerList } from '@/features/game/status/PlayerList'
import { ReactionPicker } from '@/features/game/status/Reactions'
import { TurnBar } from '@/features/game/status/TurnBar'
import { useHydrated } from '@/hooks/useHydrated'
import { t } from '@/i18n/es'
import {
  EXTRAS,
  PHASE_IDS,
  ROLES,
  sampleFor,
  type Extra,
  type PhaseId,
  type Role,
} from './-paneles/cases'

interface Search {
  fase: PhaseId
  papel: Role
  caso: Extra
}

const oneOf = <Value extends string>(values: readonly Value[], value: unknown, other: Value) =>
  values.find(option => option === value) ?? other

// For developers: every panel around the board with sample data. No page links here.
export const Route = createFileRoute('/dev/paneles')({
  validateSearch: (search: Record<string, unknown>): Search => ({
    fase: oneOf(PHASE_IDS, search['fase'], 'main'),
    papel: oneOf(ROLES, search['papel'], 'active'),
    caso: oneOf(EXTRAS, search['caso'], 'normal'),
  }),
  head: () => ({ meta: [{ name: 'robots', content: 'noindex' }] }),
  component: PanelsPage,
})

function Choice<Value extends string>({
  label,
  options,
  value,
  onChange,
}: {
  label: string
  options: readonly Value[]
  value: Value
  onChange: (value: Value) => void
}) {
  return (
    <label className="min-w-36 flex-1 text-sm">
      {label}
      <select
        className={controlClass + ' h-touch'}
        value={value}
        onChange={event => onChange(oneOf(options, event.target.value, value))}
      >
        {options.map(option => (
          <option key={option}>{option}</option>
        ))}
      </select>
    </label>
  )
}

function PanelsPage() {
  const search = Route.useSearch()
  const navigate = Route.useNavigate()
  const isHydrated = useHydrated()
  const theme = useTheme()
  const text = t.status.dev
  const go = (change: Partial<Search>) =>
    void navigate({ search: { ...search, ...change }, replace: true })

  return (
    <div className="mx-auto max-w-6xl space-y-4 px-3 pt-24 pb-12 sm:px-4 lg:px-6">
      <h1 className="text-3xl">{text.title}</h1>
      <p className="text-muted-foreground">{text.intro}</p>
      <div className="flex flex-wrap items-end gap-3">
        <Choice
          label={text.phase}
          options={PHASE_IDS}
          value={search.fase}
          onChange={fase => go({ fase })}
        />
        <Choice
          label={text.role}
          options={ROLES}
          value={search.papel}
          onChange={papel => go({ papel })}
        />
        <Choice
          label={text.extra}
          options={EXTRAS}
          value={search.caso}
          onChange={caso => go({ caso })}
        />
        <Choice
          label={text.theme}
          options={['system', 'day', 'night']}
          value={theme}
          onChange={setTheme}
        />
      </div>
      {/* The clocks count from the arrival of the data, which is now: only in the browser. */}
      {isHydrated && <Panels key={Object.values(search).join()} {...search} />}
    </div>
  )
}

function Panels({ fase, papel, caso }: Search) {
  const text = t.status.dev
  const [sample] = useState(() => sampleFor(fase, papel, caso))
  const [arrived] = useState<ArrivedClocks>(() => ({
    clocks: sample.clocks,
    arrivedAt: performance.now(),
  }))
  const [placing, setPlacing] = useState<PlacedItem | null>(null)
  const [sent, setSent] = useState<object | null>(null)
  const [cards, setCards] = useState(NO_RESOURCES)
  const [hasMore, setHasMore] = useState(false)

  const { view, legal, players, reactions } = sample
  const me = view.type === 'seat' ? view.seat : null
  const names = seatNames(players, view.public.players)
  const moves = hasMore ? [...sample.moves, { ...sample.moves[0], seq: 1000 }] : sample.moves

  return (
    <>
      <p className="text-sm wrap-anywhere">
        {text.sent}: <output>{sent ? JSON.stringify(sent) : text.nothing}</output>
      </p>
      <div
        className="surface-table space-y-3 rounded-lg border border-line p-3"
        data-testid="status"
      >
        <TurnBar
          view={view.public}
          {...{ names, me, legal, players }}
          clocks={arrived}
          stopped={caso === 'stopped'}
          onMove={setSent}
          onResume={() => setSent({ type: 'resume_play' })}
        />
        <PlayerList
          {...{ view, players, names, reactions }}
          clocks={arrived}
          stopped={caso === 'stopped'}
        />
      </div>
      <div className="grid items-start gap-4 md:grid-cols-2 lg:grid-cols-[28rem_1fr]">
        <Card className="p-4" data-testid="hand">
          {view.type === 'seat' ? (
            <HandPanel
              {...{ view, legal, placing }}
              onPlace={item => {
                setPlacing(item)
                setSent({ type: 'place', item })
              }}
              onMove={setSent}
            />
          ) : (
            <SupplyPanel supply={view.public.supply} deckCards={view.public.deck_cards} />
          )}
        </Card>
        <div className="space-y-4">
          <Card className="p-4" data-testid="log">
            <div className="mb-2 flex items-center justify-between gap-2">
              <h2 className="text-xl">{t.status.log.title}</h2>
              <div className="flex gap-2">
                <Button variant="ghost" onClick={() => setHasMore(true)}>
                  {text.add}
                </Button>
                {me !== null && <ReactionPicker onReact={setSent} />}
              </div>
            </div>
            <div className="h-80">
              <EventLog moves={moves} view={view.public} {...{ names, me, players }} />
            </div>
          </Card>
          <Card className="p-4" data-testid="picker">
            <h2 className="mb-2 text-xl">{text.picker}</h2>
            <CardPicker
              label={text.pick}
              available={view.type === 'seat' ? view.own.resources : NO_RESOURCES}
              value={cards}
              onChange={setCards}
              total={4}
            />
          </Card>
        </div>
      </div>
    </>
  )
}
