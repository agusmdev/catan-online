/** Runs in the browser: puts models on a board and takes pictures. look.ts drives it. */
import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { CAMERA, lightHall } from './hall-light.js'

const PLAYERS = { blue: '#1450e0', orange: '#ff8f00', red: '#c60b26', white: '#ffffff' }
const GROUND = { forest: '#3f6a3a', hills: '#a55c38', pasture: '#8fae4e', fields: '#d8a942', mountains: '#7d818d', desert: '#dcbc82' }
// The fixed board of the rules: rows from the back to the front.
const TERRAINS = 'mountains pasture forest fields hills pasture hills fields forest desert forest mountains forest mountains fields pasture hills fields pasture'.split(' ')
const PORTS = { 0: 'any', 3: 'wool', 17: 'any', 18: 'ore', 38: 'any', 49: 'wheat', 61: 'brick', 66: 'any', 69: 'wood' } // R-FIX-3

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true })
document.body.append(renderer.domElement)
const nodes = new Map() // name: object with its meshes
let board
let waves
const hall = {} // light: numbers. day, night: { environment, room }

export async function start(boardJson, folder) {
  board = boardJson
  hall.light = await (await fetch(`${folder}/hall_light.json`)).json()
  waves = await new THREE.TextureLoader().loadAsync(`${folder}/water_normal.webp`)
  waves.wrapS = waves.wrapT = THREE.RepeatWrapping
  waves.channel = 1
  for (const time of ['day', 'night']) {
    const { environment, room } = hall.light[time]
    hall[time] = { environment: await new HDRLoader().loadAsync(`${folder}/${environment.file}`), room: await new THREE.TextureLoader().loadAsync(`${folder}/${room}`) }
    hall[time].room.flipY = false
    hall[time].room.colorSpace = THREE.SRGBColorSpace
  }
}

/** Light a scene as the game does. */
const light = (scene, time, more) => lightHall(THREE, renderer, scene, time, { data: hall.light, environment: hall[time].environment, ...more })

/** The file of the low level has one version of each node, so there `x_low` is simply `x`. */
export async function load(files, low) {
  const mine = new Map() // of these files only
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
  for (const url of files) {
    const { scene } = await loader.loadAsync(url)
    for (const node of [...scene.children]) {
      const name = low ? node.name.replace(/_low$/, '') : node.name
      nodes.set(name, node)
      mine.set(name, node)
    }
  }
  return [...mine].map(([name, node]) => {
    const box = new THREE.Box3().setFromObject(node)
    let triangles = 0
    node.traverse(o => (triangles += o.isMesh ? o.geometry.index.count / 3 : 0))
    return { name, triangles, size: box.getSize(new THREE.Vector3()).toArray() }
  })
}

function copy(name, colour) {
  const node = nodes.get(name).clone()
  node.traverse(o => {
    if (!o.isMesh) return
    o.castShadow = o.receiveShadow = true
    if (o.material.name === 'player' && colour) {
      o.material = o.material.clone()
      o.material.color.set(PLAYERS[colour])
    }
  })
  return node
}

const PROPS = /^(candle|tankard|map|dicecup|coins|nuts|chairs)(_low)?$/
/** Shown as it is, without light or shadow. */
function plainly(holder, look) {
  holder.traverse(o => {
    if (!o.isMesh) return
    o.material = new THREE.MeshBasicMaterial({ toneMapped: false, ...look })
    o.castShadow = o.receiveShadow = false
  })
}
const plain = (colour, rough = 0.85) => new THREE.MeshStandardMaterial({ color: colour, roughness: rough })
/** What another family still has to make: a plain body of the right size. */
function standIn(name, colour) {
  const at = (geometry, y, paint) => {
    const mesh = new THREE.Mesh(geometry, plain(paint))
    mesh.position.y = y
    mesh.castShadow = mesh.receiveShadow = true
    return mesh
  }
  const terrain = /^terrain_(\w+?)_/.exec(name)
  if (terrain) return at(new THREE.CylinderGeometry(0.97, 0.96, 0.14, 6), -0.07, GROUND[terrain[1]])
  if (name === 'token') return at(new THREE.CylinderGeometry(0.26, 0.27, 0.06, 32), 0.03, '#e6d3a5')
  if (name === 'road') return at(new THREE.BoxGeometry(0.6, 0.11, 0.13), 0.055, PLAYERS[colour])
  if (name === 'settlement') return at(new THREE.BoxGeometry(0.26, 0.24, 0.26), 0.12, PLAYERS[colour])
  if (name === 'city') return at(new THREE.BoxGeometry(0.4, 0.4, 0.3), 0.2, PLAYERS[colour])
  if (name === 'robber') return at(new THREE.CapsuleGeometry(0.11, 0.36, 4, 12), 0.29, '#2c2630')
  return null
}

