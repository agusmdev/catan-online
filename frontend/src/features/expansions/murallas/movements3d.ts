/**
 * What is seen to move on the 3D table when the game goes on: calm and short, and nothing for who
 * wants less motion. The table always shows the newest state, so any of it may be cut.
 */
import { useLayoutEffect, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import type { Lift, Lifts } from '@/features/board3d/lift'
import type { Models } from '@/features/board3d/models'
import { drop, during, easeInOut, easeOut, hill, mix } from '@/features/board3d/motion/ease'
import type { MurallasBanner, PublicView, Seat } from '@/lib/engine/contract'
import { citiesOf, isHome, murallasOf } from './facts'
import { bannerStand, raidStand } from './places3d'
import { RULES } from './rules'

interface Movement {
  key: string
  /** In ms, from the moment in which the state arrives. */
  start: number
  length: number
  /** How it is, from 0 to 1. */
  lift: (part: number) => Lift
  /** It is not on the table any more: afterwards it stays hidden. */
  isLast?: boolean
}

export const bannerKey = ({ seat, hex }: Pick<MurallasBanner, 'seat' | 'hex'>) =>
  `banner-${seat}-${hex}`
export const RAID = 'raid'
export const WAVE = 'raid-wave'

const TIME = {
  day: 400,
  /** To the gate, there, and back to the camp. */
  charge: 420,
  storm: 380,
  retreat: 700,
  march: 460,
  recruit: 420,
  rise: 460,
  fall: 520,
  wave: 720,
}
/** With more news than this the game jumped, as in a replay: nothing moves. */
const MOST = 12

const bannersIn = (view: PublicView) => murallasOf(view)?.banners ?? []

/** The banners that went away, paired with where the same player has a new one: those have marched. */
export function changedBanners(before: PublicView, after: PublicView) {
  const isIn = (all: MurallasBanner[], one: MurallasBanner) =>
    all.some(({ seat, hex }) => seat === one.seat && hex === one.hex)
  const [old, now] = [bannersIn(before), bannersIn(after)]
  const gone = old.filter(banner => !isIn(now, banner))
  const marched: { from: MurallasBanner; to: MurallasBanner }[] = []
  const fresh = now.filter(banner => {
    if (isIn(old, banner)) return false
    const index = gone.findIndex(({ seat }) => seat === banner.seat)
    if (index < 0) return true
    marched.push({ from: gone.splice(index, 1)[0], to: banner })
    return false
  })
  const risen = now.filter(({ seat, hex, rank }) =>
    old.some(banner => banner.seat === seat && banner.hex === hex && banner.rank < rank)
  )
  return { gone, marched, fresh, risen }
}

/** The city that was attacked between two states, where the wave goes out from, and whether it held. */
export function attackIn(before: PublicView, after: PublicView) {
  const [old, now] = [murallasOf(before), murallasOf(after)]
  if (!old || !now || now.raid.attacks <= old.raid.attacks || old.raid.target === null) return null
  const corner = old.raid.target
  return { corner, held: !now.ruins.includes(corner) }
}

/** The page may show another game or table next: nothing marches from one to the other. */
const isSameGame = (before: PublicView, after: PublicView) =>
  before.board.hexes.length === after.board.hexes.length &&
  before.players.length === after.players.length

function raidMoves(before: PublicView, after: PublicView): Movement[] {
  const [old, now] = [murallasOf(before), murallasOf(after)]
  if (!old || !now || isHome(now)) return []
  const goal = raidStand(after, now.raid.day)
  const at = (day: number, y = 0): Lift => {
    const { x, z } = raidStand(after, day)
    return { x: x - goal.x, y, z: z - goal.z }
  }
  if (now.raid.campaign === old.raid.campaign) {
    const days = now.raid.day - old.raid.day
    const steps = Math.abs(days)
    if (steps === 0) return []
    return [
      {
        key: RAID,
        start: 0,
        length: TIME.day * steps,
        lift(part) {
          const walked = part * steps
          const whole = Math.min(steps - 1, Math.floor(walked))
          const step = easeInOut(walked - whole)
          const day = old.raid.day + Math.sign(days) * (whole + step)
          return { ...at(day, hill(walked - whole) * 0.1), roll: hill(walked - whole) * 0.08 }
        },
      },
    ]
  }
  const { charge, storm, retreat } = TIME
  const length = charge + storm + retreat
  return [
    {
      key: RAID,
      start: 0,
      length,
      lift(part) {
        const ms = part * length
        const there = easeInOut(during(ms, 0, charge))
        const home = easeInOut(during(ms, charge + storm, retreat))
        const day = mix(mix(old.raid.day, RULES.attackDay, there), now.raid.day, home)
        const strike = attackIn(before, after) ? hill(during(ms, charge - 80, storm)) : 0
        return { ...at(day, strike * 0.16), lean: strike * 0.35, scale: 1 + strike * 0.12 }
      },
    },
  ]
}

/** `isOwn`: this player has just put it there, so it stands already and only settles. */
function movementsOf(
  before: PublicView,
  after: PublicView,
  models: Models,
  isOwn: (seat: Seat) => boolean
): Movement[] {
  const attack = attackIn(before, after)
  /** What an attack does is seen when the raid strikes. */
  const struck = attack ? TIME.charge : 0
  const all = raidMoves(before, after)
  const add = (key: string, length: number, lift: Movement['lift'], start = 0, isLast = false) =>
    all.push({ key, start, length, lift, isLast })

  const { gone, marched, fresh, risen } = changedBanners(before, after)
  for (const banner of gone) {
    const fall = (part: number): Lift => ({
      roll: easeInOut(part) * 1.2,
      y: -0.42 * part ** 2,
      isHidden: part >= 1,
    })
    add(bannerKey(banner), TIME.fall, fall, struck, true)
  }
  for (const { from, to } of marched) {
    if (isOwn(to.seat)) continue
    const [a, b] = [from, to].map(banner => bannerStand(after, models, banner))
    add(bannerKey(to), TIME.march, part => {
      const left = 1 - easeInOut(part)
      return {
        x: (a.x - b.x) * left,
        y: ((a.y ?? 0) - (b.y ?? 0)) * left + hill(part) * 0.2,
        z: (a.z - b.z) * left,
        roll: hill(part) * (b.x > a.x ? -0.12 : 0.12),
      }
    })
  }
  for (const banner of fresh) {
    const from = isOwn(banner.seat) ? 0.12 : 0.9
    add(bannerKey(banner), TIME.recruit, part => ({ y: drop(part) * from }))
  }
  for (const banner of risen) {
    const rise = (part: number): Lift => ({ y: hill(part) * 0.22, scale: 1 + hill(part) * 0.18 })
    add(bannerKey(banner), TIME.rise, rise, struck + 160)
  }

  const old = new Map(citiesOf(before).map(city => [city.corner, city]))
  for (const city of citiesOf(after)) {
    const was = old.get(city.corner)
    const rise = (part: number): Lift => ({
      y: (easeOut(part) - 1) * 0.3,
      tall: mix(0.3, 1, easeOut(part)),
    })
    const { corner } = city
    if (city.hasWall && !was?.hasWall) add(`wall-${corner}`, TIME.rise, rise)
    for (const quarter of city.quarters) {
      if (!was?.quarters.includes(quarter)) add(`${quarter}-${corner}`, TIME.rise, rise)
    }
    if (city.landmark && !was?.landmark) {
      add(`landmark-${city.landmark}`, TIME.recruit, part => ({ y: drop(part) * 0.7 }))
    }
    if (!was || was.isRuin === city.isRuin) continue
    if (city.isRuin) add(`corner-${corner}`, TIME.fall, shake, struck)
    else add(`corner-${corner}`, TIME.rise, part => ({ tall: mix(0.6, 1, easeOut(part)) }))
  }
  if (attack) {
    const wave = (part: number): Lift => ({
      scale: mix(0.5, 2.1, easeOut(part)),
      shade: (1 - part) ** 1.5,
      isHidden: part <= 0 || part >= 1,
    })
    add(WAVE, TIME.wave, wave, struck, true)
    if (attack.held) add(`corner-${attack.corner}`, TIME.fall, shake, struck)
  }
  return all
}

/**
 * Whether anything is seen to move from one state to the next: not after a jump or in another game, and
 * never for who wants less motion. Then nothing of the old state may be drawn either.
 */
export function isSeen(before: PublicView, after: PublicView, models: Models) {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return false
  if (!isSameGame(before, after)) return false
  const { length } = movementsOf(before, after, models, () => false)
  return length > 0 && length <= MOST * 2
}

const shake = (part: number): Lift => ({
  x: Math.sin(part * 34) * 0.022 * (1 - part),
  y: hill(part) * 0.02,
})

interface Running extends Movement {
  begun: number | null
}

/** Moves what the newest state changed. `placing` is the piece whose place `chooser` is choosing. */
export function useMovements(
  view: PublicView,
  models: Models,
  lifts: Lifts,
  placing: string | null,
  chooser: Seat | null
) {
  const invalidate = useThree(state => state.invalidate)
  const last = useRef<{ view: PublicView; placing: string | null; chooser: Seat | null } | null>(
    null
  )
  const running = useRef(new Map<string, Running>())
  /** What went away stays hidden until the next state, which does not draw it any more. */
  const gone = useRef(new Set<string>())

  useLayoutEffect(() => {
    const before = last.current
    last.current = { view, placing, chooser }
    if (!before || before.view === view) return
    for (const key of gone.current) lifts.drop(key)
    gone.current.clear()
    if (!isSeen(before.view, view, models)) return
    const isOwn = (seat: Seat) => before.placing !== null && before.chooser === seat
    for (const movement of movementsOf(before.view, view, models, isOwn)) {
      running.current.set(movement.key, { ...movement, begun: null })
      lifts.set(movement.key, movement.lift(0))
    }
    if (running.current.size > 0) invalidate()
  }, [view, models, lifts, placing, chooser, invalidate])

  // Before motion/ tells the pieces what changed.
  useFrame(() => {
    if (running.current.size === 0) return
    const now = performance.now()
    for (const [key, movement] of running.current) {
      const begun = movement.begun ?? now
      const part = during(now - begun, movement.start, movement.length)
      if (part < 1) {
        running.current.set(key, { ...movement, begun })
        lifts.set(key, movement.lift(part))
        continue
      }
      if (movement.isLast) {
        lifts.set(key, { isHidden: true })
        gone.current.add(key)
      } else lifts.drop(key)
      running.current.delete(key)
    }
    invalidate()
  }, -3)

  useLayoutEffect(() => {
    const all = running.current
    return () => {
      for (const key of all.keys()) lifts.drop(key)
      all.clear()
    }
  }, [lifts])
}
