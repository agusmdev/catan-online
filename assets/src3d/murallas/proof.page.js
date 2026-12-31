/** Runs in the browser: the pieces of the expansion next to those of the game. proof.ts drives it. */
import * as THREE from 'three'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'
import { GROUND, PLAYERS, hexagon, light, nodes, put, shoot } from '/pieces/proof.page.js'

/** Where things stand, in the axes of the game. README.md of this folder has the same numbers. */
const KEEP = [0, 0.47, 0.055]
const FLOOR = [0, 0.15, 0.055]
export const TRACK = { x: -4.183, y: 0.045, z: -2.415, turn: (-120 * Math.PI) / 180, step: 0.72 }
const SX = Math.sqrt(3) / 2

let outlines
let pick = name => name
window.setup = async low => {
  outlines = { ...(await (await fetch('/outlines.json')).json()), ...(await (await fetch('/outlines-murallas.json')).json()) }
  pick = name => (low && nodes.has(`${name}_low`) ? `${name}_low` : name)
}

const made = new Map()
/** The two lines of the game around a piece (features/board3d/outline.ts), as plain larger blocks: one mesh for each line. */
function linesOf(name, unit) {
  const key = `${name} ${unit}`
  if (made.has(key)) return made.get(key)
  const bit = name === 'road' ? 2 : 1
  const both = [['#160d18', Math.max(1.2 / unit, 0.021), 1], ['#fff6e2', Math.max(2.4 / unit, 0.04), 2]].map(([colour, wide, order]) => {
    const blocks = outlines[name].map(({ front, z: [far, near] }) => {
      const low = Math.min(...front.map(p => p[1]))
      const side = ([ax, ay], [bx, by]) => {
        const long = Math.hypot(bx - ax, by - ay)
        return ay === low && by === low ? null : [(by - ay) / long, (ax - bx) / long]
      }
      // Each corner goes to where its two sides meet once both have moved out.
      const wider = front.map(([px, py], i) => {
        const [p, q] = [side(front.at(i - 1), front[i]), side(front[i], front[(i + 1) % front.length])]
        if (!p || !q) return [px + Math.sign((p ?? q ?? [0])[0]) * wide, py]
        const share = Math.max(0.35, 1 + p[0] * q[0] + p[1] * q[1])
        return [px + ((p[0] + q[0]) / share) * wide, py + ((p[1] + q[1]) / share) * wide]
      })
      const shape = new THREE.Shape(wider.map(([px, py]) => new THREE.Vector2(px, Math.max(py, 0.03 - order * 0.004))))
      return new THREE.ExtrudeGeometry(shape, { depth: near - far + 2 * wide, bevelEnabled: false }).translate(0, 0, far - wide)
    })
    const material = new THREE.MeshBasicMaterial({ color: colour, side: THREE.BackSide, toneMapped: false, stencilWrite: true, stencilFunc: THREE.EqualStencilFunc, stencilRef: 0, stencilFuncMask: bit, stencilWriteMask: bit, stencilZPass: THREE.InvertStencilOp })
    return { geometry: mergeGeometries(blocks), material, order }
  })
  made.set(key, both)
  return both
}

function lines(scene, name, x, z, unit) {
  for (const { geometry, material, order } of linesOf(name, unit)) {
    const mesh = new THREE.Mesh(geometry, material)
    mesh.position.set(x, 0, z)
    mesh.renderOrder = order
    scene.add(mesh)
  }
}

function stand(scene, name, x, z, player, unit, { y = 0, turn = 0 } = {}) {
  put(scene, pick(name), x, z, turn, player)
  const node = scene.children.at(-1)
  node.position.y = y
  if (!outlines[name]) return node
  node.traverse(o => {
    if (o.isMesh) Object.assign(o.material, { stencilWrite: true, stencilRef: name === 'road' ? 2 : 1, stencilWriteMask: name === 'road' ? 2 : 1, stencilZPass: THREE.ReplaceStencilOp })
  })
  if (!turn) lines(scene, name, x, z, unit)
  return node
}

const on = (scene, landmark, x, z, seat = KEEP) => stand(scene, `landmark_${landmark}`, x + seat[0], z + seat[2], undefined, 1, { y: seat[1] })

/** Each column a thing, each row a player. The first two columns are what nothing may be taken for. */
const COLUMNS = [
  ['settlement'], ['city'], ['banner_1'], ['banner_2'], ['banner_3'], ['banner_1_resting'], ['banner_2_resting'], ['banner_3_resting'],
  ['ruin'], ['city', 'wall'], ['city', 'wall', 'works'], ['city', 'fair'], ['city', 'wall', 'watch'], ['ruin', 'works'], ['ruin', 'fair'], ['ruin', 'watch'],
]
const ALL = [[0, 1, 2, 3, 4, 5, 6, 7], [8, 9, 10, 11, 12, 13, 14, 15]]
/**
 * rows: a player and the columns of each. unit: CSS pixels for one unit, as in the game: 29.5 on a phone of
 * 360 px, 66 at 1280 px. tilt: from straight down, 26 on a phone and 46 on a wide window.
 */
