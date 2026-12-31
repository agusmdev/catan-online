import {
  useContext,
  useEffect,
  useEffectEvent,
  useLayoutEffect,
  useMemo,
  useState,
  useSyncExternalStore,
} from 'react'
import { useThree } from '@react-three/fiber'
import {
  BufferAttribute,
  Color,
  DirectionalLight,
  Group,
  HemisphereLight,
  MeshBasicMaterial,
  MeshStandardMaterial,
  NeutralToneMapping,
  PMREMGenerator,
  PointLight,
  RepeatWrapping,
  Shape,
  ShapeGeometry,
  SpotLight,
  SRGBColorSpace,
  TextureLoader,
  Vector2,
  type Light,
  type Texture,
} from 'three'
import { hall } from 'virtual:assets3d'
import { Instances, type Item } from './Instances'
import { LOOKS, type Level } from './level'
import { waveTexture, woodTexture } from './materials'
import type { HallTime } from './model-files'
import type { Model, Models } from './models'
import { PaceContext } from './pace'
import { SEA } from './palette'
import type { Stage3D } from '@/features/expansions/parts'
import { SEA_LEVEL } from './simple'
import { hexagon } from './world'

/** What is made for its place stands in the middle of the island. */
const CENTRE: Item[] = [{ key: 'centre', x: 0, z: 0 }]
const FRAMES = [1, 2, 3, 4, 5, 6].map(side => `frame_${side}`)
const PROPS = Object.keys(hall.props)
/** Corner of the sea, under the frame. Its flat sides are far and near. */
const SEA_SIDE = 6.05
/** The rim of the island of 5 and 6 players lies this much further out: assets/src3d/sea/coast.py. */
const LARGER = 6.16 / 4.66
const TABLE = 60

interface RoomProps {
  isNight: boolean
  level: Level
  models: Models
  /** Of a board of an expansion. */
  stage: Stage3D | null
  /** The walls are in the scene. */
  onHall?: () => void
}

/** The light of the hour, the hall, the table with what lies on it, and the sea in its frame. */
export function Room({ isNight, level, models, stage, onHall }: RoomProps) {
  const time = isNight ? hall.night : hall.day
  // The island comes first. What is only beautiful waits until this device has shown that it can.
  const pace = useContext(PaceContext)
  const isSettled = useSyncExternalStore(pace.subscribe, pace.isSettled)
  return (
    <>
      <Lights time={time} level={level} hasReflections={isSettled} stage={stage} />
      <Table models={models} />
      <Sea isNight={isNight} level={level} models={models} stage={stage} />
      {isSettled && <Walls time={time} models={models} onHall={onHall} />}
      {isSettled && level !== 'low' && <Furnishings time={time} models={models} stage={stage} />}
    </>
  )
}

/** `stage`: over a wider board the lamps hang higher, and the flame stands where the candle is. */
function lightOf(light: HallTime['lights'][number], shadows: number, stage: Stage3D | null): Light {
  const { type, color, intensity, target, distance, decay, shadow } = light
  const { position } = light
  const wider = (type === 'spot' && stage?.light) || 1
  const aside = type === 'point' ? stage?.aside.flame : undefined
  const made =
    type === 'hemisphere'
      ? new HemisphereLight(color, light.ground, intensity)
      : type === 'spot'
        ? new SpotLight(color, intensity, distance, light.angle, light.penumbra, decay)
        : type === 'point'
          ? new PointLight(color, intensity, distance, decay)
          : new DirectionalLight(color, intensity)
  if (position) {
    const [x, y, z] = position
    made.position.set(x * wider + (aside?.x ?? 0), y * wider, z * wider + (aside?.z ?? 0))
  }
  if (made instanceof HemisphereLight) return made
  if (target && !(made instanceof PointLight)) made.target.position.set(...target)
  // A point light draws the whole table six times for its shadow, in every frame that moves a piece.
  // The large light beside it throws nearly the same one.
  if (shadow && shadows > 0 && !(made instanceof PointLight)) {
    made.castShadow = true
    made.shadow.mapSize.setScalar(Math.min(shadow.mapSize, shadows))
    made.shadow.camera.near = shadow.near * wider
    made.shadow.camera.far = shadow.far * wider
    made.shadow.bias = shadow.bias
    made.shadow.normalBias = shadow.normalBias
    made.shadow.radius = shadow.radius
  }
  return made
}

interface LightsProps {
  time: HallTime
  level: Level
  hasReflections: boolean
  stage: Stage3D | null
}

