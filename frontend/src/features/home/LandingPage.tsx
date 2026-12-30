import { Link } from '@tanstack/react-router'
import { Scene } from '@/components/Scene'
import { SiteFooter } from '@/components/SiteFooter'
import { Button, buttonVariants } from '@/components/ui/button'
import { useGuestStart } from '@/features/auth/useGuestStart'
import { useHydrated } from '@/hooks/useHydrated'
import { t } from '@/i18n/es'
import { getConfig } from '@/lib/config'
import type { SceneName } from '@/lib/scenes'

const text = t.home.landing

/** For people who are not signed in: what this is, and one click to play. */
export function LandingPage() {
  return (
    <div className="overflow-x-clip">
      <Hero />
      <div aria-hidden className="table-edge relative under:hidden" />
      <Turn />
      <Ways />
      <SiteFooter className="mx-auto max-w-6xl px-3 pb-6 sm:px-4 lg:px-6" />
    </div>
  )
}

/**
 * The hall, the table and the island. On a phone the picture is above the words; from 1024 px, and
 * on a phone on its side, it is the whole window, and the words stand in the shade of the wall.
 */
function Hero() {
  const hydrated = useHydrated()
  // The new guest chooses a name and an avatar on the home page.
  const { start, isLoading } = useGuestStart('/home?nuevo=true')
  return (
    <section className="relative beside:surface-hall beside:flex beside:min-h-dvh beside:items-center">
      <div className="surface-hall relative w-full overflow-clip under:mt-16 under:aspect-[360/250] under:max-h-[58dvh] md:under:aspect-[4/3] beside:absolute beside:inset-0">
        <Scene
          name="table-wide"
          tall="table-tall"
          alt={text.board}
          first
          className="absolute object-[50%_78%] beside:object-center"
        />
        <div aria-hidden className="shade-side absolute inset-0 under:hidden" />
      </div>
      <div aria-hidden className="table-edge relative beside:hidden" />
      <div className="relative mx-auto w-full max-w-6xl px-3 pt-4 sm:px-4 lg:px-6 under:pb-6 beside:pt-20 beside:pb-8 short:pt-18 short:pb-3">
        <div className="md:under:mx-auto md:under:max-w-xl beside:max-w-[27rem] short:max-w-[42%]">
          <h1 className="text-3xl sm:text-4xl short:text-2xl">
            {text.title.map(sentence => (
              <span key={sentence} className="block text-balance">
                {sentence}{' '}
              </span>
            ))}
          </h1>
          <p className="mt-3 under:text-muted-foreground sm:text-lg lg:mt-5 short:mt-2 short:text-base">
            {text.lead(getConfig().appName)}
          </p>
          <Button
            size="lg"
            className="mt-5 w-full lg:mt-7 short:mt-3"
            disabled={!hydrated}
            loading={isLoading}
            onClick={() => void start({})}
          >
            {text.playAsGuest}
          </Button>
          <p className="mt-2 text-center text-sm under:text-muted-foreground short:mt-1">
            {text.guestHint}
          </p>
          <Link
            to="/aprender"
            className={buttonVariants({ variant: 'outline', className: 'mt-3 w-full short:mt-1' })}
          >
            {t.tutorial.enter}
          </Link>
          {/* The header has it from 640 px, and signing in at every width. */}
          <Link
            to="/register"
            className={buttonVariants({ variant: 'outline', className: 'mt-2 w-full sm:hidden' })}
          >
            {t.auth.signUp}
          </Link>
        </div>
      </div>
    </section>
  )
}

/** One turn, in its order: three looks at the same table from close by. */
function Turn() {
  const { roll, trade, build, title } = text.turn
  const steps: { title: string; text: string; scene: SceneName }[] = [
    { ...roll, scene: 'close-roll' },
    { ...trade, scene: 'close-trade' },
    { ...build, scene: 'close-build' },
  ]
  return (
    <section
      aria-labelledby="turn-title"
      className="@container mx-auto max-w-6xl px-3 pt-12 sm:px-4 md:pt-16 lg:px-6"
    >
      <h2 id="turn-title" className="text-3xl lg:text-4xl">
        {title}
      </h2>
      <ol className="mt-5 grid gap-6 @3xl:mt-8 @3xl:grid-cols-3 @3xl:gap-5 lg:gap-8">
        {steps.map(step => (
          <li key={step.title} className="flex flex-wrap gap-x-4 gap-y-2 @3xl:block">
            <div className="surface-hall framed aspect-[4/3] w-[136px] shrink-0 overflow-clip @3xl:w-auto">
              <Scene name={step.scene} sizes="(min-width: 48rem) 24rem, 9rem" />
            </div>
            <div className="min-w-0 flex-1 basis-40 @3xl:mt-4">
              <h3 className="font-display text-xl @3xl:text-2xl">{step.title}</h3>
              <p className="mt-1 max-w-[42ch] text-muted-foreground">{step.text}</p>
            </div>
          </li>
        ))}
      </ol>
    </section>
  )
}

/** Two ways to find rivals: the notice board of the house, and its book. */
function Ways() {
  const ways = [
    { ...text.friends, scene: 'board' },
    { ...text.ranked, scene: 'ledger' },
  ] as const
  return (
    <section className="mx-auto grid max-w-6xl gap-5 px-3 py-12 sm:px-4 md:grid-cols-2 md:py-16 lg:gap-8 lg:px-6">
      {ways.map(way => (
        <div
          key={way.title}
          className="surface-hall framed relative flex min-h-60 items-end overflow-clip md:min-h-80"
        >
          <div aria-hidden className="absolute inset-0">
            <Scene
              name={way.scene}
              sizes="(min-width: 48rem) 50vw, 100vw"
              className="object-[72%_50%]"
            />
          </div>
          <div className="shade-foot relative w-full p-4 pt-16 sm:p-6 sm:pt-20">
            <h2 className="text-2xl">{way.title}</h2>
            <p className="mt-1 max-w-[46ch]">{way.text}</p>
          </div>
        </div>
      ))}
    </section>
  )
}
