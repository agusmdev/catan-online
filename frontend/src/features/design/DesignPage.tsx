import { useState } from 'react'
import { Link } from '@tanstack/react-router'
import { toast } from 'sonner'
import { Crest, RoadPattern } from '@/components/Crest'
import { DiceRoll } from '@/components/DiceRoll'
import { CardFace, CardFan, type CardKind } from '@/components/GameCard'
import { GameIcon } from '@/components/GameIcon'
import { Icon } from '@/components/Icon'
import { NumberToken } from '@/components/NumberToken'
import { PlayerAvatar } from '@/components/PlayerAvatar'
import { PlayerPlate } from '@/components/PlayerPlate'
import { ResourceChip } from '@/components/ResourceChip'
import { ThemeSwitch } from '@/components/ThemeSwitch'
import { TradeOfferRow } from '@/components/TradeOfferRow'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog'
import { Badge } from '@/components/ui/badge'
import { Button, buttonVariants } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Checkbox, Switch } from '@/components/ui/checkbox'
import { EmptyState } from '@/components/ui/empty-state'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Popover } from '@/components/ui/popover'
import { Progress, TimerRing } from '@/components/ui/progress'
import { Select } from '@/components/ui/select'
import { Sheet, SheetClose, SheetContent, SheetTrigger } from '@/components/ui/sheet'
import { Skeleton } from '@/components/ui/skeleton'
import { Tabs } from '@/components/ui/tabs'
import { Textarea } from '@/components/ui/textarea'
import { Tooltip } from '@/components/ui/tooltip'
import { t } from '@/i18n/es'
import { DEVELOPMENT_CARD_VALUES } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import { HandFan } from '@/features/game/table3d/HandFan'
import { useGameLayout } from '@/features/game/screen/useLayout'
import { exampleView } from './GameSample'
import { COLOURS, HAND, PLAYERS, RESOURCES } from './sample-game'

const { page, sample } = t.design

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section aria-label={title}>
      <h2 className="mb-3 text-2xl">{title}</h2>
      <div className="grid grid-cols-1 items-start gap-4 lg:grid-cols-2">{children}</div>
    </section>
  )
}

/** A sheet of vellum, or a piece of the bare table. */
function Panel({ children, className }: { children: React.ReactNode; className?: string }) {
  return <Card className={cn('p-4 sm:p-5', className)}>{children}</Card>
}

const OnTable = ({ children, className }: { children: React.ReactNode; className?: string }) => (
  <div className={cn('rounded-lg border border-line p-4 sm:p-5', className)}>{children}</div>
)

const Row = ({ children, className }: { children: React.ReactNode; className?: string }) => (
  <div className={cn('flex flex-wrap items-center gap-3', className)}>{children}</div>
)

const TEXT_CLASS: Record<keyof typeof page.sampleText, string> = {
  foreground: 'text-foreground',
  'muted-foreground': 'text-muted-foreground',
  faint: 'text-faint',
  link: 'text-link',
  'gold-ink': 'text-gold-ink',
  success: 'text-success',
  info: 'text-info',
}
const TEXT_TOKENS = Object.keys(TEXT_CLASS) as (keyof typeof TEXT_CLASS)[]
const GROUNDS = ['bg-background', 'bg-raised', 'bg-sunken']

function TextColours({ title }: { title: string }) {
  return (
    <>
      <p className="font-display text-xl">{title}</p>
      <div className="mt-3 grid gap-2 sm:grid-cols-3">
        {GROUNDS.map(ground => (
          <div key={ground} className={cn('rounded-md border border-line p-3', ground)}>
            <p className="mb-1 font-mono text-xs">{ground}</p>
            {TEXT_TOKENS.map(token => (
              <p key={token} className={cn('text-sm', TEXT_CLASS[token])}>
                {page.sampleText[token]}
              </p>
            ))}
          </div>
        ))}
      </div>
    </>
  )
}