function Lights({ time, level, hasReflections, stage }: LightsProps) {
  const pace = useContext(PaceContext)
  const get = useThree(state => state.get)
  const { shadows } = LOOKS[level]

  useLayoutEffect(() => {
    const { gl, scene, invalidate } = get()
    gl.toneMapping = NeutralToneMapping
    gl.toneMappingExposure = time.exposure
    gl.shadowMap.needsUpdate = true
    scene.background = new Color(time.background)
    const lights = new Group()
    for (const light of time.lights) {
      if (light.level === 'high' && level !== 'high') continue
      const made = lightOf(light, shadows, stage)
      lights.add(made)
      // A light looks at its target only when that is in the scene too.
      if (made instanceof SpotLight || made instanceof DirectionalLight) lights.add(made.target)
    }
    scene.add(lights)
    invalidate()
    return () => {
      scene.remove(lights)
      lights.children.forEach(child => (child as Light).dispose?.())
    }
  }, [time, level, shadows, stage, get])

  // What gold and glaze mirror. Metal is black without it, so every level has it.
  useEffect(() => {
    if (!hasReflections) return
    let isGone = false
    let clear = () => {}
    void import('three/examples/jsm/loaders/HDRLoader.js')
      .then(({ HDRLoader }) => new HDRLoader().loadAsync(time.environment.file))
      .then(
        picture => {
          if (isGone) return picture.dispose()
          const { gl, scene } = get()
          const generator = new PMREMGenerator(gl)
          if (level === 'low') atOwnSize(generator)
          const reflected = generator.fromEquirectangular(picture)
          generator.dispose()
          picture.dispose()
          scene.environment = reflected.texture
          scene.environmentIntensity = time.environment.intensity
          // Every material mirrors it, so every one is compiled again.
          pace.prepare(get())
          clear = () => {
            scene.environment = null
            reflected.dispose()
          }
        },
        error => console.warn('board3d: no reflections', error)
      )
    return () => {
      isGone = true
      clear()
    }
  }, [time, level, hasReflections, pace, get])
  return null
}

/**
 * three.js first enlarges the picture of the hall four times, and then reads it 30 million times:
 * seconds of work for a weak device, for details that are not in the picture. This is not in its
 * public interface. If a new version drops it, the reflections only take longer again.
 */
function atOwnSize(generator: PMREMGenerator) {
  Object.assign(generator, {
    _setSize(this: { _cubeSize: number }, size: number) {
      this._cubeSize = size
    },
  })
}

/** The model of a node with another material, for what is shown as it is, without light. */
function inPlain(model: Model | null, material: MeshBasicMaterial): Model | null {
  if (!model) return null
  return { ...model, parts: model.parts.map(part => ({ ...part, material })) }
}

interface WallsProps {
  time: HallTime
  models: Models
  onHall?: () => void
}

/** The room behind the table: a picture that needs no light, so every level has it. */
function Walls({ time, models, onHall }: WallsProps) {
  const invalidate = useThree(state => state.invalidate)
  const [walls, setWalls] = useState<MeshBasicMaterial | null>(null)
  useEffect(() => {
    let isGone = false
    let made: MeshBasicMaterial | undefined
    new TextureLoader().loadAsync(time.room).then(
      map => {
        if (isGone) return map.dispose()
        map.colorSpace = SRGBColorSpace
        map.flipY = false
        made = new MeshBasicMaterial({ map, toneMapped: false })
        setWalls(made)
        invalidate()
      },
      error => console.warn('board3d: no walls', error)
    )
    return () => {
      isGone = true
      made?.map?.dispose()
      made?.dispose()
    }
  }, [time, invalidate])
  const room = models.get('hall')
  const shell = useMemo(() => walls && inPlain(room, walls), [room, walls])
  const isThere = !!shell
  const tell = useEffectEvent(() => onHall?.())
  useEffect(() => {
    if (isThere) tell()
  }, [isThere])
  return shell && <Instances model={shell} items={CENTRE} isSign />
}

/** What lies on the table, outside the rim, and the flames at night. */
function Furnishings({ time, models, stage }: Pick<RoomProps, 'models' | 'stage'> & { time: HallTime }) {
  const fire = useMemo(() => new MeshBasicMaterial({ color: '#ffd890' }), [])
  useEffect(() => () => fire.dispose(), [fire])
  const flame = models.get('flame')
  const flames = useMemo(() => inPlain(flame, fire), [flame, fire])
  const places = useMemo(() => {
    const place = (name: string): Item[] => [{ key: name, x: 0, z: 0, ...stage?.aside[name] }]
    return new Map(['flame', ...PROPS].map(name => [name, place(name)]))
  }, [stage])
  return (
    <>
      {time.flames && <Instances model={flames} items={places.get('flame')!} isSign />}
      {PROPS.map(name => (
        <Instances key={name} model={models.get(name)} items={places.get(name)!} />
      ))}
    </>
  )
}

function Table({ models }: { models: Models }) {
  const finished = models.get('table')
  return finished ? <Instances model={finished} items={CENTRE} /> : <Planks />
}

/** Until the table is here. */
function Planks() {
  const { board, oak } = useMemo(() => {
    const corners = [-TABLE, TABLE].flatMap(x => [new Vector2(x, -x), new Vector2(x, x)])
    return {
      board: new ShapeGeometry(new Shape(corners)).rotateX(-Math.PI / 2),
      oak: new MeshStandardMaterial({ map: woodTexture(), color: '#8a5a34', roughness: 0.62 }),
    }
  }, [])
  useEffect(
    () => () => {
      board.dispose()
      oak.map?.dispose()
      oak.dispose()
    },
    [board, oak]
  )
  return <mesh geometry={board} material={oak} position-y={-0.26} receiveShadow />
}