function put(scene, name, x, z, { y = 0, turn = 0, colour } = {}) {
  const node = nodes.has(name) ? copy(name, colour) : standIn(name, colour)
  if (!node) return
  const holder = new THREE.Group()
  holder.add(node)
  holder.position.set(x, y, z)
  holder.rotation.y = turn
  scene.add(holder)
  return holder
}

const SX = Math.sqrt(3) / 2
const spot = ({ x, y }) => [(x - 5) * SX, (y - 8) / 2]

/** The family `murallas` in its places: assets/src3d/murallas/README.md. */
const EXPANSION = /^(banner_|wall$|ruin$|landmark_|raid(_track)?$|event_die)/
function expansion(scene) {
  if (!nodes.has('banner_1')) return
  const at = corner => spot(board.corners[corner])
  const on = (name, corner, { y = 0, z = 0, colour } = {}) => put(scene, name, at(corner)[0], at(corner)[1] + z, { y, colour })
  const KEEP = { y: 0.47, z: 0.055 }
  const FLOOR = { y: 0.15, z: 0.055 }
  for (const city of [19, 24]) on('wall', city)
  on('landmark_works', 19, KEEP)
  on('landmark_fair', 29, KEEP)
  on('landmark_watch', 31, KEEP)
  for (const [corner, colour] of [[26, 'red'], [42, 'white'], [10, 'orange']]) on('ruin', corner, { colour })
  on('landmark_fair', 26, FLOOR)
  const companies = [[21, 'banner_1', 'blue'], [33, 'banner_2', 'red'], [36, 'banner_3', 'white'], [16, 'banner_3', 'orange'], [38, 'banner_1_resting', 'orange'], [28, 'banner_2_resting', 'blue'], [47, 'banner_3_resting', 'red']]
  for (const [corner, name, colour] of companies) on(name, corner, { colour })
  const turn = (-120 * Math.PI) / 180
  put(scene, 'raid_track', -4.183, -2.415, { y: 0.045, turn })
  put(scene, 'raid', -4.183 + Math.cos(turn) * 0.72, -2.415 - Math.sin(turn) * 0.72, { y: 0.115 })
  put(scene, 'event_die', 4.4, 4.75, { y: 0, turn: 0.2 })
}

