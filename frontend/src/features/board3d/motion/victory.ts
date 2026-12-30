import { Vector3 } from 'three'
import type { Seat } from '@/lib/engine/contract'
import type { Movement } from './acts'
import type { Brush } from './Brush'
import { clamp, drop, during, easeInOut, easeOut, hill, mix, scatter } from './ease'
import { TIME } from './story'

const DEGREE = Math.PI / 180

/**
 * The great moment: the hall grows darker, the eye goes down to the towns of the winner and walks
 * around them, and over each one a banner is planted in a pool of light.
 */
export function victory(brush: Brush, winner: Seat): Movement {
  const { buildings, players } = brush.view
  const { colour } = players[winner]
  const { map, cornerSpots } = brush.world
  const towns = map.corners.flatMap(({ corner }) => {
    const building = buildings[corner]
    return building?.seat === winner
      ? [{ ...cornerSpots[corner], piece: building.piece, corner }]
      : []
  })
  const middle = (axis: 'x' | 'z') =>
    towns.length ? towns.reduce((sum, town) => sum + town[axis], 0) / towns.length : 0
  const centre = new Vector3(middle('x'), 0.15, middle('z'))
  const reach = Math.max(1.2, ...towns.map(({ x, z }) => Math.hypot(x - centre.x, z - centre.z)))
  const { width, height } = brush.camera.lens()
  // All towns stay in the picture, also on a narrow phone.
  const distance = brush.camera.distanceFor(reach * 2 + 1.1) * (width < height ? 1 : 1.12)
  // From the middle of the island outwards, so that the eye never turns its back on it.
  const order = [...towns].sort((a, b) => a.x - b.x)
  const LENGTH = TIME.victory
  const LAST = LENGTH - 750

  return {
    length: LENGTH,
    draw(ms) {
      const inside = easeInOut(during(ms, 0, 1500)) * (1 - easeInOut(during(ms, LAST, 750)))
      brush.dim(mix(1, brush.isNight ? 0.72 : 0.55, inside))
      // The candles of the hall seem to stand around these towns alone.
      brush.light({ x: centre.x, y: 1.9, z: centre.z + 0.7 }, 9 * inside, 3.4 + reach, '#ffb866')
      brush.film = {
        at: centre,
        distance,
        tilt: mix(48, 36, easeInOut(during(ms, 300, 3200))) * DEGREE,
        yaw: mix(-26, 30, during(ms, 0, LENGTH)) * DEGREE,
        weight: inside,
      }
      order.forEach(({ x, z, piece, corner }, index) => {
        const start = 850 + index * 170
        const own = ms - start
        const isCity = piece === 'city'
        const light = easeOut(during(own, -200, 700)) * (1 - during(ms, LAST, 600))
        const breath = 1 + Math.sin(ms * 0.004 + index * 1.7) * 0.07
        brush.patch(x, 0.03, z, isCity ? 1.05 : 0.85, '#ff9f3a', 0.3 * light * breath, true)
        brush.puff(x, 0.25, z, isCity ? 1.5 : 1.15, '#ff9f3a', 0.13 * light * breath, true)
        if (own < 0) return
        // Planted behind the houses with one blow.
        const t = during(own, 0, 420)
        const fall = drop(t, 0.8, 0.03)
        const y = t < 0.8 ? fall * 1.1 : fall
        const away = easeInOut(during(ms, LAST + 100, 550))
        brush.put('banner', {
          x: x - (isCity ? 0.27 : 0.21),
          y: y - away * 1.1,
          z: z - (isCity ? 0.14 : 0.2),
          turn: 0.2 + Math.sin(ms * 0.0016 + corner) * 0.1,
          scale: isCity ? 1.12 : 0.95,
          colour,
        })
        const hit = hill(during(own, 330, 260))
        brush.lift(`corner-${corner}`, { y: hit * 0.05, tall: 1 - hit * 0.05 })
      })
      if (!brush.isFull) return
      // Sparks of the candles rise through the light.
      for (let i = 0; i < 46; i++) {
        const town = order[i % Math.max(1, order.length)]
        if (!town) break
        const life = ((ms - 1100) / 2600 + scatter(i)) % 1
        if (ms < 1100 || life < 0) continue
        const shown = clamp((ms - 1100) / 700) * (1 - during(ms, LAST, 500))
        const sway = Math.sin(ms * 0.0013 + i) * 0.09
        brush.puff(
          town.x + (scatter(i + 50) - 0.5) * 1.1 + sway,
          0.1 + life * 1.5,
          town.z + (scatter(i + 90) - 0.5) * 0.9,
          0.035 + 0.03 * scatter(i + 7),
          '#ffd98a',
          0.9 * hill(life) * shown,
          true
        )
      }
    },
  }
}
