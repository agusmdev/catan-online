/**
 * The ships on the 3D board. Only games of Mareas download this: import nothing of it but through
 * `Layer3D.load` of the expansion.
 */
import { box, merge, pillar, shape } from '@/features/board3d/build'
import { Instances, type Item } from '@/features/board3d/Instances'
import { playerMaterial, simpleMaterial } from '@/features/board3d/materials'
import type { Model } from '@/features/board3d/models'
import { THING } from '@/features/board3d/palette'
import { shared } from '@/features/board3d/shared'
import { worldOf } from '@/features/board3d/world'
import type { Ghost3DProps, Layer3DProps, PieceSpot, Scene3D } from '@/features/expansions/parts'
import type { Colour, PublicView } from '@/lib/engine/contract'

/** A plain ship along X, until the carved ones are here. */
const SHIP: Model = {
  isFinished: false,
  parts: [
    {
      geometry: shared(
        merge([
          shape(box(0.46, 0.1, 0.18), THING.plank),
          shape(box(0.6, 0.05, 0.12), THING.trunk, { y: 0.08 }),
          shape(pillar(0.015, 0.02, 0.46, 6), THING.trunk, { y: 0.1 }),
        ])
      ),
      material: simpleMaterial,
      isPlayer: false,
    },
    {
      geometry: shared(shape(box(0.36, 0.28, 0.03), THING.sail, { y: 0.22, z: 0.02 })),
      material: shared(playerMaterial()),
      isPlayer: true,
    },
  ],
}

function shipOn(view: PublicView, edge: number, colour: Colour): Item {
  const { x, z, turn } = worldOf(view.board).edgeSpots[edge]
  return { key: `ship-${edge}`, x, z, turn, colour }
}

function Layer({ view, lifts }: Layer3DProps) {
  if (view.expansion?.type !== 'mareas') return null
  const ships = view.expansion.ships.flatMap((seat, edge) =>
    seat === null ? [] : shipOn(view, edge, view.players[seat].colour)
  )
  return ships.length > 0 && <Instances model={SHIP} items={ships} lifts={lifts} />
}

function Ghost({ view, colour, pale, whole }: Ghost3DProps) {
  const items = (spots: readonly PieceSpot[]) => spots.map(({ id }) => shipOn(view, id, colour))
  return (
    <>
      {pale.length > 0 && <Instances model={SHIP} items={items(pale)} ghost />}
      {whole.length > 0 && <Instances model={SHIP} items={items(whole)} />}
    </>
  )
}

export const scene: Scene3D = { Layer, Ghost }
