/**
 * The stage of /dev/dados: a plain table and island, only to look at the dice and the numbers
 * and to test them. The scene of the game is not here.
 */
import {
  ACESFilmicToneMapping,
  AmbientLight,
  CylinderGeometry,
  DirectionalLight,
  type Group,
  HemisphereLight,
  Mesh,
  MeshStandardMaterial,
  type Object3D,
  PCFSoftShadowMap,
  PerspectiveCamera,
  PlaneGeometry,
  Raycaster,
  Scene,
  Vector3,
  WebGLRenderer,
} from 'three'
import { loadDice } from '../models'
import { loadNumbers, numberSheet, tokenKind } from '../numbers'
import { readableSide, rollDice, type DiceRoll, type DieValue } from '../roll'

export interface StageOptions {
  values: [DieValue, DieValue]
  from: number
  night: boolean
  quick: boolean
  low: boolean
  /** Stops the throw at this second, for pictures. */
  still?: number
  seed?: number
  /** Side of the dice, in units. Without it they are as big as this screen needs. */
  side?: number
  /** Throws all 36 results at once, each on its own place. */
  all: boolean
  /** Looks at the dice from near by. */
  close: boolean
}

export interface Stage {
  roll: (options: Pick<StageOptions, 'values' | 'from' | 'quick'>) => void
  finish: () => void
  dispose: () => void
}

const NUMBERS = [10, 2, 9, 12, 6, 4, 10, 9, 11, 3, 8, 8, 3, 4, 5, 5, 6, 11]
const GROUND = [0x3f6b36, 0xa85a35, 0x86a94a, 0xd9ac45, 0x767a86, 0xd9bd86]
const PIPS = [-1, 0, 1].flatMap(x => [-1, 0, 1].map(z => [x * 0.072, z * 0.072] as const))

/** Counts the pips that are painted on the side that is on top, as an eye would. */
function pipsOnTop(holder: Object3D, red: boolean): number {
  const centre = holder.getWorldPosition(new Vector3())
  const size = holder.getWorldScale(new Vector3()).x * (1 / 0.3)
  const ray = new Raycaster()
  const down = new Vector3(0, -1, 0)
  // The top is flat but turned about Y: look along the sides of the die, not of the world.
  const along = new Vector3(1, 0, 0).transformDirection(holder.matrixWorld)
  if (Math.abs(along.y) > 0.5) along.set(0, 0, 1).transformDirection(holder.matrixWorld)
  along.y = 0
  along.normalize()
  const across = new Vector3(-along.z, 0, along.x)

  const pen = document.createElement('canvas').getContext('2d', { willReadFrequently: true })
  if (!pen) throw new Error('no canvas')
  pen.canvas.width = pen.canvas.height = 1
  let found = 0
  for (const [x, z] of PIPS) {
    const from = centre
      .clone()
      .addScaledVector(along, x * size)
      .addScaledVector(across, z * size)
    from.y += size
    ray.set(from, down)
    const hit = ray.intersectObject(holder, true).at(0)
    const map = ((hit?.object as Mesh | undefined)?.material as MeshStandardMaterial | undefined)
      ?.map
    if (!hit?.uv || !map) return 0
    const picture = map.image as ImageBitmap
    const v = map.flipY ? 1 - hit.uv.y : hit.uv.y
    pen.drawImage(picture, hit.uv.x * picture.width, v * picture.height, 1, 1, 0, 0, 1, 1)
    const [r, g, b] = pen.getImageData(0, 0, 1, 1).data
    const green = (r + 2 * g + b) / 4
    if (red ? green > 140 : green < 90) found++
  }
  return found
}

