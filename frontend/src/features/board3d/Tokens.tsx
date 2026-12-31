import { useCallback, useEffect, useMemo } from 'react'
import { useThree } from '@react-three/fiber'
import type { MeshStandardMaterial } from 'three'
import type { Board, Hex } from '@/lib/engine/contract'
import type { TableCamera } from './camera'
import { tokenKind } from './dice/numbers'
import { Faces, type Face } from './Faces'
import { Instances, type Item, type Stance } from './Instances'
import type { Lifts } from './lift'
import type { Model, Models } from './models'
import { NUMBERS, numberTexture, SIGNS, signTexture } from './pictures'
import { SAIL, worldOf } from './world'

/**
 * What has to be read: the numbers of the hexes and the sails of the harbours. They lean towards the
 * eye from every view, and grow a little when the island is small on the screen.
 */

/** How much of the way to the eye they lean. All of it would look like a road sign. */
const LEAN = 0.72
/** Radius of a token. */
const RADIUS = 0.27
/** Width of a hexagon in CSS pixels below which they have their largest size, and above which none. */
const SMALL = { token: { below: 78, above: 120 }, sail: { below: 78, above: 240 } }
/** The canvas of a sail is dark by candle light, and its writing is ink: by night it glows a little. */
const SAIL_GLOW = { colour: '#ffd9a0', strength: 0.75 }

function growth(camera: TableCamera, most: number, small: { below: number; above: number }) {
  const { w } = camera.atRest.toScreen({ x: 0, z: 0 })
  const far = Math.min(1, Math.max(0, (small.above - w) / (small.above - small.below)))
  return 1 + (most - 1) * far
}

/** How a token stands, and any other disc of its size with something to read. */
export function tokenStance(camera: TableCamera): Stance {
  const lean = (Math.PI / 2 - camera.atRest.lens().tilt) * LEAN
  const scale = growth(camera, 1.15, SMALL.token)
  return { lean, scale, y: Math.sin(lean) * RADIUS * scale }
}

interface TokensProps {
  board: Board
  robber: Hex | null
  models: Models
  camera: TableCamera
  /** While the robber comes or goes, a number gets darker or lighter. */
  lifts: Lifts
}

export function Tokens({ board, robber, models, camera, lifts }: TokensProps) {
  const texture = usePicture(numberTexture)
  const { discs, faces } = useMemo(() => {
    const discs: [Item[], Item[]] = [[], []]
    const faces: Face[] = []
    const { hexSpots } = worldOf(board)
    board.hexes.forEach((content, hex) => {
      if (!('number' in content)) return
      const spot = hexSpots[hex]
      discs[tokenKind(content.number, hex)].push({
        key: `token-${hex}`,
        ...spot,
        shade: hex === robber ? 0.7 : 1,
      })
      faces.push({ ...spot, cell: NUMBERS.cellOf(content.number) })
    })
    return { discs, faces }
  }, [board, robber])
  const stance = useCallback(() => tokenStance(camera), [camera])
  return (
    <>
      <Instances model={models.get('token')} items={discs[0]} {...{ stance, lifts }} />
      <Instances model={models.get('token_b')} items={discs[1]} {...{ stance, lifts }} />
      <Faces faces={faces} texture={texture} size={[0.48, 0.48]} height={0.0625} stance={stance} />
    </>
  )
}

interface SailsProps {
  board: Board
  models: Models
  camera: TableCamera
  isNight: boolean
}

/** The same model, whose own picture gives light. */
function glowing(model: Model): Model {
  return {
    ...model,
    parts: model.parts.map(part => {
      const material = part.material.clone() as MeshStandardMaterial
      material.emissive.set(SAIL_GLOW.colour)
      material.emissiveMap = material.map
      material.emissiveIntensity = SAIL_GLOW.strength
      return { ...part, material }
    }),
  }
}

/** What each harbour takes, on its sail: 3:1, or 2:1 and its resource. */
export function Sails({ board, models, camera, isNight }: SailsProps) {
  const canvas = models.get('port_sign')
  // Our own simple sail has no picture: it would glow like a lamp.
  const lit = useMemo(
    () => (canvas?.isFinished && isNight ? glowing(canvas) : null),
    [canvas, isNight]
  )
  useEffect(() => () => lit?.parts.forEach(({ material }) => material.dispose()), [lit])
  const texture = usePicture(signTexture)
  const { items, faces } = useMemo(() => {
    const { harbourSpot, sailOut } = worldOf(board)
    const spots = board.ports.map(port => ({
      port,
      ...harbourSpot(port.edge),
      out: sailOut(port.edge),
    }))
    return {
      items: spots.map(
        ({ port, ...spot }): Item => ({
          key: `sail-${port.edge}`,
          ...spot,
        })
      ),
      faces: spots.map(({ port, ...spot }): Face => {
        return { ...spot, cell: SIGNS.cellOf(port.type === 'any' ? 'any' : port.resource) }
      }),
    }
  }, [board])
  const sail = useCallback((): Stance => {
    const scale = growth(camera, SAIL.grows, SMALL.sail)
    // Leant back as the model asks, and more when the eye is high.
    const back = Math.max(0.5, camera.atRest.lens().tilt - 0.45)
    return { lean: -back, scale, y: SAIL.up, z: SAIL.ahead, push: scale - 1 }
  }, [camera])
  // A face lies on its thing, and the sail stands: a quarter of a turn between them.
  const writing = useCallback((): Stance => {
    const now = sail()
    return { ...now, lean: Math.PI / 2 + now.lean }
  }, [sail])
  return (
    <>
      <Instances model={lit ?? canvas} items={items} stance={sail} />
      <Faces
        faces={faces}
        texture={texture}
        size={[SAIL.width, SAIL.height]}
        height={SAIL.front}
        stance={writing}
      />
    </>
  )
}

/** A picture that is drawn again when its fonts and drawings have arrived. */
export function usePicture(make: typeof numberTexture) {
  const invalidate = useThree(state => state.invalidate)
  const texture = useMemo(() => make(invalidate), [make, invalidate])
  useEffect(() => () => texture.dispose(), [texture])
  return texture
}