/** The whole board. Everything that has no place in the game stands in the sea in front. */
function game(low, time) {
  const scene = new THREE.Scene()
  const middle = edge => {
    const [a, b] = board.edges[edge].corners.map(c => spot(board.corners[c]))
    return [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, Math.atan2(-(b[1] - a[1]), b[0] - a[0])]
  }
  const seen = {}
  board.hexes.forEach((hex, i) => {
    const [x, z] = spot(hex)
    const kind = TERRAINS[i]
    seen[kind] = (seen[kind] ?? 0) + 1
    const variant = seen[kind] % 2 || !nodes.has(`terrain_${kind}_b`) ? 'a' : 'b'
    put(scene, `terrain_${kind}_${variant}`, x, z)
    if (kind === 'desert') put(scene, 'robber', x - 0.42, z)
    else put(scene, 'token', x, z, { y: 0.01 })
  })
  const corners = { settlement: { 8: 'blue', 35: 'red', 13: 'orange', 44: 'white', 40: 'blue' }, city: { 19: 'red', 29: 'white', 24: 'blue', 31: 'orange' } }
  for (const [name, places] of Object.entries(corners)) for (const [c, colour] of Object.entries(places)) put(scene, name, ...spot(board.corners[c]), { colour })
  for (const [corner, colour] of [[8, 'blue'], [35, 'red'], [13, 'orange'], [44, 'white'], [19, 'red'], [29, 'white'], [24, 'blue'], [31, 'orange']])
    for (const edge of board.corners[corner].edges.slice(0, 2)) {
      const [x, z, turn] = middle(edge)
      put(scene, 'road', x, z, { turn, colour })
    }
  for (const [edge, kind] of Object.entries(PORTS)) {
    const [x, z] = middle(edge)
    const [hx, hz] = spot(board.hexes[board.edges[edge].hexes[0]])
    // Out to sea by half the way to the middle of the sea hexagon. +Z of a harbour looks out to sea.
    const [px, pz, turn] = [x + (x - hx) / 2, z + (z - hz) / 2, Math.atan2(x - hx, z - hz)]
    put(scene, `port_${kind}`, px, pz, { turn })
    // The sail hangs on the mast, 0.15 further out and 0.50 high, and always looks to the player.
    if (nodes.has('port_sign')) put(scene, 'port_sign', px + Math.sin(turn) * 0.15, pz + Math.cos(turn) * 0.15, { y: 0.5 }).rotation.x = -0.5
  }
  if (nodes.has('table')) put(scene, 'table', 0, 0)
  else {
    const table = new THREE.Mesh(new THREE.PlaneGeometry(40, 40).rotateX(-Math.PI / 2), plain('#4a2d18', 0.6))
    table.position.y = -0.26
    table.receiveShadow = true
    scene.add(table)
  }
  // The room has a picture of its own, painted with its light. The rest of the hall stands in place.
  if (nodes.has('hall') && !low) plainly(put(scene, 'hall', 0, 0), { map: hall[time].room })
  if (nodes.has('flame') && time === 'night') plainly(put(scene, 'flame', 0, 0), { color: '#ffd890' })
  for (const n of nodes.keys()) if (PROPS.test(n) && !n.endsWith('_low')) put(scene, n, 0, 0)
  if (nodes.has('sea')) put(scene, 'sea', 0, 0)
  else {
    const sea = new THREE.Mesh(new THREE.CylinderGeometry(5.6, 5.6, 0.08, 6).rotateY(Math.PI / 6), plain('#1d4468', 0.3))
    sea.position.y = -0.15
    sea.receiveShadow = true
    scene.add(sea)
  }
  for (const n of nodes.keys()) if (/^(frame_|coast)/.test(n) && !n.endsWith('_low')) put(scene, n, 0, 0)
  if (nodes.has('die')) for (const [x, turn] of [[-0.3, 0.4], [0.25, -0.7]]) put(scene, x > 0 && nodes.has('die_red') ? 'die_red' : 'die', x + 3.6, 4.6, { y: 0, turn })
  expansion(scene)
  const others = [...nodes.keys()].filter(n => !EXPANSION.test(n)).filter(n => !/^(terrain_|token|road|settlement|city|robber|port_|table|hall|sea|coast|frame_|die|flame|candle|tankard|map|dicecup|coins|nuts|chairs|tile_|wharf|voyager|crew_marker|cargo_|raider)/.test(n))
  others.forEach((name, i) => {
    put(scene, name, (i - (others.length - 1) / 2) * 0.7, 4.75, { y: -0.11 })
    for (const hex of [3, 9, 15]) put(scene, name, spot(board.hexes[hex])[0] + 0.42 + i * 0.3, spot(board.hexes[hex])[1] + 0.1)
  })
  return scene
}

// ---- a board of Mareas: assets/src3d/mareas/README.md has these numbers for the code of the game

