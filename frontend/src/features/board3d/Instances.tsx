import { useContext, useLayoutEffect, useMemo, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import {
  Color,
  DynamicDrawUsage,
  Euler,
  InstancedBufferAttribute,
  InstancedMesh,
  Matrix4,
  Quaternion,
  Vector3,
  type BufferGeometry,
} from 'three'
import type { Colour } from '@/lib/engine/contract'
import type { Lifts } from './lift'
import { ghostOf } from './materials'
import { PaceContext } from './pace'
import type { Model } from './models'
import { throwShadow } from './shadows'
import { PATTERN, PLAYER } from './palette'
import type { Spot } from './world'

export interface Item extends Spot {
  /** The name of the piece, for `Lifts`. */
  key: string
  y?: number
  turn?: number
  scale?: number
  /** See `Stance.push`. */
  out?: Spot
  colour?: Colour
  /** Darkens or lights everything of it. */
  shade?: number
  /** Of a land: which places of `Scene3D.clearings` are taken, a bit for each. */
  cleared?: number
}

interface InstancesProps {
  model: Model | null
  items: readonly Item[]
  lifts?: Lifts
  /** Pale and without shadow: where it may go. */
  ghost?: boolean
  /** Lies on the table and throws no shadow. */
  isSign?: boolean
  /** How all of them stand now, when that follows the camera: read before each frame. */
  stance?: () => Stance
}

export interface Stance {
  y: number
  z?: number
  lean: number
  scale: number
  /** How far each one goes on its own way `out`. */
  push?: number
}
const UPRIGHT: Stance = { y: 0, lean: 0, scale: 1 }

const matrix = new Matrix4()
const position = new Vector3()
const rotation = new Quaternion()
const euler = new Euler()
const size = new Vector3()
const paint = new Color()

/** The same model many times, with one draw call for each of its materials. */
export function Instances({
  model,
  items,
  lifts,
  ghost = false,
  isSign = false,
  stance,
}: InstancesProps) {
  const invalidate = useThree(state => state.invalidate)
  const get = useThree(state => state.get)
  const pace = useContext(PaceContext)
  // Grows in steps, so that one piece more seldom needs a new mesh.
  const room = Math.ceil(Math.max(1, items.length) / 24) * 24

  const meshes = useMemo(
    () =>
      // A pale piece has no outline: with one it looks like a piece that somebody has built.
      (model?.parts ?? [])
        .filter(part => !ghost || !part.isOutline)
        .map(({ geometry, material, isPlayer, isOutline = false, depth }) => {
          const mesh = new InstancedMesh(
            withPattern(geometry, room),
            ghost ? ghostOf(material) : material,
            room
          )
          mesh.instanceMatrix.setUsage(DynamicDrawUsage)
          mesh.frustumCulled = false // The camera nearly always sees some of them.
          mesh.receiveShadow = !ghost && !isSign && !isOutline
          if (mesh.receiveShadow) throwShadow(mesh)
          if (depth) mesh.customDepthMaterial = depth
          mesh.renderOrder = isOutline ? 1 : 0
          mesh.userData.isPlayer = isPlayer
          return mesh
        }),
    [model, room, ghost, isSign]
  )
  useLayoutEffect(
    () => () =>
      meshes.forEach(mesh => {
        mesh.dispose()
        mesh.geometry.dispose()
      }),
    [meshes]
  )

  useLayoutEffect(() => pace.prepare(get()), [pace, get, meshes])

  const shown = useRef(items)
  useLayoutEffect(() => {
    shown.current = items
    place(meshes, items, stance?.(), lifts)
    dress(meshes, items, lifts)
    get().gl.shadowMap.needsUpdate = true
    invalidate()
  }, [meshes, items, lifts, stance, get, invalidate])

  const last = useRef(UPRIGHT)
  useFrame(({ gl }) => {
    const now = stance?.() ?? UPRIGHT
    const isLifted = !!lifts && shown.current.some(({ key }) => lifts.touched.has(key))
    const { y, lean, scale } = last.current
    if (!isLifted && now.lean === lean && now.scale === scale && now.y === y) return
    last.current = now
    place(meshes, shown.current, now, lifts)
    if (isLifted) dress(meshes, shown.current, lifts)
    gl.shadowMap.needsUpdate = true
  })

  return meshes.map((mesh, index) => <primitive key={index} object={mesh} dispose={null} />)
}

/** The geometry of the model with numbers of its own for each instance. */
function withPattern(source: BufferGeometry, room: number): BufferGeometry {
  const own = source.clone()
  own.setAttribute('pattern', new InstancedBufferAttribute(new Float32Array(room), 1))
  if (own.hasAttribute('loose')) {
    own.setAttribute('cleared', new InstancedBufferAttribute(new Float32Array(room), 1))
  }
  return own
}

/** What is hidden is not drawn at all: another model stands in its place, as heavy as this one. */
const seen = (items: readonly Item[], lifts?: Lifts) =>
  lifts ? items.filter(({ key }) => !lifts.now.get(key)?.isHidden) : items

function place(meshes: InstancedMesh[], all: readonly Item[], stance = UPRIGHT, lifts?: Lifts) {
  const items = seen(all, lifts)
  items.forEach((item, index) => {
    const { x, z, y = 0, turn = 0, scale = 1, out, key } = item
    const push = stance.push ?? 0
    const lift = lifts?.now.get(key)
    const { x: dx = 0, y: dy = 0, z: dz = 0, lean = 0, roll = 0, tall = 1 } = lift ?? {}
    position.set(
      x + dx + (out?.x ?? 0) * push,
      y + dy + stance.y,
      z + dz + (stance.z ?? 0) + (out?.z ?? 0) * push
    )
    // It leans and rolls the way it looks, wherever it is turned.
    euler.set(stance.lean + lean, turn + (lift?.turn ?? 0), roll, 'YXZ')
    rotation.setFromEuler(euler)
    size.setScalar(scale * stance.scale * (lift?.scale ?? 1))
    size.y *= tall
    matrix.compose(position, rotation, size)
    meshes.forEach(mesh => mesh.setMatrixAt(index, matrix))
  })
  meshes.forEach(mesh => {
    mesh.count = items.length
    mesh.instanceMatrix.needsUpdate = true
  })
}

function dress(meshes: InstancedMesh[], all: readonly Item[], lifts?: Lifts) {
  const items = seen(all, lifts)
  for (const mesh of meshes) {
    const pattern = mesh.geometry.getAttribute('pattern')
    const cleared = mesh.geometry.getAttribute('cleared')
    items.forEach(({ key, colour, shade: own = 1, cleared: places = 0 }, index) => {
      const shade = lifts?.now.get(key)?.shade ?? own
      const isPainted = mesh.userData.isPlayer && colour
      paint.set(isPainted ? PLAYER[colour] : '#ffffff').multiplyScalar(shade)
      mesh.setColorAt(index, paint)
      if (colour) pattern.setX(index, PATTERN[colour])
      if (cleared) cleared.setX(index, places)
    })
    pattern.needsUpdate = true
    if (cleared) cleared.needsUpdate = true
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true
  }
}
