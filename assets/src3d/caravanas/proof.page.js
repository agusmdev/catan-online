/** Runs in the browser: the scenarios of the expansion on a board. proof.ts drives it. */
import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { CAMERA, lightHall } from '/common/look/hall-light.js'

// Colour of the player and of the mark, and which mark: frontend/src/features/board3d/palette.ts.
const PLAYERS = { blue: ['#1450e0', '#fdf5df', 0], red: ['#c60b26', '#fdf5df', 1], orange: ['#ff8f00', '#1d1420', 2], white: ['#ffffff', '#1d1420', 3], brown: ['#290c03', '#fdf5df', 0] }
const TERRAINS = 'mountains pasture forest fields hills pasture hills fields forest desert forest mountains forest mountains fields pasture hills fields pasture'.split(' ')
const SX = Math.sqrt(3) / 2
const renderer = new THREE.WebGLRenderer({ antialias: true, stencil: true, preserveDrawingBuffer: true })
document.body.append(renderer.domElement)
const nodes = new Map()
const hall = {}
const pixel = { value: 0.002 }
let board, outlines, isLow

window.load = async low => {
  isLow = low
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
  for (const family of ['terrain_a', 'terrain_b', 'pieces', 'dice', 'sea', 'caravanas'])
    for (const node of [...(await loader.loadAsync(`/${family}${low ? '.low' : ''}.glb`)).scene.children]) nodes.set(node.name.replace(low ? /_low$/ : /^$/, ''), node)
  const json = async path => (await fetch(path)).json()
  ;[board, hall.data] = [await json('/board.json'), await json('/hall_light.json')]
  outlines = { ...(await json('/outlines.json')), ...(await json('/outlines.caravanas.json')) }
  for (const time of ['day', 'night']) hall[time] = await new HDRLoader().loadAsync(`/${hall.data[time].environment.file}`)
}

/** What the game does with the material of a player: colour, mark, and only the brightness of the light. */
function paint(source, [colour, mark, kind]) {
  const m = source.clone()
  m.color.set(colour)
  m.onBeforeCompile = shader => {
    shader.uniforms.mark = { value: new THREE.Color(mark) }
    shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 uv1; varying vec2 vMark;').replace('#include <uv_vertex>', '#include <uv_vertex>\nvMark = vec2(uv1.x, 1.0 - uv1.y);')
    const shape = ['d = max(abs(abs(abs(p.x) - 0.0175) - 0.0175) - 0.0065, abs(p.y) - 0.034);', 'd = max(abs(p.y) - 0.013, abs(vMark.x) - 0.26);', 'd = max(abs(p.y + abs(p.x) * 0.8 - 0.016) - 0.014, abs(p.x) - 0.042);', 'd = length(p) - 0.027;'][kind]
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec2 vMark; uniform vec3 mark; vec3 ownColour; float ownShade;')
      .replace('#include <color_fragment>', `#include <color_fragment>
        { vec2 p = vec2(mod(vMark.x + 0.075, 0.15) - 0.075, vMark.y); float d; ${shape}
          float w = fwidth(d) + 1e-5; ownShade = texture2D(map, vMapUv).g;
          ownColour = mix(diffuseColor.rgb / max(ownShade, 0.01), mark, 1.0 - smoothstep(-w, w, d)); diffuseColor.rgb = ownColour * ownShade; }`)
      .replace('#include <tonemapping_fragment>', `#include <tonemapping_fragment>
        { const vec3 EYE = vec3(0.2126, 0.7152, 0.0722); float light = dot(gl_FragColor.rgb, EYE) / max(dot(ownColour * ownShade, EYE), 0.01);
          float bright = min(1.0, pow(ownShade, 0.6) * mix(1.02, 1.4, smoothstep(0.0, 0.8, light))); gl_FragColor.rgb = mix(gl_FragColor.rgb, ownColour * bright, 0.92); }`)
  }
  m.customProgramCacheKey = () => `mark${kind}`
  return m
}