/** Rows of the frame. ~ sea, a letter for a terrain, G fair, ? fog, C corsair, I and i lighthouse lit and dark, X lair, x its ruin. */
const CHARTS = {
  small: '~PF~i GWM~~? HMCWH~? ~MGDP~~? WHPF~X~ MW~x~? ~I~~G',
  large: '~PFW~~H HWMPF~?W FPWHMC~~F ~MFDPHF~IG WHPFM~~X? MWHPW~~P ~i~~xMG',
}
const LETTERS = { F: 'forest', H: 'hills', P: 'pasture', W: 'fields', M: 'mountains', D: 'desert', G: 'fair' }
const WATER = -0.1
const BEACHED = -0.035
export const WIDER = { small: 1.48, large: 1.8 }
/** How far the things on the table move away from a longer rim. */
const ASIDE = {
  small: { candle: [1.2, -0.4], flame: [1.2, -0.4], coins: [0.5, 0.2], map: [-0.7, -0.2], nuts: [-3.0, 0], dicecup: [0.9, 0] },
  large: { candle: [3.0, -0.6], flame: [3.0, -0.6], coins: [2.0, 0.6], map: [-2.4, -0.4], nuts: [-4.8, 0], tankard: [1.7, 0], dicecup: [2.7, 0] },
}

