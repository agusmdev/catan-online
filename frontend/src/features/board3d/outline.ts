/**
 * The outline of the pieces: a dark line, and a pale one around it. Together they part the colour of a
 * player from every land, by day and by night, also for people who see few colours.
 *
 * It goes around the plain blocks that a piece is made of (outlines.json, which assets/src3d/pieces
 * writes with the models). An expansion adds those of its own pieces with `addOutlines`. Each block is
 * drawn a little larger and from inside, with its corners where its moved sides meet, so no corner is
 * open or frayed.
 */
import {
  AlwaysStencilFunc,
  BackSide,
  BufferAttribute,
  BufferGeometry,
  Color,
  EqualStencilFunc,
  InvertStencilOp,
  MeshBasicMaterial,
  ReplaceStencilOp,
  type Material,
} from 'three'
import { sameMaterial } from './materials'
import outlines from './outlines.json'
import { shared } from './shared'

type Pair = readonly number[]
interface Block {
  /** Convex, counter-clockwise as the player sees it: x and y. */
  front: Pair[]
  /** Its far and its near end. */
  z: Pair
}

/** From the piece outwards. In CSS pixels at least, and in the measures of the table from near. */
const LINES = [
  { colour: '#160d18', pixels: 1.2, units: 0.021 },
  { colour: '#fff6e2', pixels: 2.4, units: 0.04 },
]
/** Above the ground of the corners and sides of a tile, which is not quite flat. */
const FOOT = 0.03

/**
 * No line runs over a piece of its own kind, so a castle is one shape and not a heap of blocks. A road
 * and a house have different bits: the line of the house shows on the road that leads to it.
 */
export const BIT = { house: 1, road: 2, rider: 4, crew: 8 }

const known = new Map<string, { blocks: Block[]; bit: number }>()
/** Before the first model of these nodes is asked for. */
export function addOutlines(blocks: Record<string, Block[]>, bits: Record<string, number>) {
  for (const [node, bit] of Object.entries(bits)) known.set(node, { blocks: blocks[node], bit })
}
addOutlines(outlines, { settlement: BIT.house, city: BIT.house, road: BIT.road })

export const isOutlined = (node: string) => known.has(node)
function outlineFor(node: string) {
  const found = known.get(node)
  if (!found) throw new Error(`${node} has no outline`)
  return found
}

/** The material of the piece itself. It says where the outline must not go. */
export function outlined(source: Material, node: string): Material {
  const material = sameMaterial(source)
  material.stencilWrite = true
  material.stencilFunc = AlwaysStencilFunc
  material.stencilRef = material.stencilWriteMask = outlineFor(node).bit
  material.stencilZPass = ReplaceStencilOp
  return material
}

/** Height of one CSS pixel at a distance of 1, before the lens. Scene.tsx sets it for each frame. */
export const outlinePixel = { value: 0.002 }

function lineMaterial(bit: number) {
  const material = new MeshBasicMaterial({ side: BackSide, vertexColors: true, toneMapped: false })
  material.stencilWrite = true
  material.stencilFunc = EqualStencilFunc
  material.stencilRef = 0
  material.stencilFuncMask = material.stencilWriteMask = bit
  // The dark line comes first and keeps its place from the pale one.
  material.stencilZPass = InvertStencilOp
  material.onBeforeCompile = shader => {
    shader.uniforms.uPixel = outlinePixel
    shader.vertexShader =
      'uniform float uPixel;\nattribute vec3 away;\nattribute vec2 wide;\n' +
      shader.vertexShader.replace(
        '#include <begin_vertex>',
        `#include <begin_vertex>
        float far = -(modelViewMatrix * instanceMatrix * vec4(position, 1.0)).z;
        transformed += away * max(wide.x * uPixel * far / projectionMatrix[1][1], wide.y);`
      )
  }
  material.customProgramCacheKey = () => 'outline'
  return shared(material)
}
const materials = new Map(Object.values(BIT).map(bit => [bit, lineMaterial(bit)]))

/** Where a corner goes when both sides that meet there move out by 1. The foot stays on the ground. */
function cornersOut(front: Pair[]): Pair[] {
  const lowest = Math.min(...front.map(([, y]) => y))
  const sides = front.map(([x, y], i) => {
    const [toX, toY] = front[(i + 1) % front.length]
    if (y === lowest && toY === lowest) return null
    const long = Math.hypot(toX - x, toY - y)
    return [(toY - y) / long, (x - toX) / long]
  })
  return front.map((_, i) => {
    const before = sides.at(i - 1)
    const after = sides[i]
    if (!before || !after) return [Math.sign((before ?? after)![0]), 0]
    const [x, y] = [before[0] + after[0], before[1] + after[1]]
    const share = 1 + before[0] * after[0] + before[1] * after[1]
    return [x / share, y / share]
  })
}

function geometryOf(blocks: Block[]): BufferGeometry {
  const place: number[] = []
  const away: number[] = []
  const wide: number[] = []
  const colours: number[] = []
  const index: number[] = []
  LINES.forEach(({ colour, pixels, units }, line) => {
    const { r, g, b } = new Color(colour)
    for (const { front, z } of blocks) {
      const out = cornersOut(front)
      const count = front.length
      const first = place.length / 3
      z.forEach((depth, end) =>
        front.forEach(([x, y], i) => {
          // The dark line lies a little higher, so that both show on the ground.
          place.push(x, Math.max(y, FOOT - line * 0.004), depth)
          away.push(out[i][0], out[i][1], end ? 1 : -1)
          wide.push(pixels, units)
          colours.push(r, g, b)
        })
      )
      const [far, near] = [first, first + count]
      for (let i = 0; i < count; i++) {
        const next = (i + 1) % count
        index.push(far + i, near + next, near + i, far + i, far + next, near + next)
        if (i < 2) continue
        index.push(near, near + i - 1, near + i, far, far + i, far + i - 1)
      }
    }
  })
  const geometry = new BufferGeometry()
  const set = (name: string, values: number[], size: number) =>
    geometry.setAttribute(name, new BufferAttribute(new Float32Array(values), size))
  set('position', place, 3)
  set('away', away, 3)
  set('wide', wide, 2)
  set('color', colours, 3)
  geometry.setIndex(index)
  return shared(geometry)
}

const parts = new Map<string, { geometry: BufferGeometry; material: Material }>()

/** The lines around a piece, to be drawn after it. */
export function outlineOf(node: string) {
  const old = parts.get(node)
  if (old) return old
  const { blocks, bit } = outlineFor(node)
  const made = { geometry: geometryOf(blocks), material: materials.get(bit)! }
  parts.set(node, made)
  return made
}
