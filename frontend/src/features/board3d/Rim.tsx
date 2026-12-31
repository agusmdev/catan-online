import { useMemo } from 'react'
import { useFrame } from '@react-three/fiber'
import type { TableCamera } from './camera'
import { Instances, type Item } from './Instances'
import type { Lifts } from './lift'
import { rimMaterial, rimWidth } from './materials'
import type { Model } from './models'
import { HEX_WIDTH } from './world'

/** In CSS pixels, at least, and in the measures of the table when it is close. */
const WIDTH = { pixels: 1.8, units: 0.014 }

interface RimProps {
  model: Model | null
  items: readonly Item[]
  lifts: Lifts
  camera: TableCamera
}

/**
 * A pale edge around a dark figure, such as the robber: forest, rock and deep water are as dark, and
 * it shows its shape on all of them.
 */
export function Rim({ model, items, lifts, camera }: RimProps) {
  const rim = useMemo(
    () =>
      model && {
        ...model,
        parts: model.parts.map(part => ({ ...part, material: rimMaterial })),
      },
    [model]
  )
  useFrame(({ size }) => {
    if (items.length === 0) return
    const width = Math.max(WIDTH.pixels, (camera.toScreen(items[0]).w / HEX_WIDTH) * WIDTH.units)
    rimWidth.value.set((2 * width) / size.width, (2 * width) / size.height)
  })
  return <Instances model={rim} items={items} lifts={lifts} isSign />
}