function archipelago(low, time, size) {
  const scene = new THREE.Scene()
  const hexes = CHARTS[size].split(' ').flatMap((row, r) => [...row].map((letter, c) => ({ letter, x: (c - (row.length - 1) / 2) * 2 * SX, z: (r - 3) * 1.5 })))
  const landAt = (x, z) => hexes.some(h => LETTERS[h.letter] && Math.hypot(h.x - x, h.z - z) < 0.1)
  const seen = {}
  hexes.forEach(({ letter, x, z }, i) => {
    const kind = LETTERS[letter]
    if (kind) {
      seen[kind] = (seen[kind] ?? 0) + 1
      put(scene, `terrain_${kind}_${seen[kind] % 2 ? 'a' : 'b'}`, x, z)
      put(scene, 'shore', x, z, { turn: (i * Math.PI) / 3 })
      if (kind === 'desert') put(scene, 'robber', x - 0.42, z)
      else put(scene, 'token', x, z, { y: 0.01 })
    }
    if (letter === '?') put(scene, 'fog', x, z, { turn: (i * Math.PI) / 3 })
    if (letter === 'C') put(scene, 'corsair', x, z, { y: WATER })
    if (letter === 'X') put(scene, 'lair', x, z, { y: WATER })
    if (letter === 'x') put(scene, 'lair_ruin', x, z, { y: WATER })
    if (letter === 'I' || letter === 'i') {
      const tower = put(scene, 'lighthouse', x, z, { y: WATER, colour: letter === 'I' ? 'orange' : 'white' })
      if (letter === 'i') tower.traverse(o => o.isMesh && o.material.name === 'player' && o.material.color.set('#8b8478'))
      else burns(put(scene, 'lighthouse_flame', x, z, { y: WATER }), time)
    }
  })
  // Each piece by its place on the frame: row, place in the row, and side or corner of that hex.
  const starts = CHARTS[size].split(' ').map((_, r, all) => all.slice(0, r).join('').length)
  const hex = (r, c) => hexes[starts[r] + c]
  const side = (r, c, k) => {
    const [h, a] = [hex(r, c), (k * Math.PI) / 3]
    return { x: h.x + SX * Math.cos(a), z: h.z + SX * Math.sin(a), turn: Math.PI / 2 - (k % 3) * (Math.PI / 3), isOpen: !landAt(h.x, h.z) && !landAt(h.x + 2 * SX * Math.cos(a), h.z + 2 * SX * Math.sin(a)) }
  }
  const last = size === 'small' ? 4 : 5
  for (const [r, c, k, colour] of [[3, 5, 0, 'blue'], [3, 5, 1, 'blue'], [3, 5, 5, 'orange'], [2, 5, 2, 'red'], [2, 5, 3, 'red'], [2, 5, 0, 'white'], [last, 4, 0, 'white'], [last, 4, 1, 'red'], [5, 2, 3, 'orange'], [6, 2, 0, 'blue'], [6, 2, 5, 'blue'], [0, 3, 1, 'red'], [0, 3, 2, 'white']]) {
    const at = side(r, c, k)
    put(scene, 'ship', at.x, at.z, { y: at.isOpen ? WATER : BEACHED, turn: at.turn, colour })
  }
  for (const [r, c, k, colour] of [[3, 2, 1, 'blue'], [3, 2, 2, 'blue'], [1, 1, 0, 'red'], [1, 1, 1, 'red'], [4, 1, 5, 'orange'], [4, 1, 4, 'orange']]) {
    const at = side(r, c, k)
    put(scene, 'road', at.x, at.z, { turn: at.turn, colour })
  }
  for (const [name, r, c, k, colour] of [['settlement', 3, 2, 1, 'blue'], ['city', 1, 1, 1, 'red'], ['settlement', 4, 1, 4, 'orange'], ['settlement', 6, size === 'small' ? 4 : 6, 4, 'white'], ['settlement', 6, size === 'small' ? 4 : 6, 2, 'blue'], ['settlement', 0, 1, 5, 'orange']]) {
    const [h, a] = [hex(r, c), (k * Math.PI) / 3 + Math.PI / 6]
    const [x, z] = [h.x + Math.cos(a), h.z + Math.sin(a)]
    put(scene, name, x, z, { colour })
    // Corners with an edge straight up have their other two edges down at the sides: the flag keeps clear of them.
    const isUp = Math.round((z - 0.5) * 2) % 3 === 0
    put(scene, 'flag', x + (name === 'city' ? 0.3 : 0.23), z + (isUp ? -0.06 : 0.06), { colour })
  }
  for (const [kind, r, c, k] of [['wood', 3, 1, 3], ['any', 4, 0, 2], ['wool', 1, 2, 5]]) {
    const [h, a] = [hex(r, c), (k * Math.PI) / 3]
    const [px, pz, turn] = [h.x + 1.5 * SX * Math.cos(a), h.z + 1.5 * SX * Math.sin(a), Math.PI / 2 - a]
    put(scene, `port_${kind}`, px, pz, { turn })
    if (nodes.has('port_sign')) put(scene, 'port_sign', px + Math.sin(turn) * 0.15, pz + Math.cos(turn) * 0.15, { y: 0.5 }).rotation.x = -0.5
  }
  put(scene, `sea_mareas_${size}`, 0, 0).traverse(o => {
    if (!o.isMesh) return
    // As Water in Room.tsx: moving waves, and duller than the file, or every wave is a spark.
    const at = o.geometry.getAttribute('position')
    const uv = new Float32Array(at.count * 2)
    for (let i = 0; i < at.count; i++) uv.set([at.getX(i) / 1.6, at.getZ(i) / 1.6], i * 2)
    o.geometry.setAttribute('uv1', new THREE.BufferAttribute(uv, 2))
    o.material = o.material.clone()
    o.material.roughness = 2.1
    o.material.normalScale.setScalar(0.45)
    if (!low) o.material.normalMap = waves
  })
  put(scene, `frame_mareas_${size}`, 0, 0)
  put(scene, 'table', 0, 0)
  if (nodes.has('hall') && !low) plainly(put(scene, 'hall', 0, 0), { map: hall[time].room })
  for (const n of nodes.keys())
    if (PROPS.test(n) && !n.endsWith('_low')) put(scene, n, ...(ASIDE[size][n] ?? [0, 0]))
  if (nodes.has('flame') && time === 'night') plainly(put(scene, 'flame', ...ASIDE[size].flame), { color: '#ffd890' })
  return scene
}

/** Fire is as bright as its own paint. */
function burns(holder, time) {
  holder?.traverse(o => {
    if (!o.isMesh) return
    o.material = o.material.clone()
    o.material.emissive.set('#ffffff')
    o.material.emissiveMap = o.material.map
    o.material.emissiveIntensity = time === 'night' ? 1.1 : 0.7
    o.castShadow = false
  })
}

/** A table of the voyages: villages and sites among known terrains, with ships in the water between them. Of the
 * other families only the land and the pieces are here: this map has no water, shore or rim of its own yet. */
