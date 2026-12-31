/** Runs in the browser: the four players on the six terrains. proof.ts drives it. */
import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { CAMERA, lightHall } from '/common/look/hall-light.js'

// Colour of the player and of the mark (assets/src/shared/spec.py), and which mark.
export const PLAYERS = { blue: ['#1450e0', '#fdf5df', 0], red: ['#c60b26', '#fdf5df', 1], orange: ['#ff8f00', '#1d1420', 2], white: ['#ffffff', '#1d1420', 3] }
export const GROUND = { forest: '#3f6a3a', hills: '#a55c38', pasture: '#8fae4e', fields: '#d8a942', mountains: '#7d818d', desert: '#dcbc82' }
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, stencil: true })
document.body.append(renderer.domElement)
export const nodes = new Map()

/** The mark of a player from the second UV map (units, zero in the middle of a roof or road): one every 0.15. */
export function paint(material, [colour, mark, kind]) {
  const m = material.clone()
  m.color.set(colour)
  m.onBeforeCompile = shader => {
    shader.uniforms.mark = { value: new THREE.Color(mark) }
    shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 uv1; varying vec2 vMark;').replace('#include <uv_vertex>', '#include <uv_vertex>\nvMark = vec2(uv1.x, 1.0 - uv1.y);')
    shader.fragmentShader = shader.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vMark; uniform vec3 mark;').replace(
      '#include <map_fragment>',
      `float shade = 1.0;
      #ifdef USE_MAP
        shade = texture2D(map, vMapUv).g;
      #endif
      #include <map_fragment>
      {
        vec2 p = vec2(mod(vMark.x + 0.075, 0.15) - 0.075, vMark.y);
        float d;
        ${
          [
            'd = max(abs(abs(abs(p.x) - 0.0175) - 0.0175) - 0.0065, abs(p.y) - 0.034);', // three bars
            'p.x = vMark.x; d = max(abs(p.y) - 0.013, abs(p.x) - 0.26);', // a line
            'd = max(abs(p.y + abs(p.x) * 0.8 - 0.016) - 0.014, abs(p.x) - 0.042);', // a chevron
            'd = length(p) - 0.027;', // a dot
          ][kind]
        }
        float w = fwidth(d) + 1e-5;
        diffuseColor.rgb = mix(diffuseColor.rgb, mark * shade, 1.0 - smoothstep(-w, w, d));
      }`,
    )
  }
  m.customProgramCacheKey = () => `mark${kind}`
  return m
}

const hall = {}
/** What the game sets as emissiveIntensity on the material of the pieces. */
const GLOW = { day: 0, night: Number(new URLSearchParams(location.search).get('glow') ?? 1.5) }
window.load = async urls => {
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
  for (const url of urls) for (const node of [...(await loader.loadAsync(url)).scene.children]) nodes.set(node.name, node)
  hall.data = await (await fetch('/hall_light.json')).json()
  for (const time of ['day', 'night']) hall[time] = await new HDRLoader().loadAsync(`/${hall.data[time].environment.file}`)
}
/** The pool of light under the robber, with the numbers of `glow` in features/board3d/materials.ts. */
function pool(scene, x, z) {
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = 128
  const brush = canvas.getContext('2d')
  const round = brush.createRadialGradient(64, 64, 4, 64, 64, 64)
  for (const [at, colour] of [[0, 'rgb(255 176 84 / 0.95)'], [0.45, 'rgb(255 150 60 / 0.42)'], [1, 'rgb(255 130 40 / 0)']]) round.addColorStop(at, colour)
  brush.fillStyle = round
  brush.fillRect(0, 0, 128, 128)
  const map = new THREE.CanvasTexture(canvas)
  map.colorSpace = THREE.SRGBColorSpace
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(1.1, 1.1).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }))
  mesh.position.set(x, 0.012, z) // under the cloak: any higher and it shines on the hem from above
  scene.add(mesh)
}
export const light = (scene, time, reach) => {
  scene.traverse(o => o.material?.emissiveMap && (o.material.emissiveIntensity = GLOW[time]))
  return lightHall(THREE, renderer, scene, time, { data: hall.data, environment: hall[time], reach })
}

export function put(scene, name, x, z, turn, player, { scale = 1, shade = 1 } = {}) {
  const node = nodes.get(name).clone()
  node.traverse(o => {
    if (!o.isMesh) return
    o.castShadow = o.receiveShadow = true
    if (shade !== 1) (o.material = o.material.clone()).color.setScalar(shade)
    if (o.material.name === 'player') o.material = paint(o.material, PLAYERS[player])
  })
  node.position.set(x, 0, z)
  node.rotation.y = turn
  node.scale.setScalar(scale)
  scene.add(node)
}