/**
 * One turn of the waves in units, their strength, how far they drift in a second, and how much duller
 * the water is than in the file: a lamp in every wave is a storm of sparks from far away.
 */
const WAVES = { size: 1.6, strength: 0.45, drift: [0.01, 0.006] as const, dull: 2.1 }
/** They move about a pixel in a second, so a few frames are enough, and a battery lasts. */
const WAVE_PAUSE = 125

/**
 * The finished sea. Its waves wander, but not in the low level, which keeps the carved ones, nor with
 * reduced motion, nor in a hidden tab.
 */
function Water({ model, level }: { model: Model; level: Level }) {
  const invalidate = useThree(state => state.invalidate)
  const pace = useContext(PaceContext)
  const isSettled = useSyncExternalStore(pace.subscribe, pace.isSettled)
  const [waves, setWaves] = useState<Texture | null>(null)
  useEffect(() => {
    if (level === 'low' || !isSettled) return
    let isGone = false
    let made: Texture | undefined
    new TextureLoader().loadAsync(hall.waves).then(
      texture => {
        made = texture
        if (isGone) return texture.dispose()
        texture.wrapS = texture.wrapT = RepeatWrapping
        texture.channel = 1
        setWaves(texture)
      },
      error => console.warn('board3d: the sea keeps its carved waves', error)
    )
    return () => {
      isGone = true
      made?.dispose()
    }
  }, [level, isSettled])

  const water = useMemo(
    (): Model => ({
      ...model,
      parts: model.parts.map(part => {
        const geometry = part.geometry.clone()
        const material = part.material.clone() as MeshStandardMaterial
        material.roughness = WAVES.dull
        material.normalScale = new Vector2(WAVES.strength, WAVES.strength)
        if (waves) {
          const place = geometry.getAttribute('position')
          const uv = new Float32Array(place.count * 2)
          for (let i = 0; i < place.count; i++) {
            uv.set([place.getX(i) / WAVES.size, place.getZ(i) / WAVES.size], i * 2)
          }
          geometry.setAttribute('uv1', new BufferAttribute(uv, 2))
          material.normalMap = waves
        }
        return { ...part, geometry, material }
      }),
    }),
    [model, waves]
  )
  useEffect(
    () => () => {
      water.parts.forEach(({ geometry, material }) => {
        geometry.dispose()
        material.dispose()
      })
    },
    [water]
  )

  useEffect(() => {
    if (!waves || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const start = performance.now()
    const timer = setInterval(() => {
      if (document.hidden) return
      const seconds = (performance.now() - start) / 1000
      waves.offset.set((seconds * WAVES.drift[0]) % 1, (seconds * WAVES.drift[1]) % 1)
      invalidate()
    }, WAVE_PAUSE)
    return () => clearInterval(timer)
  }, [waves, invalidate])
  return <Instances model={water} items={CENTRE} />
}

function Sea({ isNight, level, models, stage }: RoomProps) {
  const { isLarge } = models
  const finished = models.get(stage?.sea ?? (isLarge ? 'sea_large' : 'sea'))
  const rim = models.get(stage?.rim ?? (isLarge ? 'frame_large' : 'frame_0'))
  const scale = isLarge ? LARGER : 1
  const { surface, water } = useMemo(() => {
    const corners = stage?.corners ?? hexagon(SEA_SIDE * scale).map(({ x, z }) => ({ x: z, z: x }))
    const outline = new Shape(corners.map(({ x, z }) => new Vector2(x, z)))
    return {
      surface: new ShapeGeometry(outline).rotateX(-Math.PI / 2),
      water: new MeshStandardMaterial({
        roughness: 0.22,
        metalness: 0.05,
        normalMap: waveTexture(),
        normalScale: new Vector2(0.35, 0.35),
      }),
    }
  }, [scale, stage])
  useLayoutEffect(() => {
    water.color.set(isNight ? SEA.night : SEA.day)
  }, [isNight, water])
  useEffect(
    () => () => {
      surface.dispose()
      water.normalMap?.dispose()
      water.dispose()
    },
    [surface, water]
  )
  return (
    <>
      {finished ? (
        <Water model={finished} level={level} />
      ) : (
        <mesh geometry={surface} material={water} position-y={SEA_LEVEL} receiveShadow />
      )}
      {!stage && (
        <Instances model={models.get(isLarge ? 'coast_large' : 'coast')} items={CENTRE} />
      )}
      {rim ? (
        <Instances model={rim} items={CENTRE} />
      ) : (
        FRAMES.map(name => <Instances key={name} model={models.get(name)} items={CENTRE} />)
      )}
    </>
  )
}
