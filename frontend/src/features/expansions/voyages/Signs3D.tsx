import { Fragment, useCallback, useMemo } from 'react'
import { box, merge, shape } from '@/features/board3d/build'
import type { TableCamera } from '@/features/board3d/camera'
import { Faces, type Face } from '@/features/board3d/Faces'
import { Instances, type Item } from '@/features/board3d/Instances'
import { simpleMaterial } from '@/features/board3d/materials'
import type { Model } from '@/features/board3d/models'
import { THING } from '@/features/board3d/palette'
import { drawing, font, picture, sheet, whenReady } from '@/features/board3d/pictures'
import { shared } from '@/features/board3d/shared'
import { tokenStance, usePicture } from '@/features/board3d/Tokens'
import { worldOf, type Spot } from '@/features/board3d/world'
import { pictureUrl } from '@/lib/art'
import { RESOURCE_VALUES, type Board, type Resource } from '@/lib/engine/contract'
import { RESOURCE_OF } from './terrain'

/** What a village wants or a den gives, or how many blooms a grove has: 3 at most. */
type Sign = Resource | 0 | 1 | 2 | 3
const COUNTS = [0, 1, 2, 3] as const
const SIGNS = sheet<Sign>([...RESOURCE_VALUES, ...COUNTS], 4, 256, 256)

const HEIGHT = 0.06
/** A square board in a frame of oak: nobody takes it for a disc with a number to roll. */
const PLAQUE: Model = {
  isFinished: false,
  parts: [
    {
      geometry: shared(
        merge([
          shape(box(0.5, HEIGHT - 0.012, 0.5), THING.oak),
          shape(box(0.42, HEIGHT, 0.42), THING.sail),
        ])
      ),
      material: simpleMaterial,
      isPlayer: false,
    },
  ],
}

const PETALS = 6
function flower(brush: CanvasRenderingContext2D, x: number, y: number, size: number) {
  brush.save()
  brush.translate(x, y)
  brush.lineWidth = size * 0.07
  brush.strokeStyle = THING.ink
  for (let petal = 0; petal < PETALS; petal++) {
    brush.rotate((Math.PI * 2) / PETALS)
    brush.fillStyle = '#c9d4f2'
    brush.beginPath()
    brush.ellipse(0, -size * 0.58, size * 0.27, size * 0.42, 0, 0, Math.PI * 2)
    brush.fill()
    brush.stroke()
  }
  brush.fillStyle = THING.gold
  brush.beginPath()
  brush.arc(0, 0, size * 0.24, 0, Math.PI * 2)
  brush.fill()
  brush.stroke()
  brush.restore()
}

function signs(changed: () => void) {
  const drawings = new Map<Sign, HTMLImageElement>()
  const { texture, redraw } = picture(SIGNS.size, brush => {
    SIGNS.keys.forEach((sign, index) => {
      const [left, top] = SIGNS.corner(index)
      if (typeof sign === 'number') {
        brush.fillStyle = THING.ink
        brush.textAlign = 'center'
        brush.font = font(200)
        brush.fillText(String(sign), left + 78, top + 196)
        flower(brush, left + 186, top + 128, 58)
        return
      }
      const image = drawings.get(sign)
      if (!image) return
      const shape = image.naturalWidth / image.naturalHeight || 1
      const [w, h] = shape > 1 ? [224, 224 / shape] : [224 * shape, 224]
      brush.drawImage(image, left + 128 - w / 2, top + 128 - h / 2, w, h)
    })
  })
  const loaded = RESOURCE_VALUES.map(async resource => {
    drawings.set(resource, await drawing(pictureUrl(`resources/${resource}`)))
  })
  whenReady([document.fonts.load(font(200), '3'), ...loaded], () => {
    redraw()
    changed()
  })
  return texture
}

/** So much smaller is the sign of a den, which lies beside its number. */
const SMALL = 0.52
const BESIDE = { x: 0.47, z: -0.12 }

interface SignsOf {
  plaques: Item[]
  faces: Face[]
}

function signsOf(board: Board): Record<'middle' | 'dens', SignsOf> {
  const { hexSpots } = worldOf(board)
  const all = { middle: { plaques: [], faces: [] }, dens: { plaques: [], faces: [] } } as Record<
    'middle' | 'dens',
    SignsOf
  >
  const add = (group: SignsOf, hex: number, sign: Sign, spot: Spot, scale = 1) => {
    group.plaques.push({ key: `sign-${hex}`, ...spot, scale })
    group.faces.push({ ...spot, cell: SIGNS.cellOf(sign) })
  }
  board.hexes.forEach((content, hex) => {
    const { x, z } = hexSpots[hex]
    if (content.type === 'village') add(all.middle, hex, content.wants, { x, z })
    if (content.type === 'grove') add(all.middle, hex, content.blooms as Sign, { x, z })
    if (content.type === 'den') {
      const spot = { x: x + BESIDE.x, z: z + BESIDE.z }
      add(all.dens, hex, RESOURCE_OF[content.terrain], spot, SMALL)
    }
  })
  return all
}

/** In the middle of a village what it wants, and of a grove its blooms. Beside the number of a den what it gives. */
export function Signs({ board, camera }: { board: Board; camera: TableCamera }) {
  const texture = usePicture(signs)
  const { middle, dens } = useMemo(() => signsOf(board), [board])
  const stance = useCallback(() => tokenStance(camera), [camera])
  return [middle, dens].map(
    ({ plaques, faces }, group) =>
      faces.length > 0 && (
        <Fragment key={group}>
          <Instances model={PLAQUE} items={plaques} stance={stance} />
          <Faces
            {...{ faces, texture, stance }}
            size={group === 0 ? [0.4, 0.4] : [0.4 * SMALL, 0.4 * SMALL]}
            height={(HEIGHT + 0.002) * (group === 0 ? 1 : SMALL)}
          />
        </Fragment>
      )
  )
}