export function shoot(scene, width, height, ratio, wide, at, tilt = CAMERA.tilt, turn = 0) {
  const camera = new THREE.PerspectiveCamera(CAMERA.fov, width / height, 0.05, 100)
  const far = wide / 2 / (Math.tan((CAMERA.fov * Math.PI) / 360) * (width / height))
  const t = (tilt * Math.PI) / 180
  camera.position.set(at[0] + Math.sin(turn) * Math.sin(t) * far, at[1] + Math.cos(t) * far, at[2] + Math.cos(turn) * Math.sin(t) * far)
  camera.lookAt(...at)
  renderer.setPixelRatio(ratio)
  renderer.setSize(width, height)
  renderer.render(scene, camera)
  return renderer.domElement.toDataURL('image/png')
}

export const hexagon = (scene, colour, x, z) => {
  const body = new THREE.Mesh(new THREE.CylinderGeometry(0.97, 0.96, 0.14, 6), new THREE.MeshStandardMaterial({ color: colour, roughness: 0.9 }))
  body.position.set(x, -0.07, z)
  body.receiveShadow = true
  scene.add(body)
}

/** Rows: players. Columns: terrains. On each tile a settlement, a city, a road, and the robber. */
window.grid = (time, low, width, ratio) => {
  const scene = new THREE.Scene()
  const pick = name => (nodes.has(`${name}_low`) && low ? `${name}_low` : name)
  Object.keys(PLAYERS).forEach((player, row) =>
    Object.values(GROUND).forEach((colour, column) => {
      const x = (column - 2.5) * 1.75
      const z = (row - 1.5) * 2.02
      hexagon(scene, colour, x, z)
      put(scene, pick('settlement'), x - 0.42, z - 0.1, 0, player)
      put(scene, pick('city'), x + 0.36, z - 0.12, 0, player)
      put(scene, pick('road'), x - 0.02, z + 0.42, 0.5, player)
      put(scene, pick('robber'), x - 0.02, z - 0.42, 0, player)
    }),
  )
  light(scene, time, 6)
  return shoot(scene, width, Math.round(width * 0.68), ratio, 10.9, [0, 0, 0])
}

/**
 * Roads on the real terrains: a chain of five from a house to a city, a fork of three colours at an
 * empty corner, a fork at a house, and the end of a road that nobody goes on from.
 */
const SX = Math.sqrt(3) / 2
window.roads = (time, low, views) => {
  const scene = new THREE.Scene()
  const pick = name => (low && nodes.has(`${name}_low`) ? `${name}_low` : name)
  const kinds = ['pasture_a', 'forest_a', 'fields_a', 'mountains_a', 'hills_a', 'desert_a', 'forest_b', 'fields_b', 'pasture_b', 'hills_b', 'mountains_b', 'desert_b']
  for (let row = -1, n = 0; row <= 1; row++) for (let i = -2; i <= 2 - (row & 1); i++, n++) put(scene, pick(`terrain_${kinds[n % 12]}`), (2 * i + (row & 1)) * SX, row * 1.5, 0)
  const road = (player, x, z, x2, z2) => put(scene, pick('road'), ((x + x2) / 2) * SX, (z + z2) / 2, Math.atan2(z - z2, (x2 - x) * SX), player)
  const chain = [[-3, 0.5], [-2, 1], [-1, 0.5], [0, 1], [1, 0.5], [2, 1]]
  chain.slice(1).forEach((to, i) => road('blue', ...chain[i], ...to))

  put(scene, pick('settlement'), -3 * SX, 0.5, 0, 'blue')
  put(scene, pick('city'), 2 * SX, 1, 0, 'blue')
  road('red', 0, -1, -1, -0.5)
  road('orange', 0, -1, 1, -0.5)
  road('white', 0, -1, 0, -2)
  put(scene, pick('settlement'), SX, -0.5, 0, 'orange')
  road('orange', 1, -0.5, 2, -1)
  road('red', 1, -0.5, 1, 0.5)
  put(scene, pick('city'), -SX, -0.5, 0, 'red')
  put(scene, pick('robber'), 2 * SX - 0.42, 0, 0, undefined, { shade: 1.4 })
  pool(scene, 2 * SX - 0.42, 0)
  light(scene, time, 3.4)
  return views.map(([width, height, ratio, wide, at, tilt]) => shoot(scene, width, height, ratio, wide, at, tilt))
}

/** One model, large, from two sides. */
window.portrait = (name, player, size) => {
  const scene = new THREE.Scene()
  hexagon(scene, GROUND.pasture, 0, 0)
  put(scene, name, 0, 0, 0, player)
  light(scene, 'day', 0.8)
  const box = new THREE.Box3().setFromObject(nodes.get(name))
  const wide = Math.max(box.max.x - box.min.x, (box.max.y - box.min.y) * 1.05) * 1.5
  return [0, 0.8].map(turn => shoot(scene, size, size, 1, wide, [0, (box.max.y * 0.92) / 2, 0], turn ? 66 : 48, turn))
}
window.ready = true