const VOYAGES = [
  ['tile_uncharted', 'tile_village_tirrun', 'terrain_mountains_a', 'tile_den'],
  ['tile_uncharted', 'tile_uncharted', '', 'tile_village_veluma', 'terrain_forest_a'],
  ['tile_village_nerevi', '', 'terrain_pasture_a', '', 'tile_grove', 'tile_uncharted'],
  ['terrain_fields_a', 'terrain_hills_a', '', 'tile_village_oskani', 'terrain_desert_a'],
  ['terrain_forest_b', 'terrain_mountains_b', '', 'terrain_fields_b'],
]
function voyages() {
  const scene = new THREE.Scene()
  const at = (row, i) => [(i - (VOYAGES[row].length - 1) / 2) * 2 * SX, (row - 2) * 1.5]
  const corner = (row, i, k) => [at(row, i)[0] + Math.cos((k * Math.PI) / 3 + Math.PI / 6), at(row, i)[1] + Math.sin((k * Math.PI) / 3 + Math.PI / 6)]
  VOYAGES.forEach((names, row) =>
    names.forEach((name, i) => {
      if (!name) return
      const [x, z] = at(row, i)
      put(scene, name, x, z, { turn: name === 'tile_uncharted' ? ((row * 2 + i) * Math.PI) / 3 : 0 })
      if (/^terrain_(?!desert)/.test(name)) put(scene, 'token', x, z, { y: 0.01 })
    }),
  )
  const sea = new THREE.Mesh(new THREE.PlaneGeometry(60, 60).rotateX(-Math.PI / 2), plain('#17506f', 0.62))
  sea.position.y = -0.1
  sea.receiveShadow = true
  scene.add(sea)
  const pieces = [['wharf', 2, 2, 0, 'blue'], ['wharf', 2, 2, 3, 'red'], ['settlement', 2, 2, 5, 'orange'], ['wharf', 3, 1, 5, 'white'], ['settlement', 3, 0, 1, 'blue'], ['settlement', 4, 0, 5, 'red'], ['wharf', 4, 3, 3, 'orange'], ['settlement', 4, 3, 5, 'white']]
  for (const [name, row, i, k, colour] of pieces) put(scene, name, ...corner(row, i, k), { colour })
  put(scene, 'road', at(2, 2)[0] + SX / 2, at(2, 2)[1] - 0.75, { turn: -Math.PI / 6, colour: 'orange' })
  const holds = [[0.03, 0.066, 0.018], [-0.055, 0.066, 0.018], [-0.14, 0.066, 0.018]]
  const ship = (row, i, dx, dz, turn, colour, cargo = []) => {
    const [x, z] = at(row, i)
    const holder = put(scene, 'voyager', x + dx, z + dz, { y: -0.1, turn, colour })
    for (const [name, hold] of cargo) {
      const spot = name === 'cargo_settlers' ? [(holds[hold][0] + holds[hold + 1][0]) / 2, holds[0][1], holds[0][2]] : holds[hold]
      if (!holder || !nodes.has(name)) continue
      const thing = copy(name)
      thing.position.set(...spot)
      holder.add(thing)
    }
  }
  const crew = [['cargo_crew', 0], ['cargo_crate', 1], ['cargo_bloom', 2]]
  ship(2, 1, 0.05, 0.36, 0.15, 'red', [['cargo_settlers', 0], ['cargo_crate', 2]])
  ship(2, 1, -0.28, -0.1, -0.2, 'white', [['cargo_crate', 0], ['cargo_crate', 1]])
  ship(2, 3, -0.3, 0.3, 0, 'blue', crew)
  ship(2, 3, 0.28, 0.42, 0.3, 'orange', [['cargo_settlers', 0]])
  ship(2, 3, 0.3, -0.12, Math.PI, 'red', [['cargo_bloom', 0], ['cargo_bloom', 1]])
  // six on one hexagon, the most there can be
  for (const [k, colour] of ['blue', 'red', 'orange', 'white', 'blue', 'red'].entries()) ship(3, 2, (k % 2) * 0.56 - 0.28, Math.floor(k / 2) * 0.42 - 0.42, 0, colour, k % 2 ? crew.slice(0, 2) : [['cargo_settlers', 1]])
  put(scene, 'raider', at(1, 2)[0], at(1, 2)[1] + 0.05, { y: -0.1, turn: 0.2 })
  ship(4, 2, 0.1, 0.25, 0.1, 'white', crew.slice(1))
  // The fever on each of the five terrains, in the place of the robber.
  if (nodes.has('fever')) for (const [row, i] of [[0, 2], [2, 2], [3, 0], [3, 1], [4, 0]]) put(scene, 'fever', at(row, i)[0] - 0.42, at(row, i)[1])
  const [dx, dz] = at(0, 3)
  for (const [k, colour] of ['blue', 'red', 'white'].entries()) put(scene, 'crew_marker', dx - 0.5 + k * 0.1, dz + (k % 2) * 0.09 - 0.03, { colour })
  return scene
}