window.table = ({ time = 'day', unit = 29.5, ratio = 3, tilt = 26, players = Object.keys(PLAYERS), rows = players.flatMap(player => ALL.map(columns => [player, columns])), wide = 0.86, deep = 1.0 }) => {
  const scene = new THREE.Scene()
  const grounds = Object.values(GROUND)
  const most = Math.max(...rows.map(([, columns]) => columns.length))
  rows.forEach(([player, columns], row) =>
    columns.forEach((column, i) => {
      const [x, z] = [(i - (most - 1) / 2) * wide, (row - (rows.length - 1) / 2) * deep + 0.15]
      const body = new THREE.Mesh(new THREE.BoxGeometry(wide, 0.1, deep), new THREE.MeshStandardMaterial({ color: grounds[(i + row * 2) % 6], roughness: 0.9 }))
      body.position.set(x, -0.05, z - 0.15)
      body.receiveShadow = true
      scene.add(body)
      const [piece, ...more] = COLUMNS[column]
      stand(scene, piece, x, z, player, unit)
      for (const thing of more) thing === 'wall' ? stand(scene, 'wall', x, z, undefined, unit) : on(scene, thing, x, z, piece === 'ruin' ? FLOOR : KEEP)
    }),
  )
  const [w, h] = [most * wide, rows.length * deep]
  light(scene, time, Math.max(w, h) * 0.6)
  const [pw, ph] = [Math.round((w + 0.3) * unit), Math.round((h * Math.cos((tilt * Math.PI) / 180) + 0.5) * unit)]
  return shoot(scene, pw, ph, ratio, w + 0.3, [0, 0, -0.05], tilt)
}

/** All faces of the die, by the turn that README.md gives for each, and one as it lies at 26 px. */
const TURNS = { march: [0, 0], forced_march: [-90, 0], muster: [0, 90], works: [0, -90], fair: [90, 0], watch: [180, 0] }
window.dice = (time, unit = 260, ratio = 1) => {
  const scene = new THREE.Scene()
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(20, 20).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: '#5b3a20', roughness: 0.7 }))
  floor.receiveShadow = true
  scene.add(floor)
  Object.values(TURNS).forEach(([x, z], i) => {
    const node = stand(scene, 'event_die', ((i % 3) - 1) * 0.5 - 0.3, Math.floor(i / 3) * 0.56 - 0.28, undefined, unit, { y: 0.15 })
    node.rotation.set((x * Math.PI) / 180, 0, (z * Math.PI) / 180)
  })
  for (const [i, name] of ['die', 'die_red'].entries()) if (nodes.has(name)) stand(scene, name, 1.0, i * 0.56 - 0.28, undefined, unit, { y: 0.15, turn: 0.3 - i * 0.5 })
  light(scene, time, 1.8)
  return shoot(scene, Math.round(2.2 * unit), Math.round(1.2 * unit), ratio, 2.2, [0.1, 0.1, 0], 30)
}

/** The frame of the sea with the track in its place, and the raid on a day. */
window.track = (time, day, { unit = 60, ratio = 1, tilt = 46, wide = 6.4, at = [-3.6, 0, -2.4] } = {}) => {
  const scene = new THREE.Scene()
  const table = new THREE.Mesh(new THREE.PlaneGeometry(40, 40).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: '#4a2d18', roughness: 0.6 }))
  table.position.y = -0.26
  table.receiveShadow = true
  scene.add(table)
  for (const name of ['sea', 'coast', 'frame_0']) put(scene, pick(name), 0, 0, 0)
  const kinds = ['pasture_a', 'forest_a', 'fields_a', 'mountains_a', 'hills_a', 'desert_a', 'forest_b', 'fields_b', 'pasture_b', 'hills_b', 'mountains_b']
  let n = 0
  for (let row = -2; row <= 2; row++) for (let i = 0; i < 5 - Math.abs(row); i++) put(scene, pick(`terrain_${kinds[n++ % 11]}`), (2 * i - (4 - Math.abs(row))) * SX, row * 1.5, 0)
  // Two harbours of that side, where they can stand nearest to the track.
  for (const [x, z, kind] of [[-1.5 * 2 * SX - 0.375, -2.25 - 0.217, 'any'], [-2.5 * 2 * SX * 0.9, -0.4, 'wool']]) if (nodes.has(`port_${kind}`)) put(scene, pick(`port_${kind}`), x, z, Math.atan2(-SX, -0.5))
  stand(scene, 'raid_track', TRACK.x, TRACK.z, undefined, unit, { y: TRACK.y, turn: TRACK.turn })
  const along = (day - 3) * TRACK.step
  stand(scene, 'raid', TRACK.x + Math.cos(TRACK.turn) * along, TRACK.z - Math.sin(TRACK.turn) * along, undefined, unit, { y: TRACK.y + 0.07 })
  light(scene, time, 6)
  return shoot(scene, Math.round(wide * unit), Math.round(wide * unit * 0.8), ratio, wide, at, tilt)
}

/** A few of them large. */
window.near = (time, rows, unit = 250) => window.table({ time, rows, unit, ratio: 1, tilt: 48, wide: 0.72, deep: 0.92 })
window.raidNear = (time, size = 460) => {
  const scene = new THREE.Scene()
  hexagon(scene, '#5b3a20', 0, 0)
  stand(scene, 'raid', 0, 0, undefined, size)
  light(scene, time, 0.9)
  return shoot(scene, size, size, 1, 0.95, [0, 0.27, 0], 55)
}
window.ready2 = true