export async function openStage(canvas: HTMLCanvasElement, options: StageOptions): Promise<Stage> {
  const [{ dice, tokens }, numbers] = await Promise.all([loadDice(options.low), loadNumbers(8)])
  const renderer = new WebGLRenderer({ canvas, antialias: true })
  renderer.shadowMap.enabled = !options.low
  renderer.shadowMap.type = PCFSoftShadowMap
  renderer.toneMapping = ACESFilmicToneMapping
  const scene = new Scene()

  const { night } = options
  const sun = new DirectionalLight(night ? 0xffa35c : 0xffe9c8, night ? 1.7 : 3.2)
  sun.position.set(-5, 8, 4)
  sun.castShadow = true
  sun.shadow.mapSize.set(2048, 2048)
  Object.assign(sun.shadow.camera, { left: -8, right: 8, top: 8, bottom: -8 })
  scene.add(sun, new HemisphereLight(night ? 0x5a6a9c : 0xcfdcf0, 0x5a3a22, night ? 0.55 : 1.3))
  scene.add(new AmbientLight(0xffffff, 0.15))

  const table = new Mesh(
    new PlaneGeometry(60, 60).rotateX(-Math.PI / 2),
    new MeshStandardMaterial({ color: 0x6b4526, roughness: 0.6 })
  )
  table.receiveShadow = true
  table.position.y = -0.14
  scene.add(table)

  if (!options.all) {
    let index = 0
    let given = 0
    for (let row = -2; row <= 2; row++) {
      for (let column = 0; column < 5 - Math.abs(row); column++) {
        const x = (column - (4 - Math.abs(row)) / 2) * Math.sqrt(3)
        const z = row * 1.5
        const hexagon = new Mesh(
          new CylinderGeometry(0.97, 0.96, 0.14, 6),
          new MeshStandardMaterial({ color: GROUND[index % 6], roughness: 0.9 })
        )
        hexagon.position.set(x, -0.07, z)
        hexagon.receiveShadow = true
        scene.add(hexagon)
        if (index++ === 9) continue
        const number = NUMBERS[given++]
        const token = tokens[tokenKind(number, given)].clone()
        const sheet = new Mesh(numberSheet(number), numbers)
        for (const part of [token, sheet]) {
          part.position.set(x, 0.05, z)
          part.rotation.x = 0.3
          scene.add(part)
        }
        sheet.receiveShadow = true
      }
    }
  }

  const camera = new PerspectiveCamera(30, 1, 0.1, 100)
  const drawn = { asked: 0, last: 0 }
  let rolls: DiceRoll[] = []
  let pixelsPerUnit = 40

  const size = () => {
    const { clientWidth, clientHeight } = canvas
    renderer.setPixelRatio(Math.min(3, devicePixelRatio))
    renderer.setSize(clientWidth, clientHeight, false)
    camera.aspect = clientWidth / clientHeight
    const wide = options.close ? 3 : 9.4
    const lean = options.close ? 0.9 : 1
    const across = 2 * Math.tan((camera.fov * Math.PI) / 360) * camera.aspect
    const far = Math.max(wide / across, wide / 1.05 / (across / camera.aspect))
    camera.position.set(0, Math.sin(lean) * far, Math.cos(lean) * far)
    const target = options.close ? new Vector3(0, 0, 0) : new Vector3(0, 0, 0.4)
    if (options.close) camera.position.add(new Vector3(2.7, 0, 5))
    if (options.close) target.add(new Vector3(2.7, 0, 5))
    camera.lookAt(target)
    camera.updateProjectionMatrix()
    pixelsPerUnit = clientWidth / (across * far)
  }

  const report = () => {
    if (rolls.some(roll => roll.moving())) return
    scene.updateMatrixWorld()
    canvas.dataset.shown = rolls
      .map(({ root }) =>
        (root.children[0] as Group).children
          .filter(({ userData }) => 'value' in userData)
          .map((holder, i) => pipsOnTop(holder, i === 1))
          .join('-')
      )
      .join(' ')
  }

  const frame = (now: number) => {
    drawn.asked = 0
    const seconds = drawn.last ? (now - drawn.last) / 1000 : 0
    drawn.last = now
    if (options.still === undefined) for (const roll of rolls) roll.update(seconds)
    renderer.render(scene, camera)
    if (options.still === undefined && rolls.some(roll => roll.moving())) ask()
    else {
      report()
      canvas.dataset.still = 'yes'
    }
  }
  const ask = () => {
    drawn.asked ||= requestAnimationFrame(frame)
  }

  const roll: Stage['roll'] = ({ values, from, quick }) => {
    for (const old of rolls) old.dispose()
    delete canvas.dataset.shown
    delete canvas.dataset.still
    const { seed, all, low } = options
    const side = options.side ?? (all ? 0.3 : readableSide(pixelsPerUnit))
    const wanted = all
      ? Array.from(
          { length: 36 },
          (_, i) => [Math.floor(i / 6) + 1, (i % 6) + 1] as [DieValue, DieValue]
        )
      : [values]
    rolls = wanted.map((pair, i) =>
      rollDice(scene, dice, pair, {
        from,
        quick,
        seed: seed === undefined ? undefined : seed + i,
        side,
        spots: low,
        at: all
          ? { x: ((i % 6) - 2.5) * 1.5, y: -0.14, z: (Math.floor(i / 6) - 2.5) * 1.5 }
          : { x: 2.7, y: -0.14, z: 5 },
      })
    )
    if (options.still !== undefined) for (const each of rolls) each.update(options.still)
    drawn.last = 0
    ask()
  }

  size()
  const watch = new ResizeObserver(() => {
    size()
    ask()
  })
  watch.observe(canvas)
  roll(options)

  return {
    roll,
    finish() {
      for (const each of rolls) each.finish()
      ask()
    },
    dispose() {
      watch.disconnect()
      cancelAnimationFrame(drawn.asked)
      for (const each of rolls) each.dispose()
      renderer.dispose()
    },
  }
}
