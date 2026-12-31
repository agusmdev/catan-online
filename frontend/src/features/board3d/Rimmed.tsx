import { useEffect, useMemo } from 'react'
import { BufferAttribute, BufferGeometry, Vector3 } from 'three'
import { Instances, type Item } from './Instances'
import type { Lifts } from './lift'
import { rimMaterial } from './materials'
import type { Model } from './models'

interface RimmedProps {
  model: Model | null
  items: readonly Item[]
  lifts?: Lifts
  ghost?: boolean
  /** It has flat walls with sharp corners, where the edge would break open. */
  isAngular?: boolean
}

/**
 * Figures as dark as forest and rock: a pale edge shows their shape on every land. Scene.tsx keeps its
 * width. A pale figure has none.
 */
export function Rimmed({ model, items, lifts, ghost = false, isAngular = false }: RimmedProps) {
  const rim = useMemo(
    () =>
      model && {
        ...model,
        parts: model.parts.map(part => ({
          ...part,
          material: rimMaterial,
          geometry: isAngular ? rounded(part.geometry) : part.geometry,
        })),
      },
    [model, isAngular]
  )
  // Only what was made here: the shape of the model belongs to `Models`.
  useEffect(() => {
    if (isAngular) return () => rim?.parts.forEach(({ geometry }) => geometry.dispose())
  }, [rim, isAngular])
  return (
    <>
      {!ghost && <Instances model={rim} items={items} lifts={lifts} isSign />}
      <Instances model={model} items={items} lifts={lifts} ghost={ghost} />
    </>
  )
}

/** The same shape, with one way out for all walls that meet in a corner. */
function rounded(source: BufferGeometry): BufferGeometry {
  const places = source.getAttribute('position')
  const normals = source.getAttribute('normal')
  const keys = Array.from({ length: places.count }, (_, i) =>
    [places.getX(i), places.getY(i), places.getZ(i)].map(value => value.toFixed(3)).join()
  )
  const ways = new Map<string, Vector3>()
  keys.forEach((key, i) => {
    const way = ways.get(key) ?? new Vector3()
    ways.set(key, way.add(new Vector3().fromBufferAttribute(normals, i)))
  })
  const out = new BufferAttribute(new Float32Array(places.count * 3), 3)
  keys.forEach((key, i) => out.setXYZ(i, ...ways.get(key)!.clone().normalize().toArray()))
  const geometry = new BufferGeometry()
  geometry.setAttribute('position', places)
  geometry.setAttribute('normal', out)
  geometry.setIndex(source.index)
  return geometry
}