function aim(width, height, fit, at = [0, 0, 0], tilt = CAMERA.tilt, turn = 0) {
  const camera = new THREE.PerspectiveCamera(CAMERA.fov, width / height, 0.05, 100)
  const half = Math.tan((CAMERA.fov * Math.PI) / 360)
  const far = Math.max(fit[0] / 2 / (half * (width / height)), fit[1] / 2 / half)
  const t = (tilt * Math.PI) / 180
  camera.position.set(at[0] + Math.sin(turn) * Math.sin(t) * far, at[1] + Math.cos(t) * far, at[2] + Math.cos(turn) * Math.sin(t) * far)
  camera.lookAt(...at)
  return camera
}

function shoot(scene, camera, width, height, ratio) {
  renderer.setPixelRatio(ratio)
  renderer.setSize(width, height)
  renderer.render(scene, camera)
  return renderer.domElement.toDataURL('image/png')
}

/** views: [{ width, height, ratio, zoom, at }]. One scene for all of them. map: 'voyages', or 'small' or 'large' of Mareas, for the table of that expansion. */
export function board3d(time, views, low, map) {
  const scene = map === 'voyages' ? voyages() : map ? archipelago(low, time, map) : game(low, time)
  light(scene, time, { shadow: 2048, level: low ? 'low' : 'high', wide: WIDER[map] })
  const fit = { small: [15.4, 12.2], large: [18.6, 12.2] }[map] ?? [10.6, 9.4]
  const pictures = views.map(({ width, height, ratio = 1, zoom, at = [0, 0, 0.45] }) =>
    shoot(scene, aim(width, height, zoom ? [10.6 / zoom, 9.4 / zoom] : fit, at), width, height, ratio),
  )
  return { pictures, ...renderer.info.render }
}

/** One model on the table from four sides, near the height of the player's eyes. */
export function turntable(name, time, side, tilt = 58) {
  const scene = new THREE.Scene()
  const box = new THREE.Box3().setFromObject(nodes.get(name))
  const size = box.getSize(new THREE.Vector3())
  const middle = box.getCenter(new THREE.Vector3())
  let round = 0 // the circle that it turns in
  const point = new THREE.Vector3()
  nodes.get(name).traverse(o => {
    if (!o.isMesh) return
    const position = o.geometry.getAttribute('position')
    for (let i = 0; i < position.count; i++) {
      point.fromBufferAttribute(position, i).applyMatrix4(o.matrixWorld)
      round = Math.max(round, Math.hypot(point.x - middle.x, point.z - middle.z))
    }
  })
  const wide = Math.max(2 * round, size.y * 0.85 + round * 1.06)
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(40, 40).rotateX(-Math.PI / 2), plain('#5b3a20', 0.7))
  floor.position.y = box.min.y - 0.001
  floor.receiveShadow = true
  scene.add(floor)
  const model = copy(name, 'blue')
  const holder = new THREE.Group()
  holder.add(model)
  scene.add(holder)
  light(scene, time, { shadow: 1024, level: 'low', reach: wide })
  return [0, 1, 2, 3].map(i => {
    holder.rotation.y = (i * Math.PI) / 2
    return shoot(scene, aim(side, side, [wide * 1.12, wide * 1.12], middle.toArray(), tilt, 0.35), side, side, 1)
  })
}
window.look = { start, load, board3d, turntable }
