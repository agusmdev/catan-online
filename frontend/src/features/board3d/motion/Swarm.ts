import {
  Color,
  DynamicDrawUsage,
  Euler,
  Group,
  InstancedBufferAttribute,
  InstancedMesh,
  Matrix4,
  Quaternion,
  Vector3,
  type Material,
} from 'three'
import type { Colour } from '@/lib/engine/contract'
import type { Model, Models } from '../models'
import { PATTERN, PLAYER } from '../palette'
import { flying, sliced, waving } from './materials'

export interface Pose {
  x: number
  y: number
  z: number
  turn?: number
  lean?: number
  roll?: number
  scale?: number
  tall?: number
  colour?: Colour
  /** Only the part between these two places along X. */
  cut?: readonly [number, number]
}

const MOST = 48
const matrix = new Matrix4()
const place = new Vector3()
const turned = new Quaternion()
const euler = new Euler()
const size = new Vector3()
const paint = new Color()

interface Crowd {
  model: Model
  meshes: InstancedMesh[]
  count: number
}

function materialFor(node: string, material: Material) {
  if (node === 'road') return sliced(material)
  if (node === 'banner') return waving(material)
  return node.startsWith('good_') ? flying(material) : material
}

/** Models in the air. They are put anew for every frame: what nobody puts is not there. */
export class Swarm {
  readonly group = new Group()
  private crowds = new Map<string, Crowd>()

  constructor(private models: Models) {}

  begin() {
    for (const crowd of this.crowds.values()) crowd.count = 0
  }

  private crowdOf(node: string): Crowd | null {
    const model = this.models.get(node)
    const known = this.crowds.get(node)
    if (known && known.model === model) return known
    if (known) this.drop(known)
    if (!model) return null
    const meshes = model.parts.map(({ geometry, material, isPlayer, isOutline = false }) => {
      const own = geometry.clone()
      own.setAttribute('pattern', new InstancedBufferAttribute(new Float32Array(MOST), 1))
      own.setAttribute('cut', new InstancedBufferAttribute(new Float32Array(MOST * 2), 2))
      const mesh = new InstancedMesh(own, materialFor(node, material), MOST)
      mesh.instanceMatrix.setUsage(DynamicDrawUsage)
      mesh.frustumCulled = false
      mesh.receiveShadow = !isOutline
      mesh.renderOrder = isOutline ? 1 : 0
      mesh.userData.isPlayer = isPlayer
      mesh.setColorAt(0, paint.set('#ffffff'))
      mesh.count = 0
      mesh.visible = false
      this.group.add(mesh)
      return mesh
    })
    const crowd = { model, meshes, count: 0 }
    this.crowds.set(node, crowd)
    return crowd
  }

  put(node: string, pose: Pose) {
    const crowd = this.crowdOf(node)
    if (!crowd || crowd.count >= MOST) return
    const { x, y, z, turn = 0, lean = 0, roll = 0, scale = 1, tall = 1, colour } = pose
    const [from, to] = pose.cut ?? [-99, 99]
    turned.setFromEuler(euler.set(lean, turn, roll, 'YXZ'))
    matrix.compose(place.set(x, y, z), turned, size.set(scale, scale * tall, scale))
    const i = crowd.count++
    for (const mesh of crowd.meshes) {
      mesh.setMatrixAt(i, matrix)
      mesh.setColorAt(i, paint.set(mesh.userData.isPlayer && colour ? PLAYER[colour] : '#ffffff'))
      const { pattern, cut } = mesh.geometry.attributes
      pattern.setX(i, colour ? PATTERN[colour] : 0)
      cut.setXY(i, from, to)
    }
  }

  flush() {
    for (const { meshes, count } of this.crowds.values()) {
      for (const mesh of meshes) {
        mesh.visible = count > 0
        mesh.count = count
        if (count === 0) continue
        mesh.instanceMatrix.needsUpdate = true
        if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true
        mesh.geometry.attributes.pattern.needsUpdate = true
        mesh.geometry.attributes.cut.needsUpdate = true
      }
    }
  }

  /** Makes the meshes, so that the first scene does not wait for them. */
  prepare(nodes: readonly string[]) {
    for (const node of nodes) this.crowdOf(node)
  }

  private drop({ meshes }: Crowd) {
    for (const mesh of meshes) {
      mesh.removeFromParent()
      mesh.geometry.dispose()
      mesh.dispose()
    }
  }

  dispose() {
    for (const crowd of this.crowds.values()) this.drop(crowd)
    this.crowds.clear()
  }
}