const PIGMENTS = [
  {
    title: page.pigments.resources,
    swatches: [
      'bg-wood text-on-wood',
      'bg-brick text-on-brick',
      'bg-wool text-on-wool',
      'bg-wheat text-on-wheat',
      'bg-ore text-on-ore',
    ],
  },
  {
    title: page.pigments.players,
    swatches: [
      'bg-player-blue text-on-player-blue',
      'bg-player-red text-on-player-red',
      'bg-player-orange text-on-player-orange',
      'bg-player-white text-on-player-white',
    ],
  },
  {
    title: page.pigments.ornament,
    swatches: [
      'bg-vermilion text-on-vermilion',
      'bg-vermilion-deep text-on-vermilion',
      'bg-gold text-ink',
    ],
  },
]

function Colours() {
  return (
    <Section title={page.sections.colours}>
      <OnTable>
        <TextColours title={page.surfaces.table} />
      </OnTable>
      <Panel>
        <TextColours title={page.surfaces.vellum} />
      </Panel>
      <Panel className="lg:col-span-2">
        <div className="grid gap-5 md:grid-cols-3">
          {PIGMENTS.map(({ title, swatches }) => (
            <div key={title}>
              <p className="mb-2 font-bold">{title}</p>
              <ul className="space-y-1.5">
                {swatches.map(swatch => (
                  <li
                    key={swatch}
                    className={cn(
                      'flex min-h-9 items-center rounded-sm border-[1.5px] border-quill px-2 font-mono text-xs',
                      swatch
                    )}
                  >
                    {swatch.split(' ')[0]}
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </Panel>
    </Section>
  )
}

const RANKING = [
  [sample.names.orange, 128, 1711],
  [sample.names.red, 9, 1684],
  [sample.names.white, 41, 998],
] as const

function Typography() {
  const { type } = page
  return (
    <Section title={page.sections.type}>
      <Panel className="space-y-3">
        <p className="font-display text-4xl text-balance">{type.victory}</p>
        <p className="font-display text-3xl">{type.pageTitle}</p>
        <p className="font-display text-2xl">{type.section}</p>
        <p className="font-display text-xl">{type.panel}</p>
      </Panel>
      <Panel className="space-y-3">
        <p className="text-lg">{type.lead}</p>
        <p className="max-w-[65ch]">{type.body}</p>
        <p className="text-sm text-muted-foreground">{type.small}</p>
        <p className="text-xs text-muted-foreground">{type.caption}</p>
        <div className="overflow-x-auto">
          <table className="w-full max-w-sm">
            <caption className="pb-1 text-left font-bold">{type.ranking}</caption>
            <thead>
              <tr className="border-b border-line-strong text-sm text-muted-foreground">
                <th className="py-1 text-left font-normal">{type.columns.name}</th>
                <th className="py-1 text-right font-normal">{type.columns.wins}</th>
                <th className="py-1 text-right font-normal">{type.columns.rating}</th>
              </tr>
            </thead>
            <tbody>
              {RANKING.map(([name, wins, rating]) => (
                <tr key={name} className="border-b border-line last:border-0">
                  <td className="py-1.5">{name}</td>
                  <td className="py-1.5 text-right">{wins}</td>
                  <td className="py-1.5 text-right">{rating}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
    </Section>
  )
}

function ButtonSet() {
  const { buttons } = page
  return (
    <div className="space-y-4">
      <Row>
        <Button>{buttons.primary}</Button>
        <Button variant="secondary">{buttons.secondary}</Button>
        <Button variant="outline">{buttons.outline}</Button>
        <Button variant="ghost">{buttons.quiet}</Button>
      </Row>
      <Row>
        <Button variant="destructive">{buttons.danger}</Button>
        <Button variant="link">{buttons.link}</Button>
      </Row>
      <Row>
        <Button disabled>{buttons.disabled}</Button>
        <Button loading>{buttons.loading}</Button>
        <Button variant="secondary" loading>
          {buttons.loading}
        </Button>
      </Row>
      <Row>
        <Button size="lg">{buttons.large}</Button>
        <Button size="sm" variant="secondary">
          {buttons.small}
        </Button>
        <Tooltip text={buttons.settingsHint}>
          <Button size="icon" variant="ghost" aria-label={buttons.settings}>
            <Icon name="settings" />
          </Button>
        </Tooltip>
      </Row>
    </div>
  )
}

function Forms() {
  const { forms } = page
  return (
    <Section title={page.sections.forms}>
      <Panel className="space-y-4">
        <div className="space-y-1.5">
          <Label htmlFor="d-name">{forms.name}</Label>
          <Input id="d-name" placeholder={forms.nameExample} />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="d-code">{forms.code}</Label>
          <Input
            id="d-code"
            defaultValue={forms.codeValue}
            aria-invalid
            aria-describedby="d-code-error"
          />
          <p id="d-code-error" className="text-sm font-bold text-link">
            {forms.codeError}
          </p>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="d-timer">{forms.timer}</Label>
            <Select id="d-timer" defaultValue={forms.timerOptions[1]}>
              {forms.timerOptions.map(option => (
                <option key={option}>{option}</option>
              ))}
            </Select>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="d-seats">{forms.locked}</Label>
            <Input id="d-seats" value={forms.lockedValue} disabled />
          </div>
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="d-message">{forms.message}</Label>
          <Textarea id="d-message" placeholder={forms.messageExample} />
        </div>
      </Panel>
      <Panel>
        <Checkbox label={forms.bots} description={forms.botsHint} defaultChecked />
        <Checkbox label={forms.sound} />
        <div className="my-2 border-t border-line" />
        <Switch label={forms.private} description={forms.privateHint} defaultChecked />
        <Switch label={forms.sound} />
        <Switch label={forms.ranked} description={forms.rankedHint} disabled />
      </Panel>
    </Section>
  )
}

function Panels() {
  const { panels } = page
  return (
    <Section title={page.sections.panels}>
      <Card ornament>
        <CardHeader>
          <CardTitle>{panels.roomTitle}</CardTitle>
          <CardDescription>{panels.roomDescription}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <ul className="space-y-3">
            {PLAYERS.slice(0, 2).map(player => (
              <li key={player.colour} className="flex items-center gap-4">
                <PlayerAvatar name={player.name} colour={player.colour} />
                <span className="flex-1 truncate font-bold">{player.name}</span>
                <Badge variant="success">{panels.badges.success}</Badge>
              </li>
            ))}
          </ul>
        </CardContent>
        <CardFooter>
          <Button variant="secondary">{panels.invite}</Button>
        </CardFooter>
      </Card>

      <Panel className="space-y-5">
        <Row>
          <AlertDialog>
            <AlertDialogTrigger className={buttonVariants({ variant: 'secondary' })}>
              {panels.openDialog}
            </AlertDialogTrigger>
            <AlertDialogContent>
              <AlertDialogHeader>
                <AlertDialogTitle>{panels.dialogTitle}</AlertDialogTitle>
                <AlertDialogDescription>{panels.dialogText}</AlertDialogDescription>
              </AlertDialogHeader>
              <AlertDialogFooter>
                <AlertDialogCancel>{panels.stay}</AlertDialogCancel>
                <AlertDialogAction variant="destructive">{panels.leave}</AlertDialogAction>
              </AlertDialogFooter>
            </AlertDialogContent>
          </AlertDialog>
          <Sheet>
            <SheetTrigger className={buttonVariants({ variant: 'secondary' })}>
              {panels.openSheet}
            </SheetTrigger>
            <SheetContent
              title={panels.roomTitle}
              description={panels.roomDescription}
              footer={<SheetClose className={buttonVariants()}>{page.buttons.primary}</SheetClose>}
            >
              <Switch label={page.forms.private} description={page.forms.privateHint} />
              <Switch label={page.forms.sound} defaultChecked />
            </SheetContent>
          </Sheet>
          <Popover trigger={panels.openPopover} variant="secondary">
            <p className="font-bold">{panels.popoverTitle}</p>
            <Row className="mt-1 gap-1">
              <ResourceChip resource="wood" count={1} />
              <ResourceChip resource="brick" count={1} />
            </Row>
          </Popover>
          <Button
            variant="secondary"
            onClick={() =>
              toast.success(panels.toastSuccessTitle, { description: panels.toastSuccessText })
            }
          >
            {panels.toastSuccess}
          </Button>
          <Button
            variant="secondary"
            onClick={() =>
              toast.error(panels.toastErrorTitle, { description: panels.toastErrorText })
            }
          >
            {panels.toastError}
          </Button>
        </Row>
        <Row className="gap-2">
          {(['neutral', 'active', 'gold', 'success', 'danger'] as const).map(variant => (
            <Badge key={variant} variant={variant}>
              {panels.badges[variant]}
            </Badge>
          ))}
        </Row>
        <Row>
          <TimerRing seconds={42} total={90} label={panels.timer(42)} />
          <TimerRing seconds={7} total={90} label={panels.timer(7)} />
          <Progress value={7} max={10} label={panels.progress} className="min-w-32 flex-1" />
        </Row>
        <Tabs
          label={panels.tabsLabel}
          items={[
            { value: 'offers', label: sample.offers, content: <p>{page.type.lead}</p> },
            { value: 'log', label: sample.log, content: <p>{sample.logEntry}</p> },
          ]}
        />
      </Panel>

      <Panel>
        <EmptyState
          icon={<GameIcon name="settlement" />}
          title={panels.emptyTitle}
          description={panels.emptyText}
          action={<Button variant="secondary">{panels.emptyAction}</Button>}
        />
      </Panel>
      <Panel>
        <div aria-busy="true" className="space-y-3">
          <span className="sr-only">{panels.loading}</span>
          <Skeleton className="h-7 w-1/2" />
          {[1, 2, 3].map(row => (
            <div key={row} className="flex items-center gap-3">
              <Skeleton className="size-12" />
              <Skeleton className="h-5 flex-1" />
            </div>
          ))}
        </div>
      </Panel>
    </Section>
  )
}

const FACES: { kind: CardKind; name: string }[] = [
  ...RESOURCES.map(kind => ({ kind, name: t.game.resource[kind] })),
  ...DEVELOPMENT_CARD_VALUES.map(kind => ({ kind, name: t.game.card[kind] })),
  { kind: 'back', name: t.terms.resource.title },
  { kind: 'development', name: sample.developments },
]

function GameParts() {
  const [answer, setAnswer] = useState<'open' | 'accepted' | 'rejected'>('open')
  const offer = {
    from: { name: sample.names.red, colour: 'red' as const },
    give: { wool: 1 },
    receive: { brick: 2, wheat: 1 },
  }
  return (
    <Section title={page.sections.game}>
      <OnTable className="space-y-3">
        <PlayerPlate player={PLAYERS[0]} active />
        <PlayerPlate player={PLAYERS[2]} />
        <PlayerPlate player={PLAYERS[3]} offline />
        <div className="grid max-w-84 grid-cols-[repeat(auto-fit,minmax(min(5rem,100%),1fr))] gap-1.5">
          {PLAYERS.slice(1).map(player => (
            <PlayerPlate key={player.colour} player={player} compact />
          ))}
        </div>
      </OnTable>
      <Panel className="divide-y divide-line py-1!">
        <TradeOfferRow
          {...offer}
          state={answer}
          onAccept={() => setAnswer('accepted')}
          onReject={() => setAnswer('rejected')}
        />
        <TradeOfferRow
          {...offer}
          from={{ name: sample.names.orange, colour: 'orange' }}
          give={{ ore: 2 }}
          missing={['ore']}
          onAccept={() => {}}
          onReject={() => {}}
        />
      </Panel>
      <Panel className="space-y-4">
        <Row className="gap-4">
          {COLOURS.map(colour => (
            <span key={colour} className="flex flex-col items-center gap-2">
              <Crest colour={colour} labelled className="h-12" />
              <RoadPattern colour={colour} />
            </span>
          ))}
        </Row>
        <Row className="gap-5 pb-2">
          {PLAYERS.map(player => (
            <PlayerAvatar key={player.colour} name={player.name} colour={player.colour} />
          ))}
        </Row>
        <Row className="gap-2">
          {RESOURCES.map(resource => (
            <ResourceChip key={resource} resource={resource} count={HAND[resource]} />
          ))}
          <ResourceChip resource="ore" count={3} missing />
        </Row>
      </Panel>
      <Panel className="space-y-5">
        <ul className="grid grid-cols-[repeat(auto-fill,minmax(5rem,1fr))] gap-3">
          {FACES.map(({ kind, name }) => (
            <li key={kind}>
              <CardFace kind={kind} name={name} />
            </li>
          ))}
        </ul>
        <Row className="gap-2">
          {([2, 3, 4, 5, 6, 8, 9, 10, 11, 12] as const).map(value => (
            <NumberToken key={value} value={value} />
          ))}
        </Row>
        <Row className="gap-6">
          <DiceRoll values={[4, 4]} />
          <DiceRoll values={[2, 5]} />
          <DiceRoll />
        </Row>
      </Panel>
      <Hands />
    </Section>
  )
}

function Hands() {
  const [selected, setSelected] = useState<CardKind[]>(['wheat'])
  const cards = RESOURCES.map(resource => ({
    kind: resource,
    name: t.game.resource[resource],
    count: HAND[resource],
    label: sample.handOf(resource, HAND[resource]),
  }))
  const toggle = (kind: CardKind) =>
    setSelected(old => (old.includes(kind) ? old.filter(k => k !== kind) : [...old, kind]))
  const layout = useGameLayout()
  return (
    <>
      <OnTable className="overflow-clip pb-0!">
        <p className="mb-4 font-bold">{page.hands.game}</p>
        {/* As in the game: with large text it scrolls sideways, and the names stay whole. */}
        <div className="overflow-x-auto pt-3">
          <div className="min-w-80">
            <HandFan
              view={exampleView}
              legal={null}
              busy={false}
              withDevelopments
              resting={false}
              layout={layout}
              onMove={() => {}}
            />
          </div>
        </div>
      </OnTable>
      <OnTable>
        <p className="mb-4 font-bold">{page.hands.open}</p>
        <CardFan label={page.hands.open} cards={cards} selected={selected} onPick={toggle} />
      </OnTable>
      <OnTable>
        <p className="mb-4 font-bold">{page.hands.disabled}</p>
        <CardFan label={page.hands.disabled} cards={cards} disabled onPick={toggle} />
      </OnTable>
    </>
  )
}

export function DesignPage() {
  return (
    <div className="mx-auto max-w-6xl space-y-10 px-3 pt-28 pb-16 sm:px-4 lg:px-6">
      <header className="space-y-4">
        <h1 className="text-3xl">{page.title}</h1>
        <p className="max-w-[60ch] text-lg text-muted-foreground">{page.intro}</p>
        <Row>
          <ThemeSwitch />
          <Link to="/diseno/partida" className={buttonVariants({ variant: 'outline' })}>
            {page.openGame}
          </Link>
        </Row>
      </header>
      <Colours />
      <Typography />
      <Section title={page.sections.buttons}>
        <OnTable>
          <ButtonSet />
        </OnTable>
        <Panel>
          <ButtonSet />
        </Panel>
      </Section>
      <Forms />
      <Panels />
      <GameParts />
    </div>
  )
}