/** The two lines around a piece, as outline.ts of the game draws them: around the blocks, from inside. */
function linesOf(blocks, bit) {
  const geometry = new THREE.BufferGeometry()
  const [place, away, wide, colours, index] = [[], [], [], [], []]
  ;[['#160d18', 1.2, 0.021], ['#fff6e2', 2.4, 0.04]].forEach(([colour, px, units], line) => {
    const c = new THREE.Color(colour)
    for (const { front, z } of blocks) {
      const lowest = Math.min(...front.map(p => p[1]))
      const sides = front.map(([x, y], i) => {
        const [u, v] = front[(i + 1) % front.length]
        const long = Math.hypot(u - x, v - y)
        return y === lowest && v === lowest ? null : [(v - y) / long, (x - u) / long]
      })
      const first = place.length / 3
      z.forEach((depth, end) =>
        front.forEach(([x, y], i) => {
          const [a, b] = [sides.at(i - 1), sides[i]]
          const share = a && b ? 1 + a[0] * b[0] + a[1] * b[1] : 1
          place.push(x, Math.max(y, 0.03 - line * 0.004), depth)
          away.push(...(a && b ? [(a[0] + b[0]) / share, (a[1] + b[1]) / share] : [Math.sign((a ?? b)[0]), 0]), end ? 1 : -1)
          wide.push(px, units)
          colours.push(c.r, c.g, c.b)
        }),
      )
      const n = front.length
      for (let i = 0; i < n; i++) {
        const next = (i + 1) % n
        index.push(first + i, first + n + next, first + n + i, first + i, first + next, first + n + next)
        if (i > 1) index.push(first + n, first + n + i - 1, first + n + i, first, first + i, first + i - 1)
      }
    }
  })
  for (const [name, data, size] of [['position', place, 3], ['away', away, 3], ['wide', wide, 2], ['color', colours, 3]]) geometry.setAttribute(name, new THREE.Float32BufferAttribute(data, size))
  geometry.setIndex(index)
  const m = new THREE.MeshBasicMaterial({ side: THREE.BackSide, vertexColors: true, toneMapped: false, stencilWrite: true, stencilFunc: THREE.EqualStencilFunc, stencilRef: 0, stencilFuncMask: bit, stencilWriteMask: bit, stencilZPass: THREE.InvertStencilOp })
  m.onBeforeCompile = shader => {
    shader.uniforms.uPixel = pixel
    shader.vertexShader = 'uniform float uPixel; attribute vec3 away; attribute vec2 wide;\n' + shader.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      float far = -(modelViewMatrix * vec4(position, 1.0)).z; transformed += away * max(wide.x * uPixel * far / projectionMatrix[1][1], wide.y);`)
  }
  const mesh = new THREE.Mesh(geometry, m)
  mesh.renderOrder = 2
  return mesh
}
/** The pale edge around the robber, as `rimMaterial` of the game draws it. The raiders, the mill and the caravan need it too. */
const rim = { value: new THREE.Vector2(0.01, 0.01) }
const EDGE = new THREE.MeshBasicMaterial({ color: '#ffdf9e', side: THREE.BackSide, toneMapped: false })
EDGE.onBeforeCompile = shader => {
  shader.uniforms.uRim = rim
  shader.vertexShader = 'uniform vec2 uRim;\n' + shader.vertexShader.replace('#include <project_vertex>', `#include <project_vertex>
    vec4 outward = projectionMatrix * modelViewMatrix * vec4(normal, 0.0);
    gl_Position.xy += normalize(outward.xy / uRim + 1e-6) * uRim * gl_Position.w;`)
}
const RIMMED = /^(robber|coast_raider|mill|caravan)$/

/** Roads and bridges are one kind, houses another, what moves a third: a line shows on another kind only. */
const BIT = { road: 2, bridge: 2, settler_road: 2, rider: 4, wagon: 4, beacon: 4 }

function put(scene, name, x, z, { turn = 0, player, y = 0, line = true } = {}) {
  if (!nodes.has(name)) return
  const node = nodes.get(name).clone()
  const bit = BIT[name] ?? 1
  const outlined = line && outlines[name]
  node.traverse(o => {
    if (!o.isMesh) return
    o.castShadow = o.receiveShadow = true
    o.material = o.material.name === 'player' ? paint(o.material, PLAYERS[player ?? 'blue']) : o.material.clone()
    if (outlined) Object.assign(o.material, { stencilWrite: true, stencilFunc: THREE.AlwaysStencilFunc, stencilRef: bit, stencilWriteMask: bit, stencilZPass: THREE.ReplaceStencilOp })
  })
  const holder = new THREE.Group()
  holder.add(node)
  if (line && RIMMED.test(name)) {
    const edge = nodes.get(name).clone()
    edge.traverse(o => o.isMesh && (o.material = EDGE))
    holder.add(edge)
  }
  if (outlined) holder.add(linesOf(outlines[name], bit))
  holder.position.set(x, y, z)
  holder.rotation.y = turn
  scene.add(holder)
}

const spot = ({ x, y }) => [(x - 5) * SX, (y - 8) / 2]
const corner = c => spot(board.corners[c])
const hex = h => spot(board.hexes[h])
const edgeBetween = (a, b) => board.edges.find(e => e.corners.includes(a) && e.corners.includes(b))
function along(scene, name, a, b, more = {}, off = [0, 0]) {
  const [[x0, z0], [x1, z1]] = [corner(a), corner(b)]
  put(scene, name, (x0 + x1) / 2 + off[0], (z0 + z1) / 2 + off[1], { turn: Math.atan2(z0 - z1, x1 - x0), ...more })
}

/** The island with its numbers and its robber. `lake`: the desert is a lake. */
function island(scene, { lake = false, robber = 9 } = {}) {
  const seen = {}
  board.hexes.forEach((h, i) => {
    const [x, z] = spot(h)
    const kind = TERRAINS[i]
    seen[kind] = (seen[kind] ?? 0) + 1
    put(scene, kind === 'desert' && lake ? 'lake' : `terrain_${kind}_${seen[kind] % 2 ? 'a' : 'b'}`, x, z)
    if (kind !== 'desert') put(scene, 'token', x, z, { y: 0.01 })
  })
  const [rx, rz] = hex(robber)
  put(scene, 'robber', rx - 0.42, rz)
  for (const name of ['sea', 'coast', 'frame_0']) put(scene, name, 0, 0)
}

const ARMS = [[13, 18, 24, 30, 36, 41, 45, 49], [33, 28, 34, 29, 23]]
/** The river as the code should lay it: a stretch on each edge, and at each corner what is not river. */
function river(scene) {
  for (const arm of ARMS) {
    const wet = new Map(arm.map(c => [c, []]))
    arm.slice(1).forEach((c, i) => {
      along(scene, 'river', arm[i], c)
      wet.get(c).push(arm[i])
      wet.get(arm[i]).push(c)
    })
    for (const [c, others] of wet) {
      const [x, z] = corner(c)
      const towards = n => Math.atan2(z - corner(n)[1], corner(n)[0] - x)
      if (board.corners[c].hexes.length < 3) put(scene, 'river_mouth', x, z, { turn: towards(others[0]) + Math.PI })
      else for (const n of board.corners[c].neighbours) if (!others.includes(n)) put(scene, 'river_joint', x, z, { turn: towards(n) })
    }
  }
}

const at = (c, dx = 0, dz = 0) => [corner(c)[0] + dx, corner(c)[1] + dz]
/** Beside the building, away from the edges that leave its corner to that side. */
const mill = (s, c, dx) => {
  const forward = board.corners[c].neighbours.filter(n => corner(n)[1] > corner(c)[1]).length === 2
  put(s, 'mill', ...at(c, dx, forward ? -0.05 : 0.1))
}
const SCENES = {
  mills: {
    make(s) {
      island(s, { lake: true })
      river(s)
      along(s, 'bridge', 24, 30, { player: 'red' })
      along(s, 'bridge', 30, 36, { player: 'red' })
      along(s, 'bridge', 28, 34, { player: 'blue' })
      along(s, 'bridge', 41, 45, { player: 'white' })
      along(s, 'road', 30, 35, { player: 'red' })
      along(s, 'road', 34, 39, { player: 'blue' })
      along(s, 'road', 41, 46, { player: 'white' })
      put(s, 'settlement', ...at(30), { player: 'red' })
      mill(s, 30, 0.36)
      put(s, 'city', ...at(34), { player: 'blue' })
      mill(s, 34, 0.42)
      put(s, 'city', ...at(41), { player: 'white' })
      mill(s, 41, -0.42)
      put(s, 'settlement', ...at(18), { player: 'orange' })
      mill(s, 18, -0.36)
    },
    near: [[0.25, 0, 0.45], 3.6],
    detail: { bend: [[0.45, 0, 0.5], 2.0], lake: [[...hexAt(9)], 2.1], mouth: [[0.87, 0, 3.3], 2.0] },
  },
  fair: {
    make(s) {
      island(s)
      for (const h of [5, 8, 13]) put(s, 'fair', ...hex(h))
      for (const [c, p] of [[24, 'red'], [35, 'blue']]) put(s, 'settlement', ...at(c), { player: p })
      put(s, 'city', ...at(29), { player: 'white' })
      along(s, 'road', 24, 30, { player: 'red' })
      along(s, 'road', 35, 40, { player: 'blue' })
    },
    near: [[...hexAt(13)], 2.6],
    detail: { forest: [[...hexAt(8)], 2.4] },
  },
  lanterns: {
    make(s) {
      island(s)
      put(s, 'caravan', ...at(24))
      put(s, 'settlement', ...at(35), { player: 'blue' })
      put(s, 'caravan', ...at(35, 0, 0.28))
      put(s, 'city', ...at(18), { player: 'orange' })
      for (const [a, b, p] of [[24, 30, 'red'], [24, 19, 'red'], [30, 35, 'blue'], [35, 40, 'blue'], [18, 24, 'orange']]) along(s, 'road', a, b, { player: p })
    },
    near: [[0.2, 0, 0.2], 3.0],
  },
  fires: {
    make(s) {
      island(s)
      const places = [[-0.25, 0.55], [0.02, 0.62]]
      for (const [h, n] of [[12, 2], [16, 2], [18, 1], [17, 2], [7, 2], [11, 1]]) for (const [dx, dz] of places.slice(0, n)) put(s, 'coast_raider', hex(h)[0] + dx, hex(h)[1] + dz)
      for (const [h, player] of [[12, 'orange'], [16, 'red'], [18, 'blue'], [7, 'white']]) put(s, 'beacon', hex(h)[0] + 0.30, hex(h)[1] + 0.52, { player })
      const [rx, rz] = hex(16)
      put(s, 'robber', rx - 0.42, rz)
      for (const [a, b, p] of [[40, 45, 'red'], [40, 44, 'blue'], [39, 44, 'orange'], [36, 41, 'white']]) along(s, 'road', a, b, { player: p })
      for (const [a, b, p, off] of [[40, 45, 'red', 1], [40, 44, 'blue', 1], [35, 40, 'white', 0], [36, 41, 'orange', 0]]) {
        const [[x0, z0], [x1, z1]] = [corner(a), corner(b)]
        const turn = Math.atan2(z0 - z1, x1 - x0)
        // Beside the road: 0.13 to the side that looks at the player.
        const k = off * 0.13 * (Math.cos(turn) >= 0 ? 1 : -1)
        put(s, 'rider', (x0 + x1) / 2 + Math.sin(turn) * k, (z0 + z1) / 2 + Math.cos(turn) * k, { turn, player: p })
      }
      put(s, 'settlement', ...at(40), { player: 'red' })
      put(s, 'city', ...at(41), { player: 'white' })
    },
    near: [[...hexAt(16)], 3.0],
  },
  workshops: {
    make(s) {
      island(s)
      ;[13, 17, 19, 34, 36].forEach((c, i) => put(s, `workshop_${i + 1}`, ...at(c)))
      put(s, 'workshop_6', ...at(24))
      for (const [a, b, p] of [[19, 24, 'red'], [24, 30, 'red'], [30, 35, 'blue'], [30, 36, 'red'], [34, 29, 'white'], [29, 35, 'blue'], [24, 18, 'orange']]) along(s, 'road', a, b, { player: p })
      for (const [a, b] of [[24, 30], [30, 35], [34, 29], [24, 18]]) along(s, 'paving', a, b)
      const cart = (c, dx, dz, player, turn, loads, y = 0) => {
        const [x, z] = at(c, dx, dz)
        put(s, 'wagon', x, z, { player, turn, y })
        for (const k of loads) put(s, 'wagon_load', x + Math.cos(turn) * k, z - Math.sin(turn) * k, { y: y + 0.068, turn })
      }
      cart(24, 0, 0.29, 'red', 0, [-0.070, 0.022], 0.088)
      cart(34, 0, 0.29, 'blue', 0, [-0.024])
      cart(36, -0.1, 0.33, 'white', Math.PI / 2, [])
      cart(36, 0.1, 0.33, 'blue', Math.PI / 2, [-0.024])
      cart(30, 0.44, 0.1, 'orange', 0, [-0.024])
      cart(35, -0.44, 0.1, 'red', 0, [])
      put(s, 'settlement', ...at(30), { player: 'orange' })
    },
    near: [[0.1, 0, 0.3], 3.4],
  },
  settlers: {
    make(s) {
      island(s)
      const houses = [[24, 'settler'], [35, 'white'], [19, 'brown'], [29, 'settler'], [40, 'white']]
      for (const [c, p] of houses) put(s, p === 'settler' ? 'settler_settlement' : 'settlement', ...at(c), { player: p })
      for (const [a, b, p] of [[24, 30, 'settler'], [24, 18, 'settler'], [29, 34, 'settler'], [35, 30, 'white'], [19, 25, 'brown'], [40, 45, 'white']]) along(s, p === 'settler' ? 'settler_road' : 'road', a, b, { player: p })
    },
    near: [[0.3, 0, 0], 3.2],
  },
}
function hexAt(h) {
  // Known before the board is loaded: rows of 3, 4, 5, 4 and 3.
  const rows = [3, 4, 5, 4, 3]
  let row = 0
  while (h >= rows[row]) h -= rows[row++]
  return [(2 * h - rows[row] + 1) * SX, 0, (row - 2) * 1.5]
}

function shoot(scene, width, height, ratio, wide, look, tilt = CAMERA.tilt) {
  const camera = new THREE.PerspectiveCamera(CAMERA.fov, width / height, 0.05, 100)
  const half = Math.tan((CAMERA.fov * Math.PI) / 360)
  const far = wide / 2 / (half * (width / height))
  const t = (tilt * Math.PI) / 180
  camera.position.set(look[0], look[1] + Math.cos(t) * far, look[2] + Math.sin(t) * far)
  camera.lookAt(...look)
  pixel.value = 2 / height
  rim.value.set(3.6 / width, 3.6 / height)
  renderer.setPixelRatio(ratio)
  renderer.setSize(width, height)
  renderer.render(scene, camera)
  return renderer.domElement.toDataURL('image/png')
}

window.scenes = Object.keys(SCENES)
window.shots = name => {
  const { make, near, detail = {} } = SCENES[name]
  const out = {}
  for (const time of ['day', 'night']) {
    const scene = new THREE.Scene()
    make(scene)
    scene.traverse(o => o.material?.emissiveMap && (o.material.emissiveIntensity = time === 'night' ? 1.5 : 0))
    lightHall(THREE, renderer, scene, time, { data: hall.data, environment: hall[time], shadow: 2048, level: isLow ? 'low' : 'high' })
    out[`1440-${time}`] = shoot(scene, 1440, 900, 1, 13, [0, 0, 0.35])
    out[`360-${time}`] = shoot(scene, 360, 420, 2, 9.6, [0, 0, 0.3])
    out[`near-${time}`] = shoot(scene, 1100, 760, 1, near[1], near[0])
    if (time === 'day') for (const [part, [look, wide]] of Object.entries(detail)) out[part] = shoot(scene, 900, 700, 1, wide, look)
  }
  return out
}

/** Every piece of the family large, from the front and from the side, on plain ground. */
window.scenes.push('portraits')
const shots = window.shots
window.shots = name => {
  if (name !== 'portraits') return shots(name)
  const out = {}
  const all = ['workshop_1', 'workshop_2', 'workshop_3', 'workshop_4', 'workshop_5', 'workshop_6', 'mill', 'settler_settlement', 'caravan', 'wagon', 'wagon_load', 'rider', 'coast_raider', 'beacon', 'robber', 'bridge', 'settler_road'].filter(n => nodes.has(n))
  for (const time of ['day', 'night']) {
    const scene = new THREE.Scene()
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(40, 40).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: '#8fa35a', roughness: 0.95 }))
    floor.receiveShadow = true
    scene.add(floor)
    all.forEach((n, i) => {
      const [x, z] = [((i % 4) - 1.5) * 0.85, (Math.floor(i / 4) - 2) * 0.80]
      put(scene, n, x, z, { player: ['blue', 'red', 'orange', 'white'][i % 4], line: false })
    })
    scene.traverse(o => o.material?.emissiveMap && (o.material.emissiveIntensity = time === 'night' ? 1.5 : 0))
    lightHall(THREE, renderer, scene, time, { data: hall.data, environment: hall[time], shadow: 2048, reach: 2.2 })
    for (let part = 0; part < 3; part++) out[`${part}-${time}`] = shoot(scene, 1500, 900, 1, 3.4, [0, 0.14, [-1.2, 0.35, 1.2][part]], 46)
  }
  return out
}
window.ready = true
